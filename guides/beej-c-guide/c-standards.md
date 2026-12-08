# C Standards and Conventions

Beej's guide teaches the language. This page is the professional layer on
top: which standards C code is written against in industry, how it's
formatted and checked, which rules safety- and security-critical teams
follow, and the conventions a reviewer expects. The table at the end maps
each topic to the Beej chapter where it first applies.

## The language standard

C is defined by ISO/IEC 9899. The versions you'll meet:

| Standard | Year | Notes |
|---|---|---|
| C89/C90 | 1989 | "ANSI C"; still the target of some embedded compilers |
| C99 | 1999 | `//` comments, `stdint.h`, `bool`, designated initializers, VLAs |
| C11 | 2011 | `_Static_assert`, `_Generic`, threads and atomics, anonymous structs |
| C17 | 2018 | bug-fix release of C11; what this roadmap compiles with (`-std=c17`) |
| C23 | 2024 | `bool`/`true`/`false`/`nullptr`/`static_assert` as keywords, `constexpr` objects, `typeof`, `#embed`, `[[attributes]]`, `0b` literals, `'` digit separators |

GCC 15 and later default to `-std=gnu23`. Professional rule: **always pass
the standard explicitly** (`-std=c17` or `-std=c23`, without `gnu` unless
you need GNU extensions), so the code means the same thing on every
compiler.

On Unix, most programs also target **POSIX** (IEEE Std 1003.1, latest
revision 2024) for files, processes, sockets and threads. Request it
explicitly with a feature-test macro before any include:
`#define _POSIX_C_SOURCE 200809L`.

## Style guides and formatting

There's no single C style. The widely used ones:

| Style | Used by | Signature |
|---|---|---|
| **Linux kernel coding style** | Linux, many systems projects | tabs (8 wide), 80-column preference, braces K&R style, few typedefs, `checkpatch.pl` checks it |
| **GNU Coding Standards** | GNU projects | 2-space indent, braces on their own line, also covers CLI and release conventions |
| **BSD style(9)** | FreeBSD/OpenBSD | tabs, K&R braces, very precise rules |
| **BARR-C:2018** | embedded industry | Barr Group's embedded C standard, designed to reduce bugs and compatible with MISRA |

Pick one, then let a tool enforce it: `clang-format` with
`BasedOnStyle: LLVM` (or a kernel-style config) and `IndentWidth`,
`ColumnLimit`, `BreakBeforeBraces` set to your choice, run with
`clang-format --dry-run --Werror` in CI.

## Naming and identifier rules

- Functions and variables: `snake_case`. Macros and enum constants:
  `ALL_CAPS`. Types: `snake_case` structs (`struct dynarray`), optionally
  with a typedef.
- **Prefix every public symbol of a library** (`ds_vec_push`, `hv_dump`). C
  has one global namespace, so prefixes are how libraries avoid collisions.
- **Reserved identifiers you must not define** (CERT **DCL37-C**): names
  starting with an underscore and an uppercase letter (`_Foo`) or with two
  underscores (`__foo`), file-scope names starting with an underscore
  (`_foo`), and (in POSIX) names ending in `_t`. (A double underscore
  *anywhere* in a name is reserved only in C++.) Many
  codebases use `_t` for their own typedefs anyway; know that it's
  technically reserved.
- Header guards (`#ifndef MYLIB_VEC_H` / `#define` / `#endif`) are standard;
  `#pragma once` is non-standard but supported by every major compiler.
- `static` for everything not needed outside its file; one header per module
  exposing only the public API (the opaque-pointer pattern from Beej's
  incomplete-types chapter).

## Safety and security standards

| Standard | Domain | What it gives you |
|---|---|---|
| **SEI CERT C Coding Standard** | security | rules and recommendations with IDs, used in secure-code audits and by static analyzers |
| **MISRA C:2023** | safety-critical (automotive, aerospace, medical, rail) | a restricted subset of C with mandatory/required/advisory rules and a formal deviation process |
| **NASA/JPL "Power of Ten"** (Holzmann, 2006) | mission-critical | ten rules: simple control flow (no `goto`, no recursion), fixed loop bounds, no dynamic allocation after initialization, short functions, at least two assertions per function, smallest scope for data, check every return value, limited preprocessor use, restricted pointer use, all warnings on with static analysis daily |
| **MITRE CWE Top 25** | security | the most dangerous weakness classes; out-of-bounds write/read, use-after-free and integer overflow are perennial C entries |

The CERT C rules you'll apply most often:

| ID | Rule |
|---|---|
| INT30-C | ensure that unsigned integer operations do not wrap |
| INT32-C | ensure that operations on signed integers do not result in overflow |
| ARR30-C | do not form or use out-of-bounds pointers or array subscripts |
| STR31-C | guarantee that storage for strings has sufficient space for character data and the null terminator |
| EXP33-C | do not read uninitialized memory |
| MEM30-C | do not access freed memory |
| MEM31-C | free dynamically allocated memory when no longer needed |
| ERR33-C | detect and handle standard library errors |
| FIO42-C | close files when they are no longer needed |

## Compiler warnings, static analysis, hardening

```sh
# warnings the team keeps at zero (CI adds -Werror)
-Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wsign-conversion -Wstrict-prototypes
-Wmissing-prototypes -Wformat=2 -Wcast-align -Wnull-dereference -Wdouble-promotion -Wvla
# debug and test builds
-g -fsanitize=address,undefined
# release hardening (OpenSSF Compiler Options Hardening Guide)
-O2 -D_FORTIFY_SOURCE=3 -fstack-protector-strong -fstack-clash-protection -fcf-protection=full
```

Static analyzers in common use: GCC's `-fanalyzer`, the Clang Static
Analyzer (`scan-build make`), `cppcheck`, `clang-tidy` with the `cert-*` and
`bugprone-*` checks; Frama-C and CBMC for formal verification; Coverity and
PVS-Studio commercially. MISRA projects run a MISRA checker and keep a
written record of every deviation.

## Testing and debugging

- Unit-test frameworks: **Unity** (common in embedded), **CMocka**, **Check**,
  **Criterion**; run through `ctest` or a `make test` target.
- Every bug fix gets a regression test. Parsers and decoders get a fuzzer
  (libFuzzer or AFL++) and run under ASan/UBSan.
- `gdb` (with `watch` and `bt`), Valgrind (`memcheck`, `massif`), `rr` for
  record-and-replay debugging, `strace`/`ltrace` for system and library calls.

## Command-line tool conventions

The roadmap's tools (hexview, wc, cut, sort...) should behave like real Unix
tools:

- Follow the **POSIX Utility Syntax Guidelines** (`getopt`: `-a -b` equals
  `-ab`, `--` ends options); GNU-style `--long` options with `--help` and
  `--version` are expected on Linux.
- Output to stdout, diagnostics to stderr prefixed with the program name
  (`hexview: cannot open 'x': No such file or directory`).
- Exit status 0 on success, 1 on failure, 2 for usage errors (the convention
  `grep` and `diff` use).
- Colour only when `isatty(STDOUT_FILENO)` is true and the `NO_COLOR`
  environment variable is unset.
- Ship a man page for anything you install (written in `mdoc` or generated
  with `scdoc`).

## Builds, documentation, releases

- **Make** for small projects (keep to POSIX make features if portability
  matters), **CMake** or **Meson** for larger ones, `pkg-config` for
  dependencies. Support `PREFIX` and `DESTDIR` in install rules (GNU Coding
  Standards).
- Document public headers with **Doxygen** comments: preconditions,
  ownership ("caller frees"), thread safety, error returns.
- Version libraries with **Semantic Versioning** and a matching shared-library
  **SONAME**; keep a `CHANGELOG.md`; use Conventional Commit messages and
  `SPDX-License-Identifier` lines at the top of each file.

## A code-review checklist for C

1. Builds warning-free with the flag set above; sanitizer-clean tests.
2. Every return value of a library call is checked (ERR33-C), including `malloc`, `fopen`, `fread`, `printf` where it matters.
3. Every allocation has exactly one owner and one free on every path; documented in the header.
4. Every array index and pointer offset is provably in bounds (ARR30-C); sizes use `size_t`.
5. Integer arithmetic can't overflow or wrap unexpectedly (INT30-C, INT32-C); conversions are explicit.
6. Strings always have room for the terminator (STR31-C); no `strcpy`/`sprintf`/`gets`.
7. No reads of uninitialized memory (EXP33-C); structs zero-initialized where it matters.
8. `const` on every pointer parameter that isn't written through.
9. Public symbols prefixed; everything else `static`.
10. Formatted with the project's `clang-format`; tests added for the change.

## Where each topic applies in Beej's guide

| Beej chapter | Apply |
|---|---|
| 2 Hello, World! | pass `-std=c17` and the warning set from the start |
| 3 Variables and Statements | EXP33-C: always initialize; INT32-C: signed overflow is undefined |
| 5, 11, 23 Pointers I–III | ARR30-C: bounds; const-correct pointer parameters |
| 7, 21 Strings I–II | STR31-C: room for the terminator; avoid `strcpy`, `strcat`, `sprintf`, `gets` |
| 9 File Input/Output | ERR33-C: check every call; FIO42-C: close files on every path |
| 12 Manual Memory Allocation | MEM30-C, MEM31-C: no use after free, no leaks; ownership documented |
| 14–15 Types II–III, 37 Fixed Width Integer Types | INT30-C/INT32-C; explicit conversions with `-Wconversion` |
| 17 Multifile Projects | library prefixes, `static` by default, header guards, DCL37-C reserved names |
| 18 The Outside Environment | CLI conventions: options, stderr, exit codes |
| 19 The C Preprocessor | parenthesize macro bodies and arguments; prefer `static inline` functions and `enum` constants over macros |
| 39–40 Multithreading, Atomics | data races are undefined behaviour; run TSan; CERT's CON rules |

## Exercises & Projects

### Drills

- Compile a previous project with `-std=c17`, then `-std=c23`, then `-std=gnu23`. Note any differences in warnings.
- Run `gcc -fanalyzer` and `cppcheck --enable=all` on your hexview. Fix or justify each finding.
- Find three reserved identifiers (DCL37-C) in code you've written or read, and rename them.
- Check your hexview against the CLI conventions above: does it print errors with the program name? Exit 2 on usage errors?
- Read the ten Power of Ten rules in Holzmann's original paper (search "The Power of Ten: Rules for Developing Safety Critical Code").

### Exercises

1. Write a `.clang-format` in kernel style and one in LLVM style; format the same file both ways and decide which you prefer.
2. Add the full warning set and `-Werror` to the playground Makefile's strict target, and fix every warning in your C projects.
3. Rewrite your dslab's dynamic-array header with Doxygen comments documenting ownership and error returns; generate the HTML.
4. Audit your contact-book project (Beej ch. 20–22 projects) against the CERT rules in the table; write the findings as a short report.
5. Apply the Power of Ten rules to your Brainfuck interpreter: fixed tape, bounded loops, assertions, no allocation after start.

### ⭐ Project: Standards audit of your C portfolio

- **Time:** 1 week.
- **Roadmap:** §12.8 "Making a project hire-worthy".
- **Teaches:** the professional C toolchain and conventions.
- **MVP:**
  - Pick two finished C projects (hexview and Huffman are natural choices).
  - Explicit `-std=c17`, the warning set, `-Werror` in a CI build; ASan/UBSan test job; `scan-build` or `-fanalyzer` job.
  - `clang-format` config and check; SPDX headers; CHANGELOG; man page for the CLI; POSIX-style option parsing and exit codes.
  - A short `QUALITY.md`: which CERT rules you checked and how.
- **Extensions:**
  - Fuzz the Huffman decompressor with AFL++ or libFuzzer for an hour; add every crash as a regression test.
  - Run a MISRA C checker (cppcheck's MISRA add-on works for a subset) and record deviations with reasons.
- **Done when:** CI is green from a fresh clone, and you can defend every suppressed warning in review.
