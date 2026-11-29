# Capstone: a CHIP-8 Emulator

## What to expect from this chapter

This chapter is a project with enough explanation to start it well. You'll build
an emulator for CHIP-8, the small 1970s virtual machine the Zig and C++ books
ended with: 4 KiB of memory, sixteen 8-bit registers, a 64 × 32 monochrome
display, a 16-key keypad, two timers and 35 instructions. If you built it in Zig or
C++, this is the third port, and comparing them is half the value. If not, it's a
complete, well-specified system that uses most of this book:

| Part of the emulator | Chapters |
|---|---|
| fixed-size registers and memory (`[u8; 4096]`), wrapping and overflowing arithmetic | 5, 10 |
| instructions as an `enum Instr`, decoded from big-endian 16-bit words | 12, 31 |
| faults in ROMs as a `Result<_, Fault>` with a typed error | 13, 14 |
| an exhaustive `match` on the decoded instruction | 12 |
| a `Chip8` struct with private memory and no I/O inside | 11, 16 |
| loading ROM files, command-line options with clap | 25, 26 |
| a terminal or window front end in a separate crate of a workspace | 16, 23 |
| tests, docs, lints, CI and a release | 4, 33 |

## The machine

| Component | Size | Notes |
|---|---|---|
| memory | 4096 bytes | programs load at `0x200`; the built-in font usually at `0x50` |
| `V0`–`VF` | 16 × `u8` | `VF` doubles as the carry/borrow/collision flag |
| `I` | 12 bits used | address register |
| `PC` | 12 bits used | starts at `0x200` |
| stack | 16 return addresses | for `CALL`/`RET` |
| delay and sound timers | `u8` | count down at 60 Hz |
| display | 64 × 32 bits | sprites are XORed on |

Instructions are 16 bits, big-endian, and decoding works on nibbles: `0xDXYN` draws
an N-row sprite at `(VX, VY)` from address `I`.

## A starting core

Here's a core with eleven instructions, written as the full program will be:

```rust
pub const W: usize = 64;
pub const H: usize = 32;
const FONT: [u8; 10] = [0xF0, 0x90, 0x90, 0x90, 0xF0, 0x20, 0x60, 0x20, 0x20, 0x70]; // 0 and 1

#[derive(Debug, PartialEq)]
pub enum Fault { UnknownOpcode { pc: u16, op: u16 }, StackOverflow, StackUnderflow, PcOutOfRange(u16) }

pub struct Chip8 {
    pub v: [u8; 16],
    pub i: u16,
    pub pc: u16,
    mem: [u8; 4096],
    stack: Vec<u16>,
    pub screen: [[bool; W]; H],
}

impl Chip8 {
    pub fn new(rom: &[u8]) -> Result<Self, String> {
        if rom.len() > 4096 - 0x200 { return Err(format!("ROM too large: {} bytes", rom.len())); }
        let mut mem = [0u8; 4096];
        mem[0x50..0x50 + FONT.len()].copy_from_slice(&FONT);
        mem[0x200..0x200 + rom.len()].copy_from_slice(rom);
        Ok(Chip8 { v: [0; 16], i: 0, pc: 0x200, mem, stack: Vec::with_capacity(16), screen: [[false; W]; H] })
    }

    pub fn step(&mut self) -> Result<(), Fault> {
        let pc = self.pc as usize;
        if pc + 1 >= self.mem.len() { return Err(Fault::PcOutOfRange(self.pc)); }
        let op = u16::from_be_bytes([self.mem[pc], self.mem[pc + 1]]);
        self.pc += 2;
        let x = ((op >> 8) & 0xF) as usize;
        let y = ((op >> 4) & 0xF) as usize;
        let n = (op & 0xF) as u8;
        let nn = (op & 0xFF) as u8;
        let nnn = op & 0x0FFF;
        match (op >> 12, x, y, n) {
            (0x0, 0, 0xE, 0x0) => self.screen = [[false; W]; H],
            (0x0, 0, 0xE, 0xE) => self.pc = self.stack.pop().ok_or(Fault::StackUnderflow)?,
            (0x1, ..) => self.pc = nnn,
            (0x2, ..) => {
                if self.stack.len() == 16 { return Err(Fault::StackOverflow); }
                self.stack.push(self.pc);
                self.pc = nnn;
            }
            (0x3, ..) => if self.v[x] == nn { self.pc += 2 },
            (0x6, ..) => self.v[x] = nn,
            (0x7, ..) => self.v[x] = self.v[x].wrapping_add(nn),
            (0x8, _, _, 0x4) => {
                let (sum, carry) = self.v[x].overflowing_add(self.v[y]);
                self.v[x] = sum;
                self.v[0xF] = carry as u8;
            }
            (0xA, ..) => self.i = nnn,
            (0xD, ..) => self.draw(x, y, n),
            (0xF, _, 0x2, 0x9) => self.i = 0x50 + 5 * u16::from(self.v[x] & 0xF),
            _ => return Err(Fault::UnknownOpcode { pc: pc as u16, op }),
        }
        Ok(())
    }

    fn draw(&mut self, x: usize, y: usize, rows: u8) {
        let (x0, y0) = (self.v[x] as usize % W, self.v[y] as usize % H);
        self.v[0xF] = 0;
        for row in 0..rows as usize {
            let bits = self.mem[(self.i as usize + row) % 4096];
            for col in 0..8 {
                let (px, py) = (x0 + col, y0 + row);
                if px >= W || py >= H || bits & (0x80 >> col) == 0 { continue; }
                if self.screen[py][px] { self.v[0xF] = 1; }
                self.screen[py][px] ^= true;
            }
        }
    }
}

fn main() {
    let rom = [
        0x60, 0x01, 0x61, 0x02, 0xF0, 0x29, 0xD1, 0x15, // V0=1, V1=2, I=font(1), draw at (V1,V1)
        0x62, 0xFF, 0x63, 0x02, 0x82, 0x34,             // V2=255, V3=2, V2+=V3 (carry)
        0x22, 0x12, 0x12, 0x10,                         // 0x20E: call 0x212; 0x210: jump to itself
        0x70, 0x05, 0x00, 0xEE,                         // 0x212: V0 += 5; return
    ];
    let mut cpu = Chip8::new(&rom).unwrap();
    for _ in 0..12 { cpu.step().unwrap(); }
    for row in &cpu.screen[2..7] {
        println!("{}", row[0..8].iter().map(|&p| if p { '#' } else { '.' }).collect::<String>());
    }
    println!("V0={} V2={} VF={} pc={:#05x}", cpu.v[0], cpu.v[2], cpu.v[0xF], cpu.pc);
    let mut bad = Chip8::new(&[0xFF, 0xFF]).unwrap();
    println!("{:?}", bad.step());
    println!("{:?}", Chip8::new(&[0; 4000]).err());
}
```

```
....#...
...##...
....#...
....#...
...###..
V0=6 V2=1 VF=1 pc=0x210
Err(UnknownOpcode { pc: 512, op: 65535 })
Some("ROM too large: 4000 bytes")
```

The test program sets registers, points `I` at the font's digit 1 with `FX29`,
draws it at (2, 2), adds 255 + 2 to get 1 with the carry in `VF`, calls a subroutine
that adds 5 to `V0`, and settles into a jump-to-self loop at `0x210`. What to notice:

- **Decoding is a `match` on a tuple of nibbles.** `(op >> 12, x, y, n)` with
  patterns like `(0x8, _, _, 0x4)` reads like the instruction table. In the full
  emulator, split this into `fn decode(op: u16) -> Result<Instr, Fault>` returning an
  `enum Instr { Cls, Ret, Jp(u16), Call(u16), Se(u8, u8), Ld(u8, u8), Add(u8, u8),
  AddReg(u8, u8), ... }` and `fn execute(&mut self, instr: Instr)`. The enum gives you
  a disassembler for free (`impl Display for Instr`) and an exhaustive `match` in
  `execute` that fails to compile when you add an instruction and forget it.
- **Arithmetic says what it means.** `wrapping_add` for `7XNN` (which has no carry),
  `overflowing_add` for `8XY4` (which sets `VF`): chapter 5's explicit overflow
  methods, no silent wrap.
- **Faults are values.** A bad opcode, a stack overflow or underflow, or a PC
  running off memory return `Err(Fault)` with the address. A malformed ROM can't
  crash the emulator or index out of bounds; the worst it does is return an error.
- **No I/O in the core.** `Chip8` doesn't print, sleep or read keys, so it can be
  tested headlessly and given any front end.

## Drawing, timing and input

**Drawing** (`DXYN`) XORs each sprite byte onto the display; `VF` becomes 1 if any
lit pixel was turned off (a collision). Storing each row as a `u64` makes a sprite
row one shift and one XOR, as in the C++ version. Implementations differ on whether
sprites wrap or clip at the edges (see quirks).

**Timing**: run a frame loop at 60 Hz, executing about 10 instructions per frame
(around 600 per second), decrementing the timers once per frame, and drawing.
Compute each frame's deadline from `std::time::Instant` and sleep until it
(`thread::sleep(deadline.saturating_duration_since(Instant::now()))`), so the loop
doesn't drift.

**Rendering** in a terminal: two pixel rows per text row with half-block characters
(`▀`, `▄`, `█`), cursor home (`\x1b[H`) each frame, one buffered write per frame
(chapter 25). Or use a crate for a real window: `minifb` (a pixel buffer and key
state, minimal) or `macroquad`; `pixels` with `winit` for more control.

**Input** in a terminal needs raw mode, restored on exit even after a panic: the
`crossterm` crate does both portably (`enable_raw_mode`, key events with
`event::poll`), and a guard struct whose `Drop` calls `disable_raw_mode` (chapter
23) makes restoration automatic. Map the keypad to `1234`/`qwer`/`asdf`/`zxcv`.

## Quirks

Implementations disagree on a few instructions, and test ROMs check them:

| Instruction | COSMAC VIP | CHIP-48 / SUPER-CHIP |
|---|---|---|
| `8XY6`, `8XYE` | shift `VY` into `VX` | shift `VX` |
| `FX55`, `FX65` | `I` incremented | `I` unchanged |
| `BNNN` | `NNN + V0` | `XNN + VX` |
| `8XY1/2/3` | reset `VF` | leave `VF` |
| sprites at the edge | clip | clip (wrapping is a common emulator choice) |

Make them fields of a `Quirks` struct with a `Default` and named presets
(`Quirks::cosmac_vip()`), passed to `Chip8::new`, with tests for both settings.

:::good Validate against test ROMs, not only your own tests.
```rust-avoid
// Pong runs, ship it
```
```rust-prefer
// a #[test] per instruction, plus the community test suite (flags, quirks,
// keypad, display) run headlessly in CI by comparing the final screen;
// each failure becomes a unit test first
```
Games exercise a fraction of the instruction set and tolerate bugs. The community
test ROMs (the Timendus CHIP-8 test suite is the usual one) check every instruction
and quirk, and because the core has no I/O, CI can run them and compare the screen
against a stored snapshot.
:::

## The project

### ⭐ Project: chip8-rs, the emulator

- **Time:** 4–6 sessions.
- **Roadmap:** #11, the CHIP-8 emulator, the capstone of the Rust book; compare with your Zig and C++ versions, and write the port journal's last section.
- **Teaches:** everything in the table at the top of this chapter, in one workspace with a clean core/front-end split.
- **MVP:**
  - All 35 standard instructions as `Instr` variants, decoded by `decode` and executed by an exhaustive `match`, with `Display` as a disassembler.
  - The font at `0x50`, ROM loading with errors naming the file, and every malformed-program condition reported as a `Fault` with the PC.
  - A workspace (chapter 16) with `chip8-core` (a library, `#![forbid(unsafe_code)]`, no I/O) and `chip8` (a binary with a 60 Hz frame loop, terminal rendering and raw keyboard input restored by a `Drop` guard).
  - A `Quirks` struct selectable from the command line.
  - Tests for every instruction; Clippy pedantic and rustfmt clean.
- **Build it step by step:**
  1. Create the workspace with both crates and the `[lints]` from chapter 33. *Check: `cargo test --workspace` and `cargo clippy --workspace -- -D warnings` pass on an empty project.*
  2. Move this chapter's core into `chip8-core`, and its `main` checks into `#[test]`s. *Check: tests pass.*
  3. Introduce `enum Instr`, `decode` and `execute`, and a `Display` impl. *Check: `decode(0x8234)` displays as `ADD V2, V3`, and every existing test still passes.*
  4. Add the remaining arithmetic, logic, jump and skip instructions, one test ROM (a byte array) per instruction, test first. *Check: removing any arm from `execute` fails to compile.*
  5. Add the display, `DXYN` with collisions, `FX33` (BCD), `FX55` and `FX65`, the full font. *Check: a ROM drawing the digit 7 leaves the right bits on the screen.*
  6. Add timers (`FX07`, `FX15`, `FX18`), `tick()`, and keys (`EX9E`, `EXA1`, `FX0A`, which waits without advancing the PC). *Check: tests with keys set directly.*
  7. Write the front end: ROM loading with path context (chapter 25), clap options (chapter 26), the frame loop, rendering, and raw mode in a `Drop` guard. *Check: the IBM logo ROM displays; quitting, and a panic, both restore the terminal.*
  8. Add `Quirks` and their options. *Check: the quirks test ROM passes with the right settings.*
  9. Run the community test suite headlessly in a test that compares the final screen with a stored snapshot, and fix every failure with a unit test first. *Check: every test ROM shows its pass screen.*
  10. Release as in chapter 33: docs, CI, a changelog, a tag, `cargo install --path chip8`. *Check: a friend can install it and play a game from the README.*
- **Extensions:**
  - A window front end with `minifb` or `macroquad`, as a second binary on the same core.
  - Compile the core to WebAssembly (`wasm32-unknown-unknown` with `wasm-bindgen`) and run it in a browser canvas.
  - A debugger mode: pause, step, registers, stack and disassembly around the PC.
  - SUPER-CHIP: 128 × 64 mode, scrolling and the extra instructions.
  - Save states with `serde`.
- **Done when:** every instruction is unit-tested, the community test ROMs pass in CI, several games are playable, the core has no I/O and no `unsafe`, malformed ROMs produce `Fault`s instead of panics, and the port journal compares the Zig, C++ and Rust versions.

## Where to go from here

You've worked through Rust from `cargo new` to ownership, traits, concurrency,
unsafe code and async, and with the other books, four ways of writing the same
systems. Some directions:

- **The roadmap's next projects** in `projects.html`: Redis-lite (#16, start from
  chapter 27's kvserver), a Bitcask storage engine (#17), a NATS-lite broker (#18,
  async), a Game Boy emulator (#14a), a ray tracer (#14b, with chapter 17's vector
  types).
- **Read good Rust** (roadmap §16): tokio's `mini-redis` for idiomatic async,
  ripgrep for a fast, well-structured CLI, the standard library's `Vec` and
  `HashMap` source for unsafe code done carefully, and `serde` for traits and
  macros at scale.
- **Books.** *Rust for Rustaceans* by Jon Gjengset for the depth after this book;
  *Rust Atomics and Locks* by Mara Bos for concurrency down to the hardware; the
  Rustonomicon for unsafe code; *Zero To Production in Rust* for a real web service.
- **Contribute.** Pick a crate you've used, read its issues labelled "good first
  issue", and send a pull request: the Rust community's tooling (chapter 33) makes
  that easier than in any other language in this series.
