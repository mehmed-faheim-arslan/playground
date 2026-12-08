# Command-Line Tools

## What to expect from this chapter

Rust is an excellent language for command-line tools: a single static binary,
fast startup, good error handling, and crates like `clap` that make argument
parsing declarative. This chapter puts chapters 13, 14 and 25 together the way
Unix users expect a tool to behave: options parsed into a struct, standard input
when no file is given, errors on stderr with exit statuses 0, 1 and 2, clean
behavior on closed pipes, and colors only on terminals. The project is
`hexview-rs`, the hex viewer port, built on chapter 16's workspace.

## A complete small tool

Here's `number`, which numbers the lines of a file or standard input, written
with the standard library only:

```rust
use std::fs::File;
use std::io::{self, BufRead, BufReader, IsTerminal, Write};
use std::process::ExitCode;

#[derive(Debug, Default, PartialEq)]
struct Options { length: Option<u64>, color: bool, path: Option<String> }

#[derive(Debug, PartialEq)]
enum UsageError { Help, MissingValue(String), BadNumber(String), Unknown(String) }

fn parse_args(args: &[String]) -> Result<Options, UsageError> {
    let mut opts = Options::default();
    let mut it = args.iter();
    while let Some(arg) = it.next() {
        match arg.as_str() {
            "-h" | "--help" => return Err(UsageError::Help),
            "-n" | "--length" => {
                let v = it.next().ok_or_else(|| UsageError::MissingValue(arg.clone()))?;
                opts.length = Some(v.parse().map_err(|_| UsageError::BadNumber(v.clone()))?);
            }
            "--color" => opts.color = true,
            s if s.starts_with('-') && s != "-" => return Err(UsageError::Unknown(s.to_string())),
            s => opts.path = Some(s.to_string()),
        }
    }
    Ok(opts)
}

fn open_input(path: Option<&str>) -> io::Result<Box<dyn BufRead>> {
    match path {
        None | Some("-") => Ok(Box::new(io::stdin().lock())),
        Some(p) => Ok(Box::new(BufReader::new(File::open(p)?))),
    }
}

fn run(opts: &Options) -> io::Result<()> {
    let input = open_input(opts.path.as_deref())?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    let color = opts.color || (std::env::var_os("NO_COLOR").is_none() && io::stdout().is_terminal());
    for (i, line) in input.lines().enumerate() {
        if opts.length.is_some_and(|n| i as u64 >= n) { break; }
        let line = line?;
        if color { writeln!(out, "\x1b[2m{:>6}\x1b[0m  {line}", i + 1)?; } else { writeln!(out, "{:>6}  {line}", i + 1)?; }
    }
    out.flush()
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let opts = match parse_args(&args) {
        Ok(o) => o,
        Err(UsageError::Help) => { println!("usage: number [-n N] [--color] [FILE]"); return ExitCode::SUCCESS; }
        Err(e) => { eprintln!("number: {e:?}\nusage: number [-n N] [--color] [FILE]"); return ExitCode::from(2); }
    };
    match run(&opts) {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) if e.kind() == io::ErrorKind::BrokenPipe => ExitCode::SUCCESS,
        Err(e) => { eprintln!("number: {e}"); ExitCode::from(1) }
    }
}
```

```
$ printf 'a\nb\nc\n' | number -n 2
     1  a
     2  b
$ number nope.txt; echo $?
number: No such file or directory (os error 2)
1
$ number -x; echo $?
number: Unknown("-x")
usage: number [-n N] [--color] [FILE]
2
$ seq 1 1000000 | number | head -1
     1  1
```

The pieces, from the bottom up.

### `main` returns an `ExitCode`

`main` handles every outcome itself and returns `ExitCode::SUCCESS` or
`ExitCode::from(n)`. That's better than returning `Result` from `main` (which prints
`Debug` output, chapter 14) for a finished tool: the messages are yours, prefixed
with the program name, on stderr, and the statuses follow the convention: 0 for
success, 1 for failure, 2 for usage errors, 0 for help requested.

### Arguments into a struct

`std::env::args()` yields the arguments as `String`s (panicking if one isn't valid
UTF-8; `args_os()` gives `OsString`s for full generality). `.skip(1)` drops the
program name. `parse_args` takes a slice of strings, not the process's arguments,
so it can be unit-tested with `&["-n".into(), "5".into()]`, and returns `Result<
Options, UsageError>`. The `match` on `arg.as_str()` with guards is a small,
readable hand-written parser.

### Input from a file or stdin

`open_input` returns `Box<dyn BufRead>` (chapter 18): either locked stdin or a
buffered file, chosen at runtime, and `run` doesn't care which. `-` means stdin, by
convention.

### Output, pipes and colors

Output goes through a `BufWriter` on a locked stdout with `writeln!`, so errors
come back as values (chapter 25: `println!` would panic on a closed pipe). In
`main`, `ErrorKind::BrokenPipe` is treated as success, which is why
`number | head -1` exits quietly with status 0, and any other write error (a full
disk) is reported with status 1.

Colors appear only when stdout is a terminal (`std::io::IsTerminal`) and
`NO_COLOR` isn't set, or when `--color` forces them.

:::watch
The error for a missing file is `No such file or directory (os error 2)`, with no
file name: `io::Error` doesn't know the path (chapter 25). A good tool says
`number: nope.txt: No such file or directory`. Add the path with `map_err` or
`anyhow::Context` where the file is opened; the project does this.
:::

## `clap`

For anything beyond a few options, the `clap` crate is the standard. With its
derive API, the struct *is* the specification:

```rust-nocheck
use clap::Parser;
use std::path::PathBuf;

/// Show a file (or standard input) as hexadecimal and ASCII.
#[derive(Parser, Debug)]
#[command(version, about)]
struct Args {
    /// Show at most N bytes
    #[arg(short = 'n', long)]
    length: Option<u64>,
    /// Start N bytes into the input
    #[arg(short, long, default_value_t = 0)]
    skip: u64,
    /// Color bytes by kind
    #[arg(long)]
    color: bool,
    /// File to read (standard input if absent or "-")
    file: Option<PathBuf>,
}

fn main() {
    let args = Args::parse();
    println!("{args:?}");
}
```

```sh
$ cargo add clap --features derive
$ hexview -n 16 --color data.bin
Args { length: Some(16), skip: 0, color: true, file: Some("data.bin") }
$ hexview --help
Show a file (or standard input) as hexadecimal and ASCII

Usage: hexview [OPTIONS] [FILE]

Arguments:
  [FILE]  File to read (standard input if absent or "-")

Options:
  -n, --length <LENGTH>  Show at most N bytes
  -s, --skip <SKIP>      Start N bytes into the input [default: 0]
      --color            Color bytes by kind
  -h, --help             Print help
  -V, --version          Print version
$ hexview -x; echo $?
error: unexpected argument '-x' found
...
2
```

The doc comments become the help text, types become validation (`-n abc` is
rejected because `length` is a `u64`), `Option` marks optional arguments, and usage
errors exit with status 2. Subcommands, environment-variable fallbacks and shell
completions are a few attributes away.

:::good Use `clap` for real tools; parse by hand only for the smallest.
```rust-avoid
let n: u64 = std::env::args().nth(2).unwrap().parse().unwrap();   // panics on bad input
```
```rust-prefer
#[derive(clap::Parser)]
struct Args { #[arg(short = 'n', long)] length: Option<u64> }
let args = Args::parse();   // validated, with --help and proper exit codes
```
Hand-written parsing is fine (and educational) for two flags; beyond that, clap
gives consistent syntax, help, validation and error messages that users expect.
:::

:::std
Rust command-line tools use `clap` (derive API) for arguments, `anyhow` for error
context, `ExitCode` (or a `main` wrapper) for statuses, buffered locked stdout with
`writeln!` and `BrokenPipe` handling, `IsTerminal` and `NO_COLOR` for colors, a
library crate for the logic (chapter 16), and integration tests that run the binary
(the `assert_cmd` crate). Release binaries are built with `--release`, often with
`lto = true` and `strip = true` in the profile.
:::

## Summary

- `std::env::args()` (or `args_os()`) gives the arguments; parse them into a struct
  in a testable function, or use `clap`'s derive API.
- `main` returns `ExitCode` for chosen statuses: 0, 1, 2; messages on stderr with the
  program name.
- Read `Box<dyn BufRead>` from a file or locked stdin (`-` for stdin).
- Write with `BufWriter` + `writeln!`; treat `BrokenPipe` as success; report other
  write errors.
- Colors only on a terminal (`IsTerminal`) without `NO_COLOR`, or when forced.
- Add the file path to I/O error messages yourself.

## Exercises & Projects

### Drills

- Run `number` with `-x`, `-n`, `-n abc` and a missing file, checking `echo $?` each time.
- Pipe `seq 1 1000000` through `number | head -1`, then replace `writeln!` with `println!` and repeat.
- Print the arguments with `args()` and with `args_os()`.
- Add `--help` text and make it go to stdout with status 0.
- Add clap to a scratch project, write an `Args` struct, and read the generated `--help`.
- Check `io::stdout().is_terminal()` with and without `| cat`.

### Exercises

1. `seq FIRST [STEP] LAST` matching GNU `seq` for integers, with tests for the parser.
2. `rev` reversing lines of files or stdin, `-` for stdin.
3. Rewrite `number` with `clap` and `anyhow`, with path context on file errors.
4. `yes [STRING]` that exits cleanly when piped into `head`.
5. Integration tests that run your binary with `std::process::Command` (or `assert_cmd`) and check stdout, stderr and status.

### ⭐ Project: hexview-rs

- **Time:** 2 sessions.
- **Roadmap:** #2, the hex viewer, ported to Rust on chapter 16's `hexkit` workspace; the "C vs Rust" section of your port journal is written here.
- **Teaches:** a complete Unix tool: clap, a library for formatting, `Box<dyn Read>` input, buffered output with broken-pipe handling, colors, exit statuses.
- **MVP:**
  - `hexview [-n N] [-s N] [--color] [FILE]` printing like `hexdump -C`: 8-digit hex offset, two groups of 8 hex bytes, an ASCII column.
  - Reads a file or stdin in 16-byte chunks (a loop over `read` that keeps filling a `[u8; 16]` until it's full or `read` returns 0; not `read_exact`, which leaves the buffer's contents unspecified on `UnexpectedEof`, so the last short line would be lost), so memory use is constant.
  - Errors as `hexview: FILE: message` with statuses 0/1/2; quiet on a closed pipe; failure on a full disk.
- **Build it step by step:**
  1. In the `hexkit` workspace, make `hexcore::format_line(offset, &[u8]) -> String` match `hexdump -C`, padding short lines. *Check: unit tests for full and short lines and bytes 0x00, 0x7f, 0xff.*
  2. Write `hexcore::dump(input: impl Read, out: &mut impl Write, opts: &Options) -> io::Result<()>` handling skip and length. *Check: tests with `Cursor` and `Vec<u8>`.*
  3. Write the `hexview` binary with clap. *Check: `--help` lists every option; `-n abc` is rejected with status 2.*
  4. Open the input with path context on errors, and handle `BrokenPipe`. *Check: `hexview nope.bin; echo $?` prints the path and 1; `hexview /dev/urandom | head -2` exits 0; `hexview big.bin > /dev/full; echo $?` is non-zero.*
  5. Add colors. *Check: escape codes only with `--color` or on a terminal.*
  6. Compare with `hexdump -C` on several files (empty, not a multiple of 16) and time a large file in release mode. *Check: `diff` is empty or differences are documented; timing in the README.*
  7. Write the port journal's "C vs Rust" section. *Check: at least five concrete differences.*
- **Extensions:**
  - `-r` to reverse a dump, with a round-trip test.
  - Memory-map the input with the `memmap2` crate and compare speed.
- **Done when:** output matches `hexdump -C`, memory use is constant, pipes and full disks behave correctly, and the C-vs-Rust section is written.
