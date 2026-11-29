# C++ Project Catalog

You finished the book. Here's what to build next, in C++. Everything below
follows the same rules as the chapter projects: write the spec first, MVP,
estimate, tests, README with lessons learned (roadmap §2), and the
presentation checklist in roadmap §12.8 for anything you want on your CV.

Sections:

1. [The book's ladder](#ladder): the 34 chapter projects in order
2. [Roadmap projects in C++](#roadmap): every §12 project, with notes on doing it in C++
3. [C++ flagship projects](#flagship): things C++ is *the* industry language for
4. [Hardware, Woz Path and signal projects](#beyond): roadmap §12.4–12.7 through a C++ lens
5. [The Engine Iceberg](#iceberg): roadmap §12.9's twenty engines in C++

<h2 id="ladder">1. The book's ladder</h2>

| Ch | Project | Roadmap link |
|---|---|---|
| 1 | Port Journal, C++ edition | rule #3 |
| 2 | fortune++ | warm-up |
| 3 | receipt | warm-up: initialization, `constexpr` |
| 4 | minitest (your own test harness) | the test-first habit |
| 5 | baseconv++ | #1 |
| 6 | cal++ | Zig ladder port |
| 7 | stats library | statlib step |
| 8 | inplace algorithms | C guide's array algorithms |
| 9 | fmtpara (paragraph formatter) | text tools |
| 10 | life++ | #4 |
| 11 | datekit (a `Date` class) | class design |
| 12 | raii-kit | resource management |
| 13 | strbuf (your own string) | rule of five |
| 14 | treemap (BST map) | #5 |
| 15 | matrix | #14b groundwork |
| 16 | jsonvalue | #10 (value type) |
| 17 | jsonparse | #10 |
| 18 | ledger (strong guarantee) | exception safety |
| 19 | mat (compile-time sized) | #14b groundwork |
| 20 | genalgo (constrained algorithms) | #5 |
| 21 | units (dimensional analysis) | §12.2 N-body helper |
| 22 | wordfreq++ | word-frequency challenge |
| 23 | minisearch | search engine |
| 24 | vec (your own `std::vector`) | #5 |
| 25 | exprlang | #12 warm-up |
| 26 | dupefind | #8 |
| 27 | hexview++ | #2 / #15 |
| 28 | hexview++ with CMake | #15 |
| 29 | zstream++ (zlib wrapper) | C interop; #7 groundwork |
| 30 | pgrep++ (thread pool) | §12.2 |
| 31 | microbench | §12.3 |
| 32 | ubhunt (bug zoo) | safety habits |
| 33 | hexview++ 1.0 | rule #3, release |
| 34 | CHIP-8 emulator | #11 |

<h2 id="roadmap">2. Roadmap projects in C++</h2>

The master list (roadmap §12) was written with C in mind. Every project on it
can be done in C++. The **C++ angle** column says what is different, or what
to focus on, when you do it in C++ instead of C. Rule: if you already did it in
C, the C++ version is a *design* exercise. Compare line counts, bug counts, and
which classes of bug became impossible.

### Stage 1–2

| # | Project | C++ angle | Time |
|---|---|---|---|
| 1 | Number base converter | done in ch. 5 (baseconv++) | n/a |
| 2 | hexview | done in ch. 27–28, released in 33 | n/a |
| 3 | wc clone | `std::istreambuf_iterator`, `string_view` over a mmap'd file; match `wc` byte-for-byte including `-m` (UTF-8) | 2–3 days |
| 4 | Game of Life | done densely in ch. 10 (life++); try a sparse `unordered_set<Point>` (ch. 22), or a dense `std::vector<std::uint8_t>` with SIMD-friendly neighbor counting | a weekend |
| 5 | Data-structures lab | done across ch. 14, 20 and 24 (treemap, genalgo, vec); add a hash table with open addressing (Robin Hood hashing) and benchmark against `std::unordered_map` | 1–2 weeks |
| 6 | cut, sort, uniq, tr | one CMake project, shared arg parser from ch. 27; `sort` with external merge sort for files bigger than RAM | 1 week each |
| 7 | Huffman compressor | `BitWriter`/`BitReader` classes, `std::priority_queue` for the tree, own file format, round-trip property test | 2–3 weeks |
| 8 | Duplicate file finder | done in ch. 26 | n/a |

### Pre-Stage 3, Stage 2.5, Stage 3

| # | Project | C++ angle | Time |
|---|---|---|---|
| 9 | Brainfuck interpreter | instructions as `std::vector<Op>` with pre-computed jump targets; then the Weird Shelf BF JIT (below) | one evening |
| 10 | JSON parser | done in ch. 16–17 | n/a |
| 11 | CHIP-8 emulator | done in ch. 34 | n/a |
| 12 | clox (*Crafting Interpreters* Part 2) | the book's C is a good fit as-is. In C++, do the *jlox* half (Part 1, Java) in C++ instead: the tree-walker maps cleanly onto ch. 25's AST (or a variant AST, ch. 16). Then do clox in C as written | 1–3 months |
| 13 | Particle sim / reaction-diffusion | SoA layout from ch. 31, raylib for display, Gray-Scott with a double-buffered grid | weekend per iteration |

### Stage 4–5

| # | Project | C++ angle | Time |
|---|---|---|---|
| 14a | Game Boy emulator | CPU as a class with an instruction table of member-function pointers or a generated `switch`; PPU as a state machine; pass Blargg's and mooneye test ROMs | 3–6+ months |
| 14b | Ray Tracing in One Weekend | build it on ch. 19's `mat` type; continue with *The Next Week* and *The Rest of Your Life*, then a software rasterizer | ~1 month per book |
| 15 | Port to Zig | the roadmap's Zig step; do it from your *C* version, as planned | 2–4 weeks |
| 16 | Redis-lite | epoll event loop wrapped in RAII, RESP parser with `std::expected`, `unordered_map` + TTL min-heap; benchmark with `redis-benchmark` | ~1 month |
| 17 | Bitcask storage engine | `std::filesystem` for segment files, CRC32 from ch. 21's `constexpr` table, `mmap` reads; crash-recovery test that kills the process mid-write | ~1 month |
| 18 | NATS-lite broker | subject trie for wildcard matching, per-connection write queues for backpressure, thread pool from ch. 30 | 1–2 months |
| 19 | Text editor (kilo-style) | RAII `RawMode` (ch. 12, 34), a gap buffer or piece table class, syntax highlighting with a tiny lexer | ~1 month |

### Gap drawer (§12.2)

| Project | C++ angle |
|---|---|
| Memory allocator | implement it as a `std::pmr::memory_resource` so every pmr container in your projects can run on it; compare against `new_delete_resource` |
| Threads: thread pool / parallel grep | done in ch. 30 |
| Custom ISA + assembler + VM trio | assembler with `std::variant` operands and two-pass label resolution; VM with a computed-goto dispatch loop (GCC extension) vs `switch`, measured |
| Embedded: bare-metal Pico | the Pico SDK is C/C++. Use C++ *without* exceptions or RTTI (`-fno-exceptions -fno-rtti`), `constexpr` lookup tables, RAII for peripherals |
| N-body → Barnes-Hut | the units type from ch. 21, a quadtree with arena allocation, SIMD force loop |
| Predator-prey ecosystem | an entity-component system (ECS) in SoA layout. Building one is a great C++ learning project in itself |
| Bootloader → tiny kernel | freestanding C++ (`-ffreestanding -fno-exceptions -fno-rtti -nostdlib`): you must provide `operator new`, global constructors, and `__cxa_pure_virtual`. That teaches you what the C++ runtime actually is |
| LC-3 VM | one weekend; good C++ warm-up before the Game Boy |

### Weird Shelf (§12.3): the best fits for C++

| Project | Why C++ suits it |
|---|---|
| Particle Life, falling sand, Lenia, evolving creatures | raylib + SoA + threads; these get faster with exactly ch. 30–31's skills |
| FFT spectrum analyzer TUI | `std::complex`, `constexpr` twiddle tables, the terminal rendering from ch. 34 |
| Chiptune tracker + synth | real-time audio callback (miniaudio, a C library wrapped in RAII), lock-free ring buffer between UI and audio threads |
| Braille path tracer | extends your ray tracer (#14b) straight into the terminal |
| PNG decoder, your own image format | `std::span<const std::byte>` parsing, CRC32 from ch. 21, fuzz with libFuzzer |
| Brainfuck JIT | `mmap` with `PROT_EXEC`, emit x86-64 bytes into a `std::vector<std::uint8_t>`, call through a function pointer |
| Tiny debugger (ptrace), strace clone, zprof | RAII around `ptrace`/`perf_event_open` file descriptors; ELF parsing with `std::span` |
| Deep-zoom Mandelbrot | a BigInt class (a good ch. 15 exercise) becomes a fixed-point bignum; perturbation theory as a stretch |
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


<h2 id="iceberg">5. The Engine Iceberg in C++</h2>

Roadmap §12.9 ranks twenty from-scratch engines by depth, from bits and
processes up to distributed systems. Here's how to do each one in C++, and which
chapters of this book prepare it. Rules as in the roadmap: no third-party
libraries in the core, finish it in one language before porting it, and keep
going past the happy path.

| # | Project | The C++ angle | Chapters |
|---|---|---|---|
| I1 | Huffman compressor | a `BitWriter` class with RAII flush, `std::priority_queue` of node indexes, round-trip GoogleTests | 12, 22, 26 |
| I2 | grep + Thompson NFA | `std::vector<State>` with index links, `std::variant` for regex AST nodes; benchmark against `std::regex`, which backtracks | 16, 22, 31 |
| I3 | Port scanner | a RAII `Fd` class over non-blocking sockets and `poll`; an `std::expected` per probe | 12, 17, 29 |
| I4 | Unix shell | `fork`/`execvp` via the C API (ch. 29) with a `std::vector<std::string>` → `char*` argv adapter; RAII pipe ends so no descriptor leaks | 12, 27, 29 |
| I5 | Raw ping and sniffer | headers parsed with `std::byteswap`/`std::bit_cast` into structs checked by `static_assert(sizeof...)` | 15, 29, 31 |
| I6 | HTTP/1.1 server | `epoll` behind an `EventLoop` class, `std::string_view` parsing with no copies, then compare with Boost.Beast | 9, 12, 30 |
| I7 | Reverse proxy / load balancer | the I6 event loop plus an upstream pool; health checks on a `std::jthread` | 30 |
| I8 | BitTorrent client | bencode as a recursive `std::variant` (the jsonvalue design from ch. 16), SHA-1 written yourself or via OpenSSL's C API | 16, 17, 29 |
| I9 | malloc + arena | replace global `operator new`, then write a `std::pmr::memory_resource` and run containers on it | 14, 22, 31 |
| I10 | Tiny Redis | RESP over `std::string_view`, an open-addressing hash table template, `redis-benchmark` numbers | 19, 22, 30 |
| I11 | LSM-tree KV store | RocksDB is C++: read its `db/` after yours; a skiplist memtable template with `std::atomic` for concurrent readers | 19, 30, 31 |
| I12 | B-tree page engine | a `Page` class over `std::span<std::byte, 4096>`, a buffer pool with pin counts (RAII pins) | 10, 12, 15 |
| I13 | Ray tracer | the canonical C++ project: operator overloading on `vec3` (ch. 15), `std::jthread` per row | 15, 19, 30 |
| I14 | CHIP-8 emulator | the book's capstone | 34 |
| I15 | Tree-walk + Pratt parser | AST as `std::variant` + `std::visit`, closures holding `std::shared_ptr<Env>`; exprlang (ch. 25) is the start | 16, 14, 25 |
| I16 | Bytecode VM + GC | clox in C++: a value type with `std::variant` or NaN-boxing via `std::bit_cast`; the GC replaces `shared_ptr` cycles | 13, 15, 21 |
| I17 | Container runtime | Linux C API from C++ with RAII for mounts and fds; most runtimes are Go or C, so a C++ one is unusual | 12, 29 |
| I18 | Kafka-style commit log | `mmap`ed index behind a RAII class, `sendfile`, and a lock-free single-producer append path | 29, 30, 31 |
| I19 | Raft | state machine with `std::variant` roles; deterministic simulation by injecting clock and network interfaces | 16, 25, 30 |
| I20 | Coding-agent harness | libcurl through its C API, a JSON library you wrote in ch. 16–17, the container from I17 for execution | 16, 17, 29 |
