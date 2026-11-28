# Collections: `Vec`, `String`, `HashMap`, and Friends

These are the data structures from your C data-structures lab, already built,
tested, and tuned. The ownership rules you've learned decide how you put
things in and get things out.

## `Vec<T>`

```rust
fn main() {
    let mut v: Vec<i32> = Vec::new();
    v.push(3);
    v.extend([1, 4, 1, 5]);
    let w = vec![0; 10];                     // ten zeros
    println!("{v:?} len={} cap={} {}", v.len(), v.capacity(), w.len());

    let third = v[2];                        // panics if out of bounds
    let maybe = v.get(99);                   // Option<&i32>: None, no panic
    println!("{third} {maybe:?}");

    v.sort();
    v.dedup();                               // remove consecutive duplicates
    v.retain(|&x| x != 4);                   // keep elements matching a predicate
    v.insert(0, 9);
    let last = v.pop();                      // Option<i32>
    println!("{v:?} popped {last:?}");

    for x in &v { print!("{x} "); }          // borrow each
    for x in &mut v { *x *= 10; }            // mutably borrow each
    for x in v { print!("{x} "); }           // consume the vector (moves each out)
    println!();
    // v is gone now: it was moved into the loop
}
```

Notice the three `for` forms, because they're the ownership rules again:
`&v` lends the elements, `&mut v` lends them mutably, and `v` gives them
away.

:::watch
Indexing gives you a *reference* to the element, and you can't move a
non-`Copy` value out of a vector by indexing: `let s = names[0];` is an
error (E0507). That would leave a hole in the vector. Your options: borrow
it (`&names[0]`), clone it, `remove(i)`/`swap_remove(i)` it, or
`std::mem::take(&mut names[0])` (which leaves a default value behind).
:::

## `String`, a bit more

```rust
fn main() {
    let mut s = String::with_capacity(32);
    s.push_str("hello");
    s += ", ";
    s += &String::from("world");    // += takes a &str
    let t = format!("{s}! x{}", 3);
    println!("{t}");

    for word in t.split_whitespace() { print!("[{word}] "); }
    println!();
    println!("{}", t.replace("l", "L"));
    println!("{:?}", t.split_once(", "));
    println!("{} {}", t.to_uppercase(), t.chars().filter(|c| c.is_alphabetic()).count());
}
```

## `HashMap<K, V>`

```rust
use std::collections::HashMap;

fn main() {
    let text = "the quick brown fox jumps over the lazy dog the end";
    let mut counts: HashMap<&str, usize> = HashMap::new();
    for word in text.split_whitespace() {
        *counts.entry(word).or_insert(0) += 1;     // the entry API
    }

    let mut sorted: Vec<(&str, usize)> = counts.into_iter().collect();
    sorted.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    for (w, c) in sorted.iter().take(3) {
        println!("{w:>6} {c}");
    }

    let mut ages = HashMap::from([("ada", 36), ("alan", 41)]);
    ages.insert("grace", 85);
    if let Some(age) = ages.get("ada") { println!("ada {age}"); }
    if let Some(age) = ages.get_mut("alan") { *age += 1; }
    ages.remove("grace");
    println!("{} entries, contains linus: {}", ages.len(), ages.contains_key("linus"));
}
```

The **entry API** is the idiom: `map.entry(key)` gives you a handle to the
slot, which may be occupied or empty, and `.or_insert(v)` /
`.or_insert_with(f)` / `.or_default()` returns `&mut V`. That's one hash
lookup instead of a `get` followed by an `insert`.

Ownership in maps: `insert` **moves** the key and value into the map. Here
the keys are `&str` borrowed from `text`, so the map can't outlive `text`. If
it had to, you'd use `String` keys and the map would own copies.

:::tip
`HashMap` iteration order is random, and it deliberately changes between
runs: Rust uses a randomly seeded SipHash to resist hash-flooding attacks.
Need order? Use `BTreeMap`. Need speed with trusted keys? Third-party hashers
(FxHash, ahash) are much faster, and the project catalog mentions them.
:::

## The rest of `std::collections`

| Type | What | Use when |
|---|---|---|
| `Vec<T>` | growable array | **default** |
| `VecDeque<T>` | ring buffer | queue/deque, BFS |
| `HashMap<K,V>` / `HashSet<T>` | hash table | fast lookup, membership |
| `BTreeMap<K,V>` / `BTreeSet<T>` | B-tree, sorted | ordered iteration, range queries (`range(a..b)`) |
| `BinaryHeap<T>` | max-heap | priority queues, Dijkstra, top-k (use `std::cmp::Reverse` for a min-heap) |
| `LinkedList<T>` | doubly linked list | almost never |

Keys for `HashMap` need `Eq + Hash`, keys for `BTreeMap` need `Ord`. Add
`#[derive(PartialEq, Eq, Hash)]` or `#[derive(PartialOrd, Ord, …)]` to your
own types to make them usable as keys.

## Exercises & Projects

### Drills

- Try `let s = names[0];` on a `Vec<String>` and read E0507. Fix it four ways.
- Iterate a `Vec` with `for x in v` and use `v` afterwards. Read the error.
- Count characters in a string with `HashMap<char, usize>` and the entry API, then print sorted by count.
- Use `BTreeMap::range` to print all keys between "b" and "d".
- Make a min-heap with `BinaryHeap<Reverse<i32>>` and pop five values.

### Exercises

1. Word frequency (like Beej chapter 5's): top 20 words of a book, case-folded, punctuation stripped; time it in release mode.
2. Group anagrams from a word list: `HashMap<String, Vec<String>>` keyed by sorted letters; print the 10 largest groups.
3. BFS shortest path on a grid maze read from a file using `VecDeque`; print the path drawn on the maze.
4. An inventory system: `HashMap<String, Item>`, with commands to add, remove, list sorted by price (`BTreeMap` index), and search by prefix.
5. Implement LRU eviction with a `HashMap<K, usize>` into a `Vec` of nodes using index-based prev/next links (the Rust way to do linked structures without fighting ownership).

### ⭐ Project: markov — a text generator

- **Time:** a few days.
- **Roadmap:** fun track, Stage 2; a small, delightful program that exercises maps and ownership decisions (owned vs borrowed keys).
- **Teaches:** `HashMap<Vec<&str>, Vec<&str>>`-style tables, the entry API, borrowing from an input buffer, randomness.
- **MVP:**
  - Read a corpus (a few Gutenberg books), build an order-N word chain (`N` from the command line, default 2): map from N-word prefix to a list of next words.
  - Generate M sentences starting from a capitalized prefix, ending at `.`/`!`/`?`.
  - Keys borrow from the corpus string (`&str`). Explain in the README why that works and what it would take to save the model.
- **Extensions:**
  - Character-level chains (generate fake words, or band names).
  - Save/load the model in your own binary format; then the keys must be owned `String`s. Measure the memory difference.
  - Weighted choice with counts instead of duplicate entries.
- **Done when:** produces readable nonsense at N=2, near-quotes at N=4; deterministic with `--seed`; README with sample output and memory numbers.
