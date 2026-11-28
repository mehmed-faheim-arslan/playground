# Rust Project Catalog

You finished the book. Here's what to build next, in Rust, under the usual
rules: spec, MVP, estimate, tests, README with lessons learned (roadmap
§2), plus the presentation checklist (roadmap §12.8) for anything going on
your CV.

1. [The book's ladder](#ladder)
2. [Roadmap projects in Rust](#roadmap): every §12 project, with the Rust angle
3. [Rust flagship projects](#flagship): where Rust is the industry's choice
4. [Embedded, Woz Path and signal projects](#beyond): roadmap §12.4–12.7 through a Rust lens

<h2 id="ladder">1. The book's ladder</h2>

| Ch | Project | Roadmap link |
|---|---|---|
| 1 | The Bug Ledger | rule #3 |
| 2 | fortune-rs | warm-up |
| 3 | conv-rs | #1 |
| 4 | Game of Life | #4 |
| 5 | hexview-rs | #2, §3 entry route |
| 6 | wc-rs | #3 |
| 7 | particles | #13 seed |
| 8 | Brainfuck interpreter | #9 |
| 9 | csvq | §13 data tools |
| 10 | markov | fun track |
| 11 | coreutils-rs workspace | #6 |
| 12 | plotter | tooling |
| 13 | pathfind (A*) | algorithms |
| 14 | zero-copy JSON | #10 |
| 15 | lsys | fun track, graphics |
| 16 | vfs (Rc and arena versions) | systems toy |
| 17 | pgrep-rs | §12.2 threads |
| 18 | huff | #7 |
| 19 | redis-lite | #16 |
| 20 | arena + FFI bridge | §12.2 allocator |
| 21 | Bitcask | #17 |

<h2 id="roadmap">2. Roadmap projects in Rust</h2>

The roadmap (§3) says Rust's payoff is strongest "in large codebases,
concurrency, safety-critical tooling", and that the entry route is porting
hexview, which you did in chapter 5. Below is every §12 project with what's
different, or what to focus on, when you do it in Rust.

### Stages 1–3

| # | Project | Rust angle | Time |
|---|---|---|---|
| 1–4 | conv, hexview, wc, Life | done in ch. 3–6 | n/a |
| 5 | Data-structures lab | the classic Rust gauntlet: singly linked list (`Option<Box>`), doubly linked (`Rc<RefCell>`/`Weak`, then raw pointers with Miri), hash table with open addressing, all generic with iterators | 2–3 weeks |
| 6 | cut, sort, uniq, tr | done in ch. 11 | n/a |
| 7 | Huffman | done in ch. 18 | n/a |
| 8 | Duplicate file finder | ch. 18 ex. 5; then parallelize hashing with `rayon` and compare with your thread pool | a few days |
| 9 | Brainfuck | done in ch. 8; add the JIT from the Weird Shelf with `memmap2` + raw x86-64 bytes | 1 week |
| 10 | JSON parser | done in ch. 14 (zero-copy) | n/a |
| 11 | CHIP-8 emulator | `struct Chip8 { mem: [u8; 4096], v: [u8; 16], … }`, opcodes decoded into an `enum Instr` (decode, then execute, and the enum makes the disassembler free), `macroquad` or `minifb` frontend, `wasm32` target so it runs in a browser | 2–6 weeks |
| 12 | clox | do *Crafting Interpreters* Part 2 in Rust: the GC and `Value` representation force real `unsafe` design decisions. Or do it in C as the book does and port the VM afterwards | 1–3 months |
| 13 | Particle sim / reaction-diffusion | extend ch. 7's particles; `rayon` for the update step; `pixels` or `macroquad` for display | weekend per iteration |

### Stages 4–5

| # | Project | Rust angle | Time |
|---|---|---|---|
| 14a | Game Boy emulator | ownership makes the CPU↔bus↔PPU split explicit: CPU owns nothing but registers, `Bus` owns memory and devices, and each step takes `&mut Bus`. Passing Blargg/mooneye tests is the done-when | 3–6+ months |
| 14b | Ray tracing | follow *Ray Tracing in One Weekend* in Rust (operator traits from ch. 12, `rayon` for rows); compare with the C++ version from the C++ book if you did both | ~1 month |
| 15 | Port to Zig | n/a: that's the Zig step | n/a |
| 16 | Redis-lite | done in ch. 19; then the tokio port (ch. 21 ex. 3) | n/a |
| 17 | Bitcask | done in ch. 21; next step up: an LSM tree (memtable skiplist, SSTables, bloom filters, leveled compaction) | 1–2 months |
| 18 | NATS-lite broker | tokio, a subject trie with wildcard matching, bounded per-client channels for backpressure, and a protocol parser tested at every split point (ch. 19) | 1–2 months |
| 19 | Text editor | `crossterm` raw mode with RAII restore, a rope or piece table, syntax highlighting; read `helix` or `kibi` afterwards | ~1 month |

### Gap drawer (§12.2)

| Project | Rust angle |
|---|---|
| Memory allocator | done in ch. 20 as `GlobalAlloc`; extend to a slab allocator |
| Thread pool / parallel grep | done in ch. 17 |
| Custom ISA + assembler + VM | `enum Instr` + `TryFrom<u32>` decoding, an assembler with `Result`-based error reporting (line:col), a property test that `decode(encode(i)) == i` |
| Embedded: bare-metal Pico | `rp235x-hal` / `embassy`: blinky → UART console → data logger (see §4 below) |
| N-body → Barnes-Hut | a quadtree in an index arena (ch. 16), `rayon` for force computation |
| Predator-prey ecosystem | `bevy` ECS, or your own minimal ECS (archetype storage in `Vec`s) |
| Bootloader → tiny kernel | Philipp Oppermann's "Writing an OS in Rust" blog is the standard path; do the RISC-V version on QEMU to connect with the Woz Path's FPGA CPU |
| LC-3 VM | one weekend; an `enum` decoder plus a memory-mapped keyboard |

### Weird Shelf (§12.3): the best fits for Rust

| Project | Why Rust suits it |
|---|---|
| Userspace TCP/IP stack (TUN) | parsing untrusted packets is where memory safety pays for itself; `enum` state machines for TCP states |
| Tiny debugger, strace clone, zprof | the `nix` crate for `ptrace`/`perf_event_open`, `object`/`gimli` crates for ELF/DWARF |
| PNG decoder, own image format | DEFLATE inflate over `&[u8]` with no `unsafe`; fuzz with `cargo fuzz` |
| git-on-zdb | build it on your ch. 21 Bitcask; git's object model as `enum Object` |
| Core War arena, tiny Prolog, esolang | enums and pattern matching make interpreters pleasant |
| FFT spectrum analyzer, chiptune tracker | `cpal` for audio I/O, a lock-free SPSC ring buffer between the audio and UI threads |
| Falling sand, Particle Life, Lenia | `wasm32` + `pixels`: put the simulation in a browser so recruiters can play with it |
| Deep-zoom Mandelbrot | a fixed-point bignum type with operator traits; `rayon` per tile |

<h2 id="flagship">3. Rust flagship projects</h2>

| Project | Industry | MVP | Done when | Time |
|---|---|---|---|---|
| **LSM-tree storage engine** | databases | memtable (skiplist), WAL, SSTables with block index + bloom filters, leveled compaction | crash-test harness (as in ch. 21) passes; YCSB numbers vs RocksDB-via-bindings | 2 months |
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
