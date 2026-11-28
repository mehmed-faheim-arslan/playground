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

<h2 id="ladder">1. The book's ladder</h2>

| Ch | Project | Roadmap link |
|---|---|---|
| 1 | The Port Journal | rule #3 |
| 2 | fortune-zig | warm-up |
| 3 | calc | Zig ladder: Operators → calc |
| 4 | statlib | test-first habit |
| 5 | conv-zig | #1, Zig ladder: while → conv |
| 6 | Game of Life | #4 |
| 7 | roman | Stage 1 |
| 8 | INI parser | Stage 1–2 error handling |
| 9 | safecp | crash-safety preview of #17 |
| 10 | wc-zig | #3 |
| 11 | Brainfuck | #9 |
| 12 | CHIP-8 disassembler | #11 part 1 |
| 13 | vec + comptime tables | #5, Zig ladder: comptime → vec |
| 14 | hashmap-zig | #5 |
| 15 | hexview-zig | **#15**, the official port |
| 16 | hexview-zig packaged | #15, graduated repo |
| 17 | port bridge | §3 incremental migration |
| 18 | SIMD Mandelbrot + CHIP-8 emulator | §12.3, #11 |

<h2 id="roadmap">2. Roadmap projects in Zig</h2>

The roadmap's plan for Zig (§3) is to **port** finished C projects. So for each
§12 project, the column says whether to port it or write it fresh in Zig, and
what to focus on.

### Main sequence (§12)

| # | Project | Zig angle | Spec |
|---|---|---|---|
| 1–4 | conv, hexview, wc, Life | done in the book (ch. 5, 15, 10, 6) | none |
| 5 | Data-structures lab | ch. 13–14 cover dynarray and hash map; add a linked list with `?*Node` and an intrusive list (`std.DoublyLinkedList` uses `@fieldParentPtr`: read it) | none |
| 6 | cut, sort, uniq, tr | port your C versions one tool at a time; golden tests against GNU in `zig build test` | none |
| 7 | Huffman | port from C via the ch. 17 port bridge; a `BitWriter` over `*std.Io.Writer` | none |
| 8 | Duplicate file finder | `dir.walk`, size → partial-hash → full-hash staging, `std.hash.Wyhash` | none |
| 9 | Brainfuck | done in ch. 11; JIT in Tier 3 | `../projects.html` Tier 3 |
| 10 | JSON parser | write fresh, then compare with `std.json`'s source: it's comptime-driven, which makes a good reading exercise | none |
| 11 | CHIP-8 | done in ch. 12 + 18 | none |
| 12 | clox | Crafting Interpreters Part 2 in Zig: tagged-union `Value`, an arena for the compiler, a real GC with allocator plumbing. Very instructive | Tier 1 Forth is the warm-up |
| 13 | Particle sim / reaction-diffusion | `@Vector` for the update, threads by rows, raylib via build.zig | none |
| 14a | Game Boy emulator | `packed struct` registers and flags, `u4`/`u12` widths, comptime opcode tables | `../projects.html` Tier 2 |
| 14b | Ray tracing | port your C++ or C version; `@Vector(3, f64)` as the Vec3 type | none |
| 15 | **Port to Zig** | done: hexview-zig (ch. 15–16) | Tier 0 |
| 16 | Redis-lite | `std.Io` networking and `std.Io.Group` for concurrency (read `lib/std/Io.zig`: the 0.17 I/O model is built for this) | none |
| 17 | Bitcask | crash-safety patterns from ch. 9 (`safecp`), CRC32 from ch. 13's comptime table | Tier 1 storage engine |
| 18 | NATS-lite | subject trie in an arena, per-connection bounded queues | none |
| 19 | Text editor | raw mode through translated `termios.h` (ch. 17), a gap buffer, `defer` restoring the terminal | none |

### Gap drawer (§12.2)

| Project | Zig angle | Spec |
|---|---|---|
| Memory allocator | implement the `std.mem.Allocator` interface yourself, then run your other projects on it | Tier 1 malloc |
| Threads / parallel grep | `std.Thread` + `std.Io.Mutex` + atomics (ch. 18) | none |
| Custom ISA + assembler + VM | comptime-generated decode tables, `packed struct(u32)` instruction formats | Tier 1 ISA trio |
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
  ch. 12 are exactly the status register), and W12, a Zig kernel on your own
  RISC-V core (`riscv32-freestanding` target, built by `zig build`).
- **Hardware + software (§12.6):** Pico PIO logic analyzer firmware, the
  CHIP-8 handheld (ch. 18's core module compiled for `thumb`), bare-metal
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
