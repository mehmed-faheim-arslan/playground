# Files, I/O, and Command-Line Tools

Rust is a great language for command-line tools. ripgrep, fd, bat, uv and
ruff are all Rust. This chapter covers the I/O layer: files, buffered
readers and writers, binary formats, the environment, and exit codes.

## The traits: `Read`, `Write`, `BufRead`

Everything in `std::io` is built on a few traits:

- `Read`: `read(&mut self, buf: &mut [u8]) -> io::Result<usize>`, i.e. "fill
  some of this buffer". It's `read(2)`, and like `read(2)` it can return fewer
  bytes than you asked for.
- `Write`: `write`, `write_all`, `flush`.
- `BufRead`: buffered reading with `read_line`, `lines()`, `read_until`.

Files, stdin/stdout, TCP sockets, `&[u8]` and `Vec<u8>` all implement them.
So a function that takes `impl Read` works on a file, a socket, or a test
buffer in memory.

```rust
use std::fs::File;
use std::io::{self, BufRead, BufReader, BufWriter, Read, Write};

fn count_lines(r: impl Read) -> io::Result<usize> {
    let mut n = 0;
    for line in BufReader::new(r).lines() {
        line?;
        n += 1;
    }
    Ok(n)
}

fn main() -> io::Result<()> {
    {
        let mut out = BufWriter::new(File::create("/tmp/demo.txt")?);
        for i in 0..1000 { writeln!(out, "line {i}")?; }
    }                                                    // flushed + closed on drop
    println!("{}", count_lines(File::open("/tmp/demo.txt")?)?);
    println!("{}", count_lines("a\nb\nc\n".as_bytes())?);   // same function, in-memory input

    let stdout = io::stdout();
    let mut lock = stdout.lock();                        // lock once for fast output
    writeln!(lock, "done")?;
    Ok(())
}
```

:::watch
Rust's stdout is **line-buffered** whether it goes to a terminal, a pipe or
a file, so every newline costs a `write` system call, and each `println!`
also takes the stdout lock. For tools that print millions of lines, lock
stdout once and wrap it in a `BufWriter`. That's often a 10× speedup.
Also: `BufWriter` flushes on drop, but *ignores errors* there. Call `.flush()?`
explicitly at the end if write errors matter (disk full, broken pipe).
:::

## Convenience functions

```rust-frag
let text: String = std::fs::read_to_string(path)?;   // whole file, UTF-8 checked
let bytes: Vec<u8> = std::fs::read(path)?;           // whole file, raw
std::fs::write(path, b"contents")?;                  // create/truncate + write
for entry in std::fs::read_dir(dir)? { let e = entry?; e.path(); e.metadata()?.len(); }
std::fs::create_dir_all("a/b/c")?;
std::fs::rename(from, to)?;  std::fs::remove_file(p)?;  std::fs::copy(a, b)?;
```

`std::path::{Path, PathBuf}` work like `&str`/`String` for paths:
`path.join("x")`, `path.extension()`, `path.file_stem()`, `path.parent()`.
Paths aren't guaranteed to be UTF-8 (they're `OsStr`), so use `.display()`
to print them.

## Binary data

Reading fixed-layout binary formats (BMP, WAV, CHIP-8 ROMs, your own
formats) means reading bytes and assembling fields with explicit endianness:

```rust
use std::io::{self, Read};

fn read_u32_le(r: &mut impl Read) -> io::Result<u32> {
    let mut b = [0u8; 4];
    r.read_exact(&mut b)?;                 // error if fewer than 4 bytes remain
    Ok(u32::from_le_bytes(b))
}

fn main() -> io::Result<()> {
    let data: &[u8] = &[0x42, 0x4D, 0x36, 0x00, 0x0C, 0x00];
    let mut r = data;
    let mut magic = [0u8; 2];
    r.read_exact(&mut magic)?;
    let size = read_u32_le(&mut r)?;
    println!("{} {}", String::from_utf8_lossy(&magic), size);
    println!("{:?}", 0x0102_0304u32.to_be_bytes());
    Ok(())
}
```

`from_le_bytes` / `from_be_bytes` / `to_le_bytes` exist on every integer
type. That's the safe replacement for casting a buffer pointer to a struct
pointer in C. `read_exact` turns a short read into an `UnexpectedEof` error
instead of half-filled garbage.

## Environment, arguments, exit codes

```rust
use std::env;
use std::process::ExitCode;

fn main() -> ExitCode {
    let args: Vec<String> = env::args().skip(1).collect();
    let verbose = args.iter().any(|a| a == "-v");
    let files: Vec<&String> = args.iter().filter(|a| !a.starts_with('-')).collect();
    let home = env::var("HOME").unwrap_or_else(|_| "?".into());
    if verbose { eprintln!("home={home} files={files:?}"); }
    if files.is_empty() {
        eprintln!("usage: tool [-v] FILE...");
        return ExitCode::from(2);
    }
    ExitCode::SUCCESS
}
```

Hand-rolling argument parsing is a good exercise once or twice. For real
tools, the `clap` crate (derive mode) is the standard choice. It generates
`--help`, completions, and error messages.

## Exercises & Projects

### Drills

- Print a million lines with `println!` and then with a locked `BufWriter`, and time both (`time cargo run --release > /dev/null`).
- Pipe your output to `head -1` and observe the broken-pipe panic. Handle `ErrorKind::BrokenPipe` gracefully.
- `read_to_string` a binary file and read the error. Then use `read` + `String::from_utf8_lossy`.
- Print a `PathBuf` with `{}`. Read the error; use `.display()`.
- Return `ExitCode::from(3)` and check `echo $?`.

### Exercises

1. `tee` clone: copy stdin to stdout and to every file named on the command line, with `-a` append mode.
2. `tree` clone with sizes, directories first, and a summary line; skip unreadable directories with a warning.
3. BMP writer: generate a 256×256 gradient image (BITMAPINFOHEADER, 24-bit, correct row padding); then a filter tool that reads a BMP and writes a grayscale one.
4. WAV writer: synthesize a 440 Hz sine for 2 seconds (16-bit PCM). Then a tiny "piano" that renders a melody from a text file of notes.
5. `dupefind` (roadmap #8): size → partial hash → full hash staging, with your own FNV-1a 64 hash.

### ⭐ Project: huff, Huffman compressor (roadmap #7)

- **Time:** 2–3 weeks.
- **Roadmap:** #7 Huffman compressor (§12 Stage 2) and codingchallenges "Compression Tool".
- **Teaches:** bit-level I/O over `Read`/`Write`, `BinaryHeap` tree building, a self-designed file format, round-trip testing.
- **MVP:**
  - `huff compress IN OUT` / `huff decompress IN OUT`.
  - Frequency count → `BinaryHeap<Reverse<…>>` → tree (arena of nodes with indices, chapter 16) → canonical code lengths.
  - `BitWriter<W: Write>` and `BitReader<R: Read>` structs, each with unit tests.
  - File format: magic bytes, version, original length, canonical code lengths table, payload. Documented in the README with a byte-level diagram.
- **Extensions:**
  - Canonical Huffman so the header only stores lengths (most likely already done if you followed the MVP).
  - Stream large files in blocks with per-block tables.
  - Compare ratio and speed against `gzip -9` and `zstd` on a text corpus, then read about how DEFLATE combines LZ77 + Huffman (and the §12.7 ANS project).
- **Done when:** `decompress(compress(f)) == f` for empty, one-byte, one-symbol, random binary, and large text files (a property test with random inputs); corrupted files produce an error, not a panic; README with format diagram and benchmark table.
