# PRD: Tableau-Field-Map

[한국어](PRD.md) · **English**

## Goal

Let people trace, on one screen, **how each calculated field scattered across a Tableau workbook (`.twbx`) is built up from the source columns**. Show a **lineage pipeline** rather than a field list, and on top of it expose how fields are reused so the tool can **suggest consolidating or renaming calculations**.

Problems observed in the reference workbook (internal, not public):

- Calculations and parameters are scattered across sheets and dashboards
- Calculations nest in many layers (source column → … → sheet)
- There are many pairs with formula similarity of 0.88 or more, so there is a lot of room to merge or parameterize them
- Conversely, a handful of hub calculations are reused by a great many formulas

Tableau Desktop does not show the upstream and downstream lineage of a single field. Today a person has to follow it by eye to answer "what breaks if I change this?".

## Users

The person who maintains the workbook (the author), and a teammate who inherits it for the first time. Both can use Tableau Desktop but do not know the workbook's internal XML. The output must be readable **in a browser, without Tableau**.

Four situations it is used in:

1. **Impact analysis**: before changing a calculation, check what hangs off it downstream
2. **Handover**: a design document that travels with the workbook
3. **Training**: a teammate follows the flow dashboard → sheet → calculation → source column on their own
4. **Cleanup**: find duplicate or unused calculations to merge or delete

## Core features

1. **Lineage graph**: pick one field and draw its upstream (what it is built from) down to the source columns, in layers from left to right. Downstream goes as far as sheets and dashboards but is limited to the chosen dashboard, because a source column with a huge number of downstream sheets is unreadable if everything is drawn. The graph is cut at 120 nodes and says so when it is cut.
2. **Meaning notes**: clicking a node shows the formula source together with a one-line note on what the calculation does (written in Korean). Claude writes the draft and a person reviews it; unreviewed notes carry a **draft badge** so they are not mistaken for settled fact.
3. **Merge candidates**: normalize formulas and list pairs that match exactly or have similarity of 0.88 or more. It points out **patterns that one parameter can replace**: pairs that differ only in a suffix, `(+)/(-)` sign splits, and pairs that differ only in period.
4. **Reuse and unused check**: use fan-in (how many formulas reference this field) to tell hubs from leaves. A field that no sheet uses and no formula references is collected separately as an **unused candidate**.
5. **Naming check**: point out fields that break away from a prefix family already present in the workbook, and fields that kept their default name.
6. **Two outputs**: `map.html` (interactive) and `map.md` (changes trackable with git diff). Both are rendered from the same JSON.

## Out of scope (v1)

- **Modifying the workbook**: the tool is read-only. Merges and renames are *suggestions* only, and it never rewrites the `.twb`. Automatic edits are hard to undo, and there is no way to verify what would break when Tableau saves the file again
- **Connecting to Tableau Server/Cloud**: it only accepts local `.twbx` files. Server integration belongs to a separate private tool in the same family
- **Reading `.hyper` data values**: it deals with schema and formulas only. It never touches actual data rows
- **Calling an LLM from the code**: the CLI uses only the stdlib and asks for no API key. Draft notes are filled in by a Claude session
- **Analyzing layout inside a sheet**: shelves and the marks card are not covered, only "this sheet uses this field"
- **Cross-workbook analysis**: one workbook at a time

## Success criteria

Only measurable things are listed.

| Criterion | How it is judged |
|---|---|
| Parsing accuracy | Reproduces the measured values of the public sample pinned in `examples/*.fixture.json` (node count per kind, max depth, zero cycles) |
| No hallucination | `unresolved` field references are 0. If not, the tool prints the list and fails. It never guesses to connect things |
| Merge candidate validity | At least the minimum number of pairs pinned in the fixture are found, and pairs that differ only in a suffix really show up in the list |
| Impact accuracy | The upstream and downstream of one sample calculation match what Tableau Desktop shows (one case compared by eye) |
| Reusability | Passing a different `.twbx` as the argument works with no code changes |

## Design

- The tone of an **analysis tool** used every day. Data density first, no marketing tone
- Three panes: left (searchable list) / top right (graph) / bottom right (formula, description, suggestions)
- Node color distinguishes only the five kinds (source column, parameter, calculation, sheet, dashboard). Layers are read by position, not by color
- **Never hide how strong the evidence is.** Merge candidates (strong) and rename suggestions (weak: default names rarely survived in the reference workbook) are not shown with the same confidence. Unreviewed descriptions carry a draft badge
