
# Playground

Testing ground for c projects. Each learning project lives in its own
directory under `src/` and is built, run, and memory-tested by name.

## Project Structure

```text
.
├── bin/                    # Compiled executables (one per project)
├── include/                # Shared project header files
├── libs/                   # Library and configuration headers
│   └── constraints.h       # Resource constraint definitions
├── src/                    # One directory per project
│   ├── constraints_demo/
│   │   └── main.c
│   └── <your-project>/
│       └── main.c
├── templates/
│   ├── main.c              # Boilerplate for `make new`
│   └── constraints.h       # Per-project limits for `make new`
├── constraints.sh          # Memory constraint testing script
├── Makefile
├── LICENSE
└── README.md
```

## Requirements

- GCC
- GNU Make
- Bash
- Linux or an environment supporting `ulimit -v`

## Cheat sheet

```bash
cd ~/_dev/c/playground

make new PROJECT=myapp                  # create src/myapp/ (main.c + constraints.h)
make run PROJECT=myapp                  # build & run it
make test PROJECT=myapp                 # run with a 64 KB memory limit
make test PROJECT=myapp LIMIT=131072    # run with a custom limit (bytes)
make list                               # show all projects
make                                    # build everything
make clean                              # remove bin/
```

Edit code in `src/myapp/` (every `.c` file in the folder is linked into
the executable), then `make run PROJECT=myapp` again. To try the
sample: `make run PROJECT=constraints_demo`.

## Building

Build every project:

```bash
make
```

Executables are generated in `bin/<project>`.

Build one project (as a side effect of `make run`):

```bash
make bin/hello
```

## Usage

Run a project:

```bash
make run PROJECT=hello
```

Run a project with a memory constraint (default: 64 KB virtual memory limit):

```bash
make test PROJECT=hello
```

Override the limit (bytes):

```bash
make test PROJECT=hello LIMIT=131072
```

You can also specify a custom memory limit in bytes:

```bash
./constraints.sh ./bin/hello 131072
```

This example sets a 128 KB virtual memory limit.

If no memory limit is specified, `constraints.sh` defaults to 1 MB.

List all projects discovered under `src/`:

```bash
make list
```

A directory under `src/` counts as a project when it contains `.c`
files. All `.c` files in the directory are compiled and linked into a
single executable named after the directory. Each project directory is
searched first on the include path, so a project-local header overrides
a shared one with the same name.

## Resource Constraints

Every project carries its own `constraints.h` (created by `make new`).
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

## Clean

Remove all generated executables:

```bash
make clean
```

## Compiler Configuration

The default compiler flags are:

```makefile
-Wall -Wextra -std=c11 -O2
```

You can modify these in the Makefile.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
