# Hello, Cargo

In C you had `cc`, `make`, and maybe a package manager if your OS had one.
In Rust, one tool does all of it: **Cargo**. It creates projects, builds
them, runs tests, fetches dependencies, generates docs, and runs the linter.

```sh
cargo new hello
cd hello
cargo run
```

That printed `Hello, world!`. Cargo made this:

```
hello/
├── Cargo.toml     # the manifest: name, version, edition, dependencies
└── src/
    └── main.rs    # the program
```

And `src/main.rs` is:

```rust
fn main() {
    println!("Hello, world!");
}
```

Let's look at it piece by piece.

**`fn main()`**: functions are declared with `fn`. No return type means it
returns "nothing" (`()`, the unit type, more on it later). No `argc`/`argv`
here; arguments come from `std::env::args()`.

**`println!`**: the `!` means it's a **macro**, not a function. It checks the
format string against the arguments at compile time, so `{}` with the wrong
number of arguments is a compile error. Rust macros are hygienic and
syntax-aware, nothing like C's text-pasting preprocessor.

## Formatting

```rust
fn main() {
    let name = "Beej";
    let items = 42;
    let ratio = 0.125;
    println!("{} has {} items ({:.1}%)", name, items, ratio * 100.0);
    println!("{name} again, inline");                    // names captured directly
    println!("hex {:#x} bin {:#010b} pad [{:>6}]", 255, 5, items);
    println!("debug view: {:?}", (1, "two", [3, 4]));     // {:?} = Debug format
    eprintln!("this goes to stderr");
    let s = format!("{:05}", 7);                          // returns a String
    println!("{s}");
}
```

Two families of placeholders: `{}` uses the `Display` trait (meant for users,
and not every type has it), and `{:?}` uses `Debug` (meant for programmers;
most types have it, and you can derive it for your own). When you're debugging, `{:?}` and
`{:#?}` (pretty-printed) are your `printf`.

## Cargo commands you'll use daily

```sh
cargo run                 # build (debug) and run
cargo run -- arg1 arg2    # pass arguments to your program (note the --)
cargo build --release     # optimized build -> target/release/hello
cargo check               # type-check only, very fast: your inner loop
cargo test                # run tests (chapter 11)
cargo clippy              # the linter: hundreds of extra checks
cargo fmt                 # format the code: there's one style, use it
cargo doc --open          # docs for your code AND all dependencies
```

:::tip
`cargo check` is the command you'll run most. It's the compiler without code
generation, usually done in a second, and it tells you about every borrow
error. Many editors run it on save via rust-analyzer. Set that up now. It
makes learning Rust much faster.
:::

## Debug vs release builds

Debug builds (`cargo build`) are unoptimized and **check integer overflow**:
adding 1 to a `u8` that holds 255 panics with "attempt to add with overflow"
(when both operands are constants, the compiler rejects it outright). Release builds
(`--release`) are optimized and wrap on overflow instead. Compare that with
C, where signed overflow is undefined in every build. Benchmarks are always
done with `--release`.

## Reading input

```rust
use std::io;

fn main() {
    println!("Enter a number:");
    let mut line = String::new();
    io::stdin().read_line(&mut line).expect("failed to read stdin");
    match line.trim().parse::<i64>() {
        Ok(n) => println!("double is {}", n * 2),
        Err(e) => eprintln!("that's not a number: {e}"),
    }
}
```

Lots of new syntax here: `let mut`, `&mut`, `.expect`, `match`, `Ok`/`Err`,
`parse::<i64>()`. Don't worry. Each of these gets its own chapter. For now,
notice the shape: **reading can fail, parsing can fail, and the code must say
what happens in each case.** `.expect("msg")` means "crash with this message
if it failed". It's fine for tiny programs. Real programs use `match` or `?`
(chapter 9).

## Dependencies

Adding a library ("crate") from crates.io is one line:

```sh
cargo add rand
```

That edits `Cargo.toml` and the next build downloads and compiles it.
`Cargo.lock` records exact versions so builds are reproducible: commit it
for binaries. This book uses **only the standard library** in its examples
so you learn the language itself. The project catalog lists the crates
worth knowing.

:::std
Every Rust project uses `rustfmt` with the default **Rust Style Guide** and
runs `cargo clippy -- -D warnings` in CI. Lint levels are shared through a
`[lints]` table in `Cargo.toml` (chapter 22), so the whole team gets the same
checks.
:::

## Exercises & Projects

### Drills

- `cargo new` a project, run it, then run `cargo build --release` and compare the binary sizes in `target/debug` and `target/release`.
- Remove the `!` from `println!` and read the error.
- Use `println!("{} {}", 1)` and read the error. (Compile-time format checking.)
- Print a tuple and an array with `{:?}` and `{:#?}`.
- Compute `let x: u8 = 255; let y = x + 1;` with the 255 read from input (so the compiler can't see it). Run in debug and in release. Explain the difference.

### Exercises

1. Print a multiplication table 1–12 with perfectly aligned columns.
2. Read lines from stdin until EOF (`read_line` returns `Ok(0)` at EOF) and print count, sum, min, max and mean of the numbers. Skip and report lines that aren't numbers.
3. Read a line and print it reversed (`line.trim().chars().rev().collect::<String>()`; you'll understand every piece by chapter 15) and uppercased (`to_uppercase()`).
4. Run `cargo clippy` on all three exercises and fix every warning.
5. Run `cargo doc --open` and find the docs for `String::trim`. Read the example in it.

### ⭐ Project: fortune-rs

- **Time:** 1 session.
- **Roadmap:** warm-up; sets up your Cargo loop and README habit.
- **Teaches:** Cargo, formatting, arguments, a first dependency (optional).
- **MVP:**
  - 20+ quotes in a `const QUOTES: [&str; N]` array; print a random one. For randomness, either `cargo add rand` or seed a tiny xorshift generator from `std::time::SystemTime::now()`. Writing your own PRNG is a fun first function.
  - `fortune-rs N` prints quote N (`std::env::args().nth(1)`); invalid or out-of-range N → message to stderr, exit code 1 (`std::process::exit(1)`).
  - Word-wrap at 60 columns.
- **Extensions:** `--all`, `--seed S`, a cowsay-style speech bubble.
- **Done when:** clippy-clean, `cargo fmt` applied, README with build/run and your estimate vs actual.
