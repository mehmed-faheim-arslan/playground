# Playground

Testing ground for learning projects in C, C++, Zig and Rust. Each
project lives in `src/<lang>/<name>/`, is created from
`templates/<lang>/`, and is built, run and tested by name. Every
project carries a `constraints` file whose limits reach its code in
all four languages.

## Setup

```bash
cd ~/_dev/playground
mise install      # pinned toolchains from mise.toml (Zig, Rust)
./play install    # optional: link `play` into ~/.local/bin
```

GCC/G++ (C++23) come from the system. The commands are
[mise tasks](https://mise.jdx.dev/tasks/) in `mise-tasks/`; `play
<task>` is short for `mise run <task>` in this repository and works
from any directory.

## Cheat Sheet

```bash
play new rust wordcount     # src/rust/wordcount/ from templates/rust/
play new c hexdump          # languages: c, cpp, zig, rust

play run wordcount -- -n 3  # build and run; the language is found from the name
play test wordcount         # unit tests
play limit wordcount        # run under the limits in its constraints file

play list                   # all projects, grouped by language
play build [name]           # build one project, or all
play clean                  # remove bin/, zig-out/, .zig-cache/, Rust target/
mise tasks                  # every task; `mise run <task> --help` for details
```

Project names are unique across languages, so `run`, `test` and
`limit` need only the name. mise completes task arguments in your
shell once its completions are set up (`mise completion --help`).

`make` still works as a thin wrapper for the same tasks:
`make new PROJECT=<name> KIND=<lang>` (default `KIND=c`), `make
run|test|limit PROJECT=<name>`, `make list`, `make clean`. The
variable is `KIND`, not `LANG`: `LANG` is the locale variable, which
make reads from your environment and would pass on to every compiler.

### Rules and errors

- Names start with a letter, followed by letters, digits, `-` or `_`.
- `new` refuses a name that already exists in any language, and a
  language other than `c`, `cpp`, `zig` or `rust`.
- `run`, `test` and `limit` on an unknown name print the list of
  existing projects.
- `play test` exits non-zero when a test fails, and a C/C++ project
  without `tests/` is an error rather than a silent pass.

### What `play new` creates

| Language | Files |
|---|---|
| C | `main.c`, `tests/basic_test.c` |
| C++ | `main.cpp`, `tests/basic_test.cpp` |
| Zig | `main.zig` (with a `test` block) |
| Rust | `Cargo.toml`, `build.rs`, `src/main.rs` (with a `#[cfg(test)]` module) |

Every project also gets `constraints` and a README skeleton (spec, build
and run, test plan, lessons learned). The starter program prints the
project's memory budget, and the starter test checks
`MAX_BUFFER <= MAX_MEMORY`, so a new project runs and passes from the
start. `{{name}}` in a template is replaced with the project name;
because of that, the template folders themselves are not buildable.

## Per-language notes

| Language | Project layout | `play test` | Native commands |
|---|---|---|---|
| C | every `*.c` is linked; `-std=c11 -Wall -Wextra -O2` | builds every `*.c` except `main.c`, plus `tests/*.c`, and runs it | — |
| C++ | every `*.cpp` is linked; the C++ book's flags: `-std=c++23 -Wall -Wextra -Wpedantic -Wconversion -g -fsanitize=address,undefined` | as C, with `*.cpp` | — |
| Zig | `main.zig` (+ any files it imports) | `zig build test -Dtry=<name>` | `zig build run -Dtry=<name>` from the root |
| Rust | a normal Cargo package | `cargo test` | `cargo run`, `cargo test` inside the project |

For C and C++ the project directory is first on the include path, then
`include/` at the root (create it when you have headers to share
between projects). A C/C++ test is a
program with its own `main()` that exits non-zero on failure.

## Resource Constraints

Every project has a `constraints` file (template:
[`templates/constraints`](templates/constraints)):

```text
MAX_MEMORY = 16777216   # bytes of virtual memory for the whole process
MAX_BUFFER = 4096       # largest buffer the program should use
NO_MALLOC  = 0          # 1 = promise not to heap-allocate
```

The build turns it into constants your code can read:

| Language | How you read it | Supplied by |
|---|---|---|
| C, C++ | `MAX_MEMORY`, `MAX_BUFFER`, `NO_MALLOC` macros | `-D` flags from `play` |
| Zig | `const constraints = @import("constraints");` → `constraints.max_memory`, `.max_buffer`, `.no_malloc` | `build.zig` |
| Rust | `constraints::MAX_MEMORY`, `MAX_BUFFER` (`usize`), `NO_MALLOC` (`bool`) | the project's `build.rs` |

Each language reads the file itself, so `cargo` and `zig build` see
the same values as `play`. Edits take effect on the next build. A
missing key, an unknown key or a value that is not a whole number
stops the build with an error naming the file, in all four languages;
`NO_MALLOC` must be 0 or 1.

`play limit <name>` is the only part that enforces anything. It runs
the program with `ulimit -v` set to `MAX_MEMORY`. That caps virtual
memory: code, shared libraries, stack and heap. Past the cap,
allocations fail (C `malloc` returns `NULL`, Zig gets
`error.OutOfMemory`, Rust aborts), and the program's exit status
decides PASSED or FAILED. A hello world needs about 3 MiB in C and
Zig, 4 MiB in Rust and 8 MiB in C++, hence the 16 MiB default.
`limit` builds C++ without sanitizers, because AddressSanitizer cannot
start under a memory cap. `MAX_BUFFER` and `NO_MALLOC` are not
enforced; your code and tests are expected to respect them.

The result is one of:

```text
✓ PASSED: exited 0 within the limit
❌ FAILED: exit status 2              # e.g. your code handled malloc returning NULL
❌ FAILED: killed by SIGABRT (exit 134) # e.g. Rust aborting on allocation failure
```

`play limit` exits with the program's status, so it works in scripts.
`play run`, `cargo run` and `zig build run` do not apply the limit;
only `play limit` (or `make limit`) does. Arguments after the name go
to the program, e.g. `play limit hexdump -- big.bin`.

## Project Structure

```text
.
├── mise.toml            # pinned toolchains (Zig, Rust)
├── mise-tasks/          # the commands: new, run, test, limit, build, list, clean, install
│   └── _lib.sh          # shared helpers: project lookup, constraints parsing, C/C++ builds
├── play                 # `play <task>` = `mise run <task>` here, from any directory
├── Makefile             # thin wrapper over the tasks
├── build.zig            # builds the Zig projects (also usable directly)
├── templates/
│   ├── constraints      # copied into every new project
│   ├── README.md        # copied into every new project
│   └── c/ cpp/ zig/ rust/
├── src/<lang>/<name>/   # projects
├── bin/                 # C/C++ executables
└── guides/              # the learning books
```

## Changes From the Old Setup

- C and Zig were the only languages; C++ and Rust are new.
- `constraints.sh`, `libs/constraints.h` and the per-project
  `constraints.h` files are replaced by the per-project `constraints`
  file. `#include "constraints.h"` is no longer needed: the values
  arrive as `-D` flags.
- `make test` used to run C programs under the memory limit; that is
  now `play limit` / `make limit`, and `test` means unit tests in
  every language.
- The old script passed bytes to `ulimit -v`, which takes KiB, so the
  documented 64 KB limit was really 64 MiB. It also reported "PASSED"
  when the program ran out of memory, because it only checked for exit
  code 137. Both are fixed; `LIMIT=` is gone (edit `MAX_MEMORY`).
- The existing projects (`conv`, `constraints_demo`, `demo`) are
  migrated.

## Zig Notes

`zig build` caches its configuration; new or removed directories
under `src/zig/` and edits to a project's `constraints` file are
picked up on the next build. A removed project's executable may linger
in `zig-out/bin/` until `play clean`.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
