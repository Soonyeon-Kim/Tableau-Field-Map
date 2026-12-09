# Tableau-Field-Map

[한국어](README.ko.md) · **English**

**See where every calculated field in a Tableau workbook comes from and where it is used, on a single map.**

Drop in a `.twbx`, get an offline HTML lineage map plus a list of duplicate-logic candidates.
Python standard library only: no install, no API key, no network.

![Lineage of the calculation "Win rate": data source columns → calculations → sheets → dashboard](docs/readme/lineage-en.png)

<sub>The screenshot uses Salesforce's sample opportunity data for building dashboards ([`examples/`](examples/salesforce-opportunities.twb)). It shows which source columns `Win rate` is built from and which sheets and dashboard use it.</sub>

## Get started

**Claude Code (recommended)**

```bash
claude plugin install tableau-field-map --marketplace Soonyeon-Kim/Tableau-Field-Map
```

Restart Claude Code, then just ask in the folder that holds your workbook:

```text
Build a calculation lineage map for Summary.twbx
Which columns is "Win rate" built from, and which dashboards use it?
Find duplicate or unused calculations in this workbook
```

Claude generates `map.html` and summarizes the merge candidates and unused candidates for you.

**Without Claude Code (CLI)**

```bash
git clone https://github.com/Soonyeon-Kim/Tableau-Field-Map.git
cd Tableau-Field-Map
python twbmap.py "<your workbook>.twbx" --out out/ --lang en
```

`--lang en` makes `map.md`, the console messages and the default UI of `map.html` English (the default is `ko`).
Python 3.9+ is all you need. You never have to edit the code: pass your own workbook path.
To try it first, run the bundled sample:

```bash
python twbmap.py examples/salesforce-opportunities.twb --out out/sample
```

Open `out/sample/map.html` in a browser. It is a single file with no CDN, so it also works on an air-gapped network.
The page has a language switch (`EN` / `한글`) in the top left.

## What you get

Three files land in `out/`:

| File | Purpose |
|---|---|
| `map.html` | The interactive lineage map. Single file, works offline |
| `map.md` | Report: merge candidates, reuse counts, unused candidates, naming check. Diff-friendly in git |
| `map.json` | Raw data behind the two above |

### Lineage: source → calculation → sheet → dashboard

Pick a field in the left list and see its upstream (what it is built from) and downstream (where it is used).
`⇄ Reverse` walks back from a dashboard, and `Full Map` draws every calculation on one screen.

![Full map: data source columns, calculations, sheets and the dashboard on one screen](docs/readme/fullmap-en.png)

### Merge candidates: find near-duplicate calculations

Pairs of calculations with almost the same formula are listed. When two formulas differ only in a category string,
a single parameter can often replace both.

![Merge Candidates tab: similarity 0.949 and 0.908 pairs](docs/readme/merge-en.png)

There are also tabs for **unused candidates**, **complexity** (formula length and depth) and a **naming check**.

## It only claims what it can back up

- **Read-only.** It never modifies your workbook. Merges and renames are suggestions only.
- **No guessing.** A field reference it cannot resolve is printed in a list and the run exits with code `2`.
- **Evidence strength is labeled.** Merge candidates (similar logic) are strong evidence; the naming check (rename suggestions) is weak. The UI says so.
- **"Unused" means "unused candidate".** Parameter controls on a dashboard do not show up as sheet dependencies, so check in Tableau before deleting anything.

## ⚠️ Output contains your workbook's field names verbatim

If you analyzed a company workbook, do not push `out/` to git or share it outside the company. `.gitignore` blocks
`out/`, `descriptions.json`, `*.local.*` and `.twbx`/`.twb`/`.hyper` (a workbook embeds its data). Do not lift those rules.
The only workbook committed to this repository is the public sample in `examples/`.

## Development

```bash
python test_twbmap.py      # expect 15/15 passing
```

| Doc | Contents |
|---|---|
| [`ESSENTIAL.en.md`](ESSENTIAL.en.md) | 5-minute summary and handover |
| [`docs/PRD.en.md`](docs/PRD.en.md) | What and why |
| [`docs/ARCHITECTURE.en.md`](docs/ARCHITECTURE.en.md) | How: pipeline, name resolution rules, **pitfalls** |
| [`CLAUDE.en.md`](CLAUDE.en.md) | Working rules for coding agents (the loaded source is the Korean `CLAUDE.md`) |

## License

MIT, see [`LICENSE`](LICENSE)
