# Zig Project Catalog

You finished the book. Zig already has the most detailed project specs in
this bundle: **[`../projects.html`](../projects.html)** holds Tier 0 (core
ladder), Tier 1 (regex engine, malloc, Forth, terminal 3D, custom ISA trio,
WASM interpreter, green threads, storage engine), Tier 2 (bootable kernel,
Game Boy, WASM runtime) and Tier 3 (all 25 Weird Shelf projects), each with
phases, steps, extensions and done-when criteria. This page doesn't repeat
those specs. It maps the book's ladder and the **whole roadmap**, including
the new §12.4–12.7, onto Zig, and links to the specs where they exist.

Same rules as always: spec, MVP, estimate, tests (`zig test` is the run
button), README with lessons learned, and roadmap §12.8's presentation
checklist for anything on your CV.

1. [The book's ladder](#ladder)
2. [Roadmap projects in Zig](#roadmap)
3. [Where Zig shines](#flagship)
4. [Woz Path, electronics and signal projects](#beyond)
5. [The Engine Iceberg](#iceberg): roadmap §12.9's twenty engines in Zig

<h2 id="ladder">1. The book's ladder</h2>

| Ch | Project | Roadmap link |
|---|---|---|
| 1 | The Port Journal | rule #3 |
| 2 | fortune-zig | warm-up |
| 3 | units | warm-up: `const` versus `var` |
| 4 | kata | Zig ladder: Operators → calc; the test-first habit |
| 5 | baseconv | #1, port of the C base converter |
| 6 | amort | money is not a float |
| 7 | cal | Zig ladder: control flow → small CLI tools |
| 8 | roman | Stage 1 kata |
| 9 | solver | §15 numerical methods |
| 10 | life | #4 |
| 11 | pool-list | #5, linked list without malloc |
| 12 | csvsplit | CSV tools, zero-copy parsing |
| 13 | particles | simulations, the game-loop shape |
| 14 | maze | §15 breadth-first search |
| 15 | baseconv v2 | #1, error handling half of the port |
| 16 | calc | interpreters: tokenizer and parser |
| 17 | txn | undo on failure (transactions) |
| 18 | poker | modelling with enums |
| 19 | stackvm | Tier 1 custom ISA warm-up |
| 20 | chip8-decode | #11 part 1 |
| 21 | ast | interpreters: parse, then evaluate |
| 22 | wordfreq | word-frequency challenge |
| 23 | crc | checksums for the file tools |
| 24 | tojson | #10, serialization by reflection |
| 25 | zwc | #3 |
| 26 | dupfind | #8 |
| 27 | hexview-zig | **#15**, the official port |
| 28 | hexview library | #15, packaged for reuse |
| 29 | zlib-zig | using C libraries; #7 groundwork |
| 30 | mandel | parallel rendering |
| 31 | mandel-simd | SIMD |
| 32 | malloc-zig | Tier 1 malloc |
| 33 | hexview 1.0 | rule #3, release-ready |
| 34 | CHIP-8 emulator | **#11** |

<h2 id="roadmap">2. Roadmap projects in Zig</h2>

The roadmap's plan for Zig (§3) is to **port** finished C projects. So for each
§12 project, the column says whether to port it or write it fresh in Zig, and
what to focus on.

### Main sequence (§12)

| # | Project | Zig angle | Spec |
|---|---|---|---|
| 1–4 | conv, hexview, wc, Life | done in the book (ch. 5 and 15, 27–28, 25, 10) | none |
| 5 | Data-structures lab | ch. 11 (pool-list) and ch. 22 (`ArrayList`, hash maps) cover most of it; add an intrusive list with `@fieldParentPtr` (ch. 32) and compare with `std.DoublyLinkedList` | none |
| 6 | cut, sort, uniq, tr | port your C versions one tool at a time; golden tests against GNU in `zig build test` | none |
| 7 | Huffman | port from C by compiling your C code into the build first (ch. 29), then replacing it piece by piece; a `BitWriter` over `*std.Io.Writer` (ch. 25) | none |
| 8 | Duplicate file finder | done in ch. 26 (dupfind); extension: partial-hash staging with `std.hash.Wyhash` | none |
| 9 | Brainfuck | write fresh after ch. 19 (stackvm is the same shape); JIT in Tier 3 | `../projects.html` Tier 3 |
| 10 | JSON parser | ch. 24's tojson is the writer half; write the parser fresh, then compare with `std.json`'s source: it's comptime-driven, which makes a good reading exercise | none |
| 11 | CHIP-8 | done in ch. 20 (decoder) and ch. 34 (emulator) | none |
| 12 | clox | Crafting Interpreters Part 2 in Zig: tagged-union `Value`, an arena for the compiler, a real GC with allocator plumbing. Very instructive | Tier 1 Forth is the warm-up |
| 13 | Particle sim / reaction-diffusion | `@Vector` for the update, threads by rows, raylib via build.zig | none |
| 14a | Game Boy emulator | `packed struct` registers and flags, `u4`/`u12` widths, comptime opcode tables | `../projects.html` Tier 2 |
| 14b | Ray tracing | port your C++ or C version; `@Vector(3, f64)` as the Vec3 type | none |
| 15 | **Port to Zig** | done: hexview-zig (ch. 27, 28, 33) | Tier 0 |
| 16 | Redis-lite | `std.Io` networking and `std.Io.Group` for concurrency (read `lib/std/Io.zig`: the 0.17 I/O model is built for this) | none |
| 17 | Bitcask | atomic writes from ch. 26, CRC32 from ch. 23's comptime table, `readInt`/`writeInt` records from ch. 20 | Tier 1 storage engine |
| 18 | NATS-lite | subject trie in an arena, per-connection bounded queues | none |
| 19 | Text editor | raw mode with `std.posix.tcgetattr`/`tcsetattr` (ch. 34), a gap buffer, `defer` restoring the terminal (ch. 17) | none |

### Gap drawer (§12.2)

| Project | Zig angle | Spec |
|---|---|---|
| Memory allocator | done in ch. 32 (malloc-zig); next, run your other projects on it | Tier 1 malloc |
| Threads / parallel grep | `std.Io.Group` tasks per file, a `std.Io.Queue` for results (ch. 30) | none |
| Custom ISA + assembler + VM | grow ch. 19's stackvm; comptime-generated decode tables (ch. 23), `packed struct(u32)` instruction formats (ch. 20) | Tier 1 ISA trio |
| Embedded: bare-metal Pico | Zig's best niche: cross-compiles out of the box, `volatile` MMIO pointers, `packed struct` registers, `ReleaseSmall` | §4 below |
| N-body → Barnes-Hut | `@Vector` force loop, quadtree in an arena | none |
| Predator-prey ecosystem | data-oriented: struct-of-arrays via `std.MultiArrayList` (read it: it's a good example of comptime type generation) | none |
| Bootloader → tiny kernel | freestanding target, a linker script in build.zig, inline assembly | Tier 2 kernel |
| LC-3 VM | one weekend; `u16` everywhere, a `switch` on 4-bit opcodes | none |

### Weird Shelf (§12.3)

All 25 have full phased specs in **`../projects.html` Tier 3**. The best
fits for Zig: the 4 KB demo (`ReleaseSmall`, no libc), the BF JIT, the tiny
debugger and strace clone (translated `ptrace` headers), zprof, the TCP/IP
stack over TUN, the PNG decoder (compare with `std.compress.flate`), Core War,
the quine relay (C ↔ Zig, of course), and Bare-metal display on Pico.

<h2 id="flagship">3. Where Zig shines</h2>

| Project | Why Zig | MVP | Done when | Time |
|---|---|---|---|---|
| **Cross-platform CLI with one-command releases** | cross-compilation with no toolchains | any finished tool + a `release` step building 5 targets | binaries for Linux/macOS/Windows/ARM from one command, published on GitHub Releases | 1 week |
| **Drop-in C build replacement** | `zig cc` / build.zig compile C | build an existing C library (zlib, sqlite, raylib, lua) with `build.zig` | builds and cross-compiles from a clean clone with only Zig installed | 1–2 weeks |
| **WASM toolchain project** | `wasm32-freestanding` and `wasm32-wasi` targets | run your CHIP-8 or Game of Life in a browser via WASM + a little JS | playable at a public URL | 1–2 weeks |
| **Bare-metal firmware without an SDK** | `volatile` MMIO, packed structs, comptime register maps | RP2040/RP2350: clocks, GPIO, UART, timer interrupts from the datasheet, no vendor SDK | blinky + UART shell + interrupt-driven timer, all from your code and the datasheet | 1 month |
| **Data-oriented game or sim** | `MultiArrayList`, no hidden allocations | a 100k-entity simulation (boids, falling sand) with an arena per frame | stable 60 fps with entity count and frame-time graph in the README | 3–4 weeks |
| **Contribute to Zig's std or a Zig project** (TigerBeetle, Bun, Ghostty, Mach) | the community is small and reachable | fix a doc bug or a small issue, with tests | merged PR | open-ended |

<h2 id="beyond">4. Woz Path, electronics, and signal projects (roadmap §12.4–12.7)</h2>

Zig is a strong fit for most of the new roadmap sections:

- **Woz Path (§12.4):** W4's EEPROM-programmer host tool (serial port through
  translated `termios`), W6/W7 cross-assembled with *your own* 6502 assembler
  written in Zig, the W9 Apple II emulator (`packed struct` 6502 flags from
  ch. 20 are exactly the status register), and W12, a Zig kernel on your own
  RISC-V core (`riscv32-freestanding` target, built by `zig build`).
- **Hardware + software (§12.6):** Pico PIO logic analyzer firmware, the
  CHIP-8 handheld (ch. 34's I/O-free core compiled for `thumb`), bare-metal
  RTOS (context switch in inline assembly, scheduler in Zig), the floppy flux
  reader, the CAN sniffer, and the thermal camera firmware.
- **Signal projects (§12.7):** the x86-64 assembler + ELF linker, the regex →
  DFA JIT, the GC lab on your Zig clox, the KVM hypervisor (`ioctl`s through
  translated headers), the container runtime, the TrueType rasterizer and the
  ANS compressor are all natural Zig projects. Check `std.compress`,
  `std.elf` and `std.os.linux` first, since std may already have the
  low-level types you need.

The full tables with fits, uniqueness notes and time estimates are in the
roadmap from §12.4 onwards.


<h2 id="iceberg">5. The Engine Iceberg in Zig</h2>

Roadmap §12.9 ranks twenty from-scratch engines by depth, from bits and
processes up to distributed systems. Here's how to do each one in Zig, and which
chapters of this book prepare it. Rules as in the roadmap: no third-party
libraries in the core, finish it in one language before porting it, and keep
going past the happy path.

| # | Project | The Zig angle | Chapters |
|---|---|---|---|
| I1 | Huffman compressor | a bit writer over `std.Io.Writer`, a priority queue from `std.PriorityQueue`, a `packed struct` file header | 20, 22, 25 |
| I2 | grep + Thompson NFA | states in an `ArrayList` arena indexed by `u32`; `comptime` can specialize the matcher for a fixed pattern as an extension | 21, 22, 23 |
| I3 | Port scanner | sockets from `std.os.linux.socket`/`connect` (non-blocking), `std.posix.poll`; one fixed array of pollfds, no allocation per probe | 11, 29, 30 |
| I4 | Unix shell | `std.process.spawn` first, then raw `fork`/`execve`/`waitpid`/`pipe2` from `std.os.linux`; sentinel-terminated argv (`[*:null]?[*:0]u8`) is a lesson in itself | 12, 26, 29 |
| I5 | Raw ping and sniffer | `extern struct`/`packed struct` headers with `std.mem.bigToNative`, checksums with wrapping `+%`; needs `CAP_NET_RAW` | 19, 20, 32 |
| I6 | HTTP/1.1 server | `epoll` from `std.os.linux`, a request parser over slices with no allocation, and `std.http` read *after* yours works | 12, 25, 30 |
| I7 | Reverse proxy / load balancer | one event loop with per-connection state structs in a pool; health checks on a timer fd | 21, 30 |
| I8 | BitTorrent client | bencode as a tagged union, SHA-1 from `std.crypto.hash.Sha1` (allowed: it's std), pieces in a bit set | 19, 22, 25 |
| I9 | malloc + arena | implement the `std.mem.Allocator` interface (`vtable`) over `mmap`, then test every earlier project on it; Zig is the best language on this list for it | 21, 32 |
| I10 | Tiny Redis | RESP parser on slices, your own hash map or `std.HashMap` with a custom context, expiry heap | 22, 24, 30 |
| I11 | LSM-tree KV store | SSTable blocks as `extern struct`s with explicit endianness; `fsync` discipline; bloom filter bit math | 20, 26, 32 |
| I12 | B-tree page engine | 4 KiB pages as `[4096]u8` with `std.mem.readInt` accessors; a page cache built on your allocator | 20, 21, 32 |
| I13 | Ray tracer | `@Vector(3, f64)` for vectors (ch. 31's SIMD), PPM through a buffered writer | 6, 31 |
| I14 | CHIP-8 emulator | the book's capstone | 34 |
| I15 | Tree-walk + Pratt parser | AST nodes as tagged unions in an arena; environments as hash maps; closures capture an environment pointer | 19, 21, 22 |
| I16 | Bytecode VM + GC | clox ports to Zig naturally: `NaN`-boxing with `@bitCast`, the GC as an `Allocator` wrapper that triggers collection | 20, 21, 23 |
| I17 | Container runtime | `clone` flags, `pivot_root` and `mount` through `std.os.linux`; cgroup files written with `std.Io.Dir` (ch. 26) | 26, 29 |
| I18 | Kafka-style commit log | segments with `mmap`ed index files, `sendfile` from `std.os.linux`, offsets as `u64` everywhere | 26, 30, 32 |
| I19 | Raft | a deterministic simulator is easy in Zig: inject an `Io`/clock interface, seed everything, no hidden allocation | 15, 24, 30 |
| I20 | Coding-agent harness | HTTP client from `std.http.Client`, JSON with `std.json`, tool execution inside your I17 container | 25, 27, 29 |
