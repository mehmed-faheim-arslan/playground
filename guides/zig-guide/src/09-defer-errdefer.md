# `defer` and `errdefer`: Cleanup You Can't Forget

You know the C cleanup ladder:

```c
int f(void) {
    char *a = malloc(100); if (!a) goto fail0;
    FILE *b = fopen(...);  if (!b) goto fail1;
    char *c = malloc(200); if (!c) goto fail2;
    /* work */
    free(c); fclose(b); free(a); return 0;
fail2: fclose(b);
fail1: free(a);
fail0: return -1;
}
```

It works, but every new resource means editing labels in two places, and the
order has to be kept exactly mirrored by hand. Zig replaces all of it with
two keywords.

## `defer`

```zig
const std = @import("std");

test "defer runs at scope exit, in reverse order" {
    var log: [3]u8 = undefined;
    var n: usize = 0;
    {
        defer { log[n] = 'a'; n += 1; }
        defer { log[n] = 'b'; n += 1; }
        defer { log[n] = 'c'; n += 1; }
    }
    try std.testing.expectEqualStrings("cba", log[0..n]);
}
```

`defer stmt;` runs `stmt` when the **enclosing block** exits, however it
exits: normal end, `return`, `break`, or an error propagating through `try`.
Several defers run in reverse order, so whatever was acquired last is
released first. The idiom is to put the release on the line right after the
acquire:

```zig-frag
const buf = try alloc.alloc(u8, 4096);
defer alloc.free(buf);
const file = try std.Io.Dir.cwd().openFile(io, path, .{});
defer file.close(io);
```

That way you can check acquisition and release on adjacent lines, and they
can't drift apart.

## `errdefer`: cleanup only on failure

Sometimes a function builds something and hands it to the caller. On
success, the caller owns it and you must *not* free it. On failure halfway
through, you must free whatever you've built so far. That's `errdefer`:

```zig
const std = @import("std");

const Pair = struct {
    a: []u8,
    b: []u8,
    fn deinit(self: Pair, alloc: std.mem.Allocator) void {
        alloc.free(self.a);
        alloc.free(self.b);
    }
};

fn makePair(alloc: std.mem.Allocator, n: usize) !Pair {
    const a = try alloc.alloc(u8, n);
    errdefer alloc.free(a);              // only if a later step fails
    const b = try alloc.alloc(u8, n * 2);
    errdefer alloc.free(b);
    if (n == 0) return error.Empty;      // both errdefers fire here
    @memset(a, 1);
    @memset(b, 2);
    return .{ .a = a, .b = b };          // success: no errdefer runs; caller owns both
}

test "errdefer frees partial work on failure" {
    const p = try makePair(std.testing.allocator, 4);
    defer p.deinit(std.testing.allocator);
    try std.testing.expectEqual(8, p.b.len);
    try std.testing.expectError(error.Empty, makePair(std.testing.allocator, 0));
    // std.testing.allocator fails this test if anything leaked
}
```

`std.testing.allocator` fails the test if any allocation isn't freed, so
this test *proves* the failure path doesn't leak. (Allocators are chapter 14;
for now, `alloc.alloc(u8, n)` is malloc and `alloc.free(x)` is free.)

## The scope trap

:::watch
`defer` runs at the end of the **block**, not the function. A `defer`
inside a loop body runs once per iteration, at the end of that iteration.
That's correct for per-iteration resources, like opening each file in a
list, and a bug if you meant "close at the end of the function". Say
"end of this block" out loud as you write each `defer`.
:::

```zig
const std = @import("std");

test "defer in a loop runs every iteration" {
    var opened: u32 = 0;
    var closed: u32 = 0;
    for (0..3) |_| {
        opened += 1;
        defer closed += 1;               // runs at the end of each iteration
        try std.testing.expectEqual(opened - 1, closed);
    }
    try std.testing.expectEqual(3, closed);
}
```

## `defer` vs RAII

C++ and Rust run destructors automatically. Zig deliberately doesn't. There
are no hidden calls, and cleanup is always written where you can see it.
The trade-off is that you must write the `defer`. The benefit is that
reading a function tells you exactly what runs and when. The conventions
that make this work: types with resources have a `deinit` method; whoever
calls `init` (or `alloc`, or `open`) writes the `defer x.deinit()`.

:::std
The standard-library convention: types holding resources expose
`init`/`deinit`; whoever calls `init` writes `defer x.deinit()` on the next
line; functions that build and return something use `errdefer` for each
partial step. Reviewers look for that pairing on every acquisition.
:::

## Exercises & Projects

### Drills

- Predict, then test, the order of three `defer`s and two `errdefer`s when the function returns an error after the third acquisition.
- Put a `defer` in a loop and print inside it to watch it run per iteration.
- Remove one `errdefer` from `makePair` and run the test. Read the leak report from `std.testing.allocator`.
- Use `errdefer |err| std.debug.print("failed: {s}\n", .{@errorName(err)});` to log the error that triggered cleanup.
- Write a `defer` that captures a variable and changes it after. What value does the deferred code see?

### Exercises

1. Rewrite the C cleanup-ladder function at the top of this chapter in Zig with three resources and test every failure point (use `std.testing.FailingAllocator` to make the Nth allocation fail).
2. `fn readTwoFiles(io, alloc, a, b) ![2][]u8` returning both contents; the first buffer must be freed if the second read fails.
3. A `Timer` struct with `start()` and a `defer t.report("label")` pattern to time blocks.
4. A function that writes a temp file and `defer`s its deletion, then fails mid-way. Confirm the file is gone.
5. Build a 3-level nested data structure (struct of slices of slices) with `errdefer` at each level; test with `FailingAllocator` at every possible failure index.

### ⭐ Project: safecp, crash-safe file copy

- **Time:** 2 sessions.
- **Roadmap:** Stage 2 "tools" and a preview of the crash-safety thinking in #17 Bitcask.
- **Teaches:** `defer`/`errdefer` with real OS resources, the write-temp-then-rename pattern, error handling at each step.
- **MVP:**
  - `safecp SRC DST` copies through a fixed buffer, writing to `DST.tmp-<random>` first, then `rename`s it over `DST` (an atomic replace on POSIX).
  - Every failure (open, read, write, rename) removes the temp file via `errdefer` and leaves an existing `DST` untouched.
  - Clear error messages with `@errorName`.
- **Extensions:** fsync the file and the directory before rename (read about why both are needed); preserve permissions; copy directories recursively with the same guarantees.
- **Done when:** a test script kills `safecp` at random moments (`timeout -s KILL`) and checks that `DST` is always either the old file or the complete new one, never partial; README explains the guarantee.
