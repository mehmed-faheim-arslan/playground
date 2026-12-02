# Enums and Pattern Matching

## What to expect from this chapter

Rust's `enum` is the tagged union from the Zig book (`union(enum)`) and C++'s
`std::variant`, built into the language: each **variant** can carry its own
data, and the only way to get at that data is `match`, which the compiler checks
for exhaustiveness. Together with **patterns**, which destructure values in
`match`, `if let`, `let else` and function parameters, enums are how Rust models
"one of several kinds of thing", and how it represents absence (`Option`) and
failure (`Result`, chapter 13).

## Enums with data

```rust
#[derive(Debug, Clone, PartialEq)]
enum Shape {
    Circle { r: f64 },
    Rect { w: f64, h: f64 },
    Point,
}
impl Shape {
    fn area(&self) -> f64 {
        match self {
            Shape::Circle { r } => std::f64::consts::PI * r * r,
            Shape::Rect { w, h } => w * h,
            Shape::Point => 0.0,
        }
    }
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Opcode { Nop = 0x00, Load = 0x10, Store = 0x11 }
fn classify(n: i32) -> &'static str {
    match n {
        i32::MIN..=-1 => "negative",
        0 => "zero",
        1..=9 => "digit",
        x if x % 2 == 0 => "big even",
        _ => "big odd",
    }
}
fn parse_kv(line: &str) -> Option<(&str, &str)> {
    let Some((k, v)) = line.split_once('=') else { return None; };
    Some((k.trim(), v.trim()))
}
fn main() {
    let shapes = vec![Shape::Circle { r: 1.0 }, Shape::Rect { w: 2.0, h: 3.0 }, Shape::Point];
    for s in &shapes { println!("{s:?} {:.2}", s.area()); }
    if let Shape::Rect { w, .. } = &shapes[1] { println!("rect width {w}"); }
    println!("{}", shapes.iter().filter(|s| matches!(s, Shape::Circle { .. })).count());
    println!("{} {} {} {}", classify(-5), classify(0), classify(7), classify(12));
    println!("{:?} {:?}", parse_kv(" port = 80 "), parse_kv("nope"));
    println!("{} {:?}", Opcode::Store as u8, Opcode::Load);
    let pair = (3, -3);
    match pair {
        (x, y) if x + y == 0 => println!("opposites"),
        (x, _) if x % 2 == 0 => println!("even first"),
        _ => println!("other"),
    }
    let n = 42;
    match n { small @ 0..=9 => println!("small {small}"), big => println!("big {big}") }
    println!("{} {} {}", std::mem::size_of::<Shape>(), std::mem::size_of::<Option<Box<i32>>>(), std::mem::size_of::<Option<u32>>());
}
```

```
Circle { r: 1.0 } 3.14
Rect { w: 2.0, h: 3.0 } 6.00
Point 0.00
rect width 2
1
negative zero digit big even
Some(("port", "80")) None
17 Load
opposites
big 42
24 8 8
```

`enum Shape` has three variants: `Circle` with a named field, `Rect` with two,
and `Point` with none. Variants can also hold unnamed fields like tuple structs
(`Move(i32, i32)`). A value is exactly one variant, and enums get methods in
`impl` blocks like structs.

`size_of::<Shape>()` is 24: the largest variant (`Rect`'s 16 bytes) plus the
tag, rounded for alignment, the same as Zig's tagged unions. And
`Option<Box<i32>>` is 8 bytes, the same as `Box<i32>`, because a `Box` can never
be null, so the compiler uses null for `None`: the **niche optimization**, which
makes optional pointers free, as in Zig.

## `match`

`match` compares a value against patterns, top to bottom, and runs the first arm
that matches. It's an expression, and it must be **exhaustive**:

```rust-err
enum Light { Red, Amber, Green }

fn name(l: Light) -> &'static str {
    match l {
        Light::Red => "red",
        Light::Green => "green",
    }
}

fn main() { name(Light::Amber); }
```

```
error[E0004]: non-exhaustive patterns: `Light::Amber` not covered
 --> src/main.rs:4:11
  |
4 |     match l {
  |           ^ pattern `Light::Amber` not covered
  |
note: `Light` defined here
 --> src/main.rs:1:6
  |
1 | enum Light { Red, Amber, Green }
  |      ^^^^^        ----- not covered
```

As in Zig, and unlike C++'s `-Wswitch` warning, this is an error. Add a variant
to an enum, and every `match` that doesn't handle it stops compiling, listing
exactly what's missing.

:::good Match every variant explicitly instead of using `_`.
```rust-avoid
match token {
    Token::Number(n) => parse_number(n),
    Token::Ident(s) => parse_ident(s),
    _ => {}                          // swallows every variant added later
}
```
```rust-prefer
match token {
    Token::Number(n) => parse_number(n),
    Token::Ident(s) => parse_ident(s),
    Token::Comma | Token::Semicolon | Token::Eof => {}
}
```
A wildcard turns "I forgot to handle the new variant" back into a silent runtime
bug. List variants, combining them with `|` where they share an arm. Clippy's
`wildcard_enum_match_arm` (a restriction lint) enforces it for codebases that
want it.
:::

## Patterns

Patterns appear in `match` arms, `let`, `if let`, `while let`, `for` and function
parameters. The forms:

| Pattern | Matches |
|---|---|
| `42`, `'a'`, `"text"`, `true` | that literal |
| `0..=9`, `'a'..='z'` | a range (inclusive) |
| `A \| B` | either |
| `x` | anything, binding it to `x` |
| `_` | anything, discarding it |
| `Shape::Rect { w, h }`, `Shape::Rect { w, .. }` | a variant, binding fields; `..` ignores the rest |
| `(a, b)`, `[first, .., last]` | tuples and slices, destructured |
| `name @ 0..=9` | a sub-pattern, also binding the whole value |
| `&x`, `ref x` | dereference; bind by reference |

A **guard** (`x if x % 2 == 0`) adds a condition to an arm. `classify` in the
program combines ranges, a literal, a guard and a catch-all.

### Matching on references

`match self` in `area` matches a `&Shape`, and the bindings `r`, `w`, `h` become
references (`&f64`) automatically: Rust's **default binding modes**. You rarely
write `&` or `ref` in patterns; matching through a reference just works and
doesn't move anything out.

## `if let`, `let else` and `matches!`

When only one variant matters, `match` with a `_ => {}` arm is verbose. `if let`
handles one pattern:

```rust-frag
if let Shape::Rect { w, .. } = &shape {
    println!("rect width {w}");
}
```

`let else` binds a pattern or **must** leave the scope, the Rust spelling of Zig's
`orelse return`:

```rust-frag
fn parse_kv(line: &str) -> Option<(&str, &str)> {
    let Some((key, value)) = line.split_once('=') else {
        return None;
    };
    Some((key.trim(), value.trim()))
}
```

After the `let else`, `key` and `value` are plain bindings for the rest of the
function, which keeps the main path unindented. `matches!(value, pattern)` is a
`bool`: `matches!(s, Shape::Circle { .. })`.

:::good Use `let else` for early exits; keep the happy path flat.
```rust-avoid
if let Some((k, v)) = line.split_once('=') {
    if let Ok(port) = v.trim().parse::<u16>() {
        // the real work, two levels deep
    }
}
```
```rust-prefer
let Some((k, v)) = line.split_once('=') else { return Err(ConfigError::NoEquals) };
let Ok(port) = v.trim().parse::<u16>() else { return Err(ConfigError::BadPort) };
// the real work, at the top level
```
Each `let else` handles one failure where it happens, and the rest of the
function works with plain values. (Chapter 13's `?` shortens this further for
`Option` and `Result`.)
:::

## C-like enums

An enum whose variants have no data is a C enum with scoping and exhaustiveness:

```rust-frag
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Opcode { Nop = 0x00, Load = 0x10, Store = 0x11 }

let byte = Opcode::Store as u8;   // 0x11 (17)
```

`as` converts to the integer. The reverse needs a `match` (or a `TryFrom`
implementation, chapter 17), because not every integer is a valid variant;
there's no unchecked `static_cast` from integer to enum in safe Rust.
`#[repr(u8)]` fixes the representation for binary formats and FFI.

## `Option` is an enum

The standard library's `Option` is defined as:

```rust-frag
enum Option<T> {
    None,
    Some(T),
}
```

There's nothing special about it except that it's in the prelude (always in
scope, so you write `Some(x)` and `None` directly). That's how Rust has no null:
absence is a variant you must match. Chapter 13 is about `Option` and `Result`.

:::std
Idiomatic Rust models alternatives as enums with data, matches exhaustively
(avoiding `_` for enums that will grow), uses `if let` for one case, `let else`
for early exits, `matches!` for tests, and `#[non_exhaustive]` on public enums a
library may extend (forcing downstream `match`es to keep a wildcard). Clippy has
many lints for patterns (`single_match`, `match_like_matches_macro`,
`manual_let_else`).
:::

## Summary

- `enum` variants can carry data (named or positional); an enum value is exactly one
  variant; size is the largest variant plus a tag, with niches used where possible.
- `match` is an exhaustive expression (`E0004` for a missing variant); arms combine
  with `|`; guards add conditions.
- Patterns destructure literals, ranges, variants, tuples, slices and references,
  binding parts; `@` binds the whole.
- `if let` for one pattern, `let else` for "match or leave", `matches!` for a `bool`.
- C-like enums convert to integers with `as`; the reverse needs a `match`.
- `Option<T>` is an ordinary enum: `Some(T)` or `None`.

## Exercises & Projects

### Drills

- Leave a variant out of a `match` and read the error.
- Add a variant to an enum and see which `match`es fail.
- Use `if let` and then `let else` on the same `Option`.
- Match a tuple with a guard.
- Print `size_of` of an enum with a `Box` variant and of `Option<&u8>`.
- Convert a C-like enum to `u8` with `as`, then write the reverse with `match`.

### Exercises

Test-first.

1. `enum Direction` with `turn_right`, `opposite` and `Display`.
2. `enum Token { Number(f64), Plus, Minus, Star, Slash, LParen, RParen }` and `fn tokenize(s: &str) -> Option<Vec<Token>>`.
3. Add `perimeter` and a `Triangle` variant to `Shape`; note which code the compiler makes you update.
4. A traffic-light state machine: `enum Light` with `next(self) -> Light` and `duration(&self) -> u32`.
5. `enum Json { Null, Bool(bool), Number(f64), Str(String), Array(Vec<Json>) }` with a `to_string` that escapes strings.

### ⭐ Project: stackvm-rs

- **Time:** 2–3 sessions.
- **Roadmap:** the Zig book's stackvm, ported; warm-up for the custom ISA projects and the CHIP-8 emulator (chapter 34).
- **Teaches:** an enum of instructions with data, exhaustive `match` dispatch, an assembler parsing text into enum values, `let else` for error paths.
- **MVP:**
  - `enum Instr { Push(i64), Pop, Add, Sub, Mul, Div, Dup, Swap, Jump(usize), JumpIfZero(usize), Print, Halt }`.
  - `struct Vm { program: Vec<Instr>, pc: usize, stack: Vec<i64> }` with `step` and `run`, the stack limited to 256 entries.
  - An assembler: `fn assemble(src: &str) -> Result<Vec<Instr>, String>` (with the line number in errors; `Result` is previewed here: `Ok(...)`/`Err(...)`).
  - Runtime errors (stack underflow/overflow, division by zero, bad jump) reported with the pc and the instruction.
- **Build it step by step:**
  1. `play new rust stackvm` with a library and binary. *Check: builds.*
  2. Write `Instr` and `Vm::step` with a `match` on the current instruction, returning an `Option<String>` error for now. *Check: `Push 2, Push 3, Add` leaves 5.*
  3. Add the stack limits and division by zero. *Check: a test for each error.*
  4. Add jumps and `run`. *Check: a countdown from 10 prints 10 to 1.*
  5. Write `assemble` with `lines()`, comments (`;`), `split_whitespace`, and a `match` on the mnemonic, using `let else` for a missing operand. *Check: errors report the right line for an unknown instruction and a missing operand.*
  6. Write `main` assembling and running a program from a file path given as an argument (`std::fs::read_to_string`, chapter 25). *Check: a factorial program prints 3628800; a division by zero reports its pc.*
- **Extensions:**
  - Labels in the assembler, resolved in a second pass.
  - `Call` and `Ret` with a return stack; recursive Fibonacci.
- **Done when:** every instruction is tested, every error carries its location, and the `match` in `step` has no wildcard.
