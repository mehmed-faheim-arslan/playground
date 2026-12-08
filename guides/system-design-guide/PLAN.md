# System Design from First Principles (HLD + LLD): plan

Status: **plan, nothing written yet.** This file is the blueprint for the fifth
book in `guides/`. Once the book exists, the README replaces this file.

The book has two volumes:

- **Volume 1, High-Level Design (HLD):** how a system is split into services,
  stores, caches, queues and regions, and why it behaves the way it does under
  load and failure. It covers roadmap §17.2 and the architecture-facing parts
  of §17.3 (reliability) and §17.4 (security).
- **Volume 2, Low-Level Design (LLD):** how one of those boxes is built inside:
  modules, types, classes, interfaces, patterns, state machines, concurrency,
  and the machine-coding problems interviews ask. It covers roadmap §17.1
  (code-level design and design patterns).

The two volumes are cross-linked by **zoom pairs**: the same problem designed
at both altitudes (see §5).

---

## 1. What "comprehensive and well explained" means here

Most material falls into one of three kinds:

- **Interview books** (Xu, Grokking, the LLD "machine coding" sites) show
  *what* the boxes and classes are, but not *why* they behave the way they do.
- **Theory books** (DDIA, Database Internals, GoF) explain *why*, but never
  make you design under a time limit.
- **Craft books** (Ousterhout, Fowler) teach taste at code level, but they
  don't connect it to systems.

This book does all three, and it adds a fourth leg none of them have: **you
run every claim**.

The book holds to six principles:

1. **Mechanism before name.** Every building block and every pattern is
   derived from a problem you can feel. "Use Kafka" and "use the Strategy
   pattern" are never answers until the reader can say what it buys and what
   it costs.
2. **Numbers everywhere (HLD).** Every HLD chapter states the latency,
   throughput and cost figures that decide its trade-offs.
3. **Change cost everywhere (LLD).** An LLD design is judged by what happens
   when requirements change. Every LLD case study ends with **curveballs**
   (new requirements), and the reader counts how much code each one forced
   them to touch.
4. **Trade-offs in a fixed format.** Every choice is written as
   **Solves / Worsens / Switch when**. That includes SOLID and patterns: each
   one also gets "where applying it makes code worse".
5. **Failure is the default.** HLD chapters have "How it breaks" with real
   postmortems (AWS us-east-1 2021, Cloudflare 2019, GitHub 2018 split-brain,
   Roblox 2021, Facebook 2021, CrowdStrike 2024, and others). LLD chapters have
   "How it rots": the code smells and the over-engineering failures.
6. **Runnable labs.** HLD concepts get stdlib-only Python simulations and
   optional Docker Compose labs (Postgres, Redis, Redpanda, HAProxy, MinIO,
   Toxiproxy). LLD case studies are complete, typed, tested implementations,
   and `verify_books.py` runs them.
7. **Depth, then a way further.** Every chapter is written to the depth
   standard below and ends with a tiered **Go deeper** section of links, so
   the book is both self-sufficient and a map of the best material beyond it.

### Depth standard (a chapter is not done until it meets all of these)

| Check | What it means in practice |
|---|---|
| **Three levels of explanation** | *Intuition* (analogy + diagram), *mechanism* (step-by-step, with the data structures and messages actually exchanged), *edge cases* (what happens under concurrency, partial failure, clock skew, overload) |
| **No unexplained term** | every term is defined where first used, or linked to the chapter that defines it; the glossary links back |
| **Derivation, not assertion** | every rule ("use a quorum of R+W>N", "prefer composition") is derived from the problem, and its limits are stated |
| **Worked example with numbers** | HLD: an estimate or a timing trace; LLD: code that changes, with the diff |
| **At least two real systems** | how two production systems (or libraries) solve it, and why they differ |
| **Misconceptions box** | the 3–5 most common wrong beliefs, each corrected (`:::watch`) |
| **Primary sources** | every non-obvious claim and every number is cited inline to the paper, doc, postmortem or book chapter it came from |
| **Go deeper links** | at least 6 links per concept chapter, at least 4 per case study, in the tiers below, every one live-checked |
| **Self-test** | checklist plus 5–10 questions with hidden answers; at least one asks the reader to predict a lab result before running it |

Target length: 5–8k words for a concept chapter and 7–10k words for a case
study (including code). Depth comes from the checks above, not from padding.

## 2. Reader and prerequisites

- The reader is a C/systems programmer working through the roadmap. They know
  processes, sockets, files and threads at the C level. They have not operated
  a distributed system, and they have not written much large object-oriented
  code.
- **Reading paths:**
  - *Roadmap order:* LLD Parts VII–VIII alongside Phases 2–6 (Ousterhout,
    Nystrom, Fowler), then Volume 1 from Phase 6 with DDIA, then LLD Parts
    IX–X before the Stage 5 projects.
  - *Interview prep:* ch. 01–04 → 10–23 → 43–48 → 61–64 → 71–74 → 80–89 → 97–100.
  - *Straight through:* works too. Each volume is self-contained.
- Each chapter's *Go deeper* section points to the matching chapters of DDIA,
  Vitillo, Petrov, Nygard, Ousterhout, Fowler, Nystrom or GoF, along with
  papers, docs, engineering blogs and talks (see §9 and `RESOURCES.md`).

## 3. Chapter templates

### HLD chapter (Parts 0–V)

```
# NN. Title
:::why  the problem that forces this chapter to exist (1 paragraph, concrete)
## The problem, felt             a scenario with numbers where the naive design breaks
## Mental model                  one diagram + one sentence the reader can redraw from memory
## How it works                  mechanism from first principles, built up in steps
## The numbers                   latencies/throughputs/limits that drive decisions
## Design choices                each as  Solves / Worsens / Switch when
## How it breaks                 failure modes + 1–2 real postmortems, with timeline
## In real systems               how Postgres / DynamoDB / Kafka / Cassandra / etc. do it
## Common misconceptions         3–5 wrong beliefs, each corrected
## Lab                           runnable simulation (python) and/or compose lab
## Checklist & self-test         "you understand this chapter if you can…" + questions
## Exercises & Projects          ### Drills / ### Exercises / ### ⭐ Project: …
## Go deeper                     tiered links (see §9): Start here / Go deeper /
                                 Primary sources / In production / Watch
```

### LLD chapter (Parts VII–IX)

```
# NN. Title
:::why  the design pain this chapter removes
## The pain, felt                a small working program that becomes hard to change
## The idea                      the principle/pattern, one UML sketch, one sentence
## Building it                   refactor the painful code step by step, tests green throughout
## Design choices                Solves / Worsens / Switch when
## How it rots                   misuse, over-engineering, the smell it turns into
## In other languages            the same idea in C++, Rust and Zig (often: it disappears)
## Where you'll meet it          roadmap projects that use it (from the §17.1 table)
## Common misconceptions
## Checklist & self-test
## Exercises & Projects
## Go deeper                     tiered links (see §9): Start here / Go deeper /
                                 Primary sources / In real code / Watch
```

### Case study (Parts VI and X)

- **HLD case study:** requirements → estimates → API → data model → diagram →
  two deep dives → bottlenecks at 10× and 100× → failure modes → curveballs.
- **LLD case study:** requirements and use cases → entities → class diagram →
  sequence diagram for the main flow → state diagram where relevant →
  **full implementation with tests** → concurrency pass → curveballs (2–4
  requirement changes, each solved and diffed) → review rubric.
- Both kinds end with **Go deeper**: the real company's engineering write-ups
  for that system (HLD), or open-source code that solves the same problem
  (LLD), plus the matching chapters of the reference books.

Callouts reuse the existing ones: `:::why`, `:::watch` (traps), `:::tip`, and
`:::std` (industry standard).

## 4. Table of contents

There are 12 parts and 100 chapters:

- 61 concept chapters (42 HLD, 19 LLD)
- 35 case studies (18 HLD, 17 LLD)
- 4 practice chapters

HLD chapters run about 4–7k words and LLD chapters about 3–5k plus code, so
the book comes to roughly 450–500k words. That is long on purpose:
"comprehensive" was the brief. Parts ship one at a time.

# Volume 1: High-Level Design

### Part 0: How to think about systems

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 01 | Foreword: what system design is | design as constraint satisfaction; **HLD vs LLD and the altitude ladder** (system → service → module → type → function); the design loop (clarify → estimate → design → trade-offs → stress-test → iterate); how to use the book | none |
| 02 | Requirements and quality attributes | functional vs non-functional; the "-ilities"; availability nines and what they cost; SLI/SLO/SLA first contact; scoping and explicit out-of-scope (also used by LLD) | write NFRs for 3 vague prompts |
| 03 | Estimation | latency numbers (2026 edition: NVMe, 100/400 GbE, cross-region RTTs); powers of two; QPS/storage/bandwidth math; peak vs average; Fermi technique; error bars | `estimate.py` calculator plus 20 graded drills |
| 04 | Queueing and tail latency | Little's Law; utilization and the hockey stick; why the mean lies; p99/p999; fan-out amplifies tails; coordinated omission | discrete-event simulator: latency explodes at 80% utilization |

### Part I: One machine, deeply

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 05 | The network for system designers | TCP handshake/slow start/head-of-line; TLS 1.3 cost; HTTP/1.1 vs 2 vs 3; keep-alive and pooling; ephemeral port exhaustion; bandwidth-delay product | `curl -w` timings; pool vs no-pool benchmark |
| 06 | Anatomy of a server process | threads vs event loops vs async; C10K→C10M; epoll/io_uring; blocking in the wrong place; GC pauses; where a request's time goes | thread-per-conn vs `selectors` loop under load |
| 07 | Storage on one machine | page cache, fsync and the durability lie; WAL; B-trees vs LSM trees; amplification; compaction; bloom filters; SSD behavior | mini LSM tree with WAL and bloom filter (feeds Bitcask, #17) |
| 08 | Indexes and query execution | B-tree, hash, composite, covering, partial, inverted, geospatial; planners; N+1; why `OFFSET` is slow | Postgres `EXPLAIN ANALYZE` on 10M rows |
| 09 | Transactions and isolation | ACID taken apart; read committed, snapshot/MVCC, serializable (2PL, SSI); dirty read, lost update, write skew, phantom; `FOR UPDATE`; optimistic concurrency | reproduce every anomaly in real Postgres |

### Part II: Building blocks

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 10 | The scaling path | 1 box → split DB → replicas → cache → CDN → stateless tier → queue → shard → multi-region; finding the *next* bottleneck | "what breaks first" at 10× steps |
| 11 | Load balancing and proxies | L4 vs L7; RR, least-conn, P2C, consistent hash, EWMA; health checks; draining; sticky sessions; TLS termination; API gateways | HAProxy compose lab; P2C vs RR simulation |
| 12 | DNS, anycast and the edge | resolution path; TTLs; GeoDNS and latency routing; anycast; DNS failover and its limits | `dig +trace`; TTL failover timing |
| 13 | CDNs and content delivery | pull vs push; cache keys; Cache-Control; origin shield; purge; signed URLs; video segments; edge compute | nginx as a mini-CDN |
| 14 | Caching | cache-aside/read-through/write-through/write-back; invalidation; LRU/LFU/W-TinyLFU; stampede, penetration, hot keys; the consistency cost | stampede sim; LRU vs W-TinyLFU on a Zipf trace |
| 15 | Choosing a data store | relational, KV, document, wide-column, graph, time-series, search, vector; choose by access pattern; single-table design; polyglot cost | model one domain three ways |
| 16 | Replication | single/multi-leader, leaderless; sync vs async; lag anomalies; failover and split brain; quorums; hinted handoff, read repair, Merkle anti-entropy | Postgres replica lag; quorum simulator with partitions |
| 17 | Partitioning and sharding | range vs hash; consistent and rendezvous hashing; hot partitions; local vs global secondary indexes; live resharding | consistent-hash churn simulator |
| 18 | Messaging: queues vs logs | queue vs log; partitions, consumer groups, offsets; ordering scope; delivery semantics; DLQs; backpressure | Redpanda lab: rebalance, lag, dedup |
| 19 | Stream and batch processing | MapReduce → Spark; windows, watermarks, late data, state; exactly-once in Flink/Kafka Streams; lambda vs kappa | batch vs tumbling-window stream in Python |
| 20 | Blob and object storage | S3 model; multipart upload; presigned URLs; erasure coding vs replication; tiering | MinIO lab; XOR parity by hand |
| 21 | Search | inverted index; BM25; sharding; near-real-time refresh; typeahead; vector/hybrid search | BM25 index and trie autocomplete |
| 22 | IDs, counters and rate limiters | UUIDv7, ULID, Snowflake, ticket servers; sharded counters, HyperLogLog, count-min; token/leaky bucket, sliding window, distributed limiting | all four limiters; HLL accuracy vs memory |
| 23 | Jobs and scheduling | leasing and visibility timeouts; distributed cron; delayed jobs; fairness; durable workflows | lease-based worker pool with crash recovery |

### Part III: Distributed systems theory, made practical

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 24 | Why distributed is hard | eight fallacies; partial failure; failure models; gray failure; failure vs slowness | none (postmortems) |
| 25 | Time and order | drift, NTP, leap smearing; Lamport, vector and hybrid logical clocks; TrueTime; why LWW loses data | vector-clock simulation |
| 26 | Consistency models | linearizable → eventual; session guarantees; CAP stated precisely; PACELC; choosing per operation | Jepsen-style history checker |
| 27 | Consensus | FLP intuition; Raft in full; Paxos in one page; leases and fencing tokens; etcd/ZooKeeper | deterministic-simulation Raft (feeds Raft KV) |
| 28 | Distributed transactions | 2PC and blocking; sagas; outbox; idempotency keys; "exactly once" = at-least-once + dedup; Spanner/Calvin | saga with compensations plus outbox relay |
| 29 | Conflict-free replication | multi-leader conflicts; CRDTs; local-first software | OR-set and RGA, property-tested |

### Part IV: Reliability, operations and safety

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 30 | Resilience patterns | timeouts; backoff + jitter; retry budgets; circuit breakers; bulkheads; hedging; graceful degradation; static stability | retry-storm simulation |
| 31 | Overload | backpressure; load shedding; admission control; adaptive concurrency; metastable failures; LIFO under overload | metastable failure and its fix |
| 32 | Observability | metrics/logs/traces; RED/USE; cardinality; sampling; OpenTelemetry; SLOs, error budgets, burn-rate alerts | OTel + Prometheus + Grafana compose lab |
| 33 | Change safety | rolling/blue-green/canary; feature flags; expand/contract migrations; compatibility; config as a deploy; rollback | live expand/contract migration under load |
| 34 | Multi-region and disaster recovery | RPO/RTO; active-passive vs active-active; cells; blast radius; residency; drills | Toxiproxy region partition |
| 35 | Security architecture | trust boundaries; sessions/JWT/OAuth2/OIDC; RBAC/ABAC/ReBAC (Zanzibar); mTLS; secrets; tenant isolation; STRIDE | threat-model a Part VI design |
| 36 | Cost and efficiency | cost per request; egress traps; reserved vs spot; tiering; buy vs build; capacity planning | cost model for a case study |

### Part V: Architecture and organizations

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 37 | Architecture styles | layered, hexagonal, modular monolith, microservices, event-driven, pipes and filters, microkernel, serverless; when each is wrong | none |
| 38 | Decomposition and DDD | bounded contexts, context maps, aggregates; granularity forces; Conway's law; distributed monolith | event-storm a domain |
| 39 | Service communication | sync vs async; discovery; mesh; gateway and BFF; chatty calls; data ownership | none |
| 40 | API design | REST modeling; gRPC; GraphQL N+1; WebSocket/SSE; cursor pagination; idempotency keys; versioning; error contracts; webhooks | design and review an API |
| 41 | Data movement and evolution | CDC; event sourcing; CQRS; materialized views; protobuf/Avro schema evolution; data contracts | CDC from the Postgres WAL |
| 42 | Documenting architecture | C4; ADRs; design docs and RFCs; ATAM-style analysis; fitness functions; arc42 | ADR + C4 for a past project |

### Part VI: HLD case studies

| # | Case study | The hard part it teaches |
|---|---|---|
| 43 | URL shortener and pastebin | ID generation, read-heavy caching, abuse |
| 44 | Distributed rate limiter | global vs local limits, Redis atomicity, fail-open vs fail-closed |
| 45 | Distributed key-value store (Dynamo-style) | partitioning + quorums + anti-entropy together |
| 46 | Chat system | connection fan-out, ordering, receipts, offline sync |
| 47 | News feed | fan-out on write vs read, celebrity problem, ranking |
| 48 | Notification system | multi-channel delivery, dedup, preferences, retries |
| 49 | Web crawler | politeness, URL frontier, dedup at billions |
| 50 | Video upload and streaming | transcoding pipeline, ABR/HLS, CDN economics |
| 51 | Ride sharing and proximity | geohash/S2/quadtree, location write load, matching |
| 52 | Payments and ledger | double-entry, idempotency, reconciliation |
| 53 | Ticketing and flash sales | contention on scarce inventory, oversell prevention |
| 54 | Collaborative editor | OT vs CRDT, presence, offline, snapshots |
| 55 | Metrics and monitoring | time-series storage, downsampling, cardinality |
| 56 | Distributed job scheduler | leasing, near-exactly-once execution, cron at scale |
| 57 | Object store (S3-like) | metadata service, placement, durability math |
| 58 | Search autocomplete | trie sharding, ranking, freshness |
| 59 | Stock exchange / matching engine | single-threaded determinism, sequencers |
| 60 | LLM inference serving | continuous batching, KV-cache, token streaming, cost per token |

# Volume 2: Low-Level Design

### Part VII: Design principles at code level

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 61 | What LLD is | the LLD method (requirements → use cases → entities → relationships → interfaces → sequences → code → tests → curveballs); how an HLD box turns into modules; what interviewers mean by "LLD" vs "machine coding" | take one HLD box (ch. 44's limiter) down to modules |
| 62 | Modeling and UML that matters | nouns/verbs → entities and behavior; CRC cards; class diagrams (association, aggregation, composition, dependency, multiplicity); sequence and state diagrams; what to skip | model a small library domain three ways |
| 63 | Object-oriented fundamentals | encapsulation, abstraction, polymorphism (subtype, parametric, ad-hoc); inheritance vs composition; cohesion and coupling; Law of Demeter; tell-don't-ask; anemic vs rich domain models | refactor an inheritance tower into composition |
| 64 | SOLID and its limits | each letter: violation → fix → **where applying it makes code worse**; DRY (and wrong abstractions), KISS, YAGNI; GRASP responsibilities | the same feature built "over-SOLID" and "just right", with change cost compared |
| 65 | Designing with types | value objects; invariants in constructors; making illegal states unrepresentable; newtype and type-state; immutability; functional core, imperative shell; sum types vs class hierarchies (the expression problem) | rewrite a stringly-typed order model with types |
| 66 | Modules and interfaces | deep vs shallow modules (Ousterhout); information hiding; library API design (small surface, hard to misuse, stable); dependency injection without frameworks; hexagonal at code level | design a module interface twice, then compare |
| 67 | Error handling design | error codes vs exceptions vs result types; fail fast; validate at trust boundaries, assert invariants inside; error hierarchies; retries in code vs at the edge | error model for a file-sync client |
| 68 | State machines as a design tool | explicit states and transitions; table-driven vs State pattern vs enums; hierarchical states; protocols, UIs, orders, CPUs | order lifecycle FSM with transition tests |
| 69 | Data-oriented design | when OOP is the wrong lens; AoS vs SoA; designing around cache lines; entity-component-system; batch over objects | particle update: OOP vs SoA benchmark |
| 70 | Testability and refactoring | seams; fakes vs mocks vs stubs; testing behavior not structure; code smells catalog; refactoring in small safe steps; characterization tests for legacy code | refactor a legacy module under characterization tests |

### Part VIII: Design patterns

Each pattern gets: the problem → structure (UML) → Python implementation → the
idiom in C++/Rust/Zig → when *not* to use it → where it shows up on the roadmap.

| # | Chapter | Patterns |
|---|---|---|
| 71 | Creational patterns | factory method, abstract factory, builder, prototype, singleton (and why it is usually wrong), object pool, dependency injection |
| 72 | Structural patterns | adapter, facade, decorator, proxy, composite, bridge, flyweight |
| 73 | Behavioral patterns I | strategy, observer, command (+ undo), state, template method, chain of responsibility |
| 74 | Behavioral patterns II | iterator, visitor, mediator, memento, interpreter, null object, specification |
| 75 | Patterns across paradigms, and anti-patterns | how patterns dissolve: closures replace Strategy, sum types replace Visitor, traits and comptime replace Factory; anti-patterns: god object, service locator, singleton abuse, golden hammer, pattern-itis |
| 76 | Application-level patterns | layering inside a service; repository, unit of work, service layer, DTOs; domain events; middleware pipelines; plugin architectures; CQRS at code level |

### Part IX: Concurrency in low-level design

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 77 | Concurrency primitives | threads, mutexes, condition variables, semaphores, atomics; memory-model basics; races, deadlock, livelock, starvation; lock ordering; the GIL and free-threaded Python | reproduce and fix a deadlock and a lost update |
| 78 | Concurrency patterns | producer-consumer and bounded buffers; thread pools; read-write locks; futures/promises; actors; async/await; immutability and message passing for sharing | bounded queue + worker pool with shutdown |
| 79 | Designing thread-safe components | thread-safe LRU cache, rate limiter, connection pool, in-process pub/sub; lock granularity and striping; testing concurrency (stress tests, deterministic schedulers) | thread-safe LRU under a stress test |

### Part X: LLD case studies (machine coding)

Each one is a complete, typed, tested implementation that `verify_books.py`
runs. Curveballs are solved in follow-up sections that show their diffs.

| # | Case study | What it teaches | Zoom pair |
|---|---|---|---|
| 80 | Parking lot | entity modeling, strategy for spot allocation and pricing, extensibility | none |
| 81 | Elevator system | state machine + scheduling strategy, event simulation | none |
| 82 | LRU/LFU cache with TTL | O(1) data-structure design, eviction policy as a strategy, thread safety | ch. 14 |
| 83 | Rate limiter library | pluggable algorithms, clock injection for testing | ch. 44 |
| 84 | Vending machine | State pattern vs transition table | none |
| 85 | Expense sharing (Splitwise-like) | split strategies, balance graph, debt simplification | none |
| 86 | Chess | rich domain modeling, move validation, Command for history | none |
| 87 | Logging framework | chain of responsibility, appenders, formatters, async sink | ch. 32 |
| 88 | In-process pub/sub and message queue | observer at scale, ordering, back-pressure, consumer groups in memory | ch. 18 |
| 89 | Cinema seat booking | seat holds with expiry, concurrency on scarce inventory | ch. 53 |
| 90 | Meeting-room / hotel reservation | interval modeling, conflict detection, policies | none |
| 91 | Ride-hailing dispatch core | matching strategy, trip lifecycle state machine | ch. 51 |
| 92 | Text editor with undo/redo | Command + Memento, piece table, cursor model | roadmap #19 |
| 93 | In-memory KV store with nested transactions | BEGIN/COMMIT/ROLLBACK layering, command parsing | ch. 45, Redis-lite |
| 94 | Task scheduler / job runner | priority queues, cron parsing, retries, cancellation | ch. 56 |
| 95 | Wallet and ledger module | money as a value type, double-entry invariants, idempotency at code level | ch. 52 |
| 96 | File system (in-memory) | Composite, path resolution, permissions | ch. 57 |

### Part XI: Practice and interviews

| # | Chapter | Content |
|---|---|---|
| 97 | The HLD interview | what is assessed at mid/senior/staff level; 45-minute pacing; driving vs collaborating; communicating trade-offs; common failure patterns |
| 98 | The LLD and machine-coding interview | the two formats (whiteboard LLD vs 90-minute working code); pacing; what's graded (modeling, naming, extensibility, tests, concurrency); how to handle curveballs live |
| 99 | Problem bank | 40 HLD + 30 LLD prompts graded by difficulty, each with a must-cover checklist (not a full solution) |
| 100 | Reading papers | how to read a systems paper; annotated GFS, MapReduce, Bigtable, Dynamo, Chubby, ZooKeeper, Kafka, Spanner, Raft, Aurora, TAO, Memcache@FB, Borg, Zanzibar |

### Appendices (in `projects.md` and the index pages)

- **A. Numbers card**: every HLD table on one printable page, dated.
- **B. Pattern card**: every pattern's intent, UML and "don't use when" on one page.
- **C. Decision tables**: which store, which queue, which consistency, which
  pattern.
- **D. Postmortem library**: about 25 public incidents mapped to chapters.
- **E. Glossary**.
- **F. Project catalog** (`projects.md`): all ⭐ projects, mapped to roadmap
  Stage 5 and the §17.1 pattern table.

## 5. Zoom pairs: how the volumes connect

Ten problems appear at both altitudes. Each pair cross-links at the top of
both chapters. The LLD chapter starts from the HLD chapter's box: "the
limiter service from ch. 44 is a fleet of these; here is one of them".

| Problem | HLD | LLD |
|---|---|---|
| Cache | 14 | 82 |
| Rate limiter | 44 | 83 |
| Logging | 32 | 87 |
| Messaging | 18 | 88 |
| Booking | 53 | 89 |
| Ride dispatch | 51 | 91 |
| KV store | 45 | 93 |
| Job scheduler | 56 | 94 |
| Ledger | 52 | 95 |
| Storage | 57 | 96 |

Chapter 61 teaches the move between altitudes on its own: one HLD box is taken
down to modules, interfaces and classes.

## 6. Labs and verification

| Block tag | What it is | How it is checked |
|---|---|---|
| ` ```python ` | HLD simulations; LLD implementations and their tests | `verify_books.py` runs `python3 -I` with a timeout; HLD labs end in `assert`s on the property demonstrated; LLD case studies end in their test functions |
| ` ```python-frag ` | an excerpt of a class shown mid-explanation | not run; the full listing appears later in the chapter and is run |
| ` ```python-nocheck ` | long-running or nondeterministic demos | not run |
| ` ```cpp ` / ` ```rust ` / ` ```zig ` | "In other languages" boxes (Part VIII mostly) | checked with the toolchains the other books already use |
| ` ```sql ` | Postgres labs | optional `--docker` mode against `postgres:17` |
| `labs/NN-*/compose.yaml` | real-system HLD labs | `labs/run.sh NN` brings up, runs a scenario, prints the expected observation |
| ` ```text ` | estimates, UML in text | not run |

- **LLD code standard:** Python 3.13+ with full type hints, `dataclasses`,
  `Protocol`/`ABC` for interfaces, and no third-party packages. The verifier
  also runs `mypy --strict` when mypy is installed, so the types are checked as
  well as the tests.
- **Determinism:** simulations use a seeded RNG and an injected clock, so
  asserts are stable. The Raft, quorum and concurrency labs use **deterministic
  simulation testing** (simulated network, clock and scheduler).
- **Exercises runner** (as in the Vim book), `exercises/practice.py`:
  - *Estimation drills:* numeric answers with tolerance bands.
  - *Spot-the-flaw reviews:* HLD and LLD, multiple choice with explanations.
  - *Machine-coding katas:* `exercises/lld/NN_name/` has a stub, a public test
    suite and hidden curveball suites. `practice.py lld 80` runs the base
    suite, then releases each curveball one at a time and reports how many
    lines your change touched.

## 7. Diagrams

There are about 350 in total. HLD chapters need 3–6 each; LLD chapters need a
class diagram plus sequence and state diagrams.

- Hand-authored **inline SVG** in the Markdown. Python-Markdown passes raw HTML
  through, so the build needs no change. Colors come from CSS variables in
  `guides/assets/guide.css`, so diagrams follow light/dark theme.
- **HLD vocabulary** (defined in ch. 01): client, service (box), store
  (cylinder), queue (pipe), cache (dashed box), sync call (solid arrow), async
  (dashed), failure (red ✕).
- **LLD vocabulary** (defined in ch. 62): standard UML class boxes, the four
  relationship arrows, multiplicity labels, and interface stereotypes. Only the
  UML subset taught in ch. 62 is used.
- Sequence diagrams (Raft, 2PC, TLS, LLD main flows) share one style across
  both volumes.

## 8. Build integration (small, concrete changes)

1. `guides/build_books.py`: add a `"sysdesign"` entry to `BOOKS`
   (`dir="system-design-guide"`, title, accent, blurb). The index page groups
   chapters under "Volume 1: HLD" and "Volume 2: LLD" headings from the part
   markers.
2. `guides/verify_books.py`: add a `python` runner (`python3 -I`, 30 s
   timeout, plus `mypy --strict` if available), and set
   `BLOCK_LANGS["sysdesign"] = ("python", "cpp", "rust", "zig")`.
3. `guides/index.html`: add a hub card. Sibling READMEs get the link.
4. Roadmap §17.1 and §17.2: point the concept checklists and the pattern table
   to chapters, and point the practice method to Parts VI and X and ch. 99.
5. `guides/check_links.py` (new): the link checker described in §9.

## 9. Additional resources and links

`RESOURCES.md` is the master catalog: about 190 links split into general HLD
and LLD resources (books, courses, papers, engineering blogs, postmortem
collections, talks, practice sites, open-source code to read), followed by a
per-part map that becomes each chapter's *Go deeper* section.

**Go deeper tiers** (every chapter uses the same headings, so readers learn
where to look):

| Tier | What goes here | Example (ch. 14, Caching) |
|---|---|---|
| *Start here* | one free, readable explainer to read right after the chapter | AWS Builders' Library on caching challenges |
| *Go deeper* | book chapters and long-form articles | DDIA ch. 5, *Database Internals* ch. on buffer management |
| *Primary sources* | papers, specs, RFCs | "Scaling Memcache at Facebook" (NSDI '13) |
| *In production* (HLD) / *In real code* (LLD) | engineering blogs, postmortems, or source files to read | Redis eviction docs and `evict.c` |
| *Watch* | talks, lectures, course videos | a matching MIT 6.5840 or CMU 15-445 lecture |

**Link policy:**

- Prefer free and stable sources: papers' author or venue PDFs, official docs,
  and engineering blogs. Books link to the publisher or author page. Paywalled
  material is marked 💲.
- Postmortems link to the official write-up, never a news summary.
- Dead links are swapped for the archive.org snapshot, marked "(archived)".
- Each link has a one-line note saying what the reader gets from it and which
  section of the chapter it extends.
- **Link checking:** `guides/check_links.py` (new, stdlib-only) extracts every
  URL from `src/*.md` and `RESOURCES.md`, requests each one with a plain
  client, and reports anything that isn't a 2xx. It runs at each milestone.
  Sites that block automated clients (O'Reilly, ACM, Cloudflare docs,
  Medium) are kept on an allowlist, marked †, and checked manually.

## 10. Sources the explanations are checked against

- **Papers:** the 14 in ch. 100, plus Jepsen analyses, "Metastable Failures in
  Distributed Systems", "The Tail at Scale", "Harvest, Yield, and Scalable
  Tolerant Systems", and Parnas's "On the Criteria To Be Used in Decomposing
  Systems into Modules" (LLD).
- **HLD books:** DDIA (2nd ed.), Vitillo, Petrov, Nygard, Richards & Ford,
  *The Hard Parts*, Khononov, Xu vols. 1–2, and the Google SRE books.
- **LLD books:** Ousterhout, *A Philosophy of Software Design*; GoF; Nystrom,
  *Game Programming Patterns*; Fowler, *Refactoring* and *Patterns of
  Enterprise Application Architecture*; Freeman & Robson, *Head First Design
  Patterns*; Wlaschin, *Domain Modeling Made Functional*; Feathers, *Working
  Effectively with Legacy Code*; Goetz, *Java Concurrency in Practice* (for
  the concurrency patterns, which apply beyond Java).
- **Docs:** Postgres, Kafka, DynamoDB, Cassandra, etcd, Envoy, and the AWS
  Builders' Library.
- **Postmortems:** the official write-ups only.

Every number in the HLD tables cites its source and year.

## 11. Writing order and milestones

The two volumes are independent, so they can be written alternately. Each
milestone ships a usable slice.

| Milestone | Contents | Why this order |
|---|---|---|
| M0: Scaffolding | build/verify changes, both chapter templates, SVG vocabularies, `estimate.py`, exercises runner with the kata harness, `check_links.py` | everything depends on it |
| M1: HLD core | ch. 01–04, 10, 14, case study 43 | the full HLD loop end to end |
| M2: LLD core | ch. 61–64, 73, case studies 80 and 82 | the full LLD loop end to end; 82 is the first zoom pair with ch. 14 |
| M3: Data | ch. 07–09, 15–17 | deepest HLD material, unlocks most case studies |
| M4: LLD principles and patterns | ch. 65–76, case studies 81, 84, 86 | |
| M5: Moving data | ch. 18–23, case studies 44–48, and their zoom pairs 83, 87, 88 | |
| M6: Distributed theory | ch. 24–29; case study 45 and zoom pair 93 | lines up with the roadmap's Raft KV and Redis-lite |
| M7: Concurrency LLD | ch. 77–79, case studies 89, 92, 94 | |
| M8: Reliability | ch. 30–36 | |
| M9: Architecture | ch. 37–42 | lines up with roadmap Phase 8 |
| M10: Remaining case studies | 49–60, 85, 90, 91, 95, 96 | |
| M11: Practice and polish | ch. 97–100, appendices, full verify pass, cross-link audit | |

Part I (ch. 05–06) and ch. 69 (data-oriented design) can be written whenever
they fit. They are self-contained.

## 12. Decisions to confirm before writing

| Decision | Recommendation | Alternative |
|---|---|---|
| Lab and LLD language | **Python 3.13 with strict typing**: readable, verifiable, the common interview language; Part VIII adds C++/Rust/Zig idiom boxes | **C++**: the classic OOP/GoF language and already verified by the C++ book; heavier to read for case studies |
| One book or two | **One book, two volumes**: shared foundations (ch. 01–02), zoom pairs and one index | two separate books (`sysdesign-hld`, `sysdesign-lld`); simpler to navigate but the cross-links get weaker |
| Real-system labs | **Docker Compose, optional** | skip them; that loses the "watch Postgres do write skew" moments |
| Scope | **All 100 chapters, shipped part by part** | an interview-focused cut of about 60 chapters: drop Part I, ch. 35–36, 69, and half the case studies |
| Title | *System Design from First Principles: HLD and LLD* | *Designing Systems: From Services to Classes* |
