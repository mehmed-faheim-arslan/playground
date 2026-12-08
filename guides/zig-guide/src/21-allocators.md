# Allocators

## What to expect from this chapter

So far every byte has lived on the stack, in a global, or in a string literal,
with a size fixed at compile time. Real programs need memory whose size is
only known at runtime: a file's contents, a list that grows, a tree built from
input. That's the heap.

In C, the heap is `malloc` and `free`, global functions that any code can call.
Zig has no global allocator. Code that needs heap memory takes an
**allocator** as a parameter, and uses it to allocate and free. That one
decision explains a lot about Zig: you can see from a function's signature
whether it allocates, you can give different parts of a program different
allocation strategies, and tests can use an allocator that catches every leak,
double free and use-after-free.

This chapter covers the `Allocator` interface, the allocators in the standard
library and when to use each, the ownership rules that keep allocation
correct, and how to prove in tests that your code frees everything, even when
allocation fails.

## Your first allocation

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    const gpa = init.gpa;

    const squares = try gpa.alloc(u64, 10);
    defer gpa.free(squares);

    for (squares, 0..) |*sq, i| sq.* = i * i;
    std.debug.print("{any}\n", .{squares});
}
```

```
{ 0, 1, 4, 9, 16, 25, 36, 49, 64, 81 }
```

- `init.gpa` is a general-purpose allocator that `main` receives (chapter 2's
  table). Its type is `std.mem.Allocator`, the interface every allocator
  provides.
- `gpa.alloc(u64, 10)` allocates room for ten `u64`s and returns a **slice**,
  `[]u64`. Not a pointer you have to pair with a length: the length comes
  with it.
- It can fail, with `error.OutOfMemory`, so it needs `try`. In C, a `malloc`
  that returns NULL is easy to ignore; here, the error union makes you decide.
- `defer gpa.free(squares)` frees it when `main` ends (chapter 17). `free`
  takes the same slice `alloc` returned; the allocator uses its length.
- The memory starts **undefined**, like C's `malloc`. Fill it before reading
  it.

### The `Allocator` interface

The methods you'll use:

| Method | Does | C equivalent |
|---|---|---|
| `alloc(T, n)` | allocate `n` `T`s, returns `![]T` | `malloc(n * sizeof(T))` |
| `free(slice)` | free memory from `alloc` | `free` |
| `create(T)` | allocate one `T`, returns `!*T` | `malloc(sizeof(T))` |
| `destroy(ptr)` | free memory from `create` | `free` |
| `realloc(slice, n)` | resize, possibly moving | `realloc` |
| `dupe(T, slice)` | allocate a copy | `strdup`, `memdup` |
| `dupeSentinel(T, slice, 0)` | a copy with a terminator | `strdup` |

And some functions elsewhere that take an allocator:

| Function | Does |
|---|---|
| `std.fmt.allocPrint(gpa, fmt, args)` | format into new memory (`asprintf`) |
| `std.mem.join(gpa, sep, parts)` | join strings with a separator |
| `std.mem.concat(gpa, T, parts)` | concatenate slices |

Pair them correctly: `alloc` with `free`, `create` with `destroy`. Mixing them
up is a bug that safe allocators catch.

:::good Take an `Allocator` parameter; never reach for a global one.
```zig-avoid
fn loadNames(path: []const u8) ![][]const u8 {
    const buf = try std.heap.page_allocator.alloc(u8, 4096);   // hidden choice
    ...
}
```
```zig-prefer
fn loadNames(gpa: std.mem.Allocator, path: []const u8) ![][]const u8 {
    const buf = try gpa.alloc(u8, 4096);
    ...
}
```
With the allocator as a parameter, the caller chooses the strategy (a leak-
checking allocator in tests, an arena for a request, a fixed buffer on an
embedded system), and the signature tells every reader that this function
allocates. The convention is to name it `gpa` (general-purpose) or `allocator`,
and pass it first.
:::

## What `init.gpa` catches

In Debug and ReleaseSafe builds, `init.gpa` is a `std.heap.SafeAllocator`: a
general-purpose allocator that also checks how you use it. Leak a buffer and
you hear about it when the program exits:

```
error(SafeAllocator): leaked [addr: 7fc8f4470408, len: 4 (0x4) align: 1] allocated at:
/home/you/leak.zig:4:31: 0x11e99a4 in main (leak.zig)
    const leak = try gpa.alloc(u8, 4);
                              ^
```

Free something twice, and it stops at the second `free`:

```
panic: double free of [addr: 7ff65baec408, len: 4 (0x4) align: 1]
```

Write to memory after freeing it, and it notices when it next checks that
memory:

```
panic: write after free at *7fbd86186408
```

Each report includes stack traces of where the memory was allocated and
freed. That's most of what Valgrind and AddressSanitizer find in C programs,
built in and on by default in Debug. In ReleaseFast and ReleaseSmall,
`init.gpa` is a fast allocator with no checks (`std.heap.smp_allocator`, or
`std.heap.c_allocator` when you link libc).

You can make your own instance, too, for code that doesn't get `init`:

```zig-frag
var safe: std.heap.SafeAllocator = .init(std.heap.page_allocator, .{});
defer _ = safe.deinit();   // returns the number of leaks, and logs them
const gpa = safe.allocator();
```

:::watch
Older code and tutorials use `std.heap.GeneralPurposeAllocator`
or `std.heap.DebugAllocator(.{})`. In 0.17.1 the first is gone and the second
is deprecated in favor of `SafeAllocator`. The usage pattern is the same: make
an instance, call `.allocator()`, `deinit` at the end.
:::

## Ownership

Allocation in Zig is manual, as in C, so the question "who frees this?" must
have one clear answer for every allocation. The rules that make that
manageable:

1. **Whoever allocates, frees**, unless ownership is explicitly handed over.
   Inside a function, that's `alloc` followed immediately by `defer free`.
2. **Returning allocated memory hands ownership to the caller.** The function
   uses `errdefer free` (so it frees on failure), and documents that the
   caller frees on success. Chapter 17's rule: `errdefer` for what you return,
   `defer` for what you don't.
3. **Free with the same allocator you allocated with.** Since the allocator is
   a parameter, the caller knows which one that is.

```zig
const std = @import("std");

/// Returns "first second". The caller owns the result and frees it with `gpa`.
fn joinWords(gpa: std.mem.Allocator, first: []const u8, second: []const u8) ![]u8 {
    const upper = try gpa.dupe(u8, first);
    defer gpa.free(upper); // temporary: never leaves this function

    for (upper) |*c| c.* = std.ascii.toUpper(c.*);
    return std.fmt.allocPrint(gpa, "{s} {s}", .{ upper, second });
}

test "joinWords" {
    const gpa = std.testing.allocator;
    const s = try joinWords(gpa, "hello", "world");
    defer gpa.free(s);
    try std.testing.expectEqualStrings("HELLO world", s);
}
```

`upper` is a temporary, so it's deferred. The `allocPrint` result is returned,
so it isn't; the caller (the test) frees it. The doc comment says so, because
ownership isn't in the type. A `[]u8` you own looks exactly like a `[]u8` that
points into someone else's buffer.

:::good Say who owns returned memory, in the doc comment and the name.
```zig-avoid
pub fn name(self: *const User) []const u8        // a view? a copy? who frees?
```
```zig-prefer
/// Returns a view into `self`; valid until `self` changes.
pub fn name(self: *const User) []const u8
/// Returns a new string. Caller owns it and frees it with `gpa`.
pub fn formatName(self: User, gpa: std.mem.Allocator) ![]u8
```
A function that takes an allocator and returns a slice almost always means "you
own this". One that doesn't take an allocator can't have allocated, so it's
returning a view. Keep to that convention and say it in the doc comment anyway.
:::

## `std.testing.allocator`

In tests, use `std.testing.allocator`. It's a `SafeAllocator` that **fails the
test** if anything leaks, as chapter 4 previewed:

```
1/1 t.test_0...OK
[SafeAllocator] (err): leaked [addr: 7f6a5b8181c0, len: 1 (0x1) align: 1] allocated at:
...
1 tests leaked memory.
error: the following test command failed with exit code 1:
```

The test body itself says `OK`, but the run as a whole fails because of the
leak, so `zig test` (and `zig build test`) exits with an error.

Every test of allocating code should use it. A leak then shows up as a failing
test the moment you introduce it, instead of as slowly growing memory in
production.

### Testing every failure: `checkAllAllocationFailures`

The happy path frees correctly. What about when the second of three
allocations fails? That path almost never runs, so it's where leaks hide.
`std.testing.checkAllAllocationFailures` finds them: it runs your test function
once to count its allocations, then again once per allocation, making that one
fail, and checks there's no leak each time.

```zig
const std = @import("std");

fn joinWords(gpa: std.mem.Allocator, a: []const u8, b: []const u8) ![]u8 {
    const first = try gpa.dupe(u8, a);
    errdefer gpa.free(first);
    const result = try std.fmt.allocPrint(gpa, "{s} {s}", .{ first, b });
    gpa.free(first);
    return result;
}

fn joinWordsWorks(gpa: std.mem.Allocator) !void {
    const s = try joinWords(gpa, "a", "b");
    gpa.free(s);
}

test "joinWords frees everything when any allocation fails" {
    try std.testing.checkAllAllocationFailures(std.testing.allocator, joinWordsWorks, .{});
}
```

The test function takes the allocator as its first parameter (the third
argument, `.{}`, holds any extra arguments). Comment out the `errdefer` and the
test fails with `MemoryLeakDetected`: when `allocPrint` fails, `first` leaks.
That's a bug you'd never find by running the program, found in a millisecond.

## Choosing an allocator

The standard library has several allocators, and choosing well is a real
design decision:

| Allocator | How it works | Use it for |
|---|---|---|
| `init.gpa` / `SafeAllocator` | general purpose, with checks in safe builds | the default |
| `std.heap.ArenaAllocator` | allocates from big blocks; frees everything at once | many allocations with one lifetime |
| `std.heap.FixedBufferAllocator` | allocates from a buffer you provide | no heap at all; bounded memory |
| `std.heap.page_allocator` | asks the OS for whole pages | backing other allocators |
| `std.heap.c_allocator` | C's `malloc` (needs libc) | C interop, fast general use |
| `std.heap.smp_allocator` | fast, thread-safe, no checks | ReleaseFast production |
| `std.testing.allocator` | `SafeAllocator` that fails tests on leaks | every test |

### Arenas

An **arena** is the allocator that changes how you design programs. It hands
out memory from large blocks and ignores `free`. When you're done, you free the
*whole arena* at once:

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    var arena: std.heap.ArenaAllocator = .init(init.gpa);
    defer arena.deinit(); // frees everything allocated below

    const a = arena.allocator();
    var total: usize = 0;
    for (0..1000) |i| {
        const line = try std.fmt.allocPrint(a, "line {d}", .{i});
        total += line.len;
        // no free: the arena owns it
    }
    std.debug.print("{d} bytes of text\n", .{total});
}
```

This prints `7890 bytes of text`. A thousand allocations, one `deinit`.

Arenas fit any work with a natural end: handling one request, compiling one
file, one frame of a game, parsing one document into a tree. Everything
allocated during that work lives exactly as long as the work, so you allocate
freely and free nothing until the end. A whole category of bug (a forgotten
`free` in some branch) disappears, and allocation becomes a pointer bump, which
is very fast.

The cost is that nothing is freed early, so an arena is wrong for a long-lived
loop that allocates a little on every iteration forever. Use an arena per
iteration instead, or `arena.reset(.retain_capacity)` at the end of each
iteration, which keeps the memory for reuse.

`init.arena` is an arena that lives as long as the whole process, for things
you'd never free anyway (parsed command-line options, configuration). It's a
`*std.heap.ArenaAllocator`, so pass `init.arena.allocator()` to functions that
take an `Allocator`.

:::good Use an arena for data with a single lifetime.
```zig-avoid
const root = try parseTree(gpa, text);
defer freeTree(gpa, root);     // a recursive free function to write and test
```
```zig-prefer
var arena: std.heap.ArenaAllocator = .init(gpa);
defer arena.deinit();
const root = try parseTree(arena.allocator(), text);   // nodes are never freed one by one
```
A tree, graph or AST built from input usually dies all at once. With an arena,
there's no free function to write, no way to leak a node on an error path, and
allocation is faster. The caller decides: the parser just takes an `Allocator`.
:::

### Fixed buffers

`FixedBufferAllocator` allocates out of a buffer you give it, typically a
stack array, and returns `error.OutOfMemory` when it runs out:

```zig
const std = @import("std");

pub fn main() void {
    var buffer: [64]u8 = undefined;
    var fba: std.heap.FixedBufferAllocator = .init(&buffer);
    const a = fba.allocator();

    const first = a.alloc(u8, 40) catch unreachable; // 64 bytes is enough for 40
    _ = first;
    if (a.alloc(u8, 40)) |_| {
        std.debug.print("allocated\n", .{});
    } else |err| {
        std.debug.print("second allocation: {t}\n", .{err});
    }
}
```

```
second allocation: OutOfMemory
```

It's how you use allocator-taking functions where there's no heap (embedded
systems, kernels, signal handlers) or where you want a hard memory limit. Since
the function only sees an `Allocator`, the same code works with a heap, an
arena or a fixed buffer.

### Composing allocators

Allocators wrap other allocators. An arena is built on a backing allocator
(`init.gpa` above), a `FailingAllocator` wraps another to inject failures (that's
what `checkAllAllocationFailures` uses), and you can write your own: a counting
allocator that tracks peak usage, for example. The `Allocator` interface is
just a pointer and a table of four functions (`alloc`, `resize`, `remap`,
`free`); chapter 24 shows how interfaces like it work.

## Out of memory

`error.OutOfMemory` is an error like any other, and it travels up with `try`.
For a command-line tool, passing it to `main` is usually the right handling:
the program reports it and exits. For a server, it's often the right call to
fail one request and carry on. For a library, the rule is simple: never crash
on allocation failure, return the error, and let the application decide.

:::std
In Zig projects, every function that allocates takes an `Allocator` parameter
(named `gpa` or `allocator`), returned memory is documented as owned by the
caller, and every test uses `std.testing.allocator`. Code with several
allocations on one path is tested with `checkAllAllocationFailures`. Arenas are
used deliberately for request- or phase-scoped data. Types that own memory
store their allocator or take it in `deinit(gpa)`; chapter 22 shows both styles.
:::

## Summary

- Code that allocates takes a `std.mem.Allocator`; there's no global `malloc`.
- `alloc`/`free` for slices, `create`/`destroy` for single values; allocation
  returns `error.OutOfMemory` on failure and memory starts undefined.
- `init.gpa` in safe builds detects leaks, double frees and use-after-free.
- Ownership: whoever allocates frees, unless it's returned; `defer` for
  temporaries, `errdefer` for returned memory; document it.
- Test with `std.testing.allocator`, and with `checkAllAllocationFailures` to
  cover every failure path.
- Arenas free everything at once, for data with one lifetime;
  `FixedBufferAllocator` works without a heap.
- Libraries return `OutOfMemory`; applications decide what it means.

## Exercises & Projects

### Drills

- Allocate a buffer and don't free it. Read the leak report.
- Free the same slice twice and read the panic.
- Write to a slice after freeing it, then allocate again, and read the report.
- Run the arena example with `init.gpa` instead of the arena and no frees. How many leaks are reported?
- Allocate more than a `FixedBufferAllocator`'s buffer holds.
- Remove an `errdefer` from a function with two allocations and watch `checkAllAllocationFailures` catch it.

### Exercises

Test-first, with `std.testing.allocator`, and `checkAllAllocationFailures` wherever there's more than one allocation.

1. `repeat(gpa, s: []const u8, n: usize) ![]u8`. Test `n = 0` (what should it return?).
2. `splitLines(gpa, text) ![][]const u8`, returning an allocated array of slices *into* `text`. Say in the doc comment what the caller frees (the array, not the lines).
3. `reverseWords(gpa, s) ![]u8`, allocating a new string with the words in reverse order.
4. A `StringBuilder` struct with `init(gpa)`, `append(self: *StringBuilder, s) !void` (growing with `realloc`, doubling the capacity), `toOwnedSlice() ![]u8` and `deinit()`. Test that appending 10 000 small strings works, and count how many times it reallocates.
5. A counting allocator that wraps another and records the number of allocations and the peak number of bytes in use. Use it to measure exercise 4. (You'll need to implement the `Allocator` vtable; read `lib/std/mem/Allocator.zig` and `lib/std/testing/FailingAllocator.zig` for a model.)

### ⭐ Project: ast, calc builds a tree

- **Time:** 2 sessions.
- **Roadmap:** Zig ladder step 7 (Allocators → interpreters); turns chapter 16's evaluate-while-parsing calculator into the parse-then-evaluate structure every interpreter and compiler uses.
- **Teaches:** allocating recursive data with `create`, arenas for a tree's single lifetime, ownership across a parse function, `checkAllAllocationFailures` on a real parser.
- **MVP:**
  - The calculator's parser builds a tree of `Node = union(enum) { number: i64, negate: *Node, binary: struct { op: Op, left: *Node, right: *Node } }` instead of evaluating directly.
  - `eval(node) !i64`, and `print(node)` showing the tree with indentation.
  - `calc --tree '1 + 2 * 3'` prints the tree, then the result.
  - The parser takes an `Allocator`; `main` passes an arena and frees the whole tree with one `deinit`.
- **Build it step by step:**
  1. Copy chapter 16's calc into a new commit. Write down its grammar functions and what each returns now. *Check: all existing tests pass.*
  2. Declare `Node` and `Op`. Write `eval(node: *const Node) !i64` with an exhaustive switch, and test it on hand-built trees made from stack variables. *Check: `(2 + 3) * -4` built by hand evaluates to `-20`.*
  3. Give `Parser` a `gpa: std.mem.Allocator` field and change `parsePrimary` to return `!*Node`, allocating with `self.gpa.create(Node)`. *Check: `parse("42")` with `std.testing.allocator` returns a node whose value is 42, and the test frees it with `destroy`.*
  4. Change `parseTerm` and `parseExpression` to build `.binary` nodes. Write `freeTree(gpa, node)`, a recursive free, for the tests. *Check: the precedence tests from chapter 16 pass via `eval(parse(...))`, with no leaks reported.*
  5. Add `errdefer` so that a parse error halfway through frees the nodes already built. *Check: `checkAllAllocationFailures` passes for `parse("1 + 2 * (3 - 4)")`, and parse errors such as `1 + * 2` report no leaks.*
  6. Switch `main` to an arena: `var arena: std.heap.ArenaAllocator = .init(init.gpa); defer arena.deinit();` and pass `arena.allocator()` to the parser. `freeTree` is no longer called outside tests. *Check: `calc '1 + 2'` reports no leaks in Debug.*
  7. Write `print(node, depth)` and the `--tree` option. *Check: `calc --tree '1 + 2 * 3'` shows `*` below `+`, and the result 7.*
- **Extensions:**
  - Constant folding: a pass that replaces `.binary` nodes with two numbers by a `.number` node, before evaluation.
  - Store nodes in an `ArrayList(Node)` and refer to children by `u32` index instead of pointer (come back after chapter 22). Compare memory use for a large expression.
  - Compile the tree to chapter 19's stackvm instructions.
- **Done when:** the tree-based calculator passes every chapter 16 test, `checkAllAllocationFailures` passes, the arena version leaks nothing, and the README explains why the arena is the right allocator for the tree.
