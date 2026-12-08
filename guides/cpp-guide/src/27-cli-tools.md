# Command-Line Tools

## What to expect from this chapter

You have the pieces of a command-line tool: arguments, files, formatted output,
errors. This chapter puts them together the way users expect a Unix tool to
behave: options with `-` and `--`, `--help`, standard input when no file is
given, exit statuses that scripts can rely on, sensible behavior when output
goes to a closed pipe or a full disk, and colors only for humans. Most of the
advice is the same as in the Zig book's chapter 27; the C++ specifics are
`main`'s parameters, how `std::print` reports write errors, and the signal that
usually beats it to it. The project is `hexview++`, the port of the C guide's
hex viewer, which chapter 28 packages with CMake.

## `main`'s arguments

```cpp
#include <print>
#include <span>
#include <string_view>

int main(int argc, char* argv[])
{
    std::span<char*> args{argv, static_cast<std::size_t>(argc)};
    std::println("program: {}", args[0]);
    for (std::string_view arg : args.subspan(1)) {
        std::println("arg: {}", arg);
    }
}
```

`argc` and `argv` are C's. Wrap them in a `std::span` once, at the top, and work
with `std::string_view` arguments from then on: a bounds-checked view instead of
pointer arithmetic, and no `strcmp`. `args[0]` is the program name.

## Parsing options into a struct

There's no option parser in the standard library. Small tools parse by hand;
larger ones use a library (CLI11 and cxxopts are popular, chapter 33). Either
way, parse into a struct, and keep parsing separate from running:

```cpp-frag
struct Options {
    std::optional<std::uint64_t> length;
    std::uint64_t skip = 0;
    bool color = false;
    std::optional<std::string> path;
};

enum class UsageError { help_requested, missing_value, bad_number, unknown_option, too_many_arguments };

std::expected<Options, UsageError> parse_args(std::span<const std::string_view> args)
{
    Options opts;
    bool only_paths = false;
    for (std::size_t i = 0; i < args.size(); ++i) {
        std::string_view arg = args[i];
        if (!only_paths && arg.size() > 1 && arg.starts_with('-')) {
            if (arg == "--") {
                only_paths = true;
            } else if (arg == "-h" || arg == "--help") {
                return std::unexpected{UsageError::help_requested};
            } else if (arg == "-n" || arg == "--length" || arg == "-s" || arg == "--skip") {
                if (++i == args.size()) return std::unexpected{UsageError::missing_value};
                auto n = parse_u64(args[i]);       // std::from_chars, base 0 handled by hand
                if (!n) return std::unexpected{UsageError::bad_number};
                if (arg == "-n" || arg == "--length") opts.length = *n; else opts.skip = *n;
            } else if (arg == "--color") {
                opts.color = true;
            } else {
                return std::unexpected{UsageError::unknown_option};
            }
        } else {
            if (opts.path) return std::unexpected{UsageError::too_many_arguments};
            opts.path = std::string{arg};
        }
    }
    return opts;
}
```

It takes a span of `std::string_view`, not `argv`, so tests can call it with
`std::array<std::string_view, 3>{"-n", "16", "file"}`. The conventions it
implements:

- short options (`-n 16`) and long ones (`--length 16`);
- `--` ends options, so a file named `-weird` can be passed;
- `-h`/`--help` prints usage to **stdout** and exits with status 0;
- usage errors print a short message and the usage line to **stderr** and exit
  with status **2**.

## Input: a file or stdin

Write the processing against `std::istream&` and `std::ostream&` (chapter 26),
so tests can use string streams, and choose the source in one place:

```cpp-frag
int run(const Options& opts)
{
    if (!opts.path || *opts.path == "-") {
        dump(std::cin, std::cout, opts);
        return 0;
    }
    std::ifstream file{*opts.path, std::ios::binary};
    if (!file) {
        std::println(stderr, "hexview: {}: {}", *opts.path, std::strerror(errno));
        return 1;
    }
    dump(file, std::cout, opts);
    return 0;
}
```

`std::cin` is opened in text mode, which on POSIX systems is the same as binary.
Error messages follow the Unix convention `program: file: reason`.

## Output, pipes and full disks

Two things can go wrong with output, and C++'s defaults handle them very
differently.

**A closed pipe.** Run a program that prints a lot through `head`:

```sh
$ ./numbers | head -2
0
1
$ echo ${PIPESTATUS[0]}
141
```

When `head` exits, the next write raises the **SIGPIPE** signal, whose default
action terminates the process silently. 141 is 128 + 13 (SIGPIPE's number).
That's the traditional Unix behavior and usually exactly right for a filter:
the reader is gone, so stop.

If a program ignores SIGPIPE (servers usually do, so a closed connection doesn't
kill them), the write fails instead, and `std::println` reports failures by
**throwing**:

```
terminate called after throwing an instance of 'std::system_error'
  what():  Broken pipe
```

**A full disk.** Output to a full device fails the same way: `./numbers >
/dev/full` ends with `what(): No space left on device`. That one must not be
silent: the output file is incomplete, and a script needs a failure status.

So the robust shape for a tool's `main` is a `try`/`catch` that turns exceptions
into a message and status 1, and leaves SIGPIPE at its default:

```cpp-frag
int main(int argc, char* argv[])
{
    try {
        return real_main(std::span{argv, static_cast<std::size_t>(argc)});
    } catch (const std::exception& e) {
        std::println(stderr, "hexview: {}", e.what());
        return 1;
    }
}
```

:::watch
`std::cout << ...` behaves differently from `std::println`: streams don't throw
by default, they set `badbit` and carry on, so a program writing with `<<` to a
full disk can finish "successfully". If you use streams for output, check
`std::cout` (or call `std::cout.flush()` and test it) before returning 0.
:::

## Exit statuses

0 for success, 1 for failure, 2 for usage errors, documented in `--help`, as in
the Zig book. Return them from `main` (or call `std::exit`, which skips the
destructors of local objects in `main`, so prefer `return`).

## Help text

A raw string literal keeps help text readable:

```cpp-frag
constexpr std::string_view usage = R"(Usage: hexview [OPTIONS] [FILE]
Show FILE (or standard input) as hexadecimal and ASCII.

Options:
  -n, --length N   show at most N bytes
  -s, --skip N     start N bytes into the input
      --color      color bytes by kind (default on a terminal, unless NO_COLOR is set)
  -h, --help       show this help and exit

Exit status: 0 on success, 1 on error, 2 on bad usage.
)";
```

`R"(...)"` is a **raw string literal**: no escapes are processed, and newlines
are kept, which is ideal for help text, regular expressions and embedded data.

## Colors

Color terminal output with ANSI escape codes (`\x1b[31m` red, `\x1b[0m`
reset), but only when stdout is a terminal (`isatty(STDOUT_FILENO)` from
`<unistd.h>`) and the `NO_COLOR` environment variable isn't set
(`std::getenv("NO_COLOR") == nullptr`), with an option to force it.

:::good Behave like a Unix tool.
```cpp-avoid
// prints errors to stdout, exits 0 after failures, writes escape codes into
// files, crashes with an uncaught exception on bad input, uses cin >> for options
```
```cpp-prefer
// options parsed into a tested struct; errors as "prog: message" on stderr;
// statuses 0/1/2; stdin when no file; colors only on a terminal; a top-level
// catch in main; SIGPIPE left at its default
```
A tool that follows the conventions can be used in pipelines, scripts and
Makefiles without anyone reading its source.
:::

:::std
C++ command-line tools wrap `argv` in a `std::span` of `std::string_view`, parse
into an options struct (by hand, or with CLI11, cxxopts or Boost.Program_options),
process `std::istream&`/output through `std::print`, catch exceptions in `main`,
and follow POSIX exit-status and message conventions. The work lives in a
library target so it can be tested without the CLI (chapter 28).
:::

## Summary

- Wrap `argv` in `std::span<char*>` and use `std::string_view` arguments.
- Parse options into a struct with a function that takes a span of views and
  returns `std::expected`, and test it.
- Process `std::istream&`, choosing a file or `std::cin` in one place.
- A closed pipe sends SIGPIPE (silent exit, status 141); with SIGPIPE ignored,
  or on a full disk, `std::println` throws `std::system_error`. Catch exceptions in
  `main`; streams don't throw, so check them.
- Exit statuses 0, 1, 2; help to stdout on request, usage errors to stderr.
- Raw string literals for help text; colors only on a terminal without `NO_COLOR`.

## Exercises & Projects

### Drills

- Print every argument through a `std::span<char*>`.
- Pipe a program that prints a million lines into `head -1` and print `${PIPESTATUS[0]}`; then ignore SIGPIPE and try again.
- Write to `/dev/full` with `std::println` and with `std::cout <<`, and compare the exit statuses.
- Print a raw string literal containing quotes and backslashes.
- Print a red word only when stdout is a terminal.
- Call `std::exit(3)` from `main` with a `Tracer` (chapter 12) in scope, and see whether its destructor runs.

### Exercises

1. `seq FIRST STEP LAST` matching GNU `seq` for integers.
2. `rev` reversing each line of the named files, or stdin.
3. Extend `parse_args` with `--length=N` and combined short flags (`-vc`).
4. `yes [STRING]` that exits cleanly when piped into `head`.
5. A `--version` option, and a test that `--help` mentions every option the parser accepts.

### ⭐ Project: hexview++

- **Time:** 2 sessions.
- **Roadmap:** #2/#15, the hex viewer, ported from C; the "C vs C++" section of your port journal (chapter 1) is written here. Chapter 28 packages it with CMake.
- **Teaches:** a complete Unix tool in C++: options into a struct, `std::istream&` processing, `std::format` for fixed-width output, error statuses, pipes and full disks, colors.
- **MVP:**
  - `hexview [-n N] [-s N] [--color] [FILE]` prints 16 bytes per line like `hexdump -C`: an 8-digit hex offset, two groups of 8 hex bytes, and an ASCII column with `.` for unprintable bytes.
  - Reads FILE or stdin in chunks (`in.read(buf, 16)` and `in.gcount()`), so memory use is constant.
  - Errors as `hexview: message` on stderr; statuses 0, 1 and 2; help on `-h`; quiet on a closed pipe; failure on a full disk.
  - Colors for NUL, printable, whitespace and other bytes, when enabled.
- **Build it step by step:**
  1. Create the project with `play new cpp hexview` with tests, and paste the target format (a few lines of `hexdump -C` output) into the README. *Check: `play test hexview` runs.*
  2. Write `std::string format_line(std::uint64_t offset, std::span<const unsigned char> bytes)` with `std::format("{:08x}", ...)`, padding short lines so the ASCII column aligns. *Check: tests for a full line, a 3-byte line, and bytes 0x00, 0x7f and 0xff.*
  3. Write `void dump(std::istream& in, std::ostream& out, const Options&)`, honoring skip (`in.ignore(n)`) and length. *Check: a test with a `std::istringstream` of 40 bytes gives three lines at offsets 0, 0x10 and 0x20.*
  4. Write `parse_args` as in this chapter, test-first. *Check: tests for every option, `--`, and each error.*
  5. Write `main` with the span, the top-level `catch`, and the exit statuses. *Check: `hexview nope.bin; echo $?` prints `hexview: nope.bin: No such file or directory` and 1; `hexview -x; echo $?` prints usage and 2.*
  6. Add colors. *Check: `hexview --color f | cat -v` shows escape codes; `hexview f | cat -v` doesn't.*
  7. Compare with `hexdump -C` on several files (empty, not a multiple of 16), check `hexview /dev/urandom | head -3` exits immediately, and `hexview big.bin > /dev/full; echo $?` is non-zero. *Check: all three, recorded in the README.*
  8. Write the port journal's "C vs C++" comparison. *Check: at least five concrete differences (memory, errors, formatting, testing, length).*
- **Extensions:**
  - `-r` to reverse a dump back into bytes, with a round-trip test.
  - Memory-map the input (`mmap`, wrapped in RAII) and compare speed on a large file.
- **Done when:** output matches `hexdump -C` (or differences are documented), memory use is constant, pipes and full disks behave correctly, and the C-vs-C++ section is written.
