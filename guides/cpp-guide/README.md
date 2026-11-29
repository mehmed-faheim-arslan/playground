# Modern C++ for C Programmers (exercises and projects)

Part of the learning bundles in `~/_dev/playground/guides/`. Hub:
[`../index.html`](../index.html). Siblings: [C](../beej-c-guide/),
[Zig](../zig-guide/), [Rust](../rust-guide/). Master document:
[`../../Programming & Systems Roadmap v2.md`](../../Programming%20%26%20Systems%20Roadmap%20v2.md).

A locally written C++23 book for people who learned C first, following the approach of
Beej's guides. Every one of its 34 chapters has "Good practice" (Avoid/Prefer) and "Industry standard"
boxes and ends with **Drills → Exercises →
⭐ Project** (MVP / Extensions / Done when / Time / Roadmap link).

## Layout

- `book/index.html`: **start here** (contents, with each chapter's project).
- `book/NN-*.html`: chapters (generated; don't edit).
- `book/projects.html`: the catalog. The book's ladder, every roadmap §12
  project with its C++ angle, C++ flagship projects, and the §12.4–12.7
  hardware/signal projects through a C++ lens.
- `book/map.html`: a one-page map of drills, exercises and projects per chapter.
- `src/*.md`: **the source.** Edit these.

## Editing / regenerating

```bash
cd ..                         # guides/
python3 build_books.py cpp    # Markdown -> book/*.html
python3 verify_books.py cpp   # compile every complete code block with g++ -std=c++23
```

Authoring conventions are in the docstring of `../build_books.py`
(callouts `:::why/:::watch/:::tip/:::beej`, code tags `cpp` / `cpp-err` /
`cpp-frag` / `cpp-nocheck`, and `## Exercises & Projects` boxing).

## The project ladder

port journal → fortune++ → receipt → minitest → baseconv++ (#1) → cal++ →
stats → inplace → fmtpara → life++ (#4) → datekit → raii-kit → strbuf →
treemap (#5) → matrix → jsonvalue → jsonparse (#10) → ledger → mat → genalgo →
units → wordfreq++ → minisearch → vec (#5) → exprlang → dupefind (#8) →
hexview++ (#2/#15) → CMake → zstream++ → pgrep++ (§12.2) → microbench (§12.3) →
ubhunt → hexview++ 1.0 → CHIP-8 (#11).

For a future rewrite in progress, `BOOK_SRC=dir` (both scripts) and `BOOK_OUT=dir`
(the builder) work on another source folder without touching `book/`.

No solutions are included (roadmap rule #6).
