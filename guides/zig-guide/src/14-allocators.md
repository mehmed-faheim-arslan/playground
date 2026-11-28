# Memory: Allocators You Can See

C has one allocator, `malloc`, and it's global. You can't see which
functions allocate. You can't swap in a faster one for one subsystem, and
you find leaks with Valgrind afterwards.

Zig's rule: **a function that allocates takes an allocator as a
parameter.** Which allocator to use is the caller's decision, and you can
tell from a function's signature whether it allocates.

## The interface

`std.mem.Allocator` is a small interface (a pointer plus a vtable, the same
pattern C uses with `struct file_operations`). The calls you'll use:

```zig
const std = @import("std");

test "allocator basics" {
    const alloc = std.testing.allocator;     // fails the test on any leak

    const buf = try alloc.alloc(u8, 100);    // []u8 of 100 bytes (like malloc)
    defer alloc.free(buf);
    @memset(buf, 0);

    const p = try alloc.create(i64);         // one item (like malloc(sizeof(i64)))
    defer alloc.destroy(p);
    p.* = 42;

    const copy = try alloc.dupe(u8, "hello"); // like strdup
    defer alloc.free(copy);

    var grown = try alloc.alloc(u32, 4);
    grown = try alloc.realloc(grown, 8);     // like realloc
    defer alloc.free(grown);

    try std.testing.expectEqual(8, grown.len);
}
```

The `alloc`/`free` pair matches `malloc`/`free`, `create`/`destroy` is for
single items, and every allocation can fail with `error.OutOfMemory`, which
`try` propagates. Out-of-memory is an ordinary error you can test, not a
NULL nobody checks.

## Choosing an allocator

| Allocator | What | Use for |
|---|---|---|
| `init.gpa` (in `main`) | the runtime's general-purpose allocator | default in programs |
| `std.heap.DebugAllocator(.{})` | tracks every allocation; reports leaks, double frees, use-after-free | development |
| `std.testing.allocator` | DebugAllocator for tests: **a leak fails the test** | every test |
| `std.heap.ArenaAllocator` | bump allocation; `deinit` frees everything at once | parsers, per-request work, compilers |
| `std.heap.FixedBufferAllocator` | allocates from a buffer you give it; no heap at all | embedded, hot paths |
| `std.heap.page_allocator` | straight to the OS (mmap) | backing other allocators |
| `std.testing.FailingAllocator` | fails the Nth allocation | testing error paths |

```zig
const std = @import("std");

test "arena: free everything at once" {
    var arena: std.heap.ArenaAllocator = .init(std.testing.allocator);
    defer arena.deinit();                       // one free for all of it
    const a = arena.allocator();

    var it = std.mem.tokenizeScalar(u8, "alpha beta gamma delta", ' ');
    var count: usize = 0;
    while (it.next()) |word| {
        _ = try a.dupe(u8, word);               // never freed individually
        count += 1;
    }
    try std.testing.expectEqual(4, count);
}

test "fixed buffer: no heap at all" {
    var backing: [256]u8 = undefined;
    var fba: std.heap.FixedBufferAllocator = .init(&backing);
    const a = fba.allocator();
    const xs = try a.alloc(u32, 16);
    try std.testing.expectEqual(16, xs.len);
    try std.testing.expectError(error.OutOfMemory, a.alloc(u8, 1000));
}
```

:::why
Arenas change how you design programs. A compiler allocates millions of
AST nodes and frees them all at the end. A server allocates per-request
and frees when the request finishes. With an arena, both become "allocate
freely, one `deinit`", which is faster than `malloc` and makes leaks
impossible within that lifetime. Most of the roadmap's interpreters and
parsers want this.
:::

## The standard containers take allocators too

```zig
const std = @import("std");

test "ArrayList and HashMap" {
    const gpa = std.testing.allocator;

    var list: std.ArrayList(u32) = .empty;      // unmanaged: no allocator stored
    defer list.deinit(gpa);
    for (0..10) |i| try list.append(gpa, @intCast(i * i));
    try std.testing.expectEqual(81, list.items[9]);
    try std.testing.expectEqual(@as(?u32, 81), list.pop());

    var counts: std.StringHashMap(u32) = .init(gpa);
    defer counts.deinit();
    var it = std.mem.tokenizeScalar(u8, "a b a c a b", ' ');
    while (it.next()) |w| {
        const gop = try counts.getOrPut(w);
        if (!gop.found_existing) gop.value_ptr.* = 0;
        gop.value_ptr.* += 1;
    }
    try std.testing.expectEqual(3, counts.get("a").?);
    try std.testing.expectEqual(@as(?u32, null), counts.get("z"));
}
```

`std.ArrayList(T)` is *unmanaged*: it doesn't store the allocator, so you pass
it to every call that might allocate (`append(gpa, x)`, `deinit(gpa)`).
That's more typing, but it's obvious at every call whether memory can be
allocated. `std.StringHashMap` and `std.AutoHashMap` store their allocator
(`.init(gpa)`); unmanaged variants exist too.

:::watch
A `StringHashMap` stores the key *slice*, not a copy of the bytes. If the key
came from a buffer you reuse (like a line reader's buffer), every key will
end up pointing at the same changing memory. `dupe` keys into an arena or
the map's allocator when they need to outlive the input. This is the Zig
version of the lifetime problems Rust checks for at compile time.
:::

## Ownership conventions

There's no borrow checker, so Zig relies on conventions, and std follows
them strictly:

1. A function that returns allocated memory says so in its name or docs
   (`alloc`, `dupe`, `toOwnedSlice`), and **the caller frees it**.
2. Types with resources have `init` and `deinit`. Whoever calls `init` writes
   `defer x.deinit()` on the next line.
3. `errdefer` frees partial work when building something fails (chapter 9).
4. Every test uses `std.testing.allocator`, so leaks fail CI.

:::std
Convention across std and serious Zig codebases: a function that allocates
takes an `std.mem.Allocator` and documents who frees the result.
`std.testing.checkAllAllocationFailures` tests every out-of-memory path
automatically. Safety-focused codebases (TigerBeetle's **TigerStyle**) go
further and allocate everything at startup (chapter 19).
:::

## Exercises & Projects

### Drills

- Remove a `defer free` in a test and read the leak report (it includes the allocation's stack trace).
- Free twice under `DebugAllocator` and read the report.
- Use `FailingAllocator` with `.fail_index = 0` on a function that allocates twice; check that it returns `error.OutOfMemory` and doesn't leak.
- Store keys from a reused buffer in a `StringHashMap` and watch them all change. Fix it with `dupe`.
- Run an arena-based tokenizer under `std.testing.allocator` as the arena's backing allocator; confirm one `deinit` is enough.

### Exercises

1. `fn readLines(alloc, text: []const u8) ![][]const u8` returning an owned slice of slices (pointing into `text`). Who frees what? Write it down in a doc comment, then test.
2. `fn joinWords(alloc, words: []const []const u8, sep: []const u8) ![]u8`, tested for no leaks and with `FailingAllocator` at every index.
3. Word frequency with `StringHashMap`, keys duplicated into an arena, top 10 printed by sorting the entries.
4. A string builder struct wrapping `std.ArrayList(u8)` with `appendFmt` (`std.ArrayList(u8)` has `print(gpa, fmt, args)` in 0.17.1; read its source in `lib/std/array_list.zig`).
5. Implement a bump allocator yourself as a struct with `alloc(n, alignment)` and `reset()`, using `std.mem.alignForward`. Then read `lib/std/heap/arena_allocator.zig`.

### ⭐ Project: hashmap-zig, the dslab hash table (roadmap #5)

- **Time:** 1–2 weeks.
- **Roadmap:** #5 Data-structures lab (§12 Stage 2): "the project that makes clox possible; don't rush". clox's hash table is exactly this design.
- **Teaches:** generic types + allocators, open addressing, tombstones, resizing, leak-free tests, benchmarking.
- **MVP:**
  - `fn HashMap(comptime K: type, comptime V: type, comptime hash: fn (K) u64, comptime eql: fn (K, K) bool) type` with linear probing, tombstones, and load-factor growth (max 0.75).
  - `init`, `deinit(alloc)`, `put(alloc, k, v)`, `get(k) ?V`, `remove(k) bool`, `count()`, and an iterator.
  - Tests: randomized operations mirrored against `std.AutoHashMap`, checked after every step; zero leaks under `std.testing.allocator`; `FailingAllocator` during growth leaves the map unchanged and valid.
- **Extensions:** Robin Hood hashing (probe-length variance); a `StringKey` variant with FNV-1a; benchmark against `std.AutoHashMap` for 1M inserts/lookups in ReleaseFast.
- **Done when:** the randomized mirror test runs 1M operations green; README with a probing diagram and benchmark table.
