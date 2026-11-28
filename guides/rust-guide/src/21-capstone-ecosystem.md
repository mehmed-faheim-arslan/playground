# Performance, the Ecosystem, and the Capstone

You've covered the language. This last chapter covers the things that make
you productive in it: making code fast, the crates everyone uses, where
Rust is heading (embedded, async), and a capstone that pulls everything
together.

## Performance

```sh
cargo build --release                    # always benchmark this, never debug
RUSTFLAGS="-C target-cpu=native" cargo build --release
perf record -g target/release/app && perf report      # profiling works as in C
cargo install flamegraph && cargo flamegraph          # one-command flame graphs
hyperfine 'target/release/app input' 'grep x input'   # CLI benchmarking
```

`[profile.release]` knobs: `lto = "fat"`, `codegen-units = 1`,
`panic = "abort"`, `debug = true` (symbols for profiling without losing
optimization).

What usually matters, in order (the same list as the C++ book, because the
hardware is the same):

1. **Algorithm and data layout.** `Vec` of structs or struct of `Vec`s;
   contiguous beats pointer-chasing.
2. **Allocation.** `with_capacity`, reuse buffers (`clear()` keeps
   capacity), arenas, `&str` instead of `String` in hot paths.
3. **Hashing.** Default `HashMap` uses SipHash (DoS-resistant, slower).
   `rustc-hash` / `ahash` for trusted keys.
4. **Bounds checks.** Usually free; when they show up in profiles, iterators
   or a single `assert!(i < len)` before a loop let the optimizer remove them.
5. **I/O buffering.** `BufWriter` + locked stdout.
6. **Parallelism.** `rayon` turns `.iter()` into `.par_iter()` for
   data-parallel loops. It's the easiest speedup in the ecosystem.

For micro-benchmarks use `criterion` (statistics, warm-up, outlier
detection) and `std::hint::black_box` to stop the optimizer deleting the
work.

## The crates you'll meet everywhere

| Need | Crate | Note |
|---|---|---|
| CLI args | `clap` (derive) | `--help` and errors for free |
| errors (apps / libs) | `anyhow` / `thiserror` | you wrote both by hand in ch. 9 |
| serialization | `serde` + `serde_json`, `toml`, `bincode` | derive `Serialize`/`Deserialize` |
| async runtime | `tokio` | servers, many connections |
| HTTP | `reqwest` (client), `axum` (server) | built on tokio |
| data parallelism | `rayon` | `par_iter()` |
| logging | `tracing` | structured, async-aware |
| testing | `proptest`, `insta` (snapshots), `criterion` | |
| graphics/games | `macroquad`, `wgpu`, `bevy` | `bevy` is an ECS engine |
| terminal UI | `ratatui`, `crossterm` | for your TUIs |
| embedded | `embassy`, `rp-hal`, `probe-rs` | see below |

Rule for your learning projects: **write it by hand first, then switch to
the crate and compare.** You did that for errors, thread pools, argument
parsing, and JSON. That comparison is what teaches you why the crate's API
looks the way it does.

## Embedded Rust: where the roadmap is headed

The roadmap lists "embedded Rust on STM32/Pico" as an entry route, and the
electronics sections (§12.4–12.6) are full of firmware projects. The
landscape:

- `#![no_std]`: no heap and no OS, only `core` (and `alloc` if you provide an
  allocator). Everything from chapters 3–15 still works.
- **PACs/HALs**: `rp235x-hal` / `rp2040-hal` (Pico), `stm32f4xx-hal`, which
  give typed access to registers. Peripherals are *owned values*: you can't
  configure pin 5 twice, because once it's moved into a UART you no longer
  have it. That's ownership applied to hardware.
- **embassy**: async/await on microcontrollers with no RTOS. Tasks are
  futures and interrupts wake them.
- **probe-rs**: flash and debug (`cargo run` flashes the board).

The first embedded project to do is blinky → UART echo → reading a sensor over
I²C → logging to flash. Then pick from roadmap §12.6.

## Declarative macros: `macro_rules!`

You've used macros since chapter 2 (`println!`, `vec!`, `assert_eq!`). Writing
your own is occasionally the right tool: when a function can't express it
(variable numbers of arguments, generating items, small DSLs).

```rust
macro_rules! square {
    ($x:expr) => { $x * $x };
}

macro_rules! hashmap {
    ($($key:expr => $value:expr),* $(,)?) => {{
        let mut m = std::collections::HashMap::new();
        $( m.insert($key, $value); )*
        m
    }};
}

fn main() {
    println!("{}", square!(1 + 2));     // 9, not 5
    let ages = hashmap! { "ada" => 36, "alan" => 41, };
    println!("{} {}", ages["ada"], ages.len());
}
```

Compare the C macro `#define SQUARE(x) x * x`, where `SQUARE(1 + 2)` expands
to `1 + 2 * 1 + 2 == 5`. A Rust macro matches *syntax trees*, not text:
`$x:expr` captures a whole expression, so the result is 9. Macros are also
*hygienic*: a variable named `m` inside the macro can't collide with a `m`
at the call site. `$( ... ),*` repeats a pattern; `$(,)?` allows a trailing
comma.

Rule of thumb: prefer functions and generics; write a macro only when they
can't do the job, and keep it small. **Procedural macros** (the
`#[derive(...)]` kind, written as a separate crate operating on token
streams with `syn` and `quote`) are the next level; read *The Little Book of
Rust Macros* when you need them.

## Async in one paragraph

`async fn` returns a future, a state machine the compiler generates from
your function. `.await` suspends it until the result is ready. A runtime
(tokio, or embassy on microcontrollers) polls futures when the OS says a
socket or timer is ready. You get thousands of concurrent tasks on a few
threads. The cost is extra concepts (pinning, `Send` futures, cancellation).
Learn it by porting your thread-based redis-lite to tokio (catalog project).
By then the blocking version will have taught you what the runtime is
doing for you.

## Where you are now

Look at the ladder: a converter, a Game of Life, a hex viewer, wc, a particle
system, a Brainfuck interpreter, a CSV query engine, a Markov generator, a
coreutils workspace, a plotting library, an A* framework, a zero-copy JSON
parser, an L-system renderer, a virtual filesystem (twice), a parallel grep,
a Huffman compressor, a Redis clone, and an allocator with a C bridge. That's
a lot of Rust you designed and wrote yourself.

Codebases worth reading, roughly from easier to harder: `ripgrep`, `bat`,
`hyperfine`, `mini-redis` (tokio's teaching example: compare with yours!),
`rustc`'s `library/alloc/src/vec`, `tokio`, `embassy`.

:::std
Published crates follow **Semantic Versioning** (Cargo's resolver assumes
it), declare an MSRV with `rust-version`, keep a CHANGELOG, and check their
dependencies with `cargo audit` or `cargo deny`. `cargo semver-checks` catches
accidental breaking changes. Details in chapter 22.
:::

## Exercises & Projects

### Drills

- `cargo flamegraph` one of your earlier projects and find its hottest function.
- Replace `HashMap` with `rustc_hash::FxHashMap` in `markov` and measure.
- Convert one hand-written `Display`+`Error` impl to `thiserror`, and your argument parser to `clap` derive. Compare line counts.
- Add `rayon` to a parallelizable exercise and compare with your scoped-thread version.
- Build any project with `panic = "abort"` + `lto` + `opt-level = "z"` and compare binary sizes.

### Exercises

1. Benchmark your `MinHeap` (ch. 13) vs `BinaryHeap` with `criterion` and write up the result.
2. Serialize your vfs (ch. 16) with `serde` + `bincode` and compare with your hand-written format.
3. Port `redis-lite` to tokio; compare throughput and memory at 50 and 5,000 connections.
4. Build a `ratatui` front end for `logscope`-style log analysis or for your pgrep results.
5. If you have a Pico: blinky → UART echo → I²C sensor with `embassy`. Write down which ownership rules you noticed on the hardware.

### ⭐ Project: Bitcask storage engine (roadmap #17), the Rust capstone

- **Time:** ~1 month.
- **Roadmap:** #17 Bitcask storage engine (§12 Stage 5): "append-only WAL, in-memory index, compaction, crash recovery; read the Bitcask paper first". Storage engines are a big Rust niche (TiKV, sled, fjall), and this project carries real weight on a CV.
- **Teaches:** binary formats, `Read`/`Write`/`Seek`, checksums, concurrency (readers during compaction), crash-safety testing, API design.
- **MVP:**
  - Read the Bitcask paper (Basho, 2010, 6 pages).
  - On-disk records: `crc32 | timestamp | key_len | value_len | key | value`, appended to the active segment file; tombstones for deletes.
  - In-memory "keydir": `HashMap<Vec<u8>, (file_id, offset, len)>`; `get` is one seek + one read.
  - Startup recovery scans segments and rebuilds the keydir; a torn final record (crash mid-write) is detected by CRC and truncated.
  - API: `open(dir)`, `get`, `put`, `delete`, `list_keys`, `sync`; a CLI and a tiny TCP front end (reuse your RESP parser from ch. 19 so `redis-cli` can talk to it).
- **Extensions:**
  - Compaction (merge) in a background thread while reads continue; hint files for fast startup.
  - Crash testing: a harness that `kill -9`s the process at random points during a write workload and verifies every acknowledged write survives.
  - Benchmarks (`criterion` + a YCSB-like workload) vs `sled` or SQLite.
  - Then go further: an LSM tree (memtable + SSTables + bloom filters) is the next project up. Pick it from the [project catalog](projects.html).
- **Done when:** the crash-test harness runs 1,000 kill cycles with zero lost acknowledged writes; README has the file format diagram, recovery algorithm, benchmark table, and the ADRs for your key decisions (roadmap rule #7).
