# Iterators

## What to expect from this chapter

Iterators are how Rust loops. Every `for` loop runs on one, every collection
provides them, and a chain like `v.iter().filter(..).map(..).sum()` compiles to the
same machine code as a hand-written loop, with no bounds checks to elide and no
index to get wrong. This chapter covers the `Iterator` trait, the three ways to
iterate a collection, the common adapters and consumers, `collect` into any
collection, writing your own iterator, returning `impl Iterator`, and the
laziness that makes it all cost nothing.

## The tour

```rust
use std::collections::HashMap;
struct Countdown { n: u32 }
impl Iterator for Countdown {
    type Item = u32;
    fn next(&mut self) -> Option<u32> { if self.n == 0 { None } else { self.n -= 1; Some(self.n + 1) } }
}
fn evens(limit: u32) -> impl Iterator<Item = u32> { (0..limit).step_by(2) }
fn main() {
    let v = vec![5, 3, 8, 1, 9, 2];
    let squares_of_odds: Vec<i32> = v.iter().filter(|&&x| x % 2 == 1).map(|&x| x * x).collect();
    println!("{squares_of_odds:?}");
    let total: i32 = v.iter().sum();
    let (mn, mx) = (v.iter().min(), v.iter().max());
    println!("{total} {mn:?} {mx:?} {} {}", v.iter().any(|&x| x > 8), v.iter().all(|&x| x > 0));
    println!("{:?} {:?}", v.iter().position(|&x| x == 8), v.iter().find(|&&x| x > 5));
    let words = ["apple", "bob", "kiwi"];
    let longest = words.iter().max_by_key(|w| w.len());
    let joined: String = words.iter().map(|w| w.to_uppercase()).collect::<Vec<_>>().join("-");
    println!("{longest:?} {joined}");
    for (i, w) in words.iter().enumerate().skip(1) { print!("{i}:{w} "); }
    println!();
    let pairs: Vec<(i32, char)> = (1..4).zip("abc".chars()).collect();
    let lens: HashMap<&str, usize> = words.iter().map(|w| (*w, w.len())).collect();
    println!("{pairs:?} {:?}", lens.get("kiwi"));
    let flat: Vec<i32> = vec![vec![1, 2], vec![3]].into_iter().flatten().collect();
    let windows: Vec<i32> = v.windows(2).map(|w| w[1] - w[0]).collect();
    println!("{flat:?} {windows:?}");
    let product = (1..=5).fold(1, |acc, x| acc * x);
    println!("{} {:?} {:?}", product, Countdown { n: 3 }.collect::<Vec<_>>(), evens(10).collect::<Vec<_>>());
    let mut it = v.iter().peekable();
    while let Some(x) = it.next() { if let Some(&&next) = it.peek() { if next > *x { print!("{x}<{next} "); } } }
    println!();
    let chunks: Vec<Vec<i32>> = v.chunks(4).map(|c| c.to_vec()).collect();
    println!("{chunks:?} {}", (1..=1_000_000u64).filter(|n| n % 3 == 0).map(|n| n * 2).sum::<u64>());
}
```

```
[25, 9, 1, 81]
28 Some(1) Some(9) true true
Some(2) Some(8)
Some("apple") APPLE-BOB-KIWI
1:bob 2:kiwi
[(1, 'a'), (2, 'b'), (3, 'c')] Some(4)
[1, 2, 3] [-2, 5, -7, 8, -7]
120 [3, 2, 1] [0, 2, 4, 6, 8]
3<8 1<9
[[5, 3, 8, 1], [9, 2]] 333333666666
```

## The `Iterator` trait

```rust-frag
trait Iterator {
    type Item;
    fn next(&mut self) -> Option<Self::Item>;
    // ...and dozens of provided methods: map, filter, sum, collect, ...
}
```

An iterator produces items one at a time from `next`, returning `None` when
exhausted. Implementing `next` (as `Countdown` does) gives you every adapter and
consumer for free, through default methods (chapter 17). `for x in it` calls
`next` until `None`.

## `iter`, `iter_mut` and `into_iter`

| Call | Yields | The collection |
|---|---|---|
| `v.iter()` (or `for x in &v`) | `&T` | is borrowed, unchanged |
| `v.iter_mut()` (or `for x in &mut v`) | `&mut T` | is borrowed mutably |
| `v.into_iter()` (or `for x in v`) | `T` | is consumed (moved) |

That's chapter 8's ownership in iterator form. The `&&x` in
`filter(|&&x| x % 2 == 1)` is a pattern: `iter()` yields `&i32`, and `filter`
passes a reference to each item, so the closure receives `&&i32`, destructured to
`x: i32`. (Alternatives: `filter(|x| **x % 2 == 1)`, or `.copied()` first.)

## Adapters

Adapters transform an iterator into another iterator:

| Adapter | Yields |
|---|---|
| `map(f)`, `filter(p)`, `filter_map(f)` | transformed; matching; transformed-and-filtered (`f` returns `Option`) |
| `enumerate()`, `zip(other)`, `chain(other)` | `(index, item)`; pairs; one after the other |
| `take(n)`, `skip(n)`, `take_while(p)`, `skip_while(p)`, `step_by(n)` | prefixes, suffixes, strides |
| `rev()` | reversed (double-ended iterators) |
| `flatten()`, `flat_map(f)` | nested iterators flattened |
| `peekable()`, `inspect(f)`, `copied()`, `cloned()` | look-ahead; debug; `&T` to `T` |

And slices add `windows(n)` (overlapping), `chunks(n)` (non-overlapping) and
`split(pred)`.

## Consumers

Consumers drive the iterator and produce a result:

| Consumer | Gives |
|---|---|
| `collect()` | a collection: `Vec`, `String`, `HashMap`, `HashSet`, `Result<Vec<_>, _>`, ... |
| `sum()`, `product()`, `count()` | totals |
| `min()`, `max()`, `min_by_key(f)`, `max_by(cmp)` | extremes, as `Option` |
| `find(p)`, `position(p)`, `any(p)`, `all(p)` | searches (short-circuiting) |
| `fold(init, f)`, `reduce(f)` | general accumulation |
| `for_each(f)`, `last()`, `nth(n)` | effects; specific items |

`collect` decides the collection from the type you ask for:
`collect::<Vec<_>>()`, or an annotation (`let lens: HashMap<&str, usize> =
...collect();`). Collecting `(key, value)` pairs gives a map; collecting `char`s or
`&str`s gives a `String`; collecting `Result`s gives `Result<Vec<_>, E>`, stopping
at the first error (chapter 13).

## Laziness

Adapters do nothing until a consumer pulls items through them:

```rust-frag
v.iter().map(|x| x * 2);   // warning: unused `Map` that must be used
```

No doubling happens: `map` only builds a `Map` struct describing the work. That
laziness is why chains are efficient. `(1..=1_000_000).filter(..).map(..).sum()`
never creates an intermediate collection; each number flows through the filter and
the map into the sum, one at a time, and the optimizer fuses the chain into one
loop. It also means infinite iterators are fine as long as something stops them:
`(1..).filter(is_prime).take(10)`.

:::good Use an iterator chain when it states the computation directly.
```rust-avoid
let mut result = Vec::new();
for i in 0..v.len() {
    if v[i] % 2 == 1 {
        result.push(v[i] * v[i]);
    }
}
```
```rust-prefer
let result: Vec<i32> = v.iter().filter(|&&x| x % 2 == 1).map(|&x| x * x).collect();
```
The chain says what's computed without bookkeeping, can't index out of bounds, and
compiles to the same loop. When the logic has several interacting variables or
early exits with different results, a `for` loop is often clearer; choose for the
reader.
:::

## Writing iterators

`Countdown` implements `Iterator` with a `next` method and gets everything else.
Most custom iterators borrow from a collection, which means a lifetime (chapter 19):

```rust-frag
struct Pairs<'a, T> { items: &'a [T], i: usize }

impl<'a, T> Iterator for Pairs<'a, T> {
    type Item = (&'a T, &'a T);
    fn next(&mut self) -> Option<Self::Item> {
        let pair = (self.items.get(self.i)?, self.items.get(self.i + 1)?);
        self.i += 2;
        Some(pair)
    }
}
```

To make your own collection work in `for` loops, implement `IntoIterator` for it
(and for `&Collection`), returning such an iterator.

### Returning iterators

`fn evens(limit: u32) -> impl Iterator<Item = u32>` returns some iterator type
without naming it, which matters because adapter chains have long, unnameable
types (and closures have no names at all). The caller can only use it as an
iterator. That's how you write functions that produce sequences lazily, like a
`words(text)` that yields slices without building a vector.

:::std
Idiomatic Rust uses iterator chains for transformations and searches, `collect`
with type annotations, `impl Iterator` return types for lazy sequences, `iter()`/
`iter_mut()`/`into_iter()` deliberately for ownership, and `for` loops where
explicit control flow is clearer. Clippy suggests many iterator forms
(`needless_range_loop`, `manual_filter_map`, `iter_nth_zero`,
`unnecessary_fold`).
:::

## Summary

- `Iterator` has `type Item` and `fn next(&mut self) -> Option<Item>`; everything else
  is provided.
- `iter()` borrows (`&T`), `iter_mut()` borrows mutably, `into_iter()` consumes (`T`).
- Adapters (`map`, `filter`, `enumerate`, `zip`, `take`, `flatten`, ...) are lazy;
  consumers (`collect`, `sum`, `find`, `fold`, ...) drive them.
- `collect` builds whatever collection the type asks for, including `Result<Vec<_>, _>`.
- Chains compile to plain loops; infinite iterators are fine with a limiting
  adapter.
- Implement `next` for your own iterators; return `impl Iterator<Item = T>`.

## Exercises & Projects

### Drills

- Call `map` without a consumer and read the warning.
- Collect the same chain into a `Vec`, a `HashSet` and a `String`.
- Iterate a vector with `iter`, `iter_mut` and `into_iter`, and try to use it after each.
- Print the first 10 primes with `(2..).filter(..).take(10)`.
- Use `windows(2)` to check whether a vector is sorted.
- Implement `Iterator` for a struct that yields Fibonacci numbers.

### Exercises

Test-first, without index loops.

1. `fn word_lengths(text: &str) -> Vec<(String, usize)>` sorted by length then word.
2. `fn running_total(xs: &[i32]) -> Vec<i32>` with `scan`.
3. `fn group_by_first_letter(words: &[&str]) -> BTreeMap<char, Vec<&str>>` with `fold` or a loop and the entry API.
4. `fn parse_all(lines: &[&str]) -> Result<Vec<i64>, String>` with `map` and `collect` into `Result`, naming the bad line.
5. A `Lines` iterator over a `&str` that yields each line with its number, as `impl Iterator<Item = (usize, &str)>`.

### ⭐ Project: logscope, a log analyzer

- **Time:** 2 sessions.
- **Roadmap:** the "logscope" log analyzer from the C++ ladder and the roadmap's data tools: a program that's almost entirely iterator pipelines.
- **Teaches:** iterator chains over lines, `filter_map` for parsing, grouping with `fold` or the entry API, top-N with sorting, `impl Iterator` functions, laziness on large inputs.
- **MVP:**
  - Reads a log file with lines like `2026-11-29T10:15:02 ERROR db: connection refused`.
  - Reports: counts per level, the 10 most frequent messages per level, events per hour, and the first and last timestamps.
  - Filters: `--level ERROR`, `--since 10:00`, `--grep TEXT`.
  - Malformed lines are counted and skipped, not fatal.
- **Build it step by step:**
  1. `play new rust logscope` with a library, a binary, and a generated sample log (write a small generator, or a script). *Check: builds; the sample log has thousands of lines.*
  2. Write `fn parse_line(line: &str) -> Option<Entry<'_>>` with `Entry` holding borrowed slices (time, level, component, message). *Check: tests for valid lines and several malformed ones.*
  3. Write `fn entries(text: &str) -> impl Iterator<Item = Entry<'_>>` with `lines().filter_map(parse_line)`. *Check: the count matches `wc -l` minus malformed lines.*
  4. Write the reports as chains: counts per level into a `BTreeMap`, top messages with the entry API and a sort, events per hour by slicing the timestamp. *Check: tests against a small fixed log.*
  5. Add the filters as adapters applied before the reports. *Check: `--level ERROR` reports only errors.*
  6. Run on a log of a few hundred megabytes in release mode, reading with `BufReader::lines` (chapter 25) instead of loading the whole file. Each line is now a `String` that's dropped at the end of its loop iteration, so an `Entry<'_>` borrowing from it can't be kept: update the counts inside the loop, and store owned copies (`msg.to_string()`) only as map keys. *Check: memory stays small; time recorded in the README.*
- **Extensions:**
  - Output as JSON (with `serde_json`).
  - Parallelize with the `rayon` crate's `par_lines` and compare.
- **Done when:** every report is tested on a fixed log, malformed lines don't stop processing, there are no index loops, and the README has the timing.
