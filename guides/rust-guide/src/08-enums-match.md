# Enums, Pattern Matching, and `Option`

If ownership is the feature that makes Rust *safe*, enums are the feature
that make it *pleasant*. Rust enums aren't C enums. They're tagged unions
that the compiler checks for you.

## Enums with data

Remember the C pattern:

```c
enum shape_kind { CIRCLE, RECT };
struct shape {
    enum shape_kind kind;
    union { struct { double r; } circle; struct { double w, h; } rect; };
};
// ...and every switch must check kind before touching the union. Or else.
```

In Rust:

```rust
#[derive(Debug)]
enum Shape {
    Circle { r: f64 },
    Rect { w: f64, h: f64 },
    Triangle(f64, f64, f64),
    Point,
}

fn area(s: &Shape) -> f64 {
    match s {
        Shape::Circle { r } => std::f64::consts::PI * r * r,
        Shape::Rect { w, h } => w * h,
        Shape::Triangle(a, b, c) => {
            let p = (a + b + c) / 2.0;
            (p * (p - a) * (p - b) * (p - c)).sqrt()
        }
        Shape::Point => 0.0,
    }
}

fn main() {
    let shapes = vec![
        Shape::Circle { r: 1.0 },
        Shape::Rect { w: 2.0, h: 3.0 },
        Shape::Triangle(3.0, 4.0, 5.0),
        Shape::Point,
    ];
    for s in &shapes {
        println!("{s:?} -> {:.3}", area(s));
    }
}
```

Each **variant** can carry its own data. The tag is managed by the compiler.
You *can't* read a `Rect`'s `w` without first matching that it's a `Rect`.
And if you add a new variant, every `match` that doesn't handle it stops
compiling, so the compiler gives you a to-do list of places to update.

:::why
"Make invalid states unrepresentable." With enums you can describe your
data so precisely that whole classes of bugs can't be expressed. A
connection is `Disconnected`, `Connecting { attempt: u32 }`, or
`Connected { socket: TcpStream }`. You can't have a socket while
disconnected, because there's nowhere to put it. You'll design types this
way for the rest of your career, in every language.
:::

## `Option<T>`: no more NULL

Rust has no null pointers. A value that might be absent has type
`Option<T>`, which is just an enum from the standard library:

```rust-frag
enum Option<T> {
    None,
    Some(T),
}
```

```rust
fn find_index(haystack: &[i32], needle: i32) -> Option<usize> {
    for (i, &x) in haystack.iter().enumerate() {
        if x == needle { return Some(i); }
    }
    None
}

fn main() {
    let v = [4, 8, 15, 16, 23, 42];
    match find_index(&v, 15) {
        Some(i) => println!("found at {i}"),
        None => println!("not found"),
    }
    if let Some(i) = find_index(&v, 42) {          // when you only care about one case
        println!("42 at {i}");
    }
    let i = find_index(&v, 99).unwrap_or(usize::MAX);
    println!("{i}");
    let Some(j) = find_index(&v, 8) else {          // let-else: early exit on the other case
        println!("no 8");
        return;
    };
    println!("8 at {j}");
}
```

You can't use an `Option<usize>` as a `usize`. You have to open it with
`match`, `if let`, `let ... else`, or one of the helper methods. So
forgetting the NULL check stops being possible. Better still, an
`Option<&T>` or `Option<Box<T>>` is the same size as a plain pointer, because
the compiler uses the null bit pattern for `None`. In machine terms it's a C
pointer that might be NULL, but the type system makes you check.

### Handy `Option` methods

| Method | Does |
|---|---|
| `.unwrap()` / `.expect("msg")` | take the value or panic (prototypes, tests, "can't happen") |
| `.unwrap_or(default)` / `.unwrap_or_else(f)` | value or fallback |
| `.map(f)` | transform the inside if present |
| `.and_then(f)` | chain another Option-returning step |
| `.ok_or(err)` | convert to `Result` (next chapter) |
| `.is_some()` / `.is_none()` | test |
| `.take()` | move the value out, leaving `None` (great for state machines) |

## Patterns everywhere

Patterns aren't only for `match`. They show up in `let`, function
parameters, `for` loops, `if let` and `while let`:

```rust
fn main() {
    let point = (3, -7);
    match point {
        (0, 0) => println!("origin"),
        (x, 0) | (0, x) => println!("on an axis at {x}"),
        (x, y) if x == y => println!("diagonal"),
        (x, y @ ..=-1) => println!("below the x axis: {x},{y}"),
        _ => println!("somewhere"),
    }

    let mut stack = vec![1, 2, 3];
    while let Some(top) = stack.pop() {        // loop until None
        print!("{top} ");
    }
    println!();

    let data = [1, 2, 3, 4, 5];
    match data {
        [first, .., last] => println!("{first}..{last}"),   // slice patterns
    }
}
```

## C-like enums still exist

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[repr(u8)]
enum Opcode { Nop = 0x00, Load = 0x01, Store = 0x02, Halt = 0xFF }

fn main() {
    println!("{:?} = {:#04x}", Opcode::Halt, Opcode::Halt as u8);
}
```

Going the other way (byte → enum) needs a `match` or `TryFrom`, because not
every byte is a valid opcode. That's a feature: it forces you to handle
illegal instructions.

## Exercises & Projects

### Drills

- Add a `Hexagon` variant to `Shape` and read the non-exhaustive error from `area`.
- Try to use an `Option<i32>` in arithmetic. Read the error.
- Rewrite a `match` on `Option` as `if let`, then as `let ... else`, then with `.map(...).unwrap_or(...)`.
- Print `size_of::<Option<&u8>>()`, `size_of::<&u8>()`, `size_of::<Option<u32>>()`. Explain.
- Write `impl TryFrom<u8> for Opcode` returning `Err(byte)` on unknown bytes.

### Exercises

1. `enum Token { Num(f64), Op(char), LParen, RParen }` and a tokenizer `fn tokenize(&str) -> Vec<Token>`, then an RPN evaluator over a token list.
2. A traffic-light state machine: `enum Light { Red { secs_left: u32 }, Green { .. }, Yellow { .. } }` with `fn tick(self) -> Light`.
3. `enum Json { Null, Bool(bool), Num(f64), Str(String), Arr(Vec<Json>), Obj(Vec<(String, Json)>) }` and a pretty-printer. (Recursive enums need indirection in some cases; `Vec` provides it here.)
4. A command parser for a text adventure: `enum Command { Go(Direction), Take(String), Look, Quit }` parsed from lines; unknown input returns `None`.
5. A doubly-recursive expression enum `enum Expr { Num(i64), Add(Box<Expr>, Box<Expr>), Mul(Box<Expr>, Box<Expr>), Neg(Box<Expr>) }` with `eval` and `to_string`. (`Box` = heap pointer, chapter 16. A recursive enum needs it so its size is finite.)

### ⭐ Project: Brainfuck interpreter (roadmap #9)

- **Time:** 1–2 evenings.
- **Roadmap:** #9 (§12 Pre-Stage 3) and codingchallenges "Brainfuck". First "read the primary spec" project.
- **Teaches:** enums as an instruction set, `match` dispatch, a pre-computed jump table, error enums.
- **MVP:**
  - Parse the source into `Vec<Op>` with `enum Op { Add(u8), Move(isize), Out, In, JumpIfZero(usize), JumpIfNonZero(usize) }`. Collapse runs (`+++` → `Add(3)`) and resolve bracket targets at parse time with a stack.
  - Unmatched brackets → `Err(ParseError::Unmatched { pos })` with a clear message.
  - 30,000-cell `u8` tape, wrapping arithmetic, pointer bounds-checked (error, not UB).
- **Extensions:**
  - More optimization ops: `Clear` for `[-]`, `MoveUntilZero` for `[>]`, multiply loops. Benchmark `mandelbrot.b` before and after each.
  - A compile-to-C mode that emits a C program; compare speed against your interpreter.
  - (Later) a JIT (Weird Shelf "Brainfuck JIT").
- **Done when:** runs hello world, `bench.b`, `mandelbrot.b` and the codingchallenges tests; README with an optimization table (time per op added).
