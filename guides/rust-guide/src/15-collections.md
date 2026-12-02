# Collections

## What to expect from this chapter

The standard library's `std::collections` has the data structures most programs
need, all generic, all owning their elements and freeing them on drop, all
checked by the borrow checker so that you can't hold a reference into one while
it grows. This chapter covers `Vec` in depth, `HashMap` and its **entry API**,
`HashSet`, the ordered `BTreeMap` and `BTreeSet`, `VecDeque` and `BinaryHeap`,
sorting, and how to choose.

## A tour

```rust
use std::cmp::Reverse;
use std::collections::{BTreeMap, BinaryHeap, HashMap, HashSet, VecDeque};
fn main() {
    let mut v = vec![3, 1, 4, 1, 5, 9, 2, 6];
    v.sort();
    v.dedup();
    v.retain(|&x| x != 4);
    println!("{v:?} {} {:?} {:?}", v.len(), v.binary_search(&5), v.iter().max());
    let mut w = Vec::with_capacity(10);
    w.extend_from_slice(&[1, 2]);
    w.insert(0, 0);
    let last = w.pop();
    println!("{w:?} {} {last:?}", w.capacity());
    let text = "the cat saw the other cat";
    let mut counts: HashMap<&str, u32> = HashMap::new();
    for word in text.split_whitespace() { *counts.entry(word).or_insert(0) += 1; }
    let mut pairs: Vec<_> = counts.iter().collect();
    pairs.sort_by(|a, b| b.1.cmp(a.1).then(a.0.cmp(b.0)));
    println!("{pairs:?} {:?} {:?}", counts.get("cat"), counts.get("dog"));
    let mut ages: HashMap<String, u32> = HashMap::new();
    ages.insert("ada".to_string(), 36);
    println!("{:?} {}", ages.get("ada"), ages.contains_key("bob"));
    let sorted: BTreeMap<_, _> = counts.iter().map(|(k, v)| (*k, *v)).collect();
    println!("{sorted:?}");
    let a: HashSet<i32> = [1, 2, 3].into_iter().collect();
    let b: HashSet<i32> = [2, 3, 4].into_iter().collect();
    let mut both: Vec<_> = a.intersection(&b).copied().collect();
    both.sort();
    println!("{both:?}");
    let mut q: VecDeque<i32> = VecDeque::new();
    q.push_back(1); q.push_back(2); q.push_front(0);
    println!("{q:?} {:?}", q.pop_front());
    let mut heap = BinaryHeap::from(vec![3, 9, 1]);
    let mut minheap = BinaryHeap::new();
    for x in [3, 9, 1] { minheap.push(Reverse(x)); }
    println!("{:?} {:?}", heap.pop(), minheap.pop().map(|Reverse(x)| x));
    let mut people = vec![("ada", 36), ("grace", 85), ("alan", 41)];
    people.sort_by_key(|&(_, age)| age);
    println!("{people:?}");
}
```

```
[1, 2, 3, 5, 6, 9] 6 Ok(3) Some(9)
[0, 1] 10 Some(2)
[("cat", 2), ("the", 2), ("other", 1), ("saw", 1)] Some(2) None
Some(36) false
{"cat": 2, "other": 1, "saw": 1, "the": 2}
[2, 3]
[1, 2] Some(0)
Some(9) Some(1)
[("ada", 36), ("alan", 41), ("grace", 85)]
```

## `Vec<T>`

`Vec` is the growable array: contiguous, amortized O(1) `push`, indexable, and the
default choice for a sequence. The methods you'll use most:

| Method | Does |
|---|---|
| `push`, `pop`, `insert(i, x)`, `remove(i)`, `swap_remove(i)` | add and remove (`remove` shifts: O(n); `swap_remove` doesn't preserve order: O(1)) |
| `extend`, `extend_from_slice`, `append`, `truncate`, `clear` | bulk changes |
| `sort`, `sort_unstable`, `sort_by`, `sort_by_key`, `dedup`, `retain` | reorder and filter in place |
| `binary_search`, `contains`, `iter().position(...)` | search |
| `with_capacity`, `reserve`, `capacity`, `shrink_to_fit` | memory |
| `first`, `last`, `get(i)`, `split_at`, `chunks(n)`, `windows(n)` | access and views (as slices) |

Most of those are actually slice methods (chapter 10): a `Vec` dereferences to a
slice, so everything on `&[T]` works on a `Vec`.

The borrow checker enforces the invalidation rule from the C++ and Zig books: you
can't keep a reference into a `Vec` across a `push` (chapter 9's `E0502`). Where
C++ would let you write the bug and ASan might catch it, Rust doesn't compile it.

## `HashMap<K, V>`

```rust-frag
let mut counts: HashMap<&str, u32> = HashMap::new();
for word in text.split_whitespace() {
    *counts.entry(word).or_insert(0) += 1;
}
```

The **entry API** is the idiom for "update, inserting a default if absent", with
one hash lookup: `entry(key)` finds the slot, `or_insert(0)` fills it if empty and
returns `&mut V`, and `*... += 1` increments. Variants: `or_default()`,
`or_insert_with(|| ...)`, `and_modify(|v| ...).or_insert(...)`.

| Method | Does |
|---|---|
| `insert(k, v)` | insert or replace; returns the old value as an `Option` |
| `get(&k)`, `get_mut(&k)` | `Option<&V>` / `Option<&mut V>`; never inserts |
| `contains_key(&k)`, `remove(&k)` | test, remove (returning the value) |
| `entry(k)` | the entry API |
| `iter()`, `keys()`, `values()`, `values_mut()` | iteration, in unspecified order |

Unlike C++'s `operator[]` (chapter 22 of the C++ book), `get` never inserts; and
indexing `map[&key]` panics if the key is missing, so it's only for keys you know
are present.

Lookups accept a borrowed form of the key: a `HashMap<String, u32>` can be
queried with a `&str` (`ages.get("ada")`), with no temporary `String`, through the
`Borrow` trait. That's C++'s transparent comparators, by default.

`HashMap` uses SipHash with random keys, which resists hash-flooding attacks from
untrusted input and is slower than simpler hashes; for trusted, performance-critical
maps, crates such as `rustc-hash` or `ahash` provide faster hashers.

:::good Use the entry API instead of a lookup followed by an insert.
```rust-avoid
if counts.contains_key(word) {
    *counts.get_mut(word).unwrap() += 1;
} else {
    counts.insert(word, 1);
}
```
```rust-prefer
*counts.entry(word).or_insert(0) += 1;
```
One lookup instead of two or three, no `unwrap`, and no window where the code's
assumption about presence can be wrong. Clippy's `map_entry` lint suggests it.
:::

## Ordered maps and sets

`BTreeMap<K, V>` and `BTreeSet<T>` keep keys sorted (keys need `Ord`), iterate
in order, and support range queries (`map.range(a..b)`, `first_key_value`,
`last_key_value`). Use them when order matters or for deterministic output;
`HashMap` is usually faster for pure lookup.

`HashSet<T>` and `BTreeSet<T>` store unique values, with set operations
(`union`, `intersection`, `difference`, `is_subset`) returning iterators.

## Queues and heaps

- **`VecDeque<T>`**: a ring buffer, O(1) push and pop at both ends; the queue for
  breadth-first search and sliding windows.
- **`BinaryHeap<T>`**: a max-heap; `pop` returns the largest. Wrap elements in
  `std::cmp::Reverse` for a min-heap.
- **`LinkedList<T>`** exists and, as in C++, is almost never the right choice.

## Sorting

`sort` is stable, `sort_unstable` is faster and doesn't preserve the order of
equal elements. Both need `Ord`; for anything else, give a comparison or a key:

```rust-frag
people.sort_by_key(|&(_, age)| age);
pairs.sort_by(|a, b| b.1.cmp(a.1).then(a.0.cmp(b.0)));   // count descending, then name
floats.sort_by(f64::total_cmp);                          // floats are only PartialOrd
```

`Ordering::then` chains tie-breakers, `.reverse()` reverses an `Ordering`, and
`std::cmp::Reverse(key)` reverses a key.

## Choosing

| Need | Use |
|---|---|
| a sequence | `Vec<T>` |
| key → value, fast lookup | `HashMap<K, V>` |
| key → value, sorted or range queries | `BTreeMap<K, V>` |
| unique values | `HashSet<T>` / `BTreeSet<T>` |
| FIFO queue, both ends | `VecDeque<T>` |
| largest (or smallest) first | `BinaryHeap<T>` |

:::good Start with `Vec` and `HashMap`; switch with a reason.
```rust-avoid
let mut items = LinkedList::new();     // "insertion is O(1)"
let mut by_id = BTreeMap::new();       // order never used
```
```rust-prefer
let mut items = Vec::new();
let mut by_id = HashMap::new();
```
Contiguous storage and hashing are fastest for most workloads; use ordered or
linked structures when you need what they provide, and measure (chapter 31).
:::

:::std
Idiomatic Rust uses `Vec` and `HashMap` by default, the entry API for updates,
`get` (never indexing) for keys that may be absent, borrowed lookups, `BTreeMap`
for ordered or deterministic output, `with_capacity` when sizes are known, and
`sort_unstable` where stability doesn't matter. Clippy has many collection lints
(`map_entry`, `manual_retain`, `unnecessary_sort_by`).
:::

## Summary

- `Vec<T>`: push/pop/insert/remove/retain/dedup/sort; dereferences to a slice;
  growth can't invalidate references because the borrow checker forbids holding them.
- `HashMap<K, V>`: `insert`, `get` (never inserts), entry API
  (`entry(k).or_insert(v)`), borrowed lookups, unspecified order, DoS-resistant hashing.
- `BTreeMap`/`BTreeSet`: sorted, range queries. `HashSet`: unique values, set operations.
- `VecDeque` for queues, `BinaryHeap` for priority (with `Reverse` for min-heaps).
- `sort` (stable) and `sort_unstable`; `sort_by_key`, `sort_by` with `then`.

## Exercises & Projects

### Drills

- Hold a reference to a `Vec` element across a `push` and read the error.
- Count characters in a string with the entry API.
- Look up a `HashMap<String, _>` with a `&str`.
- Index a `HashMap` with a missing key and read the panic.
- Make a min-heap with `Reverse` and pop everything.
- Sort a vector of structs by two keys with `sort_by` and `then`.

### Exercises

Test-first.

1. `fn unique_in_order(xs: &[i32]) -> Vec<i32>` with a `HashSet`.
2. Group anagrams into a `BTreeMap<String, Vec<String>>` keyed by sorted letters.
3. An LRU cache of capacity N with a `HashMap` and a `VecDeque` of keys.
4. Dijkstra's shortest paths with a `BinaryHeap<Reverse<(u64, usize)>>` on an adjacency list.
5. `fn top_k(xs: &[i64], k: usize) -> Vec<i64>` with a heap of size `k`, compared with sorting.

### ⭐ Project: wordfreq-rs

- **Time:** 2 sessions.
- **Roadmap:** the word-frequency challenge, ported from C; compare speed and code with your C, Zig and C++ versions.
- **Teaches:** `HashMap` with the entry API, keys borrowed from the input text, sorting by several keys, reading a file, release-mode measurements.
- **MVP:**
  - `wordfreq FILE` prints the 20 most frequent words, ties alphabetical; words are runs of letters and apostrophes, case-insensitive.
  - `-n N` and `--min-length L` options.
  - The whole file is read into a `String` (`std::fs::read_to_string`), and counting uses `HashMap<String, u32>` (lower-casing needs owned keys; try `&str` keys for already-lower-case input and compare).
- **Build it step by step:**
  1. `play new rust wordfreq` with a library and binary, and a downloaded book. *Check: builds.*
  2. Test-first `fn words(text: &str) -> impl Iterator<Item = &str>` (copy the signature; chapter 21 explains `impl Iterator`), or return a `Vec<&str>`. *Check: punctuation, apostrophes, empty text.*
  3. Count with the entry API on lower-cased words. *Check: a small text with known counts.*
  4. Sort the counts into a `Vec<(&String, &u32)>` by count descending then word. *Check: ties alphabetical.*
  5. Add the options and output. *Check: matches the shell pipeline `tr -cs "A-Za-z'" '\n' < book.txt | tr A-Z a-z | sort | uniq -c | sort -rn | head -20`, or differences explained.*
  6. Time with `cargo run --release` and try `HashMap::with_capacity` and a faster hasher crate. *Check: a timing table in the README.*
- **Extensions:**
  - Bigrams.
  - Compare with `BTreeMap`.
- **Done when:** counts match the shell pipeline, timings are recorded, and the README compares all your language versions.
