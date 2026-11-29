# Rust Project Catalog

You finished the book. Here's what to build next, in Rust, under the usual
rules: spec, MVP, estimate, tests, README with lessons learned (roadmap
§2), plus the presentation checklist (roadmap §12.8) for anything going on
your CV.

1. [The book's ladder](#ladder)
2. [Roadmap projects in Rust](#roadmap): every §12 project, with the Rust angle
3. [Rust flagship projects](#flagship): where Rust is the industry's choice
4. [Embedded, Woz Path and signal projects](#beyond): roadmap §12.4–12.7 through a Rust lens
5. [The Engine Iceberg](#iceberg): roadmap §12.9's twenty engines in Rust

<h2 id="ladder">1. The book's ladder</h2>

| Ch | Project | Roadmap link |
|---|---|---|
| 1 | Port Journal, Rust edition | rule #3 |
| 2 | fortune-rs | warm-up |
| 3 | units-rs | warm-up: bindings, constants |
| 4 | kata-rs (test-first katas) | the test-first habit |
| 5 | baseconv-rs | #1 |
| 6 | cal-rs | Zig ladder port |
| 7 | solver-rs (roots and integrals) | §15 numerical methods |
| 8 | stack-rs (an owning linked stack) | #5 |
| 9 | inplace-rs (algorithms on `&mut [T]`) | C guide's array algorithms |
| 10 | csvsplit-rs | §13 data tools |
| 11 | datekit-rs | type design |
| 12 | stackvm-rs | #9 / #12 warm-up |
| 13 | iniparse | config parsing |
| 14 | calc-rs (expression evaluator) | #12 |
| 15 | wordfreq-rs | word-frequency challenge |
| 16 | hexkit workspace | #2 groundwork |
| 17 | vecmath | #14b groundwork |
| 18 | ring-rs (const generics) | #5 |
| 19 | lexer-rs (zero-copy) | #10 / #12 front end |
| 20 | eventbus-rs | callbacks, observers |
| 21 | logscope | log analysis |
| 22 | treemap-rs (BST map) | #5 |
| 23 | guardkit (resource guards) | resource management |
| 24 | pgrep-rs (thread pool) | §12.2 threads |
| 25 | dupfind-rs | #8 |
| 26 | hexview-rs | #2, §3 entry route |
| 27 | kvserver-rs | #16 |
| 28 | flagset (a bit-flags macro) | macro design |
| 29 | minivec (your own `Vec`) | #5, §12.2 allocator groundwork |
| 30 | Rust inside your C program | §3 migration path |
| 31 | wavtool | binary formats |
| 32 | chat-rs (async) | #18 groundwork |
| 33 | publish-ready crate | rule #3, release |
| 34 | CHIP-8 emulator | #11 |

<h2 id="roadmap">2. Roadmap projects in Rust</h2>

The roadmap (§3) says Rust's payoff is strongest "in large codebases,
concurrency, safety-critical tooling", and that the entry route is porting
hexview, which you did in chapter 26. Below is every §12 project with what's
different, or what to focus on, when you do it in Rust.

### Stages 1–3

| # | Project | Rust angle | Time |
|---|---|---|---|
| 1–4 | conv, hexview, wc, Life | conv and hexview are done in ch. 5 and 26; wc and Life are one-weekend ports using ch. 10's slices and ch. 25's buffered I/O | a weekend each |
| 5 | Data-structures lab | ch. 8 (stack), 18 (ring), 22 (treemap) and 29 (minivec) cover much of it; the rest is the classic Rust gauntlet: singly linked list (`Option<Box>`), doubly linked (`Rc<RefCell>`/`Weak`, then raw pointers with Miri), hash table with open addressing, all generic with iterators | 2–3 weeks |
| 6 | cut, sort, uniq, tr | one binary per tool in a workspace (ch. 16) with clap and the CLI conventions of ch. 26; diff against GNU output | 1 week each |
| 7 | Huffman | a `BinaryHeap` of `Reverse` weights for the tree (ch. 15), bit I/O over `Read`/`Write` (ch. 25, 31), round-trip property tests (ch. 33) | 2–3 weeks |
| 8 | Duplicate file finder | done in ch. 25; then parallelize hashing with `rayon` and compare with your thread pool | a few days |
| 9 | Brainfuck | ch. 12's stackvm is most of it: an `enum Op` with precomputed jump targets; add the JIT from the Weird Shelf with `memmap2` + raw x86-64 bytes | 1 week |
| 10 | JSON parser | ch. 19's lexer is the front end; an `enum Json<'src>` whose strings borrow from the input, recursive descent as in ch. 14, and fuzzing (ch. 33) | 1–2 weeks |
| 11 | CHIP-8 emulator | done in ch. 34: `struct Chip8 { mem: [u8; 4096], v: [u8; 16], … }`, opcodes decoded into an `enum Instr` (decode, then execute, and the enum makes the disassembler free), `macroquad` or `minifb` frontend, `wasm32` target so it runs in a browser | 2–6 weeks |
| 12 | clox | do *Crafting Interpreters* Part 2 in Rust: the GC and `Value` representation force real `unsafe` design decisions. Or do it in C as the book does and port the VM afterwards | 1–3 months |
| 13 | Particle sim / reaction-diffusion | ch. 17's vecmath for positions; `rayon` for the update step; `pixels` or `macroquad` for display | weekend per iteration |

### Stages 4–5

| # | Project | Rust angle | Time |
|---|---|---|---|
| 14a | Game Boy emulator | ownership makes the CPU↔bus↔PPU split explicit: CPU owns nothing but registers, `Bus` owns memory and devices, and each step takes `&mut Bus`. Passing Blargg/mooneye tests is the done-when | 3–6+ months |
| 14b | Ray tracing | follow *Ray Tracing in One Weekend* in Rust (operator traits from ch. 17's vecmath, `rayon` for rows); compare with the C++ version from the C++ book if you did both | ~1 month |
| 15 | Port to Zig | n/a: that's the Zig step | n/a |
| 16 | Redis-lite | ch. 27's kvserver is the core; add RESP and TTLs, then the tokio port (ch. 32 ex. 5) | 2–3 weeks |
| 17 | Bitcask | start from kvserver's append-only log (ch. 27): an in-memory index of offsets, compaction, crash recovery tests; next step up: an LSM tree (memtable skiplist, SSTables, bloom filters, leveled compaction) | 1–2 months |
| 18 | NATS-lite broker | tokio, a subject trie with wildcard matching, bounded per-client channels for backpressure, and a protocol parser tested at every split point (ch. 27), and ch. 32's chat-rs as the skeleton | 1–2 months |
| 19 | Text editor | `crossterm` raw mode with RAII restore, a rope or piece table, syntax highlighting; read `helix` or `kibi` afterwards | ~1 month |

### Gap drawer (§12.2)

| Project | Rust angle |
|---|---|
| Memory allocator | ch. 29's minivec uses `std::alloc`; write a bump and then a slab allocator as a `GlobalAlloc`, tested under Miri |
| Thread pool / parallel grep | done in ch. 24 |
| Custom ISA + assembler + VM | `enum Instr` + `TryFrom<u32>` decoding, an assembler with `Result`-based error reporting (line:col), a property test that `decode(encode(i)) == i` |
| Embedded: bare-metal Pico | `rp235x-hal` / `embassy`: blinky → UART console → data logger (see §4 below) |
| N-body → Barnes-Hut | a quadtree in an index arena (ch. 22), `rayon` for force computation |
| Predator-prey ecosystem | `bevy` ECS, or your own minimal ECS (archetype storage in `Vec`s) |
| Bootloader → tiny kernel | Philipp Oppermann's "Writing an OS in Rust" blog is the standard path; do the RISC-V version on QEMU to connect with the Woz Path's FPGA CPU |
| LC-3 VM | one weekend; an `enum` decoder plus a memory-mapped keyboard |

### Weird Shelf (§12.3): the best fits for Rust

| Project | Why Rust suits it |
|---|---|
| Userspace TCP/IP stack (TUN) | parsing untrusted packets is where memory safety pays for itself; `enum` state machines for TCP states |
| Tiny debugger, strace clone, zprof | the `nix` crate for `ptrace`/`perf_event_open`, `object`/`gimli` crates for ELF/DWARF |
| PNG decoder, own image format | DEFLATE inflate over `&[u8]` with no `unsafe`; fuzz with `cargo fuzz` |
| git-on-zdb | build it on your Bitcask (#17); git's object model as `enum Object` |
| Core War arena, tiny Prolog, esolang | enums and pattern matching make interpreters pleasant |
| FFT spectrum analyzer, chiptune tracker | `cpal` for audio I/O, a lock-free SPSC ring buffer between the audio and UI threads |
| Falling sand, Particle Life, Lenia | `wasm32` + `pixels`: put the simulation in a browser so recruiters can play with it |
| Deep-zoom Mandelbrot | a fixed-point bignum type with operator traits; `rayon` per tile |

<h2 id="flagship">3. Rust flagship projects</h2>

| Project | Industry | MVP | Done when | Time |
|---|---|---|---|---|
| **LSM-tree storage engine** | databases | memtable (skiplist), WAL, SSTables with block index + bloom filters, leveled compaction | crash-test harness (as in your Bitcask) passes; YCSB numbers vs RocksDB-via-bindings | 2 months |
| **Raft consensus library** | distributed systems | leader election, log replication, snapshots, a KV state machine; deterministic network simulation in tests (roadmap §12.7) | thousands of seeded fault-injection runs with a linearizability checker, all green | 2–3 months |
| **Container runtime** | cloud infra | namespaces, cgroups v2, `pivot_root`, overlayfs via `nix`; runs an Alpine rootfs | runs `busybox sh` isolated; README compares with `runc`'s spec compliance | 3–4 weeks |
| **eBPF tool with `aya`** | observability | trace `execve` or TCP retransmits, a live `ratatui` dashboard | works on your machine's kernel; overhead measured | 2–3 weeks |
| **Language server** for your own language (or Lox) | dev tools | `tower-lsp`: diagnostics, go-to-definition, hover, completion | works in Neovim/VS Code with a demo GIF | 1 month |
| **WASM runtime** | runtimes | binary decoder, validator, interpreter; WASI `fd_write` | passes a chosen subset of the official spec tests; runs a C program compiled with `clang --target=wasm32-wasi` | 2 months |
| **HTTP/1.1 + HTTP/2 server** on tokio | backend infra | routing, keep-alive, chunked transfer; then HPACK + streams | `h2spec` conformance subset passes; benchmarks vs `axum` | 1–2 months |
| **Firmware with embassy** | embedded | a sensor node: async tasks for I²C sensor, display, LoRa or BLE radio, low-power sleep | runs a week on a battery; power measurements in the README | 1–2 months |
| **Static analyzer / linter** | dev tools, security | parse a language subset (or use `tree-sitter`), implement 5 real lints with fix-its | runs on a real codebase and finds a real issue | 1 month |

<h2 id="beyond">4. Embedded, Woz Path, and signal projects (roadmap §12.4–12.7)</h2>

- **Woz Path (§12.4):** W4's EEPROM-programmer host CLI (`serialport`
  crate), the W9 cycle-accurate 6502/Apple II emulator (Klaus Dormann's
  tests as the done-when), and W12, a Rust kernel on your own RISC-V FPGA
  core (`riscv-rt`, `#![no_std]`).
- **Hardware + software (§12.6):** the most Rust-friendly entries are the
  bare-metal RTOS (do it in Rust *after* you've used embassy, to see what it
  does for you), the USB keyboard firmware (`usb-device` + your own HID
  descriptor), the CAN sniffer, the LoRa mesh messenger, the Tiny ML
  inference (fixed-point in `no_std`), and the SDR / ADS-B decoder on the host.
- **Signal projects (§12.7):** the deterministic simulation testing
  framework + Raft KV, the container runtime, the eBPF tool, the CRDT editor
  (`automerge` is Rust; build your own first), the regex→DFA JIT, the
  BitTorrent client, the DNS resolver with DNSSEC, and the order-book engine
  are all natural Rust projects.

The full tables with fits, uniqueness notes and time estimates are in the
roadmap from §12.4 onwards.


<h2 id="iceberg">5. The Engine Iceberg in Rust</h2>

Roadmap §12.9 ranks twenty from-scratch engines by depth, from bits and
processes up to distributed systems. Here's how to do each one in Rust, and which
chapters of this book prepare it. Rules as in the roadmap: no third-party
libraries in the core, finish it in one language before porting it, and keep
going past the happy path.

| # | Project | The Rust angle | Chapters |
|---|---|---|---|
| I1 | Huffman compressor | bit I/O over `Read`/`Write`, `BinaryHeap<Reverse<_>>` for the tree, proptest round-trips | 15, 25, 31 |
| I2 | grep + Thompson NFA | states in a `Vec` with `usize` links (no `Rc`), then read the `regex` crate's docs on its NFA/DFA design; ripgrep is the code to read | 15, 21, 22 |
| I3 | Port scanner | blocking `connect_timeout` with scoped threads first, then tokio with a semaphore; `mio` for the `poll` version | 24, 27, 32 |
| I4 | Unix shell | `std::process::Command` and `Stdio::piped()` first, then `fork`/`execvp` through the `libc` crate in unsafe for job control | 26, 29, 30 |
| I5 | Raw ping and sniffer | raw sockets via `libc` (or `socket2`), headers parsed with `from_be_bytes`, no unsafe casts | 30, 31 |
| I6 | HTTP/1.1 server | std `TcpListener` with a thread pool (ch. 24's), then tokio; compare your parser with `httparse` | 24, 27, 32 |
| I7 | Reverse proxy / load balancer | tokio, `copy_bidirectional`, health checks as tasks with `interval`; Cloudflare's Pingora is the code to read | 32 |
| I8 | BitTorrent client | bencode with serde-free hand parsing into an enum, async peers with tokio, pieces verified before write | 12, 14, 32 |
| I9 | malloc + arena | a `GlobalAlloc` over `mmap` (via `libc`), tested under Miri; then an arena returning `&'a mut T` | 19, 29, 30 |
| I10 | Tiny Redis | ch. 27's kvserver plus RESP and TTLs; tokio's `mini-redis` to read afterwards | 27, 32 |
| I11 | LSM-tree KV store | crash tests with `kill -9` in integration tests, bloom filter as a `Vec<u64>`, compaction on a background thread | 24, 25, 31 |
| I12 | B-tree page engine | pages as `[u8; 4096]` with typed accessor methods, a buffer pool returning guard types that unpin on `Drop` | 23, 31 |
| I13 | Ray tracer | vecmath (ch. 17) with operator traits, rayon over rows | 17, 24 |
| I14 | CHIP-8 emulator | the book's capstone | 34 |
| I15 | Tree-walk + Pratt parser | lexer-rs (ch. 19) as the front end, `enum Expr` with `Box`, environments as `Rc<RefCell<Env>>` (the honest use of it) | 12, 19, 22 |
| I16 | Bytecode VM + GC | the GC forces `unsafe` design decisions: a heap of `Vec<Object>` with indexes, or raw pointers with Miri | 22, 29 |
| I17 | Container runtime | the `nix` crate for `clone`, `mount`, `pivot_root`; youki is a production Rust runtime to read | 29, 30 |
| I18 | Kafka-style commit log | `memmap2` for the index, `sendfile` via `nix`, tokio for the broker protocol | 25, 31, 32 |
| I19 | Raft | the language's sweet spot: `enum Role`, a deterministic simulator via traits for clock/network, thousands of seeded runs in tests | 12, 17, 33 |
| I20 | Coding-agent harness | tokio + `reqwest` for streaming tool calls, a typed `enum ToolCall`, execution inside your I17 container, every step logged | 12, 30, 32 |
