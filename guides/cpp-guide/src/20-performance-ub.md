# Performance, Undefined Behavior, and Knowing the Machine

C++ is chosen, over and over, for one reason: when it matters, you can make it
*fast*. This chapter is about how, and about the risk that comes with
that speed: undefined behavior.

## Rule zero: measure

Every performance intuition you have is wrong at least a third of the time.
Measure before and after. Tools:

```sh
# wall clock and basics
/usr/bin/time -v ./prog
# where does the time go? (sampling profiler)
perf record -g ./prog && perf report
# hardware counters: cache misses, branch misses, instructions per cycle
perf stat -e cycles,instructions,cache-misses,branch-misses ./prog
# what did the compiler generate?
g++ -O2 -S -fverbose-asm -masm=intel file.cpp     # or godbolt.org
```

Flame graphs (Brendan Gregg's `flamegraph.pl` over `perf script`) turn
profiles into pictures; put one in the README of every performance project.

For micro-benchmarks, beware: the optimizer deletes work whose result isn't
used. Make results observable (print them, or write them to a `volatile`
sink), repeat many times, and take the median.

## What actually makes code fast

In rough order of impact:

1. **Algorithm.** O(n log n) beats a heroically tuned O(n²). Always first.
2. **Memory access patterns.** A cache miss to DRAM is ~100 ns ≈ 300+
   instructions. Contiguous data (vectors, arrays of structs or *structs of
   arrays*) that you walk in order is the biggest practical win in modern
   hardware.
3. **Allocation.** `new`/`malloc` in a hot loop is slow. Reserve, reuse
   buffers, use arenas (`std::pmr::monotonic_buffer_resource`).
4. **Branches.** Unpredictable branches cost ~15 cycles each mispredict.
   Sorting data first can make a loop faster (look up the famous "why is
   processing a sorted array faster" Stack Overflow question).
5. **Vectorization.** `-O3 -march=native` lets GCC use SIMD; simple loops
   over contiguous arrays auto-vectorize. Check with `-fopt-info-vec`.
6. **Copies.** Pass by `const &`, move, `reserve`, `string_view`.

### Array of structs vs struct of arrays

```cpp-frag
struct ParticleAoS { float x, y, z, vx, vy, vz, mass; int alive; };
std::vector<ParticleAoS> ps;          // AoS: each particle together

struct ParticlesSoA {                 // SoA: each field together
    std::vector<float> x, y, z, vx, vy, vz, mass;
    std::vector<int> alive;
};
```

If your hot loop only updates positions, the SoA version streams through
exactly the bytes it needs and vectorizes beautifully; AoS drags `mass` and
`alive` through the cache for nothing. This is the core idea of
**data-oriented design** (Mike Acton's CppCon 2014 talk is required viewing).

## Undefined behavior: the deal you signed

The compiler optimizes assuming your program has no UB. When it does, the
results aren't just a wrong number; they can be "code deleted", "loop runs
forever", "security hole". C++ inherits all of C's UB and adds some:

| UB | Example | Catch it with |
|---|---|---|
| signed overflow | `INT_MAX + 1` | UBSan |
| out-of-bounds | `v[v.size()]` | ASan, `_GLIBCXX_ASSERTIONS` |
| use after free / dangling ref | reference into a vector after `push_back` | ASan |
| data race | unsynchronized shared write | TSan |
| use of moved-from object (for some types) | reading a moved-from `unique_ptr` | review, clang-tidy |
| null dereference | `*p` where `p == nullptr` | ASan / UBSan |
| strict aliasing | `*reinterpret_cast<int*>(&my_float)` | `-fstrict-aliasing -Wstrict-aliasing`, use `std::bit_cast` |
| uninitialized read | `int x; return x;` | `-Wall`, MSan (clang), brace-init |
| modifying a `const` object | `const_cast` then write | review |

Here's the classic demonstration that UB isn't "just a wrong answer":

```cpp-frag
bool will_overflow(int x) { return x + 1 < x; }   // "check" for overflow
// At -O2 GCC compiles this to:  return false;
// Signed overflow can't happen (it's UB), so x + 1 < x is "always false".
```

:::why
This is the deepest reason Zig and Rust exist. Zig makes overflow a checked,
panicking operation in safe builds with explicit wrapping operators (`+%`).
Rust makes it a panic in debug and wrapping in release, with explicit
`checked_add`/`wrapping_add`. Both eliminate whole rows of this table by
design. Understanding the table is what lets you appreciate them, and to write
C++ that doesn't need them.
:::

## The safety toolbox (use all of it)

- Warnings: `-Wall -Wextra -Wpedantic -Wshadow -Wconversion -Wsign-conversion`
- Debug-mode library checks: `-D_GLIBCXX_ASSERTIONS` (cheap) or
  `-D_GLIBCXX_DEBUG` (thorough, changes ABI)
- Sanitizers: ASan+UBSan build and a TSan build, both in your test runs
- Static analysis: `clang-tidy` with `modernize-*`, `bugprone-*`,
  `cppcoreguidelines-*`; GCC's `-fanalyzer`
- Fuzzing: libFuzzer or AFL++ on every parser you write (JSON, PNG);
  fuzzers find the inputs you didn't think of
- Hardening for release: `-D_FORTIFY_SOURCE=3 -fstack-protector-strong`

:::std
Security-sensitive code follows the **SEI CERT C++** standard; safety-critical
code (automotive, aerospace, medical) follows **MISRA C++:2023**, enforced by
a checker in CI with documented deviations. Release builds use the hardening
flags from the OpenSSF Compiler Options Hardening Guide (chapter 22).
:::

## Exercises & Projects

### Drills

- Compile `will_overflow` at `-O0` and `-O2` and compare the assembly.
- `perf stat` a loop summing a 100M-element vector vs a 100M-node linked list. Compare cache misses.
- Run the "sorted array is faster" experiment: sum elements > 128 of a random byte array, before and after `std::sort`.
- Check whether a simple `float` sum loop vectorizes with `-O3 -fopt-info-vec`. Then try with `-ffast-math`. Why does that flag matter for floats?
- Use `std::bit_cast` instead of a pointer cast to read a float's bits.

### Exercises

1. Matrix multiply 1024×1024: naive i-j-k, then i-k-j loop order, then blocked/tiled. Report GFLOP/s for each. (Expect 10×+ from loop order alone.)
2. Particle update in AoS vs SoA with 10M particles. Measure, and inspect the vectorization report.
3. Fuzz your JSON parser (chapter 15) with libFuzzer (needs clang) or AFL++ for an hour. Fix every crash; add each crashing input as a regression test.
4. Replace per-node `new` in your BST (chapter 9) with an arena (`std::pmr::monotonic_buffer_resource` + `std::pmr::polymorphic_allocator`, or a simple bump allocator of your own). Benchmark inserts.
5. Run `clang-tidy` (or `-fanalyzer`) over your three biggest projects and fix or justify every finding.

### ⭐ Project: Memory-hierarchy microbench + "make the ray tracer fast"

- **Time:** 1 week (microbench) + 1–2 weeks (optimization).
- **Roadmap:** §12.3 Weird Shelf "Memory-hierarchy microbench" ("an instrument for knowing your own machine"), then applied to #14b.
- **Teaches:** benchmarking methodology, caches and TLBs, profiling, data-oriented design.
- **MVP (microbench):**
  - Pointer-chasing latency test: a random cyclic permutation in arrays from 4 KB to 1 GB; nanoseconds per load vs working-set size. The plot shows your L1, L2, L3, and DRAM as steps; find your CPU's documented cache sizes and check.
  - Bandwidth test: sequential read/write/copy GB/s vs size, single and multi-threaded.
  - Output CSV + a small script (gnuplot or Python) that draws the graph.
- **MVP (optimization):**
  - Profile your chapter-18 ray tracer with `perf`, record a flame graph, and get at least a 5× speedup through measured changes (BVH, threads, SoA, avoiding allocation, `-O3 -march=native`). Each change gets a before/after row in a table.
- **Extensions:**
  - TLB effects: repeat latency test with huge pages (`madvise(MADV_HUGEPAGE)`).
  - Compare two machines (laptop vs desktop vs a Raspberry Pi).
- **Done when:**
  - README contains your machine's memory-hierarchy graph with annotated cache levels, and the ray tracer optimization table with flame graphs. This is exactly the kind of README that gets read in hiring loops.
