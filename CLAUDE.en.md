# CLAUDE.md — Tableau-Field-Map

> English translation of [`CLAUDE.md`](CLAUDE.md). **The Korean file is the source of truth and the one Claude Code loads.** When you change a rule, change both. `test_claude_md_translations_in_sync` catches a mismatch in structure.

A CLI that builds a calculation lineage map for a Tableau workbook (`.twbx`). Cold-start summary: `ESSENTIAL.en.md`. Design background: `docs/PRD.en.md`. Structure: `docs/ARCHITECTURE.en.md`.

## Before you start

1. Read the **"Pitfalls"** section of `docs/ARCHITECTURE.en.md` (titled "함정" in the Korean file). Most wrong answers are written down there.
2. If the work changes any numbers, look at `test_twbmap.py` first. The measured values are pinned as fixtures.

## Run rules (Windows)

```bash
PYTHONUTF8=1 python twbmap.py "<file.twbx>" --out out/
PYTHONUTF8=1 python test_twbmap.py     # expect 15/15 passing. The Stop hook (.claude/hooks/verify-gate.ps1) runs it automatically at session end
```

- It is `python`, not `python3`. `python3` is a Windows Store stub
- Without `PYTHONUTF8=1`, Korean output raises a cp949 `UnicodeEncodeError`

## DON'T

- **Never commit `.twbx` / `.twb` / `.twbr` / `.hyper`.** They embed internal performance data. `.gitignore` blocks them, so never force-add with `-f`
  - **The one exception: `examples/salesforce-opportunities.twb`** (plus the `.fixture.json` with the same name). It is sample data Salesforce provides for building dashboards, not data from a real organization (confirmed by the user on 2026-12-09). It is a cleaned copy with the `.hyper`, the Tableau Cloud site name and the author-id removed, and `.gitignore` allows it with a `!` rule. The original `Summary.twbx` still contains the site name and must never be committed. Do not widen the exception to other files
  (`.twbr` is a recovery file Tableau leaves when it opens a workbook. It is the workbook XML as is, so it is the same size as the original)
- **Never write internal field, sheet or workbook names in tracked files.** That covers code, `CLAUDE.md`, `ESSENTIAL.md`, `docs/` and commit messages.
  When you need an example, use pseudonyms such as `Calculation A` and `Source column X`. Keep the real names only in the gitignored `descriptions.json` and `*.local.*`. Test fixtures use the public sample (`examples/`); if you need to verify an internal workbook, keep that outside the tracked files
- **Never use `git add -A`.** It drags in files `.gitignore` does not know about yet (on 2026-09-19 a `.twbr` did exactly that).
  Name the files and check with `git diff --cached --name-only`
- **Never overwrite an existing `desc` in `descriptions.json`.** Only add missing keys. If this breaks, descriptions a person wrote silently vanish
- **Never present a description with `reviewed: false` as settled fact.** Keep the draft badge
- **Never fill in an unresolved field reference by guessing.** Put it in `unresolved` and report it
- **Never modify the workbook.** This tool is read-only. Merges and renames stop at suggestions
- **Never open the `.hyper`.** It is tens of MB and not needed
- Never add a dependency. The stdlib is enough

## DO

- Cut formula display at 4 lines / 240 characters (the same rule as the catalog renderer of a private tool in the same family)
- Korean field-name matching goes through NFC normalization + casefold
- Mark weak-evidence suggestions as weak. Rename suggestions are like that: in the reference workbook, default names almost never survived
- Before adding renderers, get the content right in `map.md`. Visualization is a problem for after the content is correct
- **Keep `twbmap.py` a single file.** We decided on 2026-09-19 not to split it: the pipeline is linear, so splitting into `parse`/`analyze`/`render` only leaves more files with one call each. Do not use line count as a trigger

## Pitfalls in this codebase (confirmed by measurement)

The full list is in the last section of `docs/ARCHITECTURE.en.md`. The three that go wrong most often:

1. The number of `<calculation>` tags is **dozens of times the number of real definitions**. The rest are per-sheet copies
2. Parameters live in a **separate data source** called `Parameters`
3. Parameter formulas are constants (`2.`, `FALSE`), so if you do not exclude them from duplicate detection a flood of false positives appears

## Commits

- Commit and push **only when the user asks**
- This folder is an **independent repo**: `Soonyeon-Kim/Tableau-Field-Map` (main). Commit from inside this folder
- Push `main` straight to `origin/main`. No branches or PRs
- Do not use a commit message prefix. The repo name is the context
- **Check the staged files by eye before committing.** `.twbx` and `.twbr` hold internal data,
  and a single leak is the end of it:
  ```bash
  git add <files>                       # name the files instead of -A
  git diff --cached --name-only         # confirm there is no workbook, out/, *.local.* or descriptions.json
  ```
