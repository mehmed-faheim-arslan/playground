# Capstone: a CHIP-8 Emulator

## What to expect from this chapter

This chapter is a project, with just enough explanation to get you started
and keep you out of the known traps. You'll build an emulator for CHIP-8, a
virtual machine from the 1970s that was designed so simple games could run on
very small computers. It has 4 KiB of memory, sixteen 8-bit registers, a
64 × 32 monochrome display, a 16-key keypad, two timers and 35 instructions.
That's small enough to finish in a few sessions, and big enough to use nearly
everything in this book:

| Part of the emulator | Chapters |
|---|---|
| registers indexed by `u4`, wrapping arithmetic, carry flags | 5, 20 |
| instruction decoding into a tagged union | 19, 20 (your chip8-decode) |
| dispatch with an exhaustive switch | 8, 19 |
| loading a ROM file, errors with context | 15, 16, 26 |
| the display as bit rows, sprite XOR drawing | 10, 20 |
| a 60 Hz loop with timers | 25, 30 |
| raw keyboard input from the terminal | 29, 32 |
| a build with options, tests, docs, release binaries | 28, 33 |

Chapter 20's project built the decoder; this chapter builds the machine
around it.

## The machine

Everything the CHIP-8 has fits in one struct:

| Component | Size | Notes |
|---|---|---|
| memory | 4096 bytes | programs load at `0x200`; the font lives below that, usually at `0x50` |
| `V0`–`VF` | 16 × `u8` | `VF` doubles as the carry/borrow/collision flag |
| `I` | 12 bits used | an address register |
| `PC` | 12 bits used | program counter, starts at `0x200` |
| stack | 16 × `u16` | return addresses for `CALL` |
| delay timer, sound timer | `u8` each | count down at 60 Hz while non-zero |
| display | 64 × 32 pixels, 1 bit each | sprites are XORed on |
| keypad | 16 keys, `0`–`F` | |

Instructions are 16 bits, big-endian, and the decoding works on nibbles as in
chapter 20: `0xDXYN` is "draw at `VX`, `VY` a sprite `N` rows tall, from
address `I`".

## A starting core

Here's a deliberately small core: the machine state, `load`, `fetch`, and a
`step` that handles ten instructions, with tests. It decodes inline with
`@truncate`, which keeps the listing short. Your project replaces that with the
tagged-union decoder from chapter 20.

```zig
const std = @import("std");

pub const Machine = struct {
    memory: [4096]u8 = @splat(0),
    v: [16]u8 = @splat(0), // registers V0..VF
    i: u16 = 0, // address register
    pc: u16 = 0x200, // programs start at 0x200
    stack: [16]u16 = @splat(0),
    sp: u8 = 0,
    delay_timer: u8 = 0,
    sound_timer: u8 = 0,
    display: [32]u64 = @splat(0), // one bit per pixel, 64 x 32
    keys: u16 = 0, // one bit per key, 0x0..0xF

    pub const Error = error{ StackOverflow, StackUnderflow, BadInstruction, AddressOutOfRange };

    pub fn load(self: *Machine, rom: []const u8) error{RomTooBig}!void {
        if (rom.len > self.memory.len - 0x200) return error.RomTooBig;
        @memcpy(self.memory[0x200..][0..rom.len], rom);
    }

    pub fn fetch(self: *Machine) Error!u16 {
        if (self.pc > self.memory.len - 2) return error.AddressOutOfRange;
        const word = std.mem.readInt(u16, self.memory[self.pc..][0..2], .big);
        self.pc += 2;
        return word;
    }

    pub fn step(self: *Machine) Error!void {
        const word = try self.fetch();
        const x: u4 = @truncate(word >> 8);
        const y: u4 = @truncate(word >> 4);
        const n: u4 = @truncate(word);
        const kk: u8 = @truncate(word);
        const nnn: u12 = @truncate(word);

        switch (@as(u4, @truncate(word >> 12))) {
            0x0 => switch (word) {
                0x00E0 => self.display = @splat(0),
                0x00EE => {
                    if (self.sp == 0) return error.StackUnderflow;
                    self.sp -= 1;
                    self.pc = self.stack[self.sp];
                },
                else => return error.BadInstruction,
            },
            0x1 => self.pc = nnn,
            0x2 => {
                if (self.sp == self.stack.len) return error.StackOverflow;
                self.stack[self.sp] = self.pc;
                self.sp += 1;
                self.pc = nnn;
            },
            0x3 => if (self.v[x] == kk) {
                self.pc += 2;
            },
            0x6 => self.v[x] = kk,
            0x7 => self.v[x] +%= kk,
            0x8 => switch (n) {
                0x0 => self.v[x] = self.v[y],
                0x4 => {
                    const sum, const carry = @addWithOverflow(self.v[x], self.v[y]);
                    self.v[x] = sum;
                    self.v[0xF] = carry;
                },
                else => return error.BadInstruction,
            },
            0xA => self.i = nnn,
            else => return error.BadInstruction,
        }
    }
};

fn run(rom: []const u8, steps: usize) !Machine {
    var m: Machine = .{};
    try m.load(rom);
    for (0..steps) |_| try m.step();
    return m;
}

test "load and add" {
    // 6A05: VA = 5;  7A03: VA += 3
    const m = try run(&.{ 0x6A, 0x05, 0x7A, 0x03 }, 2);
    try std.testing.expectEqual(8, m.v[0xA]);
    try std.testing.expectEqual(0x204, m.pc);
}

test "8XY4 sets the carry flag" {
    // V0 = 200; V1 = 100; V0 += V1
    const m = try run(&.{ 0x60, 200, 0x61, 100, 0x80, 0x14 }, 3);
    try std.testing.expectEqual(44, m.v[0]);
    try std.testing.expectEqual(1, m.v[0xF]);
}

test "call and return" {
    // 0x200: call 0x206; 0x202: VA = 1; 0x204: (unused); 0x206: return
    const m = try run(&.{ 0x22, 0x06, 0x6A, 0x01, 0x00, 0x00, 0x00, 0xEE }, 3);
    try std.testing.expectEqual(1, m.v[0xA]);
    try std.testing.expectEqual(0, m.sp);
}

test "returning with an empty stack is an error" {
    try std.testing.expectError(error.StackUnderflow, run(&.{ 0x00, 0xEE }, 1));
}
```

What to notice:

- **`v[x]` with `x: u4` can't go out of bounds.** The register file has 16
  entries and a `u4` has 16 values, so the compiler knows the index is in
  range. That's chapter 5's odd-width integers paying off.
- **`7XKK` uses `+%=`**: CHIP-8 arithmetic wraps, and saying so with the
  operator documents it (chapter 5). `8XY4` uses `@addWithOverflow`, because the
  carry is part of the result.
- **The ROM is untrusted input.** A program can return with an empty stack, call
  seventeen levels deep, or jump past the end of memory. Each is an error with
  a name, never a panic or `unreachable` (chapters 8 and 16).
- **Tests are tiny ROMs written as byte arrays.** Every instruction you add gets
  one, written before the instruction, as chapter 4 taught.

The `3XKK` prong writes its `if` body as a block, `{ self.pc += 2; }`. A prong
is an expression, and an assignment isn't one, so `0x3 => if (c) self.pc += 2,`
fails to compile with `invalid left-hand side to assignment`. The braces turn
the body into a block, which is.

## Drawing

`DXYN` is the instruction that makes CHIP-8 games visible, and the trickiest to
get right. A sprite is `N` bytes, one per row, each bit a pixel, drawn by
**XOR**: drawing the same sprite twice erases it, and `VF` is set to 1 if any
lit pixel was turned off (a "collision", which is how games detect hits).

With the display stored as one `u64` per row, a pixel at column `px` is bit
`63 - px`:

```zig
const std = @import("std");

/// Draws an 8-pixel-wide sprite of `height` rows from `sprite` at (x, y),
/// XORing it onto `display`. Returns true if any lit pixel was turned off.
fn draw(display: *[32]u64, sprite: []const u8, x: u8, y: u8) bool {
    var collision = false;
    for (sprite, 0..) |row_bits, row| {
        const py = (y + row) % 32;
        for (0..8) |col| {
            const bit_set = row_bits & (@as(u8, 0x80) >> @intCast(col)) != 0;
            if (!bit_set) continue;
            const px: u6 = @intCast((x + col) % 64);
            const mask = @as(u64, 1) << (63 - px);
            if (display[py] & mask != 0) collision = true;
            display[py] ^= mask;
        }
    }
    return collision;
}

test "drawing twice erases and reports a collision" {
    var display: [32]u64 = @splat(0);
    const sprite = [_]u8{ 0xF0, 0x90 }; // top of the font's "0"
    try std.testing.expect(!draw(&display, &sprite, 0, 0));
    try std.testing.expectEqual(0xF000_0000_0000_0000, display[0]);
    try std.testing.expect(draw(&display, &sprite, 0, 0));
    try std.testing.expectEqual(0, display[0]);
}

test "sprites wrap around the right edge" {
    var display: [32]u64 = @splat(0);
    _ = draw(&display, &.{0xFF}, 60, 0);
    try std.testing.expectEqual(0xF000_0000_0000_000F, display[0]);
}
```

The `u6` for the column makes the shift amount fit the `u64` (chapter 5: shift
amounts for a `u64` are `u6`). This version wraps sprites around the screen
edges; see the quirks below.

## The main loop

A CHIP-8 machine runs roughly 500 to 1000 instructions a second, while the
timers count down at exactly 60 Hz and the screen is usually redrawn at 60 Hz
too. The standard structure is a frame loop:

```zig-frag
const instructions_per_frame = 10; // about 600 per second
while (running) {
    pollKeys(&machine);                       // read the keyboard (below)
    for (0..instructions_per_frame) |_| try machine.step();
    if (machine.delay_timer > 0) machine.delay_timer -= 1;
    if (machine.sound_timer > 0) machine.sound_timer -= 1;
    try render(out, &machine);                // draw the display, then flush
    try io.sleep(.fromMilliseconds(16), .awake);
}
```

Sleeping 16 ms each frame drifts, because the work in the frame takes time too.
For steady timing, compute the next frame's deadline from a clock timestamp
(`std.Io.Timestamp.now(io, .awake)`, the clock chapter 30's project timed with)
and sleep only for what's left:

```zig-frag
var next = std.Io.Timestamp.now(io, .awake);
while (running) {
    // ... keys, instructions, timers, render ...
    next = next.addDuration(.fromMilliseconds(16));
    const left = std.Io.Timestamp.now(io, .awake).durationTo(next);
    if (left.nanoseconds > 0) try io.sleep(left, .awake);
}
```

### Rendering in the terminal

The display is 64 × 32. A terminal character cell is about twice as tall as it
is wide, so drawing two pixel rows per text row with Unicode half blocks (`▀`,
`▄`, `█` and a space) gives a correctly proportioned 64 × 16-character screen.
Move the cursor home with `\x1b[H` before each frame instead of clearing the
screen, to avoid flicker, and send each frame with a single buffered write and
`flush` (chapter 25).

### Reading keys

A terminal normally delivers input a line at a time and echoes it. A game
needs every key press immediately and silently, so put the terminal in **raw
mode** with `std.posix.tcgetattr` and `tcsetattr` (clear `ICANON` and `ECHO`
in the local flags, and set `VMIN` to 0 so reads don't block), and restore the
original settings with `defer`, even if the emulator returns an error
(chapter 17). Read whatever bytes are available each frame and map them to the
keypad; the conventional layout uses the 4 × 4 block `1234`/`qwer`/`asdf`/`zxcv`.

Terminals report key presses, not releases, so a key is "down" for a few
frames after its byte arrives. That's good enough for most games. For proper
input, a graphical front end (SDL through chapter 29's C interop, for
example) gives real key-up events.

:::watch
If the emulator crashes without restoring the terminal, your shell is left in
raw mode: nothing you type appears. Type `reset` and press Enter (blind) to fix
it. The `defer` that restores the settings prevents this for errors; a panic
still bypasses it, which is one more reason to turn bad ROM behaviour into
errors.
:::

## Quirks

CHIP-8 was reimplemented many times, and the implementations disagree on a few
instructions. ROMs written for one may misbehave on another. The common
differences, which test ROMs check:

| Instruction | Original COSMAC VIP | Later (CHIP-48, SUPER-CHIP) |
|---|---|---|
| `8XY6`, `8XYE` (shifts) | shift `VY` into `VX` | shift `VX` in place |
| `FX55`, `FX65` (store/load) | `I` is incremented | `I` is unchanged |
| `BNNN` (jump with offset) | `NNN + V0` | `XNN + VX` |
| `8XY1/2/3` (or/and/xor) | reset `VF` to 0 | leave `VF` |
| sprites at the screen edge | clip | clip (wrapping is a common emulator choice) |

Make each quirk a field of a `Quirks` struct with defaults, passed to the
machine, so a ROM can be run in either mode, and test both settings.

:::good Validate against test ROMs, not just your own tests.
```zig-avoid
// it runs Pong, so it's done
```
```zig-prefer
// unit tests per instruction, plus the community test-ROM suite (flags,
// quirks, keypad, display); each must pass in Debug and ReleaseSafe
```
Games use only some instructions and tolerate many bugs. Community test ROMs
(the "Timendus" CHIP-8 test suite is the usual one) exercise every instruction
and quirk and display a pass/fail screen. Run them, and turn each failure into
a unit test before fixing it.
:::

## The project

### ⭐ Project: chip8, the emulator

- **Time:** 4–6 sessions.
- **Roadmap:** Roadmap #18, the CHIP-8 emulator; the capstone of the Zig ladder, reusing chapter 20's decoder.
- **Teaches:** everything in the table at the top of this chapter, in one program: machine state with exact integer types, decode-then-execute with a tagged union and exhaustive switch, untrusted input as errors, a timed main loop, terminal graphics and raw input, quirk configuration, and testing against an external suite.
- **MVP:**
  - All 35 standard instructions, implemented against chapter 20's `Instruction` tagged union with an exhaustive `switch` (no `else` prong).
  - The built-in font at `0x50`, ROM loading from a file with errors that name the file (chapter 26), and every malformed-program condition reported as an error with the PC and instruction.
  - A 60 Hz frame loop with correct timers, a configurable instructions-per-frame rate, terminal rendering with half blocks, and raw keyboard input restored on exit.
  - A `Quirks` struct with at least the shift and load/store quirks, selectable from the command line.
  - The emulator core (`Machine.zig`) has no I/O at all: rendering and input live in `main.zig`, so the core is tested headlessly.
- **Build it step by step:**
  1. Create the project with `zig init`. Copy chapter 20's decoder into `src/decode.zig` and this chapter's `Machine` and `draw` into `src/Machine.zig`, and make `zig build test` run all their tests. *Check: the decoder's tests (all 35 instructions) and the machine's tests pass.*
  2. Replace the inline decoding in `step` with `const ins = decode(word) orelse return error.BadInstruction;` and a `switch (ins)` over the tagged union. Implement the instructions the old `step` had. *Check: the same tests pass, and the compiler lists every unhandled variant (that's your to-do list).*
  3. Implement the remaining arithmetic, logic and jump instructions, one test ROM byte array per instruction, test first. *Check: no unhandled variants remain except `draw`, keys and timers.*
  4. Add the font and `FX29` (point `I` at a digit's sprite), `DXYN` with `draw` and `VF`, and `FX33` (BCD), `FX55`, `FX65`. *Check: a test ROM that draws the digit 7 leaves the right bits in `display`.*
  5. Add the timers (`FX07`, `FX15`, `FX18`) and a `tick()` that decrements them, and keys (`EX9E`, `EXA1`, `FX0A`, which waits for a key by not advancing the PC). *Check: tests for each, with keys set directly in `machine.keys`.*
  6. Write `main.zig`: load the ROM named on the command line, set up raw mode with `defer` restore, and run the frame loop with rendering. *Check: the IBM logo ROM shows the logo; quitting with Escape restores the terminal.*
  7. Add `Quirks` and command-line options for them and for the speed. *Check: the quirks test ROM reports passes with the settings that match its target.*
  8. Run the full test-ROM suite in Debug and ReleaseSafe and fix every failure, turning each into a unit test first. *Check: every test ROM shows its pass screen; the README lists any you skipped and why.*
  9. Finish as chapter 33 taught: docs, `zig fmt --check`, release builds for three platforms, README with controls and quirks, a tag. *Check: a friend can download a binary, run a game, and read how to play.*
- **Extensions:**
  - Sound: ring the terminal bell (`\x07`) while the sound timer is non-zero, or generate a tone through a C audio library (chapter 29).
  - A debugger mode: pause, single-step, show registers, the stack and the disassembly around the PC (your chip8-decode disassembler again).
  - SUPER-CHIP: 128 × 64 high-resolution mode, scrolling, and the extra instructions.
  - An SDL or raylib front end through C interop, with real key-up events and scaling.
  - Save states: serialize the whole `Machine` to a file (chapter 24's reflection, or `std.mem.asBytes` of an `extern struct`, chapter 32) and load it back.
- **Done when:** every instruction has a unit test, the community test ROMs pass with the right quirks, several classic games are playable, the core does no I/O and is tested headlessly, malformed ROMs produce errors instead of crashes, and the release is published with a README.

## Where to go from here

You've worked through the whole language and most of the standard library,
and built a dozen tools along the way. A few directions from here:

- **The roadmap's Tier-1 and Tier-2 projects** in `../projects.html`: a regex
  engine, a Forth, a WASM interpreter, a storage engine, a bootable kernel, a
  Game Boy emulator. The CHIP-8 emulator is the natural stepping stone to the
  Game Boy.
- **Read real Zig code.** The standard library you've been reading all along;
  the Zig compiler itself (`src/` in the Zig repository); and established
  projects such as TigerBeetle and Ghostty, which show how Zig is written at
  scale.
- **Port something.** Take a C project you know well and rewrite it in Zig,
  keeping the port journal from chapter 1. It's the fastest way to see what Zig
  changes, and to find out what you think about it.
- **Then C++ and Rust**, the next guides on the roadmap, which approach the same
  problems with very different tools.
