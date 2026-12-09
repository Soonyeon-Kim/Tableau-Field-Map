# ESSENTIAL — get up to speed in 5 minutes

[한국어](ESSENTIAL.md) · **English**

## What is this

A CLI that draws how each calculated field in a Tableau workbook (`.twbx`) is **built up from the source columns**. It is a lineage pipeline, not a dependency list, and on top of it the tool **suggests consolidation and rename candidates**.

stdlib only. No install, no API key, no internet.

## Run it in 5 minutes

```bash
cd <repo folder>          # the GitHub repo name and the local folder name may differ
PYTHONUTF8=1 python twbmap.py "<workbook>.twbx"
PYTHONUTF8=1 python test_twbmap.py          # should pass 14/14
```

The tests run against the public sample `examples/salesforce-opportunities.twb` (sample data provided by Salesforce). Without that file, the one workbook check is skipped.

What gets produced (`out/`, never pushed to git):

| File | Purpose |
|---|---|
| `map.html` | Just open it in a browser. Single file, no CDN, so it works on a company network or offline |
| `map.md` | Report: merge candidates, reuse counts, unused candidates, naming check. Track changes with git diff |
| `map.json` | Raw data behind the two above |

For an English report pass `--lang en` (`map.md`, console messages and the default UI of `map.html`). The default is `ko`.

Without `PYTHONUTF8=1`, Korean text can raise `UnicodeEncodeError`. Use `python`, not `python3`.

## Using map.html

- **Left list**: grouped into six folders: DataSource, Parameter, CustomDimension, CustomMeasure, Sheet, Dashboard.
  CustomDimension/CustomMeasure split the calculations by Tableau role (dimension/measure). Click a folder title to collapse or expand it.
  The number is the fan-in (how many formulas reference this field). The top of the list holds the hubs
- **Graph**: left → right is the build order (source → … → dashboard). Wheel = zoom, drag = pan, click a node = jump to that field
- **`⇄ Reverse` button**: flips left and right to read Dashboard → Sheet → Calculation → Parameter → Source.
  Pick a dashboard or sheet in the left list to trace back "what data is this view built from"
- **`Full Map` button**: draws the chosen dashboard's source columns, parameters and calculations together with that dashboard and its sheets on one screen.
  When the workbook has two or more dashboards, pick one with the selector at the top. Choosing a field from the full map (a graph node, the left list, or a field name inside any tab) **leaves the full map and shows that field's lineage**.
  Finding your place inside the full map is the job of the minimap and the zoom buttons
- **Minimap** (top right of the graph): a rectangle marks the range you are looking at. Click or drag to move there.
  The `−` `+` `Fit` buttons next to it zoom around the center of the view
- Downstream always goes as far as sheets and dashboards. Choosing a dashboard limits the downstream to that dashboard. Without a scope, a source column used by a huge number of sheets can exceed 120 nodes and get cut off; the graph shows a notice when that happens
- **Four tabs**: Lineage / Merge Candidates / Naming Check / Unused & Complexity
- The `EN` / `한글` button in the top left switches the UI language

## Per-workbook files are never committed

| File | Contents | Status |
|---|---|---|
| `*.twbx` `*.twb` `*.hyper` `*.twbr` | Embed internal performance data | gitignored |
| `descriptions.json` | Per-field descriptions (written in Korean). Created and merged automatically on each run | gitignored |
| `examples/salesforce-opportunities.twb` + `.fixture.json` | Public sample and test fixture. Schema: `test_twbmap.py:test_workbook` | **committed** (the only exception) |
| `NOTES.local.md` | What was learned about a workbook (hubs, structure, items to review) | gitignored |
| `out/` | Output | gitignored |

**Never write internal field, sheet or workbook names in public docs (`ESSENTIAL.md`, `CLAUDE.md`, `docs/`) or in code.** When you need an example, use pseudonyms such as `Calculation A` and `Source column X`.

## Current state (2026-09-19)

- Parser, analysis, HTML and md all work. Tests pass 14/14, and the **public sample has 0 unresolved references**. If any appear, the CLI prints the list and fails with exit code `2`
- `descriptions.json` is only partly filled in and everything in it is a draft. The HTML marks these with a "draft description" badge
- Nobody has reviewed it yet: 0 items have `reviewed: true`

## Next steps

1. **Review the draft descriptions**: a person checks them starting from the highest fan-in and flips `reviewed` to `true` in `descriptions.json`
2. Fill in the remaining descriptions (in fan-in order)
3. **Review merge candidates**: start with the clearest similar pairs in `map.md`. Identical structures that differ only in a category string can be merged into one parameter
4. Check the unused candidates from `map.md` on the dashboard by hand (parameter controls do not show up as sheet dependencies)

Per-workbook details live in `NOTES.local.md` (local only).

## Warning

A `.twbx` **embeds internal performance data as a `.hyper` extract**. `.gitignore` blocks it, so do not force-add it. See `CLAUDE.md` for the full rules (in Korean).
