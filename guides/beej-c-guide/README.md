# Beej's Guide to C — local copy with Exercises & Projects

Part of the learning bundles in `~/_dev/playground/guides/` — hub:
[`../index.html`](../index.html). Sibling: [the Zig bundle](../zig-guide/).
Master document: [`../../Programming & Systems Roadmap v2.md`](../../Programming%20%26%20Systems%20Roadmap%20v2.md)
(at the repository root).

Offline copy of [Beej's Guide to C Programming](https://beej.us/guide/bgc/)
(HTML split edition, downloaded 2026-11-27 as `bgc.zip`) with a locally written
**"Exercises & Projects" section appended to every chapter**, styled after
K.N. King's chapter-end exercise sets and cross-referenced with
the roadmap above.

## Layout

- `bgc/` — the guide, one HTML file per chapter. Open `bgc/index.html` in a browser.
- `bgc/exercises-index.html` — one-page map: every chapter, its drills/exercises/project, time estimate, roadmap link.
- `bgc.zip` — pristine upstream download (re-extract to reset).
- `exercises_data_a.py` / `_b.py` / `_c.py` — all exercise/project content (chapters 2–12, 13–24, 25–41).
- `exercises_practice.py` — the "Good practice" idioms per chapter (`PRACTICE`) and the step-by-step project builds (`STEPS`); merged in by `inject_exercises.py`.
- `c-standards.md` — the industry-standards companion page (C17/C23, CERT C, MISRA, style, tooling). `bgc/c-standards.html` is generated from it by `../build_books.py`; to rebuild only this page run `python3 -B -c 'import build_books; build_books.build_extra()'` from `../`.
- `inject_exercises.py`: inserts or replaces the sections (and their stylesheet) in `bgc/*.html`; re-running with unchanged data produces identical files.
- `exercises_index.py` — regenerates `bgc/exercises-index.html` from the data files.

## Editing / regenerating

```bash
python3 inject_exercises.py   # after editing exercises_data_*.py or exercises_practice.py
python3 exercises_index.py    # after editing data or chapter titles
```

## Conventions used in the added sections

- **Drills** — minutes each, do them all.
- **Exercises** — one sitting each.
- **⭐ Project** (key chapters) — MVP list, extensions, and done-when criteria,
  with a time estimate and the roadmap stage it belongs to.
- Chapters marked *stretch/optional* are light-touch; the core path is chapters 2–24.
- No solutions included — per roadmap rule #6, bring attempts for review instead.
- Standard build line repeated in every section:
  `cc -std=c17 -Wall -Wextra -Wpedantic -g -fsanitize=address,undefined ...`

Running threads to be aware of (deliberate spiral, King-style):
converter (ch. 3) → function refactor (ch. 4) → globals hunt (ch. 13);
hexview (ch. 9) → CLI flags (ch. 18);
dynarray (ch. 12) → const audit (ch. 16) → library split (ch. 17) → opaque type (ch. 35);
contact book (ch. 20) → persistence (ch. 21) → enum menu (ch. 22);
bitset (ch. 24) feeds Huffman (roadmap #7); BMP tool (ch. 37) closes the loop with hexview.

Guide content © Brian "Beej" Hall, used per the terms on his site; exercise
content is locally written for personal study.

## Styling

Every page uses the shared stylesheet `../assets/guide.css` (Literata for text, Inter for headings, JetBrains Mono for code; fonts bundled in `../assets/fonts/` under the SIL Open Font License). The upstream pages get it linked by `python3 ../apply_theme.py`; re-run that after re-extracting or replacing the upstream HTML.
