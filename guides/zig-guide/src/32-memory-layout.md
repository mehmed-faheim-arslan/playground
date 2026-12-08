# Memory Layout and Low-Level Casts

## What to expect from this chapter

Most Zig code never needs to know where a value sits in memory or how its
bytes are arranged. But allocators, serializers, drivers, kernels and C
interop do, and for those Zig provides the same power as C with more of the
assumptions written down. This chapter covers **alignment**, the rule C
programmers learn by crashing on ARM, then the casts that reinterpret memory
(`@ptrCast`, `@alignCast`, `@bitCast`, `@ptrFromInt`), the standard library's
safer helpers for viewing values as bytes, `@fieldParentPtr` for intrusive
data structures, and `volatile` for hardware registers.

Every cast here is a promise you make to the compiler. In safe builds, Zig
checks the ones it can; the rest are on you. The project uses all of it to
build an allocator of your own, plugged into the `std.mem.Allocator`
interface.

## Alignment

Every type has an **alignment**: its address must be a multiple of that number.

```zig
const std = @import("std");

pub fn main() void {
    std.debug.print("u8 {d}, u32 {d}, f64 {d}, *u8 {d}\n", .{
        @alignOf(u8), @alignOf(u32), @alignOf(f64), @alignOf(*u8),
    });
    std.debug.print("extern struct {{ u8, u64 }}: size {d}, align {d}\n", .{
        @sizeOf(extern struct { a: u8, b: u64 }),
        @alignOf(extern struct { a: u8, b: u64 }),
    });
}
```

```
u8 1, u32 4, f64 8, *u8 8
extern struct { u8, u64 }: size 16, align 8
```

A `u32` must start at an address divisible by 4. CPUs load aligned values in
one operation; some (older ARM, many embedded chips) fault on misaligned
loads, and the rest are slower or, for atomics, not atomic at all. A struct's
alignment is its largest field's, and padding is inserted to keep each field
aligned, which is why the `extern struct` above is 16 bytes, not 9 (chapter 13).

In Zig, alignment is part of **pointer types**. A `*u32` is a pointer to a `u32`
at a 4-aligned address. A pointer with a different alignment says so:

| Type | Points to |
|---|---|
| `*u32` | a `u32` at an address that's a multiple of 4 (its natural alignment) |
| `*align(1) u32` | a `u32` at any address (a possibly misaligned read) |
| `*align(16) u8` | a byte at a multiple of 16 |
| `[]align(4096) u8` | a slice that starts on a page boundary |

And you can ask for more alignment on a variable or field:

```zig-frag
var buffer: [4096]u8 align(16) = undefined;   // &buffer is *align(16) [4096]u8
```

## Reinterpreting pointers: `@ptrCast`

`@ptrCast` changes what a pointer points to, without changing the address:

```zig
const std = @import("std");

pub fn main() void {
    var bytes: [8]u8 align(4) = .{ 1, 0, 0, 0, 2, 0, 0, 0 };
    const words: *const [2]u32 = @ptrCast(&bytes);
    std.debug.print("{any}\n", .{words.*});
}
```

On a little-endian machine, this prints `{ 1, 2 }`: the same eight bytes, read
as two `u32`s. The `align(4)` on `bytes` matters:

```zig-err
pub fn main() void {
    var b: [4]u8 = .{ 1, 2, 3, 4 };
    const p: *u32 = @ptrCast(&b);
    _ = p;
}
```

```
error: @ptrCast increases pointer alignment
note: '*[4]u8' has alignment '1'
```

A `[4]u8` can sit at any address, and a `*u32` promises 4-alignment. Zig won't
let `@ptrCast` make that promise for you. There are two honest ways forward:

- **If the pointer might be misaligned**, say so in the type, `*align(1) const
  u32`, and the compiler generates a load that works at any address.
- **If you know it's aligned** (because you allocated it that way, or checked),
  assert it with `@alignCast`, which is checked in safe builds:

```zig-frag
const p: *const u32 = @ptrCast(@alignCast(&bytes[offset]));
// panic: incorrect alignment, if offset isn't a multiple of 4
```

`@ptrCast(@alignCast(x))` is the standard pair for converting a type-erased
`*anyopaque` back to a concrete pointer (chapter 24's interfaces, chapter 29's
callbacks): `@alignCast` asserts the alignment (checked in safe builds), and
`@ptrCast` takes your word for the type, which nothing checks.

:::watch
`@ptrCast` can't check that the bytes really *are* a valid value of the new
type. Reinterpreting bytes as a `bool` that holds 7, an enum with no tag for the
value, or a struct whose layout isn't fixed (a plain `struct`, chapter 13) is
undefined behavior. Only reinterpret as types where every bit pattern is
valid (integers, floats, arrays of them, `extern` and `packed` structs of
them), and prefer reading fields explicitly (chapter 20) whenever the data
comes from outside.
:::

## Safer helpers in `std.mem`

The standard library wraps the common reinterpretations in functions that get
the types and alignment right:

| Function | Gives |
|---|---|
| `std.mem.asBytes(&value)` | the bytes of a value, as `*[@sizeOf(T)]u8` (no copy) |
| `std.mem.toBytes(value)` | a copy of a value's bytes, as `[@sizeOf(T)]u8` |
| `std.mem.bytesToValue(T, bytes)` | a `T` copied out of bytes (no alignment needed) |
| `std.mem.bytesAsValue(T, bytes)` | a pointer to a `T` inside bytes (an `align(1)` pointer, so any offset works) |
| `std.mem.bytesAsSlice(T, bytes)` | a slice of `T` viewing bytes |
| `std.mem.sliceAsBytes(slice)` | the bytes of a slice |
| `std.mem.isAligned(addr, n)`, `std.mem.alignForward(usize, addr, n)` | alignment arithmetic |

```zig-frag
const word = std.mem.bytesToValue(u32, buf[4..8]);   // copies: works at any offset
const raw = std.mem.toBytes(@as(u16, 0x0102));       // { 2, 1 } on little-endian
```

`bytesToValue` copies, so it works at any offset and is the easy default.
For byte order, chapter 20's `std.mem.readInt` is still the right tool: these
helpers use the machine's order.

## `@bitCast`, `@intFromPtr`, `@ptrFromInt`

`@bitCast` reinterprets a **value** (not a pointer) as another type of the same
size, as you saw in chapters 5 and 20: `@as(u32, @bitCast(@as(f32, 1.0)))` is
`0x3f800000`. It's always safe for types where every bit pattern is valid.

`@intFromPtr(p)` gives an address as a `usize`, and `@ptrFromInt(addr)` makes a
pointer from one. You need the second for hardware at fixed addresses, and it
checks alignment and non-null in safe builds:

```zig-frag
const uart_data: *volatile u8 = @ptrFromInt(0x1000_0000);
```

## `volatile`

A memory-mapped hardware register isn't memory: writing it sends a byte down
a wire, and reading it may return a different value every time. The optimizer
must not combine, reorder or remove such accesses, and **`volatile`** in the
pointer type tells it so:

```zig-frag
const status: *volatile const u32 = @ptrFromInt(0x4000_0004);
while (status.* & 1 == 0) {}   // reads the register every iteration
```

Without `volatile`, the compiler could load `status.*` once and loop forever
on the stale value. `volatile` is for memory-mapped I/O only. It's **not** a
tool for sharing data between threads; that's what atomics and mutexes are for
(chapter 30).

## `@fieldParentPtr`: from a field to its struct

Intrusive data structures put the link inside the element: a `Node` field in
each item, as the standard library's `SinglyLinkedList` does (chapter 11's
extension). Code that walks the list gets `*Node` pointers, and needs the item
that contains each one:

```zig
const std = @import("std");

const Node = struct { next: ?*Node = null };

const Task = struct {
    priority: u8,
    node: Node = .{},
};

pub fn main() void {
    var a: Task = .{ .priority = 3 };
    var b: Task = .{ .priority = 7 };
    a.node.next = &b.node;

    var it: ?*Node = &a.node;
    while (it) |node| : (it = node.next) {
        const task: *Task = @fieldParentPtr("node", node);
        std.debug.print("priority {d}\n", .{task.priority});
    }
}
```

```
priority 3
priority 7
```

`@fieldParentPtr("node", node)` subtracts the offset of the `node` field from
the pointer, giving a pointer to the `Task`. It's the Linux kernel's
`container_of`, with the field named and type-checked. It's only correct if
`node` really is the `node` field of a `Task`; the list's design has to
guarantee that.

Intrusive structures need no allocation per link and let one item be in
several lists at once, which is why kernels and allocators use them.

## `allowzero` and address 0

Chapter 11 said pointers can't be null, so a `*T` can never hold address 0.
On a few embedded systems, address 0 is real memory. `*allowzero T` is a
pointer that may be 0 and is still not optional. You'll know if you need it.

:::good Keep low-level code small, checked and isolated.
```zig-avoid
// @ptrCast and @intFromPtr scattered through the program
```
```zig-prefer
// one module (allocator.zig, mmio.zig, wire_format.zig) does the casting,
// asserts alignment and sizes, documents its invariants, and is tested heavily;
// everything else uses its safe API
```
Every reinterpreting cast is a claim the compiler mostly can't verify. Put them
where they're needed, next to the checks and tests that justify them, behind a
typed interface the rest of the program uses.
:::

:::std
Low-level Zig code writes alignment into pointer types instead of assuming it,
pairs `@ptrCast` with `@alignCast` (checked in safe builds) when converting from
`*anyopaque`, uses `std.mem.bytesToValue` and `readInt` instead of casting
buffers to structs, marks MMIO pointers `volatile`, and reserves
`@fieldParentPtr` for intrusive structures whose invariants are documented.
Each such module has tests that run in Debug, where the checks are on.
:::

## Summary

- Every type has an alignment (`@alignOf`); pointer types carry it
  (`*align(1) T`, `*align(16) T`); `align(n)` on a variable raises it.
- `@ptrCast` reinterprets a pointer; it refuses to increase alignment.
  `@alignCast` asserts alignment (checked in safe builds); `*align(1)` reads
  misaligned data correctly.
- Only reinterpret bytes as types for which every bit pattern is valid.
- `std.mem.asBytes`, `toBytes`, `bytesToValue`, `bytesAsSlice` and
  `alignForward` do common conversions safely.
- `@bitCast` reinterprets values; `@ptrFromInt`/`@intFromPtr` convert addresses.
- `volatile` is for memory-mapped I/O, never for threads.
- `@fieldParentPtr` finds the struct containing a field, for intrusive
  structures.

## Exercises & Projects

### Drills

- Print `@alignOf` and `@sizeOf` for `u8`, `u16`, `u64`, `u128`, `f80`, `*u8`, `[]u8`, and an `extern struct` of your choice.
- `@ptrCast` a `*[4]u8` to `*u32` and read the error; fix it two ways.
- `@alignCast` a pointer to `buf[1]` to `*u32` and read the panic.
- Print `std.mem.toBytes(@as(u32, 0x11223344))` and explain the order.
- Walk an intrusive list with `@fieldParentPtr`.
- Compute `std.mem.alignForward(usize, 13, 8)` and `alignForward(usize, 16, 8)`.

### Exercises

Test-first.

1. `alignUp(addr: usize, alignment: usize) usize` without `std.mem`, for power-of-two alignments, using a mask. Test it against `std.mem.alignForward`.
2. A `BumpAllocator` over a fixed buffer that returns aligned slices: `alloc(len, alignment) ?[]u8`. Test that every result is aligned and that allocations don't overlap.
3. A ring of fixed-size records stored in a byte buffer, read and written with `std.mem.bytesToValue` and `asBytes` of an `extern struct`. Test round trips at every offset.
4. An intrusive doubly linked list with `prev` and `next` in a `Link` field, and a struct that's in two lists at once (two `Link` fields), walked with `@fieldParentPtr`.
5. Read `lib/std/heap/FixedBufferAllocator.zig` and explain in a comment each place it deals with alignment.

### ⭐ Project: malloc-zig, your own allocator

- **Time:** 3 sessions.
- **Roadmap:** the roadmap's Tier-1 "own malloc" project, built as a Zig `std.mem.Allocator` so every container in the standard library can use it.
- **Teaches:** alignment arithmetic, block headers with `extern struct`, free lists with intrusive links, `@ptrCast` and `@alignCast` at a boundary, implementing the `Allocator` vtable, testing an allocator with the standard library's own tests.
- **MVP:**
  - `PoolAllocator` managing a buffer you give it (for example a 1 MiB aligned array), with a header before each block (size and a free flag), a free list, first-fit allocation, splitting large free blocks, and merging neighbouring free blocks on free.
  - It provides `allocator() std.mem.Allocator`, implementing the vtable's `alloc`, `resize`, `remap` and `free`, honouring every requested alignment.
  - `std.ArrayList` and `std.StringHashMapUnmanaged` work on top of it.
  - Debug checks: a magic number in each header catches frees of pointers it didn't allocate, and double frees.
- **Build it step by step:**
  1. Create the project with `zig init`, and read `lib/std/mem/Allocator.zig` (the vtable and what each function must do) and `lib/std/heap/FixedBufferAllocator.zig` (a simple implementation). Write the vtable's contract in your README. *Check: the README says what `resize` must return when it can't resize in place.*
  2. Define `Header = extern struct { size: usize, free: bool, magic: u32 }` and an `init(buffer: []align(16) u8)` that makes the whole buffer one free block. *Check: a test that after `init` there's exactly one free block covering the buffer minus one header.*
  3. Write `allocImpl` with first-fit search: find a free block big enough for the size plus the padding needed to align the returned address, split it if the rest is big enough for another block, and return a pointer after the header. Put the header immediately before the returned address, so `freeImpl` can find it by subtracting `@sizeOf(Header)`, and keep every header at a multiple of `@alignOf(Header)`; the padding bytes skipped in front of it can be added to the previous block's size. *Check: tests for alignments 1, 8, 16 and 4096, that every returned pointer is aligned (`std.mem.isAligned`) and lies inside the buffer.*
  4. Write `freeImpl`, which finds the header from the pointer, checks the magic and the free flag (`@panic` with a message on a bad pointer or double free in safe builds), marks the block free and merges it with the next block and the previous block if they're free (walk the blocks from the start of the buffer to find the previous one, or store the size again in a footer at the end of each block). *Check: allocating and freeing 1000 random sizes in random order leaves one free block again.*
  5. Write `resizeImpl` (grow in place if the next block is free and big enough; shrink in place always) and `remapImpl` (return `null` to say "copy instead" if you don't support moving). *Check: an `ArrayList` that grows to 100 000 elements works on your allocator.*
  6. Plug it into `std.mem.Allocator` with `allocator()` and run a `StringHashMapUnmanaged` word count (chapter 22) on top of it. *Check: same counts as with `init.gpa`.*
  7. Measure: time 1 000 000 random allocations and frees against `std.heap.smp_allocator` and `FixedBufferAllocator` (which only reuses the most recently allocated block, so give it a buffer big enough for every allocation), in ReleaseFast. *Check: a table in the README, with an explanation of where your allocator spends its time.*
- **Extensions:**
  - Size classes: separate free lists for small sizes, as real allocators do.
  - Thread safety with a `std.Io.Mutex` around the free list, and a parallel stress test (chapter 30). The vtable functions don't receive an `io`, so store one in the allocator when you create it.
  - Fragmentation statistics: largest free block versus total free bytes after a long random run.
- **Done when:** every alignment is honoured, standard-library containers work on it, bad frees are caught in Debug, the random stress test ends with one free block, and the README has the vtable contract and the benchmark table.
