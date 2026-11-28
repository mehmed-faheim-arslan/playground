# Generics and Trait Bounds

C has three ways to write a container that works for many types: copy-paste,
`void *` with an element size, or macros. Rust generics are the clean
version. They're type-checked like Java's, but compiled like C++ templates:
one specialized copy per concrete type ("monomorphization"), so there's no
runtime cost.

## Generic functions

```rust
fn largest<T: PartialOrd + Copy>(xs: &[T]) -> Option<T> {
    let mut it = xs.iter();
    let mut best = *it.next()?;
    for &x in it {
        if x > best { best = x; }
    }
    Some(best)
}

fn main() {
    println!("{:?} {:?} {:?}", largest(&[3, 9, 2]), largest(&[1.5, -2.0]), largest::<char>(&[]));
}
```

`<T: PartialOrd + Copy>` declares a type parameter **with bounds**. The
function body may only use what the bounds promise, here comparison and
copying. That's the difference from C++ templates: Rust checks the generic
function *once*, against its bounds, not again per instantiation. So when
something's wrong you get a one-line error at the call site ("the trait bound
`Foo: PartialOrd` is not satisfied"), never a page of template internals.

For longer bounds, use a `where` clause:

```rust-frag
fn summarize<T, U>(items: &[T], key: impl Fn(&T) -> U) -> Vec<U>
where
    T: std::fmt::Debug,
    U: Ord + Clone,
{ /* ... */ todo!() }
```

## Generic structs and impls

```rust
#[derive(Debug)]
struct Stack<T> {
    items: Vec<T>,
}

impl<T> Stack<T> {
    fn new() -> Self { Self { items: Vec::new() } }
    fn push(&mut self, x: T) { self.items.push(x); }
    fn pop(&mut self) -> Option<T> { self.items.pop() }
    fn peek(&self) -> Option<&T> { self.items.last() }
    fn len(&self) -> usize { self.items.len() }
    fn is_empty(&self) -> bool { self.items.is_empty() }
}

impl<T: std::fmt::Display> Stack<T> {         // only for printable T
    fn show(&self) -> String {
        self.items.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(" | ")
    }
}

fn main() {
    let mut s = Stack::new();
    s.push(1); s.push(2); s.push(3);
    println!("{} top={:?} len={}", s.show(), s.peek(), s.len());
    let mut names: Stack<String> = Stack::new();
    names.push("ada".into());
    println!("{:?} {}", names.pop(), names.is_empty());
}
```

The second `impl` block has an extra bound, so `show()` only exists when `T`
is `Display`. Calling `show()` on a `Stack<Vec<u8>>` is a compile error, and
everything else still works.

## Const generics

Like C++'s `template <size_t N>`, types can be parameterized by values:

```rust
#[derive(Debug)]
struct Ring<T: Copy + Default, const N: usize> {
    buf: [T; N],
    head: usize,
    len: usize,
}

impl<T: Copy + Default, const N: usize> Ring<T, N> {
    fn new() -> Self { Self { buf: [T::default(); N], head: 0, len: 0 } }
    fn push(&mut self, x: T) -> bool {
        if self.len == N { return false; }
        self.buf[(self.head + self.len) % N] = x;
        self.len += 1;
        true
    }
    fn pop(&mut self) -> Option<T> {
        if self.len == 0 { return None; }
        let x = self.buf[self.head];
        self.head = (self.head + 1) % N;
        self.len -= 1;
        Some(x)
    }
}

fn main() {
    let mut r: Ring<u8, 4> = Ring::new();
    for i in 0..6 { r.push(i); }
    while let Some(x) = r.pop() { print!("{x} "); }
    println!();
}
```

No heap, fixed capacity in the type: exactly what you want in embedded code
(and for the CHIP-8 stack).

## Traits with generic methods vs associated types

`Iterator` has `type Item;`, an associated type, because each iterator
yields *one* kind of item. `From<T>` is generic over `T`, because one type
can be converted from *many* types. Rule: if there's exactly one right answer
per implementing type, use an associated type. If there could be many, use a
generic parameter.

## The cost of monomorphization

Each `Stack<i32>`, `Stack<String>` and `Stack<Token>` is compiled separately.
That's fast at runtime, but adds compile time and binary size. If a big
generic function has a lot of code that doesn't depend on `T`, a common trick
is to move that code into a non-generic inner function. You can also look
at what was generated: `cargo build --release` then
`nm -C target/release/app | grep Stack`.

## Exercises & Projects

### Drills

- Call `largest` with a struct that doesn't implement `PartialOrd`. Read the error and compare it with C++'s.
- Remove `Copy` from `largest`'s bounds and fix the body to return `Option<&T>` instead.
- Call `show()` on a `Stack<Vec<u8>>`.
- Make a `Ring<String, 4>`. Why doesn't it compile? Which bound fails? How would you change the design to allow it? (Hint: `Option<T>` slots, or `std::array::from_fn`.)
- Write `fn pair<T: Clone>(x: &T) -> (T, T)`.

### Exercises

1. `struct Matrix<T, const R: usize, const C: usize>` with `mul` whose signature makes dimension mismatches a compile error.
2. A generic binary search `fn bsearch<T: Ord>(xs: &[T], target: &T) -> Result<usize, usize>` that matches `slice::binary_search` on random tests.
3. A generic `struct Counter<K: Hash + Eq>` wrapping `HashMap<K, usize>` with `add`, `most_common(n)`. Use it for words (`&str`), characters, and pairs.
4. A generic `fn memoize<A: Hash + Eq + Clone, R: Clone>(f: impl Fn(A) -> R) -> impl FnMut(A) -> R`. (Closures are next chapter. Come back to this.)
5. A min-heap `struct MinHeap<T: Ord>` from scratch on a `Vec<T>` with sift-up/sift-down; test against `BinaryHeap<Reverse<T>>`.

### ⭐ Project: pathfind — generic graph search with A*

- **Time:** 1 week.
- **Roadmap:** Stage 2→3 algorithms; the generic search code works unchanged on mazes, puzzles (8-puzzle), and game maps, which is a nice demonstration of what generics buy you.
- **Teaches:** traits as abstractions over problems, generic functions with bounds, `BinaryHeap` with `Reverse`, `HashMap` with generic keys.
- **MVP:**
  - `trait SearchProblem { type State: Clone + Eq + Hash; fn start(&self) -> Self::State; fn is_goal(&self, s: &Self::State) -> bool; fn neighbors(&self, s: &Self::State) -> Vec<(Self::State, u32)>; fn heuristic(&self, s: &Self::State) -> u32; }`.
  - `fn astar<P: SearchProblem>(p: &P) -> Option<(Vec<P::State>, u32)>`, plus BFS and Dijkstra variants sharing the same trait.
  - Two problems: a grid maze loaded from a text file (with path drawn back onto it), and the 8-puzzle.
- **Extensions:**
  - A terminal animation of the frontier expanding.
  - A third problem: word ladder (`cold → warm`) over a dictionary.
  - Count expanded nodes for BFS vs Dijkstra vs A* with different heuristics; table in the README.
- **Done when:** all algorithms agree on optimal costs on generated test mazes; README explains the trait design and has the comparison table.
