# Smart Pointers: `Box`, `Rc`, `RefCell`, and Friends

The single-owner rule covers most programs. This chapter covers the cases
where it doesn't fit directly: data that needs to live on the heap,
recursive types, data with several owners, and data you need to change
through a shared reference. Each of these has a standard tool, and each tool
has a cost that you can see in the code.

## `Box<T>`: heap allocation with one owner

```rust
#[derive(Debug)]
enum List {
    Cons(i32, Box<List>),
    Nil,
}
use List::{Cons, Nil};

fn sum(l: &List) -> i32 {
    match l {
        Cons(v, rest) => v + sum(rest),
        Nil => 0,
    }
}

fn main() {
    let big = Box::new([0u8; 1_000_000]);    // a big value on the heap, not the stack
    let list = Cons(1, Box::new(Cons(2, Box::new(Cons(3, Box::new(Nil))))));
    println!("{} {}", big.len(), sum(&list));
}                                            // both freed here
```

A `Box<T>` is a pointer to a heap `T`, freed when the box is dropped. It's
`malloc` + `free` with ownership attached, and it's the same thing as C++'s
`unique_ptr`. You need it for **recursive types** (an enum can't contain
itself directly, because its size would be infinite, but it can contain a
pointer to itself), for large values you don't want on the stack, and for
trait objects (`Box<dyn Trait>`).

## Binary tree, the idiomatic way

```rust
#[derive(Debug)]
struct Node<K: Ord, V> {
    key: K,
    val: V,
    left: Option<Box<Node<K, V>>>,
    right: Option<Box<Node<K, V>>>,
}

#[derive(Debug, Default)]
struct TreeMap<K: Ord, V> { root: Option<Box<Node<K, V>>>, len: usize }

impl<K: Ord, V> TreeMap<K, V> {
    fn insert(&mut self, key: K, val: V) {
        let mut slot = &mut self.root;
        while let Some(node) = slot {
            slot = match key.cmp(&node.key) {
                std::cmp::Ordering::Less => &mut node.left,
                std::cmp::Ordering::Greater => &mut node.right,
                std::cmp::Ordering::Equal => { node.val = val; return; }
            };
        }
        *slot = Some(Box::new(Node { key, val, left: None, right: None }));
        self.len += 1;
    }
    fn get(&self, key: &K) -> Option<&V> {
        let mut cur = self.root.as_deref();
        while let Some(n) = cur {
            cur = match key.cmp(&n.key) {
                std::cmp::Ordering::Less => n.left.as_deref(),
                std::cmp::Ordering::Greater => n.right.as_deref(),
                std::cmp::Ordering::Equal => return Some(&n.val),
            };
        }
        None
    }
}

fn main() {
    let mut t = TreeMap::default();
    for (k, v) in [(5, "five"), (2, "two"), (8, "eight"), (2, "TWO")] { t.insert(k, v); }
    println!("{:?} {:?} len={}", t.get(&2), t.get(&7), t.len);
}
```

`Option<Box<Node>>` is the Rust spelling of a nullable owning pointer. It's
the same size as a raw pointer. The `insert` loop walks a `&mut` "slot"
pointer down the tree, which is the Rust version of the C
pointer-to-pointer trick (`struct node **slot`).

## `Rc<T>`: shared ownership

When several parts of a program co-own something, with no single obvious
owner, use reference counting:

```rust
use std::rc::Rc;

#[derive(Debug)]
struct Texture { name: String }

fn main() {
    let tex = Rc::new(Texture { name: "grass.png".into() });
    let sprite_a = Rc::clone(&tex);          // count 2: cheap, no deep copy
    let sprite_b = Rc::clone(&tex);          // count 3
    println!("{} owners of {}", Rc::strong_count(&tex), sprite_a.name);
    drop(sprite_a);
    drop(sprite_b);
    println!("{} owner left", Rc::strong_count(&tex));
}
```

`Rc` gives **shared, read-only** access. `Rc::clone` bumps a counter, and the
value is freed when the count hits zero. `Rc` is single-threaded (its counter
isn't atomic). For threads, use `Arc` (chapter 17). The same leak rule as
C++ `shared_ptr` applies: **cycles never free**. Back-pointers use `Weak`.

## `RefCell<T>`: borrow checking at runtime

Sometimes you need to mutate something reached through a shared reference,
like a cache inside an object, or a node in an `Rc` graph. `RefCell` moves
the borrow rules from compile time to run time:

```rust
use std::cell::RefCell;
use std::rc::{Rc, Weak};

#[derive(Debug)]
struct Dir {
    name: String,
    parent: RefCell<Weak<Dir>>,
    children: RefCell<Vec<Rc<Dir>>>,
}

fn mkdir(parent: &Rc<Dir>, name: &str) -> Rc<Dir> {
    let d = Rc::new(Dir {
        name: name.into(),
        parent: RefCell::new(Rc::downgrade(parent)),
        children: RefCell::new(vec![]),
    });
    parent.children.borrow_mut().push(Rc::clone(&d));
    d
}

fn path(d: &Rc<Dir>) -> String {
    match d.parent.borrow().upgrade() {
        Some(p) => format!("{}/{}", path(&p), d.name),
        None => d.name.clone(),
    }
}

fn main() {
    let root = Rc::new(Dir { name: "".into(), parent: RefCell::new(Weak::new()),
                             children: RefCell::new(vec![]) });
    let home = mkdir(&root, "home");
    let me = mkdir(&home, "me");
    mkdir(&me, "projects");
    println!("{}", path(&me));
    println!("home has {} child(ren)", home.children.borrow().len());
}
```

`.borrow()` and `.borrow_mut()` return guard objects that count active
borrows. Violate aliasing-XOR-mutation at runtime (a `borrow_mut` while a
`borrow` is alive) and the program **panics** instead of corrupting memory.
The `Rc<RefCell<T>>` combination ("shared mutable") is common in GUI and
graph code, but if you reach for it everywhere you're writing C++ in Rust.
Prefer a clearer ownership design first.

## The pattern that's often better: arenas with indices

For graphs, trees with parent links, and anything cyclic, the idiomatic
alternative is to store all nodes in a `Vec` and refer to them by **index**:

```rust-frag
struct Graph { nodes: Vec<NodeData>, edges: Vec<Vec<usize>> }   // edges[i] = neighbors of node i
```

There are no reference counts and no runtime borrow panics, the memory is
contiguous and cache-friendly, and serializing it is trivial. Game engines
(ECS), compilers (AST arenas) and the Linux kernel's ID tables all use this
pattern, in every language. A stale index is a logic bug, not memory
corruption, and "generational indices" catch even that.

## `Cell`, `OnceCell`, `Cow`

- `Cell<T>`: interior mutability for `Copy` types, with no borrow tracking
  (get/set whole values). Good for counters inside `&self` methods.
- `OnceCell<T>` / `LazyLock<T>`: initialize once, read forever. That's Rust's
  safe lazy global.
- `Cow<'a, T>`: "clone on write": borrowed until you need to modify it, then
  owned. You used it in the JSON parser.

## Exercises & Projects

### Drills

- Define `enum List { Cons(i32, List), Nil }` without `Box` and read E0072 (recursive type has infinite size).
- Create an `Rc` cycle between two nodes with `Drop` impls that print. Observe that nothing prints. Fix it with `Weak`.
- Call `borrow_mut()` twice on one `RefCell` in the same scope. Read the runtime panic.
- Print `size_of::<Box<u8>>()`, `size_of::<Option<Box<u8>>>()`, `size_of::<Rc<u8>>()`.
- Use `Cell<u32>` to count calls to a `&self` method.

### Exercises

1. Add `remove` to the `TreeMap` above, including the two-children case. This is a classic fight with the borrow checker. Win it with `Option::take` and a helper that detaches the minimum node.
2. A singly linked stack with `Option<Box<Node>>`: `push`, `pop`, `peek`, `peek_mut`, `reverse`, `iter()` and `into_iter()` (read "Learning Rust With Entirely Too Many Linked Lists" *after* trying).
3. An undo/redo text buffer with two `Vec<Edit>` stacks (no smart pointers needed: notice that).
4. A graph as an index arena with BFS, DFS, cycle detection and topological sort.
5. Implement a memoizing struct with `RefCell<HashMap<u64, u64>>` and a `&self` method `fib(n)`.

### ⭐ Project: vfs — an in-memory filesystem shell

- **Time:** 1–2 weeks.
- **Roadmap:** Stage 2→3 systems toy (roadmap interest map: "filesystem"); exactly the ownership puzzle that teaches when to use `Rc`/`Weak` and when to switch to an arena.
- **Teaches:** trees with parent links, shared vs owned data, designing for the borrow checker.
- **MVP:**
  - A REPL with `mkdir -p`, `cd` (including `..` and absolute paths), `ls [-l]`, `touch`, `write FILE text`, `cat`, `rm [-r]`, `mv`, `tree`, `pwd`, `du`.
  - **Build it twice:** v1 with `Rc<RefCell<Node>>` and `Weak` parents; v2 with an index arena (`Vec<Node>` + free list). Same command tests for both.
  - Errors (`no such file`, `not a directory`, `directory not empty`) as an enum, never a panic.
- **Extensions:**
  - Hard links (several directory entries → one inode: now *that's* shared ownership) and symlinks with loop detection.
  - Save/load the whole filesystem to one file in your own format.
  - Mount it for real with FUSE (the `fuser` crate) and use it with `ls` and `vim`.
- **Done when:** both versions pass the same scripted test suite; README compares the two designs (code size, number of borrow fights, performance on 100k files) and says which you'd ship.
