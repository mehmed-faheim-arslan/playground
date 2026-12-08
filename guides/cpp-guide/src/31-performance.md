# Performance and Memory Layout

## What to expect from this chapter

C++ is chosen for speed more often than for anything else, and most of that
speed comes from things that have nothing to do with clever code: building with
optimizations, not allocating in hot loops, and above all laying data out so
the CPU's caches work for you instead of against you. This chapter is about
measuring before optimizing, how memory layout decides performance on modern
hardware, struct padding and alignment, false sharing between threads, and the
tools for finding where the time goes.

Every number in this chapter was measured on the machine this book was checked
on (a 20-thread x86-64 laptop) with `-O2`. Yours will differ; the ratios are the
point, and the exercises ask you to measure your own.

## Measure first

```cpp-frag
template <typename F>
double ms(F f)
{
    auto t0 = std::chrono::steady_clock::now();
    f();
    return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
}
```

`std::chrono::steady_clock` is the clock for measuring intervals (it never jumps
backwards, unlike `system_clock`). Three rules make measurements meaningful:

1. **Build with optimization** (`-O2`), the way you'll ship. Debug-build timings
   are meaningless; sanitizer builds even more so.
2. **Use the result.** The optimizer deletes computations whose results are
   never used, and then you're timing nothing. Print or otherwise consume every
   result, as the examples below do.
3. **Repeat and look at the spread.** Run several times, take the minimum or the
   median, and distrust differences smaller than the run-to-run noise.

For anything serious, use a benchmark library (Google Benchmark, nanobench)
that handles warm-up, repetitions and statistics, and a profiler (`perf` on
Linux, install it from your distribution's `perf` package) to find **where**
time goes before deciding **what** to change.

## Memory is the bottleneck

```cpp
#include <chrono>
#include <cstdint>
#include <print>
#include <vector>
struct Bad { char a; double b; char c; };
struct Good { double b; char a; char c; };
struct alignas(64) PerThread { long long count; };
template <typename F> double ms(F f)
{
    auto t0 = std::chrono::steady_clock::now();
    f();
    return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
}
int main()
{
    std::println("{} {} {} {}", sizeof(Bad), sizeof(Good), alignof(double), sizeof(PerThread));
    constexpr int n = 4096;
    std::vector<int> grid(static_cast<std::size_t>(n) * n, 1);
    long long s1 = 0, s2 = 0;
    double rows = ms([&] { for (int r = 0; r < n; ++r) for (int c = 0; c < n; ++c) s1 += grid[static_cast<std::size_t>(r) * n + c]; });
    double cols = ms([&] { for (int c = 0; c < n; ++c) for (int r = 0; r < n; ++r) s2 += grid[static_cast<std::size_t>(r) * n + c]; });
    std::println("row-major {:.1f} ms, column-major {:.1f} ms ({} {})", rows, cols, s1, s2);
    std::vector<int> a, b;
    double grow = ms([&] { for (int i = 0; i < 10'000'000; ++i) a.push_back(i); });
    double reserved = ms([&] { b.reserve(10'000'000); for (int i = 0; i < 10'000'000; ++i) b.push_back(i); });
    std::println("push_back {:.1f} ms, with reserve {:.1f} ms", grow, reserved);
}
```

Built with `-O2`:

```
24 16 8 64
row-major 2.8 ms, column-major 40.9 ms (16777216 16777216)
push_back 14.1 ms, with reserve 4.2 ms
```

Both loops add up the same 16 million integers, one in row order, one in column
order. The column-order loop is about **15 times slower**. Nothing differs but
the order of memory accesses.

Here's why. Memory is fetched in **cache lines** of 64 bytes, and the CPU keeps
recently used lines in small, fast caches (roughly 1 ns for L1, several for L2,
tens for L3, around 100 ns for main memory). Walking a row reads 16 consecutive
`int`s per cache line and the hardware prefetcher sees the pattern and fetches
ahead. Walking a column jumps 16 KiB between accesses, so every access touches
a new line, and the prefetcher can't keep up.

That single fact shapes most performance advice in C++:

- **Contiguous containers win.** `std::vector` beats `std::list` and
  node-based maps for most workloads, even where big-O says otherwise (chapter 22).
- **Access memory in order.** Loop over the last index innermost for row-major
  data.
- **Keep hot data small and together.** A loop that reads one field from each of
  a million large structs drags the whole structs through the cache.

### Allocation

The second line: 10 million `push_back`s take about 14 ms, and about 4 ms after
`reserve`, which removes the repeated reallocations and copies. Heap allocation
is expensive (a function call, locking in some allocators, cache misses on fresh
memory), so the hot paths of fast C++ code allocate rarely: reserve capacity,
reuse buffers across iterations (`clear()` keeps the capacity), and avoid
building temporary strings in loops.

:::good Measure, then fix the access pattern before the instructions.
```cpp-avoid
// rewrite the inner loop with bit tricks because it "looks slow"
```
```cpp-prefer
// profile; find that 80% of the time is cache misses in one loop;
// reorder the loop or the data layout; measure again
```
On modern hardware, memory access patterns usually matter more than
instruction counts. Core Guidelines Per.1 ("Don't optimize without reason"),
Per.6 ("Don't make claims about performance without measurements"), Per.19
("Access memory predictably").
:::

## Struct layout, padding and alignment

The first line of output: `sizeof(Bad)` is 24 and `sizeof(Good)` is 16, for the
same three members:

```cpp-frag
struct Bad  { char a; double b; char c; };   // 1 + 7 padding + 8 + 1 + 7 padding = 24
struct Good { double b; char a; char c; };   // 8 + 1 + 1 + 6 padding = 16
```

Each member is aligned to its natural alignment (8 for `double`), so the
compiler inserts padding, and unlike Zig's plain structs, C++ never reorders
members: the layout is the declaration order. Ordering members from largest to
smallest alignment minimizes padding, and for a vector of a million structs, a
third less memory is a third fewer cache misses.

`alignas(N)` requests stricter alignment, and `alignof(T)` reports it.
`std::hardware_destructive_interference_size` (in `<new>`) is the cache line
size the implementation assumes, for false sharing below.

### Reading values out of a byte buffer

Alignment is also why the C habit of pointing a typed pointer into a byte
buffer is wrong in C++, even on x86 where the hardware tolerates it:

```cpp
#include <cstdint>
#include <cstring>
#include <print>

int main()
{
    unsigned char buf[8] = {0, 1, 2, 3, 4, 5, 6, 7};
    std::uint32_t x;
    std::memcpy(&x, buf + 1, sizeof x);   // copy the bytes: defined, and free at -O2
    std::println("{:#x}", x);
}
```

```
0x4030201
```

The C way, `*reinterpret_cast<const std::uint32_t*>(buf + 1)`, is undefined
twice over: `buf + 1` isn't 4-byte aligned, and C++'s **strict aliasing** rule
says a `uint32_t` may only be read through a `uint32_t` (or `char`-like) glvalue,
and there's no `uint32_t` object there. UBSan reports the first (`load of
misaligned address ... which requires 4 byte alignment`); nothing reports the
second, but the optimizer relies on it. `std::memcpy` into a local (or
`std::bit_cast` when you already have an array of exactly the right size,
chapter 5) is the correct spelling; compilers turn it into a single load.
`reinterpret_cast` is for the few legitimate pointer conversions, like
handing a `std::string`'s `char` data to a C API that takes `unsigned char*`
(chapter 29).

## False sharing

```cpp
#include <atomic>
#include <chrono>
#include <print>
#include <thread>
#include <vector>
struct Packed { std::atomic<long long> n{0}; };
struct alignas(64) Padded { std::atomic<long long> n{0}; };
template <typename T> double run()
{
    std::vector<T> counters(4);
    auto t0 = std::chrono::steady_clock::now();
    {
        std::vector<std::jthread> ts;
        for (int t = 0; t < 4; ++t) ts.emplace_back([&, t] { for (int i = 0; i < 10'000'000; ++i) counters[t].n.fetch_add(1, std::memory_order_relaxed); });
    }
    return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
}
int main() { std::println("adjacent {:.0f} ms, padded {:.0f} ms", run<Packed>(), run<Padded>()); }
```

```
adjacent 403 ms, padded 37 ms
```

Four threads each increment **their own** counter, so there's no data race. But
the `Packed` counters are 8 bytes each, all four in one cache line, and every
write by one core invalidates that line in the other cores' caches. The line
bounces between cores on every increment. Padding each counter to its own
64-byte line with `alignas(64)` makes the same work about **10 times faster**.

That's **false sharing**: independent data sharing a cache line. It's why
per-thread data (chapter 30's partial results) should be padded to a cache line,
or kept as locals and written once at the end.

## Data-oriented layout

When a hot loop touches one or two fields of many objects, consider storing each
field in its own array (**structure of arrays**) instead of an array of
structs:

```cpp-frag
// array of structs: updating positions drags names and colours through the cache
struct Particle { Vec3 pos; Vec3 vel; std::string name; Color color; };
std::vector<Particle> particles;

// structure of arrays: the position update touches only positions and velocities
struct Particles {
    std::vector<Vec3> pos, vel;
    std::vector<std::string> names;
    std::vector<Color> colors;
};
```

It's less convenient and only worth it for measured hot paths over large
collections, but there it can be the biggest single win available. Game engines
and databases are built this way.

## Other tools

- **`[[likely]]` and `[[unlikely]]`** (chapter 6) hint branch probabilities; measure,
  they often make no difference.
- **`std::span` and `std::string_view`** avoid copies at function boundaries.
- **Move semantics** (chapter 13) avoid deep copies when transferring ownership.
- **`-O3`, `-march=native`, link-time optimization (`-flto`) and profile-guided
  optimization (`-fprofile-generate`/`-fprofile-use`)** are compiler options worth
  trying, and measuring, for release builds.
- **Compiler Explorer** (godbolt.org) shows the assembly for a snippet, for any
  compiler, and is the quickest way to see what the optimizer did.

:::std
Professional performance work in C++ starts with a profiler and a benchmark,
optimizes data layout and allocation before micro-optimizations, uses
contiguous containers, reserves and reuses buffers, pads per-thread data to
cache lines, and keeps benchmarks in the repository so regressions are caught.
Core Guidelines Per.1–Per.19.
:::

## Summary

- Measure optimized builds with `std::chrono::steady_clock` or a benchmark
  library; use every result; repeat; profile with `perf` to find hot spots.
- Memory arrives in 64-byte cache lines; sequential access is an order of
  magnitude faster than strided access.
- Allocation is expensive: `reserve`, reuse buffers, avoid temporaries in hot loops.
- Members are laid out in declaration order with padding; order from largest
  alignment to smallest; `alignas`/`alignof` control alignment.
- False sharing makes threads writing nearby data slow; pad per-thread data to a
  cache line.
- Structure of arrays for hot loops over a few fields of many objects.

## Exercises & Projects

### Drills

- Time the row/column loops in Debug and with `-O2`, and compare.
- Print `sizeof` of three orderings of the same struct members.
- Remove the `alignas(64)` from the false-sharing example and time both.
- Remove the use of `s1` and `s2` from the output and see what the optimizer does to the timing.
- Look at the assembly of a small loop on Compiler Explorer at `-O0` and `-O2`.
- Time `push_back` with and without `reserve` for 10⁶ and 10⁸ elements.

### Exercises

1. Sum a `std::vector<int>`, a `std::list<int>` and a `std::deque<int>` of 10⁷ elements and explain the times.
2. Multiply two 512×512 matrices with the i-j-k and i-k-j loop orders (chapter 15's `Matrix`), and explain the difference.
3. Implement a particle update over 10⁶ particles as an array of structs and as a structure of arrays, and measure.
4. Binary search versus linear search on sorted vectors of 8, 64, 512 and 4096 integers. Where does binary search start winning?
5. Install `perf` and profile one of your earlier projects (minisearch or wordfreq++) with `perf record` and `perf report`. Fix the top item and measure again.

### ⭐ Project: microbench

- **Time:** 2–3 sessions.
- **Roadmap:** the "microbenchmarks" project from the roadmap's weird shelf (§12.3); the measurement habits every later performance claim needs.
- **Teaches:** benchmarking methodology, defeating the optimizer correctly, cache and branch-prediction effects, presenting results honestly.
- **MVP:**
  - A small benchmark harness: `bench(name, function, iterations)` running warm-up rounds, then N timed repetitions, and reporting minimum, median and spread, with a `do_not_optimize(value)` helper (an empty `asm volatile` with the value as an input operand, a standard trick; look up how Google Benchmark implements `DoNotOptimize`).
  - Five experiments, each with a hypothesis written before running it: cache-line stride, row versus column traversal, branch prediction (summing values above a threshold in sorted versus shuffled data), false sharing, and `std::vector` versus `std::list` traversal.
  - A results table in the README with your machine's CPU, compiler and flags.
- **Build it step by step:**
  1. Create the project with CMake, release preset only (`-O2`). *Check: builds.*
  2. Write the harness and `do_not_optimize`. Test it on an empty function (should be near zero) and on a loop whose result you discard with and without `do_not_optimize`. *Check: without it, the loop's time collapses to nothing; with it, it doesn't.*
  3. Stride experiment: sum every k-th element of a 64 MiB array for k = 1, 2, 4 ... 64, reporting time per element. *Check: the time per element rises until k reaches the cache line size in elements, then flattens; explain it.*
  4. Branch prediction: sum values greater than 128 in 10⁷ random bytes, sorted and unsorted. Look at the result first: GCC at `-O2` usually turns this loop branchless or vectorizes it, and then sorted and unsorted run at about the same speed (on the book's machine, a 1.4× difference). Build this experiment's file with `-fno-tree-vectorize -fno-if-conversion -fno-if-conversion2` to keep the branch (or check the assembly on Compiler Explorer). *Check: with the branch kept, unsorted is many times slower (about 13× on the book's machine); then write a branchless version by hand and see the difference vanish; and record in the README what plain `-O2` did.*
  5. False sharing and list-versus-vector, reusing this chapter's code in the harness. *Check: results in the table.*
  6. Write the README: hypothesis, result and explanation for each experiment, and the machine description. *Check: a reader could reproduce every number.*
- **Extensions:**
  - Measure working-set size versus time to find your L1, L2 and L3 cache sizes, and compare with `lscpu`.
  - Port the harness to Google Benchmark and compare the results.
- **Done when:** every experiment has a written hypothesis and an explanation of the measured result, the harness provably isn't fooled by the optimizer, and the README states the machine and flags.
