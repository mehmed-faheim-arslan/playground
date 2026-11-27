# My Complete Programming & Systems Engineering Roadmap

> **Version 2.4** — v2.4 adds the Weird Shelf (§12.3): deliberately one-of-a-kind builds for portfolio distinctiveness, and points the resource list (§10) at the local study bundles in `guides/`. v2.3 added the master project list (§12), the gap drawer (§12.2), and the complete codingchallenges.fyi catalog (§13). v2.2 integrated the merged C/Zig playground as the daily practice environment. Original roadmap refined with advice on sequencing, Zig/Rust strategy, architect-level knowledge, and complementary skills.

---

## 1. The Real Goal

The goal is **not** "learn C" or "learn systems programming." The goal is:

> **Become someone who can independently take an idea and turn it into finished software** — define it, scope it, design it, build it, debug it, and ship it with a README.

C, emulators, renderers, interpreters — these are the *terrain* the skill is trained on. The skill itself is the project process.

### Interest Spine

**Systems engineering + computer architecture + graphics + simulation**, with C as the foundation.

Broad interests (side quests, not the spine): emulators/VMs, embedded/electronics, programming-language engineering, networking/distributed systems, artificial life, mathematics/scientific computing.

---

## 2. The Core Rules

These rules govern everything below. They matter more than any individual project.

1. **Two tracks at all times:** one learning-track project (deliberate practice) + one fun-track project (cool stuff sized to current skill).
2. **One project per track at a time.** Never start a third.
3. **"Compiles" ≠ finished.** Finished means: works, handles reasonable errors, has a README explaining how to build/run it, and has tests or a test plan.
4. **MVP first.** Define the smallest genuinely useful version, build it end-to-end, *then* extend.
5. **Estimate every project.** Write the estimate down, compare with reality afterward.
6. **AI usage:** ask for hints, concept explanations, design feedback, code review, and test-case suggestions — never for complete solutions to paste in. The point is building the ability to reason through implementation.
7. **Write an ADR for every non-trivial decision** (see §7 — Architect Track).

### The Project Loop (apply to every project)

1. Define the problem in plain language
2. Set the scope (MVP)
3. Specify inputs and outputs
4. List constraints (memory, performance, dependencies, platform)
5. Research unknowns — APIs, concepts, docs — without copying a full solution
6. Sketch the design: components + pseudocode
7. Build a tiny working end-to-end version
8. Test: normal inputs, edge cases, invalid inputs, failures
9. Debug: compiler warnings, GDB, print-debugging, sanitizers
10. Improve: refactor, optimize, extend
11. Finish: README, build/run instructions, record lessons learned

---

## 3. Language Strategy: C → Zig → Rust

**Do not learn three languages at once.** Stagger them so each rides on the previous one.

### C — now (the foundation)

Non-negotiable. C is the foundation for computer architecture, emulators, embedded, and understanding what Zig and Rust are reacting against.

Topics in project-oriented order (learn each when a project needs it):

- **Foundation:** variables/types, operators, if/switch, loops, functions, arrays, strings, structs, enums
- **Memory & low-level:** pointers, pointer arithmetic, stack vs heap, malloc/calloc/realloc/free, lifetime & ownership, const, struct layout & alignment
- **Practical:** file I/O (fopen/fread/fwrite/fclose), argc/argv, error handling, header/source separation, compilation & linking, Makefiles, GDB, testing, sanitizers (ASan/UBSan), basic data structures (dynamic arrays, linked lists, stacks, queues, hash tables)

Standard compile flags:

```bash
cc -std=c17 -Wall -Wextra -Wpedantic -g -fsanitize=address,undefined -o program src/main.c
```

### Zig — second (~6–12 months in)

**Learn it by porting a finished C project** (hexview or CHIP-8), so you only fight the language, not the problem and the language simultaneously.

- Maps almost 1:1 onto C concepts: manual memory, no hidden control flow
- Learn: build system, slices, error handling, comptime, C interop
- Excellent for bare-metal/embedded (matches the electronics interest)
- Its toolchain can compile existing C code — migration is incremental

Zig tries slot into the same playground as the C ones: `make new PROJECT=<name> KIND=zig` creates `src/zig/<name>/`, and `make run PROJECT=<name>` handles either language (see §9).

### Rust — third, deferred until a real need

- Most expensive to learn: ownership/borrowing is a genuinely different mental model
- Payoff is strongest in large codebases, concurrency, safety-critical tooling
- Weak fit for the small solo hobby projects dominating the next two years
- Entry route when the time comes: port hexview again (classic ownership workout), or embedded Rust on STM32/Pico

**Mental model:** C teaches you the machine. Zig makes the machine pleasant. Rust makes the machine safe. Learn in that order so each one makes sense as an answer to the previous one's pain.

---

## 4. The Milestone Ladder

Each project reuses the previous one's skills and adds exactly one new thing.

### Stage 1 — C fundamentals + small finished programs

| Project | What it teaches |
|---|---|
| Number-system converter (dec/bin/hex/oct) | Loops, arithmetic, functions, input handling, formatting |
| **hexview** (hex dump tool) ⭐ first real project | Binary file I/O, argc/argv, chunking, error handling |
| Text-file analyser (lines/words/bytes/frequencies) | Strings, arrays, data structures |

**hexview spec (MVP):** accept filename as argument → open binary → read fixed-size chunks → print offset + hex bytes + printable ASCII (dots for non-printable) → handle missing file and read errors. Extensions: configurable row width, offset selection, compare with `xxd`, test empty files and non-multiple sizes.

**Goal of stage:** finish small projects without a tutorial directing every step.

### Stage 2 — Memory, tools, and the terminal

- Pointers, dynamic memory, structs, modular code, Makefiles, Git, GDB, sanitizers
- Basic data structures implemented by hand
- Unix fluency: shell, pipes, grep/awk/sed, ssh
- **Fun warm-up:** Conway's Game of Life in the terminal (~100 lines, pure arrays, one weekend)

**Goal of stage:** build and debug multi-file programs comfortably.

### Stage 2.5 — CHIP-8 Emulator ⭐ first cool project

The single best first substantial project:

- Needs only Stage 1–2 C: arrays, structs, file I/O, a main loop
- It *is* a tiny computer: CPU (35 opcodes), 4KB RAM, timers, keypad input, 64×32 display
- Completable in 2–6 weeks; public test ROMs verify correctness
- Use **raylib** (or SDL2) for window/graphics/input — minimal pure-C API, reusable for later graphics projects

Sequence: get the CPU cycle loop + opcodes working headless → pass test ROMs → wire up display + input → add sound timer → write the README.

**Goal of stage:** go from "CLI tools" to "I built a working virtual computer that plays games."

### Stage 3 — Crafting Interpreters (clox)

Book: *Crafting Interpreters* by Robert Nystrom (free online, https://craftinginterpreters.com/).

- Understand the concepts from Part 1 (tree-walk interpreter): lexing, parsing, ASTs, evaluation, variables, control flow, functions — the Java implementation is fine for concepts
- Build Part 2 in C (clox): compiler → bytecode → stack-based VM → objects → garbage collector
- Type the code, explain each component, do the challenges, then add one feature of your own
- **Prerequisite:** comfort with pointers, arrays, structs, dynamic memory, debugging — do not rush in early

**Parallel fun-track project (small):** particle sim or reaction-diffusion patterns in raylib.

**Goal of stage:** a working language implementation; understand every component.

### Stage 4 — Pick ONE branch and go deep

Choose based on what pulls harder when you get there:

- **Architecture branch:** Game Boy emulator (deepens everything CHIP-8 taught: memory banking, interrupts, PPU, timing)
- **Graphics branch:** Ray Tracing in One Weekend (https://raytracing.github.io/) → software renderer → 3D

Do not do both simultaneously.

### Stage 4.5 — Zig port

- Port a finished project (hexview or CHIP-8) to Zig
- If the hardware itch is strong: embedded Zig on a Raspberry Pi Pico

### Stage 5 — Combination projects

Cross-discipline builds, e.g.:

- Retro-computer ecosystem (CPU emulator + assembler + display)
- Artificial-world engine (simulation + graphics + autonomous agents)
- Tiny personal computer (hardware + firmware + OS/tools)
- Software-rendered simulator (graphics + physics + systems)

Rust enters here if a project genuinely calls for it (concurrency, safety guarantees, larger codebase).

---

## 5. The Coding Challenges Library (codingchallenges.fyi)

[codingchallenges.fyi](https://codingchallenges.fyi) hosts **100+ "build your own real tool" challenges** — each with a written spec, staged steps, and test scripts to verify your solution (full catalog in §13). It slots directly into the two-track system: when a stage calls for a project, pull the matching challenge instead of speccing from scratch.

**The one rule: this is a vending machine, not a checklist.** The roadmap stages stay the boss. Never attempt the list top-to-bottom.

### Challenge-to-stage mapping

| Roadmap stage | Challenges | Why |
|---|---|---|
| Stage 1 | **xxd** (= hexview), wc, cat, head | CLI fundamentals with ready-made test scripts |
| Stage 2 | cut, sort, uniq, tr, **Huffman compression**, duplicate file finder | Data structures, bit manipulation, files |
| Pre-Stage 3 | **Brainfuck interpreter** (one evening), **JSON parser**, JSON validator | Parser/interpreter warm-up before clox |
| Stage 3 (with/after clox) | Lisp interpreter, Forth interpreter, code comment remover, LSP server | Language-engineering depth |
| Fun track (any stage) | Tetris, Snake, Pong, Minesweeper, Space Invaders, Asteroids, Sudoku, Mandelbrot | Perfect raylib-sized games/graphics |
| Stage 4 — networking branch | web server, curl, netcat, DNS resolver, port scanner, traceroute, IRC client, NTP client | Real protocol work |
| Stage 4 — systems branch | shell, text editor, tar, diff, jq, strace, top, **Docker** | OS-level tooling; containers |
| Stage 5 / architect track | **Redis**, Redis CLI, **Memcached**, **Bitcask** (log-structured KV), **NATS** broker, rate limiter, load balancer, load tester, cron, scheduler, forward proxy | DDIA turned into projects: read about LSM trees → build Bitcask; read about queues → build NATS |
| Later / optional | git, static site generator, QR generator, Chess, ELIZA | Stretch pieces |
| AI detour (optional) | LLM chatbot, MCP server, RTFM agent (RAG), OCR tool | Only if the interest pulls |

### How to use a challenge

1. Read the challenge page; write **your own one-paragraph spec first** (per the Project Loop)
2. Build the MVP before looking at the staged steps
3. Verify with their provided test scripts
4. Extend beyond the spec in one way of your own choosing
5. README + lessons learned, as always

---

## 6. The Interest Map (for later exploration)

Organized by branch — revisit after Stage 4:

- **Computer architecture:** 8-bit breadboard computer, ALU/registers/PC/control logic design, 6502 computer, custom ISA, FPGA CPUs
- **Emulators/VMs:** 6502 → NES, custom VM, assembler, bytecode design
- **Graphics:** software renderer, rasterization, ray/path tracer, voxel engine, particle engine, procedural terrain, GPU shaders
- **Simulation/alife:** cellular automata, ecosystems, evolving agents, genetic algorithms, swarm behaviour, Lenia, N-body, fluid sim, reaction-diffusion, traffic sim
- **Systems:** memory allocator, shell, filesystem, tiny database, scheduler, bootloader, tiny OS, drivers
- **Networking:** packet analyser, DNS client, HTTP server, TCP/IP components, P2P, distributed KV store, message broker
- **Embedded:** microcontroller firmware, serial terminal, logic analyser, data logger, sensors, PCB design, STM32/Pico → FPGA
- **Language engineering:** interpreter → compiler → assembler → bytecode VM → runtime → GC → JIT
- **Wildcard:** robotics/control theory, DSP/SDR, chaos & fractals, neuromorphic computing, reverse engineering, parallel computing

---

## 7. Architect & Lead Engineer Knowledge

**Honest framing:** architect skill = 50% knowledge (studiable now) + 50% judgment (comes only from seeing real systems fail, scale, and get maintained). Start the knowledge half now; it makes everything else click faster.

### The domains

1. **System design & architecture patterns** — layered, hexagonal/ports-and-adapters, event-driven, pub/sub, CQRS, monolith vs. microservices; decomposition and boundaries (boundaries are about *change* and *teams*, not just code); coupling/cohesion at system scale
2. **Distributed systems fundamentals** — CAP theorem, consistency models, consensus (Raft/Paxos conceptually), replication, sharding, idempotency, the "exactly-once" myth; network failure handling: timeouts, retries, backpressure, circuit breakers, queues
3. **Data architecture** — data modeling, indexing internals (B-trees, LSM trees, WAL), caching strategies and invalidation, CDC, event sourcing
4. **Reliability engineering (SRE thinking)** — SLIs/SLOs, error budgets, observability (logs vs. metrics vs. traces), graceful degradation, failover, disaster recovery; read real public postmortems (Cloudflare, AWS, GitHub)
5. **Performance engineering** — latency vs. throughput, profile before optimizing, queueing theory basics (Little's Law); the C/systems path is a huge advantage here
6. **API & interface design** — REST, gRPC, versioning, backward compatibility; study great public APIs (Stripe is canonical)
7. **Security as architecture** — threat modeling, authN/authZ (OAuth2/OIDC conceptually), least privilege, secrets management
8. **Cloud & infrastructure fluency** — containers, Kubernetes conceptually, IaC, CI/CD, buy-vs-build trade-offs
9. **The human half (what makes a *lead*)** — writing (ADRs, RFCs, design docs), trade-off articulation ("X given constraints Y and Z", never "X is best"), estimation, technical debt as a deliberate decision, mentoring, code review culture

### How to integrate without derailing

- **Background reading habit:** 20–30 min/day, decoupled from coding sessions (sofa/bus reading)
- **Retrofit lens:** after each finished project, ask: *What breaks at 10GB input? If this were a network service? Where are my coupling points?*
- **ADR habit:** for every non-trivial decision, one paragraph — context, decision, alternatives rejected, consequences. Feels silly on a hex dump tool; builds the exact muscle leads use daily.
- **Priority trio for year one:** DDIA → real postmortems → ADR writing

### Architect reading list

| Priority | Resource |
|---|---|
| ⭐⭐⭐ | *Designing Data-Intensive Applications* — Kleppmann (THE book) |
| ⭐⭐ | *Fundamentals of Software Architecture* — Richards & Ford |
| ⭐⭐ | *System Design Interview* — Alex Xu (breadth) |
| ⭐ | *The Staff Engineer's Path* — Tanya Reilly / *Staff Engineer* — Will Larson (later) |
| ongoing | Public engineering postmortems and architecture blogs |

---

## 8. Complementary Skills

### The silent multipliers

- **Math (targeted, just-in-time):**
  - Linear algebra (vectors, matrices, transforms) — required for graphics; learn when starting the ray tracer
  - Boolean algebra, modular arithmetic, bit manipulation — absorbed naturally through C/emulators
  - Discrete math (graphs, state machines, logic) — compiler/theory backbone, as needed
  - Rule: never do a math course first; learn each piece when a project demands it
- **Reading other people's code:** after CHIP-8 works, read others' implementations plus small high-quality C codebases (stb libraries, sqlite) until you can explain their design choices
- **Writing:** commit messages, READMEs, bug reports, design docs; the ceiling on a technical career is usually communication

### The engineering craft layer

- **Testing as design** — code that can't be tested easily is badly designed
- **Debugging as a discipline** — hypothesis → experiment → narrow down; fluent stack-trace and core-dump reading
- **Git beyond basics** — rebasing, `git bisect`, reading history as archaeology
- **Unix environment** — shell fluency as a second language alongside C
- **DS&A pragmatically** — hash tables, trees, graphs, big-O reasoning for design decisions; not LeetCode grinding
- **Python as a screwdriver** — test harnesses, data munging, quick prototypes; two afternoons, forever useful

### The judgment layer

- **Estimation** — break work into predictable pieces; track accuracy
- **Scope control** — shipping the small version (the MVP discipline)
- **Knowing what NOT to build** — boring technology choices; "the best code is no code"
- **Reading primary sources** — specs, RFCs, papers instead of only tutorials (the CHIP-8 spec is your first RFC)

### The career layer (plant seeds now, harvest later)

- **Open-source contribution** — one small PR teaches more about professional engineering than months of solo work
- **Code review** — both giving and receiving
- **Public writeups** — a blog post or strong README per finished project builds portfolio + explanation skill simultaneously

### Integration schedule

| When | Add |
|---|---|
| Now | Estimation habit, git beyond basics |
| With CHIP-8 | Reading others' code, first writeup |
| With clox | Testing-as-design, discrete math as needed |
| Stage 4 | Linear algebra (graphics branch), first open-source PR |
| Ongoing | Python, Unix fluency, writing practice, architect background reading |

---

## 9. Toolbox

- **Compiler:** GCC or Clang (always with `-Wall -Wextra -Wpedantic`)
- **Debugger:** GDB
- **Build:** Make
- **Version control:** Git
- **Sanitizers:** AddressSanitizer + UndefinedBehaviorSanitizer
- **Graphics/windowing:** raylib (or SDL2)
- **Scripting:** Python (as a tool, not a focus)

### The playground (where daily practice lives)

Everyday tries live in **`~/_dev/playground`**, one folder for both languages:

- C projects: `make new PROJECT=<name>` → created in `src/c/<name>/` with `main.c`, a per-project `constraints.h`, and a README skeleton
- Zig projects: `make new PROJECT=<name> KIND=zig` → created in `src/zig/<name>/`
- `make run PROJECT=<name>` builds and runs a project of either language (auto-detected)
- `make test PROJECT=<name>` — C: runs the binary under a virtual-memory limit (default 64 KB, override with `LIMIT=<bytes>`); Zig: runs that project's tests. Note: for C this is a resource-constraint check, **not** a unit-test runner.
- `make list` shows all projects; `make` builds everything; `make clean` removes build output

Two things to know:

1. **Playground builds use `-std=c11 -Wall -Wextra -O2`.** That's for fast iteration. For finished deliverables and any bug-hunting session, compile with the strict flags from §3, including `-g -fsanitize=address,undefined`.
2. **Tries graduate.** Stage projects that outgrow a try — CHIP-8, clox, Game Boy — get their own repo under `~/_dev/c/` (like `shell` and `creative`), with the layout below. The playground is for practice pieces and challenge-sized builds, not long-lived projects.

### Project layout template

```
projects/
└── projectname/
    ├── README.md        # spec first, build/run docs after
    ├── Makefile
    ├── src/
    ├── include/
    └── tests/
```

Keep early projects self-contained; split into modules only as they grow. `make new` creates the README + src for C tries automatically (add `include/` and `tests/` when the project needs them).

---

## 10. Learning Resources

- **Crafting Interpreters** — https://craftinginterpreters.com/ (Stage 3 core)
- **Beej's Guide to C** — https://beej.us/guide/bgc/
- **CS:APP** (*Computer Systems: A Programmer's Perspective*) — https://csapp.cs.cmu.edu/
- **Ray Tracing in One Weekend** — https://raytracing.github.io/
- **Designing Data-Intensive Applications** — Kleppmann (architect track core)
- **Coding Challenges** — https://codingchallenges.fyi/ (106 specced projects; see §5)
- **Local study bundles** — `guides/beej-c-guide` (Beej's C + per-chapter exercises/projects, mapped to §12) and `guides/zig-guide` (tutorial, drilled reference, project catalog); generated companions to this roadmap
- CHIP-8 spec + test ROMs (first "read the primary source" exercise)

Use resources as references and guides. The central practice is always: build, debug, finish, extend.

---

## 11. Immediate Next Actions

1. `cd ~/_dev/playground && make new PROJECT=hexview` — creates `src/c/hexview/` with `main.c`, `constraints.h`, and a README skeleton
2. Write the one-paragraph spec into `src/c/hexview/README.md`, describing expected behaviour
3. Write down a time estimate for the MVP
4. Implement: read one binary file, print offset + hex + ASCII (`make run PROJECT=hexview` to test)
5. Test with: a text file, an empty file, arbitrary binary data
6. Compare output against `xxd`
7. Finish: README, then record what you learned and how wrong the estimate was
8. For the finishing pass, rebuild with the strict flags from §3 (`-g -fsanitize=address,undefined`) and fix whatever they surface
9. Start background reading: DDIA, 20–30 min/day

---

## 12. The Master Project List

The full ordered build sequence. Each project adds exactly one new skill
on top of the previous ones (the §4 ladder rule). Learning track =
deliberate practice; fun track = cool thing sized to current skill. One
project per track at a time — everything else on this list waits its
turn. Playground = `~/_dev/playground` (§9); **own repo** = a new repo
under `~/_dev/c/`.

### Stage 1 — C fundamentals (learning track, playground)

| # | Project | Where | Time | Teaches / done when |
|---|---|---|---|---|
| 1 | Number base converter | `src/c/conv` | 1–2 sessions | dec/bin/hex/oct conversion, input validation, useful errors on garbage |
| 2 | **hexview** ⭐ first real project | `src/c/hexview` | ~1 week | spec in §4; clean diff against `xxd` incl. empty & non-multiple files |
| 3 | wc clone | `src/c/wc` | a few days | strings, buffers; matches real `wc`, challenge test scripts pass |

### Stage 2 — memory, tools, terminal

| # | Project | Track / where | Time | Teaches / done when |
|---|---|---|---|---|
| 4 | Conway's Game of Life | fun · `src/c/life` | a weekend | ~100 lines, terminal, pure arrays |
| 5 | Data-structures lab | learning · `src/c/dslab` | 2–3 weeks | dynarray, linked list, stack, queue, hash table, each with tests — the project that makes clox possible; don't rush |
| 6 | Core-utils set: cut, sort, uniq, tr | learning · playground | 1 week each | line I/O, buffering, exit codes, exact real-tool behavior |
| 7 | Huffman compressor | learning · `src/c/huffman` | 2–3 weeks | bit I/O, trees, own file format, round-trip verification |
| 8 | Duplicate file finder | fun · `src/c/dupefind` | a few days | recursion, hashing, file metadata |

### Pre-Stage 3 warm-up

| # | Project | Where | Time | Teaches |
|---|---|---|---|---|
| 9 | Brainfuck interpreter | `src/c/bf` | one evening | tape VM, jump table; first primary-source spec |
| 10 | JSON parser | `src/c/json` | 1–2 weeks | tokenizer, recursive descent, value tree; then read `~/_dev/reference/cJSON` |

### Stage 2.5 ⭐

| # | Project | Where | Time | Notes |
|---|---|---|---|---|
| 11 | CHIP-8 emulator | fun MAIN · **own repo** | 2–6 weeks | headless CPU → test ROMs → raylib display/input → sound → README; first RFC-style spec read |

### Stage 3

| # | Project | Where | Time | Notes |
|---|---|---|---|---|
| 12 | clox | learning MAIN · **own repo** | 1–3 months | *Crafting Interpreters* Part 2, typed + challenges + one original feature; back off if #5 feels shaky |
| 13 | Particle sim / reaction-diffusion | fun, parallel · `src/c/particles` | weekend per iteration | keeps the fun track alive during the book haul |

### Stage 4 — pick ONE branch

| # | Project | Where | Time | Notes |
|---|---|---|---|---|
| 14a | Game Boy emulator (architecture) | **own repo** | 3–6+ months | banking, interrupts, PPU, cycle timing |
| 14b | Ray Tracing in One Weekend (graphics) | **own repo** | ~1 month | just-in-time linear algebra; then a software rasterizer |

Fun track anytime: Tetris → Snake → Pong → Minesweeper (challenge specs, raylib-sized).

### Stage 4.5 — Zig

| # | Project | Where | Time | Notes |
|---|---|---|---|---|
| 15 | Port hexview or CHIP-8 to Zig | `src/zig/<name>` | 2–4 weeks | fight the language, not the problem; line-by-line against your C version. Alternative: embedded Zig on a Pico |

### Stage 5 — combination & architect track (own repos)

| # | Project | Time | Notes |
|---|---|---|---|
| 16 | Redis-lite | ~1 month | TCP, RESP parsing, in-memory KV, TTL |
| 17 | Bitcask storage engine | ~1 month | append-only WAL, in-memory index, compaction, crash recovery; read the Bitcask paper first |
| 18 | NATS-lite broker | 1–2 months | pub/sub, subject matching, backpressure — §7 concepts hands-on |
| 19 | Text editor / finish `shell` | ~1 month | kilo-style; read `~/_dev/reference/kilo` *after* building yours |

**Sequencing in one line:** 1→2→3 → (4 fun) → 5 → 6 → 7 → (8 fun) → 9 → 10 → **11** → **12** + (13) → 14a *or* 14b → 15 → 16→17→18→19.

### 12.2 The Gap Drawer (unique projects; pull only when the itch is real)

These cover the interest map (§6) that the main sequence misses. They
are not extra obligations — stage boundaries decide.

| Project | Fits | Why unique | Time |
|---|---|---|---|
| Memory allocator (own `malloc`) | after dslab | every later C project can run on your heap; free lists, splitting, alignment | 2–3 weeks |
| Threads: thread pool / parallel grep | Stage 2→3 | the list has zero concurrency; locks, atomics, false sharing; prerequisite for Rust ownership to make sense | 2 weeks |
| Custom ISA + assembler + VM trio | after CHIP-8 | architecture below the emulator level; design the machine, don't just emulate someone else's; pairs with a tiny compiler backend (chibicc-style → your ISA) | 1–2 months total |
| Embedded: bare-metal Pico | after CHIP-8 | blinky → UART console → data logger; the electronics shelf gets used; you own the whole address space | 1–2 months |
| N-body gravity (→ Barnes-Hut) | Stage 3+ | alife/simulation + performance arc; visually stunning | 2–3 weeks |
| Predator-prey ecosystem (genetic algorithms) | Stage 3+ | zero spec, all design judgment; the alife side quest proper | open-ended |
| Bootloader → tiny kernel | Stage 5 | protected mode, VGA text, keyboard IRQs; the most "I own the machine" project available | months, hard |
| LC-3 VM | optional | only if CHIP-8 → Game Boy feels too big a jump; ~1 week stepping stone | 1 week |

### 12.3 The Weird Shelf (one-of-a-kind builds)

The gap drawer (§12.2) covers the interest map; this shelf is the opposite
axis: projects chosen to be *unique* — the kind of build nobody else has on a
CV. Same discipline applies: stage boundaries decide, pull only when the itch
is real, MVP first, estimate and record, README with lessons. Rows are
one-line seeds; the full phased specs (steps, extensions, done-when) live in
`guides/zig-guide/projects.html` (Tier 3). Expand each into a full plan with the
Project Loop (§2) when pulled. Most fit either C or Zig.

| Project | Fits | Why unique | Time |
|---|---|---|---|
| Particle Life | Stage 3+ | species attraction/repulsion self-organizes into lifelike forms; tiny code, viral visuals, novel even to builders | 2 weeks |
| Falling-sand engine | Stage 2+ | materials cellular automaton (sand/water/fire/acid); an entire video genre, a ghost on CVs | 1–2 weeks |
| Evolving soft-body creatures | Stage 3+ | genetic algorithm over spring-mass physics; Karl Sims 1994 alive on your screen | 2–3 weeks core, open-ended after |
| Reaction-diffusion / Lenia | Stage 3+ | continuous CAs growing lifelike forms; math-bio visuals nobody demos in interviews | 2 weeks |
| Chiptune tracker + synth | after CHIP-8 APU or standalone | DSP + parsing + audio; text-format songs through square/triangle/noise channels | 2 weeks |
| FFT spectrum analyzer TUI | Stage 3+ | radix-2 FFT from the butterfly up, live terminal bars; the "I know transforms" badge | 1 week |
| Userspace TCP/IP stack (TUN) | Stage 4 systems | ARP→IP→ICMP→UDP→TCP→HTTP through your own stack; curl a real URL through it | 1–2 months |
| Tiny debugger (ptrace) | after tiny-kernel or Stage 4 | breakpoints, single-step, registers, symbolize via addr2line; "my own gdb subset" | 3–4 weeks |
| strace clone | Stage 2→3 | ptrace syscall tracing with names and args; small and disproportionately sharp | 1 week |
| Braille path tracer | with 14b or after | Monte-Carlo path tracing into 2×4-dot braille cells; progressive refinement in a terminal | 2–3 weeks |
| PNG decoder from scratch | Stage 2→3 | DEFLATE/zlib inflate by hand; compression understood from the bits up | 2–3 weeks |
| Tiny Prolog | after clox | unification + backtracking; logic programming at ~0% occurrence on systems CVs | 2 weeks |
| Brainfuck JIT | Stage 3+ | BF→x86-64 into RWX memory, 100× speedup demo; the JIT gateway drug | 1 week |
| Your own esolang | any stage | design the syntax, write the spec, implement parser + interpreter; your name on a language | 1 weekend core |
| git-on-zdb | after #17 | git's object model running on YOUR storage engine; proof that systems compose | 2–3 weeks |
| zprof — sampling profiler | Stage 4+ | perf_event_open/timer sampling + ELF symbolization + flamegraph HTML; performance cred, built not configured | 3–4 weeks |
| Core War arena | Stage 3+ | MARS VM + ICWS'94 redcode subset; programs battling in shared memory; game theory as a virtual machine | 2–3 weeks |
| Memory-hierarchy microbench | after dslab | pointer-chase latency/bandwidth across L1/L2/DRAM; an instrument for knowing your own machine | 1 week |
| 4KB demo | Stage 4+ | procedural graphics (+ chiptune) under a hard 4096-byte binary budget; the demoscene rite of sizecoding | 2–4 weeks |
| Live heap visualizer | after own-malloc (gap drawer) | TUI watching your allocator's free lists and fragmentation under load; memory made visible | 1–2 weeks |
| CA-driven music | Stage 3+ | Game of Life / Wolfram rules sequencing a tiny synth; a generative-music installation | 1–2 weeks |
| Deep-zoom Mandelbrot | Stage 3+ | weeks of animated zoom via hand-rolled fixed-point bignum; fractals meet arbitrary precision | 2–3 weeks |
| Your own image format | Stage 2→3 | spec it, codec it, interoperate with your PNG decoder; measure against PNG and explain the gap | 1–2 weeks |
| Bare-metal display on Pico | after CHIP-8 | bit-bang an LED matrix or VGA signal from GPIO; hardware you can hold, blinking your Game of Life | 2–3 weeks |
| Quine relay (C ↔ Zig) | any stage, one evening | a C program that prints a Zig program that prints the C program; levity with teeth | one evening |

---

## 13. The Coding Challenges Catalog

The complete [codingchallenges.fyi](https://codingchallenges.fyi)
library — every challenge on the site as of Nov 2026, grouped by
family. URLs follow the pattern
`codingchallenges.fyi/challenges/challenge-<slug>`.

**The §5 mapping stays the boss.** This catalog is the full menu, not a
checklist: when a stage calls for a project, find the matching entry
here (or in the §5 table) — never work top-to-bottom.

### Unix & CLI tools

| Challenge | What it is |
|---|---|
| [cat](https://codingchallenges.fyi/challenges/challenge-cat) | concatenate files to stdout |
| [head](https://codingchallenges.fyi/challenges/challenge-head) | first N lines of a file |
| [wc](https://codingchallenges.fyi/challenges/challenge-wc) | count lines/words/bytes — roadmap #3 |
| [cut](https://codingchallenges.fyi/challenges/challenge-cut) | select columns from lines |
| [sort](https://codingchallenges.fyi/challenges/challenge-sort) | sort lines (numeric, reverse, unique) |
| [uniq](https://codingchallenges.fyi/challenges/challenge-uniq) | filter duplicate adjacent lines |
| [tr](https://codingchallenges.fyi/challenges/challenge-tr) | translate/delete characters |
| [sed](https://codingchallenges.fyi/challenges/challenge-sed) | stream editor |
| [grep](https://codingchallenges.fyi/challenges/challenge-grep) | regex line search |
| [xargs](https://codingchallenges.fyi/challenges/challenge-xargs) | build commands from stdin |
| [which](https://codingchallenges.fyi/challenges/challenge-which) | find executables in PATH |
| [tar](https://codingchallenges.fyi/challenges/challenge-tar) | tape archive create/extract |
| [diff](https://codingchallenges.fyi/challenges/challenge-diff) | file comparison |
| [xxd](https://codingchallenges.fyi/challenges/challenge-xxd) | hex dump — the hexview challenge, ready-made test scripts |
| [huffman](https://codingchallenges.fyi/challenges/challenge-huffman) | Huffman compression — roadmap #7 |
| [duplicate-files](https://codingchallenges.fyi/challenges/challenge-duplicate-files) | find files with identical content — roadmap #8 |
| [loc-counter](https://codingchallenges.fyi/challenges/challenge-loc-counter) | count lines of code, skip comments |
| [contrib-vis](https://codingchallenges.fyi/challenges/challenge-contrib-vis) | GitHub-style contribution graph |
| [ssg](https://codingchallenges.fyi/challenges/challenge-ssg) | static site generator |
| [yaml](https://codingchallenges.fyi/challenges/challenge-yaml) | YAML parser subset |
| [yq](https://codingchallenges.fyi/challenges/challenge-yq) | jq for YAML |
| [code-comment-remover](https://codingchallenges.fyi/challenges/challenge-code-comment-remover) | strip comments from source |
| [timezone-converter](https://codingchallenges.fyi/challenges/timezone-converter) | convert times between zones |

### Networking & protocols

| Challenge | What it is |
|---|---|
| [echo](https://codingchallenges.fyi/challenges/challenge-echo) | TCP echo server/client |
| [webserver](https://codingchallenges.fyi/challenges/challenge-webserver) | HTTP server from raw sockets |
| [curl](https://codingchallenges.fyi/challenges/challenge-curl) | HTTP client |
| [netcat](https://codingchallenges.fyi/challenges/challenge-netcat) | the "TCP swiss army knife" |
| [socat](https://codingchallenges.fyi/challenges/challenge-socat) | bidirectional data relay |
| [dns-resolver](https://codingchallenges.fyi/challenges/challenge-dns-resolver) | resolve names via raw DNS |
| [dns-forwarder](https://codingchallenges.fyi/challenges/challenge-dns-forwarder) | forwarding DNS server |
| [whois](https://codingchallenges.fyi/challenges/challenge-whois) | WHOIS lookups |
| [traceroute](https://codingchallenges.fyi/challenges/challenge-traceroute) | trace packet routes |
| [port-scanner](https://codingchallenges.fyi/challenges/challenge-port-scanner) | TCP connect scan |
| [irc](https://codingchallenges.fyi/challenges/challenge-irc) | IRC client/server |
| [smtp](https://codingchallenges.fyi/challenges/challenge-smtp) | send mail, talk SMTP |
| [ntp](https://codingchallenges.fyi/challenges/challenge-ntp) | network time client |
| [bittorrent](https://codingchallenges.fyi/challenges/challenge-bittorrent) | BitTorrent client — pieces, trackers, peers |
| [forward-proxy](https://codingchallenges.fyi/challenges/challenge-forward-proxy) | HTTP forward proxy |

### Systems & developer tools

| Challenge | What it is |
|---|---|
| [shell](https://codingchallenges.fyi/challenges/challenge-shell) | command interpreter — you have a repo for this |
| [git](https://codingchallenges.fyi/challenges/challenge-git) | init, hash-object, commit — git plumbing |
| [strace](https://codingchallenges.fyi/challenges/challenge-strace) | trace system calls |
| [top](https://codingchallenges.fyi/challenges/challenge-top) | live process monitor |
| [docker](https://codingchallenges.fyi/challenges/challenge-docker) | containers: namespaces + cgroups |
| [text-editor](https://codingchallenges.fyi/challenges/challenge-text-editor) | kilo-style terminal editor — roadmap #19 |
| [lsp](https://codingchallenges.fyi/challenges/challenge-lsp) | Language Server Protocol implementation |
| [jq](https://codingchallenges.fyi/challenges/challenge-jq) | the JSON query CLI |
| [wheel](https://codingchallenges.fyi/challenges/challenge-wheel) | build a Python wheel package |
| [online-python-playground](https://codingchallenges.fyi/challenges/challenge-online-python-playground) | browser Python runner web app |

### Parsers & interpreters

| Challenge | What it is |
|---|---|
| [brainfuck](https://codingchallenges.fyi/challenges/challenge-brainfuck) | the 8-command language — roadmap #9 |
| [json-parser](https://codingchallenges.fyi/challenges/challenge-json-parser) | full JSON → value tree — roadmap #10 |
| [json-validator](https://codingchallenges.fyi/challenges/challenge-json-validator) | validate without building the tree |
| [lisp](https://codingchallenges.fyi/challenges/challenge-lisp) | a Lisp interpreter |
| [forth](https://codingchallenges.fyi/challenges/challenge-forth) | a Forth interpreter |
| [calculator](https://codingchallenges.fyi/challenges/challenge-calculator) | GUI calculator with expression parsing |

### Databases & infrastructure

| Challenge | What it is |
|---|---|
| [redis](https://codingchallenges.fyi/challenges/challenge-redis) | in-memory KV server + TTL — roadmap #16 |
| [redis-cli](https://codingchallenges.fyi/challenges/challenge-redis-cli) | CLI client for your Redis |
| [memcached](https://codingchallenges.fyi/challenges/challenge-memcached) | memcached protocol server |
| [memcached-client](https://codingchallenges.fyi/challenges/challenge-memcached-client) | client for memcached |
| [bitcask](https://codingchallenges.fyi/challenges/challenge-bitcask) | log-structured KV engine — roadmap #17 |
| [nats](https://codingchallenges.fyi/challenges/challenge-nats) | message broker — roadmap #18 |
| [bloom](https://codingchallenges.fyi/challenges/challenge-bloom) | Bloom filter |
| [rate-limiter](https://codingchallenges.fyi/challenges/challenge-rate-limiter) | token bucket / leaky bucket |
| [load-balancer](https://codingchallenges.fyi/challenges/challenge-load-balancer) | HTTP load balancer |
| [load-tester](https://codingchallenges.fyi/challenges/challenge-load-tester) | generate load, report latencies |
| [scheduler](https://codingchallenges.fyi/challenges/challenge-scheduler) | job/task scheduler |
| [cron](https://codingchallenges.fyi/challenges/challenge-cron) | cron daemon |
| [url-shortener](https://codingchallenges.fyi/challenges/challenge-url-shortener) | short link service |
| [pastebin](https://codingchallenges.fyi/challenges/challenge-pastebin) | paste hosting service |
| [uptime-monitoring](https://codingchallenges.fyi/challenges/challenge-uptime-monitoring) | watch services, alert on failure |

### Games

| Challenge | What it is |
|---|---|
| [pong](https://codingchallenges.fyi/challenges/challenge-pong) | the classic — first raylib game |
| [snake](https://codingchallenges.fyi/challenges/challenge-snake) | grid + queue |
| [tetris](https://codingchallenges.fyi/challenges/challenge-tetris) | rotation + line clears |
| [minesweeper](https://codingchallenges.fyi/challenges/challenge-minesweeper) | flood fill reveals |
| [space-invaders](https://codingchallenges.fyi/challenges/challenge-space-invaders) | sprites + waves |
| [asteroids](https://codingchallenges.fyi/challenges/challenge-asteroids) | vector graphics + physics |
| [sudoku](https://codingchallenges.fyi/challenges/challenge-sudoku) | generator + solver |
| [chess](https://codingchallenges.fyi/challenges/challenge-chess) | full rules engine |

### Algorithms, graphics & math

| Challenge | What it is |
|---|---|
| [mandelbrot](https://codingchallenges.fyi/challenges/challenge-mandelbrot) | fractal renderer |
| [qr-generator](https://codingchallenges.fyi/challenges/challenge-qr-generator) | QR code encoding |
| [spelling-correction](https://codingchallenges.fyi/challenges/challenge-spelling-correction) | Norvig-style corrector |

### Web, GUI & everyday apps

| Challenge | What it is |
|---|---|
| [blog](https://codingchallenges.fyi/challenges/challenge-blog) | blog generator |
| [dropbox](https://codingchallenges.fyi/challenges/challenge-dropbox) | file sync/hosting service |
| [notion](https://codingchallenges.fyi/challenges/challenge-notion) | note/wiki app |
| [keep](https://codingchallenges.fyi/challenges/challenge-keep) | Google Keep-style notes |
| [spotify](https://codingchallenges.fyi/challenges/challenge-spotify) | music player clone |
| [spotify-backup](https://codingchallenges.fyi/challenges/challenge-spotify-backup) | export/backup playlists |
| [md-to-pdf](https://codingchallenges.fyi/challenges/challenge-md-to-pdf) | Markdown → PDF |
| [md-to-slides](https://codingchallenges.fyi/challenges/challenge-md-to-slides) | Markdown → slide deck |
| [realtime-chat](https://codingchallenges.fyi/challenges/challenge-realtime-chat) | websocket chat |
| [video-chat](https://codingchallenges.fyi/challenges/challenge-video-chat) | WebRTC video calls |
| [discord](https://codingchallenges.fyi/challenges/challenge-discord) | Discord bot |
| [chrome-extension](https://codingchallenges.fyi/challenges/challenge-chrome-extension) | browser extension |
| [monkeytype](https://codingchallenges.fyi/challenges/challenge-monkeytype) | typing-speed-test clone |
| [teleprompter](https://codingchallenges.fyi/challenges/challenge-teleprompter) | scrolling prompter app |
| [ebook-reader](https://codingchallenges.fyi/challenges/challenge-ebook-reader) | ePub reader |
| [ocr](https://codingchallenges.fyi/challenges/challenge-ocr) | image → text |
| [network-modeller](https://codingchallenges.fyi/challenges/challenge-network-modeller) | IP network: Dijkstra routing + worst-case failure |
| [sm-tool](https://codingchallenges.fyi/challenges/challenge-sm-tool) | social-media post scheduler (Buffer-like) |
| [licq](https://codingchallenges.fyi/challenges/challenge-licq) | LinkedIn carousel/PDF generator |
| [loom](https://codingchallenges.fyi/challenges/challenge-loom) | screen recorder |
| [top-stories](https://codingchallenges.fyi/challenges/challenge-top-stories) | Hacker News top-stories CLI |

### Security

| Challenge | What it is |
|---|---|
| [password-manager](https://codingchallenges.fyi/challenges/challenge-password-manager) | encrypted credential store |
| [password-cracker](https://codingchallenges.fyi/challenges/challenge-password-cracker) | crack hashed passwords |
| [zip-cracker](https://codingchallenges.fyi/challenges/challenge-zip-cracker) | crack ZIP encryption |
| [data-privacy-vault](https://codingchallenges.fyi/challenges/challenge-data-privacy-vault) | tokenization vault for PII |

### AI tools (optional detour)

| Challenge | What it is |
|---|---|
| [llm.chatbot](https://codingchallenges.fyi/challenges/challenge-llm.chatbot) | chat with an LLM API |
| [mcp-server](https://codingchallenges.fyi/challenges/challenge-mcp-server) | Model Context Protocol server |
| [rtfm-agent](https://codingchallenges.fyi/challenges/challenge-rtfm-agent) | RAG agent over documentation |
| [eliza](https://codingchallenges.fyi/challenges/challenge-eliza) | the original chatbot therapist |
