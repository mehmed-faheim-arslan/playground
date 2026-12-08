# Files and I/O

## What to expect from this chapter

Rust's I/O lives in `std::io` (the `Read`, `Write` and `BufRead` traits, buffered
readers and writers, standard streams) and `std::fs` (files, directories,
metadata), with `std::path` for paths. Every operation returns `io::Result<T>`, so
the error handling from chapters 13 and 14 applies directly, and files are closed
by `Drop`. This chapter covers reading and writing files, buffering, writing
functions against the I/O traits so they can be tested in memory, inspecting
errors, directories and paths, and the standard streams, including a surprise
about pipes.

## The tour

```rust
use std::fs::{self, File};
use std::io::{self, BufRead, BufReader, BufWriter, ErrorKind, Read, Write};
use std::path::{Path, PathBuf};
fn count_lines(reader: impl BufRead) -> io::Result<usize> {
    let mut n = 0;
    for line in reader.lines() { line?; n += 1; }
    Ok(n)
}
fn main() -> io::Result<()> {
    fs::create_dir_all("demo/sub")?;
    {
        let mut w = BufWriter::new(File::create("demo/log.txt")?);
        for i in 1..=3 { writeln!(w, "entry {i}")?; }
        w.flush()?;
    }
    let text = fs::read_to_string("demo/log.txt")?;
    print!("{text}");
    println!("{} lines", count_lines(BufReader::new(File::open("demo/log.txt")?))?);
    println!("{} lines from memory", count_lines(io::Cursor::new("a\nb\n"))?);
    let mut bytes = Vec::new();
    File::open("demo/log.txt")?.read_to_end(&mut bytes)?;
    println!("{} bytes, size {}", bytes.len(), fs::metadata("demo/log.txt")?.len());
    match File::open("nope.txt") {
        Err(e) if e.kind() == ErrorKind::NotFound => println!("not found: {e}"),
        Err(e) => return Err(e),
        Ok(_) => {}
    }
    let p: PathBuf = Path::new("demo").join("sub").join("data.bin");
    fs::write(&p, [1u8, 2, 3])?;
    println!("{} {:?} {:?} {:?}", p.display(), p.file_name(), p.extension(), p.parent());
    let mut entries: Vec<_> = fs::read_dir("demo")?.map(|e| e.map(|e| e.file_name())).collect::<io::Result<_>>()?;
    entries.sort();
    println!("{entries:?}");
    fs::remove_dir_all("demo")?;
    let stdout = io::stdout();
    let mut out = stdout.lock();
    writeln!(out, "locked write")?;
    Ok(())
}
```

```
entry 1
entry 2
entry 3
3 lines
2 lines from memory
24 bytes, size 24
not found: No such file or directory (os error 2)
demo/sub/data.bin Some("data.bin") Some("bin") Some("demo/sub")
["log.txt", "sub"]
locked write
```

## Whole files

For files that fit in memory, `std::fs` has one-call functions:

| Function | Does |
|---|---|
| `fs::read_to_string(path)` | the whole file as a `String` (an error if it isn't UTF-8) |
| `fs::read(path)` | the whole file as `Vec<u8>` |
| `fs::write(path, contents)` | create or truncate, and write |

They open, read or write, and close, returning `io::Result`. `main` returning
`io::Result<()>` lets `?` propagate every failure.

## `File`, `Read` and `Write`

`File::open(path)` opens for reading, `File::create(path)` creates or truncates
for writing, and `OpenOptions` covers everything else (`append`, `create_new` for
"fail if it exists", `read(true).write(true)`). A `File` is closed when dropped.

Reading and writing go through traits: **`Read`** (`read`, `read_to_end`,
`read_to_string`, `read_exact`) and **`Write`** (`write_all`, `flush`, and the
`write!`/`writeln!` macros, which format like `println!` into any writer).
Bring them into scope with `use std::io::{Read, Write};`.

## Buffering

An unbuffered `File` makes a system call for every `write` and `read`. Wrap it:

- **`BufReader::new(file)`** reads in large chunks, and provides **`BufRead`**:
  `lines()` (an iterator of `io::Result<String>`), `read_line`, `read_until`.
- **`BufWriter::new(file)`** collects writes and writes in large chunks.

:::watch
`BufWriter` flushes when it's dropped, but `Drop` can't report errors (chapter
23), so a failed final write would be silently lost. Call `w.flush()?` explicitly
before the writer goes out of scope, as the example does, whenever the output
matters. That's the same rule as the Zig book's `flush`: explicitly, at the end,
with error handling.
:::

## Write I/O code against traits

`count_lines(reader: impl BufRead)` accepts a `BufReader<File>`, stdin's lock, or
an in-memory `io::Cursor`, so the same function is tested without files:

```rust-frag
fn count_lines(reader: impl BufRead) -> io::Result<usize> { ... }

assert_eq!(count_lines(io::Cursor::new("a\nb\n"))?, 2);   // in a test
count_lines(BufReader::new(File::open(path)?))?;           // in the program
```

The same goes for output: `fn report(out: &mut impl Write, ...)` can write to
stdout, a file, or a `Vec<u8>` in a test (`Vec<u8>` implements `Write`).

:::good Take `impl Read`/`impl BufRead`/`impl Write`, not paths or `File`s.
```rust-avoid
fn parse_config(path: &str) -> Result<Config, Error> { let text = fs::read_to_string(path)?; ... }
```
```rust-prefer
fn parse_config(input: impl BufRead) -> Result<Config, Error> { ... }
// main: parse_config(BufReader::new(File::open(path)?))
// tests: parse_config(Cursor::new("port = 80\n"))
```
Functions that open their own files can only be tested with real files. Functions
that take readers and writers can be tested with strings and byte vectors, and
reused on sockets, stdin and compressed streams.
:::

## Errors

An `io::Error` has a **kind**, which is what you match on:

```rust-frag
match File::open("nope.txt") {
    Err(e) if e.kind() == ErrorKind::NotFound => println!("not found: {e}"),
    Err(e) => return Err(e),
    Ok(file) => { ... }
}
```

The common kinds: `NotFound`, `PermissionDenied`, `AlreadyExists`, `BrokenPipe`,
`UnexpectedEof`, `InvalidData`, `Interrupted`. `io::Error`'s `Display` gives the
operating system's message but **not the path**, so add it (`map_err` or
`anyhow`'s `.with_context(...)`, chapter 14): "No such file or directory" alone
doesn't tell the user which file.

## Paths and directories

`Path` (borrowed) and `PathBuf` (owned) are `&str` and `String` for file paths,
holding the OS's bytes without requiring UTF-8:

```rust-frag
let p = Path::new("demo").join("sub").join("data.bin");   // the right separator
p.file_name()     // Some("data.bin")
p.extension()     // Some("bin")
p.parent()        // Some("demo/sub")
p.display()       // for printing (lossy if not UTF-8)
```

Directories: `fs::create_dir_all` (mkdir -p), `fs::read_dir` (an iterator of
`io::Result<DirEntry>`, in unspecified order), `fs::remove_file`,
`fs::remove_dir_all`, `fs::rename`, `fs::copy`, `fs::metadata` (size, type,
modification time). For recursive walks, the `walkdir` crate is the standard
choice; a hand-written recursion over `read_dir` is a good exercise.

## Standard streams, and a surprise about pipes

`io::stdin()`, `io::stdout()` and `io::stderr()` are shared handles; `lock()` gives
exclusive, faster access, and `io::stdin().lines()` iterates input lines.
`println!` locks stdout for each call, and stdout is line-buffered, so a program
printing millions of lines should write through a `BufWriter` on a locked stdout.

Now the surprise. Pipe a Rust program that prints a lot into `head`:

```
$ ./numbers | head -2
0
1
thread 'main' (97733) panicked at /rustc/20ddd0171.../library/std/src/io/stdio.rs:1209:9:
failed printing to stdout: Broken pipe (os error 32)
$ echo ${PIPESTATUS[0]}
101
```

Rust programs ignore the SIGPIPE signal that silently ends C and C++ programs
(chapter 27 of the C++ book), so writing to a closed pipe returns an
`io::Error` of kind `BrokenPipe`, and `println!`, which can't return errors,
**panics**. Writing to a full disk (`> /dev/full`) panics the same way with "No
space left on device". The fix for command-line tools is to write with `writeln!`,
which returns the error, and treat `BrokenPipe` as a normal exit:

```rust
use std::io::{self, Write};

fn main() -> io::Result<()> {
    let mut out = io::BufWriter::new(io::stdout().lock());
    for i in 0..1_000_000 {
        if let Err(e) = writeln!(out, "{i}") {
            if e.kind() == io::ErrorKind::BrokenPipe {
                return Ok(());
            }
            return Err(e);
        }
    }
    out.flush()
}
```

Now `| head -2` exits with status 0, and a full disk is a reported error with a
non-zero status. Chapter 26 builds this into a tool.

:::std
Idiomatic Rust I/O uses `fs::read_to_string`/`fs::write` for small files,
`BufReader`/`BufWriter` for streams, functions generic over `Read`/`BufRead`/`Write`,
explicit `flush()?` at the end, `io::ErrorKind` matching, path context on errors,
`Path`/`PathBuf` for file names, locked and buffered stdout for bulk output, and
`writeln!` (not `println!`) in tools that may write to pipes. Crates: `walkdir`,
`tempfile`, `memmap2`.
:::

## Summary

- `fs::read_to_string`, `fs::read`, `fs::write` for whole files; `File::open`,
  `File::create`, `OpenOptions` for streams; files close on drop.
- `Read`, `Write`, `BufRead` traits; `BufReader`/`BufWriter` for buffering; `flush()?`
  explicitly.
- Write I/O functions against the traits; test with `io::Cursor` and `Vec<u8>`.
- Match `io::Error::kind()`; add the path to messages yourself.
- `Path`/`PathBuf`, `join`, `read_dir`, `create_dir_all`, `metadata`.
- Rust ignores SIGPIPE: `println!` panics on a closed pipe or a full disk; tools use
  `writeln!` and treat `BrokenPipe` as success.

## Exercises & Projects

### Drills

- Read a missing file and print the error; then add the path to the message.
- Write 10 lines with a `BufWriter` and no `flush`, and check the file.
- Test a `count_lines(impl BufRead)` with `io::Cursor`.
- List a directory with `read_dir`, sorted.
- Print a million numbers with `println!` piped into `head`, then with the `writeln!` version.
- Print `p.file_name()`, `p.extension()` and `p.parent()` for three paths.

### Exercises

1. `cp SRC DST` with `io::copy`, refusing to overwrite without `-f` (`OpenOptions::create_new`).
2. `tree DIR` with recursion over `read_dir`, sorted, directories first.
3. `du DIR` summing sizes recursively, reporting unreadable entries without stopping.
4. `fn read_csv(input: impl BufRead) -> io::Result<Vec<Vec<String>>>` for simple CSV, tested with `Cursor`.
5. `fn write_atomic(path: &Path, data: &[u8]) -> io::Result<()>`: write `path.tmp`, `sync_all`, then `fs::rename`.

### ⭐ Project: dupfind-rs, find duplicate files

- **Time:** 2 sessions.
- **Roadmap:** #8, the duplicate file finder; compare with your C, Zig and C++ versions.
- **Teaches:** recursive directory walking with per-entry error handling, metadata sizes, streaming reads with `BufReader`, hashing, grouping with `HashMap`, tests in temporary directories.
- **MVP:**
  - `dupfind DIR` prints groups of identical files with the wasted space per group and in total.
  - Groups by size, then by a streaming hash (`std::hash::DefaultHasher` fed 64 KiB chunks, or FNV-1a from chapter 5), then confirms with a byte comparison.
  - Unreadable entries are reported and skipped; symlinks aren't followed (`symlink_metadata`).
- **Build it step by step:**
  1. `play new rust dupfind` with a library, and a test helper building trees in a temporary directory (chapter 23's `TempDir`). *Check: the helper works.*
  2. Write `fn walk(dir: &Path, out: &mut Vec<(PathBuf, u64)>, errors: &mut Vec<io::Error>)` recursing over `read_dir`. *Check: counts and sizes for a test tree; symlinks skipped.*
  3. Group by size with the entry API and drop singletons. *Check: two equal files and a same-size different one make one group of three.*
  4. Write `fn hash_file(path: &Path) -> io::Result<u64>` reading with a fixed buffer. *Check: equal contents hash equally.*
  5. Subgroup by hash, then confirm byte-by-byte by reading both files in chunks. *Check: exactly the created duplicate groups.*
  6. Print groups sorted by wasted space, using a locked, buffered stdout and `writeln!`. *Check: matches expectations; `| head` exits cleanly.*
  7. Compare with `fdupes -r` on a real directory. *Check: same groups; timing in the README.*
- **Extensions:**
  - Parallel hashing with rayon (chapter 24).
  - `--delete` with confirmation.
- **Done when:** tests pass in temporary directories, errors don't stop the scan, results match an independent tool, and nothing is reported without a byte-by-byte check.
