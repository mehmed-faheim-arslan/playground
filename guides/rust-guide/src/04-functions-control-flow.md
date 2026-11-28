# Functions, Expressions, and Control Flow

This chapter has one big idea and a bunch of small ones. The big idea:
**almost everything in Rust is an expression**, meaning it produces a value.
Once that clicks, a lot of Rust syntax that looks weird turns out to be
quite tidy.

## Functions

```rust
fn add(a: i32, b: i32) -> i32 {
    a + b          // no semicolon: this is the return value
}

fn print_sum(a: i32, b: i32) {
    println!("{}", add(a, b));
}

fn main() {
    print_sum(2, 3);
}
```

Parameter types are mandatory, the return type comes after `->`, and the
**last expression in a block, with no semicolon, is the value of the
block**. `return x;` exists for early returns, but the idiom is the
tail expression.

:::watch
The semicolon matters. `a + b` is the value. `a + b;` is a statement that
throws the value away, so the function returns `()`, and you get
"mismatched types: expected `i32`, found `()`". The compiler usually even
suggests removing the semicolon. You'll make this mistake a lot in the first
week.
:::

## Blocks are expressions

```rust
fn main() {
    let x = 7;
    let parity = if x % 2 == 0 { "even" } else { "odd" };   // if is an expression
    let y = {
        let t = x * 2;
        t + 1                  // block's value
    };
    println!("{parity} {y}");
}
```

That's why Rust has no ternary `?:`. `if` already returns a value. Both
branches must have the same type.

## Loops

```rust
fn main() {
    // while: just like C
    let mut n = 27u64;
    let mut steps = 0;
    while n != 1 {
        n = if n % 2 == 0 { n / 2 } else { 3 * n + 1 };
        steps += 1;
    }
    println!("collatz(27) takes {steps} steps");

    // for over a range: half-open, like C's i < 10
    for i in 0..5 { print!("{i} "); }
    println!();
    for i in (0..=10).rev().step_by(5) { print!("{i} "); }   // 10 5 0
    println!();

    // loop: infinite, and break can carry a value
    let mut tries = 0;
    let found = loop {
        tries += 1;
        if tries * tries > 200 { break tries; }
    };
    println!("first square > 200: {found}^2");

    // labeled breaks for nested loops
    'outer: for a in 1..20 {
        for b in a..20 {
            let c2 = a * a + b * b;
            let c = (c2 as f64).sqrt() as i32;
            if c * c == c2 && c < 20 {
                println!("pythagorean triple: {a} {b} {c}");
                break 'outer;
            }
        }
    }
}
```

There is **no C-style `for (i = 0; i < n; i++)`**. You iterate over ranges
and collections, and indexing loops are less common than you'd expect
(chapter 15). Labeled `break 'outer` replaces the C `goto` you used for
breaking out of nested loops.

## `match`: a more powerful switch

```rust
fn classify(n: i32) -> &'static str {
    match n {
        i32::MIN..=-1 => "negative",
        0 => "zero",
        1 | 2 | 3 => "small",
        x if x % 2 == 0 => "even and big",
        _ => "odd and big",
    }
}

fn main() {
    for n in [-5, 0, 2, 10, 11] {
        println!("{n}: {}", classify(n));
    }
}
```

`match` is like `switch` with three important differences. It must be **exhaustive**
(the `_` arm catches everything else; leave a case out and it won't
compile). It matches **patterns**: ranges, alternatives `|`, guards `if`,
and destructuring of tuples and structs. And it has **no fallthrough**,
which removes the forgotten-`break` bug entirely. It really comes into its
own with enums in chapter 8.

(`&'static str` is a string slice that lives for the whole program, like a
string literal. Lifetimes get their own chapter. For now read it as "string
literal type".)

## Recursion and the stack

Recursion works as in C, with the same stack limit (8 MB main thread on
Linux). Rust doesn't guarantee tail-call optimization, so deep recursion
should become a loop.

## Exercises & Projects

### Drills

- Write a function returning `i32` whose last line ends in a semicolon. Read the error and the compiler's suggestion.
- Write `let x = if cond { 1 } else { "one" };` and read the error.
- Use `loop` + `break value` to find the first power of 2 greater than 1,000,000.
- Write a `match` on an `i32` without a `_` arm. Read the "non-exhaustive patterns" error, which lists exactly what's missing.
- Rewrite a C `switch` with fallthrough from one of your projects as a `match` with `|` patterns.

### Exercises

1. FizzBuzz to 100 using a single `match` on the tuple `(i % 3, i % 5)`.
2. `fn is_prime(n: u64) -> bool` and print all primes below 1000, 10 per line.
3. `fn gcd(a: u64, b: u64) -> u64` recursively and iteratively; `fn lcm` using it.
4. Print a diamond of `*` of height n read from input.
5. Collatz explorer: for n in 1..1_000_000, find the starting number with the longest chain. Time debug vs `--release` builds.

### ⭐ Project: Game of Life (roadmap #4)

- **Time:** a weekend.
- **Roadmap:** #4 Conway's Game of Life (§12 Stage 2, fun track).
- **Teaches:** fixed-size arrays, nested loops, `match` on neighbor counts, expressions.
- **MVP:**
  - `const W: usize = 64; const H: usize = 32;` and a grid `[[bool; W]; H]`; edges wrap (use `(x + W - 1) % W` so you never go negative with `usize`).
  - `fn step(g: &[[bool; W]; H]) -> [[bool; W]; H]` (you'll fully understand the `&` next chapter; for now it means "look at, don't take").
  - The rules as one `match (alive, neighbors)` expression.
  - Animate in the terminal: `print!("\x1b[H")` to home the cursor, `std::thread::sleep(std::time::Duration::from_millis(80))` between frames.
- **Extensions:**
  - Load patterns from plaintext `.cells` files (glider gun!) given on the command line.
  - Count generations until the board repeats a state (store hashes of previous boards).
  - Use Unicode half-blocks (`▀▄█`) to show two rows per terminal line.
- **Done when:** a glider moves across and wraps correctly; blinker and block behave; README with a screenshot/GIF.
