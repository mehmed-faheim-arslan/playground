# Closures

## What to expect from this chapter

A **closure** is an anonymous function that can capture variables from where it's
defined: `|x| x > threshold`. Closures are how Rust passes behavior around:
comparison functions for sorting, predicates for `filter`, callbacks, thread
bodies, lazy defaults. They're C++'s lambdas, with one difference that matters a
great deal: the borrow checker tracks what each closure captures and how, so a
closure can't outlive what it borrows or mutate something someone else is
reading. This chapter covers capture modes, the three closure traits `Fn`,
`FnMut` and `FnOnce`, `move` closures, and passing, returning and storing
closures.

## The whole picture

```rust
fn apply<F: Fn(i32) -> i32>(f: F, x: i32) -> i32 { f(x) }
fn call_twice<F: FnMut()>(mut f: F) { f(); f(); }
fn consume<F: FnOnce() -> String>(f: F) -> String { f() }
fn make_adder(n: i32) -> impl Fn(i32) -> i32 { move |x| x + n }
fn make_op(name: &str) -> Box<dyn Fn(i32, i32) -> i32> {
    match name { "add" => Box::new(|a, b| a + b), "mul" => Box::new(|a, b| a * b), _ => Box::new(|_, _| 0) }
}
struct Button { label: String, on_click: Box<dyn Fn(&str)> }
fn main() {
    let threshold = 4;
    let is_big = |x: &i32| *x > threshold;
    let v = vec![5, 3, 8, 1];
    println!("{}", v.iter().filter(|x| is_big(x)).count());
    let mut count = 0;
    call_twice(|| count += 1);
    println!("{count}");
    let name = String::from("Ferris");
    let greet = move || format!("hello {name}");
    println!("{}", consume(greet));
    let add5 = make_adder(5);
    println!("{} {} {}", add5(1), apply(&add5, 10), apply(|x| x * x, 7));
    println!("{} {}", make_op("add")(2, 3), make_op("mul")(2, 3));
    let b = Button { label: "ok".into(), on_click: Box::new(|l| println!("clicked {l}")) };
    (b.on_click)(&b.label);
    let mut names = vec!["grace", "ada", "alan"];
    names.sort_by_key(|n| n.len());
    println!("{names:?} {}", std::mem::size_of_val(&add5));
}
```

```
2
2
hello Ferris
6 15 49
5 6
clicked ok
["ada", "alan", "grace"] 4
```

## Syntax and capturing

`|x: &i32| *x > threshold` is a closure taking one parameter. Parameter and
return types are usually inferred; the body can be a single expression or a block
(`|a, b| { ...; a + b }`); `||` takes no parameters.

A closure captures the variables it uses from the surrounding scope, in the least
demanding way that works:

- **by shared reference** if it only reads them (`is_big` reads `threshold`);
- **by mutable reference** if it modifies them (`|| count += 1`);
- **by value** if it moves them out (a closure that returns or drops a captured
  `String`).

The borrow checker treats those captures like any other borrow: while
`|| count += 1` exists and might be called, nothing else can use `count`.

## `Fn`, `FnMut` and `FnOnce`

Every closure implements one or more of three traits, depending on what it does
with its captures:

| Trait | The closure | Can be called |
|---|---|---|
| `Fn` | only reads its captures | any number of times, even concurrently |
| `FnMut` | modifies its captures | any number of times, one call at a time (needs `mut`) |
| `FnOnce` | moves captured values out | once |

Every `Fn` is also `FnMut`, and every `FnMut` is also `FnOnce`. A function that
takes a closure states what it needs:

```rust-frag
fn apply<F: Fn(i32) -> i32>(f: F, x: i32) -> i32 { f(x) }       // calls it, maybe many times
fn call_twice<F: FnMut()>(mut f: F) { f(); f(); }               // closure may mutate its state
fn consume<F: FnOnce() -> String>(f: F) -> String { f() }       // calls it exactly once
```

Choose the **least restrictive** bound that works for your function: `FnOnce`
accepts every closure, `FnMut` most, `Fn` only non-mutating ones. Passing a closure
that doesn't fit is an error that says why:

```
error[E0507]: cannot move out of `s`, a captured variable in an `FnMut` closure
```

(a closure that drops its captured `s` can only be called once, but `call_twice`
asked for `FnMut`.)

Plain functions and function pointers implement all three traits, so `apply(double,
3)` works with a named function too.

## `move` closures

`move |x| x + n` captures everything **by value**, moving (or copying) the
captured variables into the closure. You need it when the closure outlives the
current scope: returned from a function, or run on another thread:

```rust-err
use std::thread;

fn main() {
    let data = vec![1, 2, 3];
    let h = thread::spawn(|| println!("{data:?}"));
    h.join().unwrap();
}
```

```
error[E0373]: closure may outlive the current function, but it borrows `data`, which is owned by the current function
 --> src/main.rs:5:27
  |
5 |     let h = thread::spawn(|| println!("{data:?}"));
  |                           ^^            ---- `data` is borrowed here
  |                           |
  |                           may outlive borrowed value `data`
```

The thread might run after `main`'s stack frame is gone, so borrowing `data` is
unsafe, and the compiler suggests `move`: then the vector belongs to the
closure. This is chapter 23's lambda-capture-by-reference bug from the C++ book,
which there compiled and failed under ASan; here it doesn't compile.

## Passing, returning and storing closures

Every closure has its own unnamed type, so there are three ways to accept or hold
one:

| Form | Use for |
|---|---|
| `impl Fn(i32) -> i32` / `F: Fn(i32) -> i32` | parameters and return values: static dispatch, no allocation |
| `Box<dyn Fn(i32) -> i32>` | storing closures of different types (a `Vec` of callbacks, a struct field, a map of handlers) |
| `fn(i32) -> i32` | function pointers: closures without captures convert to them |

`make_adder` returns `impl Fn(i32) -> i32`: one concrete closure type, hidden. When
different branches return different closures, they have different types, so
`make_op` returns `Box<dyn Fn(i32, i32) -> i32>` (chapter 18's trait objects). A
struct field holding a callback, like `Button::on_click`, is usually a `Box<dyn
Fn>` too; call it as `(b.on_click)(...)`, with parentheses so it isn't parsed as a
method call.

`size_of_val(&add5)` is 4: the closure is a struct holding the captured `n`, no
more. Closures are as cheap as the data they capture, and calls through
`impl Fn` are inlined like ordinary function calls.

:::good Take `impl Fn` (or a generic bound) in parameters; box only when storing mixed closures.
```rust-avoid
fn retry(times: u32, op: Box<dyn Fn() -> bool>) -> bool { ... }   // forces callers to allocate
```
```rust-prefer
fn retry(times: u32, mut op: impl FnMut() -> bool) -> bool {
    (0..times).any(|_| op())
}
```
Generic closure parameters cost nothing and accept every closure type, including
ones that capture by reference. `Box<dyn Fn>` is for heterogeneous storage, where
its allocation and indirect call are the price of flexibility.
:::

:::std
Idiomatic Rust passes closures as `impl FnOnce`/`FnMut`/`Fn` (the least
restrictive that works), uses `move` for threads and returned closures, stores
callbacks as `Box<dyn Fn...>` (adding `+ Send` for threads, chapter 24), and keeps
closures short: a closure longer than a few lines usually reads better as a named
function. Clippy's `redundant_closure` suggests passing a function directly
(`map(str::len)` instead of `map(|s| s.len())`).
:::

## Summary

- `|params| body` is a closure; it captures used variables by reference, mutable
  reference or value, as needed.
- `Fn` (reads), `FnMut` (mutates), `FnOnce` (consumes captures): bounds state what a
  function needs; prefer the least restrictive.
- `move` makes a closure own its captures; required when it outlives the scope
  (threads, returned closures; `E0373` otherwise).
- Accept closures as `impl Fn...`/generic bounds; return `impl Fn...`; store mixed
  closures as `Box<dyn Fn...>`.
- Closures are small structs of their captures; calls through generics are inlined.

## Exercises & Projects

### Drills

- Write a closure that mutates a captured counter and call it twice; try to read the counter in between.
- Pass a closure that moves a captured `String` out to a function taking `Fn`.
- Spawn a thread with a borrowing closure, read `E0373`, and add `move`.
- Return a closure from a function with `impl Fn`; then try returning two different closures from an `if`.
- Store three different closures in a `Vec<Box<dyn Fn(i32) -> i32>>` and apply each.
- Replace `.map(|s| s.len())` with `.map(str::len)`.

### Exercises

Test-first.

1. `fn compose<A, B, C>(f: impl Fn(A) -> B, g: impl Fn(B) -> C) -> impl Fn(A) -> C`.
2. `fn memoize(f: impl Fn(u64) -> u64) -> impl FnMut(u64) -> u64` caching results in a `HashMap` captured by the returned closure.
3. `fn retry<T, E>(times: u32, op: impl FnMut() -> Result<T, E>) -> Result<T, E>` returning the last error.
4. A `Counter` built from a closure: `fn counter() -> impl FnMut() -> u32`.
5. Sort a `Vec` of structs three ways with `sort_by_key` and `sort_by` closures, and with a `fn` comparator.

### ⭐ Project: eventbus-rs

- **Time:** 1–2 sessions.
- **Roadmap:** callbacks and observers, the pattern behind GUI toolkits and game engines; preparation for chapter 24's threaded version.
- **Teaches:** storing closures as `Box<dyn FnMut>`, `move` captures, closures that share state through `Rc<RefCell<...>>` (chapter 22 preview), unsubscribing by id.
- **MVP:**
  - `struct Bus<E> { handlers: Vec<(u64, Box<dyn FnMut(&E)>)>, next_id: u64 }` with `subscribe(&mut self, f: impl FnMut(&E) + 'static) -> u64`, `unsubscribe(id)` and `emit(&mut self, event: &E)`.
  - A demo with an `enum Event { Key(char), Click { x: i32, y: i32 }, Quit }` and several subscribers: a logger, a counter, a filter that only reacts to clicks.
  - Handlers run in subscription order; unsubscribing during iteration is handled (decide and document how).
- **Build it step by step:**
  1. `play new rust eventbus` and add `src/lib.rs`. *Check: tests run.*
  2. Write `Bus` with `subscribe` and `emit`. *Check: a test that a subscribed closure pushing into a captured `Rc<RefCell<Vec<_>>>` receives every event.*
  3. Write `unsubscribe` with `retain`. *Check: after unsubscribing, the handler gets nothing.*
  4. Add the demo event enum and three subscribers. *Check: the counter counts clicks only; the logger sees everything.*
  5. Decide what happens when a handler wants to unsubscribe itself during `emit`. It can't call `bus.unsubscribe` (the bus is mutably borrowed for the whole `emit`), so either let handlers return a `bool` meaning "keep me", or have them push ids into a shared `Rc<RefCell<Vec<u64>>>` that `emit` drains after the loop. *Check: a test of self-unsubscription.*
- **Extensions:**
  - Priorities for handlers.
  - A thread-safe version with `Arc<Mutex<...>>` and `Box<dyn FnMut(&E) + Send>` (chapter 24).
- **Done when:** subscription, emission and unsubscription are tested (including during emission), and the README explains why the handlers need `'static` and `Box<dyn FnMut>`.
