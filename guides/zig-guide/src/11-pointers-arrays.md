# Pointers and Arrays: What Survived the Crossing

Zig has pointers, and they'll feel familiar. It has *several kinds* of
pointer where C has one, and each kind says what you may do with it.

## The pointer types

| Type | Is | Arithmetic? | Null? |
|---|---|---|---|
| `*T` | pointer to exactly one `T` | no | no |
| `?*T` | maybe-null single pointer | no | yes |
| `[]T` | slice: many `T`s, known length | via indexing/slicing | no |
| `[*]T` | many `T`s, unknown length (C-style) | yes | no |
| `[*:0]T` | many, terminated by 0 (C strings) | yes | no |
| `*[N]T` | pointer to an array of N | coerces to `[]T` | no |
| `*anyopaque` | C's `void *` | no | no (`?*anyopaque` for nullable) |

`&x` takes an address and `p.*` dereferences:

```zig
const std = @import("std");

fn increment(p: *u32) void {
    p.* += 1;
}

test "single pointers" {
    var x: u32 = 41;
    increment(&x);
    try std.testing.expectEqual(42, x);

    const cp: *const u32 = &x;          // read-only view
    try std.testing.expectEqual(42, cp.*);
    // cp.* = 0;                         // error: cannot assign to constant
}
```

**Single-item pointers can't do arithmetic.** `p + 1` on a `*u32` is a
compile error. If you have many items you should have a slice. `[*]T`
supports arithmetic but is meant for C interop and very low-level buffers.

## Arrays

```zig
const std = @import("std");

test "arrays" {
    const primes = [_]u32{ 2, 3, 5, 7, 11 };         // [_]: length inferred → [5]u32
    const zeros: [16]u8 = @splat(0);                 // every element 0: C's {0}
    const grid: [3][4]i32 = @splat(@splat(0));       // 3x4, all zero
    const both = primes ++ [_]u32{ 13, 17 };         // comptime concatenation

    try std.testing.expectEqual(5, primes.len);      // length is free
    try std.testing.expectEqual(16, zeros.len);
    try std.testing.expectEqual(0, grid[2][3]);
    try std.testing.expectEqual(17, both[6]);

    var copy = primes;                               // arrays are VALUES: this copies
    copy[0] = 99;
    try std.testing.expectEqual(2, primes[0]);
}
```

:::watch
Older Zig code fills arrays with `[_]u8{0} ** 16`. The `**` repetition
operator **was removed in 0.17**, and `@splat(value)` with an annotated array
type replaces it. `++` concatenation of comptime arrays still exists.
:::

Unlike C, arrays **don't decay to pointers**: assigning or passing an array
copies it. To share instead of copying, pass a slice (`&arr` coerces to
`[]T`) or a pointer to the array.

## Pointers to struct fields, and `@fieldParentPtr`

`&s.field` works as in C. The reverse, getting from a pointer to a field back
to the struct containing it, is `@fieldParentPtr("field", ptr)`. That's the
Linux kernel's `container_of`, safely typed. Zig's standard library uses it
for its interface types (like the `std.Io.Writer` inside your stdout
writer).

## Casting pointers

```zig
const std = @import("std");

test "pointer casts" {
    var value: u32 = 0x11223344;
    const bytes: *[4]u8 = @ptrCast(&value);           // view the same memory as bytes
    try std.testing.expectEqual(0x44, bytes[0]);      // little-endian machine

    const opaque_ptr: *anyopaque = &value;            // like void *
    const back: *u32 = @ptrCast(@alignCast(opaque_ptr));
    try std.testing.expectEqual(0x11223344, back.*);

    const addr = @intFromPtr(&value);                 // pointer → integer
    try std.testing.expect(addr % @alignOf(u32) == 0);
}
```

`@ptrCast` reinterprets, `@alignCast` asserts alignment (and checks it in
safe builds), and `@intFromPtr`/`@ptrFromInt` convert to and from
addresses, which is how you write memory-mapped hardware registers on a
microcontroller:

```zig-frag
const GPIO_OUT: *volatile u32 = @ptrFromInt(0xd000_0010);   // RP2040 SIO GPIO_OUT
GPIO_OUT.* |= 1 << 25;                                      // LED on
```

`volatile` means "every read and write really happens", which is what
hardware registers need.

## Exercises & Projects

### Drills

- Try `p + 1` on a `*u32`. Read the error. Do the same on a `[*]u32`.
- Copy an array into a function by value, modify it there, and show the caller's copy is unchanged; then pass a slice.
- Print `@sizeOf(*u8)`, `@sizeOf([]u8)`, `@sizeOf([*]u8)`, `@sizeOf(*[16]u8)`.
- Cast a `*u32` to `*[4]u8` and print the bytes. What does this tell you about your CPU's endianness?
- Use `@alignCast` on a deliberately misaligned pointer (`@ptrFromInt(addr + 1)`) in Debug and read the panic.

### Exercises

1. `fn swap(a: *i32, b: *i32) void` and a generic version `fn swapT(comptime T: type, a: *T, b: *T) void` (chapter 13 preview).
2. Bubble sort and insertion sort over `[]i32` in place, tested against `std.mem.sort` on random arrays.
3. A 2D grid stored as a flat `[W * H]u8` with `fn at(g: *Grid, x: usize, y: usize) *u8`; flood fill from a point.
4. A circular buffer of fixed size `[N]u8` with head/tail indices, never pointers.
5. Parse a BMP header from a byte slice by reading fields with `std.mem.readInt(u32, bytes[2..6], .little)`, never by casting the slice to a struct pointer. Explain why in a comment.

### ⭐ Project: Brainfuck interpreter (roadmap #9)

- **Time:** 1–2 evenings.
- **Roadmap:** #9 (§12 Pre-Stage 3) and codingchallenges "Brainfuck".
- **Teaches:** a fixed tape array, an instruction array with pre-computed jump targets, wrapping arithmetic, bounds-checked pointer movement.
- **MVP:**
  - Compile the source into an array of `Op` structs (`kind` + `arg`), collapsing runs (`+++` → `add 3`) and resolving `[`/`]` targets with a stack. Unmatched brackets → an error with the position.
  - A 30,000-byte tape; `+`/`-` with `+%=`/`-%=`; moving past the edge is an error (not UB, not a panic).
  - I/O through buffered stdin/stdout writers (chapter 15 has the reader pattern).
- **Extensions:** peephole ops for `[-]`, `[>]`, multiply loops; time `mandelbrot.b` per optimization; emit C or Zig source as a compiler mode; later the Weird Shelf BF JIT.
- **Done when:** hello world, `bench.b`, `mandelbrot.b` and the codingchallenges tests run correctly; README table of optimizations and timings.
