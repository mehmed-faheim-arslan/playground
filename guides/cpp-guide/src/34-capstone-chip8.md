# Capstone: a CHIP-8 Emulator

## What to expect from this chapter

This chapter is a project with enough explanation to start it well. You'll
build an emulator for CHIP-8, the small 1970s virtual machine the Zig book
ended with: 4 KiB of memory, sixteen 8-bit registers, a 64 × 32 monochrome
display, a 16-key keypad, two timers and 35 instructions. If you built it in
Zig, this is the port, and the comparison is half the value. If not, it's a
complete, well-specified system that uses most of this book:

| Part of the emulator | Chapters |
|---|---|
| fixed-size registers and memory (`std::array`), wrapping arithmetic | 5, 10 |
| instructions as a `std::variant`, decoded from 16-bit words | 16 |
| errors in ROMs as `std::expected` | 17 |
| dispatch with `std::visit` and `overloaded` | 16, 23 |
| a `Machine` class with invariants, no I/O inside | 11 |
| loading ROM files, command-line options | 26, 27 |
| terminal or SDL front end in a separate library target | 28, 29 |
| tests in GoogleTest, sanitizers, a release | 28, 32, 33 |

## The machine

| Component | Size | Notes |
|---|---|---|
| memory | 4096 bytes | programs load at `0x200`; the built-in font usually at `0x50` |
| `V0`–`VF` | 16 × `std::uint8_t` | `VF` doubles as the carry/borrow/collision flag |
| `I` | 12 bits used | address register |
| `PC` | 12 bits used | starts at `0x200` |
| stack | 16 return addresses | for `CALL`/`RET` |
| delay and sound timers | `std::uint8_t` | count down at 60 Hz |
| display | 64 × 32 bits | sprites are XORed on |

Instructions are 16 bits, big-endian, and decoding works on nibbles: `0xDXYN`
draws an N-row sprite at `(VX, VY)` from address `I`.

## A starting core

Here's a core with nine instructions, written as the full program will be:
decoding into a `std::variant`, executing with `std::visit`, and reporting bad
ROMs through `std::expected` instead of crashing:

```cpp
#include <array>
#include <cstdint>
#include <expected>
#include <print>
#include <span>
#include <variant>

namespace chip8 {

struct ClearScreen {};
struct Return {};
struct Jump { std::uint16_t addr; };
struct Call { std::uint16_t addr; };
struct SkipIfEqual { std::uint8_t x, value; };
struct LoadImm { std::uint8_t x, value; };
struct AddImm { std::uint8_t x, value; };
struct AddReg { std::uint8_t x, y; };
struct LoadIndex { std::uint16_t addr; };

using Instruction = std::variant<ClearScreen, Return, Jump, Call, SkipIfEqual, LoadImm, AddImm, AddReg, LoadIndex>;

enum class Error { bad_instruction, stack_overflow, stack_underflow, pc_out_of_range, rom_too_big };

std::expected<Instruction, Error> decode(std::uint16_t w)
{
    const auto x = static_cast<std::uint8_t>((w >> 8) & 0xF);
    const auto y = static_cast<std::uint8_t>((w >> 4) & 0xF);
    const auto kk = static_cast<std::uint8_t>(w & 0xFF);
    const auto nnn = static_cast<std::uint16_t>(w & 0xFFF);
    switch (w >> 12) {
    case 0x0:
        if (w == 0x00E0) return ClearScreen{};
        if (w == 0x00EE) return Return{};
        break;
    case 0x1: return Jump{nnn};
    case 0x2: return Call{nnn};
    case 0x3: return SkipIfEqual{x, kk};
    case 0x6: return LoadImm{x, kk};
    case 0x7: return AddImm{x, kk};
    case 0x8:
        if ((w & 0xF) == 0x4) return AddReg{x, y};
        break;
    case 0xA: return LoadIndex{nnn};
    }
    return std::unexpected{Error::bad_instruction};
}

template <typename... Fs> struct overloaded : Fs... { using Fs::operator()...; };

class Machine {
public:
    std::expected<void, Error> load(std::span<const std::uint8_t> rom)
    {
        if (rom.size() > memory_.size() - 0x200) return std::unexpected{Error::rom_too_big};
        std::ranges::copy(rom, memory_.begin() + 0x200);
        return {};
    }

    std::expected<void, Error> step()
    {
        if (std::size_t{pc_} + 1 >= memory_.size()) return std::unexpected{Error::pc_out_of_range};
        const auto word = static_cast<std::uint16_t>(memory_[pc_] << 8 | memory_[pc_ + 1]);
        pc_ += 2;
        auto ins = decode(word);
        if (!ins) return std::unexpected{ins.error()};
        return std::visit(overloaded{
            [&](ClearScreen) -> std::expected<void, Error> { display_.fill(0); return {}; },
            [&](Return) -> std::expected<void, Error> {
                if (sp_ == 0) return std::unexpected{Error::stack_underflow};
                pc_ = stack_[--sp_];
                return {};
            },
            [&](Jump j) -> std::expected<void, Error> { pc_ = j.addr; return {}; },
            [&](Call c) -> std::expected<void, Error> {
                if (sp_ == stack_.size()) return std::unexpected{Error::stack_overflow};
                stack_[sp_++] = pc_;
                pc_ = c.addr;
                return {};
            },
            [&](SkipIfEqual s) -> std::expected<void, Error> { if (v_[s.x] == s.value) pc_ += 2; return {}; },
            [&](LoadImm l) -> std::expected<void, Error> { v_[l.x] = l.value; return {}; },
            [&](AddImm a) -> std::expected<void, Error> { v_[a.x] = static_cast<std::uint8_t>(v_[a.x] + a.value); return {}; },
            [&](AddReg a) -> std::expected<void, Error> {
                const unsigned sum = v_[a.x] + v_[a.y];
                v_[a.x] = static_cast<std::uint8_t>(sum);
                v_[0xF] = sum > 0xFF ? 1 : 0;
                return {};
            },
            [&](LoadIndex l) -> std::expected<void, Error> { i_ = l.addr; return {}; },
        }, *ins);
    }

    std::uint8_t v(std::size_t reg) const { return v_.at(reg); }
    std::uint16_t pc() const { return pc_; }

private:
    std::array<std::uint8_t, 4096> memory_{};
    std::array<std::uint8_t, 16> v_{};
    std::array<std::uint16_t, 16> stack_{};
    std::array<std::uint64_t, 32> display_{};
    std::uint16_t i_ = 0;
    std::uint16_t pc_ = 0x200;
    std::size_t sp_ = 0;
};

} // namespace chip8

int main()
{
    using namespace chip8;
    Machine m;
    const std::array<std::uint8_t, 8> rom{0x60, 200, 0x61, 100, 0x80, 0x14, 0x00, 0xEE};
    if (!m.load(rom)) return 1;
    for (int i = 0; i < 3; ++i) {
        if (!m.step()) return 1;
    }
    std::println("V0={} VF={} pc={:#x}", m.v(0), m.v(0xF), m.pc());
    auto r = m.step(); // 00EE with an empty stack
    std::println("return with empty stack: {}", !r && r.error() == Error::stack_underflow);
}
```

```
V0=44 VF=1 pc=0x206
return with empty stack: true
```

What to notice:

- **Decode, then execute.** `decode` turns a word into a typed instruction with
  named operands, or an error. `step` never looks at raw bits. Each instruction
  struct is the documentation of its operands.
- **`std::visit` is exhaustive.** Add an instruction struct to the variant and
  forget its lambda, and `step` doesn't compile (chapter 16). That's the C++
  version of the Zig book's exhaustive switch over a tagged union.
- **ROMs are untrusted input.** Returning with an empty stack, calling 17 levels
  deep, or running off the end of memory are `Error`s, never undefined behavior.
  Built with `-fsanitize=address,undefined`, the test runs clean.
- **`8XY4` keeps the carry**: computing in `unsigned` and storing the low byte
  is chapter 5's integer promotion used on purpose, with `-Wconversion` making
  every narrowing explicit.
- **No I/O in the core.** `Machine` doesn't print, sleep or read keys, so it can
  be tested headlessly and given any front end.

## Drawing, timing and input

**Drawing** (`DXYN`) XORs each sprite byte onto the display; `VF` becomes 1 if
any lit pixel was turned off (a collision). Storing each row as a `std::uint64_t`
makes a sprite row one shift and one XOR. Implementations differ on whether
sprites wrap or clip at the edges (see quirks).

**Timing**: run a frame loop at 60 Hz, executing about 10 instructions per frame
(around 600 per second), decrementing the timers once per frame, and drawing.
Compute each frame's deadline from `std::chrono::steady_clock` and
`std::this_thread::sleep_until` it, so the loop doesn't drift.

**Rendering** in a terminal: two pixel rows per text row with half-block
characters (`▀`, `▄`, `█`), cursor home (`\x1b[H`) each frame, one buffered
write per frame. Or use SDL2 through its C API (chapter 29) for a real window
and key-up events.

**Input** in a terminal needs raw mode (`tcgetattr`/`tcsetattr` from
`<termios.h>`, clearing `ICANON` and `ECHO`), restored by a RAII class's
destructor (chapter 12), so even an exception leaves the terminal usable.
Map the keypad to `1234`/`qwer`/`asdf`/`zxcv`.

## Quirks

Implementations disagree on a few instructions, and test ROMs check them:

| Instruction | COSMAC VIP | CHIP-48 / SUPER-CHIP |
|---|---|---|
| `8XY6`, `8XYE` | shift `VY` into `VX` | shift `VX` |
| `FX55`, `FX65` | `I` incremented | `I` unchanged |
| `BNNN` | `NNN + V0` | `XNN + VX` |
| `8XY1/2/3` | reset `VF` | leave `VF` |
| sprites at the edge | clip | clip (wrapping is a common emulator choice) |

Make them fields of a `Quirks` struct passed to the `Machine`'s constructor,
with tests for both settings.

:::good Validate against test ROMs, not only your own tests.
```cpp-avoid
// Pong runs, ship it
```
```cpp-prefer
// a GoogleTest per instruction, plus the community test suite (flags, quirks,
// keypad, display) passing under ASan+UBSan; each failure becomes a unit test first
```
Games exercise a fraction of the instruction set and tolerate bugs. The
community test ROMs (the Timendus CHIP-8 test suite is the usual one) check every
instruction and quirk.
:::

## The project

### ⭐ Project: chip8++, the emulator

- **Time:** 4–6 sessions.
- **Roadmap:** #11, the CHIP-8 emulator, the capstone of the C++ book; compare with your Zig version if you built one.
- **Teaches:** everything in the table at the top of this chapter, in one program with a clean core/front-end split.
- **MVP:**
  - All 35 standard instructions as variant alternatives, decoded by `decode` and executed by an exhaustive `std::visit`.
  - The font at `0x50`, ROM loading with errors naming the file, and every malformed-program condition reported as an `Error` with the PC.
  - A `chip8_core` library target (no I/O) and a `chip8` executable with a 60 Hz frame loop, terminal rendering and raw keyboard input restored by RAII.
  - A `Quirks` struct selectable from the command line.
  - GoogleTest tests for every instruction; the test suite passes under ASan and UBSan.
- **Build it step by step:**
  1. Create the project with CMake (chapter 28): `chip8_core`, `chip8` and `chip8_tests`, with the presets from chapter 32. *Check: the presets build an empty project.*
  2. Move this chapter's core into `chip8_core` and its `main` checks into GoogleTest tests. *Check: tests pass under the sanitizer preset.*
  3. Add the remaining arithmetic, logic, jump and skip instructions, one test ROM (a byte array) per instruction, test first. *Check: `std::visit` compiles only when every alternative is handled.*
  4. Add the display, the font, `DXYN` with collisions, `FX29`, `FX33` (BCD), `FX55` and `FX65`. *Check: a ROM drawing the digit 7 leaves the right bits in the display.*
  5. Add timers (`FX07`, `FX15`, `FX18`), `tick()`, and keys (`EX9E`, `EXA1`, `FX0A`, which waits without advancing the PC). *Check: tests with keys set directly.*
  6. Write the front end: ROM loading (chapter 26), the frame loop with `sleep_until`, rendering, and raw mode in a RAII class. *Check: the IBM logo ROM displays; quitting restores the terminal even after an error.*
  7. Add `Quirks` and command-line options for them and the speed (chapter 27's parser). *Check: the quirks test ROM passes with the right settings.*
  8. Run the community test suite and fix every failure, adding a unit test for each first. *Check: every test ROM shows its pass screen.*
  9. Release as in chapter 33: formatting, clang-tidy, docs, CI, version, tag. *Check: a friend can install it and play a game from the README.*
- **Extensions:**
  - An SDL2 front end with scaling and sound, as a second executable on the same core.
  - A debugger mode: pause, step, registers, stack and disassembly around the PC.
  - SUPER-CHIP: 128 × 64 mode, scrolling and the extra instructions.
  - Save states by serializing the `Machine`.
- **Done when:** every instruction is unit-tested, the community test ROMs pass, several games are playable, the core has no I/O and runs its tests under the sanitizers, malformed ROMs produce errors instead of crashes, and the release is published.

## Where to go from here

You've worked through modern C++ from `std::println` to templates, concurrency
and the tools around them. Some directions:

- **The roadmap's next projects** in `projects.html`: a ray tracer (#14b, with
  your `mat` type), a Redis-like server (#16), a Game Boy emulator (#14a), a
  storage engine.
- **Read good C++.** The standard library implementation in
  `/usr/include/c++/16/` (dense, but instructive), and well-run open-source
  projects: LLVM, Abseil, fmt, SerenityOS, the Chromium style guide.
- **Books.** Stroustrup's *A Tour of C++* (third edition) for a short overview,
  *Effective Modern C++* by Scott Meyers for C++11/14 depth, and the Core
  Guidelines themselves.
- **Then Rust**, the next guide on the roadmap: it takes C++'s ideas about
  ownership, RAII and zero-cost abstraction, and makes the compiler enforce
  them.
