# Bits, Packed Structs and Binary Formats

## What to expect from this chapter

Systems programs spend a lot of time with data whose layout someone else
decided: file headers, network packets, CPU instructions, hardware registers.
The bytes come in a fixed order, some fields are smaller than a byte, and
multi-byte numbers might be stored most-significant byte first or last.

In C, you handle this with shifts and masks (`(word >> 8) & 0xF`), bit-field
structs whose layout the standard leaves to the compiler, and `ntohs` for byte
order. It works, but each mask is a chance for an off-by-one, and bit-fields
can't be trusted for exact layouts.

Zig gives you exact tools for each part: integers of any width (chapter 5),
**packed structs** with a guaranteed bit layout, `extern struct` for C-style
byte layouts, and `std.mem.readInt` and `writeInt` for byte order. This
chapter covers all of them, and the project builds the instruction decoder
that chapter 34's CHIP-8 emulator runs on.

## Masks and shifts, the C way

First, the technique you already know, in Zig syntax. A CHIP-8 instruction is
16 bits; the instruction `0xD12A` means "draw (D) at registers 1 and 2 a sprite
of height A". Pulling out the four 4-bit **nibbles**:

```zig
const std = @import("std");

pub fn main() void {
    const word: u16 = 0xD12A;

    const op: u4 = @truncate(word >> 12);
    const x: u4 = @truncate(word >> 8);
    const y: u4 = @truncate(word >> 4);
    const n: u4 = @truncate(word);
    const nnn: u12 = @truncate(word); // the low 12 bits, an address

    std.debug.print("op {x} x {x} y {x} n {x} nnn {x}\n", .{ op, x, y, n, nnn });
}
```

```
op d x 1 y 2 n a nnn 12a
```

Compared with C, there's no `& 0xF`: `@truncate` to a `u4` keeps exactly the
low four bits, and the type then *guarantees* the value is 0 to 15. A register
index stored in a `u4` can't be 16, so indexing a 16-element register array
with it can't go out of bounds. That's a check the compiler does for you, with
no runtime cost.

Setting and clearing bits works as in C:

```zig-frag
flags |= 1 << 3;          // set bit 3
flags &= ~@as(u8, 1 << 3); // clear bit 3
const on = flags & (1 << 3) != 0;   // test bit 3
```

One difference hides in that last line. In C, `flags & 8 != 0` parses as
`flags & (8 != 0)`, a classic bug. Zig gives the bitwise operators higher
precedence than comparisons, so it means what it looks like.

That works, but every line has a magic number. Packed structs give those bits
names.

## Packed structs

```zig
const std = @import("std");

const Status = packed struct(u8) {
    carry: bool, // bit 0
    zero: bool, // bit 1
    _unused: u5 = 0, // bits 2-6
    negative: bool, // bit 7
};

pub fn main() void {
    var s: Status = .{ .carry = true, .zero = false, .negative = true };
    std.debug.print("{b:0>8} ({d} byte)\n", .{ @as(u8, @bitCast(s)), @sizeOf(Status) });

    s.zero = true;
    std.debug.print("{b:0>8}\n", .{@as(u8, @bitCast(s))});

    const from_hardware: Status = @bitCast(@as(u8, 0b0000_0010));
    std.debug.print("zero flag: {}\n", .{from_hardware.zero});
}
```

```
10000001 (1 byte)
10000011
zero flag: true
```

A `packed struct` lays its fields out bit by bit, **starting from the least
significant bit**, with no padding. `carry` is bit 0, `zero` is bit 1, the
`u5` takes bits 2 to 6, and `negative` is bit 7. A `bool` takes exactly one bit.

- `packed struct(u8)` names the **backing integer**: the struct must be exactly
  8 bits, or it won't compile. Always write it; it documents the size and
  catches a field you forgot.
- `@bitCast` converts between the packed struct and its backing integer, in
  either direction, for free. That's how you read a register value or a byte
  from a file into named fields, and how you turn fields back into a byte.
- Packed structs support `==`, because they're integers underneath.

Here's the CHIP-8 instruction again, as a packed struct:

```zig
const std = @import("std");

const Raw = packed struct(u16) {
    n: u4, // lowest nibble first
    y: u4,
    x: u4,
    op: u4, // highest nibble last
};

pub fn main() void {
    const r: Raw = @bitCast(@as(u16, 0xD12A));
    std.debug.print("op {x} x {x} y {x} n {x}\n", .{ r.op, r.x, r.y, r.n });
}
```

This prints the same `op d x 1 y 2 n a` with no shifts at all. Note the field
order: the lowest bits are declared *first*, so the struct reads backwards
compared with how the hex is written. That's the most common mistake with
packed structs, and the fix is to write a test with a known value right away.

:::watch
Packed structs describe **bit positions within an integer**, not byte
positions in memory. Their layout in memory depends on the machine's byte
order, like any integer's. To read a packed struct from a file or network,
read the backing integer with the right byte order first (below), then
`@bitCast` it. Never `@ptrCast` a byte buffer to a packed struct pointer.
:::

:::good Name hardware and format bits with a packed struct, and test it.
```zig-avoid
const enabled = (ctrl >> 7) & 1 != 0;
const mode = (ctrl >> 4) & 0b11;
ctrl = (ctrl & ~@as(u8, 0b0011_0000)) | (@as(u8, new_mode) << 4);
```
```zig-prefer
const Control = packed struct(u8) { _r: u4 = 0, mode: u2, _r2: u1 = 0, enabled: bool };
var c: Control = @bitCast(ctrl);
c.mode = new_mode;
ctrl = @bitCast(c);
test Control { try std.testing.expectEqual(0b1001_0000, @as(u8, @bitCast(Control{ .mode = 1, .enabled = true }))); }
```
Each mask in the C-style version is a place to get a shift count wrong, and
they all look alike. The packed struct names every field, the backing type
checks the total width, and one test with a known value checks the layout.
:::

## Byte order

A 32-bit number takes four bytes, and machines disagree about which byte comes
first. **Big-endian** stores the most significant byte first (network protocols,
many file formats, CHIP-8 programs); **little-endian** stores the least
significant byte first (x86 and almost all ARM systems in practice).

`std.mem.readInt` reads an integer from bytes in an order you name, and
`writeInt` writes one:

```zig
const std = @import("std");

pub fn main() void {
    const bytes = [_]u8{ 0x12, 0x34, 0x56, 0x78 };

    std.debug.print("{x}\n", .{std.mem.readInt(u16, bytes[0..2], .big)});
    std.debug.print("{x}\n", .{std.mem.readInt(u16, bytes[0..2], .little)});
    std.debug.print("{x}\n", .{std.mem.readInt(u32, &bytes, .big)});

    var out: [4]u8 = undefined;
    std.mem.writeInt(u32, &out, 0xCAFEBABE, .big);
    std.debug.print("{x}\n", .{&out});
}
```

```
1234
3412
12345678
cafebabe
```

The byte argument is a pointer to an array of exactly the right size
(`*const [2]u8` for a `u16`), so `bytes[0..2]` with comptime-known bounds is
what you pass (chapter 12's note about comptime slices giving array pointers is
why that works). Passing the wrong size is a compile error.

The code is the same on every machine. The byte order is a property of the
*data*, and you name it at the place you read the data, so there's no
`#ifdef` for the host. `readInt` compiles to a single load (plus a byte swap if
the orders differ).

For converting a value already in a variable, `std.mem.nativeToBig`,
`bigToNative`, `nativeToLittle` and `littleToNative` do the conversion (or
nothing) for the current machine, and `@byteSwap` swaps unconditionally.
`@import("builtin").cpu.arch.endian()` tells you the machine's order, should you
need it.

:::good Read binary data field by field with `readInt`, not by casting.
```zig-avoid
const header: *const Header = @ptrCast(@alignCast(bytes.ptr));
const count = header.count;     // wrong byte order on some machines, alignment UB
```
```zig-prefer
const count = std.mem.readInt(u32, bytes[8..12], .little);
```
Casting a byte buffer to a struct pointer assumes the host's byte order, the
struct's layout and the buffer's alignment all match the format. Reading each
field with `readInt` assumes nothing, works on every machine, and is just as
fast once optimized.
:::

## `extern struct` for byte layouts

When a format really is a C struct (a header written by a C program, a
structure passed to the kernel), `extern struct` gives you C's layout rules:
fields in order, with C's alignment padding.

```zig-frag
const Header = extern struct {
    magic: [4]u8,  // offset 0
    version: u16,  // offset 4
    count: u32,    // offset 8 (2 bytes of padding before it)
};
// @sizeOf(Header) == 12
```

`@offsetOf(Header, "count")` and `@sizeOf(Header)` let you check the layout in
a test, which you should always do when matching an external definition.
Chapter 29 uses `extern struct` for C interop; chapter 32 covers alignment in
detail.

| You need | Use |
|---|---|
| fields smaller than a byte, exact bit positions | `packed struct(uN)` |
| a C-compatible layout | `extern struct` |
| neither (normal program data) | plain `struct`; let the compiler arrange it |

## Parsing a binary format

Putting the pieces together, here's a parser for a tiny made-up format: a
magic number, a version, and a count, in big-endian order:

```zig
const std = @import("std");

const Header = struct {
    version: u16,
    count: u32,
};

const ParseError = error{ TooShort, BadMagic };

fn parseHeader(bytes: []const u8) ParseError!Header {
    if (bytes.len < 10) return error.TooShort;
    if (!std.mem.eql(u8, bytes[0..4], "ZIGB")) return error.BadMagic;
    return .{
        .version = std.mem.readInt(u16, bytes[4..6], .big),
        .count = std.mem.readInt(u32, bytes[6..10], .big),
    };
}

test "parseHeader reads big-endian fields" {
    const data = "ZIGB" ++ [_]u8{ 0x00, 0x02, 0x00, 0x00, 0x01, 0x00 };
    const h = try parseHeader(data);
    try std.testing.expectEqual(2, h.version);
    try std.testing.expectEqual(256, h.count);
}

test "parseHeader rejects short and wrong input" {
    try std.testing.expectError(error.TooShort, parseHeader("ZIG"));
    try std.testing.expectError(error.BadMagic, parseHeader("NOPE\x00\x01\x00\x00\x00\x01"));
}
```

The parsed `Header` is a plain struct: its in-memory layout doesn't matter,
because it's filled field by field. The length check comes first, so the
slicing below it can't go out of bounds, and the format's byte order is
written at each read.

`std.Io.Reader` (chapter 25) has `takeInt(u32, .big)` and friends that do the
same while reading from a file or socket.

## Bit-level builtins, again

Chapter 5 introduced `@popCount`, `@clz`, `@ctz`, `@byteSwap` and
`@bitReverse`. In binary formats, they turn up as: counting set flags
(`@popCount`), finding the highest set bit for variable-length encodings
(`@clz`), iterating over set bits (`@ctz` and clearing the lowest bit with
`x & (x - 1)`), and converting byte order (`@byteSwap`). And `std.math.Log2Int`
from chapter 5's shifts is what you use to shift by a computed amount.

:::std
Binary-format code in Zig checks lengths before slicing, reads every
multi-byte field with `readInt` and an explicit byte order, and uses packed
structs (with their backing integer type stated) for bit fields. Each layout
has a test with a known byte sequence. `@ptrCast` from bytes to a struct is a
review red flag outside of carefully aligned, same-machine data.
:::

## Summary

- `@truncate` to a `uN` extracts bit fields without masks, and the type bounds
  the value.
- `packed struct(uN)` lays fields out from the least significant bit, with no
  padding; `@bitCast` converts to and from the backing integer.
- Declare packed fields lowest bits first, and test with a known value.
- `std.mem.readInt(T, bytes, .big/.little)` and `writeInt` handle byte order
  explicitly, on any machine.
- `extern struct` gives C's byte layout; check it with `@sizeOf` and
  `@offsetOf`.
- Parse binary data field by field after a length check, not by casting
  pointers.

## Exercises & Projects

### Drills

- Extract the nibbles of `0xABCD` with shifts and `@truncate`, then with a packed struct.
- Declare a `packed struct(u8)` whose fields add up to 7 bits and read the error.
- `@bitCast` a packed struct with one `bool` set to its backing integer and print it in binary.
- Read `{ 0x01, 0x00, 0x00, 0x00 }` as a `u32` in both byte orders.
- Print `@sizeOf` and every `@offsetOf` for an `extern struct { a: u8, b: u32, c: u16 }`.
- Pass a 3-byte array to `readInt(u32, ...)` and read the error.

### Exercises

Test-first.

1. An RGB565 pixel (`packed struct(u16)` with 5 bits blue, 6 green, 5 red, lowest first) with `fromRgb888(r, g, b)` and `toRgb888()`. Test black, white and pure red.
2. Parse an IPv4 header's first 20 bytes into a struct (version, header length, total length, TTL, protocol, source and destination addresses), using a packed struct for the version/length byte and `readInt` for the rest. Test with a real header, for example the 20 bytes `45 00 00 73 00 00 40 00 40 11 b8 61 c0 a8 00 01 c0 a8 00 c7` (version 4, header length 5 words, total length 115, TTL 64, protocol 17 = UDP, 192.168.0.1 to 192.168.0.199).
3. Variable-length integers (LEB128, as in WebAssembly): `encodeUleb128(value: u64, buf: []u8) []u8` and `decodeUleb128(bytes: []const u8) !struct { value: u64, len: usize }`. Test 0, 127, 128 and `maxInt(u64)`.
4. A bitset of 256 bits stored in `[4]u64`, with `set`, `clear`, `isSet` and an iterator over set bits using `@ctz`. Compare with `std.bit_set.Integer` and `std.bit_set.Static` in the standard library.
5. Write a BMP file header (14 bytes, little-endian) and info header (40 bytes) for a given width and height, into a buffer, with `writeInt`. Check your output against a BMP that an image editor produced.

### ⭐ Project: chip8-decode, an instruction decoder and disassembler

- **Time:** 2 sessions.
- **Roadmap:** the decoder at the heart of the CHIP-8 emulator (Roadmap #18; chapter 34 builds the emulator on top of it). Also the first half of the roadmap's custom-ISA project.
- **Teaches:** bit fields with `@truncate` and packed structs, a tagged union per instruction, exhaustive decoding, big-endian reading, a disassembler with addresses.
- **MVP:**
  - `Instruction = union(enum)` with one variant per CHIP-8 instruction (35 in the standard set), each with typed operands: `jump: u12`, `add_imm: struct { x: u4, value: u8 }`, `draw: struct { x: u4, y: u4, height: u4 }`, and so on.
  - `decode(word: u16) ?Instruction`, returning `null` for words that aren't valid instructions.
  - `format` on `Instruction` printing standard mnemonics (`DRW V1, V2, 10`, `JP 0x228`).
  - A disassembler, `chip8-decode rom.ch8`, that prints address, raw word and mnemonic for every instruction in a ROM (reading the file comes from chapter 26; until then, embed a ROM with `@embedFile("rom.ch8")`, which takes a path relative to the source file and gives you its bytes as a constant array).
- **Build it step by step:**
  1. Create the project with `play new zig chip8-decode`. Find a CHIP-8 technical reference (Cowgod's is the classic) and copy the instruction table into the README with your time estimate. *Check: the README lists all 35 opcodes.*
  2. Write `Raw = packed struct(u16) { n: u4, y: u4, x: u4, op: u4 }` with helpers `kk()` (the low byte) and `nnn()` (the low 12 bits). *Check: a test that `0xD12A` gives op `0xD`, x 1, y 2, n `0xA`, kk `0x2A` and nnn `0x12A`.*
  3. Declare `Instruction` with the first ten variants and write `decode` as a `switch` on `raw.op`, with inner switches where the low bits matter (the `0x8XY_` arithmetic group switches on `n`). *Check: one test per variant so far, with words from the reference.*
  4. Add the remaining variants. *Check: a test table with one known word per instruction, all 35 decoding to the right variant and operands.*
  5. Make `decode` return `null` for invalid words (`0x5XY1`, `0x8XYF`, `0xEX00`), and test a dozen. *Check: no `else => unreachable` anywhere in `decode`.*
  6. Write `format` with standard mnemonics. *Check: `{f}` of the decoded `0xD12A` prints `DRW V1, V2, 10` (or your reference's spelling).*
  7. Write the disassembler: read the ROM two bytes at a time with `std.mem.readInt(u16, rom[i..][0..2], .big)` (the comptime length `0..2` makes the second slice an array pointer, even though `i` is runtime), starting at address `0x200`, and print `0x200  D12A  DRW V1, V2, 10`, or `DATA` for words that don't decode. *Check: a public-domain ROM (the IBM logo ROM is short) disassembles into instructions matching its published listing.*
- **Extensions:**
  - Add the SUPER-CHIP instructions as a second set, selected by a flag.
  - An assembler that turns mnemonics back into words, and a round-trip test over every valid instruction.
  - Mark jump targets in the disassembly with labels.
- **Done when:** every instruction has a decode test, invalid words decode to `null`, the disassembly of a real ROM matches its published listing, and the README explains the packed struct's field order.
