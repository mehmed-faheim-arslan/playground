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
play debug wordcount        # build and open in gdb (rust-gdb for Rust)
play limit wordcount        # run under the limits in its constraints file

play list                   # all projects, grouped by language
play build [name]           # build one project, or all
play clean                  # remove bin/, zig-out/, .zig-cache/, Rust target/
mise tasks                  # every task; `mise run <task> --help` for details
```

Project names are unique across languages, so `run`, `test`,
`debug` and `limit` need only the name. mise completes task arguments in your
shell once its completions are set up (`mise completion --help`).

`make` still works as a thin wrapper for the same tasks:
`make new PROJECT=<name> KIND=<lang>` (default `KIND=c`), `make
run|test|debug|limit PROJECT=<name>`, `make list`, `make clean`. The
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
| C | `main.c`, `words.c`, `words.h`, `tests/basic_test.c` |
| C++ | `main.cpp`, `words.cpp`, `words.hpp`, `tests/basic_test.cpp` |
| Zig | `main.zig` (with a `test` block) |
| Rust | `Cargo.toml`, `build.rs`, `src/main.rs` (with a `#[cfg(test)]` module) |

Every project also gets `constraints` and a README skeleton (spec, build
and run, test plan, lessons learned). The starter counts space-separated words in the
first argument (default `"hello world"`) and prints the memory budget.
The tests cover repeated spaces, empty input and `MAX_BUFFER <= MAX_MEMORY`.
The generated README walks through adding tab support with a failing test. `{{name}}` in a template is replaced with the project name;
because of that, the template folders themselves are not buildable.

## Per-language notes

| Language | Project layout | `play test` | Native commands |
|---|---|---|---|
| C | every `*.c` is linked; `-std=c17` and the C guide's warning set | builds every `*.c` except `main.c`, plus `tests/*.c`, and runs it | — |
| C++ | every `*.cpp` is linked; `-std=c++23` and the C++ book's warnings | as C, with `*.cpp` | — |
| Zig | `main.zig` (+ any files it imports) | `zig build test -Dtry=<name>` | `zig build run -Dtry=<name>` from the root |
| Rust | a normal Cargo package | `cargo test` | `cargo run`, `cargo test` inside the project |

For C and C++ the project directory is first on the include path, then
`include/` at the root (create it when you have headers to share
between projects). A C/C++ test is a
program with its own `main()` that exits non-zero on failure.

## Debugging

Every project builds for debugging by default, so bugs show up where
they happen rather than as wrong output later:

| Language | `play run` / `test` / `debug` build | What a bug looks like |
|---|---|---|
| C, C++ | `-O0 -g3 -fno-omit-frame-pointer -fsanitize=address,undefined` | AddressSanitizer stops at the bad read/write (out of bounds, use after free, double free) with file:line; LeakSanitizer reports leaks at exit; undefined behaviour (signed overflow, null deref, bad shift) stops the program with a stack trace |
| Zig | `Debug` mode (the `zig build` default) | safety checks panic on overflow, out-of-bounds and `unreachable`, with a stack trace |
| Rust | Cargo's `dev` profile | overflow and bounds checks panic, with a backtrace (`RUST_BACKTRACE=1`) |

- **Warnings.** C uses the C guide's set (`-Wall -Wextra -Wpedantic
  -Wshadow -Wconversion -Wsign-conversion -Wstrict-prototypes
  -Wmissing-prototypes -Wformat=2 -Wcast-align -Wnull-dereference
  -Wdouble-promotion -Wvla`, see `guides/beej-c-guide/c-standards.md`);
  C++ uses the C++ book's (`-Wall -Wextra -Wpedantic -Wconversion`).
  Treat every warning as a bug to fix.
- **gdb.** `play debug <name> [-- args]` builds and opens the program
  in gdb (`rust-gdb` for Rust, which prints `Vec`, `String` and friends
  readably). Start with `break main`, `run`, `next`, `step`,
  `info locals`, `print <expr>`, `bt`. `-g3` keeps macros, so
  `print MAX_MEMORY` works in C and C++. Leak checks are off under the
  debugger (LeakSanitizer cannot run there); `play run` still does them.
- **Loud failures.** `mise.toml` sets `UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1`
  (undefined behaviour stops the program and fails the test instead of
  printing and carrying on) and `RUST_BACKTRACE=1`. These apply to every
  `play` command, and to `cargo` and your binaries in any shell where
  mise is active.
- **Editor.** C/C++ builds (and `play new`) write
  `src/<lang>/<name>/compile_commands.json`, so clangd in any editor
  uses the same standard, warnings and constraint macros as the build;
  without it `MAX_MEMORY` would show as undeclared. It is git-ignored.
  Zig and Rust need nothing extra: zls reads `build.zig`, and
  rust-analyzer reads each project's `Cargo.toml`.
- **Speed.** `play limit` builds C and C++ optimised (`-O2 -g`, no
  sanitizers) when you want to see real performance.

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
├── mise.toml            # pinned toolchains (Zig, Rust), debugging environment
├── mise-tasks/          # the commands: new, run, test, debug, limit, build, list, clean, install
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
- C builds were `-std=c11 -Wall -Wextra -O2`: optimised, no debug
  info, no sanitizers. They are now debug builds with the C guide's
  flags (see Debugging); `play limit` keeps an optimised build.
- The existing projects (`conv`, `constraints_demo`, `demo`) are
  migrated.

## Zig Notes

`zig build` caches its configuration; new or removed directories
under `src/zig/` and edits to a project's `constraints` file are
picked up on the next build. A removed project's executable may linger
in `zig-out/bin/` until `play clean`.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
