import importlib.util,json,tempfile,unittest,copy
from pathlib import Path
S=importlib.util.spec_from_file_location("build",Path(__file__).parents[1]/"tools/build.py");M=importlib.util.module_from_spec(S);S.loader.exec_module(M)
def record(slug,name,c):
    return dict(slug=slug,title=f"Synthetic {name}",reference_name=name,category="Synthetic tests",edition="Test only",summary="Fictitious content",application="Test application",evidence="Synthetic test only",limitations="No real project claim",display_caption="Test display",interview=[dict(question="Test question?",answer="Test answer.")],financial=dict(zip(M.FIELDS,[c,c,c,c,c,c,c,c])))
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)/"root";(self.root/"content/projects").mkdir(parents=True);self.out=self.root/"docs"
    def tearDown(self):self.temp.cleanup()
    def write(self,r):
        p=self.root/"content/projects"/r["slug"]/"project.json";p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(r))
    def runbuild(self):return M.build(self.root,self.out,"/demo/")
    def snapshots(self):return {x.relative_to(self.out).as_posix():x.read_bytes() for x in self.out.rglob("*") if x.is_file()}
    def test_empty(self):
        self.assertIsNone(self.runbuild()["totals"])
    def test_incremental(self):
        a,b=record("a","A",100),record("b","B",200);self.write(a);self.write(b)
        x=self.runbuild();self.assertEqual(x["totals"]["replacement_cost"],300);before=self.snapshots();mt=(self.out/"collection/projects/b/index.html").stat().st_mtime_ns
        a["financial"]["replacement_cost"]=150;self.write(a);x=self.runbuild();after=self.snapshots()
        self.assertEqual(x["totals"]["replacement_cost"],350);self.assertEqual(x["changed"],["collection/projects/a/index.html","data/public/portfolio.json","financial/index.html"])
        self.assertEqual(before["collection/projects/b/index.html"],after["collection/projects/b/index.html"]);self.assertEqual(mt,(self.out/"collection/projects/b/index.html").stat().st_mtime_ns)
        independent=self.root.parent/"fresh";M.build(self.root,independent,"/demo/")
        self.assertEqual(after,{x.relative_to(independent).as_posix():x.read_bytes() for x in independent.rglob("*") if x.is_file()})
        self.assertFalse(self.runbuild()["changed"])
    def test_admit_and_remove(self):
        self.write(record("a","A",10));self.runbuild();self.write(record("b","B",20));self.assertEqual(self.runbuild()["project_count"],2)
        (self.root/"content/projects/a/project.json").unlink();x=self.runbuild();self.assertEqual(x["totals"]["replacement_cost"],20);self.assertEqual(len(x["removed"]),3);self.assertFalse((self.out/"collection/projects/a/index.html").exists())
    def test_bad_inputs_no_output_mutation(self):
        self.write(record("a","A",10));self.runbuild();snap=self.snapshots()
        for change in (lambda r:r.update(secret="bad"),lambda r:r.update(summary="QX-YY-9999"),lambda r:r["financial"].update(acquisition=True),lambda r:r["financial"].update(negotiation_low=999),lambda r:r.update(summary="https://github.com/x/y")):
            r=record("a","A",10);change(r);self.write(r)
            with self.assertRaises(ValueError):self.runbuild()
            self.assertEqual(snap,self.snapshots())
    def test_duplicate_identity(self):
        self.write(record("a","A",10));self.write(record("b","a",20))
        with self.assertRaises(ValueError):self.runbuild()
    def test_unmanaged(self):
        self.out.mkdir();(self.out/"untouched.txt").write_text("keep")
        with self.assertRaises(ValueError):self.runbuild()
    def test_no_html_injection(self):
        a=record("a","A",10);a["summary"]="<script>alert(1)</script>";self.write(a);self.runbuild();h=(self.out/"collection/projects/a/index.html").read_text();self.assertIn("&lt;script&gt;",h);self.assertNotIn("<script>",h)
if __name__=="__main__":unittest.main()
