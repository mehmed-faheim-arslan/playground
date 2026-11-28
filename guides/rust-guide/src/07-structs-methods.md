# Structs and Methods

Structs in Rust are C structs: named fields, laid out in memory, no hidden
vtable. What's new is that you attach functions to them in `impl` blocks,
and that ownership rules decide how each method uses `self`.

## Defining and building structs

```rust
#[derive(Debug, Clone, Copy, PartialEq)]
struct Vec2 {
    x: f64,
    y: f64,
}

fn main() {
    let a = Vec2 { x: 1.0, y: 2.0 };
    let b = Vec2 { x: 5.0, ..a };            // struct update: rest from a
    let Vec2 { x, y } = b;                   // destructure
    println!("{a:?} {b:?} {x} {y}");
    println!("{}", a == Vec2 { x: 1.0, y: 2.0 });
}
```

`#[derive(...)]` asks the compiler to generate standard implementations:
`Debug` (so `{:?}` works), `Clone`/`Copy` (this struct holds only floats, so
copying the bits is a complete copy), `PartialEq` (`==`). You'll put
`#[derive(Debug)]` on almost everything.

Every field must be initialized. There's no "garbage in the fields you
forgot", which is one more C bug gone.

## Methods: `impl` blocks

```rust
#[derive(Debug, Clone, Copy)]
struct Vec2 { x: f64, y: f64 }

impl Vec2 {
    // associated function (no self): a constructor by convention
    fn new(x: f64, y: f64) -> Self {
        Self { x, y }                   // field init shorthand
    }
    fn length(&self) -> f64 {           // borrows self immutably
        (self.x * self.x + self.y * self.y).sqrt()
    }
    fn scale(&mut self, k: f64) {       // borrows self mutably
        self.x *= k;
        self.y *= k;
    }
    fn into_tuple(self) -> (f64, f64) { // takes ownership of self
        (self.x, self.y)
    }
}

fn main() {
    let mut v = Vec2::new(3.0, 4.0);
    println!("{}", v.length());          // 5
    v.scale(2.0);
    println!("{v:?} {:?}", v.into_tuple());
}
```

The first parameter of a method decides how it uses the object, and this is
just chapters 5–6 applied to methods:

| Receiver | Means | C analogy |
|---|---|---|
| `&self` | read-only access | `const struct vec2 *self` |
| `&mut self` | modify in place | `struct vec2 *self` |
| `self` | consume it (move in) | "takes ownership" comment |

`v.length()` is shorthand for `Vec2::length(&v)`. The compiler adds the `&`
or `&mut` for you (auto-referencing). There are no constructors in the
language. `new` is just a convention for an associated function that returns
`Self`.

## Encapsulation: privacy is per module

Fields are private to their **module** by default (modules are chapter 11).
Within one file everything can see everything, so to protect an invariant
you put the type in its own module and expose methods:

```rust
mod bank {
    #[derive(Debug)]
    pub struct Account {
        balance_cents: i64,              // private: only this module touches it
    }

    impl Account {
        pub fn new() -> Self { Self { balance_cents: 0 } }
        pub fn deposit(&mut self, cents: i64) {
            assert!(cents > 0, "deposit must be positive");
            self.balance_cents += cents;
        }
        pub fn withdraw(&mut self, cents: i64) -> bool {
            if cents <= 0 || cents > self.balance_cents { return false; }
            self.balance_cents -= cents;
            true
        }
        pub fn balance(&self) -> i64 { self.balance_cents }
    }
}

fn main() {
    let mut acct = bank::Account::new();
    acct.deposit(10_00);
    println!("{} {}", acct.withdraw(25_00), acct.balance());
    // acct.balance_cents = 1_000_000;   // error[E0616]: field is private
}
```

The idea is the same as in C++: make invalid states unreachable from outside,
so only a few functions can break the invariant.

## Tuple structs and the newtype pattern

```rust
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd)]
struct Meters(f64);
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd)]
struct Seconds(f64);

fn speed(d: Meters, t: Seconds) -> f64 { d.0 / t.0 }

fn main() {
    let d = Meters(100.0);
    let t = Seconds(9.58);
    println!("{:.2} m/s", speed(d, t));
    // speed(t, d);   // error: mismatched types. Units can't be swapped
}
```

A one-field tuple struct (a "newtype") costs nothing at runtime: same layout
as an `f64`. But it's a separate type, so the compiler stops you mixing up
meters and seconds, user IDs and order IDs, or raw and escaped strings. Use
newtypes generously.

## Memory layout

Rust may **reorder fields** to minimize padding (C never does). If you need
C's exact layout, for FFI or file formats, add `#[repr(C)]`. Check sizes with
`std::mem::size_of::<T>()`.

## Exercises & Projects

### Drills

- Remove `#[derive(Debug)]` and print with `{:?}`. Read the error.
- Write a method with `self` (by value) and call it twice on the same non-`Copy` object. Read the error.
- Compare `size_of` of `struct A { a: u8, b: u32, c: u8 }` with and without `#[repr(C)]`.
- Call a `&mut self` method on a variable declared without `mut`.
- Try to construct a struct while leaving one field out.

### Exercises

1. `struct Rect { origin: Vec2, w: f64, h: f64 }` with `area`, `contains(Vec2)`, `intersects(&Rect)`, `union(&Rect) -> Rect`.
2. `struct Stack { items: Vec<i32> }` with `push`, `pop -> Option<i32>`, `peek -> Option<&i32>`, `len`, `is_empty` (follow clippy's advice about `is_empty`).
3. `struct Matrix { rows: usize, cols: usize, data: Vec<f64> }` with `new`, `identity`, `get`, `set`, `mul(&self, &Matrix) -> Option<Matrix>` (None on dimension mismatch), `transpose`.
4. A `Temperature` newtype storing Kelvin with `from_celsius`/`from_fahrenheit` constructors returning `Option<Self>` (None below absolute zero).
5. `struct Rng(u64)` implementing xorshift64* with `next_u64`, `next_f64` (in [0,1)), and `range(lo, hi)`. You'll use it in the project below and many later ones.

### ⭐ Project: particles — a terminal particle system

- **Time:** 1 week.
- **Roadmap:** seed of #13 "Particle sim" (Stage 3 fun track) and the Weird Shelf "Particle Life" (§12.3).
- **Teaches:** structs with methods, `&mut self` updates over a `Vec<Particle>`, newtypes, a game loop.
- **MVP:**
  - `struct Particle { pos: Vec2, vel: Vec2, life: f32 }` and `struct World { particles: Vec<Particle>, rng: Rng, w: usize, h: usize }`.
  - `World::step(&mut self, dt: f64)`: gravity, bounce off the borders with damping, remove dead particles (`retain`), emit new ones from a fountain.
  - Render each frame into a `Vec<u8>` character grid (density → ` .:*#@`) and print with a cursor-home escape, ~30 fps.
- **Extensions:**
  - Particle Life: k species with a random attraction matrix. Lifelike clusters emerge from simple rules.
  - Spatial grid bucketing so neighbor search isn't O(n²); measure the speedup.
  - Braille characters (U+2800 block) for 2×4 sub-cell resolution.
- **Done when:** runs smoothly with 5,000 particles in `--release`; README with a GIF (record with `asciinema` or `vhs`) and frame-time numbers.
