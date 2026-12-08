# Resources catalog

This is the seed list for every chapter's **Go deeper** section and for
Appendix G. Each link appears here once, tagged with the chapters that use it.
Chapters copy the links they need. `check_links.py` re-checks every URL in
`src/` (see PLAN §8).

**Tiers** (a chapter's Go deeper section uses at least four of them):

| Tag | Tier | Meaning |
|---|---|---|
| 🟢 | Start | gentle intro, under an hour |
| 📘 | Core | the main book chapter or long-form source to read next |
| 📄 | Primary | the original paper, spec or official design doc |
| 🔧 | Code | real source code worth reading, with the file to start at |
| 🎥 | Watch | lecture or talk |
| 🧪 | Practice | problems, labs, interactive tools |
| 💥 | Incident | official postmortem |

Book entries link to the publisher or author page. Links marked † returned
403 (bot protection) or timed out on the 2026-12-08 automated check and need
a manual check in a browser; every other link returned HTTP 200.

---

# Volume 1: High-Level Design

## Cross-cutting (use throughout Volume 1)

| Resource | Tier | Chapters |
|---|---|---|
| [Designing Data-Intensive Applications, Kleppmann](https://dataintensive.net/) | 📘 | 07–09, 14–19, 24–29, 41 |
| [Understanding Distributed Systems, Vitillo](https://understandingdistributed.systems/) | 🟢📘 | 05, 10–18, 24–34 |
| [Database Internals, Petrov](https://www.databass.dev/) | 📘 | 07–09, 16–17, 27 |
| [Google SRE books (SRE, Workbook, Building Secure & Reliable Systems), free online](https://sre.google/books/) | 📘 | 02, 30–35 |
| [AWS Builders' Library](https://aws.amazon.com/builders-library/) | 📘 | 11, 22, 30–34 |
| [System Design Primer](https://github.com/donnemartin/system-design-primer) | 🟢🧪 | 10–23, 43–60 |
| [ByteByteGo (Xu, System Design Interview vols. 1–2)](https://bytebytego.com/) | 🟢🧪 | 43–60, 97 |
| [MIT 6.5840 Distributed Systems (lectures + Raft labs)](https://pdos.csail.mit.edu/6.824/) | 🎥🧪 | 24–29 |
| [Kleppmann, Concurrent and Distributed Systems lecture notes (Cambridge)](https://www.cl.cam.ac.uk/teaching/2122/ConcDisSys/dist-sys-notes.pdf) | 📘 | 24–28 |
| [CMU 15-445 Database Systems](https://15445.courses.cs.cmu.edu/) | 🎥🧪 | 07–09, 15 |
| [CMU 15-721 Advanced Database Systems](https://15721.courses.cs.cmu.edu/) | 🎥 | 07–09, 19 |
| [Papers We Love](https://github.com/papers-we-love/papers-we-love) | 📄 | 100 |
| [Marc Brooker's blog](https://brooker.co.za/blog/) | 📘 | 04, 22, 26, 30–31 |
| [Murat Demirbas, Metadata blog (paper reviews)](https://muratbuffalo.blogspot.com/) | 📘 | 24–29, 100 |
| [Dan Luu's post-mortem collection](https://github.com/danluu/post-mortems) | 💥 | every "How it breaks" |

## Part 0: How to think about systems (01–04)

| Resource | Tier | Chapters |
|---|---|---|
| [Latency numbers every programmer should know](https://gist.github.com/jboner/2841832) | 🟢 | 03 |
| [Interactive latency numbers by year](https://colin-scott.github.io/personal_website/research/interactive_latency.html) | 🧪 | 03 |
| [SRE book: Service Level Objectives](https://sre.google/sre-book/service-level-objectives/) | 📘 | 02 |
| [SRE book: Embracing Risk (the cost of nines)](https://sre.google/sre-book/embracing-risk/) | 📘 | 02 |
| [Dean & Barroso, The Tail at Scale](https://research.google/pubs/the-tail-at-scale/) | 📄 | 04 |
| [Gil Tene, How NOT to Measure Latency (coordinated omission)](https://www.youtube.com/watch?v=lJ8ydIuPFeU) | 🎥 | 04 |
| [Brooker, Latency sneaks up on you](https://brooker.co.za/blog/2021/08/05/utilization.html) | 🟢 | 04 |

## Part I: One machine, deeply (05–09)

| Resource | Tier | Chapters |
|---|---|---|
| [High Performance Browser Networking, Grigorik (free online)](https://hpbn.co/) | 📘 | 05 |
| [Beej's Guide to Network Programming](https://beej.us/guide/bgnet/) | 🟢 | 05–06 |
| [RFC 9000: QUIC](https://www.rfc-editor.org/rfc/rfc9000) | 📄 | 05 |
| [RFC 8446: TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446) | 📄 | 05 |
| [The C10K problem, Kegel](http://www.kegel.com/c10k.html) | 🟢📄 | 06 |
| [Lord of the io_uring](https://unixism.net/loti/) | 📘 | 06 |
| [LevelDB implementation notes](https://github.com/google/leveldb/blob/main/doc/impl.md) | 🔧 | 07 |
| [O'Neil et al., The Log-Structured Merge-Tree (1996)](https://www.cs.umb.edu/~poneil/lsmtree.pdf) | 📄 | 07 |
| [Bitcask paper](https://riak.com/assets/bitcask-intro.pdf) | 📄 | 07 (roadmap #17) |
| [Files are hard, Dan Luu (fsync and durability)](https://danluu.com/file-consistency/) | 📘 | 07 |
| [Use The Index, Luke](https://use-the-index-luke.com/) | 📘🧪 | 08 |
| [PostgreSQL docs: Using EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html) | 📄 | 08 |
| [PostgreSQL docs: Concurrency Control (MVCC)](https://www.postgresql.org/docs/current/mvcc.html) | 📄 | 09 |
| [Berenson et al., A Critique of ANSI SQL Isolation Levels](https://arxiv.org/abs/cs/0701157) | 📄 | 09 |
| [Ports & Grittner, Serializable Snapshot Isolation in PostgreSQL](https://arxiv.org/abs/1208.4179) | 📄 | 09 |
| [Hermitage: isolation levels tested across databases](https://github.com/ept/hermitage) | 🧪 | 09 |
| [PostgreSQL heap access code (tuple visibility)](https://github.com/postgres/postgres/tree/master/src/backend/access/heap) | 🔧 | 09 |

## Part II: Building blocks (10–23)

| Resource | Tier | Chapters |
|---|---|---|
| [HAProxy configuration manual](https://docs.haproxy.org/) | 📄 | 11 |
| [Mitzenmacher, The Power of Two Choices in Randomized Load Balancing](https://www.eecs.harvard.edu/~michaelm/postscripts/tpds2001.pdf) | 📄 | 11 |
| [Envoy docs: load balancing](https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/load_balancing/load_balancing) | 📄 | 11 |
| [Cloudflare Learning Center: DNS](https://www.cloudflare.com/learning/dns/what-is-dns/) † | 🟢 | 12 |
| [Cloudflare Learning Center: CDN](https://www.cloudflare.com/learning/cdn/what-is-a-cdn/) † | 🟢 | 13 |
| [MDN: HTTP caching](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching) | 📄 | 13 |
| [Nishtala et al., Scaling Memcache at Facebook](https://www.usenix.org/system/files/conference/nsdi13/nsdi13-final170_update.pdf) | 📄 | 14 |
| [Caffeine wiki: W-TinyLFU efficiency](https://github.com/ben-manes/caffeine/wiki/Efficiency) | 📘🔧 | 14 |
| [Redis dict.c (incremental rehashing)](https://github.com/redis/redis/blob/unstable/src/dict.c) | 🔧 | 14, 93 |
| [DynamoDB best practices (single-table design)](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html) | 📄 | 15, 17 |
| [DeCandia et al., Dynamo: Amazon's Highly Available Key-value Store](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf) | 📄 | 16–17, 45 |
| [Karger et al., Consistent Hashing and Random Trees](https://www.cs.princeton.edu/courses/archive/fall09/cos518/papers/chash.pdf) | 📄 | 17 |
| [Kafka docs: Design](https://kafka.apache.org/documentation/#design) | 📄 | 18 |
| [Kreps, The Log: what every software engineer should know](https://web.archive.org/web/2024/https://engineering.linkedin.com/distributed-systems/log-what-every-software-engineer-should-know-about-real-time-datas-unifying) (archived) | 📘 | 18, 41 |
| [Enterprise Integration Patterns catalog](https://www.enterpriseintegrationpatterns.com/patterns/messaging/) | 📘 | 18 |
| [Dean & Ghemawat, MapReduce](https://static.googleusercontent.com/media/research.google.com/en//archive/mapreduce-osdi04.pdf) | 📄 | 19 |
| [Akidau, Streaming 101 / 102](https://www.oreilly.com/radar/the-world-beyond-batch-streaming-101/) | 📘 | 19 |
| [Akidau et al., The Dataflow Model](https://research.google/pubs/the-dataflow-model-a-practical-approach-to-balancing-correctness-latency-and-cost-in-massive-scale-unbounded-out-of-order-data-processing/) | 📄 | 19 |
| [Ghemawat et al., The Google File System](https://static.googleusercontent.com/media/research.google.com/en//archive/gfs-sosp2003.pdf) | 📄 | 20, 57 |
| [Amazon S3 user guide](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) | 📄 | 20, 57 |
| [Manning et al., Introduction to Information Retrieval (free online)](https://nlp.stanford.edu/IR-book/) † | 📘 | 21, 58 |
| [Lucene source](https://github.com/apache/lucene) | 🔧 | 21 |
| [Twitter Snowflake (original 2010 source)](https://github.com/twitter-archive/snowflake/tree/snowflake-2010) | 📄 | 22 |
| [RFC 9562: UUIDs (incl. v7)](https://www.rfc-editor.org/rfc/rfc9562) | 📄 | 22 |
| [Flajolet et al., HyperLogLog](https://algo.inria.fr/flajolet/Publications/FlFuGaMe07.pdf) | 📄 | 22 |
| [Stripe, Scaling your API with rate limiters](https://stripe.com/blog/rate-limiters) | 📘 | 22, 44 |
| [Temporal docs: workflows](https://docs.temporal.io/workflows) | 📄 | 23, 56 |

## Part III: Distributed systems theory (24–29)

| Resource | Tier | Chapters |
|---|---|---|
| [Distributed systems for fun and profit, Takada (free)](http://book.mixu.net/distsys/) | 🟢 | 24–27 |
| [Fallacies of distributed computing](https://en.wikipedia.org/wiki/Fallacies_of_distributed_computing) | 🟢 | 24 |
| [Huang et al., Gray Failure](https://www.microsoft.com/en-us/research/publication/gray-failure-achilles-heel-cloud-scale-systems/) | 📄 | 24 |
| [Lamport, Time, Clocks, and the Ordering of Events](https://lamport.azurewebsites.net/pubs/time-clocks.pdf) | 📄 | 25 |
| [Kulkarni et al., Hybrid Logical Clocks](https://cse.buffalo.edu/tech-reports/2014-04.pdf) | 📄 | 25 |
| [Corbett et al., Spanner (TrueTime)](https://static.googleusercontent.com/media/research.google.com/en//archive/spanner-osdi2012.pdf) | 📄 | 25, 28 |
| [Jepsen: consistency models map](https://jepsen.io/consistency) | 📘 | 26 |
| [Jepsen analyses](https://jepsen.io/analyses) | 💥🧪 | 26–28 |
| [Gilbert & Lynch, Brewer's Conjecture (CAP proof)](https://users.ece.cmu.edu/~adrian/731-sp04/readings/GL-cap.pdf) | 📄 | 26 |
| [Abadi, Consistency Tradeoffs in Modern Distributed Database System Design (PACELC)](https://www.cs.umd.edu/~abadi/papers/abadi-pacelc.pdf) | 📄 | 26 |
| [Kleppmann, Please stop calling databases CP or AP](https://martin.kleppmann.com/2015/05/11/please-stop-calling-databases-cp-or-ap.html) | 🟢 | 26 |
| [Raft website (paper, visualization, implementations)](https://raft.github.io/) | 📄🧪 | 27 |
| [The Secret Lives of Data: Raft, animated](https://thesecretlivesofdata.com/raft/) | 🟢 | 27 |
| [Lamport, Paxos Made Simple](https://lamport.azurewebsites.net/pubs/paxos-simple.pdf) | 📄 | 27 |
| [Kleppmann, How to do distributed locking (fencing tokens)](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html) | 📘 | 27 |
| [etcd-io/raft (production Raft library)](https://github.com/etcd-io/raft) | 🔧 | 27 |
| [Hunt et al., ZooKeeper](https://www.usenix.org/legacy/event/atc10/tech/full_papers/Hunt.pdf) | 📄 | 27 |
| [Burrows, The Chubby Lock Service](https://static.googleusercontent.com/media/research.google.com/en//archive/chubby-osdi06.pdf) | 📄 | 27 |
| [Garcia-Molina & Salem, Sagas (1987)](https://www.cs.cornell.edu/andru/cs711/2002fa/reading/sagas.pdf) | 📄 | 28 |
| [Stripe, Designing robust APIs with idempotency](https://stripe.com/blog/idempotency) | 📘 | 28, 40, 52 |
| [microservices.io: Transactional outbox](https://microservices.io/patterns/data/transactional-outbox.html) | 🟢 | 28 |
| [crdt.tech (papers, implementations)](https://crdt.tech/) | 📄 | 29 |
| [Ink & Switch, Local-first software](https://www.inkandswitch.com/local-first/) | 📘 | 29, 54 |
| [Shapiro et al., A comprehensive study of CRDTs](https://inria.hal.science/inria-00555588/document) | 📄 | 29 |

## Part IV: Reliability, operations and safety (30–36)

| Resource | Tier | Chapters |
|---|---|---|
| [Release It! 2nd ed., Nygard](https://pragprog.com/titles/mnee2/release-it-second-edition/) | 📘 | 30–31 |
| [Builders' Library: Timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) | 📘 | 30 |
| [AWS Architecture blog: Exponential backoff and jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/) | 🟢🧪 | 30 |
| [Builders' Library: Static stability using Availability Zones](https://aws.amazon.com/builders-library/static-stability-using-availability-zones/) | 📘 | 30, 34 |
| [Builders' Library: Workload isolation using shuffle sharding](https://aws.amazon.com/builders-library/workload-isolation-using-shuffle-sharding/) | 📘 | 30, 34 |
| [Builders' Library: Using load shedding to avoid overload](https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/) | 📘 | 31 |
| [Bronson et al., Metastable Failures in Distributed Systems](https://sigops.org/s/conferences/hotos/2021/papers/hotos21-s11-bronson.pdf) | 📄 | 31 |
| [SRE book: Handling Overload](https://sre.google/sre-book/handling-overload/) | 📘 | 31 |
| [Netflix concurrency-limits (adaptive limiters)](https://github.com/Netflix/concurrency-limits) | 🔧 | 31 |
| [Brendan Gregg, The USE Method](https://www.brendangregg.com/usemethod.html) | 🟢 | 32 |
| [SRE Workbook: Alerting on SLOs (burn rates)](https://sre.google/workbook/alerting-on-slos/) | 📘 | 32 |
| [OpenTelemetry docs](https://opentelemetry.io/docs/) | 📄 | 32 |
| [Sigelman et al., Dapper (tracing)](https://research.google/pubs/dapper-a-large-scale-distributed-systems-tracing-infrastructure/) | 📄 | 32 |
| [Fowler, Parallel Change (expand/contract)](https://martinfowler.com/bliki/ParallelChange.html) | 🟢 | 33 |
| [Hodgson, Feature Toggles](https://martinfowler.com/articles/feature-toggles.html) | 📘 | 33 |
| [AWS Well-Architected: Reliability pillar (DR strategies)](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html) | 📘 | 34 |
| [OWASP Top Ten](https://owasp.org/www-project-top-ten/) | 🟢 | 35 |
| [OAuth 2.0 overview and specs](https://oauth.net/2/) | 📄 | 35 |
| [Pang et al., Zanzibar: Google's Consistent, Global Authorization System](https://research.google/pubs/zanzibar-googles-consistent-global-authorization-system/) | 📄 | 35 |
| [Microsoft threat modeling (STRIDE)](https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats) | 📘 | 35 |
| [FinOps Foundation: What is FinOps](https://www.finops.org/introduction/what-is-finops/) | 🟢 | 36 |

## Part V: Architecture and organizations (37–42)

| Resource | Tier | Chapters |
|---|---|---|
| [Fundamentals of Software Architecture, Richards & Ford](https://fundamentalsofsoftwarearchitecture.com/) | 📘 | 37, 42 |
| [Lewis & Fowler, Microservices](https://martinfowler.com/articles/microservices.html) | 🟢 | 37–39 |
| [Fowler, MonolithFirst](https://martinfowler.com/bliki/MonolithFirst.html) | 🟢 | 37 |
| [Cockburn, Hexagonal Architecture](https://alistair.cockburn.us/hexagonal-architecture/) | 📄 | 37, 66 |
| [Learning Domain-Driven Design, Khononov (author's site)](https://vladikk.com/) | 📘 | 38 |
| [Fowler, Bounded Context](https://martinfowler.com/bliki/BoundedContext.html) | 🟢 | 38 |
| [Conway, How Do Committees Invent? (1968)](https://www.melconway.com/Home/Committees_Paper.html) | 📄 | 38 |
| [microservices.io pattern language](https://microservices.io/patterns/) | 📘 | 38–39 |
| [Google Cloud API Design Guide](https://cloud.google.com/apis/design) | 📄 | 40 |
| [Zalando RESTful API Guidelines](https://opensource.zalando.com/restful-api-guidelines/) | 📄 | 40 |
| [gRPC docs: core concepts](https://grpc.io/docs/what-is-grpc/core-concepts/) | 📄 | 40 |
| [Protocol Buffers: updating a message type (compatibility rules)](https://protobuf.dev/programming-guides/proto3/#updating) | 📄 | 41 |
| [Debezium documentation (CDC)](https://debezium.io/documentation/) | 📄 | 41 |
| [Fowler, Event Sourcing](https://martinfowler.com/eaaDev/EventSourcing.html) | 🟢 | 41 |
| [C4 model](https://c4model.com/) | 📄 | 42 |
| [ADR GitHub organization (templates, tooling)](https://adr.github.io/) | 📄 | 42 |
| [arc42 template](https://arc42.org/) | 📄 | 42 |

## Part VI: HLD case studies (43–60): engineering write-ups

| Resource | Tier | Chapters |
|---|---|---|
| [Discord, How Discord stores trillions of messages](https://discord.com/blog/how-discord-stores-trillions-of-messages) | 📘 | 46 |
| [Figma, How Figma's multiplayer technology works](https://www.figma.com/blog/how-figmas-multiplayer-technology-works/) | 📘 | 54 |
| [Bronson et al., TAO: Facebook's Distributed Data Store for the Social Graph](https://www.usenix.org/system/files/conference/atc13/atc13-bronson.pdf) | 📄 | 47 |
| [Netflix Tech Blog](https://netflixtechblog.com/) † | 📘 | 50 |
| [Uber H3 hexagonal geospatial index](https://h3geo.org/) | 📄 | 51 |
| [S2 Geometry](http://s2geometry.io/) | 📄 | 51 |
| [Verbitski et al., Amazon Aurora](https://www.amazon.science/publications/amazon-aurora-design-considerations-for-high-throughput-cloud-native-relational-databases) | 📄 | 57 |
| [Gorilla: Facebook's in-memory time series database](https://www.vldb.org/pvldb/vol8/p1816-teller.pdf) | 📄 | 55 |
| [Verma et al., Large-scale cluster management at Google with Borg](https://research.google/pubs/large-scale-cluster-management-at-google-with-borg/) | 📄 | 56 |
| [Kwon et al., PagedAttention / vLLM](https://arxiv.org/abs/2309.06180) | 📄 | 60 |
| [Yu et al., Orca: continuous batching (OSDI '22)](https://www.usenix.org/conference/osdi22/presentation/yu) | 📄 | 60 |
| [Martin Thompson, LMAX architecture (Fowler)](https://martinfowler.com/articles/lmax.html) | 📘 | 59 |

---

# Volume 2: Low-Level Design

## Cross-cutting (use throughout Volume 2)

| Resource | Tier | Chapters |
|---|---|---|
| [A Philosophy of Software Design, Ousterhout](https://web.stanford.edu/~ouster/cgi-bin/book.php) | 📘 | 61–66, 70 |
| [Refactoring.Guru: design patterns and code smells](https://refactoring.guru/design-patterns) | 🟢 | 70–76 |
| [Game Programming Patterns, Nystrom (free online)](https://gameprogrammingpatterns.com/) | 📘 | 68, 71–74 |
| [Python Design Patterns, Brandon Rhodes](https://python-patterns.guide/) | 📘 | 71–76 |
| [awesome-low-level-design (problems + solutions)](https://github.com/ashishps1/awesome-low-level-design) | 🧪 | 80–96, 99 |

## Part VII: Design principles (61–70)

| Resource | Tier | Chapters |
|---|---|---|
| [Parnas, On the Criteria To Be Used in Decomposing Systems into Modules](https://www.win.tue.nl/~wstomv/edu/2ip30/references/criteria_for_modularization.pdf) | 📄 | 61, 66 |
| [OMG UML specification](https://www.omg.org/spec/UML/) | 📄 | 62 |
| [Beck & Cunningham, CRC cards (1989)](http://c2.com/doc/oopsla89/paper.html) | 📄 | 62 |
| [Martin, The Principles of OOD](http://butunclebob.com/ArticleS.UncleBob.PrinciplesOfOod) | 📄 | 64 |
| [Metz, The Wrong Abstraction](https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction) | 🟢 | 64 |
| [Hickey, Simple Made Easy](https://www.infoq.com/presentations/Simple-Made-Easy/) | 🎥 | 63–64 |
| [King, Parse, don't validate](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/) | 🟢 | 65, 67 |
| [Minsky, Effective ML Revisited (illegal states unrepresentable)](https://blog.janestreet.com/effective-ml-revisited/) | 🟢 | 65 |
| [Domain Modeling Made Functional, Wlaschin](https://pragprog.com/titles/swdddf/domain-modeling-made-functional/) | 📘 | 65 |
| [Cliffle, The Typestate Pattern in Rust](https://cliffle.com/blog/rust-typestate/) | 📘 | 65 |
| [Wadler, The Expression Problem](https://homepages.inf.ed.ac.uk/wadler/papers/expression/expression.txt) | 📄 | 65 |
| [Bernhardt, Boundaries (functional core, imperative shell)](https://www.destroyallsoftware.com/talks/boundaries) | 🎥 | 65–66 |
| [Python typing docs: Protocols](https://typing.python.org/en/latest/spec/protocol.html) | 📄 | 66 |
| [C++ Core Guidelines: Error handling](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#S-errors) | 📄 | 67 |
| [Rust Book: Error handling](https://doc.rust-lang.org/book/ch09-00-error-handling.html) | 📄 | 67 |
| [Statecharts.dev](https://statecharts.dev/) | 🟢 | 68 |
| [Harel, Statecharts: A Visual Formalism for Complex Systems](https://www.sciencedirect.com/science/article/pii/0167642387900359) † | 📄 | 68 |
| [Fabian, Data-Oriented Design (free online)](https://www.dataorienteddesign.com/dodbook/) | 📘 | 69 |
| [Acton, Data-Oriented Design and C++ (CppCon 2014)](https://www.youtube.com/watch?v=rX0ItVEVjHc) | 🎥 | 69 |
| [Fowler, Refactoring catalog](https://refactoring.com/catalog/) | 📘 | 70 |
| [Fowler, Mocks Aren't Stubs](https://martinfowler.com/articles/mocksArentStubs.html) | 🟢 | 70 |
| [Working Effectively with Legacy Code, Feathers](https://www.informit.com/store/working-effectively-with-legacy-code-9780131177055) | 📘 | 70 |

## Part VIII: Design patterns (71–76)

| Resource | Tier | Chapters |
|---|---|---|
| [Design Patterns, Gamma, Helm, Johnson & Vlissides (GoF)](https://en.wikipedia.org/wiki/Design_Patterns) | 📘📄 | 71–74 |
| [Head First Design Patterns, 2nd ed.](https://wickedlysmart.com/head-first-design-patterns/) | 🟢 | 71–74 |
| [Norvig, Design Patterns in Dynamic Languages](https://norvig.com/design-patterns/) | 📘 | 75 |
| [Rust Design Patterns (unofficial book)](https://rust-unofficial.github.io/patterns/) | 📘 | 75 |
| [Fowler, Patterns of Enterprise Application Architecture catalog](https://martinfowler.com/eaaCatalog/) | 📘 | 76 |
| [Fowler, Dependency Injection (Inversion of Control containers)](https://martinfowler.com/articles/injection.html) | 📘 | 71, 76 |

## Part IX: Concurrency (77–79)

| Resource | Tier | Chapters |
|---|---|---|
| [Downey, The Little Book of Semaphores (free)](https://greenteapress.com/wp/semaphores/) | 📘🧪 | 77–78 |
| [Bos, Rust Atomics and Locks (free online)](https://marabos.nl/atomics/) | 📘 | 77 |
| [Preshing on Programming (memory ordering, lock-free)](https://preshing.com/) | 📘 | 77 |
| [Java Concurrency in Practice, Goetz](https://jcip.net/) | 📘 | 78–79 |
| [Python docs: threading](https://docs.python.org/3/library/threading.html) | 📄 | 77–79 |
| [Python docs: free-threaded CPython](https://docs.python.org/3/howto/free-threading-python.html) | 📄 | 77 |
| [Hewitt, Actor model (Hewitt, Bishop & Steiger 1973)](https://www.ijcai.org/Proceedings/73/Papers/027B.pdf) | 📄 | 78 |

## Part X: LLD case studies (80–96)

| Resource | Tier | Chapters |
|---|---|---|
| [VS Code text buffer reimplementation (piece tree)](https://code.visualstudio.com/blogs/2018/03/23/text-buffer-reimplementation) | 📘 | 92 |
| [Redis source: transactions (multi.c)](https://github.com/redis/redis/blob/unstable/src/multi.c) | 🔧 | 93 |
| [O(1) LFU paper (Shah, Mitra & Matani)](http://dhruvbird.com/lfu.pdf) | 📄 | 82 |
| [Python logging HOWTO (handler/formatter design)](https://docs.python.org/3/howto/logging.html) | 📄 | 87 |
| [Fowler, Money pattern](https://martinfowler.com/eaaCatalog/money.html) | 🟢 | 95 |
| [cron expression format (crontab(5))](https://man7.org/linux/man-pages/man5/crontab.5.html) | 📄 | 94 |

## Part XI: Practice (97–100)

| Resource | Tier | Chapters |
|---|---|---|
| [Hello Interview: system design in a hurry](https://www.hellointerview.com/learn/system-design/in-a-hurry/introduction) | 🟢 | 97 |
| [Keshav, How to Read a Paper](https://web.stanford.edu/class/ee384m/Handouts/HowtoReadPaper.pdf) | 📄 | 100 |
