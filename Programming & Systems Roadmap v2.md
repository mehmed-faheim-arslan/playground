# My Complete Programming & Systems Engineering Roadmap

> **Version 2.10** — the path to follow is §11; everything else supports it. Changes per version are in the changelog at the end.


## How to use this document

- **Starting out or lost? Read §11.** It's the whole plan as an ordered path, starting with where you are now (#1 conv, Phase 1).
- **About to start a project? Open its playbook in §14** and copy the milestones into the project's `MILESTONES.md`.
- **Wondering why?** §1–§3 (goal, rules, languages) and §7–§8 (architect and complementary skills).
- **Looking for what to build next?** §12 (master list, gap drawer, weird shelf, Woz Path, electronics, hardware+software, signal projects, the engine iceberg, and §12.10: how the projects reuse each other, a twist per project, shipping to real users, and the growth kata) and §13 (codingchallenges catalog).
- **Theory and code reading:** §15 (computer-science foundations: a book and free course per area, scheduled by phase) and §16 (how to read great code, and what to read when).
- **Everything else an engineer needs:** §17: design patterns, system design and architecture, reliability, security, testing, craft, more maths, the hardware (Woz) shelf, and leadership, each with a concept checklist, books and a phase schedule.
- **Study material:** `guides/index.html`: C (Beej + exercises), Zig, C++ and Rust books, each with a ⭐ project at the end of every chapter.

| § | Section | § | Section |
|---|---|---|---|
| 1 | The Real Goal | 8 | Complementary Skills |
| 2 | The Core Rules + Project Loop | 9 | Toolbox + the playground |
| 3 | Language Strategy (C → Zig → C++ → Rust) | 10 | Learning Resources |
| 4 | The Milestone Ladder | **11** | **The Step-by-Step Path (start here)** |
| 5 | Coding Challenges Library | 12 | The Master Project List (12.2–12.10) |
| 6 | The Interest Map | 13 | The Coding Challenges Catalog |
| 7 | Architect & Lead Engineer Knowledge | **14** | **Project Playbooks** |
|  |  | 15 | Computer-Science Foundations |
|  |  | 16 | Reading Great Code |
|  |  | 17 | The Rest of the Engineer |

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

## 3. Language Strategy: C → Zig → C++ → Rust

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

Zig tries slot into the same playground as the C ones: `play new zig <name>` creates `src/zig/<name>/`, and `play run <name>` handles any language (see §9).

### Rust — fourth, when a project gives it a real job (Phase 7)

- Most expensive to learn: ownership/borrowing is a genuinely different mental model
- Payoff is strongest in large codebases, concurrency, safety-critical tooling
- Weak fit for the small solo hobby projects dominating the next two years
- Entry route when the time comes: port hexview again (classic ownership workout), or embedded Rust on STM32/Pico

### C++ — third, the industry track (right after Zig, Phase 6)

- The language most existing systems code is written in: game engines, browsers, compilers (LLVM/GCC), databases, trading systems, audio plugins, robotics, and a lot of firmware tooling
- Learn it **after C**, as "C plus answers to C's pain": RAII, templates, the standard library, `std::expected`. Don't run it at the same time as Zig. Pick whichever a real project needs first
- Natural first projects: *Ray Tracing in One Weekend* (#14b) is written in C++, and so are most graphics, DSP and HFT references
- Entry route: `guides/cpp-guide/book/` (34 chapters, each ending in exercises + a step-by-step project; the ladder ends with a C++ CHIP-8)

**Mental model:** C teaches you the machine. Zig makes the machine pleasant. C++ is how most of industry tames it. Rust makes the machine safe. Learn in that order so each one makes sense as an answer to the previous one's pain.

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

Despite the number, §11 schedules this *before* Stage 4 (Phase 5, then Phase 6): a small port is the cheapest way to learn Zig, and the Stage 4 project then gets your full attention.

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

The full concept checklist (building blocks, data, distribution, resilience,
styles, DDD, documentation), a weekly design-practice method and the complete
book schedule are in **§17.2**; reliability, security and leadership in §17.3,
§17.4 and §17.9.

---

## 8. Complementary Skills

### The silent multipliers

- **Math (targeted, just-in-time):**
  - Linear algebra (vectors, matrices, transforms) — required for graphics; learn when starting the ray tracer
  - Boolean algebra, modular arithmetic, bit manipulation — absorbed naturally through C/emulators
  - Discrete math (graphs, state machines, logic) — compiler/theory backbone, as needed
  - Rule: never do a math course first; learn each piece when a project demands it
- **Reading other people's code:** after CHIP-8 works, read others' implementations plus small high-quality C codebases (stb libraries, sqlite) until you can explain their design choices. §16 has the method and a reading list for each phase
- **Writing:** commit messages, READMEs, bug reports, design docs; the ceiling on a technical career is usually communication

### The engineering craft layer

- **Testing as design** — code that can't be tested easily is badly designed
- **Debugging as a discipline** — hypothesis → experiment → narrow down; fluent stack-trace and core-dump reading
- **Git beyond basics** — rebasing, `git bisect`, reading history as archaeology
- **Unix environment** — shell fluency as a second language alongside C
- **DS&A pragmatically** — hash tables, trees, graphs, big-O reasoning for design decisions; not LeetCode grinding
- **Standards and conventions** — formatter, linter, naming and safety rules for each language (§10 lists where each guide covers them); learn the tools once, apply them on every project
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

Everyday tries live in **`~/_dev/playground`**, one folder for C, C++, Zig and Rust. The commands are mise tasks; `play <task>` runs them from any directory (`make` still works as a wrapper; the playground README has the details):

- `play new <c|cpp|zig|rust> <name>` → creates `src/<lang>/<name>/` from `templates/<lang>/`: starter code, a sample test, a README skeleton and a `constraints` file
- `play run <name>` builds and runs a project of any language (found by name)
- `play test <name>` runs the project's unit tests (C/C++: `tests/*.c(pp)`; Zig: `zig build test`; Rust: `cargo test`)
- `play limit <name>` runs the program under the virtual-memory budget in its `constraints` file (`MAX_MEMORY`, default 16 MiB). The same file's values are constants in the code of every language (`MAX_MEMORY` in C/C++, `constraints.max_memory` in Zig, `constraints::MAX_MEMORY` in Rust).
- `play debug <name>` builds and opens it in gdb (`rust-gdb` for Rust)
- `play list` shows all projects; `play build` builds everything; `play clean` removes build output

Two things to know:

1. **Playground builds are debug builds with the strict flags from §3:** `-std=c17`, the full warning set, `-O0 -g3` and `-fsanitize=address,undefined`, so memory errors and undefined behaviour stop the program with a stack trace. `play debug <name>` opens the program in gdb; `play limit <name>` uses an optimised `-O2` build.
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

Keep early projects self-contained; split into modules only as they grow. `play new` creates the README, starter code and a `tests/` example for every language (add `include/` when a C/C++ project needs it).

---

## 10. Learning Resources

- **Crafting Interpreters** — https://craftinginterpreters.com/ (Stage 3 core)
- **Beej's Guide to C** — https://beej.us/guide/bgc/
- **CS:APP** (*Computer Systems: A Programmer's Perspective*) — https://csapp.cs.cmu.edu/
- **Ray Tracing in One Weekend** — https://raytracing.github.io/
- **Designing Data-Intensive Applications** — Kleppmann (architect track core)
- **Coding Challenges** — https://codingchallenges.fyi/ (110 specced projects; full list in §13, stage mapping in §5)
- **Local study bundles** — `guides/beej-c-guide` (Beej's C + per-chapter exercises/projects, mapped to §12); Beej-style tutorial books with exercises and a ⭐ project at the end of every chapter: `guides/cpp-guide/book/`, `guides/rust-guide/book/`, `guides/zig-guide/book/` (each with a project catalog mapping §12 onto that language); plus `guides/zig-guide` (drilled reference, Tier 0–3 catalog). Start at `guides/index.html`
- CHIP-8 spec + test ROMs (first "read the primary source" exercise)

### Computer-science foundations and code reading

The theory behind the projects (systems, OS, algorithms, networking,
databases, distributed systems, maths) is in **§15**, with a book and a free
course per area and a phase-by-phase schedule. Reading great codebases, with
a method and a reading ladder, is **§16**.

### Standards and conventions

Each guide has a professional-practice section: C at
`guides/beej-c-guide/bgc/c-standards.html` (C17/C23, POSIX, CERT C, MISRA C,
Power of Ten), C++ chapter 33 (Core Guidelines, clang-format/clang-tidy,
CERT C++, MISRA C++), Rust chapter 33 (rustfmt, Clippy, the API Guidelines,
unsafe-code rules) and Zig chapter 33 (the official style guide, TigerStyle).
Apply them from the standards-audit projects onward (Phase 8).

Use resources as references and guides. The central practice is always: build, debug, finish, extend.

---

## 11. The Step-by-Step Path (start here)

This is the whole roadmap as one ordered route: what to study, what to
build, what runs in parallel, and how you know you're ready for the next
phase. Sections 3–10 explain *why*; §12 lists *what*; §14 says *how to build
each project step by step*. This section says **in what order, starting
today**.

### 11.1 Assumptions and pacing

- **Time budget:** about 10–15 hours a week (five sessions of 2–3 hours).
  At 20+ hours, phases go faster. At 5 hours, double the week counts. The
  *order* matters more than the speed.
- **Week counts are estimates, not deadlines** (rule #5). Record what each
  phase actually took. That record is your best estimation training.
- **Exit checks are hard gates.** Don't start a phase until the previous one's
  checklist is ticked. If you're stuck at a gate for more than two extra
  weeks, see §11.4.
- **Hardware runs alongside, never instead.** The electronics steps (Woz Path
  §12.4, bench §12.5) are the fun track for some phases. They don't replace
  the learning track.

### 11.2 The weekly rhythm

| Session | What | Why |
|---|---|---|
| 1–3 (learning track) | the current phase's *Study* chapter(s) → its drills/exercises → the current learning-track project milestone | deliberate practice (rule #1) |
| 4 (fun track) | the current fun-track project, or the hardware step | keeps motivation alive |
| 5 (review, ~1 h coding + ~1 h other) | finish the week's milestone, update the README/journal, write one ADR if you made a decision, then ~45 min **reading code** from the phase's list (§16) | the "finished" habit, architect track, taste |
| daily, 20–30 min, away from the desk | **Mon/Wed/Fri:** the phase's foundations book (§15), with exercises · **Tue/Thu:** DDIA or postmortems (§7) | theory and the knowledge half of architect skill |
| weekend, ~45 min | the phase's **main §17 book** (design, architecture, craft); from Phase 7, also one design problem a week (§17.2) | the rest of the engineer: design judgment and breadth |

From the Phase 1 gate on, also run the **yardstick kata** (§12.10): rebuild hexview from scratch, timed, and log the result.

End every week by writing three lines in `~/_dev/playground/LOG.md`: *done*,
*stuck on*, *next session starts with*. The third line removes "where was I?"
friction next time.

### 11.3 The phases

Each phase lists: **Goal → Study → Build (learning) → Fun / Hardware →
Read → Exit check.** Project numbers (#N) refer to §12; playbooks for each
are in §14.

---

#### Phase 0 — Set up the bench (week 0, ~1 week)

**Goal:** never lose a session to tooling.

1. [ ] Editor with clangd (C/C++) and ZLS (Zig) working; jump-to-definition and inline errors visible.
2. [ ] `cd ~/_dev/playground && mise install && ./play install`; `play build` builds; `play run constraints_demo` and `play run demo` work.
3. [ ] Git: playground committed and pushed to a private GitHub repo; you know `add -p`, `commit`, `log --oneline`, `diff`, `stash`, `restore`.
4. [ ] GDB basics on any small C program: `break`, `run`, `next`, `step`, `print`, `bt`, `watch`. ASan run once on purpose with a deliberate overflow so the report looks familiar.
5. [ ] Create `LOG.md` (weekly lines), `ESTIMATES.md` (project | estimate | actual | why off), and `ADR/` (one file per decision, template in §14.2).
6. [ ] Order the starter electronics kit for Phase 1's hardware step: breadboard, jumper wires, assorted resistors/LEDs/capacitors, a handful of 2N3904/2N2222 transistors, 74HC00/74HC04/74HC08/74HC86/74HC161/74HC595, a 555, a multimeter, a 5 V USB breadboard supply. A Raspberry Pi Pico or Pico 2 (cheap) for later.

**Exit check:** you can go from `play new c x` to a committed, sanitizer-clean "hello" in under 10 minutes.

---

#### Phase 1 — C fundamentals and small finished programs (weeks 1–6) · Roadmap Stage 1

**Goal:** finish small programs without a tutorial telling you each step.

- **Study:** Beej's C guide chapters 2–12 (`guides/beej-c-guide/bgc/`), all drills, most exercises.
- **Build (learning track), in order:**
  1. [ ] **#1 conv**: you are here. `src/c/conv` exists with an empty README. Playbook §14.3.
  2. [ ] **#2 hexview ⭐**: the first real project. Playbook §14.3.
  3. [ ] **#3 wc**: with the codingchallenges test script. Playbook §14.3.
- **Fun / hardware:** Woz **W1** (transistor gates → 4-bit adder), one weekend on the bench when the kit arrives. Or the Beej chapter-end fun exercises.
- **Read:** DDIA chapter 1; set up the 20-minute daily reading habit.
- **Foundations (§15):** CS:APP ch. 1–2 (data representation, integers, floating point); do the §15.4 Phase 1–2 checks at the end.
- **Code to read (§16):** BusyBox `coreutils/wc.c`, then GNU coreutils `wc.c`, after your own wc works; first `READING.md` report (§16.2).
- **Exit check:**
  - [ ] hexview diffs clean against `xxd` on empty, 1-byte, 15/16/17-byte and big random files, ASan/UBSan clean.
  - [ ] All three projects have a README with spec, test plan, lessons, estimate vs actual.
  - [ ] You can explain from memory: pointer vs array, `argv`, `fread` return values, why `-Wall -Wextra` matters.

---

#### Phase 2 — Memory, tools, the terminal (weeks 7–16) · Stage 2

**Goal:** build and debug multi-file programs comfortably, with your own data structures.

- **Study:** Beej chapters 13–24 (scope, types II–IV, multifile projects, the outside environment, preprocessor, structs II, strings II, enums, pointers III, bitwise); CS:APP chapters 2–3 skimmed alongside (data representation, machine-level code).
- **Build (learning track):**
  1. [ ] **#5 dslab** (2–3 weeks; don't rush): dynarray → linked list → stack/queue → hash table, each with tests. Playbook §14.3.
  2. [ ] **#6 core-utils** cut → sort → uniq → tr, one per week, sharing a small `common/` module. Playbook §14.3.
  3. [ ] **#7 Huffman** (bit I/O, own file format). Playbook §14.3.
- **Fun track:** [ ] **#4 Game of Life** (a weekend) → [ ] **#8 dupefind** (a few days).
- **Hardware:** Woz **W2** (555 clock, 74HC161 counter, a hand-minimized 7-segment decoder).
- **Tool fluency to pick up during this phase:** `git bisect` once on purpose; `valgrind --leak-check=full`; writing a Makefile with automatic dependencies; shell pipelines with `grep/sort/uniq/awk` to test your own tools.
- **Read:** DDIA chapters 2–3.
- **Foundations (§15):** CS:APP ch. 3 and 6 (machine-level code, memory hierarchy); Skiena ch. 1–4.
- **Code to read (§16):** Redis `sds.c` and `dict.c` after dslab; the stb libraries.
- **Exit check:**
  - [ ] dslab hash table passes a randomized test (10⁵ operations mirrored against a simple reference) under ASan.
  - [ ] Huffman round-trips random binary files of 0 B to 100 MB.
  - [ ] You used GDB (not printf) to find at least one real bug, and wrote it up in a README.

---

#### Phase 3 — Interpreter warm-up and the first cool project (weeks 17–26) · Pre-Stage 3 + Stage 2.5

**Goal:** go from CLI tools to *a working virtual computer that plays games*.

- **Build (learning track):**
  1. [ ] **#9 Brainfuck** (one evening, first primary-spec read).
  2. [ ] **#10 JSON parser** (1–2 weeks); then read cJSON and write down three design differences.
  3. [ ] **#11 CHIP-8 ⭐**: own repo under `~/_dev/c/chip8`. Playbook §14.3 (milestones M0–M8).
- **Fun track:** one raylib game from §13 (Snake or Tetris) to learn raylib *before* CHIP-8 needs it.
- **Hardware:** start Woz **W3** (breadboard 8-bit CPU). It's a 2–3-month background project from here; do one module (clock, register, ALU, RAM, PC, output, control) every two weeks.
- **Read:** DDIA chapters 4–5. **First public writeup:** the CHIP-8 README or a blog post: "the hardest bug in my emulator".
- **Foundations (§15):** Nand2Tetris projects 1–5 (gates to CPU), alongside W3 and CHIP-8; CS:APP ch. 7 (linking).
- **Code to read (§16):** cJSON after your JSON parser; two open-source CHIP-8 emulators after yours passes the test ROMs.
- **Exit check:**
  - [ ] CHIP-8 passes the Timendus test suite; five games playable; core has no raylib dependency.
  - [ ] You've read one other CHIP-8 implementation and listed what it did better.

---

#### Phase 4 — Crafting Interpreters (months 7–9) · Stage 3

**Goal:** a working language implementation where you understand every component.

- **Study + build:** [ ] **#12 clox**: *Crafting Interpreters* Part 1 read for concepts, Part 2 typed in C with every chapter's challenges, then **one original feature** of your own design (e.g. `switch`, string interpolation, lists, or `const`). Playbook §14.3.
- **Fun track (parallel):** [ ] **#13 particle sim / reaction-diffusion**, one weekend per iteration. Or Weird Shelf (§12.3) Falling-sand or Particle Life.
- **Hardware:** continue W3; add **W4** (EEPROM programmer) when the CPU needs microcode.
- **Gap drawer, if the itch is real:** own `malloc` or the thread pool (§12.2).
- **Read:** DDIA chapters 6–7 (replication, partitioning); CS:APP chapter 9 (virtual memory) alongside clox's GC chapters.
- **Foundations (§15):** OSTEP part I (virtualization: processes, scheduling, paging) alongside clox's GC chapters; Nand2Tetris 6–8 as a stretch.
- **Code to read (§16):** Lua 5.4 (`lvm.c`, `lgc.c`) and Wren, compared with your clox; antirez's `kilo`.
- **Exit check:**
  - [ ] clox runs the book's test suite plus your own tests for your feature.
  - [ ] You can draw clox's architecture from memory: scanner → compiler → chunk → VM → objects/strings/tables → GC.
  - [ ] W3 runs at least a hand-assembled counting program.

---

#### Phase 5 — Zig by porting (months 9–11) · Stage 4.5

**Goal:** a second systems language, learned by fighting only the language.

- **Study:** `guides/zig-guide/book/` chapters 1–34 at a brisk pace (chapter projects are optional where they repeat C work you've already done; do the drills).
- **Build:**
  1. [ ] **#15 hexview-zig** (book chapters 27–28, released in 33): the official port, packaged with `build.zig`, a "C vs Zig" README.
  2. [ ] **Port bridge** on your Huffman or JSON project, one file at a time: compile the C sources into the Zig build (book chapter 29, exercise 1), then replace them file by file.
  3. [ ] Optional: CHIP-8 emulator in Zig (book chapter 34 capstone, on chapter 20's decoder).
- **Hardware:** [ ] **Embedded: bare-metal Pico** (§12.2): blinky → UART console → data logger, in Zig or C. Then start **W5** (6502 single-board computer).
- **Read:** DDIA chapters 8–9.
- **Foundations (§15):** OSTEP parts II–III (concurrency, persistence).
- **Code to read (§16):** Zig std (`array_list.zig`, `hash_map.zig`, `Io`); TigerBeetle's `TIGER_STYLE.md` and one module.
- **Exit check:**
  - [ ] hexview-zig byte-identical to xxd; `zig build test` runs unit + golden tests from a fresh clone.
  - [ ] A Pico running your own firmware prints to a serial console.

---

#### Phase 6 — Go deep on ONE branch, plus C++ (months 11–15) · Stage 4

**Goal:** one serious, months-long project that proves depth.

- **Study:** `guides/cpp-guide/book/` chapters 1–34. If you choose 14b, do C++ chapters 1–19 *first*: the ray tracer builds on chapter 19's `mat` vector and matrix type.
- **Build: pick exactly one** (Stage 4 rule):
  - [ ] **14a Game Boy emulator** (architecture branch; C or C++). Playbook §14.3, or the Zig Tier 2 spec.
  - [ ] **14b Ray Tracing in One Weekend → The Next Week → software rasterizer** (graphics branch, C++). Playbook §14.3.
- **Then:** [ ] C++ chapter 20's **memory-hierarchy microbench** on your machine, and use it to make your branch project measurably faster.
- **Hardware:** **W6** (your monitor ROM) → **W7** (Tiny BASIC in 6502 assembly) on your SBC, at a relaxed pace.
- **Career:** [ ] first open-source PR (docs or a small bug) to a project you use.
- **Foundations (§15):** Patterson & Hennessy ch. 4–5 (Game Boy branch) **or** Essence of Linear Algebra + Immersive Linear Algebra (graphics branch); Skiena's graph chapters.
- **Code to read (§16):** SameBoy or mGBA (Game Boy) **or** tinyrenderer (graphics); {fmt} and Dear ImGui for C++ library design.
- **Exit check:**
  - [ ] Game Boy: Blargg cpu_instrs + instr_timing pass and Tetris is playable; **or** ray tracer: the final RTIOW image and a BVH speedup table.
  - [ ] A README with a performance table and a flame graph.

---

#### Phase 7 — Rust and networked systems (months 15–19) · Stage 5 part 1

**Goal:** the architect track turned into running code; the third systems language.

- **Study:** `guides/rust-guide/book/` chapters 1–34 (hexview-rs in chapter 26 is the roadmap's Rust entry route).
- **Build (in Rust, or C if you prefer; the Rust book builds both):**
  1. [ ] **#16 Redis-lite** (Rust book chapter 27's kvserver is the core; chapter 32 for the tokio port). Playbook §14.3.
  2. [ ] **#17 Bitcask** (start from the Rust book chapter 27's append-only log), with the kill-9 crash harness. Playbook §14.3.
  3. [ ] **#18 NATS-lite**. Playbook §14.3.
- **Hardware + software:** one §12.6 project. The natural next step is the **Pico PIO logic analyzer**, which you'll use to debug your 6502 SBC.
- **Read:** DDIA chapters 10–12 finished; read 5 public postmortems and write one paragraph each on "what would have prevented it".
- **Foundations (§15):** Kurose & Ross ch. 1–3 and Beej's network guide; CMU 15-445 storage and indexing lectures.
- **Code to read (§16):** Redis `ae.c` and `networking.c` after Redis-lite; tokio's `mini-redis`; ripgrep.
- **Exit check:**
  - [ ] `redis-benchmark` runs against Redis-lite with results in the README.
  - [ ] Bitcask survives 1,000 kill-9 cycles with zero lost acknowledged writes.
  - [ ] Three ADRs written for real decisions in these projects.

---

#### Phase 8 — Signal projects and the portfolio (months 19–24) · Stage 5 part 2

**Goal:** a portfolio that gets you hired: range, depth, and things nobody else has.

- **Build:**
  1. [ ] **#19 Text editor** (kilo-style; read kilo *after*).
  2. [ ] **Two** projects from §12.7. Pick for range: one *distributed* (Raft KV + deterministic simulation testing) and one *toolchain/OS* (self-hosting C compiler, container runtime, or KVM hypervisor).
  3. [ ] One finished Weird Shelf (§12.3) project with a striking demo (4 KB demo, deep-zoom Mandelbrot, evolving creatures).
- **Hardware:** **W8** (video out) and **W10** (minimum-chip redesign → a fabricated KiCad PCB). This is the board you can bring to an interview.
- **Portfolio (§12.8):** [ ] six pinned repos chosen for range; [ ] every one opens with a GIF/photo/headline number; [ ] three long-form writeups; [ ] CV lines written as *built X, measured Y, compared against Z*.
- **Foundations (§15):** the Raft paper and MIT 6.5840 lectures; *Writing a C Compiler* if you pick the compiler project.
- **Code to read (§16):** chibicc commit by commit; SQLite's `btree.c`; etcd's `raft` package or TigerBeetle's VSR.
- **Exit check:** a stranger can understand each pinned project in two minutes from the README alone. Ask a friend to try.

---

#### Phase 9 — The Woz finale and beyond (year 3+)

**Goal:** own every layer, transistor to interpreter.

- [ ] **W9** Apple II–class emulator (cycle-accurate 6502, Klaus Dormann tests).
- [ ] **W11** RISC-V RV32I core on an FPGA, verified with riscv-tests.
- [ ] **W12** your kernel (Zig or Rust) + your BASIC or Lox running on *your* CPU.
- [ ] Self-hosting compiler targeting your RISC-V core (§12.7 compiler + assembler + linker).
- [ ] **Foundations (§15):** MIT 6.1810 xv6 labs; Patterson & Hennessy for W11.
- [ ] **Code to read (§16):** xv6 end to end, then one Linux subsystem; LLVM, SerenityOS or DuckDB as the large-codebase stretch.
- From here, the interest map (§6) is the menu. Pick by itch, keep the two-track rule, and finish things.

---

### 11.4 When you're stuck, behind, or bored

| Situation | Do this |
|---|---|
| Stuck on a bug > 2 sessions | write the bug up as if for a stranger (expected / actual / tried); half the time the writeup solves it. Then ask for a *hint*, not a fix (rule #6) |
| Stuck at a phase gate > 2 weeks | shrink: cut the project to a smaller MVP that still passes the exit check's *spirit*, finish it, note the cut in the README, move on |
| Behind schedule | not a problem by itself. Check `ESTIMATES.md`: if everything takes 2× longer, double all remaining estimates. That's calibration, not failure |
| Bored with the learning track | swap the fun-track project for something from §12.3, or spend a whole week on the hardware step. Don't start a third project (rule #2) |
| Tempted by a shiny new project | add it to an `IDEAS.md` with one line of why; revisit at the next phase gate |
| Lost the thread after a break | open `LOG.md`, read the last "next session starts with", do only that |

### 11.5 Progress tracker (copy into LOG.md and tick as you go)

```
Phase 0  [ ] bench set up
Phase 1  [ ] #1 conv  [ ] #2 hexview  [ ] #3 wc                          [ ] W1
Phase 2  [ ] #4 Life  [ ] #5 dslab  [ ] #6 cut/sort/uniq/tr  [ ] #7 Huffman  [ ] #8 dupefind   [ ] W2
Phase 3  [ ] #9 BF  [ ] #10 JSON  [ ] #11 CHIP-8                          [ ] W3 started
Phase 4  [ ] #12 clox (+ own feature)  [ ] #13 particles                  [ ] W3 done  [ ] W4
Phase 5  [ ] Zig book  [ ] #15 hexview-zig  [ ] port bridge  [ ] Pico bare-metal   [ ] W5
Phase 6  [ ] C++ book  [ ] 14a Game Boy  OR  [ ] 14b ray tracer  [ ] microbench  [ ] first OSS PR  [ ] W6 [ ] W7
Phase 7  [ ] Rust book  [ ] #16 Redis-lite  [ ] #17 Bitcask  [ ] #18 NATS-lite  [ ] logic analyzer
Phase 8  [ ] #19 editor  [ ] §12.7 distributed  [ ] §12.7 toolchain/OS  [ ] Weird Shelf demo  [ ] W8 [ ] W10 PCB  [ ] portfolio
Phase 9  [ ] W9  [ ] W11  [ ] W12  [ ] self-hosting compiler on own CPU
```

Foundations (§15) and code reading (§16), one line per phase:

```
Phase 1  [ ] CS:APP 1–2                          [ ] read BusyBox + GNU wc      [ ] READING.md #1
Phase 2  [ ] CS:APP 3, 6   [ ] Skiena 1–4        [ ] read Redis sds/dict, stb
Phase 3  [ ] Nand2Tetris 1–5   [ ] CS:APP 7      [ ] read cJSON, two CHIP-8s
Phase 4  [ ] OSTEP part I                        [ ] read Lua, Wren, kilo
Phase 5  [ ] OSTEP parts II–III                  [ ] read Zig std, TigerBeetle
Phase 6  [ ] P&H 4–5  OR  [ ] linear algebra     [ ] read SameBoy/mGBA OR tinyrenderer; fmt, ImGui
Phase 7  [ ] Kurose & Ross 1–3   [ ] 15-445      [ ] read Redis ae/networking, mini-redis, ripgrep
Phase 8  [ ] Raft + 6.5840                       [ ] read chibicc, SQLite btree, a Raft implementation
Phase 9  [ ] 6.1810 xv6 labs                     [ ] read xv6, one Linux subsystem
```

---

## 12. The Master Project List

The full ordered build sequence. Each project adds exactly one new skill
on top of the previous ones (the §4 ladder rule). Learning track =
deliberate practice; fun track = cool thing sized to current skill. One
project per track at a time — everything else on this list waits its
turn. Playground = `~/_dev/playground` (§9); **own repo** = a new repo
under `~/_dev/c/`.

**Stages vs phases.** Stage numbers (from §4) say what a project builds on; §11's phases say when you do it. They line up except for one swap: Stage 4.5 (#15, the Zig port) runs in Phase 5, before Stage 4 (#14a/#14b) in Phase 6.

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

**Sequencing in one line (the §11 order):** 1→2→3 → (4 fun) → 5 → 6 → 7 → (8 fun) → 9 → 10 → **11** → **12** + (13) → 15 → 14a *or* 14b → 16→17→18→19.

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

### 12.4 The Woz Path (build the whole machine, then make it smaller)

Steve Wozniak's edge was not a language. He understood the machine **from
the transistor up**, and he kept redesigning with fewer and fewer chips until
the design got elegant. The Apple I was a 6502, some RAM, a terminal circuit
and a ROM monitor he wrote by hand. The Apple II added color video produced
by timing tricks, and Integer BASIC, which he wrote in hand-assembled 6502
code. Later he built a floppy controller from a handful of chips plus
software. This path recreates that arc on purpose. It runs parallel to the
main sequence. Pull the next step whenever the electronics itch is real. Each
step is a portfolio piece in its own right.

| Step | Build | Fits | What it teaches | Time |
|---|---|---|---|---|
| W1 | **Logic from scratch**: NAND/NOR from discrete transistors on a breadboard → half adder → 4-bit ripple-carry adder with LEDs | anytime | what a gate *is*; propagation delay you can measure on a scope | 1–2 weekends |
| W2 | **74HC-series clock, counter, and 7-segment decoder**: 555 astable clock with single-step button, 74HC161 counter, decoder logic you minimized by hand (Karnaugh maps) | after W1 | sequential logic, debouncing, minimization; the "fewer chips" game begins | 1–2 weeks |
| W3 | **Breadboard 8-bit CPU** (SAP-1 style, Ben Eater series as reference): registers, ALU, RAM, program counter, microcoded control in EEPROM | after W2, alongside CHIP-8 | the fetch-decode-execute loop in wires; microcode | 2–3 months |
| W4 | **EEPROM programmer**: Pico/Arduino + shift registers, a host-side CLI in C/Zig/Rust that flashes binary files over serial | with W3 | the first tool chain that touches your own hardware | 1–2 weeks |
| W5 | **6502 single-board computer**: 65C02 + 32K RAM + 32K EEPROM + 65C22 VIA + 6551 ACIA (or a UART via the VIA), address decoding with as few gates as you can | after W3 | memory maps, address decoding, bus timing, interrupts | 1–2 months |
| W6 | **Your own monitor ROM** in 6502 assembly: examine/deposit/run memory over serial, Woz Monitor style but designed from scratch, under 256 bytes as a stretch | with W5 | assembly under a byte budget; an interactive system you own end to end | 2–4 weeks |
| W7 | **Your own BASIC** (integer-only, Tiny BASIC dialect) in 6502 assembly, loaded from your monitor | after W6, after clox (#12) | an interpreter at the lowest level: tokenizer, line store, expression evaluator in 8-bit registers | 1–2 months |
| W8 | **Video out**: composite or VGA signal timed from logic or a Pico PIO, a text mode for your 6502 SBC (characters from a font ROM) | after W5 | video timing, the trick that made the Apple II | 1 month |
| W9 | **Apple II–class emulator**: cycle-accurate 6502 core passing Klaus Dormann's functional tests, then the Apple II's odd interleaved video memory, keyboard and speaker | after #14a or W5 | emulating a machine whose hardware you now understand; Woz's design read from the emulator side | 2–3 months |
| W10 | **Chip-count golf**: redesign your SBC (or a Pong/Breakout-style game in pure logic, the way Woz did Breakout for Atari) with the fewest ICs you can manage, then lay it out as a real PCB in KiCad and get it fabricated | after W5/W8 | design economy, PCB layout, DFM; a board you can hand to an interviewer | 1–2 months |
| W11 | **CPU on an FPGA**: your own RISC-V RV32I core in Verilog/SystemVerilog on a cheap board (Tang Nano 9K / iCEBreaker), verified with your own testbench and riscv-tests, running C programs you compiled | after W3 + the custom ISA trio (§12.2) | the modern version of W3; directly hireable (CPU/FPGA/verification roles) | 2–3 months |
| W12 | **Full stack on your own CPU**: your RISC-V core + UART + your tiny kernel (Zig or Rust) + your Lox/BASIC running on it | capstone | every layer, transistor to interpreter, yours | open-ended |

**Safety:** everything on this path is low-voltage DC (5 V / 3.3 V). Use a
current-limited bench supply. Never power experiments from mains. Leave
anything above ~30 V (Nixie tubes, CRTs) until you have a mentor or real
training.

### 12.5 The Electronics Bench (hardware-first builds)

Pure hardware projects, light on code, to build the intuition that makes the
Woz path and the embedded work click. Start with a multimeter, a breadboard,
a cheap USB oscilloscope or logic analyzer, and a bench supply.

| Project | Fits | Why unique / what it proves | Time |
|---|---|---|---|
| Crystal radio → one-transistor AM receiver | anytime | radio with no battery, then with gain; resonance and LC tuning in your hands | 1 weekend |
| Relay logic adder (4-bit, clicking audibly) | with W1 | logic you can *hear*; how the first computers felt | 1–2 weekends |
| Discrete-transistor astable/flip-flop → binary counter | with W1 | memory from two transistors; the scope shows the switching edges | 1 weekend |
| Op-amp toolkit: amplifier, active filter, Schmitt trigger, oscillator | after W2 | the analog vocabulary every embedded engineer is quietly expected to have | 2 weeks |
| Analog synth voice: VCO (exponential converter) → VCF (ladder or state-variable) → VCA with an ADSR envelope | after op-amp toolkit | a musical instrument you designed; analog design with a measurable result (tune it to 1 V/oct) | 1–2 months |
| R-2R ladder DAC + reconstruction filter | after op-amps | how digital becomes analog; feeds the chiptune tracker and video projects | 1 weekend |
| Switching power supply (buck converter) from a 555 or a discrete controller | after op-amps | power electronics fundamentals: inductors, efficiency you measure | 2 weeks |
| Theremin (two RF oscillators, heterodyne) | after op-amps | contactless instrument; a beat frequency you can play | 2 weeks |
| Build your own oscilloscope probe calibrator, function generator, and LC meter | after op-amps | lab instruments built by you, each validated against a real one | 2–3 weeks |
| First KiCad PCB: any of the above as a fabricated board (JLCPCB/PCBWay, ~$5) | after any | schematic capture → layout → fab → solder → bring-up; a real-world deliverable | 2–3 weeks |

### 12.6 Hardware + Software (where the two halves meet)

Firmware and host software together. These are the most memorable projects
for embedded, robotics, automotive, aerospace and hardware-startup roles,
because you can put a physical object on the table and walk through every
layer. Language fit: C or Zig for bare-metal, Rust (`embassy`, `rp-hal`) for
safe embedded, C++ for host tools and DSP.

| Project | Fits | Why unique / what it proves | Time |
|---|---|---|---|
| **Pico PIO logic analyzer** with a SUMP-protocol host so PulseView/sigrok can drive it, plus your own protocol decoder (UART/I²C/SPI) in the host app | after Pico bare-metal (§12.2) | you build the tool you'd otherwise buy; PIO state machines are rare skills | 3–4 weeks |
| **CHIP-8 handheld**: your emulator (#11) on a Pico/RP2350 with an SPI LCD, buttons, buzzer, games loaded from SD | after #11 + Pico | software project → physical console; a demo anyone gets instantly | 3–4 weeks |
| **Software-defined radio from IQ samples** (RTL-SDR dongle, ~$30): write the FM demodulator yourself (no GNU Radio), then decode ADS-B aircraft transponders and plot planes on a map | after FFT analyzer (§12.3) | real DSP on real signals from the sky; very rare on CVs | 1–2 months |
| **NOAA/Meteor weather-satellite image decoder**: record a pass with a homemade V-dipole, decode APT/LRPT to an image yourself | after SDR | you pull pictures from a satellite with code you wrote; great story | 1 month |
| **Satellite tracker + antenna rotator**: SGP4 orbit propagation from TLEs (implement it), two servos/steppers point a Yagi | after SDR | orbital mechanics + control + hardware in one | 1–2 months |
| **Bare-metal RTOS on Cortex-M** (STM32/RP2040): your own context switch in assembly, a preemptive scheduler, mutexes, message queues, a tickless idle | after tiny-kernel or Pico | the most-asked embedded interview topic, built instead of talked about | 1–2 months |
| **USB keyboard from scratch**: KiCad PCB, key-matrix scanning, debouncing, your own USB HID descriptor/firmware (TinyUSB allowed for the stack at first, own descriptor handling), layers | after first PCB | a product you use every day, every layer yours | 1–2 months |
| **Self-balancing robot**: IMU fusion (complementary → Kalman filter you derive), PID with tuning plots streamed to a host app | after op-amps or Pico | control theory demonstrated, not claimed; videos sell it | 1–2 months |
| **Pen plotter + toolchain**: steppers and a frame, your own G-code interpreter firmware with acceleration planning, a host tool converting SVG → optimized paths (TSP ordering) | after Pico | mechanics + firmware + computational geometry | 2 months |
| **Polyphonic synthesizer firmware**: I²S DAC, MIDI in, wavetable + FM voices, filters written in fixed-point; pairs with the analog synth for a hybrid | after chiptune tracker (§12.3) | real-time DSP under hard deadlines; audio-company bait | 1–2 months |
| **Tiny ML on a microcontroller**: train a gesture or keyword model with your from-scratch neural net (§12.7), quantize to int8 yourself, run inference on a Pico with an IMU or microphone | after the neural-net project | ML that fits in 256 KB; you did the quantization math | 3–4 weeks |
| **Hardware random number generator**: avalanche-noise circuit → ADC → von Neumann debiasing → your own implementation of the NIST SP 800-22 statistical tests | after op-amps | analog noise to statistically validated bits; crypto-adjacent and rare | 2–3 weeks |
| **Floppy flux reader**: drive a PC floppy drive from a Pico, capture raw flux timings with PIO, decode MFM/GCR sectors yourself and recover files from old disks | after logic analyzer | digital archaeology; Woz's floppy controller from the other side | 1–2 months |
| **CAN bus sniffer** (read-only on your car or a bench ECU): MCP2515/native CAN, decode OBD-II PIDs, live dashboard on the host | after Pico | automotive embedded entry ticket | 3–4 weeks |
| **LoRa mesh messenger**: two or more nodes, your own routing protocol (flooding → distance-vector), message ACKs, a tiny chat UI | after Pico + networking | radio networking with protocol design you can defend | 1–2 months |
| **Thermal camera**: MLX90640 sensor, bilinear/bicubic interpolation and a colormap in firmware, frames streamed to a desktop viewer | after Pico | sensor + image processing + UI | 2–3 weeks |
| **Your own USB device + Linux kernel driver**: a Pico enumerates as a vendor-class USB device (a sensor or LED panel); you write the Linux kernel module that drives it and a `/dev` or sysfs interface, then a user-space tool on top | after Pico bare-metal + the USB keyboard | the firmware ↔ kernel ↔ user-space boundary, all three sides yours; the rarest embedded-Linux skill | 3–4 weeks |
| **SPICE-lite → bench verification loop**: simulate a circuit in your own simulator (§12.7), build it, measure with your logic analyzer/scope, explain the differences | after SPICE-lite | closes the loop between theory, code and hardware | 2 weeks |

### 12.7 Signal Projects (pure software that stands out)

Software-only builds picked because almost nobody has them, because they
produce **numbers and demos** an interviewer can check, and because each one
is the hard core of a real industry. Language fit is noted, but most work in
any of the four.

| Project | Fits | Why unique / what it proves | Time |
|---|---|---|---|
| **Self-hosting C compiler** (chibicc-style, own design): C subset → x86-64 asm, then compile *itself* | after clox (#12) | "my compiler compiles my compiler" is a sentence few people can say | 2–4 months |
| **Deterministic simulation testing framework**: run a distributed system (your Raft KV below) in a single-threaded simulator with a seeded scheduler, fake network and fake disk; inject faults; replay failures from a seed | after Raft | the FoundationDB/TigerBeetle technique; senior-level distributed-systems signal | 1–2 months |
| **Raft KV store**: leader election, log replication, snapshots, linearizable reads; test it with your simulator and a Jepsen-style history checker | Stage 5, after #16–#18 | consensus implemented and *proven* with tests | 2–3 months |
| **Container runtime from scratch**: namespaces, cgroups v2, `pivot_root`, overlayfs, seccomp; run a real Alpine rootfs | Stage 4 systems | "I know what Docker does" with receipts; infra/platform roles | 3–4 weeks |
| **KVM hypervisor**: use `/dev/kvm` to boot a tiny guest (your bootloader/kernel!), emulate a serial port via port I/O exits | after tiny kernel | virtualization at the API level, very rare | 3–4 weeks |
| **eBPF observability tool**: trace syscalls or TCP retransmits with your own BPF programs (libbpf/aya), live TUI | after strace clone (§12.3) | the hottest Linux systems skill, demonstrated | 2–3 weeks |
| **x86-64 assembler + ELF linker**: assemble your compiler's output and link it with no binutils | after self-hosting compiler | the last missing piece of an all-yours toolchain | 1–2 months |
| **JIT for your Lox**: hot functions compiled to machine code, deoptimization back to bytecode | after clox + BF JIT | runtime engineering, the V8/LuaJIT world | 1–2 months |
| **Garbage collector lab**: mark-sweep → mark-compact → copying → generational, all on the same interpreter, with pause-time histograms | after clox | memory-management depth with measurements | 1 month |
| **Chess engine**: bitboards, magic move generation, alpha-beta with transpositions, then a small NNUE; play it on Lichess as a bot and publish its rating | Stage 3+ | an externally verified number (Elo) on your CV | 1–3 months |
| **CRDT local-first editor**: RGA/Fugue sequence CRDT, sync over WebSocket or P2P, offline edits merge correctly; property-test convergence | Stage 5 | the Figma/Linear/Automerge technology; distributed-data design | 1–2 months |
| **Neural network + autograd from scratch**: tensors, reverse-mode autodiff, MLP → CNN, train MNIST to >98%, then quantize (feeds TinyML in §12.6) | Stage 3+ (C++ or Rust) | ML internals instead of ML API calls | 3–4 weeks |
| **Spreadsheet engine**: formula language, dependency graph with topological recalculation, cycle detection, a TUI grid | Stage 3+ | parsing + graphs + incremental computation in one familiar product | 3–4 weeks |
| **SPICE-lite circuit simulator**: netlist parser, modified nodal analysis, Newton-Raphson for diodes/transistors, transient analysis; compare to ngspice | after BigInt/linear algebra | bridges your electronics bench and numerical methods | 1–2 months |
| **TrueType font rasterizer**: parse `glyf`/`loca`/`cmap`, flatten quadratic Béziers, anti-aliased scanline fill, kerning; render a paragraph | after PNG decoder | text rendering is everywhere and almost nobody understands it | 3–4 weeks |
| **Video decoder**: MPEG-1 (or your own simple codec with motion compensation), play a real file in a window | after PNG decoder | codecs from the bits up; media-industry signal | 1–2 months |
| **ANS entropy coder + LZ77 compressor**: rANS/tANS (the zstd technique), compare ratio and speed with gzip/zstd | after Huffman (#7) | modern compression nobody else on the shortlist has implemented | 3–4 weeks |
| **Regex → DFA compiler with a JIT backend**: Thompson NFA → subset construction → minimized DFA → x86-64 code | after BF JIT | automata theory turned into raw speed; benchmark vs RE2/PCRE | 1 month |
| **BitTorrent client**: bencode, tracker, peer wire protocol, piece selection, download a real Linux ISO | Stage 5 | real-world protocol against real peers | 3–4 weeks |
| **Recursive DNS resolver with DNSSEC validation** | Stage 4 networking | the internet's phone book, resolved from the root servers by you | 3–4 weeks |
| **Order-book matching engine**: price-time priority, lock-free ingest, latency histogram in nanoseconds, replay real market data | after thread pool (C++/Rust) | the trading-firm interview project, done properly | 3–4 weeks |
| **Audio plugin (CLAP/VST3) in C++**: a filter or reverb with your own DSP, GUI, and automation, loaded in a real DAW | after chiptune tracker | ships into tools musicians actually use | 1 month |
| **Real-time fluid sim** (FLIP or position-based fluids) on the CPU with SIMD, later a compute shader | after N-body (§12.2) | physics + performance + visuals | 1 month |
| **Procedural planet**: noise-based terrain on a cube-sphere, LOD quadtree, atmosphere scattering shader | after software rasterizer | graphics engineering portfolio centerpiece | 1–2 months |
| **Digital logic simulator with a GUI**: draw gates, simulate with event-driven timing, export to your FPGA's Verilog | with the Woz Path | the software twin of W1–W3 | 3–4 weeks |
| **Patch-theory version control** (Darcs/Pijul-style): commutative patches, conflict-free merges in more cases than git | after git-on-zdb (§12.3) | version control from first principles; a deep design conversation starter | 1–2 months |
| **Static analyzer for C**: reuse your compiler's parser, detect use-after-free and leaks on simple paths, report like a linter | after self-hosting compiler | security/tooling signal; reuses your own infrastructure | 1 month |
| **Rollback-netcode multiplayer game**: a small 2-player fighting or racing game over UDP with GGPO-style rollback: deterministic fixed-point simulation, input prediction, resimulation on late inputs, desync detection by state hash | after #11 or a raylib game | the technique behind modern fighting games; determinism and networking in one project, and it's fun to demo | 4–6 weeks |
| **Tiny browser engine**: HTML tokenizer → DOM, a CSS subset with selector matching and the cascade, block and inline layout, painted with your TrueType rasterizer (above) | after the font rasterizer | the most layered program people use daily, reduced to its core (robinson and the *Web Browser Engineering* book as references, read after) | 2–3 months |
| **TLS 1.3 client from scratch**: X25519, HKDF, AES-GCM or ChaCha20-Poly1305 implemented yourself, the handshake state machine, certificate-chain parsing; fetch a page from a real server | after Cryptopals (§17.4) | you'll never ship it, and that's the point: the protocol under every HTTPS request, understood byte by byte | 1–2 months |
| **GPU compute port**: move Particle Life or the ray tracer to compute shaders (Vulkan, WebGPU or CUDA); measure the speedup and explain it with occupancy and memory bandwidth | after the CPU version | parallel programming the way modern hardware does it; a before/after number for the README | 3–4 weeks |

### 12.8 Making a project hire-worthy (the presentation layer)

A unique project only helps if someone can see in two minutes that it is
real. Treat this as part of "finished" (rule #3) for anything in §12.3–12.7:

1. **A README that opens with the result**: a GIF, a screenshot, a photo of
   the hardware, or a headline number ("passes 98% of JSONTestSuite",
   "1,850 Elo on Lichess", "4.2 GB/s", "boots on my own CPU").
2. **A benchmark or verification table** against a known reference (xxd,
   ngspice, zstd, ripgrep, riscv-tests, a test-ROM suite).
3. **An architecture diagram** and a *decisions* section (the ADRs from
   rule #7). This is what senior engineers read.
4. **A "what I'd do next" list.** It shows judgment about scope.
5. **One write-up** per big project (blog post or long README): the hardest
   bug and how you found it. Interviewers ask exactly this.
6. **For hardware**: schematic PDF, KiCad files, BOM with costs, a short
   video of it working.
7. **Pin the best six** on your GitHub profile. Pick for range: one systems
   project, one language/compiler, one graphics/sim, one distributed, one
   hardware, and one wildcard.

### 12.9 The Engine Iceberg (twenty from-scratch engines)

A ranked list of twenty "build the engine yourself" projects, from a video
ranking of portfolio projects by depth. Half of them are already on this
roadmap under another name; the rest fill real gaps (regex engines, raw sockets,
HTTP, proxies, LSM trees, B-trees, commit logs, agent harnesses). The table
says where each one lives. **New** marks an entry this section adds; slot it in
where *Fits* says, under the usual rule that stage boundaries decide and
only one project per track runs at a time.

The video's advice matches rules #1–#3: build each core with **no
third-party libraries** (the standard library, man pages and RFCs only), and
avoid the two traps that kill side projects: rewriting a toy engine in a second
language before it works in the first, and stopping when the happy path passes
instead of handling the edge cases. (Ports are still on this roadmap, but only
*after* the first version is finished: #15 and the books' port projects.)

| Tier | # | Project | Done when | Roadmap home | Fits | Time | Best in |
|---|---|---|---|---|---|---|---|
| C: bits and processes | I1 | Huffman file compressor | round-trips every file in a test corpus byte-for-byte; ratio table vs gzip | #7 | Stage 2 | 2–3 weeks | C |
| | I2 | grep with your own regex engine: parser → Thompson NFA → simulation over a state set, linear time | `a?ⁿaⁿ` with n = 30 runs in milliseconds where backtracking takes minutes; output matches `grep -E` on a test suite | **new**; then §12.7's regex → DFA JIT | after #6 | 2–3 weeks | C, Rust |
| | I3 | Concurrent TCP port scanner: non-blocking `connect` + `poll`, banner grabbing | scans ports 1–1024 on localhost in well under a second, results match `nmap -p1-1024 localhost`, banners for SSH/HTTP | §5 networking (port scanner) | Stage 2→3 | 1 week | C |
| | I4 | Unix shell: `fork`/`execvp`/`waitpid`, builtins (`cd`, `exit`), pipes, redirection, then job control | `ls \| wc -l > out` works; `cd` as a builtin and a README paragraph on why it can't be a program; Ctrl-C kills the child, not the shell | #19 (finish `shell`), §5 systems | Stage 2→3 | 2–4 weeks | C |
| B: networking | I5 | Raw-socket ping and packet sniffer: hand-packed ICMP echo with one's-complement checksum, an `AF_PACKET` sniffer decoding Ethernet/IPv4/TCP/UDP | RTTs match system `ping`; the sniffer's decode of a capture matches `tcpdump -nn` | **new** | Stage 4 networking | 1–2 weeks | C |
| | I6 | HTTP/1.1 server from scratch: `epoll`, request parsing, static files, keep-alive, MIME types | `curl -v` shows correct headers; serves a static site to a browser; `wrk` numbers with 1 000 connections in the README | §5 (web server); §14 playbook style | Stage 4 networking | 2–3 weeks | C, then Rust (tokio) |
| | I7 | Reverse proxy / layer-7 load balancer: round-robin over three back ends, health checks, failover | killing a back end mid-load shows zero failed requests after the health check interval; latency added by the proxy measured | §5 (load balancer); **new** as a standalone | after I6 | 2 weeks | Go-style in Rust or C |
| | I8 | BitTorrent client: bencode, tracker, peer wire protocol, SHA-1 piece verification | downloads a real Linux ISO whose checksum matches the published one | §12.7 | Stage 5 | 3–4 weeks | Rust, C++ |
| A: storage and memory | I9 | `malloc`/`free` + arena allocator on `mmap`: headers, splitting, coalescing | runs real programs via `LD_PRELOAD` (`ls`, `python3 -c 1`); fragmentation and speed table vs glibc | §12.2 memory allocator | after #5 | 2–3 weeks | C, Zig |
| | I10 | Tiny Redis: TCP server, RESP, your own hash table, TTL expiry | `redis-cli` SET/GET/EXPIRE work against it; `redis-benchmark` numbers in the README | #16 | Stage 5 | ~1 month | C, then Rust |
| | I11 | LSM-tree KV store: WAL, memtable, sorted SSTables, bloom filters, compaction | crash test (kill -9 mid-write, restart, verify) passes 1 000 times; bloom filter skips measured | **new** on the main list (follow-on to #17 Bitcask) | after #17 | 1–2 months | Rust, C++ |
| | I12 | SQLite-style B-tree page engine: 4 KiB pages, leaf/internal splits, a small SQL parser (`CREATE`, `INSERT`, `SELECT ... WHERE`) | a million inserted rows are found in O(log n) page reads (counted); the file survives restart; `cstack/db_tutorial` read *after* | **new** (§16 already points at SQLite's `btree.c`) | after I11 or #17 | 1–2 months | C |
| S: compilers, VMs, rendering | I13 | Ray tracer: rays, sphere intersection, diffuse and mirror materials, PPM output | renders the *Ray Tracing in One Weekend* cover scene | #14b | Stage 4 | ~1 month | C++ |
| | I14 | CHIP-8 emulator | the Timendus test ROMs pass; games playable | #11 | Stage 2.5 | 2–6 weeks | C, then every book's capstone |
| | I15 | Tree-walking interpreter with a Pratt parser: closures, lexical scope | runs *Crafting Interpreters* Part 1 test suite (jlox) in your language of choice | #12 M0 (jlox, read-only) → **new** as a built project | before #12 | 3–4 weeks | Rust, C++ |
| | I16 | Bytecode compiler + stack VM + mark-sweep GC | clox's test suite passes; GC stress mode (collect on every allocation) passes | #12 (clox); §12.7 GC lab follows | Stage 3 | 1–3 months | C |
| S+: isolation and distribution | I17 | Container runtime: `clone` with namespaces, `pivot_root`, cgroups v2 memory limit | runs `busybox sh` in an Alpine rootfs, isolated PID/mount/UTS; a 64 MB limit OOM-kills a test program | §12.7 container runtime | Stage 4 systems | 3–4 weeks | C, Rust |
| | I18 | Kafka-style partitioned commit log: segment files, monotonic offsets, mmapped index, `sendfile` reads, replication to followers | consumers resume from offsets after restarts; zero-copy throughput vs a `read`+`write` baseline measured; a follower catches up after being killed | **new** (complements #18 NATS-lite) | after #18 | 1–2 months | Rust, C |
| | I19 | Raft consensus: elections, heartbeats, log replication, snapshots | kill the leader mid-write in a five-node cluster: a new leader is elected and no acknowledged write is lost, over thousands of seeded simulation runs | §12.7 Raft KV + deterministic simulation | Stage 5 | 2–3 months | Rust |
| | I20 | Sandboxed coding-agent harness: an LLM tool-call loop that edits files, runs tests inside your I17 container, and feeds failures back | fixes a set of seeded failing tests in a sample repo without touching anything outside the sandbox; every tool call logged and replayable | **new** (§5's AI detour, done as systems work) | after I17 | 2–4 weeks | Rust, Python |

**How to use it.** The tiers are a depth ranking, not an order: the main
sequence (§12) still decides what comes next. Use the list when choosing
between candidates at a stage boundary, and as a portfolio check: five of these
finished to the §12.8 standard (one per tier from B up) is a stronger CV than
any number of wrapper apps. The three book project catalogs
(`guides/{cpp,rust,zig}-guide/book/projects.html`) each have an "Engine Iceberg" section on doing
these in that language.


### 12.10 Making the projects one system (the connective tissue)

§12–12.9 is a long list of separate builds. Four habits turn it into one
body of work: projects that *use each other*, a twist that makes each
standard project yours, real users, and a yardstick that shows how far
you've come.

#### The own-stack thread (dogfooding map)

**Rule: when a later project needs a component you already built, use
yours, not a library.** Fix it when it breaks; that is the lesson. By Phase
9 the portfolio stops being sixty separate repos and becomes one stack you
can draw on a whiteboard, which is the story interviewers remember.

| You built | Later it powers | What the reuse teaches |
|---|---|---|
| #5 dslab hash table and dynamic array | clox's string table (#12), Redis-lite's dict (#16) | API design you have to live with; a performance bug you put there yourself |
| Own `malloc` (§12.2, I9) | run clox and Redis-lite on it via `LD_PRELOAD`; the live heap visualizer (§12.3) watches it | allocator behavior under a real workload, not a benchmark |
| #10 JSON parser | config files for Redis-lite and NATS-lite; the test harness's machine-readable output | edge cases you skipped now bite your own tools |
| #7 Huffman / ANS coder (§12.7) | compress Bitcask segments (#17) and CHIP-8 save states | format versioning: old files must still open |
| I2 regex engine | search in your text editor (#19); a `grep` you use daily | performance on real files, not test strings |
| #19 text editor | becomes your editor for one project; syntax highlighting with your own clox-style scanner | usability bugs you can only find by using it |
| #12 clox | the scripting language inside the editor (macros) or Redis-lite (`EVAL`, as Redis does with Lua) | embedding an interpreter: a C API, sandboxing, error reporting |
| CHIP-8 assembler (#11 stretch) | write one original game in it; it ships on the CHIP-8 handheld (§12.6) | a toolchain is only done when someone builds something with it |
| #17 Bitcask | the storage engine under the Raft KV (§12.7) | crash recovery meets replication |
| zprof sampling profiler (§12.3) | profile every Stage 5 project; put a flame graph in each README | a measurement tool you trust because you know how it works |
| Pico logic analyzer (§12.6) | debug the 6502 SBC bus (W5) and the USB keyboard | the tool you built finds a real hardware bug |
| HTTP server (I6) + the static site generator from §13 (`ssg`, with your own Markdown parser) | serve your own portfolio site (§12.8) | uptime, logs and caching on a service people actually visit |
| Self-hosting compiler + assembler + linker (§12.7) | targets the custom ISA, then your RISC-V core (W11–W12) | the whole stack, transistor to compiler, all yours |

Keep a `STACK.md` in the playground: one line per component, which projects
use it, and its open bugs. Draw it as a dependency diagram at each phase gate.

#### One twist per main-sequence project

A standard project with one unusual feature is far more memorable than a
second standard project. Do the twist *after* the MVP and the playbook's
done-when list (§14.3) pass, and only one per project.

| # | Twist | Why it stands out |
|---|---|---|
| #1 conv | arbitrary bases 2–36 and arbitrary-length input (your own bignum add/multiply) | tiny bignum arithmetic; checked against Python's `int(s, base)` |
| #2 hexview | `--format` with a small description language (`u32le magic; u16 count; ...`) that colors and labels fields; ship descriptions for ELF, PNG and WAV headers | a hex viewer that understands file formats, like the ImHex pattern language |
| #3 wc | process the file in parallel chunks (handle words split across chunk boundaries) and beat GNU `wc` on a 1 GB file | a correctness puzzle plus a benchmark table |
| #4 Life | HashLife: quadtree memoization that runs a Gosper gun for 10¹⁰ generations in seconds | an algorithm that looks like magic |
| #5 dslab | a `--viz` mode that prints the hash table's buckets and probe lengths after each insert | makes load factor and clustering visible |
| #7 Huffman | canonical codes plus a `--explain` mode that prints the tree and each symbol's code | a compressor that teaches |
| #8 dupefind | content-defined chunking (rolling hash) to find files that are *mostly* identical | the core of rsync and backup tools |
| #10 JSON | a streaming mode that parses a 1 GB file in constant memory; 100% on JSONTestSuite | numbers in the README headline |
| #11 CHIP-8 | a time-travel debugger: step backward through a ring buffer of saved states, set breakpoints on memory writes | the feature emulator authors are proudest of |
| #12 clox | `clox --trace` in a browser: compile clox to WebAssembly, show the bytecode and stack live | a demo a stranger can click |
| #14a Game Boy | link-cable multiplayer between two instances over TCP | emulation meets networking |
| #14b ray tracer | render one frame of your CHIP-8 or Game of Life as 3D cubes | your own projects as the subject |
| #16 Redis-lite | pass a slice of the real `redis-benchmark` and `redis-cli` with no changes on their side | protocol compatibility is a hard, checkable claim |
| #19 editor | multiple cursors or a rope with undo history saved across sessions | data-structure work a user can feel |

#### Ship to strangers (the real-users track)

Solo projects never see real users, and users find bugs and design flaws that
no test plan does. Run one item per phase from Phase 3 onward, alongside the
usual tracks. They're small; the point is contact with people you don't know.

1. [ ] **Phase 3:** put the CHIP-8 emulator (WebAssembly build) on itch.io with one original game. Read every comment.
2. [ ] **Phase 4:** enter a game jam (Ludum Dare, a raylib jam, or the Octojam for CHIP-8) and submit something within the deadline. Scope control under a clock.
3. [ ] **Phase 5:** publish one CLI tool as an AUR package (you run Arch), with a man page and `--help` that follow the CLI conventions in `guides/beej-c-guide/bgc/c-standards.html`.
4. [ ] **Phase 6:** publish a library to a registry (crates.io, a Zig package, or a vcpkg/Conan port) with semantic versioning and a changelog. Make one breaking change *properly*.
5. [ ] **Phase 7:** run a small service (your HTTP server or Redis-lite behind it) on a cheap VPS for a month, with metrics and an SLO (§17.3). Write the postmortem for the first outage.
6. [ ] **Phase 8:** get one outside contributor: label "good first issue"s, write `CONTRIBUTING.md`, review and merge their PR.

#### The yardstick kata (measure your growth)

At every phase gate from Phase 1 on, rebuild **hexview** from an empty file, timed, with no
notes and no AI, in the current phase's main language. Stop when it passes
the #2 done-when list (§14.3). Record it in `LOG.md`:

```
kata  phase  lang  minutes  bugs-found-by-tests  bugs-found-by-sanitizers  notes
```

The first run takes a few hours; by Phase 6 it should take under 30 minutes.
The table is the proof of progress for low-motivation weeks, and an honest
answer to "how good am I now?". From Phase 5, add a second kata: a hash
table with deletion, timed the same way.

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

---

## 14. Project Playbooks (how to build each project, step by step)

§12 says *what* to build and §11 says *when*. This section says **how**: a
universal procedure every project follows (§14.1), templates (§14.2), and a
milestone-by-milestone playbook for every main-sequence project (§14.3), the
Woz Path (§14.4), and the bigger hardware/signal projects (§14.5).

The playbooks give milestones and **verification steps**, never code (rule
#6). Each milestone should be a commit that leaves the project working.

### 14.1 The universal procedure

This is the Project Loop (§2) turned into concrete actions and artifacts.

| Step | Do | Artifact | Time |
|---|---|---|---|
| 1. Spec | One paragraph: what it does, inputs, outputs, MVP scope, **non-goals** | `README.md` → Spec | 20 min |
| 2. Reference | Find the oracle you'll test against (a real tool, a spec, a test suite, a reference implementation's *output*) | README → Test plan, first line | 15 min |
| 3. Estimate | Hours for the MVP, written before coding | `ESTIMATES.md` row | 5 min |
| 4. Milestones | Copy the playbook's milestones (or write 5–10 of your own); each one must be verifiable | `MILESTONES.md` checklist | 15 min |
| 5. Walking skeleton | The thinnest end-to-end version: reads real input, produces real (even wrong) output, builds with strict flags | first commit | 1 session |
| 6. Test harness | The way you'll check correctness *automatically*: a `tests/run.sh` diffing against the oracle, or unit tests | `tests/` | 1 session |
| 7. Milestones | One at a time; commit when each passes its verification; never two half-done | commits | most of it |
| 8. Harden | Empty input, huge input, garbage input, missing files, permissions, interrupted I/O; sanitizers on; a fuzzer for parsers | more tests | 10–20% of total |
| 9. Finish | README complete (build/run, design, test plan, results/benchmarks, lessons, estimate vs actual); ADRs for decisions | README, `ADR/` | 1 session |
| 10. Retro | Three lines: what went well, what to do differently, what to reuse. Update `ESTIMATES.md` | `LOG.md` | 10 min |
| 11. Showcase (§12.8 projects only) | GIF/photo/headline number at the top of the README; pin if it makes the six | README | 1 session |

**Rules of thumb inside the procedure**

- If a milestone takes more than three sessions, split it.
- If you can't describe how to verify a milestone, it isn't a milestone yet.
- The oracle is everything: `xxd`, `wc`, GNU tools, test ROMs, JSONTestSuite,
  `redis-benchmark`, `riscv-tests`. Projects with an oracle get finished;
  projects without one drift.
- Read reference implementations **after** your MVP works, never before.

### 14.2 Templates

**README.md** (the playground's `play new` creates the first four headings):

```markdown
# <name>
<one-line pitch + GIF/screenshot/headline number when it exists>

## Spec
<what, inputs, outputs, MVP scope, non-goals>

## Build & run
<exact commands from a fresh clone>

## Design
<components, data structures, a diagram for anything non-trivial; links to ADRs>

## Test plan
<oracle; normal / edge / invalid / failure cases; how to run the tests>

## Results
<benchmarks or conformance numbers, with the machine they ran on>

## Lessons learned
<estimate vs actual; the hardest bug and how you found it; what you'd do next>
```

**ADR/NNNN-title.md**

```markdown
# NNNN. <decision in a few words>
Date: YYYY-MM-DD · Status: accepted
## Context      <the forces: constraints, requirements, what hurts>
## Decision     <what we do>
## Alternatives <what else was considered, and why not>
## Consequences <what gets easier, what gets harder, what to watch>
```

**MILESTONES.md**

```markdown
- [ ] M0 skeleton: <...>                verify: <command or check>
- [ ] M1 <...>                          verify: <...>
...
- [ ] Finish: README + lessons + estimate vs actual
```

### 14.3 Main-sequence playbooks (#1–#19)

Each playbook: **Prereqs**, the **oracle**, **milestones** (each with how to
verify it), **pitfalls**, and **stretch** goals. Language-specific versions
live in the guide books (see each book's project catalog). These are the C
originals.

---

#### #1 conv — number base converter · Stage 1 · 1–2 sessions

- **Prereqs:** Beej chapters 2–4. **Oracle:** `printf '%x %o\n' N N`, Python `bin()/hex()/oct()/int(s, base)`.
- **Milestones:**
  - M0 Fill in `src/c/conv/README.md` Spec + Test plan; write the estimate. *Verify:* README has no `<!-- -->` placeholders left in those sections.
  - M1 Read one unsigned integer with `scanf` and echo it; reject non-numbers and re-prompt (clear the bad input line). *Verify:* typing `abc`, `12abc`, empty line, and Ctrl-D never loops forever or crashes.
  - M2 Decimal → binary with your own loop (repeated division or bit tests). *Verify:* 0, 1, 255, 256, `UINT_MAX` against Python's `bin()`.
  - M3 Decimal → octal and hex, sharing one `to_base(n, base, buf)` function. *Verify:* same numbers against `printf`.
  - M4 Menu loop: choose conversion or quit. *Verify:* a scripted session `./conv < tests/session1.txt | diff - tests/expected1.txt`.
  - M5 Reverse direction: parse binary/octal/hex strings yourself (no `strtol`), detect invalid digits and overflow. *Verify:* `ff`, `FF`, `0x` prefix decision documented, `1g`, a 40-digit binary string → overflow message.
  - M6 Finish: strict flags + sanitizers clean, README lessons, estimate vs actual.
- **Pitfalls:** `scanf` leaving the bad token in the buffer (infinite loop); signed/unsigned mixing; buffer for 64 binary digits needs 65 bytes.
- **Stretch:** any base 2–36; two's-complement views of negative numbers at 8/16/32 bits.

---

#### #2 hexview ⭐ — hex dump tool · Stage 1 · ~1 week

- **Prereqs:** Beej chapters 5–9 (pointers, arrays, strings, structs, file I/O), plus the `argc/argv` part of chapter 18 read early. **Oracle:** `xxd`.
- **Milestones:**
  - M0 Spec + estimate; copy the hexview spec from §4 into the README.
  - M1 Open the file named in `argv[1]`, read it in fixed 16-byte chunks with `fread`, print the byte count at the end. *Verify:* matches `wc -c` on several files.
  - M2 Print each chunk as hex pairs. *Verify:* visually against `xxd`.
  - M3 Offset column (`%08x: `) and `xxd`'s grouping (pairs separated by spaces). *Verify:* `diff <(xxd f) <(./hexview f)` on a text file. Aim for zero diff lines from here on.
  - M4 ASCII column: printable bytes as-is, others as `.`; pad the final short line so the ASCII column aligns. *Verify:* diff clean on files of 15, 16, 17 bytes.
  - M5 Errors: no argument (usage, exit 2), missing file, a directory, an unreadable file (`chmod 000`), each with a message on stderr (`perror`/`strerror`) and exit 1. *Verify:* `echo $?` for each case.
  - M6 `tests/run.sh` that generates the edge files (empty, 1 byte, 15/16/17, 1 MB from `/dev/urandom`) and diffs against xxd. *Verify:* the script prints PASS for all.
  - M7 Strict build with sanitizers; fix everything they find. Finish the README.
- **Pitfalls:** `char` vs `unsigned char` (negative bytes print as `ffffff80`); using `feof` as a loop condition; reading the whole file into memory instead of chunks.
- **Stretch:** `-c cols`, `-s offset`, `-l len`, `-g group` with xxd's semantics; `-r` reverse; color.

---

#### #3 wc — word count clone · Stage 1 · a few days

- **Prereqs:** hexview done. **Oracle:** GNU `wc` and the codingchallenges wc test file.
- **Milestones:**
  - M0 Spec; download the test file; estimate.
  - M1 `-c` (bytes) from a file, by chunked reads. *Verify:* `wc -c`.
  - M2 `-l` lines (count `\n`, not "lines"). *Verify:* a file with no trailing newline.
  - M3 `-w` words: transitions from whitespace to non-whitespace, using `isspace` on `unsigned char`. *Verify:* multiple spaces, tabs, leading/trailing space.
  - M4 Default output (`-lwc`) and wc's column formatting; read stdin when no file. *Verify:* `cat f | ./wc` vs `cat f | wc`.
  - M5 Multiple files with a `total` line; a missing file mid-list reports and continues, exit status 1. *Verify:* against GNU behaviour.
  - M6 `-m` characters in UTF-8 (count bytes that aren't `10xxxxxx` continuation bytes), across chunk boundaries. *Verify:* a file of emoji; `LC_ALL=en_US.UTF-8 wc -m`.
  - M7 Finish; benchmark against `wc` on a 1 GB file and record it.
- **Pitfalls:** a word or UTF-8 character split across two read chunks; locale differences in `wc -m`.

---

#### #4 Game of Life · Stage 2 fun · a weekend

- **Oracle:** known patterns (blinker period 2, glider period 4 moving diagonally, block still life).
- **Milestones:** M1 fixed grid, print one generation · M2 `step()` into a second buffer (never update in place) · M3 torus wrap · M4 animation with `\x1b[H` and `usleep` · M5 load `.cells` files · M6 tests for blinker/glider/block after N steps.
- **Pitfalls:** updating in place; negative modulo in C (`(x - 1) % W` with `x = 0`).
- **Stretch:** raylib window with mouse editing; HashLife reading as a later rabbit hole.

---

#### #5 dslab — data-structures lab · Stage 2 · 2–3 weeks (don't rush)

- **Prereqs:** Beej chapters 11–12 (pointer arithmetic, manual memory), 17 (multifile projects), 20 (structs II), 23 (pointers III).
- **Oracle:** your own randomized "mirror" tests against a dumb-but-obviously-correct implementation (e.g. a linear-search array).
- **Milestones:**
  - M0 Project layout: `include/`, `src/`, `tests/`, Makefile building a static library `libds.a` + test binaries; one `tests/run.sh`.
  - M1 **Dynamic array** (`init/push/pop/get/set/insert/remove/free`), growth ×2, handles `realloc` failure. *Verify:* unit tests + 10⁵ random ops mirrored; ASan clean.
  - M2 **Singly linked list** (push/pop front, find, remove, reverse in place). *Verify:* tests incl. empty and one-element lists.
  - M3 **Stack and queue** built on M1/M2 (queue as a ring buffer too). *Verify:* tests; ring buffer wraparound case.
  - M4 **Hash table** with string keys: FNV-1a hash, open addressing (linear probing) with tombstones, resize at load 0.75. *Verify:* 10⁵ random insert/get/delete mirrored against the linear-search reference.
  - M5 Generic versions via `void *` + element size **or** macros; write an ADR on which and why.
  - M6 Benchmarks: hash table vs linear search at n = 10, 100, 10⁴, 10⁶. Results table in the README.
- **Pitfalls:** forgetting tombstones (deletes break probe chains); resizing while iterating; off-by-one in ring-buffer full/empty.
- **Why it matters:** clox (#12) is built on exactly these structures.

---

#### #6 cut, sort, uniq, tr · Stage 2 · ~1 week each

- **Oracle:** GNU coreutils; codingchallenges specs and tests for each.
- **Shared first milestone:** `common/` with a line reader that handles arbitrarily long lines (`getline`), an argument parser, and an error helper. Reused by all four.
- **cut:** M1 `-f` with tab delimiter · M2 `-d` · M3 field lists and ranges `1,3-5,7-` · M4 `-c` byte/char positions · *verify* each against GNU on the challenge's sample CSV.
- **sort:** M1 read all lines, `qsort` with `strcmp` · M2 `-r`, `-n`, `-u` · M3 `-k` keys and `-t` · M4 stable sort guarantee · M5 external merge sort for input bigger than a memory limit (sort chunks to temp files, k-way merge with a heap) · *verify* with `LC_ALL=C sort` (state why in the README).
- **uniq:** M1 adjacent duplicates · M2 `-c`, `-d`, `-u` · M3 `-i` · *verify* on sorted and unsorted input.
- **tr:** M1 one-to-one sets · M2 ranges `a-z` · M3 `-d`, `-s` · M4 classes `[:alpha:]` · *verify* byte-for-byte on binary input too.
- **Pitfalls:** locale-dependent ordering; the last line without a newline; huge lines.

---

#### #7 Huffman compressor · Stage 2 · 2–3 weeks

- **Oracle:** round-trip identity (`cmp original decompressed`), plus ratios compared with `gzip -9`.
- **Milestones:**
  - M1 Frequency count of a file's bytes; print a table. *Verify:* totals equal file size.
  - M2 Build the tree with a min-heap of nodes (your dslab or a new heap). *Verify:* print code lengths; check the Kraft sum is exactly 1.
  - M3 Generate codes; encode to a *text* string of `0`/`1` for debugging. *Verify:* decode the text string back.
  - M4 Bit writer and bit reader modules with unit tests (write 1–64 bits, flush padding). *Verify:* random bit-sequence round trip.
  - M5 File format: magic, version, original size, code-length table (canonical Huffman), payload. Document it byte by byte in the README.
  - M6 `compress`/`decompress` commands. *Verify:* round trip for empty file, 1 byte, single repeated byte (one-symbol tree: special case!), random binary, a large text corpus.
  - M7 Corrupted-input handling: truncated file, bad magic, invalid table → an error message, never a crash. Fuzz the decompressor (AFL++ or a simple random-mutation script).
  - M8 Results table: ratio and speed vs gzip on several file types.
- **Pitfalls:** the one-symbol file; trailing padding bits decoded as symbols (that's why you store the original size); endianness of the header.

---

#### #8 dupefind · Stage 2 fun · a few days

- **Milestones:** M1 recursive walk with `opendir/readdir/stat` (skip symlinks at first) · M2 group by size · M3 hash the first 4 KB of same-size files · M4 full hash (FNV-1a 64 or CRC32) · M5 byte-compare to confirm · M6 report groups and wasted bytes · *verify* with a script that plants known duplicates in a temp tree.
- **Pitfalls:** permission-denied directories; symlink loops; files changing during the walk.

---

#### #9 Brainfuck interpreter · Pre-Stage 3 · one evening

- **Oracle:** hello world, `bench.b`, `mandelbrot.b`, codingchallenges tests.
- **Milestones:** M1 tape + naive interpreter scanning for brackets · M2 precompute a jump table with a stack (and report unmatched brackets with positions) · M3 compile to an op array with run-length counts · M4 time `mandelbrot.b` before/after each optimization.
- **Stretch:** clear-loop and multiply-loop ops; emit C; the BF JIT (§12.3).

---

#### #10 JSON parser · Pre-Stage 3 · 1–2 weeks

- **Oracle:** codingchallenges JSON steps; JSONTestSuite (`y_`, `n_`, `i_` files).
- **Milestones:**
  - M1 Tokenizer: punctuation, strings (no escapes yet), numbers, `true/false/null`, with line:col on every token. *Verify:* token dump of sample files.
  - M2 Recursive-descent parser building a tagged-union value tree (`enum` tag + `union`). *Verify:* step 1–2 tests.
  - M3 Full string escapes including `\uXXXX` and surrogate pairs → UTF-8. *Verify:* JSONTestSuite string cases.
  - M4 Number grammar exactly per RFC 8259 (no leading zeros, no `+`, exponent rules). *Verify:* number cases.
  - M5 Error messages `line:col: expected ',' or '}'`; nesting-depth limit. *Verify:* every `n_` file rejected, no crash.
  - M6 Pretty-printer; property test `parse(print(v)) == v`.
  - M7 Free the whole tree correctly (ASan leak check); then read cJSON and write the comparison.
- **Pitfalls:** recursion depth on `[[[[...]]]]` inputs; trailing garbage after the top-level value; `strtod` locale issues.

---

#### #11 CHIP-8 emulator ⭐ · Stage 2.5 · 2–6 weeks · own repo

- **Prereqs:** Phases 1–2, raylib basics from one small game. **Oracle:** Cowgod's technical reference + Timendus `chip8-test-suite` ROMs (`1-chip8-logo`, `2-ibm-logo`, `3-corax+`, `4-flags`, `5-quirks`, `6-keypad`).
- **Milestones:**
  - M0 Read the full spec once with a highlighter; write the machine state as a struct in the README before any code (memory 4 KB, V0–VF, I, PC, SP + stack of 16, delay/sound timers, 64×32 display, 16 keys). ADR: how you'll handle "quirks".
  - M1 Load a ROM at 0x200, the font at 0x50; a `step()` that fetches a 16-bit opcode and prints it (a disassembler loop). *Verify:* the IBM logo ROM disassembles to the known listing.
  - M2 The six opcodes the IBM logo needs (00E0, 1NNN, 6XNN, 7XNN, ANNN, DXYN). Render the framebuffer to the terminal with `#`/space. *Verify:* `2-ibm-logo` shows the logo in your terminal.
  - M3 All arithmetic/logic opcodes (8XY0–8XYE) with correct VF ordering. *Verify:* `3-corax+` and `4-flags` all green.
  - M4 Remaining opcodes: subroutines, skips, BCD (FX33), FX55/FX65, random (CXNN), timers. *Verify:* corax+ fully passes.
  - M5 raylib frontend: window with scaled pixels, keypad mapping (1234/QWER/ASDF/ZXCV), 60 Hz timers decoupled from the CPU rate (~500–700 instructions/s configurable). *Verify:* `6-keypad` test, then Pong and Breakout playable.
  - M6 Sound: a beep while the sound timer > 0. Quirks toggles (shift, load/store, jump, clipping, vblank). *Verify:* `5-quirks` matches your chosen platform.
  - M7 Debug features: pause, single-step, register/stack/memory view (terminal or overlay).
  - M8 Finish: README with GIF, architecture diagram (CPU core library ↔ frontend), quirks table, lessons. First writeup.
- **Pitfalls:** VF set *after* the result (and when VF is also the destination register); DXYN wrapping vs clipping; timers ticking at instruction rate instead of 60 Hz; big-endian opcode fetch.
- **Stretch:** SUPER-CHIP/XO-CHIP; save states and rewind; your own CHIP-8 assembler and a game written in it; the handheld (§12.6).

---

#### #12 clox · Stage 3 · 1–3 months · own repo

- **Prereqs:** dslab done and solid. **Oracle:** the book's own test suite (`craftinginterpreters` repo, `test/` + the Dart test runner, or port the runner to Python).
- **Milestones** (the book's Part 2 chapters, grouped into verifiable chunks):
  - M0 Read Part 1 (jlox) for concepts: scanning, parsing, ASTs, resolver. No need to type the Java.
  - M1 Chunks, VM, scanner (chapters 14–16). *Verify:* disassembler output matches the book's.
  - M2 Compiler: expressions with Pratt parsing, values, strings, hash tables (17–20). *Verify:* the `expressions`/`string` tests pass.
  - M3 Globals, locals, jumps, calls and functions (21–24). *Verify:* test directories for those features pass.
  - M4 Closures and upvalues (25): the hardest chapter. *Verify:* closure tests; draw the open-upvalue list on paper.
  - M5 Garbage collection (26) with `DEBUG_STRESS_GC` on for all tests. *Verify:* the full suite passes under stress GC and ASan.
  - M6 Classes, methods, inheritance, superinstructions/optimizations (27–30). *Verify:* the full suite; benchmark scripts timed.
  - M7 **Your own feature**: spec it in the README (grammar + semantics), write the tests first, implement. Ideas: `switch`, `continue`, lists with indexing, string interpolation, `const`, a native `clock()`-style module system.
  - M8 Finish: architecture diagram, benchmark table vs Python on `fib(30)`, lessons.
- **Pitfalls:** GC bugs that only appear under stress mode (always test with it on); forgetting to mark compiler roots; copying code without understanding it, which is why rule #6 matters here more than anywhere.

---

#### #13 Particle sim / reaction-diffusion · Stage 3 fun · weekend per iteration

- **Iteration 1:** particles with gravity and bounce in raylib (position/velocity arrays). **Iteration 2:** Gray-Scott reaction-diffusion on a double-buffered grid; presets for spots, stripes, mitosis. **Iteration 3:** Particle Life (species × species attraction matrix). **Iteration 4:** spatial hashing so 10⁴ particles stay at 60 fps; frame-time graph in the README.

---

#### #14a Game Boy emulator · Stage 4 · 3–6+ months · own repo

- **Oracle:** Pan Docs; Blargg `cpu_instrs`, `instr_timing`, `mem_timing`; `dmg-acid2`; mooneye-test-suite.
- **Milestones:**
  - M0 Read Pan Docs' memory map and CPU sections; design the module boundaries (CPU, MMU/bus, PPU, timer, joypad, cartridge/MBC, APU) as an ADR.
  - M1 CPU: all 245 base + 256 CB opcodes with flags, driven from a table. Skip the boot ROM by setting the documented post-boot register values. Serial output (0xFF01/0xFF02) printed to the terminal. *Verify:* Blargg `cpu_instrs` prints "Passed" for all 11 sub-tests (run them one at a time first).
  - M2 Timer (DIV/TIMA/TMA/TAC) and interrupts (IE/IF, IME, HALT). *Verify:* `instr_timing`, the interrupt sub-test of cpu_instrs.
  - M3 PPU in a minimal form: modes 0–3 with correct LY timing, background tiles, a frame to a raylib window. *Verify:* the Tetris title screen appears.
  - M4 Sprites (OAM, 10-per-line limit, priority), window layer, STAT interrupts. *Verify:* `dmg-acid2` matches the reference image.
  - M5 Joypad; MBC1 (then MBC3/MBC5) cartridges with battery saves. *Verify:* Tetris, Dr. Mario, Pokémon Red boot and play.
  - M6 APU (four channels) through an audio callback with a ring buffer.
  - M7 Debugger (step, breakpoints, VRAM tile viewer). Finish: README with screenshots, a test-ROM pass table, lessons.
- **Pitfalls:** the half-carry flag; HALT bug; PPU timing hacks that pass one game and break another (test ROMs keep you honest).

#### #14b Ray tracer → rasterizer · Stage 4 · ~1 month per book

- Follow *Ray Tracing in One Weekend* section by section; commit an image per section (the README gallery is the proof). C++ book chapters 15, 19 and 28 give the vector/matrix types and the CMake project structure.
- Then *The Next Week*: M1 motion blur · M2 BVH (measure the speedup on the final scene: record it) · M3 textures and Perlin noise · M4 lights · M5 instances and volumes.
- Then the **software rasterizer**: M1 lines (Bresenham) · M2 filled triangles with barycentrics · M3 z-buffer · M4 OBJ loading and a camera matrix · M5 perspective-correct texturing · M6 simple lighting. *Verify:* the same scene rendered by your ray tracer and rasterizer side by side.
- Learn linear algebra just in time (§8): vectors and dot/cross for RTIOW, matrices for the rasterizer.

---

#### #15 Zig port · Stage 4.5 · 2–4 weeks

Follow `guides/zig-guide/book/` chapters 27–29 and 33: hexview-zig (chapter 27), packaged with `build.zig` (chapter 28), the file-by-file port bridge with your C sources compiled into the Zig build (chapter 29), and release-ready (chapter 33). *Verify:* byte-identical output to the C version on the same `tests/run.sh`.

---

#### #16 Redis-lite · Stage 5 · ~1 month

- **Oracle:** `redis-cli` and `redis-benchmark` against your server; the real Redis for behaviour questions.
- **Milestones:**
  - M1 TCP server accepting one client; echo lines. *Verify:* `nc localhost 6379`.
  - M2 RESP parser as a pure function `parse(buffer) → (value, consumed) | incomplete | error`, unit-tested at **every split point** of sample messages.
  - M3 `PING`, `ECHO`, `SET`, `GET`, `DEL`, `EXISTS` on a hash table. *Verify:* `redis-cli` commands work.
  - M4 Many clients: epoll event loop (C) or thread-per-connection (Rust book chapter 27). *Verify:* 50 concurrent `redis-cli` loops.
  - M5 Expiry: `EX/PX`, `EXPIRE`, `TTL`; lazy expiry on access + periodic sampling. *Verify:* keys disappear on time under load.
  - M6 `INCR/DECR`, lists (`LPUSH/RPUSH/LRANGE`).
  - M7 Persistence: append-only file replayed on startup. *Verify:* kill and restart, data survives.
  - M8 `redis-benchmark -t set,get -n 100000 -c 50` results vs real Redis in the README.

#### #17 Bitcask · Stage 5 · ~1 month

- **Oracle:** the Bitcask paper; your own crash harness.
- **Milestones:** M1 read the paper, design the record format (CRC, timestamp, key/value lengths) in an ADR · M2 append-only writes + in-memory keydir, `get/put` · M3 tombstone deletes · M4 startup recovery by scanning segments · M5 torn-write detection by CRC (truncate the tail) · M6 segment rotation · M7 compaction (merge) while reads continue · M8 hint files for fast startup · M9 **crash harness**: a writer process acknowledges each write after `fsync`; a supervisor `kill -9`s it at random times; after restart, every acknowledged write must be present. Run 1,000 cycles · M10 benchmarks and README.

#### #18 NATS-lite · Stage 5 · 1–2 months

- **Oracle:** the NATS client protocol docs; the official `nats` CLI or `telnet` against your server.
- **Milestones:** M1 `INFO` on connect, `CONNECT`, `PING/PONG` · M2 `SUB/UNSUB/PUB` and `MSG` delivery for exact subjects · M3 wildcard matching with `*` and `>` via a subject trie, unit-tested · M4 queue groups (one subscriber per group gets each message) · M5 per-client bounded outbound buffers; slow consumers get disconnected (backpressure: write an ADR) · M6 load test: N publishers × M subscribers, messages/s and latency percentiles in the README · M7 (stretch) clustering between two servers.

#### #19 Text editor · Stage 5 · ~1 month

- **Milestones:** M1 raw mode entered and **always restored** (atexit / signal handlers) · M2 read keys including escape sequences (arrows, Home/End, PageUp/Down) · M3 draw rows with an append buffer, cursor movement, scrolling · M4 open a file, status bar · M5 insert/delete chars and lines with a gap buffer or piece table (ADR) · M6 save, dirty flag, quit confirmation · M7 search · M8 syntax highlighting for C · M9 *then* read antirez's kilo and list three differences.

---

### 14.4 Woz Path playbooks (W1–W12)

Low-voltage DC only (5 V/3.3 V, current-limited supply). Photograph every
stage; the photos become the README.

| Step | Milestones (verify each with a meter, LEDs, or a scope/logic analyzer) |
|---|---|
| **W1** Logic from scratch | 1. LED + resistor; Ohm's law checked with the multimeter · 2. transistor as a switch (base resistor sizing) · 3. NOT, NAND, NOR from discrete transistors; truth tables verified · 4. XOR from four NANDs · 5. half adder → full adder → 4-bit ripple-carry adder with DIP-switch inputs and LED outputs · 6. measure propagation delay with a scope (or Pico-based capture) and explain it |
| **W2** Clock + counter + decoder | 1. 555 astable with a pot for speed; monostable single-step button with debouncing · 2. 74HC161 4-bit counter on LEDs · 3. derive a 7-segment decoder's logic by Karnaugh maps by hand, build it with 74HC gates · 4. count to 9 and roll over, then 0–F · 5. **chip-count golf**: redo the decoder with fewer chips; record the counts |
| **W3** Breadboard 8-bit CPU | modules in order, each tested alone before connecting to the bus: 1. clock (astable/monostable/halt) · 2. A and B registers (74HC173 + 74HC245) · 3. ALU (add/subtract with 74HC283, flags) · 4. RAM + memory address register with manual programming switches · 5. program counter · 6. output register with a 7-seg multiplexed display · 7. instruction register + microcoded control logic in EEPROM(s) · 8. programs: add two numbers, count, multiply by repeated addition, Fibonacci. Ben Eater's videos are the reference; design your own microcode table |
| **W4** EEPROM programmer | 1. Pico/Arduino drives address lines through 74HC595 shift registers · 2. read an EEPROM and hexdump it over serial · 3. write with the correct timing; verify by reading back · 4. host CLI (C/Zig/Rust) that sends a binary file and verifies the checksum · 5. generate W3's microcode from a script instead of by hand |
| **W5** 6502 SBC | 1. W65C02 with data bus hard-wired to NOP (0xEA) and a slow clock: watch the address bus count on LEDs/logic analyzer · 2. add 28C256 EEPROM at 0x8000–0xFFFF with the reset vector at 0xFFFC · 3. 65C22 VIA at 0x6000 blinking LEDs from your assembled program (vasm or ca65) · 4. 62256 SRAM at 0x0000–0x3FFF with address decoding from as few gates as possible; stack and subroutines work · 5. 1 MHz crystal oscillator · 6. character LCD or a serial port (65C51 ACIA or bit-banged via the VIA) · 7. an interrupt-driven input (button or serial receive) |
| **W6** Monitor ROM | 1. serial echo · 2. examine memory `XXXX` and ranges `XXXX.YYYY` · 3. deposit `XXXX: AA BB CC` · 4. run `XXXXR` · 5. load programs by pasting hex over serial · 6. stretch goal: under 256 bytes (Woz's monitor was 256 bytes) |
| **W7** Tiny BASIC | 1. line editor storing numbered lines in RAM · 2. `PRINT` of strings and integer expressions (16-bit arithmetic routines: add, sub, mul, div in assembly) · 3. variables A–Z · 4. `IF/THEN`, `GOTO`, `GOSUB/RETURN` · 5. `INPUT`, `LIST`, `RUN`, `NEW` · 6. run a number-guessing game typed in by hand. Write the interpreter design on paper first; this is your clox knowledge at 8 bits |
| **W8** Video out | 1. VGA timing from a Pico PIO (or counters + logic): a stable test pattern on a monitor · 2. a framebuffer in RAM · 3. text mode with a font ROM · 4. connect it to the 6502 SBC as a memory-mapped device · 5. your monitor prints to the screen |
| **W9** Apple II–class emulator | 1. 6502 core passing Klaus Dormann's 6502 functional test · 2. cycle counts per instruction verified · 3. Apple II memory map, keyboard at 0xC000/0xC010, speaker at 0xC030 · 4. text-mode display with the interleaved row addressing · 5. lo-res and hi-res graphics · 6. boot a real ROM image you're legally able to use, or your own monitor from W6 |
| **W10** Chip-count golf + PCB | 1. redesign your SBC (or a pure-logic game like Pong) with the minimum IC count; justify each chip in an ADR · 2. schematic in KiCad, ERC clean · 3. PCB layout (decoupling capacitors next to every IC, ground plane), DRC clean · 4. order from a fab · 5. solder, bring up step by step (power first, then clock, then CPU) · 6. errata list for a rev B |
| **W11** RISC-V on FPGA | 1. single-cycle RV32I in Verilog/SystemVerilog simulated with Verilator or Icarus · 2. your own testbench per instruction · 3. `riscv-tests` rv32ui suite passing in simulation · 4. synthesize for a cheap FPGA (Tang Nano 9K, iCEBreaker); UART output · 5. run a C program compiled with `riscv32` GCC/Clang (or `zig build -Dtarget=riscv32-freestanding`) · 6. pipeline it (5-stage) and measure CPI |
| **W12** Full stack on your CPU | 1. boot code + UART driver · 2. a tiny kernel (Zig or Rust): timer interrupt, a scheduler, a shell · 3. your BASIC (W7 ported to RISC-V) or your Lox running on it · 4. a writeup: "every layer of this machine is mine" |

### 14.5 Playbooks for the big hardware and signal projects

Full phased specs for many of the Gap Drawer and Weird Shelf projects (regex
engine, malloc, Forth, custom ISA trio, WASM interpreter, green threads,
storage engine, kernel, Game Boy, all 25 Weird Shelf builds) are already
written in **`guides/zig-guide/projects.html`** (Tiers 1–3). They're written
for Zig, but the phases are language-neutral. Below are playbooks for the
§12.6/§12.7 projects that don't have one yet.

**Pico PIO logic analyzer (§12.6)**
1. Pico firmware: a PIO program sampling 8 GPIO pins at a fixed rate into a DMA ring buffer. *Verify:* capture a known square wave from a second Pico or the 555.
2. Trigger on a pin edge; pre-trigger buffer. 3. Implement the SUMP protocol over USB serial. *Verify:* PulseView connects and shows your capture.
4. Host app: your own protocol decoders (UART, then I²C, then SPI) on captured data. *Verify:* decode traffic from a known sensor.
5. Push the sample rate up and measure where it breaks. README with screenshots.

**SDR ADS-B decoder (§12.6)**
1. Capture IQ samples at 2 MS/s at 1090 MHz with `rtl_sdr` to a file; compute magnitude.
2. Detect the 8 µs Mode S preamble; slice 112 bits by pulse-position.
3. CRC-24 check; keep only valid frames. *Verify:* hex frames match dump1090's output on the same recording.
4. Decode ICAO address, callsign (type codes 1–4), altitude, and CPR-encoded position (even/odd frame pairing).
5. Live mode from the dongle; plot aircraft on a map (terminal or HTML). README with a screenshot.

**Bare-metal RTOS on Cortex-M (§12.6)**
1. Bare-metal blinky with your own vector table and linker script; SysTick interrupt toggling an LED.
2. Task control blocks and per-task stacks; hand-craft an initial stack frame.
3. Context switch in PendSV (assembly), triggered from SysTick: round-robin between two blinking tasks. *Verify:* both LEDs blink at independent rates.
4. Priorities, `sleep(ms)`, idle task with WFI. 5. Mutexes with priority inheritance; message queues. 6. A test suite running on the board; measure context-switch time with a GPIO toggle and a logic analyzer (yours!).

**Raft KV + deterministic simulation testing (§12.7)**
1. Single-node KV with a log, behind a `Network` and `Disk` interface (essential for step 4).
2. Leader election (terms, votes, randomized timeouts). 3. Log replication, commit index, apply to the KV.
4. A **simulator**: all nodes in one process, a seeded RNG driving message delivery order, drops, duplicates, partitions, crashes and disk failures; time is simulated.
5. A linearizability checker over the client history (or Porcupine-style). *Verify:* 10,000 seeds pass; any failing seed replays exactly.
6. Snapshots and log compaction; membership changes as a stretch. README: the bug your simulator found that normal tests didn't.

**Self-hosting C compiler (§12.7)**
1. Compile `int main() { return 42; }` to x86-64 assembly; assemble with `as`, check the exit code.
2. Arithmetic expressions with precedence → local variables → `if/while/for` → functions and calls (System V ABI) → pointers and arrays → structs → strings and globals → the preprocessor subset your own source needs.
3. A test script of hundreds of tiny C programs with expected exit codes/outputs (chibicc's commit history is a good guide to the order: read it *after* attempting each step).
4. **Self-host:** compile the compiler with itself (stage 2), and stage 2 with itself (stage 3); stage 2 and 3 binaries must be identical.

**Container runtime (§12.7)**
1. `run <rootfs> <cmd>`: `clone` with new PID/UTS/mount namespaces; set the hostname. *Verify:* `ps` inside shows PID 1.
2. `pivot_root` into an Alpine minirootfs; mount `/proc`. 3. Network namespace with a veth pair and NAT. 4. cgroups v2: memory and CPU limits. *Verify:* a memory hog gets OOM-killed inside the limit.
5. User namespaces (rootless); seccomp filter for dangerous syscalls. 6. Overlayfs for copy-on-write layers. README comparing with `runc` and the OCI spec.

### 14.6 How to break down a project nobody has written a playbook for

For anything in §12.3–12.7 or your own ideas:

1. **Find the oracle first.** A reference tool, a spec with test vectors, a
   paper with figures to reproduce, a physical measurement. No oracle? Make
   one: a tiny brute-force version you trust.
2. **Find the smallest end-to-end slice** that touches every layer once
   (input → core → output). That's M1, even if it only handles one case.
3. **List the dimensions of growth** (more input formats, more features,
   more performance, more robustness) and order milestones so each adds
   exactly one new thing (the §4 ladder rule, applied inside a project).
4. **Put the risky unknown early.** If you don't know whether the PIO can
   sample fast enough, or whether your GC design works, prove it in
   milestone 2, not milestone 9.
5. **Write each milestone's verification before starting it.**
6. **Timebox exploration:** a research spike is one session and ends with a
   written note, not code you keep.
7. **Plan the showcase:** decide now what the headline number, image or demo
   will be (§12.8). It tells you what to measure along the way.

---

## 15. Computer-Science Foundations

The projects teach engineering: how to build, debug and finish things. This
section covers the theory underneath them. It's the difference between
knowing *that* a hash table is fast and knowing *why*, when it isn't, and
what to use instead. Strong systems programmers have both. You don't need a
degree's worth up front; you need each piece of theory just before the
project that uses it, studied actively. §11 schedules it phase by phase;
this section is the reference.

### 15.1 How to study theory (so it sticks)

1. **One book at a time**, in the daily reading slot (§11.2). Finish it or
   consciously drop it; never three half-read books.
2. **Read with a pencil.** After each chapter, write a five-line summary in
   `NOTES.md` in your own words, and one question you still have.
3. **Do some exercises from every chapter.** Not all of them: two or three
   that make you compute, prove or implement something. Reading without
   exercises feels like learning and mostly isn't.
4. **Build a tiny artifact** when a chapter describes a mechanism: a cache
   simulator after the memory-hierarchy chapter, a page-table walk in C
   after the paging chapter, a heap after the priority-queue chapter. These
   go in the playground as tries.
5. **Explain it to someone** (or write it up). If you can't explain why
   virtual memory needs a TLB in two minutes, re-read that part.
6. **Optional:** put key facts into a spaced-repetition deck (Anki), 10
   minutes a day. Numbers worth remembering (cache latencies, page sizes,
   syscall costs) stick well this way.

### 15.2 The areas, the books, and the free courses

| Area | Primary book | Free course / alternative | Used by |
|---|---|---|---|
| **Computer systems** | *Computer Systems: A Programmer's Perspective* (Bryant & O'Hallaron) | CMU 15-213 lectures and labs (bomb lab, attack lab, malloc lab) | everything; especially hexview, dslab, CHIP-8, the microbench |
| **From gates to compiler** | *The Elements of Computing Systems* (Nisan & Schocken) | **Nand2Tetris** parts 1 and 2 (free, 12 projects) | the Woz Path W1–W3, CHIP-8, custom ISA trio |
| **Computer architecture** | *Computer Organization and Design, RISC-V Edition* (Patterson & Hennessy) | Onur Mutlu's computer architecture lectures (ETH Zürich, on YouTube) | Game Boy, W11 RISC-V on FPGA, performance work |
| **Operating systems** | *Operating Systems: Three Easy Pieces* (Arpaci-Dusseau, free online) | MIT 6.1810 (xv6 labs) | clox's GC, allocator, thread pool, kernel projects, container runtime |
| **Algorithms and data structures** | *The Algorithm Design Manual* (Skiena) | MIT 6.006 lectures; *CLRS* as the reference when you need a proof | dslab, Huffman, minisearch, A*, every later project |
| **Discrete mathematics** | *Mathematics for Computer Science* (Lehman, Leighton & Meyer, free) | MIT 6.1200 (6.042) lectures | proofs, graphs and counting behind algorithms and compilers |
| **Compilers and interpreters** | *Crafting Interpreters* (Nystrom) | then *Writing a C Compiler* (Sandler) | clox, exprlang, self-hosting compiler, JIT |
| **Networking** | *Computer Networking: A Top-Down Approach* (Kurose & Ross) | Stanford CS144 labs (you build TCP); *Beej's Guide to Network Programming* for the sockets API | Redis-lite, NATS-lite, TCP/IP stack, DNS resolver |
| **Databases** | *Designing Data-Intensive Applications* (Kleppmann) | CMU 15-445 lectures and the BusTub project | Bitcask, LSM tree, git-on-zdb |
| **Distributed systems** | DDIA part II, then the Raft paper ("In Search of an Understandable Consensus Algorithm") | MIT 6.5840 lectures and Raft labs | Raft KV, deterministic simulation testing, NATS-lite |
| **Concurrency** | *Rust Atomics and Locks* (Bos, free online) | *The Art of Multiprocessor Programming* (Herlihy & Shavit) as the deep reference | thread pool, parallel grep, order-book engine |
| **Linear algebra and geometry** | 3Blue1Brown "Essence of Linear Algebra" (videos) | *Immersive Linear Algebra* (free, interactive); *Ray Tracing in One Weekend* | ray tracer, rasterizer, physics, procedural planet |
| **Signals** | *Understanding Digital Signal Processing* (Lyons) | 3Blue1Brown on Fourier series | FFT analyzer, SDR projects, synth firmware |

A widely used reference for this whole list is **teachyourselfcs.com**, which
argues for nine core subjects with one book and one course each. The table
above follows the same idea, picking books that fit this roadmap's projects.

### 15.3 What to study when (summary of §11)

| Phase | Foundations |
|---|---|
| 1 | CS:APP ch. 1–2: data representation, integers, floating point |
| 2 | CS:APP ch. 3 and 6: machine-level code, memory hierarchy · Skiena ch. 1–4: analysis, data structures, sorting |
| 3 | Nand2Tetris projects 1–5 (gates to CPU), alongside W3 and CHIP-8 · CS:APP ch. 7: linking |
| 4 | OSTEP part I (virtualization: processes, scheduling, paging) alongside clox's GC · Nand2Tetris 6–8 (assembler, VM) as a stretch |
| 5 | OSTEP parts II–III (concurrency, persistence) |
| 6 | Patterson & Hennessy ch. 4–5 (pipelining, caches) for the Game Boy branch, **or** Essence of Linear Algebra + Immersive Linear Algebra for the graphics branch · Skiena graph chapters |
| 7 | Kurose & Ross ch. 1–3 and Beej's network guide · CMU 15-445 storage and indexing lectures |
| 8 | Raft paper + MIT 6.5840 lectures · *Writing a C Compiler* (if you choose the compiler project) · *Mathematics for Computer Science* as needed |
| 9 | MIT 6.1810 xv6 labs · Patterson & Hennessy for W11 |

### 15.4 Self-checks: can you answer these without notes?

Use these as each phase's theory exit check. If you can't, revisit the
chapter before moving on.

- **Phase 1–2:** Why does `0.1 + 0.2 != 0.3`? What does `-1` look like as a
  32-bit unsigned value, and why? Why is iterating a 2D array row-by-row
  faster than column-by-column? What is the amortized cost of `push` on a
  doubling array, and why?
- **Phase 3–4:** What happens, step by step, between `./prog` and the first
  line of `main`? What does a page table do, and what is a TLB miss? How does
  a mark-and-sweep collector find live objects?
- **Phase 5–6:** What is a data race, and why is it undefined behaviour and
  not just a wrong number? What does a pipeline stall cost, and what causes
  one? (Graphics branch: what is a dot product geometrically, and why does a
  4×4 matrix represent translation?)
- **Phase 7–8:** What happens between typing a URL and the first byte of the
  response? Why does TCP need sequence numbers and a three-way handshake? Why
  is an LSM tree faster to write than a B-tree, and what does it pay for that?
  What does Raft guarantee, and what can go wrong with a naive leader
  election?

---

## 16. Reading Great Code

Writers become good by reading. Programmers are the same, but most never do
it deliberately. Reading strong codebases teaches what no book can: how real
projects are structured, how experienced people name things and handle
errors, which abstractions survive contact with millions of users, and what
"good enough" looks like. It also makes you faster at the most common task
in a real job, which is understanding code someone else wrote.

### 16.1 How to read a codebase

Reading a large codebase top to bottom doesn't work. Use this method:

1. **Build it and run its tests first.** If you can't build it, you can't
   experiment with it.
2. **Pick one feature and trace it end to end.** For Redis: what happens from
   the moment `SET key value` arrives on a socket until the reply is sent? For
   a compiler: follow one expression from source text to machine code.
3. **Use the debugger as a reading tool.** Set a breakpoint at the entry
   point of your feature and step through. `bt` shows how you got there.
4. **Read the data structures before the functions.** The structs and types
   tell you what the program *is*; functions are what it does to them.
5. **Use history.** `git log --follow file`, `git blame`, and the pull
   requests behind changes explain *why* code looks the way it does.
   Small projects with clean histories (chibicc is the best example) can be
   read commit by commit, in the order they were written.
6. **Write as you go:** a diagram of the main components and a list of
   questions. Answer the questions by experiment (change something, rebuild,
   see what breaks).
7. **Make one small change.** Add a command, a flag, a log line. Changing code
   is how you find out whether you understood it.

### 16.2 The code-reading report

After each phase's reading (§11), write a one- or two-page report in
`READING.md`:

- **Architecture:** a diagram of the main components and how data flows
  between them.
- **Three design decisions** you noticed, and *why* you think they were made.
- **One technique to steal** for your own projects.
- **One thing you'd do differently**, and why (this is where judgment grows).
- **Your small change**, and what it taught you.

Over two years these reports become a record of how your taste developed.
They're also excellent interview material ("I read Redis's event loop and
here's what I learned").

### 16.3 The reading ladder

Roughly in order of size. Each entry is paired with the project it
illuminates; read it **after** your own version works, so you compare
designs instead of copying one.

| Phase | Codebase | Language | Read for |
|---|---|---|---|
| 1 | BusyBox `coreutils/wc.c` and `hexdump`, then GNU coreutils `wc.c` | C | the same tool written small (BusyBox) and industrial (GNU) |
| 2 | Redis `sds.c` (strings) and `dict.c` (incremental-rehash hash table) | C | dslab: a production hash table and string type |
| 2 | the stb libraries (`stb_ds.h`, `stb_image.h`) | C | single-header library design, API minimalism |
| 3 | cJSON | C | your JSON parser compared with a widely used one |
| 3 | two well-regarded open-source CHIP-8 emulators in C (pick ones with tests and active history) | C | CPU loop structure, quirk handling, frontend separation |
| 4 | Lua 5.4 (`lvm.c`, `lgc.c`, `lparser.c`), and Wren (Nystrom's VM) | C | clox's design choices compared with two production VMs |
| 4 | antirez's `kilo` | C | a complete editor in ~1,000 lines (before #19) |
| 5 | Zig std: `array_list.zig`, `hash_map.zig`, `mem.zig`, `Io` | Zig | idiomatic Zig and comptime in practice |
| 5 | TigerBeetle: `TIGER_STYLE.md` and one module | Zig | safety-focused engineering at production scale |
| 6 | SameBoy or mGBA (Game Boy branch), **or** ssloy's *tinyrenderer* (graphics branch) | C / C++ | accurate emulation; a whole rasterizer in a few hundred lines |
| 6 | {fmt} and Dear ImGui | C++ | modern C++ library design; immediate-mode UI |
| 7 | Redis networking: `ae.c` (event loop), `networking.c` (RESP) | C | Redis-lite compared with the real thing |
| 7 | tokio's `mini-redis`, then ripgrep | Rust | idiomatic async Rust; a fast, well-structured CLI |
| 8 | chibicc, commit by commit | C | how a C compiler grows one feature at a time |
| 8 | SQLite (`btree.c`, with its excellent comments and docs), musl libc | C | storage engines and a readable libc |
| 8 | etcd's `raft` package or TigerBeetle's VSR | Go / Zig | consensus as production code |
| 9 | xv6 (whole kernel, ~10k lines), then one Linux subsystem | C | a complete small OS, then a real one |
| 9+ | LLVM (one pass), SerenityOS, DuckDB | C++ | very large, well-run C++ codebases |

### 16.4 From reading to contributing

Reading leads naturally to contributing, which is the fastest way to get
feedback from experienced engineers (and the roadmap's Phase 6 goal):

1. **Docs and typos**: low stakes, teaches the contribution process
   (fork, branch, PR, review, CI).
2. **Reproduce a reported bug** and add the information to the issue.
3. **Fix a "good first issue"**, with a test.
4. **Review other people's pull requests** in a project you know well; you
   learn as much from reviewing as from being reviewed.
5. **Own a small feature** end to end.

Read the project's `CONTRIBUTING.md` first, match its style exactly, keep
PRs small, and expect review comments. They are free mentoring.

---

## 17. The Rest of the Engineer (design, architecture, craft, hardware)

§15 is the computer-science theory and §7 names the architect's domains.
This section is everything else a complete engineer knows: code-level
design and patterns, system design, reliability, security, testing beyond
unit tests, the craft tools, more maths, the hardware engineer's shelf (the
Woz track), and the human half. Each part has a **concept checklist** (what
you should be able to explain and use), the books, and when to read them.

**How to read this section without derailing.**

- **One main book at a time**, in the weekend reading slot (§11.2). That's
  about one book per phase. Everything else is marked *dip in*: read the
  chapter you need when a project needs it.
- **A book counts as read when you've used one of its ideas** on a project
  and written it down, in the README's *Design* section or an ADR. Reading
  without applying doesn't count.
- **Concept checklists are self-tests.** Tick an item when you can explain
  it from memory, with an example from your own code.

### 17.1 Code-level design and design patterns

**Concepts:**

- [ ] Coupling and cohesion; information hiding; *deep* modules (small interface, lots of behavior) vs shallow ones
- [ ] Dependency direction (depend on what changes less); dependency injection with plain parameters and interfaces, no framework
- [ ] SOLID: what each letter means, and where applying it makes code worse
- [ ] Composition over inheritance; when inheritance is still the right tool
- [ ] Data-oriented design: struct-of-arrays vs array-of-structs, designing around cache lines and access patterns
- [ ] Value semantics and immutability; "functional core, imperative shell"
- [ ] Error-handling design: error codes vs exceptions vs result types; fail fast; validate at trust boundaries, assert invariants inside
- [ ] State machines as a design tool (CPUs, parsers, protocols, UIs)
- [ ] Library API design: small surface, hard to misuse, stable across versions
- [ ] Refactoring in small safe steps; recognizing code smells; naming

**Patterns to know cold, and where you'll meet them on this roadmap:**

| Pattern | Where it shows up |
|---|---|
| Strategy (function pointer / interface) | `qsort` comparators, Zig's `Allocator`, pluggable hash functions in dslab |
| Observer / publish-subscribe | eventbus-rs, NATS-lite (#18) |
| Command (+ undo stack) | the text editor's undo (#19), VM instructions |
| Interpreter, Visitor, Composite | the jlox and exprlang ASTs (clox compiles in one pass, with no AST), the JSON value type |
| State | CHIP-8 and Game Boy CPUs, the TCP state machine |
| Iterator | every book; Rust and C++ ranges |
| Builder, Factory | `std.Build` in Zig, config objects, test fixtures |
| Adapter, Facade | zstream++ and zlib-zig (wrapping a C library), C interop layers |
| Decorator | buffered reader/writer stacks, middleware in the HTTP server |
| Object pool, Flyweight | particles (#13), pool-list, arena allocators |
| Game loop, Update method, Double buffer, Component (ECS) | every raylib project, the emulators' frame loop |
| RAII / scope guard / `defer` | C++ ch. 12, Rust ch. 23, Zig ch. 17 |
| Newtype, Type-state | Rust's units and builders; making invalid states unrepresentable |
| Ports and adapters (hexagonal) at code level | an emulator core with no I/O, and front ends for terminal, raylib and the Pico |

**Books:**

| Book | When | Apply it to |
|---|---|---|
| *A Philosophy of Software Design*, Ousterhout | **main, Phase 2** | dslab's module interfaces |
| *The Practice of Programming*, Kernighan & Pike | dip in, Phase 1–2 | C style, testing, debugging chapters |
| *The Art of Unix Programming*, Raymond (free online) | dip in, Phase 2 | the core-utils set (#6) |
| *Programming Pearls*, Bentley | dip in, Phase 2 | estimation, binary search, performance thinking |
| *Game Programming Patterns*, Nystrom (free online) | **main, Phase 3** | CHIP-8's loop, particles; the gentlest route into the classic patterns |
| *Refactoring* (2nd ed.), Fowler | **main, Phase 4** | cleaning up clox after it works |
| *Design Patterns* ("Gang of Four"), Gamma, Helm, Johnson & Vlissides | dip in, Phase 6 | the reference when you meet a pattern in C++ |
| *Data-Oriented Design*, Fabian (free online), and Mike Acton's CppCon 2014 talk | dip in, Phase 6 | the microbench, the ray tracer or the Game Boy PPU |

### 17.2 System design and software architecture

This extends §7: §7 says *why* and lists the domains; this is the
checklist and the practice method.

**Concepts:**

- [ ] **Estimation:** latency numbers every programmer should know; back-of-the-envelope QPS, storage and bandwidth; throughput vs latency; Little's Law; tail latency (p99, p999) and why the mean lies
- [ ] **Building blocks:** load balancers (L4 vs L7), reverse proxies, CDNs, caches (cache-aside, read-through, write-through, write-back), message queues vs logs, blob storage, search indexes, rate limiters (token bucket, sliding window), unique-ID generation (Snowflake, UUIDv7), consistent hashing
- [ ] **Caching problems:** invalidation, stampedes, hot keys, stale reads, penetration
- [ ] **Data:** choosing a store by access pattern; indexes; replication (leader/follower, multi-leader, leaderless quorums); partitioning and hot spots; transactions and isolation levels (read committed, snapshot, serializable) and the anomalies each allows
- [ ] **Data movement:** change data capture, event sourcing, CQRS, the outbox pattern, schema evolution (protobuf/Avro compatibility rules)
- [ ] **Distribution:** CAP and PACELC; consistency models (linearizable, sequential, causal, eventual); consensus; clocks (physical, Lamport, vector, hybrid logical); idempotency keys; "exactly once" = at-least-once + deduplication; sagas vs two-phase commit
- [ ] **Resilience:** timeouts, retries with exponential backoff and jitter, circuit breakers, bulkheads, backpressure, load shedding, graceful degradation, retry storms
- [ ] **Architecture styles:** layered, hexagonal (ports and adapters), modular monolith, microservices, event-driven, pipes and filters, microkernel/plug-in, serverless, and when each one is the wrong choice
- [ ] **Domain-driven design:** ubiquitous language, bounded contexts, context maps, aggregates and their consistency boundary; Conway's law (systems copy the org chart) and the inverse Conway maneuver
- [ ] **Interfaces between services:** REST vs gRPC vs GraphQL vs WebSocket; pagination (cursor vs offset); versioning and backward compatibility; contracts and consumer-driven tests
- [ ] **Quality attributes and trade-offs:** naming the "-ilities" a system needs, trade-off analysis, fitness functions (automated checks that an architecture property still holds)
- [ ] **Documenting architecture:** C4 diagrams (context, container, component), ADRs (rule #7), RFCs and design docs, arc42 as a template

**Practice method (from Phase 7, in the Tue/Thu slot once DDIA is finished):**

1. Once a week, take one classic design problem: URL shortener, rate
   limiter, chat, news feed, distributed KV store, notification system,
   payment system, ride sharing, web crawler, video streaming.
2. 45 minutes on paper: requirements and scale → estimates → API → data
   model → high-level diagram → deep dive on the hardest part → bottlenecks
   and failure modes.
3. Then compare with the matching *System Design Interview* chapter and
   write down what you missed.
4. Every finished Stage 5 project (#16–#18, Raft) gets a short design doc:
   "this at 100× the load, across three regions". That doc is portfolio
   material (§12.8).

**Books:**

| Book | When | Apply it to |
|---|---|---|
| *Understanding Distributed Systems*, Vitillo | **main, Phase 6** | the gentlest complete tour; read it before the heavier books |
| *Designing Data-Intensive Applications*, Kleppmann | Tue/Thu slot, Phases 1–7 (§11) | everything; already scheduled |
| *Release It!* (2nd ed.), Nygard | **main, Phase 7 (first half)** | stability patterns in Redis-lite and NATS-lite |
| *Fundamentals of Software Architecture*, Richards & Ford | **main, Phase 7 (second half)** | styles and trade-off analysis; ADRs for your projects |
| *Database Internals*, Petrov | dip in, Phase 7–8 | Bitcask (#17), the LSM tree and B-tree engines (§12.9) |
| *System Design Interview* vol. 1 (Xu) and vol. 2 (Xu & Lam) | Tue/Thu slot from Phase 7 | the weekly practice above |
| *Enterprise Integration Patterns*, Hohpe & Woolf | dip in, Phase 7 | the reference for messaging; NATS-lite |
| *Software Architecture: The Hard Parts*, Ford, Richards, Sadalage & Dehghani | **main, Phase 8 (first half)** | distributed trade-offs: data ownership, sagas, granularity |
| *Learning Domain-Driven Design*, Khononov | **main, Phase 8 (second half)** | bounded contexts; Evans' *Domain-Driven Design* as the later reference |
| *Building Microservices* (2nd ed.) and *Monolith to Microservices*, Newman | dip in, Phase 9 | mostly to learn when *not* to split |
| *Building Evolutionary Architectures* (2nd ed.), Ford, Parsons, Kua & Sadalage | dip in, Phase 9 | fitness functions |
| *The Software Architect Elevator*, Hohpe | **main, Phase 9** | the architect's job inside a company |

### 17.3 Reliability, operations and delivery

**Concepts:**

- [ ] Observability: structured logs, metrics, traces; cardinality; what to alert on (symptoms, not causes)
- [ ] SLIs, SLOs and error budgets; RED and USE methods
- [ ] Incident response, on-call, blameless postmortems
- [ ] Capacity planning and load testing
- [ ] Continuous integration and delivery; trunk-based development; feature flags; blue-green and canary releases; rollback plans and safe database migrations
- [ ] Infrastructure as code; containers; Kubernetes concepts (pods, services, deployments, why it exists); cost awareness

**Apply:** give Redis-lite a metrics endpoint and one SLO with a load test
that proves it; write a real postmortem for your own worst bug.

| Book | When |
|---|---|
| *Site Reliability Engineering*, Google (free online): ch. 1–6, 10–15 | dip in, Phase 7 |
| *Observability Engineering*, Majors, Fong-Jones & Miranda | dip in, Phase 8 |
| *Accelerate*, Forsgren, Humble & Kim | dip in, Phase 9 (the evidence behind DevOps practices) |
| *Continuous Delivery*, Humble & Farley | reference |

### 17.4 Security

**Concepts:**

- [ ] Threat modeling with STRIDE; trust boundaries on a diagram
- [ ] Memory-safety bugs (overflow, use-after-free, format strings) and the mitigations (ASLR, stack canaries, NX, CFI, sanitizers, safe languages)
- [ ] Input validation at trust boundaries; injection of every kind
- [ ] Authentication vs authorization; sessions vs tokens; OAuth 2.0 and OpenID Connect flows; least privilege
- [ ] Secrets management; supply-chain security (pinned dependencies, SBOMs, signed releases)
- [ ] Using cryptography correctly: authenticated encryption, key derivation, password hashing, TLS; why you never ship your own crypto, and why you should still implement it once to learn
- [ ] Side channels (timing attacks, constant-time comparison)

| Resource | When | Apply it to |
|---|---|---|
| *Hacking: The Art of Exploitation*, Erickson | dip in, Phase 3 | why the sanitizer flags in §3 exist; your own C projects |
| OverTheWire (Bandit, then Narnia) or pwn.college, free | fun-track evenings from Phase 3 | the attacker's view |
| *Serious Cryptography* (2nd ed.), Aumasson | dip in, Phase 7 | with the Cryptopals challenges (free), which you implement and break |
| *Threat Modeling: Designing for Security*, Shostack | dip in, Phase 8 | a STRIDE model of NATS-lite or the Raft KV for the portfolio |
| *Security Engineering* (3rd ed.), Anderson (chapters free online) | reference | security as architecture |

### 17.5 Testing and correctness beyond unit tests

**Concepts:**

- [ ] What to test at each level (unit, integration, end-to-end) and what each level costs
- [ ] Golden-file and snapshot tests; **differential testing** against a reference (xxd, real `wc`, real Redis)
- [ ] Property-based testing: invariants instead of examples
- [ ] Fuzzing with libFuzzer, AFL++ or `cargo fuzz`; corpus and crash minimization
- [ ] Mutation testing (do your tests notice a broken program?)
- [ ] Deterministic simulation testing (§12.7) and model checking
- [ ] Formal specification with TLA+: specifying a protocol and letting a checker find the bug
- [ ] Assertions as documentation of invariants (TigerStyle, Power of Ten)
- [ ] Testing code you didn't write: seams, characterization tests

| Resource | When | Apply it to |
|---|---|---|
| *The Fuzzing Book* (free online) | dip in, Phase 4 | fuzz the JSON parser and clox's scanner |
| *Working Effectively with Legacy Code*, Feathers | dip in, Phase 6 | before your first open-source PR |
| *Learn TLA+*, Hillel Wayne (free at learntla.com) | dip in, Phase 8 | specify Raft before implementing it |

### 17.6 Craft, tools and habits

| Book | When | Why |
|---|---|---|
| *Pro Git*, Chacon & Straub (free online): ch. 1–3, 7, 10 | Phase 0–1 | branching, history rewriting, and how git stores objects |
| *The Pragmatic Programmer* (20th anniversary ed.), Thomas & Hunt | **main, Phase 1** | the habits: tracer bullets, DRY done right, automation |
| *Debugging: The 9 Indispensable Rules*, Agans | dip in, Phase 1 (short) | a method for the hardest hour of every project |
| *Software Estimation*, McConnell | dip in, Phase 2 | calibrating `ESTIMATES.md` (rule #5) |
| *The Linux Programming Interface*, Kerrisk | reference from Phase 2 | the syscall reference: processes, signals, files, sockets |
| *Linkers and Loaders*, Levine | dip in, Phase 5 | symbols and relocations for the port bridge, then the toolchain projects |
| *Systems Performance* (2nd ed.), Gregg | dip in, Phase 6 | perf, flame graphs, the USE method; with the microbench |
| *Hacker's Delight* (2nd ed.), Warren | reference | bit tricks for emulators, compression, hashing |

### 17.7 Maths beyond §15

| Area | Resource | When | Used by |
|---|---|---|---|
| Calculus | 3Blue1Brown, "Essence of Calculus" | Phase 4 | particle and physics sims, control, circuits |
| Probability and statistics | Harvard Stat 110 (free) or *Think Stats* (free) | Phase 6 | honest benchmarks (variance, confidence intervals), the hardware RNG tests, ML |
| Numerical methods | *Numerical Methods for Scientists and Engineers*, Hamming | Phase 8 | SPICE-lite, the fluid sim, SGP4 |
| Concrete maths | *Concrete Mathematics*, Graham, Knuth & Patashnik | stretch | algorithm analysis |
| Information theory | *Information Theory, Inference, and Learning Algorithms*, MacKay (free) | stretch | Huffman, ANS, error-correcting codes |

Slot these into the Mon/Wed/Fri foundations reading once the phase's §15
book is done, following §8's rule: learn each piece when a project needs it.

### 17.8 The Woz track: the hardware engineer's shelf

What made Wozniak exceptional was owning the whole stack, from analog
signals to the ROM code, and doing it with fewer chips than anyone thought
possible. He read datasheets the way you read RFCs, and he thought in
timing diagrams. The Woz Path (§12.4) gives the builds; this is the
knowledge behind them.

**Concepts:**

- [ ] Ohm's and Kirchhoff's laws; voltage dividers; RC and RL time constants; reading a schematic
- [ ] Diodes; BJTs and MOSFETs as switches and as amplifiers; op-amps and negative feedback
- [ ] Power: linear regulators vs switchers; decoupling capacitors and why every chip needs one; grounding
- [ ] Logic families (TTL, CMOS, 74HC vs 74HCT); fan-out; pull-up and pull-down resistors; open-drain outputs
- [ ] Timing: propagation delay, setup and hold time, clock skew, metastability; reading and drawing timing diagrams
- [ ] **Reading datasheets:** absolute maximum ratings vs operating conditions, timing tables, application circuits
- [ ] Sequential logic: latches, flip-flops, counters, state machines built from chips
- [ ] Buses, address decoding, memory maps, wait states; DRAM vs SRAM; DRAM refresh
- [ ] Video timing: sync pulses, blanking, how the Apple II made color from NTSC artifacts
- [ ] Serial protocols on the wire: UART, SPI, I²C, USB basics
- [ ] ADCs and DACs, sampling, anti-aliasing filters; analog front ends for sensors
- [ ] PCB design: layout, ground planes, trace width, decoupling placement; signal integrity basics; EMC basics
- [ ] Hardware description languages (Verilog/SystemVerilog), simulation, testbenches, synthesis for FPGAs
- [ ] The bench: multimeter, oscilloscope triggering, logic analyzer, current-limited bench supply, soldering and rework
- [ ] Minimizing parts: sharing one counter for several jobs, doing in software what others do with chips (the Disk II controller)

**Books and courses:**

| Resource | When (Woz step) | Why |
|---|---|---|
| *Code: The Hidden Language of Computer Hardware and Software* (2nd ed.), Petzold | Phase 0–1, bedtime | from switches to a CPU, for intuition before the bench |
| *Make: Electronics* (3rd ed.), Platt | W1–W2 | learning by doing (and burning parts) |
| *Practical Electronics for Inventors* (4th ed.), Scherz & Monk | bench reference from W1 | the practical everyday reference |
| *Digital Design and Computer Architecture, RISC-V Edition*, Harris & Harris | ch. 1–5 before W3; ch. 6–7 for W11 | gates → sequential logic → Verilog → a CPU; matches the Woz Path exactly |
| Ben Eater's 8-bit computer and 6502 video series | W3, W5 | already the W3 reference |
| *Learning the Art of Electronics*, Hayes & Horowitz, then *The Art of Electronics* (3rd ed.), Horowitz & Hill | lab course from W3–W4; AoE as the lifelong reference | the serious analog and digital electronics course |
| MIT 6.002 Circuits and Electronics (OCW, free) | alongside LAoE | the theory under the lab work |
| *Programming the 6502*, Zaks, or *6502 Assembly Language Programming*, Leventhal | W5–W7 | the instruction set and its idioms |
| *Understanding the Apple II*, Sather | after W5; most useful for W6–W10 | Woz's design explained chip by chip: the textbook on saving chips |
| *Making Embedded Systems* (2nd ed.), White | **main, Phase 5** | firmware architecture for the Pico projects |
| *Getting Started with FPGAs*, Merrick | before W11 | the practical route onto a real board |
| *Feedback Systems*, Åström & Murray (free) | the self-balancing robot (§12.6) | control theory: PID and why it works |
| *The Scientist and Engineer's Guide to Digital Signal Processing*, Smith (free online) | beside Lyons (§15) | the hands-on DSP companion |
| *The ARRL Handbook*, plus an amateur radio licence | the SDR and satellite projects | RF and antennas; the licence lets you transmit legally |
| Phil's Lab and Robert Feranec (YouTube), the KiCad docs | before the first PCB | PCB design from practising engineers |
| *High-Speed Digital Design*, Johnson & Graham | once boards run above tens of MHz | signal integrity |

**For the mindset:** *iWoz* (Wozniak's autobiography), *The Soul of a New
Machine* (Kidder), and *Hackers* (Levy).

### 17.9 Leadership and the human half

**Concepts:**

- [ ] Writing design docs and RFCs that get decisions made
- [ ] Code review: giving it (kind, specific, prioritized) and receiving it
- [ ] Estimation and planning; managing technical debt on purpose
- [ ] Mentoring; influencing without authority; disagreeing and committing
- [ ] Running an incident, a meeting, a project kickoff
- [ ] Explaining a trade-off to non-engineers; saying no with a reason

| Resource | When |
|---|---|
| *On Writing Well*, Zinsser | dip in, Phase 3, before the first public writeup |
| *The Mythical Man-Month*, Brooks | dip in, Phase 4 |
| Google's engineering practices guide on code review (free) | Phase 6, before the first open-source PR |
| *Peopleware*, DeMarco & Lister | dip in, Phase 6 |
| *The Staff Engineer's Path*, Reilly (§7) | dip in, Phase 8 |
| *Team Topologies*, Skelton & Pais | dip in, Phase 9 |
| *The Manager's Path*, Fournier | when the career path forks |

### 17.10 Schedule by phase (copy into LOG.md next to §11.5)

One **main** book per phase in the weekend slot; the hardware book rides the
hardware session. *Dip-in* books are listed in their sections above.

```
Phase 0  [ ] Pro Git 1–3                                   hw: [ ] Code (Petzold)
Phase 1  [ ] The Pragmatic Programmer                       hw: [ ] Make: Electronics (W1)
Phase 2  [ ] A Philosophy of Software Design                hw: [ ] Practical Electronics for Inventors (W2)
Phase 3  [ ] Game Programming Patterns                      hw: [ ] Harris & Harris 1–5 (W3)
Phase 4  [ ] Refactoring                                    hw: [ ] Learning the Art of Electronics (W3–W4)
Phase 5  [ ] Making Embedded Systems                        hw: [ ] Zaks / Leventhal 6502 (W5)
Phase 6  [ ] Understanding Distributed Systems              hw: [ ] Understanding the Apple II (W6–W7)
Phase 7  [ ] Release It!  [ ] Fundamentals of SW Arch.      hw: [ ] Feedback Systems or ARRL (§12.6 project)
         [ ] weekly design practice started (§17.2)
Phase 8  [ ] SW Architecture: The Hard Parts  [ ] Learning DDD   hw: [ ] Phil's Lab + KiCad docs (W10 PCB)
Phase 9  [ ] The Software Architect Elevator                hw: [ ] Getting Started with FPGAs + H&H 6–7 (W11)
```

### 17.11 Self-checks: can you answer these without notes?

- **Design (Phase 4+):** Name three patterns in your clox and why each one is there. Which of your modules is the deepest, and which is the shallowest?
- **Data (Phase 7+):** Explain cache-aside vs write-through, and describe one invalidation bug each can cause. Which anomaly does snapshot isolation still allow?
- **Distribution (Phase 7+):** How do you make a payment API safe to retry? What does the outbox pattern solve that "write to the database, then publish" doesn't?
- **Estimation (Phase 7+):** Estimate the storage and peak QPS for a URL shortener with 100 M new links a month, in five minutes.
- **Architecture (Phase 8+):** When would you choose a modular monolith over microservices, and what would change your mind? Draw the C4 context and container diagrams for your Redis-lite.
- **Reliability (Phase 8+):** What does p99 tell you that the mean hides? Which SLO would you set for NATS-lite, and how would you measure it?
- **Security (Phase 8+):** Do a STRIDE pass on your Raft KV in ten minutes. Why is `memcmp` wrong for comparing MACs?
- **Hardware (W5+):** What are setup and hold time, and what happens when you violate them? Why does every chip on your 6502 board need a decoupling capacitor? Walk through your SBC's address decoding from the schematic.

---

## Changelog

- **v2.10:** added §12.10, which connects the projects: an own-stack map (later projects run on components you built earlier), one twist per main-sequence project, a ship-to-strangers track (itch.io, a game jam, the AUR, a registry, a hosted service, an outside contributor), and a timed hexview kata at every phase gate. New projects: rollback-netcode multiplayer game, tiny browser engine, TLS 1.3 client and GPU compute port (§12.7); own USB device with a Linux kernel driver (§12.6).
- **v2.9:** added §17, the rest of the engineer: code-level design and design patterns (mapped onto this roadmap's projects), system design and architecture (concept checklist, weekly practice method, books), reliability and delivery, security, testing beyond unit tests, craft books, more maths, the Woz track's hardware shelf, and leadership; one main book per phase in a new weekend reading slot (§11.2), with a phase schedule and self-checks.
- **v2.8:** chapter references fixed after the books were renumbered to 34 chapters (standards are chapter 33 in all three books). §3 headings now match the C → Zig → C++ → Rust order. The stage-vs-phase swap for the Zig port is stated in §4 and §12, and the one-line sequence follows §11. The challenge count matches §13 (110). The version history moved here.
- **v2.7:** added computer-science foundations (§15: study method, a book and free course per area, a phase schedule, self-checks) and reading great code (§16: method, code-reading reports, a reading ladder, the path to contributing), both wired into every phase of §11.
- **v2.6:** added the step-by-step path (§11: ten phases with study/build/hardware/exit checks, weekly rhythm, progress tracker) and project playbooks (§14: a universal build procedure, templates, and milestone-by-milestone guides for #1–#19, the Woz Path and the big hardware/signal projects).
- **v2.5:** added the Woz Path (§12.4), the electronics bench (§12.5), hardware+software builds (§12.6), signal software projects (§12.7), the hire-worthiness checklist (§12.8), a C++ track in §3, and Beej-style tutorial books for C++, Rust and Zig in `guides/`.
- **v2.4:** added the Weird Shelf (§12.3): deliberately one-of-a-kind builds for portfolio distinctiveness, and points the resource list (§10) at the local study bundles in `guides/`.
- **v2.3:** added the master project list (§12), the gap drawer (§12.2), and the complete codingchallenges.fyi catalog (§13).
- **v2.2:** integrated the merged C/Zig playground as the daily practice environment.
- **Before v2.2:** the original roadmap, refined with advice on sequencing, Zig/Rust strategy, architect-level knowledge, and complementary skills.
