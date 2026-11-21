# Playground

Testing ground for C and Zig learning projects. Each project lives in
its own directory — `src/c/<name>` for C, `src/zig/<name>` for Zig —
and is built, run, and tested by name. `make` is the front door for
both languages.

## Project Structure

```text
.
├── bin/                    # Compiled C executables (one per project)
├── include/                # Shared C header files
├── libs/                   # Shared C library/configuration headers
│   └── constraints.h       # Default resource constraint definitions
├── src/
│   ├── c/                  # C projects: one directory per project
│   │   └── constraints_demo/
│   │       ├── main.c
│   │       └── constraints.h
│   └── zig/                # Zig projects: dir with a main.zig each
│       └── demo/
│           └── main.zig
├── templates/              # Boilerplate for `make new` (C)
│   ├── main.c
│   └── constraints.h
├── constraints.sh          # Memory constraint testing script (C)
├── Makefile                # Front door: builds/runs both languages
├── build.zig               # Zig build (also usable directly)
├── build.zig.zon
├── LICENSE
└── README.md
```

## Requirements

- GCC, GNU Make, Bash (C projects; `ulimit -v` for constraint tests)
- Zig 0.17.1 (Zig projects, managed via mise)

## Cheat Sheet

```bash
cd ~/_dev/playground

# create a project
make new PROJECT=myapp            # C project in src/c/myapp
make new PROJECT=mytry KIND=zig   # Zig project in src/zig/mytry

# run — the language is detected from the project location
make run PROJECT=myapp
make run PROJECT=mytry

# test
make test PROJECT=myapp           # run under a 64 KB memory limit (C)
make test PROJECT=myapp LIMIT=131072   # custom limit, bytes
make test PROJECT=mytry           # zig tests, scoped to that project

make list      # all projects, grouped by language
make           # build everything (C + Zig)
make clean     # remove bin/, zig-out/, .zig-cache/
```

Edit code in the project's directory, then `make run PROJECT=<name>`
again. Every `.c` file in a C project directory is linked into its
executable; each C project directory is searched first on the include
path, so a project-local header overrides a shared one. The native
Zig commands also work on their own: `zig build`, `zig build run
-Dtry=<name>`, `zig build test` (all Zig projects).

Samples: `make run PROJECT=constraints_demo` (C), `make run
PROJECT=demo` (Zig).

## Resource Constraints (C)

Every C project created by `make new` carries its own `constraints.h`.
Edit it to give a project its own limits:

```c
#define MAX_MEMORY (64 * 1024)
#define MAX_BUFFER (4096)

#define NO_MALLOC 0
```

| Macro | Default | Description |
|---|---:|---|
| `MAX_MEMORY` | 64 KB | Intended application memory budget |
| `MAX_BUFFER` | 4096 bytes | Maximum buffer size |
| `NO_MALLOC` | 0 | Configuration flag for dynamic allocation restrictions |

The shared copy in `libs/constraints.h` provides the same defaults for
projects without their own file. Include the header in your source
files:

```c
#include "constraints.h"
```

**Note:** These macros do not automatically enforce memory limits. `MAX_MEMORY` is a configuration constant, and `NO_MALLOC` requires implementation in the application. The shell script independently applies a virtual memory limit to the process.

## Zig Notes

`zig build` caches the build configuration, so Zig projects are
discovered automatically: adding or removing a directory under
`src/zig/` is picked up on the next build without extra steps. When
you remove a Zig project, its stale executable may linger in
`zig-out/bin/`; delete it manually or run `rm -rf zig-out`.

## Compiler Configuration

C flags (edit in the Makefile):

```makefile
-Wall -Wextra -std=c11 -O2
```

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
