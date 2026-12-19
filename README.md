# TheArchitectMax — Website

<!-- work-record-20261219 -->
> **Work reviewed on 19 December 2026** · [Revision evidence](WORK_RECORD.md)
>
> The README describes a publication foundation. Completion of migration and disclosure review remain release conditions.
<!-- /work-record-20261219 -->


Static publication foundation. The website presents the owner’s approved public portfolio, Journal and interviews. No product runtime, private source material, account system, payment processing, database, or external server is part of this repository.

## Structure

- content/projects/<public-slug>/project.json — one validated public record per independently cleared project. The display, interview, financial summary and portfolio index derive from it.
- content/journal/ — public-only article records (reserved for the Journal build).
- content/sections/ — public-only editorial section records (reserved for the section build).
- assets/ — intentionally public logo and visual assets.
- tools/ — offline static publication tools.
- tests/ — synthetic fixtures only.
- documentation/ — publication-only maintenance guide.
- docs/ — static output, suitable for a GitHub Pages static showcase when its release has been accepted.

This initial foundation is not a populated or public-ready website. The legacy portfolio remains available during the project-by-project migration. The existing private website programme retains source evidence, financial workpapers and disclosure decisions. Do not copy private records, exact source trees or evidence into this repository.

## Local build

Python 3.11+ standard library only.

```sh
python -m unittest discover -s tests -v
python tools/build.py --root . --out docs --base /TheArchitectMax-Website/
```

The build validates the public records, calculates portfolio references as exact whole-euro sums and writes only changed outputs. It does not contact GitHub, deploy, execute product code or calculate an unverified valuation. An incremental update still validates all public inputs and checks aggregate consistency. It does not re-estimate unrelated projects.

A new project is represented by its own directory and record. A changed project is handled by updating that record from its approved source. Run the tests and offline build; inspect changes, validate the entire release, merge and verify the accepted revision. No publication until the complete migration and IP review are accepted.
