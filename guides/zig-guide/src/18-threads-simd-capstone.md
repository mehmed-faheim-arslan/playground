# Threads, Atomics, SIMD, and the Capstone

Last chapter. You have the whole core language. This one adds the two
performance tools the roadmap's simulation and emulation projects need, real
threads and SIMD vectors, and finishes with the CHIP-8 emulator.

## Threads

```zig
const std = @import("std");

fn partialSum(slice: []const u64, out: *u64) void {
    var s: u64 = 0;
    for (slice) |x| s += x;
    out.* = s;
}

pub fn main(init: std.process.Init) !void {
    const alloc = init.gpa;
    const data = try alloc.alloc(u64, 10_000_000);
    defer alloc.free(data);
    for (data, 0..) |*x, i| x.* = i;

    const n_threads = 4;
    var sums: [n_threads]u64 = undefined;
    var threads: [n_threads]std.Thread = undefined;
    const chunk = data.len / n_threads;
    for (&threads, 0..) |*t, i| {
        const end = if (i == n_threads - 1) data.len else (i + 1) * chunk;
        t.* = try std.Thread.spawn(.{}, partialSum, .{ data[i * chunk .. end], &sums[i] });
    }
    for (threads) |t| t.join();

    var total: u64 = 0;
    for (sums) |s| total += s;
    std.debug.print("{d}\n", .{total});
}
```

`std.Thread.spawn(config, function, args_tuple)` starts an OS thread, and
`join` waits for it. The design is "share nothing": each thread gets its own
slice and its own output slot. There are no locks, so there are no races.

## Mutexes and atomics (0.17: `std.Io.Mutex`)

```zig
const std = @import("std");

var counter = std.atomic.Value(u64).init(0);
var mutex: std.Io.Mutex = .init;
var shared_total: u64 = 0;

fn work(io: std.Io) void {
    for (0..100_000) |_| {
        _ = counter.fetchAdd(1, .monotonic);       // lock-free counter
        mutex.lockUncancelable(io);                // in 0.17 the mutex lives in std.Io
        defer mutex.unlock(io);
        shared_total += 1;
    }
}

pub fn main(init: std.process.Init) !void {
    var threads: [4]std.Thread = undefined;
    for (&threads) |*t| t.* = try std.Thread.spawn(.{}, work, .{init.io});
    for (threads) |t| t.join();
    std.debug.print("{d} {d}\n", .{ counter.load(.monotonic), shared_total });
}
```

:::watch
In 0.17 `std.Thread.Mutex` no longer exists. Use `std.Io.Mutex` (initialized
with `.init`), which takes the `io` handle: `lock(io)` can be cancelled (so
it returns an error union), and `lockUncancelable(io)` can't. Pass `init.io`
into your threads. Older tutorials won't compile here, so check
`lib/std/Io.zig` for `Mutex`, `Condition` and `RwLock`.
:::

Unlike Rust, Zig doesn't stop data races at compile time. Use the same
discipline as in C: share nothing where possible, otherwise exactly one
mutex per piece of shared state, and atomics for counters and flags. Zig can
build with ThreadSanitizer too (`-fsanitize-thread`).

## SIMD with `@Vector`

```zig
const std = @import("std");

test "vectors" {
    const V = @Vector(4, f32);
    const a: V = .{ 1, 2, 3, 4 };
    const b: V = @splat(10);                       // all lanes 10
    const c = a * b + a;                           // lane-wise ops
    try std.testing.expectEqual(@as(f32, 110), @reduce(.Add, c));
    const mask = c > @as(V, @splat(20));           // vector of bools
    try std.testing.expectEqual(3, std.simd.countTrues(mask));   // 22, 33, 44
    const arr: [4]f32 = c;                         // vectors coerce to arrays
    try std.testing.expectEqual(44, arr[3]);
}
```

`@Vector(N, T)` maps onto SSE/AVX/NEON registers. Arithmetic and comparisons
work lane by lane, `@splat` broadcasts a scalar, `@reduce` folds lanes, and
`@select(T, mask, a, b)` chooses per lane. The same code compiles to whatever
SIMD the target has. In C you'd write intrinsics per architecture. This is
what makes the Mandelbrot project below fast, and wc's newline counting
(chapter 10's extension).

:::std
Ship in **ReleaseSafe** unless a measurement says otherwise, and assert
invariants with `std.debug.assert` (checked in Debug and ReleaseSafe).
TigerBeetle's **TigerStyle**, the best-known Zig engineering standard, asks
for at least two assertions per function on average, bounded loops, and no
recursion. Chapter 19 summarizes it.
:::

## Exercises & Projects

### Drills

- Run the threaded sum with 1, 2, 4 and 8 threads in ReleaseFast and time each.
- Remove the mutex from `work` and run several times. Is `shared_total` wrong? Try building with `-fsanitize-thread`.
- Replace the atomic counter with a plain `u64` and `+= 1`. Compare results.
- Print `@sizeOf(@Vector(8, f32))` and `@sizeOf(@Vector(3, f32))`.
- Write `@select` to compute a lane-wise `max` of two vectors.

### Exercises

1. A parallel word counter: split a big file into chunks at whitespace boundaries, count per thread, merge.
2. Producer/consumer with `std.Io.Mutex` + `std.Io.Condition` around a ring buffer (look up their signatures in `lib/std/Io.zig`).
3. SIMD dot product of two `[]f32` with an `@Vector(8, f32)` main loop and a scalar tail; compare speed with the scalar loop.
4. SIMD byte search: find all `'\n'` in a buffer using `@Vector(32, u8)` comparisons and `@reduce(.Or, ...)` to skip empty blocks.
5. A thread pool with a fixed set of workers pulling job indices from an atomic counter (`fetchAdd`), with no queue at all. That's a common pattern for "parallel for".

### ⭐ Project: Parallel SIMD Mandelbrot

- **Time:** 1 week.
- **Roadmap:** the seed of Weird Shelf "Deep-zoom Mandelbrot" (§12.3) and the `../projects.html` SIMD/Mandelbrot entry; a showcase of the performance tools in one image.
- **Teaches:** `@Vector` arithmetic with masks, row-parallel threads, measurement.
- **MVP:**
  - Render the Mandelbrot set to a PPM (then BMP from chapter 15's exercise) at 1920×1080, 1000 max iterations, smooth coloring.
  - Three versions with identical output: scalar; `@Vector(8, f64)` lanes (iterate 8 pixels at once, `@select` to freeze escaped lanes, stop when all lanes escaped); SIMD + N threads by rows (an atomic row counter).
  - A timing table: scalar vs SIMD vs SIMD+threads, at ReleaseFast.
- **Extensions:** zoom animation frames; switch to fixed-point or double-double arithmetic for deeper zooms (the start of the deep-zoom project); Julia sets.
- **Done when:** all three versions produce byte-identical images; the README shows the image and the speedup table.

### ⭐ Capstone: CHIP-8 emulator in Zig (roadmap #11 or its port)

- **Time:** 2–6 weeks.
- **Roadmap:** #11 CHIP-8 (§12 Stage 2.5), or #15's alternative "port CHIP-8 to Zig". Reuses chapter 12's decoder unchanged.
- **MVP:**
  - `Chip8` struct: `mem: [4096]u8`, `v: [16]u8`, `i: u16`, `pc: u16`, `stack` (your chapter 13 `Stack(u16, 16)`), timers, `display: [32][64]bool` (or a packed bitset), keypad.
  - `fn step(self: *Chip8) !void` = fetch, then chapter 12's `decode`, then a `switch` over the tagged union. Wrapping arithmetic with `+%` and the VF flag via `@addWithOverflow`/`@subWithOverflow`.
  - Headless tests per opcode; then the Timendus test-suite ROMs pass.
  - A frontend: terminal rendering with half-blocks first; then raylib through `build.zig` (chapter 17) for a window, keys and a beep.
- **Extensions:** quirks configuration (shift/load-store/jump variants), SUPER-CHIP, save states (`@memcpy` the whole struct!), a debugger view, and a build for the Pico handheld (roadmap §12.6 "CHIP-8 handheld"), cross-compiled from the same core module.
- **Done when:** test ROMs pass; five public-domain games are playable; the CPU core module has no frontend dependencies and builds for both your desktop and a `thumb` target. Then open the [project catalog](projects.html) and the Tier 0–3 specs in [`../projects.html`](../projects.html) and pick what's next.
