# Modern C++ for C Programmers (exercises and projects)

Part of the learning bundles in `~/_dev/playground/guides/`. Hub:
[`../index.html`](../index.html). Siblings: [C](../beej-c-guide/),
[Zig](../zig-guide/), [Rust](../rust-guide/). Master document:
[`../../Programming & Systems Roadmap v2.md`](../../Programming%20%26%20Systems%20Roadmap%20v2.md).

A locally written C++23 book for people who learned C first, following the approach of
Beej's guides. Every one of its 21 chapters ends with **Drills → Exercises →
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

fortune++ → conv++ (#1) → calc → wordfreq → Rational → hexview++ (#2) →
Vec (#5) → BST map → BigInt → Vec<T>/RingBuffer → Units → minisearch →
logscope → JSON (#10) → exprlang → dupefind (#8) → Ray Tracing in One
Weekend (#14b) → thread pool + parallel grep (§12.2) → microbench (§12.3) →
CHIP-8 (#11).

No solutions are included (roadmap rule #6).
