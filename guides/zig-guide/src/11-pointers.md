# Pointers

## What to expect from this chapter

If you've finished the C guide, you know what a pointer is: the address of a
value in memory. Zig's pointers are the same thing at runtime, the same eight
bytes on a 64-bit machine. What's different is how much the type tells you.

In C, a `char *` might point to one char, to the first of a hundred, or to
nothing at all, and only the documentation (or a crash) tells you which. Zig
splits that into separate types: a pointer to exactly one value, a pointer to
an unknown number of values, a pointer to a fixed-size array, a slice
(pointer plus length, next chapter), and an *optional* pointer when "nothing"
is allowed. Ordinary pointers can't be null. Once you know which type you
have, you know what you can do with it, and the compiler stops you doing the
rest.

## Taking an address and following it

```zig
const std = @import("std");

pub fn main() void {
    var n: u32 = 41;
    const p = &n; // p points to n

    p.* += 1; // follow the pointer and change what's there
    std.debug.print("{d} {d}\n", .{ n, p.* });
    std.debug.print("{}\n", .{@TypeOf(p)});
}
```

```
42 42
*u32
```

- `&n` takes the address of `n`, as in C.
- `*u32` is the type "pointer to a `u32`". The star goes *before* the type
  it points to, and the whole thing reads left to right.
- `p.*` **dereferences**: it's the value `p` points to. C writes that `*p`.
  Zig's postfix form chains without parentheses: `a.b.*.c` instead of
  `(*a->b).c`.

Notice that `p` is a `const`, even though we changed `n` through it. The
`const` applies to `p` itself (it'll always point to `n`), not to the value it
points to. What it points to is controlled by the pointer *type*, next.

## Pointers to constants

```zig-err
pub fn main() void {
    const n: u32 = 1;
    const p = &n; // p is a *const u32
    p.* = 2;
}
```

```
error: cannot assign to constant
```

Taking the address of a `const` gives a `*const u32`: a pointer through which
you can read but not write. Taking the address of a `var` gives a `*u32`, and
a `*u32` converts automatically to a `*const u32` (giving up the right to
write is always safe). The other direction doesn't:

```
error: expected type '*u32', found '*const u32'
note: cast discards const qualifier
```

That's C's `const int *`, with one improvement: in C you can cast `const` away
and write anyway, and Zig has no ordinary cast that does it (`@constCast`
exists, and you should feel bad using it).

:::good Make pointer parameters `*const` unless the function writes.
```zig-avoid
fn printPoint(p: *Point) void { std.debug.print("{d},{d}\n", .{ p.x, p.y }); }
```
```zig-prefer
fn printPoint(p: Point) void { std.debug.print("{d},{d}\n", .{ p.x, p.y }); }
fn moveRight(p: *Point) void { p.x += 1; }
```
A function that only reads should usually take the value itself (chapter 9:
the compiler passes big values by reference anyway). When you do need a
pointer to read through, make it `*const T`. Then `*T` in a signature means
exactly one thing: *this function changes your value*. That's the `const` the
C guide asked you to put on what a pointer points to, enforced by default.
:::

## Pointers as parameters

The main use of a single-item pointer is letting a function change the
caller's variable. (`Point` below is a struct with two fields, declared and
filled in much as in C; chapter 13 covers structs properly.)

```zig
const std = @import("std");

const Point = struct { x: i32, y: i32 };

fn increment(counter: *u32) void {
    counter.* += 1;
}

fn moveRight(p: *Point) void {
    p.x += 1; // no p.*.x needed
}

pub fn main() void {
    var hits: u32 = 0;
    increment(&hits);
    increment(&hits);

    var pos = Point{ .x = 1, .y = 2 };
    moveRight(&pos);

    std.debug.print("hits {d}, pos {d},{d}\n", .{ hits, pos.x, pos.y });
}
```

```
hits 2, pos 2,2
```

The `&` at the call site is visible: when you read `increment(&hits)`, you
know `hits` may change. When you read `printPoint(pos)`, you know it won't.

Look at `moveRight`: `p.x` works directly on a pointer to a struct. Zig
dereferences automatically for field access, so there's no `->` operator. The
same applies to methods (chapter 13). You only need `.*` for the whole value:
`p.*` is the `Point`, `p.x` is its field.

## Pointers can't be null

```zig-err
pub fn main() void {
    const p: *u32 = null;
    _ = p;
}
```

```
error: expected type '*u32', found '@TypeOf(null)'
```

A `*u32` always points to a `u32`. When "no value" is a real possibility, you
say so in the type with an **optional pointer**, `?*u32`, and the compiler
makes you check it before use:

```zig
const std = @import("std");

pub fn main() void {
    var n: u32 = 42;
    var maybe: ?*u32 = null;

    if (maybe) |p| {
        std.debug.print("points to {d}\n", .{p.*});
    } else {
        std.debug.print("nothing\n", .{});
    }

    maybe = &n;
    if (maybe) |p| {
        std.debug.print("points to {d}\n", .{p.*});
    }
}
```

```
nothing
points to 42
```

`if (maybe) |p|` runs its body only when `maybe` isn't null, and inside it `p`
is a plain `*u32` that can't be null. Optionals in general are chapter 14's
subject; what matters here is that a `?*u32` costs nothing extra. It's still
one pointer-sized word, with address 0 meaning null, exactly like a C pointer.
The only difference is that the compiler knows which pointers might be null
and which can't.

That's Tony Hoare's "billion-dollar mistake" fixed at zero runtime cost. In C,
every pointer might be NULL, so either every function checks (and you wonder
whether it's necessary) or nobody does (and you wonder why it crashed).

## Pointers to arrays and many-item pointers

A pointer to an array, `*[4]u8`, knows the array's length, because it's part
of the type:

```zig
const std = @import("std");

pub fn main() void {
    var arr = [_]u8{ 10, 20, 30, 40 };
    const pa = &arr; // *[4]u8

    pa[1] = 21; // index through the pointer directly
    std.debug.print("{} len {d}: {any}\n", .{ @TypeOf(pa), pa.len, arr });

    for (pa) |*b| b.* += 1; // and loop over it
    std.debug.print("{any}\n", .{arr});
}
```

```
*[4]u8 len 4: { 10, 21, 30, 40 }
{ 11, 22, 31, 41 }
```

Indexing, `.len` and `for` work through a pointer to an array as they do on
the array, and indexes are still bounds-checked. This is what you were doing
in chapter 7 when you wrote `for (&scores) |*s|`: `&scores` is a `*[3]u32`,
and looping over it gives pointers to the elements.

Then there's the C kind of pointer, which points to "some number of" values
with no length: the **many-item pointer**, `[*]T`.

```zig
const std = @import("std");

pub fn main() void {
    var arr = [_]u8{ 10, 20, 30, 40 };
    const many: [*]u8 = &arr;

    std.debug.print("{d} {d}\n", .{ many[2], (many + 1)[0] });
}
```

```
30 20
```

A `[*]u8` supports indexing and pointer arithmetic (`many + 1`), like a C
`char *`. It has no `.len`, so indexing **can't be bounds-checked**. You'll see
`[*]T` mainly at the boundary with C (chapter 29), where C functions take and
return such pointers. In Zig code, you convert it to a slice as soon as you
know the length, and work with the slice.

A single-item pointer `*T` supports neither:

```
error: type '*u32' does not support indexing
error: incompatible types: '*u32' and 'comptime_int'    (for p + 1)
```

That's deliberate. A pointer to one value has no "next element", so pointer
arithmetic on it is always a bug.

### The pointer types so far

| Type | Points to | Index? | `.len`? | Arithmetic? | Null? |
|---|---|---|---|---|---|
| `*T` | exactly one `T` | no | no | no | no |
| `*[N]T` | an array of `N` | yes, checked | yes | no | no |
| `[*]T` | an unknown number | yes, unchecked | no | yes | no |
| `[]T` (chapter 12) | a run of known length | yes, checked | yes | no | no |
| `?*T`, `?[*]T` | as above, or nothing | after checking | | | yes |
| `[*c]T` (chapter 29) | C's anything-pointer | yes | no | yes | yes |

Each one can have `const` after the star: `*const T`, `[*]const T`,
`[]const T`.

## Pointers to pointers

They work as you'd expect:

```zig-frag
var n: u32 = 1;
var p: *u32 = &n;
const pp: **u32 = &p;
pp.*.* = 7; // n is now 7
```

You'll rarely need them in Zig. In C, `char **` usually means either "an array
of strings" or "a function wants to change my pointer", and both have better
spellings in Zig: a slice of slices (`[]const []const u8`) and a returned
value.

## Dangling pointers

A pointer is only valid while the thing it points to exists. Return the
address of a local variable, and you return a pointer to stack memory that's
reused by the next function call. The simplest case is caught:

```zig-err
fn broken() *u32 {
    var local: u32 = 5;
    return &local;
}

pub fn main() void {
    _ = broken();
}
```

```
error: returning address of expired local variable 'local'
note: declared runtime-known here
```

But only the simplest case. Put the pointer inside a struct, or return a slice
of a local array (`return buf[0..];`), and it compiles. When I ran such a
program, reading the dangling pointer happened to give the old value, 5. That's
the worst possible outcome: the bug is invisible until the stack gets reused
and the value changes under you.

:::watch
Zig doesn't have a borrow checker. It catches dangling pointers in obvious
cases and leaves the rest to you, as C does. The rule is C's: **never keep a
pointer to something that lives shorter than the pointer.** Locals die when
their function returns, and heap memory dies when it's freed (chapter 21).
When a function needs to give its caller memory, it either fills a buffer the
caller passes in, or allocates with an allocator the caller passes in. Both
patterns appear in the next chapters.
:::

:::good Let the caller own the memory: fill a buffer you're given.
```zig-avoid
fn formatId(id: u32) []const u8 {
    var buf: [16]u8 = undefined;
    return std.fmt.bufPrint(&buf, "ID-{d}", .{id}) catch unreachable;  // dangles
}
```
```zig-prefer
fn formatId(buf: []u8, id: u32) ![]const u8 {
    return std.fmt.bufPrint(buf, "ID-{d}", .{id});
}
// caller: var buf: [16]u8 = undefined; const s = try formatId(&buf, 42);
```
The returned slice points into memory the caller controls and knows the
lifetime of. The standard library's `std.fmt.bufPrint` (chapter 12) and many
other functions work this way. (`[]u8` is a slice and `![]const u8` can fail;
chapters 12 and 15 cover both.)
:::

## Addresses as numbers

`@intFromPtr(p)` gives a pointer's address as a `usize`, and `@ptrFromInt(n)`
goes the other way. You need these for hardware registers at fixed addresses
(embedded and OS work) and for printing an address while debugging (or use
`{*}` in a format string). Everything else that converts between pointer
types, like `@ptrCast` and `@alignCast`, is chapter 32's subject, together with
the alignment rules behind them.

## The `_ = &x;` trick, explained

Since chapter 5, small examples have had lines like this:

```zig-frag
var x: u8 = 250;
_ = &x;
```

Now you can read it: take `x`'s address and discard it. Because the address
has been taken, the compiler can no longer assume `x` stays 250 (anything
holding that address could change it), so `x` is a real runtime variable, and
the "never mutated" error doesn't apply. It's a trick for examples that want
to show runtime behavior. In real code, the variable gets its value from
input, and the trick isn't needed.

:::std
Zig code passes values for input, `*T` for "I will modify this", and slices
for sequences. `[*]T` and `[*c]T` appear only at the C boundary, converted to
slices immediately. Optional pointers mark the genuinely optional, such as a
parent link in a tree. Reviewers flag functions that return pointers or
slices into their own locals, and any `@constCast`.
:::

## Summary

- `&x` takes an address; `p.*` dereferences; `*T` is a pointer to one `T`.
- `*const T` is read-only. `*T` converts to `*const T`, not back.
- Pointer parameters make modification visible at the call site (`f(&x)`).
- Field access through a pointer is automatic: `p.x`.
- Pointers can't be null; `?*T` can, at no extra cost, and must be checked.
- `*[N]T` knows its length and is bounds-checked; `[*]T` is C's unknown-length
  pointer, with arithmetic and no checks.
- Returning `&local` directly is a compile error, but other dangling pointers
  aren't caught: don't let a pointer outlive what it points to.

## Exercises & Projects

### Drills

- Change a `var` through a pointer, then try the same through a pointer to a `const` and read the error.
- Assign a `*const u32` to a `*u32` variable and read the error and its note.
- Try `null` in a `*u32`, then use `?*u32` and an `if` capture.
- Index a `*u32` and add 1 to it; read both errors. Do the same with a `[*]u32`.
- Write the dangling-pointer function directly (caught) and inside a struct (not caught). Print the dangling value, then call another function in between and print it again.
- Print a pointer with `{*}` and with `{x}` of `@intFromPtr`.

### Exercises

Test-first.

1. `swap(a: *i32, b: *i32) void`. Test swapping two variables and two array elements. What happens if you pass the same pointer twice? Test it.
2. `minPointer(xs: *[6]i32) *i32`, returning a pointer to the smallest element. Use it to set the smallest element to 0, and test.
3. `sortThree(a: *i32, b: *i32, c: *i32) void`, sorting three variables in place with `swap`. Test all six orders of three distinct numbers.
4. `findFirst(xs: *[8]u8, value: u8) ?*u8`. Use the result to change the found element, and test the not-found case.
5. Using a `[*]const u8` and a length, write `sumBytes(p: [*]const u8, len: usize) u32`. Then call it with a length one too long and see what happens (and why no panic). Rewrite it with a slice, and repeat.

### ⭐ Project: pool-list, a linked list without malloc

- **Time:** 2 sessions.
- **Roadmap:** Zig ladder step 3; ports the C guide's linked-list project, replacing `malloc` with a fixed pool, as embedded and kernel code does.
- **Teaches:** pointers to structs, optional pointers for links, a free list, pointer invariants, and keeping pointers valid (the pool never moves).
- **MVP:**
  - `const Node = struct { value: i32, next: ?*Node };` and a pool `var nodes: [64]Node = undefined;` with a free list threaded through the unused nodes.
  - `List` operations: `push` (front), `append` (back), `pop` (front), `remove(value)`, `find(value) ?*Node`, `len`, and printing.
  - `push`/`append` return `error.PoolExhausted` when all 64 nodes are in use; removed nodes go back to the free list and are reused.
- **Build it step by step:**
  1. Create the project with `play new zig pool-list` and a README with the spec and your time estimate. Draw the pool, the free list and one list on paper. *Check: your drawing shows every `next` pointer.*
  2. Write a `Pool` struct holding the `[64]Node` array and `free: ?*Node`. Write `init(pool: *Pool)`, which links every node into the free list (`nodes[i].next = &nodes[i + 1]`, and `null` at the end). The free list points *into the pool itself*, so a pool must never be copied after `init`: declare `var pool: Pool = undefined; init(&pool);` and pass `&pool` everywhere (a copy's pointers would still point into the original). *Check: a test that walking the free list visits exactly 64 nodes.*
  3. Write `alloc(pool: *Pool) !*Node` (take the first free node) and `release(pool: *Pool, node: *Node)` (put it back at the front). *Check: allocating 64 succeeds, the 65th returns `error.PoolExhausted`, and releasing one makes the next allocation succeed and return that same node.*
  4. Write `List` with `head: ?*Node` and `push`, `pop` and `len`. *Check: push 1, 2, 3 then pop three times gives 3, 2, 1, and a fourth pop returns `null`.*
  5. Add `append`. Walk to the last node with a `while (node.next) |next| node = next;` loop, or keep a `tail` pointer and keep it correct. *Check: appending to an empty list, then pushing, then appending gives the right order.*
  6. Add `find` and `remove`. For `remove`, keep a pointer to the previous node (or to the previous `next` field: `*?*Node`, a pointer to an optional pointer, and work out why that removes the special case for the head). *Check: tests removing the head, a middle node, the tail, and a value that isn't there.*
  7. Write a `main` that runs 10 000 random operations (with `std.Random.DefaultPrng` and a fixed seed, as in chapter 2's project; pick the operation with `r.uintLessThan(u8, 6)`) against both your list and a plain array model of it, comparing after each step. *Check: no mismatch over 10 000 operations with a fixed seed; `release` puts every node back (the free list has 64 nodes at the end).*
- **Extensions:**
  - Make it a doubly linked list with `prev` pointers, and keep the invariants tested.
  - Make the pool generic over the value type (come back after chapter 24).
  - Compare with `std.SinglyLinkedList` in `lib/std/SinglyLinkedList.zig`: it's *intrusive* (the link lives inside your struct). Read it and write down how it differs from yours.
- **Done when:** the random-operations test passes, every node returns to the free list, and the README explains why the pool's pointers stay valid when the C version's `realloc`-based pool might not.
