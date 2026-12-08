# Binary Data and Performance

## What to expect from this chapter

Systems programs read and write binary formats (file headers, network packets,
emulator ROMs) and care about speed. Rust handles both without `unsafe`: integers
convert to and from bytes in an explicit byte order, slices convert to arrays with
checked lengths, and struct layout is controllable with `#[repr]`. For performance,
the rules are the same as in C++ and Zig (measure release builds, avoid needless
allocation, keep data contiguous), with Rust-specific details about bounds checks,
`clone`, and profiling. This chapter covers both halves.

## The tour

```rust
use std::fmt::Write as _;
use std::hint::black_box;
use std::mem::{align_of, size_of};
use std::time::Instant;

#[derive(Debug, PartialEq)]
struct Header { magic: [u8; 4], version: u16, count: u32 }

fn parse_header(b: &[u8]) -> Option<Header> {
    let b: &[u8; 10] = b.get(..10)?.try_into().ok()?;
    Some(Header {
        magic: b[0..4].try_into().ok()?,
        version: u16::from_le_bytes([b[4], b[5]]),
        count: u32::from_be_bytes(b[6..10].try_into().ok()?),
    })
}

#[allow(dead_code)]
struct Loose { a: u8, b: u32, c: u8 }
#[allow(dead_code)]
#[repr(C)]
struct LooseC { a: u8, b: u32, c: u8 }

fn main() {
    let bytes = [b'B', b'K', b'0', b'1', 2, 0, 0, 0, 1, 0, 0xff];
    println!("{:?}", parse_header(&bytes));
    println!("{:?} {:?}", parse_header(&bytes[..5]), 0x1234u16.to_be_bytes());
    println!("{} {} {} {}", size_of::<Loose>(), size_of::<LooseC>(), align_of::<u32>(), size_of::<Option<Box<u8>>>());

    let n = 1_000_000;
    let t = Instant::now();
    let mut total = 0;
    for i in 0..n { let s = format!("item-{i}"); total += black_box(s).len(); }
    let alloc_each = t.elapsed();
    let t = Instant::now();
    let mut buf = String::new();
    let mut total2 = 0;
    for i in 0..n { buf.clear(); write!(buf, "item-{i}").unwrap(); total2 += black_box(&buf).len(); }
    let reuse = t.elapsed();
    println!("same result: {}", total == total2);
    println!("format! each time: {alloc_each:.1?}, reused buffer: {reuse:.1?}");
}
```

```
$ cargo run --release
Some(Header { magic: [66, 75, 48, 49], version: 2, count: 256 })
None [18, 52]
8 12 4 8
same result: true
format! each time: 24.6ms, reused buffer: 12.7ms
```

(The timings are from one machine; yours will differ, and the ratio is what
matters.)

## Bytes and byte order

Every integer type has conversions to and from byte arrays in each byte order:

| Method | Does |
|---|---|
| `x.to_le_bytes()`, `x.to_be_bytes()`, `x.to_ne_bytes()` | `u32` → `[u8; 4]`: little-endian, big-endian (network order), native |
| `u32::from_le_bytes(arr)`, `from_be_bytes`, `from_ne_bytes` | `[u8; 4]` → `u32` |
| `x.swap_bytes()`, `x.to_be()`, `x.to_le()` | the same integer with its bytes reversed (unconditionally, or only if the host's order differs) |

They compile to a single load (and a byte swap if needed), and make the byte order
**visible** in the code, which is exactly what C's `*(uint32_t *)p` hides (along
with its alignment and aliasing undefined behavior).

## Parsing without `unsafe`

`parse_header` parses a 10-byte header from a slice:

- `b.get(..10)?` returns `None` if the input is too short, instead of panicking.
- `.try_into()` converts `&[u8]` to `&[u8; 10]` or `[u8; 4]`, checking the length,
  so the indexes inside are known in bounds and the compiler drops the checks.
- `from_le_bytes`/`from_be_bytes` read each field with its declared byte order.

Truncated input gives `None` (`parse_header(&bytes[..5])`). For larger formats,
the same style scales: a small cursor struct over `&[u8]` with `read_u16_le`,
`read_u32_be` and `take(n)` methods returning `Result`, or crates like `byteorder`,
`nom` (parser combinators) and `zerocopy`/`bytemuck` (safe casting of byte slices to
`#[repr(C)]` structs whose every bit pattern is valid).

:::good Parse fields explicitly; don't cast bytes to structs.
```rust-avoid
let header: Header = unsafe { std::ptr::read(bytes.as_ptr() as *const Header) };
// unchecked length, host byte order, padding, invalid enum values: all UB risks
```
```rust-prefer
let header = parse_header(bytes).ok_or(Error::Truncated)?;
// lengths checked, byte order stated, no unsafe
```
Field-by-field parsing is as fast as the cast after optimization, is portable
across byte orders and alignments, and rejects bad input. Reach for `zerocopy` or
`bytemuck` when profiling shows the parse matters and the format really is a fixed
`#[repr(C)]` layout.
:::

## Layout

By default, Rust may **reorder struct fields** to reduce padding: `Loose { a: u8,
b: u32, c: u8 }` is 8 bytes, while the same fields with `#[repr(C)]` (C's layout:
declaration order with padding) take 12. Use `#[repr(C)]` for FFI (chapter 30) and
when the layout must be predictable; otherwise let the compiler choose.
`#[repr(u8)]` sets an enum's discriminant type, `#[repr(transparent)]` makes a
newtype have exactly its field's layout, and `#[repr(packed)]` removes padding
(with restrictions: references to its fields aren't allowed, because they could be
unaligned).

**Niche optimization**: `Option<Box<u8>>` is 8 bytes, the same as `Box<u8>`,
because a `Box` is never null, so `None` is represented as null. The same applies
to `Option<&T>`, `Option<NonZeroU32>` and enums whose payloads have invalid bit
patterns. `Option` around pointers is free.

## Performance

The rules from the other books apply unchanged: measure **release** builds (debug
Rust is often many times slower), benchmark with realistic data, and fix algorithms and
data layout before micro-optimizing. The Rust-specific points:

- **Allocation in loops.** `format!` allocates a new `String` each time; reusing one
  buffer with `clear()` and `write!` was about twice as fast above. The same goes for
  `Vec`: `clear()` keeps the capacity, `with_capacity` avoids regrowth, and
  `collect()` into a reused vector is `extend`.
- **`clone()` is explicit cost.** Every `.clone()` of a `String`, `Vec` or `HashMap`
  copies it. When profiling shows clones, borrow instead (`&str`, `&[T]`), share
  (`Rc`/`Arc`), or use `Cow` (borrowed until modified).
- **Bounds checks** are usually cheap and often removed: iterators have none, and
  `assert!(i + 3 < v.len())` or a slice-to-array conversion before a loop lets the
  optimizer drop the per-access checks. `get_unchecked` (chapter 29) is a last
  resort, justified by a measurement.
- **`HashMap`'s default hasher** (SipHash) resists hash flooding but is slower than
  necessary for trusted keys; `rustc-hash`'s `FxHashMap` or `ahash` are common
  speedups (chapter 15).
- **Contiguous data**: `Vec<T>` over `LinkedList` or `Vec<Box<T>>`; struct-of-arrays
  for hot loops; small types (`u32` indexes instead of `usize` or pointers).
- **Build settings**: `[profile.release]` with `lto = "fat"`, `codegen-units = 1` and
  `panic = "abort"` can give a further gain (measure it); `-C target-cpu=native` for local builds.

### Measuring

- `std::time::Instant` for quick timings, with `std::hint::black_box` to stop the
  optimizer deleting the work, as in the example.
- **criterion** (or the newer `divan`) for statistically sound benchmarks in
  `benches/`, run with `cargo bench`.
- **Profilers**: `perf record` and `cargo flamegraph` on Linux, with `debug = true` in
  the release profile for symbols. A profile tells you where the time goes; guesses
  usually don't.
- `cargo asm` (cargo-show-asm) or Compiler Explorer to read the generated code.

:::std
Performance work in Rust follows measure-first practice: criterion benchmarks
committed with the code, flamegraphs before changes, release profiles tuned in
`Cargo.toml`, allocation reduced by reusing buffers and borrowing, `#[inline]` only
on small cross-crate functions that profiles show, and `unsafe` optimizations only
with a benchmark proving the gain and a `SAFETY:` comment. Binary formats are parsed
with explicit byte orders, using `nom`, `byteorder`, `zerocopy` or hand-written
cursors.
:::

## Summary

- `to_le_bytes`/`from_be_bytes` and friends convert integers and bytes with explicit
  byte order, at no cost.
- Parse with `get(..n)?`, `try_into()` to arrays, and field-by-field conversions; no
  `unsafe` casts.
- Default struct layout may reorder fields; `#[repr(C)]`, `#[repr(u8)]`,
  `#[repr(transparent)]` control it; `Option` of non-null pointers is free.
- Measure release builds; reuse buffers instead of allocating per item; watch
  `clone()`; let iterators and up-front checks remove bounds checks.
- `Instant` + `black_box` for quick timings, criterion for benchmarks, perf and
  flamegraphs for profiles.

## Exercises & Projects

### Drills

- Print `0x12345678u32.to_le_bytes()` and `to_be_bytes()`.
- Convert a 3-byte slice to `[u8; 4]` with `try_into` and print the error.
- Print the sizes of a struct with and without `#[repr(C)]`, and of `Option<&u8>` and `Option<u8>`.
- Time a loop in debug and release builds.
- Remove `black_box` from a timing loop and see whether the time drops to nothing.
- Replace a `format!` in a loop with a reused `String` and `write!`, and time both.

### Exercises

1. A `ByteReader<'a>` cursor with `u8`, `u16_le`, `u32_be`, `bytes(n)` methods returning `Result<_, Truncated>`, tested on truncated inputs.
2. Parse a BMP or WAV file header with the cursor, and print its fields; compare with `file` or `xxd`.
3. Write a `u32` varint (LEB128) encoder and decoder, with round-trip tests and a check against known encodings.
4. Benchmark `HashMap` with the default hasher against `FxHashMap` on a million `u64` keys with criterion.
5. Profile a slow version of your logscope (chapter 21) with `perf` or `cargo flamegraph`, fix the top item, and record the before and after.

### ⭐ Project: wavtool, a WAV file inspector and editor

- **Time:** 2–3 sessions.
- **Roadmap:** binary formats for the systems projects (the emulator's ROMs, the database's pages); compare with the Zig book's packed-struct parsing.
- **Teaches:** parsing a RIFF container with explicit little-endian fields, chunk iteration, validation, writing binary files, processing samples efficiently, benchmarking.
- **MVP:**
  - `wavtool info FILE` prints format, channels, sample rate, bits per sample, duration and the list of chunks.
  - `wavtool gain FILE OUT -6dB` scales 16-bit PCM samples with clamping, writing a valid WAV.
  - `wavtool gen OUT --freq 440 --secs 2` writes a sine wave.
  - Malformed files (bad magic, truncated chunks, unsupported formats) give errors, not panics.
- **Build it step by step:**
  1. `play new rust wavtool` with a library; write the `ByteReader` from exercise 1. *Check: tests for truncation.*
  2. Parse the RIFF header and iterate chunks (`id`, `size`, data, padding to even sizes). *Check: chunk list of a real WAV matches `ffprobe` or `sox --i`.*
  3. Parse the `fmt ` chunk into a struct; reject non-PCM formats with an error. *Check: tests with hand-built headers.*
  4. Write `gen` with a `ByteWriter` producing the header and samples (`i16::to_le_bytes`). *Check: the file plays and `info` reads it back.*
  5. Write `gain` with samples processed through `chunks_exact(2)` and `i16::from_le_bytes`, clamping with `clamp`. *Check: -6 dB halves peak amplitude within rounding; clipping is clamped.*
  6. Benchmark `gain` on a 100 MB file in release mode; remove allocations in the hot loop. *Check: throughput in MB/s recorded in the README.*
  7. Fuzz `info` with `cargo fuzz` (chapter 33) or random byte inputs in a test. *Check: no panics on 100 000 random inputs.*
- **Extensions:**
  - 24-bit and 32-bit float formats.
  - Mix two files; resample with linear interpolation.
- **Done when:** info matches an independent tool, generated files play, no input panics, and the README has the benchmark.
