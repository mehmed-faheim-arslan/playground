# System Design from First Principles: plan

Status: **plan, nothing written yet.** This file is the blueprint for the fifth
book in `guides/`. Once the book exists, the README replaces this file.

The book covers the whole of roadmap §17.2 (System design and software
architecture). It also covers the parts of §17.3 (reliability) and §17.4
(security) that bear on architecture, and it puts DDIA's ideas into practice
before the Stage 5 projects (Redis-lite, Bitcask, NATS-lite, Raft KV, load
balancer, rate limiter) need them.

---

## 1. What "comprehensive and well explained" means here

Most system-design material falls into one of two kinds. Interview books
(Xu, Grokking) show *what* the boxes are but not *why* they behave the way they
do. Theory books (DDIA, Database Internals) explain *why* but never make you
draw the boxes under a time limit. This book does both, and it adds a third
leg the other two lack: **you run every claim**.

The book holds to five principles:

1. **Mechanism before name.** Every building block is derived from a problem
   you can feel. Example: a single server falls over at a load you calculated,
   so you add the next piece. "Use Kafka" is never an answer until the reader
   can say what a partitioned, replicated, append-only log buys them and what
   it costs.
2. **Numbers everywhere.** Every chapter states the latency, throughput and
   cost figures that decide its trade-offs. Estimation is a skill used in every
   chapter, not a single chapter.
3. **Trade-offs in a fixed format.** Every design choice is written as
   **Solves / Worsens / Switch when**. The reader learns that there are no
   best practices, only choices that fit or don't fit a set of constraints.
4. **Failure is the default.** Every chapter has a "How it breaks" section
   with real postmortems (AWS us-east-1 2021, Cloudflare 2019 regex,
   GitHub 2018 split-brain, Roblox 2021 Consul, Facebook 2021 BGP, CrowdStrike
   2024, and others).
5. **Runnable labs.** Concepts get stdlib-only Python simulations that
   `verify_books.py` checks. Real-system behavior (replication lag, isolation
   anomalies, consumer rebalances) gets Docker Compose labs against Postgres,
   Redis, Kafka/Redpanda, nginx/HAProxy, and Toxiproxy for fault injection.

## 2. Reader and prerequisites

- The reader is a C/systems programmer working through the roadmap. They know
  processes, sockets, files and threads at the C level, and they have not
  operated a distributed system.
- The book assumes nothing about web backends. Part I builds the single-machine
  ground (networking, the server process, storage engines) that interview books
  skip.
- The book can be read once DDIA is in progress (roadmap Phase 6–7). Each
  chapter has a *Read alongside* box pointing to DDIA, Vitillo, Petrov and
  Nygard chapters.

## 3. Chapter template

Every chapter in Parts I–V follows the same skeleton so the reader knows where
to look:

```
# NN. Title
:::why  the problem that forces this chapter to exist (1 paragraph, concrete)
## The problem, felt             a scenario with numbers where the naive design breaks
## Mental model                  one diagram + one sentence the reader can redraw from memory
## How it works                  mechanism from first principles, built up in steps
## The numbers                   table of latencies/throughputs/limits that drive decisions
## Design choices                each as  Solves / Worsens / Switch when
## How it breaks                 failure modes + 1–2 real postmortems, with timeline
## In real systems               how Postgres / DynamoDB / Kafka / Cassandra / etc. actually do it
## Lab                           runnable simulation (python) and/or compose lab
## Checklist                     "you understand this chapter if you can…" (5–8 items)
## Read alongside                exact chapters of DDIA, Vitillo, Petrov, papers
## Exercises & Projects
### Drills                       10-minute recall/estimation questions, answers folded
### Exercises                    design/analysis problems, worked solutions folded
### ⭐ Project: …                 build or design-doc task, tied to roadmap Stage 5 where possible
```

Callouts reuse the existing ones: `:::why`, `:::watch` (traps), `:::tip`, and
`:::std` (industry standard, e.g. "Postgres default isolation is READ
COMMITTED").

## 4. Table of contents

There are 8 parts and 63 chapters: 42 concept chapters, 18 case studies and 3
practice chapters. Estimates assume about 4–7k words a chapter, so the book
runs to roughly 300k words. That is long on purpose:
"comprehensive" was the brief. Parts can ship one at a time.

### Part 0: How to think about systems

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 01 | Foreword: what system design is | design as constraint satisfaction; the GUIDE loop (clarify → estimate → design → trade-offs → stress-test → iterate); how to use the book | none |
| 02 | Requirements and quality attributes | functional vs non-functional; the "-ilities"; availability nines and what they cost; SLI/SLO/SLA first contact; scoping and explicit out-of-scope | write NFRs for 3 vague prompts |
| 03 | Estimation | latency numbers (2026 edition: NVMe, 100/400 GbE, cross-region RTTs); powers of two; QPS/storage/bandwidth math; peak vs average; Fermi technique; error bars | `estimate.py` calculator plus 20 graded drills |
| 04 | Queueing and tail latency | Little's Law; utilization and the hockey stick (M/M/1, M/M/c intuition); why the mean lies; p99/p999; fan-out amplifies tails; coordinated omission | discrete-event simulator: watch latency explode at 80% utilization; fan-out tail demo |

### Part I: One machine, deeply

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 05 | The network for system designers | TCP handshake/slow start/head-of-line; TLS 1.3 cost; HTTP/1.1 vs 2 vs 3 (QUIC); keep-alive and connection pooling; NAT, ports, ephemeral port exhaustion; bandwidth-delay product | measure handshake RTTs with `curl -w`; pool vs no-pool benchmark |
| 06 | Anatomy of a server process | threads vs event loops vs async; C10K→C10M; epoll/io_uring; blocking in the wrong place; GC pauses; context switches; where a request's time goes | toy servers: thread-per-conn vs `selectors` loop under load |
| 07 | Storage on one machine | page cache, fsync and the durability lie; WAL; B-trees vs LSM trees; write/read/space amplification; compaction; bloom filters; SSD behavior | mini LSM tree with WAL and bloom filter (feeds Bitcask, roadmap #17) |
| 08 | Indexes and query execution | B-tree, hash, composite, covering, partial, inverted, geospatial; how a planner picks; N+1; why `OFFSET` is slow | Postgres `EXPLAIN ANALYZE` lab on 10M rows |
| 09 | Transactions and isolation | ACID taken apart; read committed, snapshot/MVCC, serializable (2PL, SSI); anomalies: dirty read, lost update, write skew, phantom; `SELECT … FOR UPDATE`; optimistic concurrency | reproduce every anomaly against real Postgres with two psql sessions |

### Part II: Building blocks

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 10 | The scaling path | the evolution from 1 box: split DB → replicas → cache → CDN → stateless tier → queue → shard → multi-region; how to find the *next* bottleneck instead of memorizing a diagram | "what breaks first" exercises at 10× steps |
| 11 | Load balancing and proxies | L4 vs L7; algorithms (RR, least-conn, P2C, consistent hash, EWMA); health checks; connection draining; sticky sessions and why to avoid them; TLS termination; reverse proxies; API gateways | HAProxy/nginx compose lab; P2C vs RR simulation |
| 12 | DNS, anycast and the edge | resolution path; TTLs and propagation; GeoDNS and latency routing; anycast; DNS as failover (and its limits) | `dig +trace`; TTL failover timing |
| 13 | CDNs and content delivery | pull vs push; cache keys; Cache-Control; origin shield; purge; signed URLs; video segment delivery; edge compute | header-driven caching with nginx as a mini-CDN |
| 14 | Caching | where caches live; cache-aside/read-through/write-through/write-back; TTL vs explicit invalidation; LRU/LFU/W-TinyLFU; stampede (locks, early refresh, request coalescing); penetration; hot keys; the consistency cost | stampede simulation; LRU vs W-TinyLFU hit-rate on a Zipf trace |
| 15 | Choosing a data store | relational, KV, document, wide-column, graph, time-series, search, vector; decide by access pattern; data modeling per store (single-table DynamoDB design); polyglot persistence and its cost | model one domain three ways |
| 16 | Replication | single-leader, multi-leader, leaderless; sync vs async; replication lag anomalies (read-your-writes, monotonic reads); failover and split brain; quorums R+W>N; sloppy quorum, hinted handoff, read repair, anti-entropy with Merkle trees | Postgres streaming-replica lag lab; quorum simulator with partitions |
| 17 | Partitioning and sharding | key-range vs hash; consistent hashing and virtual nodes; rendezvous hashing; hot partitions and key salting; secondary indexes (local vs global); rebalancing; resharding live | consistent-hash distribution and churn simulator |
| 18 | Messaging: queues vs logs | point-to-point vs pub/sub; queue (RabbitMQ/SQS) vs log (Kafka); partitions, consumer groups, offsets; ordering scope; delivery semantics; DLQs; backpressure | Redpanda compose lab: rebalance, lag, reorder; at-least-once dedup |
| 19 | Stream and batch processing | MapReduce → Spark; stream processing (windows, watermarks, late data, state); exactly-once in Flink/Kafka Streams; lambda vs kappa | word count batch vs tumbling-window stream in pure Python |
| 20 | Blob and object storage | S3 model; multipart/resumable upload; presigned URLs; erasure coding vs replication; tiering; metadata vs data plane | MinIO compose lab; erasure coding by hand (XOR parity) |
| 21 | Search | inverted index; tokenization; TF-IDF/BM25; sharding and replicas; near-real-time refresh; typeahead with tries; vector/hybrid search for RAG | build a BM25 inverted index and trie autocomplete |
| 22 | IDs, counters and rate limiters | UUIDv4/v7, ULID, Snowflake, ticket servers, clock-skew issues; sharded counters, HyperLogLog, count-min sketch; token bucket, leaky bucket, fixed/sliding window, distributed rate limiting with Redis | implement all four limiters; HLL accuracy vs memory |
| 23 | Jobs and scheduling | job queues, leasing and visibility timeouts; distributed cron; delayed jobs; priorities and fairness; durable workflows (Temporal model) | lease-based worker pool with crash recovery |

### Part III: Distributed systems theory, made practical

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 24 | Why distributed is hard | the eight fallacies; partial failure; crash/omission/Byzantine models; gray failure; the impossibility of detecting failure vs slowness | none (concepts plus postmortems) |
| 25 | Time and order | clock drift, NTP, leap smearing; Lamport clocks; vector clocks; hybrid logical clocks; TrueTime; why "last write wins" loses data | vector clock simulation showing concurrent writes |
| 26 | Consistency models | linearizable, sequential, causal, PRAM, eventual; session guarantees; CAP stated precisely; PACELC; how to choose per operation | Jepsen-style history checker on a toy register |
| 27 | Consensus | the problem; FLP intuition; Raft (election, log replication, safety, membership change); Paxos in one page; leases and fencing tokens; etcd/ZooKeeper as coordination services | deterministic-simulation Raft (feeds roadmap Raft KV) |
| 28 | Distributed transactions | 2PC and its blocking problem; 3PC (why not); sagas (orchestrated vs choreographed, compensations); outbox; idempotency keys; "exactly once" = at-least-once + dedup; Spanner/Calvin briefly | saga with compensations plus an outbox relay |
| 29 | Conflict-free replication | multi-leader conflicts; CRDTs (G-counter, OR-set, LWW, sequence CRDTs); local-first software | OR-set and RGA, property-tested for convergence |

### Part IV: Reliability, operations and safety

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 30 | Resilience patterns | timeouts (and choosing them); retries with exponential backoff and jitter; retry budgets; circuit breakers; bulkheads; hedged requests; graceful degradation; static stability | retry storm simulation: without jitter, with jitter, with a budget |
| 31 | Overload | backpressure; load shedding; admission control; adaptive concurrency (Little's-law limiters); metastable failures; queue discipline (LIFO under overload) | metastable failure reproduction and fix |
| 32 | Observability | metrics, logs, traces; RED/USE; cardinality; sampling; structured logs and correlation IDs; OpenTelemetry; SLOs, error budgets, burn-rate alerts | instrument a compose app with OTel, Prometheus and Grafana |
| 33 | Change safety | deploy strategies (rolling, blue/green, canary); feature flags; zero-downtime schema migrations (expand/contract); backward/forward compatibility; config as a deploy; rollback that works | expand/contract migration on live Postgres under load |
| 34 | Multi-region and disaster recovery | RPO/RTO; backup vs replication; active-passive vs active-active; cell-based architecture; blast radius; data residency; failover drills | Toxiproxy region partition with a failover runbook |
| 35 | Security architecture | trust boundaries; authn (sessions, JWT, OAuth2/OIDC); authz (RBAC/ABAC/ReBAC, Zanzibar); mTLS and zero trust; secrets management; multi-tenancy isolation; abuse prevention; encryption at rest/in transit; threat modeling (STRIDE) | threat-model one of the Part VI designs |
| 36 | Cost and efficiency | unit economics; the cost of a request; egress traps; reserved vs spot; storage tiering; when to buy vs build; capacity planning | cost model spreadsheet for a case study |

### Part V: Architecture and organizations

| # | Chapter | Key content | Lab |
|---|---|---|---|
| 37 | Architecture styles | layered, hexagonal, modular monolith, microservices, event-driven, pipes and filters, microkernel, serverless, space-based; when each one is wrong | none |
| 38 | Decomposition and domain-driven design | bounded contexts, context maps, aggregates as consistency boundaries; service granularity forces; Conway's law and the inverse maneuver; distributed monolith smell | event-storm a domain; draw a context map |
| 39 | Service communication | sync vs async; service discovery; service mesh; API gateway and BFF; chatty-call costs; data ownership (no shared DB) | none |
| 40 | API design | REST resource modeling; gRPC and protobuf; GraphQL and its N+1; WebSocket/SSE/long-poll; pagination (cursor vs offset); idempotency keys; versioning; error contracts; webhooks | design and review an API with a rubric |
| 41 | Data movement and evolution | CDC (Debezium model); event sourcing; CQRS; materialized views; schema evolution rules for protobuf/Avro/JSON; data contracts | CDC from the Postgres WAL into a projection |
| 42 | Documenting and evaluating architecture | C4 diagrams; ADRs; design docs and RFCs; ATAM-style trade-off analysis; fitness functions; arc42 | write an ADR and C4 set for a past project |

### Part VI: Case studies

Each case study runs the **full method** at length: requirements, estimates,
API, data model, high-level diagram, two deep dives, bottlenecks at 10× and
100×, failure modes, and "what I'd change if…". Each ends with *Curveballs*:
constraint changes to redesign against.

| # | Case study | The hard part it teaches |
|---|---|---|
| 43 | URL shortener and pastebin | ID generation, read-heavy caching, abuse |
| 44 | Distributed rate limiter | global vs local limits, Redis atomicity, fail-open vs fail-closed |
| 45 | Distributed key-value store (Dynamo-style) | partitioning + quorums + anti-entropy, all together |
| 46 | Chat system (1:1, groups, presence) | connection fan-out, ordering, delivery receipts, offline sync |
| 47 | News feed and timeline | fan-out on write vs read, celebrity problem, ranking pipeline |
| 48 | Notification system | multi-channel delivery, dedup, user preferences, retries at scale |
| 49 | Web crawler | politeness, URL frontier, dedup at billions, traps |
| 50 | Video upload and streaming | transcoding pipeline, ABR/HLS, CDN economics |
| 51 | Ride sharing and proximity search | geohash/S2/quadtree, high-write location updates, matching |
| 52 | Payments and ledger | double-entry, idempotency, reconciliation, exactly-once money |
| 53 | Ticketing and booking (flash sale) | contention on scarce inventory, queues, oversell prevention |
| 54 | Collaborative document editor | OT vs CRDT, presence, offline, snapshotting |
| 55 | Metrics and monitoring system | time-series storage, downsampling, high-cardinality ingest |
| 56 | Distributed job scheduler | leasing, exactly-once-ish execution, cron at scale |
| 57 | Object store (S3-like) | metadata service, placement, erasure coding, durability math |
| 58 | Search autocomplete | trie sharding, ranking, freshness |
| 59 | Stock exchange / matching engine | single-threaded determinism, sequencers, low-latency replication |
| 60 | LLM inference serving | GPU batching (continuous batching), KV-cache, token streaming, routing by model/context, cost per token |

### Part VII: Practice and interviews

| # | Chapter | Content |
|---|---|---|
| 61 | The interview, deconstructed | what is assessed per level (mid/senior/staff); 45-min pacing; driving vs collaborating; communicating trade-offs; common failure patterns |
| 62 | Problem bank | 40 extra prompts graded by difficulty, each with a checklist of what a strong answer must cover (not a full solution) |
| 63 | Reading papers | how to read a systems paper; annotated summaries: GFS, MapReduce, Bigtable, Dynamo, Chubby, ZooKeeper, Kafka, Spanner, Raft, Aurora, TAO, Memcache@FB, Borg, Zanzibar |

### Appendices (in `projects.md` and the index pages)

- **A. Numbers card**: every table from the book on one printable page.
- **B. Decision tables**: "which store / which queue / which consistency" flowcharts.
- **C. Postmortem library**: about 25 public incidents, each mapped to its chapter.
- **D. Glossary**.
- **E. Project catalog** (`projects.md`): all ⭐ projects, mapped to roadmap Stage 5.

## 5. Labs and verification

The other books check their code with real compilers. This book needs its own
form of "verified":

| Block tag | What it is | How it is checked |
|---|---|---|
| ` ```python ` | stdlib-only simulations and models (queueing sim, consistent hashing, Raft sim, limiters, CRDTs…) | `verify_books.py` runs `python3 -I` with a timeout; each lab ends in `assert`s on the property it demonstrates (e.g. "p99 > 10× p50 at ρ=0.9") |
| ` ```python-nocheck ` | long-running or nondeterministic demos | not run |
| ` ```sql ` | Postgres labs (isolation anomalies, EXPLAIN) | optional `--docker` mode runs them against `postgres:17` in a throwaway container |
| ` ```yaml ` compose files in `labs/NN-*/` | real-system labs | `labs/run.sh NN` brings up, runs a scripted scenario, prints the expected observation; CI-optional |
| ` ```text ` | estimates and diagrams | not run |

The Python simulations are deterministic (seeded RNG) so the asserts are
stable. The Raft and quorum labs use the **deterministic simulation testing**
pattern (simulated network and clock), which roadmap §12 also wants for the
Raft KV project.

**Exercises runner** (as in the Vim book): `exercises/practice.py` serves
estimation drills with numeric answers and tolerance bands, plus
"spot-the-flaw" design reviews (multiple choice with explanations). It records
scores locally.

## 6. Diagrams

System design is visual, so each chapter needs 3–6 diagrams, roughly 250 in
total.

- Hand-authored **inline SVG** inside the Markdown. Python-Markdown passes raw
  HTML through, so `build_books.py` needs no changes for this.
- Colors come from CSS variables in `guides/assets/guide.css`, so diagrams
  follow light/dark theme like the rest of the book.
- One fixed visual vocabulary, defined in chapter 1 and reused everywhere:
  client, service (box), store (cylinder), queue (pipe), cache (dashed box),
  sync call (solid arrow), async (dashed), failure (red ✕).
- Sequence diagrams for protocols (Raft, 2PC, sagas, TLS) use the same SVG
  style.

## 7. Build integration (small, concrete changes)

1. `guides/build_books.py`: add a `"sysdesign"` entry to `BOOKS`
   (`dir="system-design-guide"`, title, accent color, blurb).
2. `guides/verify_books.py`: add a `python` runner (`python3 -I x.py`, 30 s
   timeout) and set `BLOCK_LANGS["sysdesign"] = ("python",)`.
3. `guides/index.html`: add a hub card. Sibling READMEs get the link.
4. Roadmap §17.2: point the concept checklist to chapters, and point the
   "practice method" to Part VI and chapter 62.

## 8. Sources the explanations are checked against

The book uses primary sources first, then the roadmap's books:

- Papers: the 14 in chapter 63, plus Jepsen analyses, "Metastable Failures in
  Distributed Systems" (2021), "The Tail at Scale" (Dean & Barroso),
  "Harvest, Yield, and Scalable Tolerant Systems", Bailis et al. on HATs.
- Books: DDIA (2nd ed.), Vitillo, Petrov, Nygard, Richards & Ford, *The Hard
  Parts*, Khononov, Xu vols. 1–2, Google SRE book + workbook.
- Docs: Postgres, Kafka, DynamoDB, Cassandra, etcd, Envoy, and the AWS Builders'
  Library (timeouts/retries/jitter, static stability, shuffle sharding).
- Postmortems: the official write-ups only.

Every number in "The numbers" tables cites its source and year. The numbers
card (Appendix A) is dated, because hardware figures go stale.

## 9. Writing order and milestones

The order front-loads the chapters that every later chapter depends on, and it
puts out a usable slice early.

| Milestone | Contents | Why this order |
|---|---|---|
| M0: Scaffolding | build/verify changes, chapter template, SVG vocabulary, `estimate.py`, exercises runner skeleton | everything else depends on it |
| M1: Core method | ch. 01–04, 10, 14, and case study 43 (URL shortener) | the smallest slice that teaches the full loop end to end |
| M2: Data | ch. 07–09, 15–17 | the deepest material, and it unlocks most case studies |
| M3: Moving data | ch. 18–23, case studies 44–48 | building blocks plus the classic interview set |
| M4: Distributed theory | ch. 24–29, case study 45 rewritten with it | lines up with the roadmap's Raft KV |
| M5: Reliability | ch. 30–36 | |
| M6: Architecture | ch. 37–42 | lines up with roadmap Phase 8 reading |
| M7: Remaining case studies | 49–60 | |
| M8: Practice and polish | ch. 61–63, appendices, glossary, full verify pass, cross-link audit | |

Part I (ch. 05–06) can be written whenever it fits. It is foundational but
self-contained.

## 10. Decisions to confirm before writing

| Decision | Recommendation | Alternative |
|---|---|---|
| Lab language | **Python stdlib**: short, readable, verifiable, and the concept matters more than the speed | Rust/Zig to match the other books; slower to write and read, and the Stage 5 projects already cover building in those languages |
| Real-system labs | **Docker Compose, optional**: the book reads fine without running them | skip them; that loses the "watch Postgres do write skew" moments, which are the best teaching in the book |
| Scope | **All 63 chapters, shipped part by part** | cut Part I and ch. 35–36 for a ~45-chapter book that leans on interview prep |
| Book title | *System Design from First Principles* | *Designing Systems: A Practical Guide* (matches the Vim book's naming) |
