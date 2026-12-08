# Smart Pointers and Interior Mutability

## What to expect from this chapter

Most Rust values live on the stack or inside collections, owned by exactly one
variable. Three situations need more: a type that contains itself (a tree, a
linked list), a value with several owners (a shared configuration, a graph node
with several parents), and a value that must be mutated through a shared
reference (a cache, a counter in a callback). The standard library's **smart
pointers** handle each: `Box<T>` for heap allocation, `Rc<T>` for shared
ownership, `Weak<T>` to break cycles, and `Cell<T>`/`RefCell<T>` for **interior
mutability**, which moves the borrow check from compile time to runtime.

## The whole picture

```rust
use std::cell::{Cell, RefCell};
use std::rc::{Rc, Weak};
#[derive(Debug)]
enum Expr { Num(i64), Add(Box<Expr>, Box<Expr>), Neg(Box<Expr>) }
fn eval(e: &Expr) -> i64 { match e { Expr::Num(n) => *n, Expr::Add(a, b) => eval(a) + eval(b), Expr::Neg(x) => -eval(x) } }
#[derive(Debug)]
struct Node { name: String, parent: RefCell<Weak<Node>>, children: RefCell<Vec<Rc<Node>>> }
fn main() {
    let e = Expr::Add(Box::new(Expr::Num(2)), Box::new(Expr::Neg(Box::new(Expr::Num(5)))));
    println!("{}", eval(&e));
    let shared = Rc::new(String::from("config"));
    let a = Rc::clone(&shared);
    let b = shared.clone();
    println!("{} {}", Rc::strong_count(&shared), a.len() + b.len());
    let log = Rc::new(RefCell::new(Vec::<String>::new()));
    let writer = Rc::clone(&log);
    writer.borrow_mut().push("first".into());
    log.borrow_mut().push("second".into());
    println!("{:?} {}", log.borrow(), Rc::strong_count(&log));
    let hits = Cell::new(0);
    let bump = || hits.set(hits.get() + 1);
    bump(); bump();
    println!("{}", hits.get());
    let root = Rc::new(Node { name: "root".into(), parent: RefCell::new(Weak::new()), children: RefCell::new(vec![]) });
    let leaf = Rc::new(Node { name: "leaf".into(), parent: RefCell::new(Weak::new()), children: RefCell::new(vec![]) });
    *leaf.parent.borrow_mut() = Rc::downgrade(&root);
    root.children.borrow_mut().push(Rc::clone(&leaf));
    println!("{:?} {} {}", leaf.parent.borrow().upgrade().map(|p| p.name.clone()), Rc::strong_count(&leaf), Rc::weak_count(&root));
    println!("{} {}", std::mem::size_of::<Box<i64>>(), std::mem::size_of::<Rc<i64>>());
    let cell = RefCell::new(1);
    let r1 = cell.borrow_mut();
    let r2 = cell.borrow_mut();
    println!("{r1} {r2}");
}
```

```
-3
3 12
["first", "second"] 2
2
Some("root") 2 1
8 8

thread 'main' (2652384) panicked at src/main.rs:32:19:
RefCell already borrowed
```

## `Box<T>`: one owner, on the heap

`Box::new(x)` moves `x` to the heap and returns an owning pointer: when the box
is dropped, the value is dropped and the memory freed. It's `std::unique_ptr`,
and `sizeof` is one pointer. Its main uses:

- **Recursive types.** An enum can't contain itself directly:

  ```
  error[E0072]: recursive type `List` has infinite size
  ```

  but it can contain a `Box` of itself, which has a fixed size: `Expr::Add(Box<Expr>,
  Box<Expr>)` is a syntax tree, and `Option<Box<Node>>` is a linked list
  (chapter 8's stack).
- **Trait objects.** `Box<dyn Trait>` owns a value whose type is known only at
  runtime (chapter 18).
- **Large values** you want to move without copying many bytes.

`Box<T>` dereferences to `T` (the `Deref` trait), so `eval(a)` works on a
`&Box<Expr>` as on an `&Expr`.

## `Rc<T>`: shared ownership

`Rc::new(x)` puts `x` on the heap with a **reference count**. `Rc::clone(&rc)`
makes another owning pointer and increments the count (cheaply: it doesn't clone
the value); dropping one decrements it; the value is dropped when the count
reaches zero. It's `std::shared_ptr` without atomic operations, so it's cheaper,
and the compiler stops you from sharing it between threads:

```
error[E0277]: `Rc<i32>` cannot be sent between threads safely
```

(chapter 24's `Arc<T>` is the thread-safe version). An `Rc<T>` only gives
shared (`&T`) access to its value: several owners mustn't be able to mutate it
independently, which is chapter 9's rule 1 again. For mutation, combine it with
interior mutability.

Write `Rc::clone(&x)` rather than `x.clone()` to make it visible that you're
copying a pointer, not the value.

## Interior mutability: `Cell` and `RefCell`

Sometimes you need to mutate something reachable only through a shared reference:
a value shared through `Rc`, a counter captured by an `Fn` closure, a cache inside a
method that takes `&self`. Rust allows it through types that enforce the rules
**at runtime** instead:

- **`Cell<T>`** for `Copy` values: `get()` copies the value out and `set(v)` replaces
  it. No references to the inside are ever handed out, so nothing can go stale. It's
  zero-cost.
- **`RefCell<T>`** for anything: `borrow()` returns a guard acting as `&T`,
  `borrow_mut()` a guard acting as `&mut T`. The `RefCell` counts active borrows and
  **panics** if the rules are broken: a `borrow_mut()` while any other borrow is
  active panics with `RefCell already borrowed`. `try_borrow_mut()` returns a `Result`
  instead.

`Rc<RefCell<T>>` is the standard combination for shared, mutable data within one
thread: the `log` in the program is appended to through two owners.

:::watch
`RefCell` doesn't make borrowing rules optional; it makes violations panics instead
of compile errors. Keep `borrow_mut()` guards short-lived (don't hold one across a
call that might borrow the same cell), and prefer designs where ownership is clear
enough not to need `RefCell` at all.
:::

## Cycles and `Weak<T>`

Reference counting can't free cycles: two `Rc`s pointing at each other keep each
other alive forever, a memory leak (safe Rust allows leaks; it's not undefined
behavior). Break cycles with **`Weak<T>`**, a non-owning reference to an
`Rc`-managed value: `Rc::downgrade(&rc)` creates one, and `weak.upgrade()` returns
`Some(Rc)` if the value still exists, `None` otherwise. In the tree above, parents own their children through `Rc`, and each child's
`parent` is a `Weak`, so there's no cycle of strong references; `strong_count` and
`weak_count` show the counts.

## Choosing

| Need | Use |
|---|---|
| single ownership on the heap, recursive types, trait objects | `Box<T>` |
| several owners, one thread | `Rc<T>` |
| several owners, several threads | `Arc<T>` (chapter 24) |
| mutate through `&`: `Copy` value | `Cell<T>` |
| mutate through `&`: any value, one thread | `RefCell<T>` |
| mutate shared data across threads | `Mutex<T>`, `RwLock<T>`, atomics (chapter 24) |
| back-references, caches that mustn't keep things alive | `Weak<T>` |

:::good Prefer plain ownership; reach for `Rc<RefCell<T>>` last.
```rust-avoid
struct Graph { nodes: Vec<Rc<RefCell<Node>>> }   // runtime borrow panics, cycles to manage
struct Node { edges: Vec<Rc<RefCell<Node>>> }
```
```rust-prefer
struct Graph { nodes: Vec<Node> }                // the graph owns every node
struct Node { edges: Vec<usize> }                // edges are indexes into nodes
```
`Rc<RefCell<T>>` everywhere recreates a garbage-collected object graph with runtime
checks and leaks. For graphs, trees with back-links and entity systems, an arena
(`Vec`) with indexes is simpler, faster and checked at compile time; that's how the
Zig book's chapter 22 and much of the Rust ecosystem (petgraph, ECS libraries) do it.
:::

:::std
Idiomatic Rust uses `Box` for recursive types and trait objects, `Rc`/`Arc` for
genuinely shared ownership, `Weak` for back-references, `Cell`/`RefCell` sparingly
(caches, callbacks, test doubles), and arenas with indexes for graphs. Clippy's
`rc_buffer` and `redundant_allocation` lints flag some misuses.
:::

## Summary

- `Box<T>`: single owner on the heap; enables recursive types (`E0072` without it)
  and trait objects.
- `Rc<T>`: shared ownership with a reference count, single-threaded (`E0277` across
  threads); gives only `&T`.
- `Cell<T>` (get/set for `Copy` types) and `RefCell<T>` (runtime-checked
  `borrow`/`borrow_mut`, panicking on conflict) allow mutation through `&`.
- `Rc<RefCell<T>>` is shared mutable state in one thread.
- Cycles leak; `Weak<T>` (`downgrade`/`upgrade`) breaks them.
- Prefer ownership and arenas with indexes over webs of `Rc<RefCell<T>>`.

## Exercises & Projects

### Drills

- Define a recursive enum without `Box` and read the error.
- Clone an `Rc` three times and print `strong_count` as clones are dropped.
- Hold `borrow()` and call `borrow_mut()` on the same `RefCell`.
- Use `try_borrow_mut()` and handle the error.
- Make two `Rc`s point at each other and print their counts at the end of `main`.
- Send an `Rc` to a thread and read the error.

### Exercises

1. An expression tree with `Box` and `eval`, `to_string` and constant folding.
2. A shared counter: several closures holding `Rc<Cell<u32>>` that each increment it.
3. A tree with `Rc` children and `Weak` parent links, and a function computing a node's path from the root.
4. A memoizing struct with a `RefCell<HashMap<u64, u64>>` cache behind a `&self` method.
5. Rewrite exercise 3 as an arena: `Vec<Node>` with `parent: Option<usize>` and `children: Vec<usize>`, and compare.

### ⭐ Project: treemap-rs, a binary search tree map

- **Time:** 2 sessions.
- **Roadmap:** #5, the data-structures lab's BST, with ownership in `Option<Box<Node>>`; compare with the C++ book's `treemap`.
- **Teaches:** recursive ownership with `Box`, `Option` manipulation (`take`, `as_ref`, `as_mut`), removal with ownership transfer, iterative drop, testing against `BTreeMap`.
- **MVP:**
  - `TreeMap<K: Ord, V>` with `Option<Box<Node<K, V>>>` children.
  - `insert` (returning the old value), `get`, `get_mut`, `contains_key`, `remove`, `len`, `height`, and in-order iteration.
  - Random tests comparing every operation with `std::collections::BTreeMap`.
- **Build it step by step:**
  1. `play new rust treemap` and add `src/lib.rs`. *Check: tests run.*
  2. Write `insert` iteratively with a cursor `let mut cur = &mut self.root;` and `while let Some(node) = cur { cur = if key < node.key { &mut node.left } else { ... } }`. *Check: inserting 1000 keys gives `len() == 1000`.*
  3. Write `get` and `get_mut`. *Check: every inserted key is found; missing keys give `None`.*
  4. Write in-order iteration with an explicit stack of `&Node`s (`struct Iter<'a, K, V> { stack: Vec<&'a Node<K, V>> }`). *Check: keys come out sorted.*
  5. Write `remove` handling zero, one and two children (take the minimum of the right subtree with a helper that returns the detached node). *Check: random insert/remove sequences match `BTreeMap` after every step.*
  6. Implement an iterative `Drop` (as in chapter 8) so a degenerate tree of 100 000 nodes doesn't overflow the stack. *Check: the degenerate test passes.*
- **Extensions:**
  - Balance it (AVL or a treap) and compare heights.
  - `Entry` API like `BTreeMap`'s.
  - An arena-based version with indexes, and a comparison.
- **Done when:** random tests match `BTreeMap`, degenerate trees don't crash, and the README explains each `take()` and `as_mut()` in the code.
