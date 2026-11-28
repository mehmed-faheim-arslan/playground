# Closures and Iterators

You've been seeing `|x| x * 2` and `.iter().map(...)` for a few chapters.
This chapter explains them properly. Iterators are where Rust code starts to
look different from C: instead of index loops you build pipelines, and they
compile to the same tight loops you'd write by hand.

## Closures

```rust
fn main() {
    let add = |a: i32, b: i32| a + b;          // types often inferred
    let square = |x: i32| x * x;
    println!("{} {}", add(2, 3), square(9));

    let threshold = 50;
    let above = |s: &i32| *s >= threshold;     // captures threshold by reference
    let scores = vec![12, 80, 50, 49, 97];
    println!("{}", scores.iter().filter(|s| above(s)).count());

    let mut calls = 0;
    let mut tick = || calls += 1;              // captures calls mutably
    tick(); tick();
    println!("{calls}");

    let name = String::from("ada");
    let greet = move || println!("hi {name}"); // `move`: takes ownership of name
    greet();
    // println!("{name}");                     // error: name moved into the closure
}
```

A closure is an anonymous struct holding its captured variables, plus a call
method. Same as C++ lambdas. Captures are inferred from use: borrow if you
only read, mutable borrow if you modify, move if you consume. Put `move` in
front to force ownership. You need that when the closure outlives the
current scope (threads, returned closures).

### The three closure traits

| Trait | Can be called | Captures used as |
|---|---|---|
| `Fn` | many times, concurrently | `&` |
| `FnMut` | many times, exclusively | `&mut` |
| `FnOnce` | once | by value (consumed) |

Functions that accept closures say which they need:
`fn apply<F: Fn(i32) -> i32>(f: F)`, or `impl FnMut()`. Plain `fn` items
work too. `fn(i32) -> i32` is a function-pointer type, like C's.

## Iterators

An iterator is anything that implements:

```rust-frag
trait Iterator {
    type Item;
    fn next(&mut self) -> Option<Self::Item>;
    // ...and ~75 provided methods built on top of next()
}
```

`for x in thing` calls `next()` until it returns `None`. Three ways to get
one from a collection, matching the three ownership modes:

| | Yields | Collection afterwards |
|---|---|---|
| `v.iter()` | `&T` | unchanged |
| `v.iter_mut()` | `&mut T` | modified in place |
| `v.into_iter()` | `T` | consumed |

## Adapters and consumers

```rust
use std::collections::HashMap;

fn main() {
    let words = ["apple", "Bob", "cat", "Dodo", "eel", "fig", "Gnu"];

    let caps: Vec<String> = words.iter()
        .filter(|w| w.chars().next().is_some_and(|c| c.is_uppercase()))
        .map(|w| w.to_lowercase())
        .collect();
    println!("{caps:?}");

    let total_len: usize = words.iter().map(|w| w.len()).sum();
    let longest = words.iter().max_by_key(|w| w.len());
    let pos = words.iter().position(|&w| w == "cat");
    println!("{total_len} {longest:?} {pos:?}");

    let by_len: HashMap<usize, Vec<&str>> = words.iter().fold(HashMap::new(), |mut m, &w| {
        m.entry(w.len()).or_insert_with(Vec::new).push(w);
        m
    });
    println!("{:?}", by_len.get(&3));

    for (i, pair) in words.windows(2).enumerate().take(2) {
        println!("{i}: {pair:?}");
    }
    let squares: Vec<u64> = (1..=10).map(|x| x * x).filter(|x| x % 2 == 1).collect();
    let zipped: Vec<(i32, char)> = [1, 2, 3].into_iter().zip("abc".chars()).collect();
    println!("{squares:?} {zipped:?}");
}
```

**Adapters** (`map`, `filter`, `enumerate`, `zip`, `take`, `skip`,
`chain`, `flat_map`, `rev`, `peekable`, `step_by`, `take_while`, `scan`,
`windows`/`chunks` on slices) are **lazy**. They just wrap the iterator.
Nothing runs until a **consumer** (`collect`, `sum`, `count`, `fold`, `max`,
`min_by_key`, `any`, `all`, `find`, `position`, `for_each`, or a `for` loop)
pulls items through.

`collect()` can build almost any collection: `Vec`, `String`, `HashMap`,
`HashSet`. It even turns an iterator of `Result<T, E>` into
`Result<Vec<T>, E>`, stopping at the first error. That's very handy for
parsing many lines.

:::why
Is this slower than an index loop? No. After optimization, an iterator chain
like the ones above usually compiles to the same machine code as a
hand-written loop, often better, because bounds checks disappear when the
compiler can see the iteration stays in range. Write the clear version and
check `--release` assembly if you doubt it. That's Rust's version of C++'s
zero-cost abstraction.
:::

## Writing your own iterator

```rust
struct Fib { a: u64, b: u64 }

impl Iterator for Fib {
    type Item = u64;
    fn next(&mut self) -> Option<u64> {
        let r = self.a;
        let next = self.a.checked_add(self.b)?;   // stop on overflow
        self.a = self.b;
        self.b = next;
        Some(r)
    }
}

fn main() {
    let fib = Fib { a: 0, b: 1 };
    let even_sum: u64 = fib.take_while(|&x| x < 4_000_000).filter(|x| x % 2 == 0).sum();
    println!("{even_sum}");
    println!("{}", Fib { a: 0, b: 1 }.count());   // how many fit in u64
}
```

Implement `next`, and you get all the adapters for free. That's a provided
method on a trait, from chapter 12, doing the work.

## Returning closures and iterators

```rust-frag
fn make_adder(n: i32) -> impl Fn(i32) -> i32 { move |x| x + n }
fn evens(limit: u32) -> impl Iterator<Item = u32> { (0..limit).filter(|x| x % 2 == 0) }
fn boxed_ops() -> Vec<Box<dyn Fn(f64) -> f64>> { vec![Box::new(|x| x * 2.0), Box::new(f64::sqrt)] }
```

`impl Trait` in return position means "some concrete type, I won't name it",
which is how you return closures and iterator chains whose real types are
unnameable. Use `Box<dyn Fn>` when you need different closures in one
collection.

## Exercises & Projects

### Drills

- Write a closure that moves a `String` in and call it twice. Then make it `FnOnce` by returning the string, and call it twice. Read the error.
- Build an iterator chain without a consumer and observe the "unused" warning (iterators are lazy and `#[must_use]`).
- Parse `"1 2 x 4"` with `.split_whitespace().map(str::parse::<i32>).collect::<Result<Vec<_>, _>>()`. Then remove the `x`.
- Write `(1..=n).product::<u64>()` for factorial and find where it overflows with `try_fold` and `checked_mul`.
- Implement `Iterator` for a countdown struct and use `.rev()` on it. Why doesn't that work? (Hint: `DoubleEndedIterator`.)

### Exercises

1. Rewrite three index-based loops from earlier chapters as iterator chains. Did any get worse?
2. `fn top_k_words(text: &str, k: usize) -> Vec<(&str, usize)>` as a single expression chain plus one `HashMap`.
3. A `struct Primes` iterator using an incremental sieve; print the 10,001st prime.
4. Implement `my_map`, `my_filter` and `my_take` as your own adapter structs wrapping another iterator, and chain them.
5. Read `/usr/share/dict/words` (or any word list) and use iterators to find the longest word made only of letters from the first row of a keyboard ("qwertyuiop").

### ⭐ Project: lsys — L-system fractals to SVG

- **Time:** 1 week.
- **Roadmap:** Stage 3 fun track, simulation/graphics interest spine; small code, beautiful output, rare on CVs. Uses the plotter's `SvgCanvas` from chapter 12 if you want.
- **Teaches:** iterators that produce iterators (`flat_map`), closures as rewrite rules, lazy generation of huge strings, turtle graphics.
- **MVP:**
  - Parse a rules file: axiom, rules like `F -> F+F-F-F+F`, angle, iterations.
  - Expand lazily: generation n is an iterator over `char`s produced by `flat_map` over generation n−1. Never materialize a gigabyte string. Measure peak memory.
  - Turtle interpreter (`F` draw forward, `f` move, `+`/`-` turn, `[`/`]` push/pop state) producing line segments, auto-scaled into an SVG.
  - Ship at least 6 presets: Koch snowflake, Sierpinski triangle, dragon curve, Hilbert curve, a fractal plant, Penrose tiling.
- **Extensions:**
  - Stochastic rules (`F -> 0.5: F[+F]F | 0.5: F[-F]F`) and parametric L-systems.
  - Animated growth: an SVG/GIF sequence over generations.
  - 3D turtle (`&`, `^`, `\`, `/`) rendered with a tiny perspective projection.
- **Done when:** generation 12 of the dragon curve renders with flat memory; README gallery of all presets with their rule files.
