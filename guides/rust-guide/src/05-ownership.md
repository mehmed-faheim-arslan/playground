# Ownership

This is the chapter. Everything else in Rust is built on this, and once
it clicks, the rest of the language follows from it fairly naturally.

The good news: you already know ownership. You've been doing it informally
in C your whole life. Every time you wrote a comment like `/* caller must
free */` or `/* takes ownership of buf */`, that was ownership. Rust turns
those comments into rules the compiler checks.

## The three rules

1. Every value has exactly **one owner** (a variable, a struct field, a
   vector slot…).
2. When the owner goes out of scope, the value is **dropped** (freed). That's
   automatic, deterministic, and happens exactly once.
3. Ownership can be **moved** to a new owner. The old owner can't be used
   afterwards.

```rust
fn main() {
    let s = String::from("hello");   // s owns a heap buffer
    {
        let t = String::from("inner");
        println!("{t}");
    }                                // t dropped here: buffer freed
    println!("{s}");
}                                    // s dropped here
```

That's RAII, the same thing as C++ destructors (if you read the C++ book,
it's chapter 7 there). In Rust it's universal: every type that owns resources
frees them when its owner goes away. Files close, sockets close, locks
unlock, memory is freed. There's no `free`, and you can't forget it.

## Moves

Here's where Rust differs from C++ and from C:

```rust-err
fn main() {
    let a = String::from("hello");
    let b = a;              // the String is MOVED into b
    println!("{a}");        // error[E0382]: borrow of moved value: `a`
}
```

What does `let b = a;` do in memory? A `String` is three words on the stack
(pointer, length, capacity) pointing at a heap buffer. The move copies those
three words into `b`. That's a shallow copy, the same as `struct s b = a;` in
C. In C you'd now have two structs pointing at one buffer, and a double-free
waiting to happen. Rust's solution is simple: **after the move, `a` is dead**.
The compiler won't let you use it, and won't drop it. One owner, one free.

C++ has moves too, but a moved-from C++ object is still there in a "valid but
unspecified" state, and using it is a runtime bug. In Rust it's a compile
error.

## Moving into and out of functions

Passing a value to a function moves it, and returning moves it back out:

```rust
fn consume(s: String) -> usize {
    s.len()
}                                   // s dropped here

fn make() -> String {
    String::from("fresh")           // ownership moves to the caller
}

fn main() {
    let s = make();
    let n = consume(s);             // s moved into consume
    println!("{n}");
    // println!("{s}");             // error: s was moved
}
```

So now `consume` owns the string and frees it at its end. Sometimes that's
exactly what you want (the function stores the value, or turns it into
something else). Usually, though, you just want to let a function *look at*
your data. That's called borrowing, and it's next chapter.

## `Copy` types: the exception

```rust
fn main() {
    let x = 5;
    let y = x;           // copied, not moved
    println!("{x} {y}"); // fine
}
```

Simple values that live entirely on the stack and own nothing (integers,
floats, `bool`, `char`, and tuples/arrays of those) implement the **`Copy`**
trait. Assigning them copies the bits and the original stays usable. The
rule of thumb: if copying the bytes is a complete, correct copy (nothing
owned on the heap), it can be `Copy`.

## `Clone`: an explicit deep copy

When you really do want two independent copies of an owning value, say so:

```rust
fn main() {
    let a = String::from("hello");
    let b = a.clone();         // new heap buffer, contents copied
    println!("{a} {b}");       // both valid
}
```

`.clone()` is always visible in the code. Rust never deep-copies behind your
back, so whenever an expensive copy happens, there's a `.clone()` on the
screen. When you're stuck fighting the borrow checker, `.clone()` is a
legitimate way out. Use it, get the program working, and come back to remove
the clones later as an exercise.

## Drop: your destructor

```rust
struct Noisy(&'static str);

impl Drop for Noisy {
    fn drop(&mut self) {
        println!("dropping {}", self.0);
    }
}

fn main() {
    let _a = Noisy("a");
    let b = Noisy("b");
    {
        let _c = Noisy("c");
    }                       // c dropped
    drop(b);                // drop early, explicitly (it's just a move into a function!)
    println!("end of main");
}                           // a dropped
```

Output: `dropping c`, `dropping b`, `end of main`, `dropping a`. Values drop
in reverse order of declaration. `std::mem::drop(x)` isn't magic. It's an
empty function that takes ownership, so `x` gets dropped when that function
ends. That's a nice demonstration of how simple the rules are.

:::why
Ownership gives you C's performance (no GC, deterministic freeing, values on
the stack) with none of C's lifetime bugs. Moves are cheap shallow copies.
Drops happen at known points. And the "used after move" and "freed twice"
bugs can't be written at all. Everything else in Rust (borrowing, lifetimes,
smart pointers, thread safety) builds on these three rules.
:::

## Exercises & Projects

### Drills

- Move a `String` and use the original. Read E0382 bottom-up, then `rustc --explain E0382`.
- Do the same with an `i32` and explain why it compiles.
- Move a `String` into a function, then try to use it after the call. Fix it twice: return it back from the function, and `.clone()` before the call.
- Implement `Drop` on a struct and predict the drop order of five values, some inside a nested block and one passed to `drop()`.
- Move a value inside a loop body (`for _ in 0..3 { consume(s); }`) and read the error ("value moved here, in previous iteration of loop").

### Exercises

1. Write `fn shout(s: String) -> String` that returns the uppercase version. Chain three calls. What does ownership look like at each step?
2. Make a `Vec<String>`, then move one element out with `v.remove(0)` and another with `std::mem::take(&mut v[0])`. Print the vector after each. What did `take` leave behind?
3. Write a struct `Buffer { data: Vec<u8> }` with `Drop` printing how many bytes it frees. Create buffers in a loop and observe drops.
4. Write a function that takes ownership of a `Vec<i32>`, sorts it, and returns it. Compare with sorting in place (preview of next chapter).
5. Write down, for each of the five C bugs in your Bug Ledger, whether ownership alone prevents it.

### ⭐ Project: hexview-rs (roadmap's Rust entry route)

- **Time:** ~1 week.
- **Roadmap:** §3 "Entry route: port hexview again (classic ownership workout)". Roadmap #2 spec: output must diff clean against `xxd`.
- **Teaches:** owned buffers, moving data into functions, reading files, error exits.
- **MVP:**
  - `hexview-rs FILE` prints offset, 16 hex bytes, and the ASCII column exactly like `xxd`.
  - Read the file with `std::fs::read(path)` (returns `Result<Vec<u8>, io::Error>`; handle it with `match` for now) for the MVP. Then switch to chunked reads with `std::fs::File` + `std::io::Read::read` into a fixed `[u8; 4096]`. Note which version needs fewer ownership decisions, and why.
  - Errors → stderr + `std::process::exit(1)`.
- **Extensions:**
  - `-n`, `-s`, `-c`, `-g` flags (hand-rolled parsing of `std::env::args()`).
  - Reverse mode `-r`; colors when stdout is a TTY (`std::io::IsTerminal`).
- **Done when:**
  - `diff <(xxd f) <(hexview-rs f)` is empty for empty, 1-byte, 15/16/17-byte and 10 MB random files.
  - README section "C vs Rust": which design decisions the compiler forced on you, and which of your C bugs would have been rejected.
