"""Offline publication foundation. Inputs must already be public-cleared."""
from __future__ import annotations
import argparse, html, json, os, re, tempfile
from pathlib import Path

FIELDS=("replacement_cost","market_scenario","monetisation_scenario","strategic_scenario","weighted_reference","acquisition","negotiation_low","negotiation_high")
LABELS=("Estimated reproduction cost","Market-oriented scenario","Monetisation scenario","Risk-adjusted strategic scenario","Weighted economic reference","Commercial acquisition reference","Negotiation lower bound","Negotiation upper bound")
TEXT=("slug","title","reference_name","category","edition","summary","application","evidence","limitations","display_caption")
SLUG=re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
PRIVATE=re.compile(r"\b[A-Z]{2,5}-[A-Z]{2,5}-\d{3,}\b|\b[0-9a-f]{40}\b|github\.com/|drive\.google\.com/|gh[pousr]_[A-Za-z0-9]+|-----BEGIN [^-]+PRIVATE KEY-----",re.I)
MARKER=".static-publication-root"
MANIFEST=".generated-files.json"

def require(condition,message):
    if not condition: raise ValueError(message)
def exact_keys(obj,keys):
    require(type(obj) is dict and set(obj)==set(keys),"Unexpected or missing fields")
def valid_text(v):
    require(type(v) is str and v.strip()==v and v and len(v)<=12000,"Missing or invalid text")
    require(not PRIVATE.search(v),"Potential private identifier or link")
    return v
def load_json(path):
    def pairs(xs):
        d={}
        for k,v in xs:
            require(k not in d,"Duplicate JSON key")
            d[k]=v
        return d
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs, parse_constant=lambda v: (_ for _ in ()).throw(ValueError("Non-finite number")))
def validate_record(r,slug):
    exact_keys(r,(*TEXT,"interview","financial"))
    for k in TEXT: valid_text(r[k])
    require(SLUG.fullmatch(slug) and r["slug"]==slug,"Invalid or mismatched slug")
    exact_keys(r["financial"],FIELDS)
    for k in FIELDS:
        require(type(r["financial"][k]) is int and 0<=r["financial"][k]<=10**15,"Invalid EUR amount")
    f=r["financial"]
    require(f["negotiation_low"]<=f["acquisition"]<=f["negotiation_high"],"Invalid negotiation limits")
    require(type(r["interview"]) is list and 1<=len(r["interview"])<=100,"Missing interview")
    for item in r["interview"]:
        exact_keys(item,("question","answer"))
        valid_text(item["question"]);valid_text(item["answer"])
    return r
def read_records(root):
    records=[];names=set()
    for path in sorted((root/"content/projects").glob("*/project.json")):
        require(not path.is_symlink() and not path.parent.is_symlink(),"Symlink input")
        r=validate_record(load_json(path),path.parent.name)
        name=r["reference_name"].casefold()
        require(name not in names,"Duplicate reference name")
        names.add(name);records.append(r)
    return sorted(records,key=lambda r:(r["reference_name"].casefold(),r["title"].casefold()))
def totals(records):return {k:sum(r["financial"][k] for r in records) for k in FIELDS}
def esc(value):return html.escape(str(value),quote=True)
def euros(value):return f"€{value:,}"
def json_bytes(v):return (json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()
def link(base,path,label):return f'<a href="{esc(base+path)}">{esc(label)}</a>'
def page(base,title,body):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} · TheArchitectMax</title><link rel="stylesheet" href="{esc(base+"assets/styles/tokens.css")}"><link rel="stylesheet" href="{esc(base+"assets/styles/site.css")}"></head><body><header>{link(base,"","TheArchitectMax")}<nav aria-label="Primary">{link(base,"collection/","Collection")} {link(base,"editorial/interviews/","Interviews")} {link(base,"financial/","Financial references")}</nav></header><main id="main">{body}</main><footer>TheArchitectMax</footer></body></html>\n'.encode()
def table(v):
    rows="".join(f'<tr><th scope="row">{esc(label)}</th><td>{euros(v[k])}</td></tr>' for k,label in zip(FIELDS,LABELS))
    return f'<table><caption>Approved, whole-euro reference amounts</caption><tbody>{rows}</tbody></table><p>These are seller-side references and modelled scenarios; they do not establish independently assessed market value, realised revenue or a binding transaction.</p>'
def render(root,records,base):
    out={}
    def put(path,title,body):out[path]=page(base,title,body)
    out[".nojekyll"]=b""
    for path in sorted((root/"assets").rglob("*")):
        if path.is_file():
            require(not path.is_symlink(),"Symlink asset")
            require(path.suffix.lower() in {".css",".jpg",".jpeg",".webp",".png",".svg",".ico"},"Unexpected asset type")
            out[path.relative_to(root).as_posix()]=path.read_bytes()
    items="".join(f'<li>{link(base,"collection/projects/"+r["slug"]+"/",r["reference_name"]+" — "+r["title"])}</li>' for r in records)
    iitems="".join(f'<li>{link(base,"editorial/interviews/"+r["slug"]+"/",r["reference_name"]+" — "+r["title"])}</li>' for r in records)
    if records:
        home=f'<p>{link(base,"collection/","Explore the collection")}</p>'
    else:
        home='<p>Publication foundation. No project records have been admitted to this candidate.</p>'
    put("index.html","Home",f'<img class="brand" src="{esc(base+"assets/brand/thearchitectmax-banner.webp")}" alt="TheArchitectMax"><h1>Independent research and development</h1>{home}')
    put("collection/index.html","Collection",f'<h1>Collection</h1><p>{len(records)} admitted project records.</p><ul>{items}</ul>')
    put("editorial/interviews/index.html","Interviews",f'<h1>Interviews</h1><ul>{iitems}</ul>')
    put("financial/index.html","Financial references",f'<h1>Financial references</h1><p>Scope: {len(records)} admitted project records in this edition.</p>{table(totals(records)) if records else "<p>No financial references have been admitted.</p>"}')
    out["data/public/portfolio.json"]=json_bytes({"project_count":len(records),"totals":totals(records) if records else None,"projects":[{"slug":r["slug"],"title":r["title"],"reference_name":r["reference_name"],"category":r["category"],"financial":r["financial"]} for r in records]})
    for r in records:
        slug=r["slug"];route="collection/projects/"+slug+"/";name=r["reference_name"]+" — "+r["title"]
        common=f'<h1>{esc(name)}</h1><p>{esc(r["edition"])}</p>'
        put(route+"index.html",name,common+f'<section><h2>Purpose</h2><p>{esc(r["summary"])}</p><h2>Application</h2><p>{esc(r["application"])}</p><h2>Evidence</h2><p>{esc(r["evidence"])}</p><h2>Limitations</h2><p>{esc(r["limitations"])}</p></section>{table(r["financial"])}<p>{link(base,route+"display/","Project display")} · {link(base,"editorial/interviews/"+slug+"/","Interview")}</p>')
        put(route+"display/index.html",name+" — Display",common+f'<p>{esc(r["display_caption"])}</p><p>{esc(r["limitations"])}</p><p>{link(base,route,"Project details")}</p>')
        qa="".join(f'<section class="exchange"><h2>Question</h2><p>{esc(x["question"])}</p><h2>Answer</h2><p>{esc(x["answer"])}</p></section>' for x in r["interview"])
        put("editorial/interviews/"+slug+"/index.html",name+" — Interview",common+qa+f'<p>{link(base,route,"Project details")}</p>')
    return out

def safe_output(root,out):
    require(out==root/"docs" or (out!=root and root not in out.parents and out not in root.parents),"Only root/docs or a separate output directory is supported")
    require(out.resolve()==out,"Output path must not traverse symlinks or parent components")
    require(not out.is_symlink(),"Symlink output")
    if out.exists() and any(out.iterdir()):
        require((out/MARKER).is_file() and (out/MARKER).read_text()=="TheArchitectMax static output v1\n" and (out/MANIFEST).is_file(),"Unmanaged non-empty output")
        old=load_json(out/MANIFEST)
        require(type(old) is list and len(old)==len(set(old)),"Invalid output manifest")
        for p in old:require(type(p) is str and not p.startswith("/") and ".." not in Path(p).parts and Path(p).as_posix()==p and p not in {MARKER,MANIFEST},"Unsafe manifest path")
        actual={p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
        require(actual==set(old)|{MARKER,MANIFEST},"Unexpected or missing output files")
        require(not any(p.is_symlink() for p in out.rglob("*")),"Symlink output file")
    else:old=[]
    return old
def atomic_file(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".stage-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def build(root,out,base):
    root=root.resolve();out=out.absolute()
    require(re.fullmatch(r"/(?:[A-Za-z0-9._-]+/)*",base) and ".." not in base.split("/"),"Invalid public base")
    old=safe_output(root,out)
    records=read_records(root);files=render(root,records,base)
    # Validate all inputs and render everything before modifying the managed output.
    changed=[]
    for p,data in files.items():
        dest=out/p
        if not dest.is_file() or dest.read_bytes()!=data:atomic_file(dest,data);changed.append(p)
    removed=sorted(set(old)-set(files))
    for p in removed:(out/p).unlink()
    for p,data in [(MARKER,b"TheArchitectMax static output v1\n"),(MANIFEST,json_bytes(sorted(files)))]:
        dest=out/p
        if not dest.is_file() or dest.read_bytes()!=data:atomic_file(dest,data);changed.append(p)
    return {"project_count":len(records),"totals":totals(records) if records else None,"changed":sorted(changed),"removed":removed}
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--root",type=Path,default=Path("."));parser.add_argument("--out",type=Path,default=Path("docs"));parser.add_argument("--base",default="/TheArchitectMax-Website/")
    a=parser.parse_args();print(json.dumps(build(a.root,a.out,a.base),indent=2))
if __name__=="__main__":main()
