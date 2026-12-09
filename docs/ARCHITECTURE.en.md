# Architecture

[한국어](ARCHITECTURE.md) · **English**

## Directory layout

```
<repo folder>/
├── twbmap.py            # everything: parse → graph → analyze → render (single file)
├── template.html        # single-file SVG viewer (no external libraries or CDN). JSON is injected into __DATA__
├── test_twbmap.py       # assert-based. Workbook measurements live in examples/*.fixture.json (public sample)
├── descriptions.json    # per-field descriptions in Korean (Claude draft + human review): gitignored
├── examples/            # public sample workbook (.twb, cleaned) and fixture: the only commit exception
├── NOTES.local.md       # what was learned about a reference workbook: gitignored
├── docs/
│   ├── PRD.md           # what and why (English: PRD.en.md)
│   └── ARCHITECTURE.md  # how (English: ARCHITECTURE.en.md)
├── README.md            # public repo front page (English). Korean is README.ko.md
├── LICENSE              # MIT
├── CLAUDE.md            # working rules (the source of truth, in Korean; English: CLAUDE.en.md)
├── ESSENTIAL.md         # cold-start 5-minute summary and handover (English: ESSENTIAL.en.md)
├── .gitignore           # workbooks, descriptions.json, *.local.*, out/, map.*: blocks leaks of internal names
└── out/                 # map.json / map.md / map.html (gitignored)
```

The code is not split into modules. The pipeline is a straight line `parse → analyze → render`, so splitting only adds imports. On 2026-09-19 we **decided not to split**: `twbmap.py` is 415 lines, and line count is not a split trigger. If a reason to split ever appears, it should be a real need such as "reuse the parser on its own", not length.

The one exception is `template.html`. Putting 753 lines of HTML and JS inside a Python string would make it impossible to edit.

## Pipeline

```
.twbx (zip)
   │  zipfile: extract just the one inner .twb (the .hyper is never opened)
   ▼
.twb (XML, a few MB)
   │  xml.etree.ElementTree
   ▼
{nodes, edges, analyses}          ← single source of truth. Every renderer sees only this
   │                    ▲
   │                    └── descriptions.json (descriptions merged in)
   ├── json.dumps    → out/map.json
   ├── render_md     → out/map.md
   └── html_payload  → out/map.html  (substitutes __DATA__ in template.html)
```

Dependencies are **all stdlib**: `zipfile`, `xml.etree.ElementTree`, `re`, `json`, `difflib`, `collections`, `argparse`, `unicodedata`.

The CLI conventions follow the CLI of a private tool in the same family: `argparse`, `main(argv) -> int`, and exit code `0` success / `1` input or environment error / `2` unresolved references present (the same slot as tabctl's `2` = gate rejected).

## Node and edge model

Five node kinds:

| Kind | Source |
|---|---|
| `source` | a `column` with no `calculation` child, plus `metadata-record/local-name` |
| `param` | a `column` in the `Parameters` data source |
| `calc` | a `column` that has a `calculation` child |
| `sheet` | `worksheets/worksheet/@name` |
| `dashboard` | `dashboards/dashboard/@name` |

The per-kind counts of the public sample are in `examples/salesforce-opportunities.fixture.json`.

Three edge kinds:

| Edge | Source |
|---|---|
| `calc → referenced field` | scan the formula with the regex `\[[^\]\[]+\]` to pull out references |
| `sheet → field` | the sheet's `datasource-dependencies/column` |
| `dashboard → sheet` | when a dashboard's `zone/@name` matches a sheet name |

The viewer has two modes. **Lineage** draws only the lineage of the chosen field, up to 120 nodes (upstream always goes all the way; downstream goes as far as sheets and dashboards but is limited to the chosen dashboard's scope). **Full map** draws, in one go, the `calc`, `param` and `source` nodes inside the scope of one chosen dashboard (`scopeOf`) together with that dashboard and its sheets. Drawing a whole workbook with several dashboards blends everything into one unreadable lump, so the full map is always anchored to a single dashboard. When there are many layer-0 nodes, leaving them in one column makes a tall ribbon and drops the fit scale below 0.1, so a layer wraps to a new column every 30 rows (nodes in the same layer have no edges between them, so no lines get tangled).

Selecting a field from any path (a graph node, the left list, a field name in another tab) leaves the full map and shows the lineage. Mode switching happens in exactly one place, `setFull()`, so the button state never disagrees with the real state.

**Panning calls `setPointerCapture` only after 3px of movement.** Capturing on `pointerdown` retargets `click` to the `<svg>`, so it never reaches `.node` and node clicks stop working entirely. A human hand moves 1 to 3px between press and release, so this always happens in practice, and a 0px synthetic click does not reproduce it. It actually shipped that way once. `test_pointerdown_does_not_capture` guards against it.

Do not use `<div id="name">`. It collides with the browser's reserved global `window.name` (a string), so `name.innerHTML = ...` is silently ignored in non-strict mode and the tab renders blank. The id is `rename`.

The `layer` is computed by giving nodes with no upstream layer 0 and stacking upward. It was confirmed to have zero cycles in the reference workbook. We **still keep cycle detection**: we do not know what other workbooks look like, and a cycle sends the depth computation into infinite recursion.

## Name resolution rules

The order in which a `[…]` inside a formula is tied to a real field. **Changing the order gives wrong answers.**

1. `[DS].[field]`: catch cross-data-source references **first**. If this is handled later, `[Parameters]` is mistaken for a field name
2. A direct `column/@name` in the same data source
3. A `column/@name` in another data source (columns with the same name can exist in several data sources, so look at the home data source first)
4. `metadata-record/local-name`
5. If it still does not resolve, **put it in `unresolved` and report it.** Never make something up

In the reference workbook this order reaches **0 unresolved**.

Korean field-name matching uses NFC normalization plus casefold (the same approach as `fold()` in a private tool of the same family). This prevents the same name from failing to match because of differing jamo decomposition between macOS and Windows.

## Decision: the LLM lives in the harness layer, not in the code

**Decision**: `twbmap.py` does not call any API. It only creates empty slots in `descriptions.json`, and Claude fills them in a session by reading the formula and where it is used.

**Reason**: the CLI stays at zero stdlib dependencies and needs no key. Also, interpreting internal field names carries a real hallucination risk, so a human review gate (the `reviewed` flag) is needed, and generating descriptions automatically inside the code would remove that gate. The description-generation skill of a private tool in the same family has the same structure (draft → human review).

**Trade-off**: you cannot batch-fill the 200-odd fields in one run. They have to be filled in sessions, in priority order starting from the hubs with the highest fan-in.

```json
{ "[Calculation_000000000000000001]": {
    "caption": "Calculation A",
    "desc": "",
    "reviewed": false } }
```

`descriptions.json` is created and merged on every run and is **never committed**: internal field names go into it verbatim.

When regenerating, **never overwrite an existing `desc`.** Only add missing keys. If this breaks, descriptions a person wrote silently vanish.

## Pitfalls (confirmed by measurement)

- **The number of `<calculation>` tags is dozens of times the number of real definitions.** The rest are `<datasource-dependencies>` copies attached to every sheet. Counting with `root.iter('calculation')` inflates everything. Read definitions only from `datasources/datasource/column`
- **The `.hyper` inside a `.twbx` is tens of MB.** Never read it. Extract just the one `.twb` with `zipfile`
- **Parameters live in a separate data source called `Parameters`.** Scanning only the regular data sources drops every parameter
- **Dashboard parameter controls do not show up as sheet dependencies.** That is why it says "unused **candidate**", not "unused". In the reference workbook every unused candidate was a parameter, and they were most likely in use on a dashboard
- **`(copy)` appears only in the internal ID, not in the caption** (it is `(복사본)` in a Korean-locale workbook). Searching for duplicates by caption finds 0. Find duplicates by formula normalization
- **Parameter formulas are constants** (`2.`, `5.`, `FALSE`). If they are not excluded from duplicate detection, parameters with the same value flood the results as false "identical logic" positives
- **A `<column>` with no `calculation` child is also a source column.** Scanning only calculations leaves columns that are not even in the metadata-record as unresolved. Missing this actually left unresolved references behind once
- **The internal name (`@name`) differs from the caption and can even mislead.** A field whose caption is `Ratio_A` may have the internal name `[Other name (copy)_000000000000000002]`. Judging meaning from the internal name gives wrong answers. Always display the **caption**
- **A dashboard `zone` appears more than once.** In the reference workbook, one dashboard had twice as many sheet-name matches as unique sheets. Always collect edges as a set
