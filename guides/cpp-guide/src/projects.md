# C++ Project Catalog

You finished the book. Here's what to build next, in C++. Everything below
follows the same rules as the chapter projects: write the spec first, MVP,
estimate, tests, README with lessons learned (roadmap §2), and the
presentation checklist in roadmap §12.8 for anything you want on your CV.

Sections:

1. [The book's ladder](#ladder): the 21 chapter projects in order
2. [Roadmap projects in C++](#roadmap): every §12 project, with notes on doing it in C++
3. [C++ flagship projects](#flagship): things C++ is *the* industry language for
4. [Hardware, Woz Path and signal projects](#beyond): roadmap §12.4–12.7 through a C++ lens

<h2 id="ladder">1. The book's ladder</h2>

| Ch | Project | Roadmap link |
|---|---|---|
| 1 | Pain Journal | rule #3 |
| 2 | fortune++ | warm-up |
| 3 | conv++ | #1 |
| 4 | calc REPL | Stage 1 |
| 5 | wordfreq | #3 sibling |
| 6 | Rational | Stage 1 design |
| 7 | hexview++ | #2 |
| 8 | Vec (IntVec, rule of five) | #5 |
| 9 | BST ordered map | #5 |
| 10 | BigInt | §12.3 Mandelbrot feeder |
| 11 | Vec&lt;T&gt; + RingBuffer&lt;T&gt; | #5 |
| 12 | Units (dimensional analysis) | §12.2 N-body helper |
| 13 | minisearch | Stage 2→3 |
| 14 | logscope | §13 data tools |
| 15 | JSON parser | #10 |
| 16 | exprlang (virtual + variant) | #12 warm-up |
| 17 | dupefind++ | #8 |
| 18 | Ray Tracing in One Weekend | #14b |
| 19 | Thread pool + parallel grep | §12.2 |
| 20 | Memory-hierarchy microbench + RT optimization | §12.3 |
| 21 | CHIP-8 emulator | #11 |

<h2 id="roadmap">2. Roadmap projects in C++</h2>

The master list (roadmap §12) was written with C in mind. Every project on it
can be done in C++. The **C++ angle** column says what is different, or what
to focus on, when you do it in C++ instead of C. Rule: if you already did it in
C, the C++ version is a *design* exercise. Compare line counts, bug counts, and
which classes of bug became impossible.

### Stage 1–2

| # | Project | C++ angle | Time |
|---|---|---|---|
| 1 | Number base converter | done in ch. 3 (conv++) | n/a |
| 2 | hexview | done in ch. 7 | n/a |
| 3 | wc clone | `std::istreambuf_iterator`, `string_view` over a mmap'd file; match `wc` byte-for-byte including `-m` (UTF-8) | 2–3 days |
| 4 | Game of Life | sparse `unordered_set<Point>` (ch. 13 ex. 3), or a dense `std::vector<std::uint8_t>` with SIMD-friendly neighbor counting | a weekend |
| 5 | Data-structures lab | done across ch. 8, 9, 11; add a hash table with open addressing (Robin Hood hashing) and benchmark against `std::unordered_map` | 1–2 weeks |
| 6 | cut, sort, uniq, tr | one CMake project, shared arg parser from ch. 17; `sort` with external merge sort for files bigger than RAM | 1 week each |
| 7 | Huffman compressor | `BitWriter`/`BitReader` classes, `std::priority_queue` for the tree, own file format, round-trip property test | 2–3 weeks |
| 8 | Duplicate file finder | done in ch. 17 | n/a |

### Pre-Stage 3, Stage 2.5, Stage 3

| # | Project | C++ angle | Time |
|---|---|---|---|
| 9 | Brainfuck interpreter | instructions as `std::vector<Op>` with pre-computed jump targets; then the Weird Shelf BF JIT (below) | one evening |
| 10 | JSON parser | done in ch. 15 | n/a |
| 11 | CHIP-8 emulator | done in ch. 21 | n/a |
| 12 | clox (*Crafting Interpreters* Part 2) | the book's C is a good fit as-is. In C++, do the *jlox* half (Part 1, Java) in C++ instead: the tree-walker maps cleanly onto ch. 16's variant AST. Then do clox in C as written | 1–3 months |
| 13 | Particle sim / reaction-diffusion | SoA layout from ch. 20, raylib for display, Gray-Scott with a double-buffered grid | weekend per iteration |

### Stage 4–5

| # | Project | C++ angle | Time |
|---|---|---|---|
| 14a | Game Boy emulator | CPU as a class with an instruction table of member-function pointers or a generated `switch`; PPU as a state machine; pass Blargg's and mooneye test ROMs | 3–6+ months |
| 14b | Ray Tracing in One Weekend | done in ch. 18; continue with *The Next Week* and *The Rest of Your Life*, then a software rasterizer | ~1 month per book |
| 15 | Port to Zig | the roadmap's Zig step; do it from your *C* version, as planned | 2–4 weeks |
| 16 | Redis-lite | epoll event loop wrapped in RAII, RESP parser with `std::expected`, `unordered_map` + TTL min-heap; benchmark with `redis-benchmark` | ~1 month |
| 17 | Bitcask storage engine | `std::filesystem` for segment files, CRC32 from ch. 12, `mmap` reads; crash-recovery test that kills the process mid-write | ~1 month |
| 18 | NATS-lite broker | subject trie for wildcard matching, per-connection write queues for backpressure, thread pool from ch. 19 | 1–2 months |
| 19 | Text editor (kilo-style) | RAII `RawMode` from ch. 7, a gap buffer or piece table class, syntax highlighting with a tiny lexer | ~1 month |

### Gap drawer (§12.2)

| Project | C++ angle |
|---|---|
| Memory allocator | implement it as a `std::pmr::memory_resource` so every pmr container in your projects can run on it; compare against `new_delete_resource` |
| Threads: thread pool / parallel grep | done in ch. 19 |
| Custom ISA + assembler + VM trio | assembler with `std::variant` operands and two-pass label resolution; VM with a computed-goto dispatch loop (GCC extension) vs `switch`, measured |
| Embedded: bare-metal Pico | the Pico SDK is C/C++. Use C++ *without* exceptions or RTTI (`-fno-exceptions -fno-rtti`), `constexpr` lookup tables, RAII for peripherals |
| N-body → Barnes-Hut | the Units type from ch. 12, a quadtree with arena allocation, SIMD force loop |
| Predator-prey ecosystem | an entity-component system (ECS) in SoA layout. Building one is a great C++ learning project in itself |
| Bootloader → tiny kernel | freestanding C++ (`-ffreestanding -fno-exceptions -fno-rtti -nostdlib`): you must provide `operator new`, global constructors, and `__cxa_pure_virtual`. That teaches you what the C++ runtime actually is |
| LC-3 VM | one weekend; good C++ warm-up before the Game Boy |

### Weird Shelf (§12.3): the best fits for C++

| Project | Why C++ suits it |
|---|---|
| Particle Life, falling sand, Lenia, evolving creatures | raylib + SoA + threads; these get faster with exactly ch. 19–20's skills |
| FFT spectrum analyzer TUI | `std::complex`, `constexpr` twiddle tables, a terminal UI class from ch. 21 |
| Chiptune tracker + synth | real-time audio callback (miniaudio, a C library wrapped in RAII), lock-free ring buffer between UI and audio threads |
| Braille path tracer | extends your ch. 18 ray tracer straight into the terminal |
| PNG decoder, your own image format | `std::span<const std::byte>` parsing, CRC32 from ch. 12, fuzz with libFuzzer |
| Brainfuck JIT | `mmap` with `PROT_EXEC`, emit x86-64 bytes into a `std::vector<std::uint8_t>`, call through a function pointer |
| Tiny debugger (ptrace), strace clone, zprof | RAII around `ptrace`/`perf_event_open` file descriptors; ELF parsing with `std::span` |
| Deep-zoom Mandelbrot | your BigInt from ch. 10 becomes a fixed-point bignum; perturbation theory as a stretch |
| 4 KB demo | C++ with `-Os -fno-exceptions -fno-rtti -nostartfiles`, own `_start`. Learn what every byte is |
| Core War, quine relay, tiny Prolog, esolang | all fine in C++; Prolog's unification is a nice `std::variant` exercise |

<h2 id="flagship">3. C++ flagship projects</h2>

These are areas where C++ is the language of the industry. One of them,
finished and presented well (roadmap §12.8), tells an employer in that field
that you can already do the job.

| Project | Industry | MVP | Done when | Time |
|---|---|---|---|---|
| **ECS game engine core** | games | archetype-based entity-component system, a job system on your thread pool, a fixed-timestep loop, raylib or SDL3 rendering; a small game built *on* it | 100k entities at 60 fps, measured; the game is playable | 2–3 months |
| **Vulkan renderer** | graphics, games | instance → swapchain → triangle → depth → textured mesh → a camera → PBR shading | renders glTF models (Sponza); validation layers clean | 2–3 months |
| **Audio plugin (CLAP/VST3)** | audio | a stereo delay or state-variable filter with parameter smoothing and a minimal GUI | loads in a real DAW (Bitwig/Reaper), passes `clap-validator`/`pluginval` | 1 month |
| **Order-book matching engine** | trading/HFT | limit/market/cancel orders, price-time priority, intrusive lists per price level, nanosecond latency histogram | replays a day of exchange-format data; p99 latency in the README | 3–4 weeks |
| **Columnar query engine** | databases/analytics | read CSV/Parquet-lite into columns, vectorized filter/project/aggregate operators, a tiny SQL subset | answers TPC-H Q1/Q6 on SF1 data; compared with DuckDB | 2 months |
| **LLVM backend for your language** | compilers | lower your exprlang/Lox AST to LLVM IR through the C++ API, JIT with ORC, emit object files | `fib(35)` runs at native speed; compare with your tree walker | 1–2 months |
| **Dear ImGui tooling** | games, tools | a live debugger UI for your CHIP-8/Game Boy: memory viewer, disassembly, breakpoints, VRAM/tile viewer | used to fix at least one real emulator bug (write it up) | 2–3 weeks |
| **Robotics stack (ROS 2 node)** | robotics | your self-balancing robot's (§12.6) controller as a ROS 2 node with telemetry topics and rosbag replay | replays recorded runs and plots PID response | 1 month |
| **Physics engine** | games, simulation | rigid bodies, SAT/GJK collision, sequential-impulse solver, a broadphase on a BVH | stable stack of 20 boxes; benchmark scene | 2 months |

<h2 id="beyond">4. Hardware, Woz Path, and signal projects (roadmap §12.4–12.7)</h2>

The roadmap's new sections are language-neutral. These are the ones where C++
is the strongest choice, or a strong one:

- **Woz Path (§12.4):** the host-side tools (W4's EEPROM programmer CLI, the
  W9 Apple II emulator, the digital logic simulator in §12.7). Emulators are
  natural C++ territory: value-type machine state, `std::array` memory,
  ImGui debuggers.
- **Hardware + software (§12.6):** the logic-analyzer host app and protocol
  decoders, the SDR demodulator / ADS-B decoder (`std::complex<float>`,
  SIMD), the satellite tracker's SGP4, the pen-plotter's SVG→path optimizer,
  the synth firmware (Pico SDK is C/C++).
- **Signal projects (§12.7):** order-book engine, audio plugin, neural net +
  autograd, SPICE-lite, TrueType rasterizer, video decoder, fluid sim,
  procedural planet, spreadsheet engine. C++ is the industry language for
  every one of them.

Open the roadmap at §12.4 for the full tables with fits, uniqueness notes and
time estimates.
