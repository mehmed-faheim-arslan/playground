# Threads and Concurrency

## What to expect from this chapter

Your machine has many cores, and everything so far has used one. Using more
means running code concurrently, and that brings the hardest bugs in
programming: data races, deadlocks, and results that are right on your machine
and wrong on someone else's. Zig doesn't make concurrency safe the way Rust's
type system tries to; it gives you C's power with better tools.

This chapter covers operating-system threads with `std.Thread`, protecting
shared data with `std.Io.Mutex` and atomics, and Zig 0.17's higher-level
model, where `std.Io` runs functions concurrently for you with `io.async`,
`std.Io.Group` and `std.Io.Queue`. We'll start by breaking something on
purpose.

## A data race

```zig
const std = @import("std");

var total: u64 = 0;

fn addMany(n: u64) void {
    for (0..n) |_| total += 1;
}

pub fn main() !void {
    var threads: [4]std.Thread = undefined;
    for (&threads) |*t| t.* = try std.Thread.spawn(.{}, addMany, .{100_000});
    for (threads) |t| t.join();
    std.debug.print("total: {d} (expected 400000)\n", .{total});
}
```

On my machine, in Debug:

```
total: 158222 (expected 400000)
```

and a different wrong number every run. `std.Thread.spawn(config, function,
args)` starts `addMany(100_000)` on a new operating-system thread, and `join`
waits for a thread to finish. Four threads each add 100 000, so the answer
should be 400 000.

It isn't, because `total += 1` is three steps: load `total`, add one, store it.
When two threads load the same value at the same moment, both store the same
result, and one increment is lost. That's a **data race**: two threads
accessing the same memory at the same time, at least one of them writing,
without synchronization. In Zig, as in C, a data race is undefined behavior.

Now the worrying part. Built with `-O ReleaseFast`, the same program prints
`400000`, because the optimizer turned each thread's loop into a single `total
+= 100000`, and four large additions rarely collide. The bug is still there;
it's just hiding. **A concurrent program that works is not evidence that it's
correct.** Safe builds don't detect data races either. The only defense is
design: know which data is shared, and protect all of it.

:::good Share as little as possible; give each thread its own data.
```zig-avoid
var total: u64 = 0;              // every thread updates it
fn worker(items: []const u32) void { for (items) |x| total += x; }
```
```zig-prefer
fn worker(items: []const u32, result: *u64) void {
    var sum: u64 = 0;
    for (items) |x| sum += x;
    result.* = sum;              // one write, to memory only this thread uses
}
// after join: add up the per-thread results
```
Most parallel work can be split so each thread works on its own part and
writes its own result, with no locks at all. Combine the results after the
threads have finished. Shared mutable state should be the exception you
justify, not the default.
:::

## Mutexes

When data really must be shared, protect it with a **mutex** (a lock): only one
thread can hold it at a time.

```zig
const std = @import("std");

const Counter = struct {
    mutex: std.Io.Mutex = .init,
    value: u64 = 0,

    fn addMany(self: *Counter, io: std.Io, n: u64) void {
        for (0..n) |_| {
            self.mutex.lockUncancelable(io);
            defer self.mutex.unlock(io);
            self.value += 1;
        }
    }
};

pub fn main(init: std.process.Init) !void {
    var counter: Counter = .{};
    var threads: [4]std.Thread = undefined;
    for (&threads) |*t| {
        t.* = try std.Thread.spawn(.{}, Counter.addMany, .{ &counter, init.io, 100_000 });
    }
    for (threads) |t| t.join();
    std.debug.print("{d}\n", .{counter.value});
}
```

This prints `400000`, every time.

- The mutex lives **next to the data it protects**, in the same struct. That's
  the convention, and it makes the rule visible: touch `value` only while
  holding `mutex`.
- `lock` and `unlock` take the `io`, because waiting for a lock is a kind of
  I/O in 0.17's model: the `Io` implementation decides how to wait.
  `lockUncancelable` waits until it gets the lock; `lock` can also return
  `error.Canceled` when the task is cancelled (below).
- `defer unlock` right after `lock` (chapter 17) means the lock is released on
  every path out of the block.
- `Counter.addMany` with `&counter` as the first argument is how you spawn a
  method: the function and its arguments, `self` included.

:::watch
Older code uses `std.Thread.Mutex` with `lock()` and `unlock()` taking no
arguments. In 0.17.1 that type is gone; use `std.Io.Mutex` and pass `io`.
:::

### Deadlock

Two threads that each hold one lock and wait for the other's will wait
forever. The standard prevention is a **lock order**: if code ever needs two
locks, it always takes them in the same order. And hold a lock for as short a
time as possible; never do slow I/O, or call code you don't control, while
holding one.

:::good Keep critical sections tiny.
```zig-avoid
self.mutex.lockUncancelable(io);
defer self.mutex.unlock(io);
const line = try formatReport(gpa, self.items);   // slow, allocates, holds the lock
try out.writeAll(line);
```
```zig-prefer
self.mutex.lockUncancelable(io);
const snapshot = self.stats;                      // copy what you need
self.mutex.unlock(io);
try printReport(out, snapshot);                   // slow work without the lock
```
Every microsecond a lock is held, other threads queue up behind it. Copy the
shared data out, release the lock, then do the work.
:::

## Atomics

For a single number shared between threads (a counter, a flag), a mutex is
heavier than necessary. **Atomic** operations update memory in one indivisible
step:

```zig-frag
var count: std.atomic.Value(u64) = .init(0);

fn worker(n: u64) void {
    for (0..n) |_| _ = count.fetchAdd(1, .monotonic);
}
// after join: count.load(.monotonic) == 400000
```

`std.atomic.Value(T)` wraps a value whose every access is atomic: `load`,
`store`, `fetchAdd`, `fetchSub`, `swap`, and `cmpxchgWeak`/`cmpxchgStrong` for
compare-and-swap. The second argument is the **memory ordering**:

| Ordering | Guarantees | Use for |
|---|---|---|
| `.monotonic` | the operation itself is atomic | counters, statistics |
| `.acquire` (loads) / `.release` (stores) | everything written before the release is visible after the matching acquire | a flag that says "data is ready" |
| `.acq_rel` | both, for read-modify-write | locks, reference counts |
| `.seq_cst` | one global order of all such operations | when in doubt |

Orderings are subtle, and getting them wrong produces bugs that appear only on
some CPUs. Use `.monotonic` for counters nobody synchronizes on, `.release`
and `.acquire` in pairs for "publish data, then set a flag", and a mutex for
anything more complicated.

## The `Io` way: tasks instead of threads

Creating a thread per piece of work is expensive and doesn't scale to
thousands of pieces. Zig 0.17's `std.Io` offers a higher-level model: you ask
the `Io` to run a function **concurrently**, and it decides how, on a thread
pool (`std.Io.Threaded`, which is what `init.io` is in a normal program) or
some other implementation.

### `io.async` and `await`

```zig
const std = @import("std");

fn sumRange(lo: u64, hi: u64) u64 {
    var s: u64 = 0;
    var i = lo;
    while (i < hi) : (i += 1) s += i;
    return s;
}

pub fn main(init: std.process.Init) !void {
    const io = init.io;
    var first = io.async(sumRange, .{ 0, 50_000_000 });
    var second = io.async(sumRange, .{ 50_000_000, 100_000_000 });
    const total = first.await(io) + second.await(io);
    std.debug.print("{d}\n", .{total});
}
```

```
4999999950000000
```

`io.async(function, args)` starts the function and returns a **future**, a
handle to its result. `future.await(io)` waits for it and returns what the
function returned (including errors, if it returns an error union). Between
the two calls, both halves can run at the same time.

`async` makes a weak promise: the function *may* run concurrently, or may run
right away before `async` returns, depending on the `Io` implementation. That
makes code written with it work everywhere, even in single-threaded builds.
`io.concurrent(...)` makes the strong promise (it really runs concurrently, or
returns `error.ConcurrencyUnavailable`), for the cases that need it, like a
producer and consumer that must both make progress.

Every future must be awaited (or `cancel`led) before it goes out of scope.

### Groups

For many tasks of the same kind, a `std.Io.Group` starts them and waits for
all of them at once:

```zig-frag
var group: std.Io.Group = .init;
for (chunks, results) |chunk, *result| {
    group.async(io, processChunk, .{ chunk, result });
}
try group.await(io);   // every task has finished
```

Group tasks don't return values; each writes its result through a pointer to
memory it alone owns, as in the "share as little as possible" advice above.
The chapter project uses this shape.

### Queues

`std.Io.Queue(T)` passes values from producers to consumers safely, with a
fixed buffer you provide:

```zig-frag
var buffer: [64]Job = undefined;
var queue: std.Io.Queue(Job) = .init(&buffer);

// producer:  try queue.putOne(io, job);  ... then queue.close(io);
// consumer:  while (queue.getOne(io)) |job| handle(job) else |_| {}   // ends when closed
```

`putOne` waits while the queue is full; `getOne` waits while it's empty, and
returns `error.Closed` once the queue is closed and drained. A queue with a
fixed buffer gives you backpressure for free: a fast producer can't run
arbitrarily far ahead of a slow consumer.

### Cancellation

A future or a group can be cancelled with `cancel(io)`. Operations inside the
cancelled task that take an `io` (reading, sleeping, `mutex.lock`) then return
`error.Canceled`, and the task should clean up and return. That's why many `Io`
functions have `Cancelable` in their error sets, and why the
`...Uncancelable` variants exist for places where you must not stop halfway.

## Choosing a tool

| Need | Use |
|---|---|
| Split CPU-heavy work into parts | `Group` with one task per chunk, each writing its own result |
| Run two independent operations at once | `io.async` and `await` |
| Pipeline: stages connected by buffers | `std.Io.Queue` |
| A long-lived background thread | `std.Thread.spawn` |
| A shared counter or flag | `std.atomic.Value` |
| Shared structure updated by several tasks | `std.Io.Mutex` beside the data |

`threadlocal var x: T = ...;` gives each thread its own copy of a global, for
the rare cases where that's what you need (per-thread caches, for example).

:::std
Concurrent Zig code passes `io` explicitly, prefers `Group` and `io.async` to
raw threads, gives each task its own output, keeps every mutex in the struct
it protects with `defer unlock` on the next line, and documents which lock
protects which fields. Atomics use the weakest ordering that's correct, with a
comment saying why. Tests for concurrent code run many times, since a passing
run proves little.
:::

## Summary

- A data race (unsynchronized shared access with a write) is undefined
  behavior, and a racy program can appear to work, especially in release
  builds.
- Share as little as possible: give each thread its own data and combine
  results afterwards.
- `std.Thread.spawn(.{}, f, args)` and `join` for OS threads.
- `std.Io.Mutex` (`.init`, `lockUncancelable(io)`, `unlock(io)`) protects
  shared data; keep it beside the data and the critical section short; take
  multiple locks in a fixed order.
- `std.atomic.Value(T)` for single shared values, with an explicit memory
  ordering.
- `io.async` returns a future to `await`; `std.Io.Group` runs many tasks and
  waits for all; `std.Io.Queue` connects producers and consumers; tasks can be
  cancelled.

## Exercises & Projects

### Drills

- Run the racy program five times in Debug and in ReleaseFast. Then fix it with a mutex and with an atomic.
- Spawn a thread that calls a method, passing `&self` as the first argument.
- Sum two halves of a range with `io.async` and `await`.
- Start ten tasks in a `Group`, each writing its index into its own slot of an array.
- Pass five numbers through a `std.Io.Queue` with a buffer of 2, and close it.
- Print `std.Thread.getCpuCount()`.

### Exercises

1. Parallel sum of a large array: split it into one chunk per CPU, sum each in a `Group` task, then add the partial sums. Measure the speedup over a single loop for 10⁶, 10⁷ and 10⁸ elements and explain the results.
2. Count primes below 10 million in parallel. Splitting the range evenly balances badly (why?); try interleaved chunks and compare.
3. A pipeline with two queues: one task reads lines (from a fixed list), a second upper-cases them, a third prints them. Close the queues in order so everything shuts down cleanly.
4. A thread-safe `Stats` struct (count, sum, min, max) with a mutex and an `add` method, updated from four threads. Then rewrite it with per-thread `Stats` merged at the end, and compare the speed.
5. Deliberately write a deadlock with two mutexes and two threads, observe it hang, and fix it with a lock order.

### ⭐ Project: mandel, a parallel Mandelbrot renderer

- **Time:** 2 sessions.
- **Roadmap:** the classic first parallel program, and a benchmark you'll reuse in chapter 31 (SIMD); renders to PPM like the roadmap's image projects.
- **Teaches:** splitting CPU-bound work with `std.Io.Group`, per-task output with no locks, measuring speedup, checking a parallel result against a sequential one.
- **MVP:**
  - `mandel W H OUT.ppm` renders the Mandelbrot set (for example the region from −2.5 to 1 on the real axis and −1 to 1 on the imaginary axis) at W × H pixels, with a colour gradient by escape time, as a binary PPM file.
  - A sequential renderer and a parallel one that splits the image into bands of rows, one `Group` task per band.
  - The two produce **byte-identical** images.
  - Prints the time each took and the speedup.
- **Build it step by step:**
  1. Create the project with `zig init` and a README with the spec and your time estimate. *Check: `zig build run` works.*
  2. Write `escapeTime(cr: f64, ci: f64, max_iter: u32) u32`. *Check: tests that the point 0 never escapes (returns `max_iter`) and that 3 + 0i escapes on the first iteration.*
  3. Write `renderRows(pixels: []u8, width: usize, row_start: usize, row_end: usize, height: usize)` filling RGB bytes for rows `row_start..row_end` only, where `pixels` holds just those rows (row `row_start` starts at `pixels[0]`), and a sequential `render` that calls it once with the whole buffer and rows `0..height`. *Check: a 4 × 4 render has the expected bytes for one known pixel.*
  4. Write the PPM output (`P6\n{W} {H}\n255\n` followed by the bytes) with a buffered file writer. *Check: the image opens in an image viewer and looks like the Mandelbrot set.*
  5. Write `renderParallel`: one `Group` task per band of rows, each calling `renderRows` on its own slice of `pixels` (`pixels[row_start * width * 3 .. row_end * width * 3]`), then `group.await`. *Check: a test that the parallel and sequential renders of a 200 × 100 image are byte-identical.*
  6. Time both with the clock from `std.Io` (find it in `lib/std/Io.zig`; `Clock.Timestamp`) at 1920 × 1080 with 1000 iterations, in ReleaseFast. *Check: the speedup is printed, and is more than 1.*
  7. Try 1, 2, 4, ..., 64 bands. Rows near the set's centre are much slower than rows near the edges, so a few large bands balance badly. *Check: a table of bands versus time in the README, with an explanation of the best value.*
- **Extensions:**
  - Interleave rows (task k renders rows k, k + n, k + 2n...) and compare the balance with contiguous bands.
  - Smooth colouring with the fractional escape count.
  - Animate a zoom by rendering a sequence of frames, with the frames themselves rendered in parallel.
- **Done when:** sequential and parallel output are byte-identical, the parallel version is measurably faster, there are no locks or shared mutable variables in the renderer, and the README explains the band-count results.
