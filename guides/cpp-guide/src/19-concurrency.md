# Concurrency: Threads, Locks, and Atomics

Your machine has many cores and your programs so far use one. In C you'd reach
for pthreads. C++11 put threads into the language and standard library, and
added a precise memory model, the same one C11 adopted.

The rule for this chapter: **concurrency bugs are the hardest bugs you'll
ever debug**, because they don't reproduce. So we'll lean on tools
(ThreadSanitizer) and simple patterns.

## Starting threads

```cpp
#include <print>
#include <thread>
#include <vector>

int main()
{
    std::vector<std::jthread> workers;
    for (int id = 0; id < 4; ++id)
        workers.emplace_back([id] {
            std::println("hello from thread {}", id);
        });
}   // jthread joins automatically in its destructor
```

`std::jthread` (C++20) is a thread that **joins in its destructor**: RAII
again. The older `std::thread` calls `std::terminate` if you forget to `join()`
or `detach()`; prefer `jthread`. (The output lines may interleave in any
order. That's the point.)

## Data races are undefined behavior

```cpp-frag
int counter = 0;
// 4 threads each do: for (int i = 0; i < 1'000'000; ++i) ++counter;
// result: something less than 4'000'000, different every run
```

`++counter` is load, add, store. Two threads interleave those steps and lose
updates. In C++ (and C), two threads accessing the same memory where at least
one writes, without synchronization, is a **data race = undefined behavior**.
Not "might give a wrong number" but UB: the compiler may assume it never happens.

Compile with `-fsanitize=thread` (instead of address; they don't combine) and
TSan reports races with both stack traces. Use it on every concurrent
program you write.

## Mutexes

```cpp
#include <mutex>
#include <print>
#include <thread>
#include <vector>

int main()
{
    long counter = 0;
    std::mutex m;
    {
        std::vector<std::jthread> ts;
        for (int t = 0; t < 4; ++t)
            ts.emplace_back([&] {
                for (int i = 0; i < 1'000'000; ++i) {
                    std::lock_guard lock{m};     // locks; unlocks at scope end
                    ++counter;
                }
            });
    }   // all joined here
    std::println("{}", counter);   // always 4000000
}
```

`std::lock_guard` is the RAII lock. Never call `m.lock()`/`m.unlock()` by
hand; an exception or early return between them leaves it locked forever.
`std::scoped_lock{m1, m2}` locks several mutexes without deadlocking.
`std::unique_lock` is the flexible one (needed for condition variables).

## Atomics

For a single counter, a mutex is overkill. `std::atomic<T>` makes individual
operations indivisible:

```cpp
#include <atomic>
#include <print>
#include <thread>
#include <vector>

int main()
{
    std::atomic<long> counter{0};
    {
        std::vector<std::jthread> ts;
        for (int t = 0; t < 4; ++t)
            ts.emplace_back([&] {
                for (int i = 0; i < 1'000'000; ++i)
                    counter.fetch_add(1, std::memory_order_relaxed);
            });
    }
    std::println("{}", counter.load());
}
```

`memory_order_relaxed` says "I only need this operation to be atomic, not to
order other memory accesses", which is right for counters. The default
(`seq_cst`) is the safest and the one you should use until you've read about
acquire/release. The roadmap's gap-drawer thread-pool project is where you'll
learn those properly; Mara Bos's free book *Rust Atomics and Locks* is the
best explanation of the memory model in any language, and the concepts transfer
1:1 to C++.

## Condition variables: waiting for work

```cpp
#include <condition_variable>
#include <mutex>
#include <optional>
#include <print>
#include <queue>
#include <thread>

template <typename T>
class Channel {
public:
    void send(T v)
    {
        { std::lock_guard l{m_}; q_.push(std::move(v)); }
        cv_.notify_one();
    }
    void close()
    {
        { std::lock_guard l{m_}; closed_ = true; }
        cv_.notify_all();
    }
    std::optional<T> recv()
    {
        std::unique_lock l{m_};
        cv_.wait(l, [this] { return !q_.empty() || closed_; });   // handles spurious wakeups
        if (q_.empty()) return std::nullopt;
        T v = std::move(q_.front());
        q_.pop();
        return v;
    }
private:
    std::mutex m_;
    std::condition_variable cv_;
    std::queue<T> q_;
    bool closed_ = false;
};

int main()
{
    Channel<int> ch;
    std::jthread consumer{[&] {
        while (auto v = ch.recv()) std::println("got {}", *v);
        std::println("channel closed");
    }};
    for (int i = 0; i < 5; ++i) ch.send(i * i);
    ch.close();
}
```

That's a thread-safe queue, the core of every thread pool, work queue, and
producer/consumer pipeline. Go has it built in; Rust has `std::sync::mpsc`;
you just built it.

## Higher-level tools

- `std::async(std::launch::async, f)` returns a `std::future<T>`; `.get()`
  waits for the result. Easy fork-join.
- Parallel algorithms: `std::sort(std::execution::par, ...)` (needs TBB with
  GCC's implementation; check your setup).
- `std::stop_token` with `jthread` for cooperative cancellation.
- `std::latch`, `std::barrier`, `std::counting_semaphore` (C++20).

## The design rules

1. **Share nothing if you can.** Give each thread its own chunk of data and
   combine results at the end (map-reduce). No locks needed.
2. If you must share, **share through a queue** (message passing).
3. If you must share memory, protect it with **one** mutex and keep critical
   sections tiny.
4. Atomics for counters and flags. Lock-free data structures only after
   you've read a book about them.
5. Run TSan.

:::std
Core Guidelines **CP.2**: avoid data races. **CP.20**: use RAII, never plain
`lock()`/`unlock()`. **CP.42**: don't wait without a condition. CERT C++'s
**CON** rules cover the same ground for security audits. Run TSan in CI for
any concurrent code.
:::

## Exercises & Projects

### Drills

- Run the racy counter. Print the result 5 times. Then run under `-fsanitize=thread` and read the report.
- Use `std::thread` and forget to join. What happens?
- Deadlock on purpose: two threads, two mutexes, opposite lock order. Fix with `std::scoped_lock`.
- Use `std::async` to compute four partial sums of a big vector and add them.
- Print `std::thread::hardware_concurrency()`.

### Exercises

1. Parallel sum of 100M numbers with 1, 2, 4, 8, ... threads (share nothing: each thread writes its own result slot). Plot speedup. Then put the per-thread sums in adjacent `long`s in an array vs padded to 64 bytes apart (`alignas(64)`) and measure: that's **false sharing**.
2. Producer/consumer pipeline: reader thread → `Channel<std::string>` lines → 4 worker threads count words → results `Channel` → printer.
3. A parallel merge sort with `std::async` that falls back to `std::sort` below a size threshold. Find the best threshold.
4. Dining philosophers: implement a deadlocking version, then two fixes.
5. A rate limiter (token bucket) usable from many threads, tested with TSan.

### ⭐ Project: Thread pool + parallel grep (roadmap gap drawer)

- **Time:** 2 weeks.
- **Roadmap:** §12.2 "Threads: thread pool / parallel grep" ("the list has zero concurrency"); prerequisite for Rust ownership making sense.
- **Teaches:** thread pools, work queues, futures, cancellation, measuring scalability.
- **MVP:**
  - `class ThreadPool` with N `jthread` workers, a task queue of `std::move_only_function<void()>` (C++23), `submit(f)` returning `std::future<R>`, and clean shutdown in the destructor.
  - `pgrep PATTERN DIR` walks the tree (main thread), submits each file to the pool, prints matches with `file:line:` prefixes. Output must not interleave mid-line.
  - Pattern is a plain substring first; `std::regex` or your own regex engine (Zig/Rust catalogs) later.
- **Extensions:**
  - Work stealing: per-worker deques; idle workers steal from others.
  - Ordered output mode (results printed in walk order despite parallelism).
  - Ctrl-C cancellation through `std::stop_token`.
  - Compare against `grep -r` and `ripgrep` on a big tree (the Linux kernel source is the classic benchmark).
- **Done when:**
  - TSan clean under a stress test (1000s of tiny tasks, shutdown while busy).
  - README: speedup graph vs thread count, comparison with grep/rg, explanation of where the time goes.
