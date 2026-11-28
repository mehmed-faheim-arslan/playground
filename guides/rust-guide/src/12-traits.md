# Traits: Shared Behaviour

A **trait** is a set of methods a type promises to provide. If you read the
C++ book, think "concept plus interface". If you only know C, think of the
struct-of-function-pointers vtable pattern (`struct file_operations`), except
the compiler builds it, checks it, and can often inline it away.

## Defining and implementing a trait

```rust
trait Shape {
    fn area(&self) -> f64;
    fn name(&self) -> String { String::from("shape") }   // default method
}

struct Circle { r: f64 }
struct Square { side: f64 }

impl Shape for Circle {
    fn area(&self) -> f64 { std::f64::consts::PI * self.r * self.r }
    fn name(&self) -> String { "circle".into() }
}

impl Shape for Square {
    fn area(&self) -> f64 { self.side * self.side }
    // uses the default name()
}

fn report(s: &impl Shape) {                 // static dispatch: generic over any Shape
    println!("{} with area {:.2}", s.name(), s.area());
}

fn main() {
    report(&Circle { r: 1.0 });
    report(&Square { side: 2.0 });
}
```

`impl Shape for Circle` is a separate block from `impl Circle`, so you can
add traits to a type anywhere: in another module, or even in another crate
for a type you didn't write. The one restriction (the *orphan rule*) is that
either the trait or the type must be yours.

## The standard traits you'll implement constantly

| Trait | Gives you | Usually |
|---|---|---|
| `Debug` | `{:?}` | `#[derive]` |
| `Clone`, `Copy` | `.clone()`, implicit copies | `#[derive]` |
| `PartialEq`, `Eq` | `==` | `#[derive]` |
| `PartialOrd`, `Ord` | `<`, sorting, `BTreeMap` keys | `#[derive]` or by hand |
| `Hash` | `HashMap` keys | `#[derive]` |
| `Default` | `T::default()`, `..Default::default()` | `#[derive]` |
| `Display` | `{}` | by hand |
| `From<T>` / `Into<T>` | conversions, `?` error conversion | by hand |
| `Add`, `Mul`, `Neg`, `Index`… (`std::ops`) | operator overloading | by hand |
| `Iterator` | `for` loops and all the adapters (chapter 15) | by hand |
| `Drop` | destructor | by hand, rarely |

## Operator overloading is just traits

```rust
use std::fmt;
use std::ops::{Add, Mul};

#[derive(Debug, Clone, Copy, PartialEq, Default)]
struct V2 { x: f64, y: f64 }

impl Add for V2 {
    type Output = V2;
    fn add(self, o: V2) -> V2 { V2 { x: self.x + o.x, y: self.y + o.y } }
}
impl Mul<f64> for V2 {
    type Output = V2;
    fn mul(self, k: f64) -> V2 { V2 { x: self.x * k, y: self.y * k } }
}
impl fmt::Display for V2 {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "({:.2}, {:.2})", self.x, self.y)
    }
}

fn main() {
    let p = V2 { x: 1.0, y: 2.0 } + V2 { x: 0.5, y: 0.5 } * 2.0;
    println!("{p} {:?} {}", V2::default(), p == V2 { x: 2.0, y: 3.0 });
}
```

`type Output = V2;` is an **associated type**, a type the trait implementation
gets to choose. `Iterator` uses the same mechanism for its `Item` type.

## Trait objects: runtime polymorphism with `dyn`

`&impl Shape` and generics (next chapter) are resolved at compile time: the
compiler generates one copy per type. When you need a collection of
*different* types behind one interface, you use a **trait object**:

```rust
trait Shape { fn area(&self) -> f64; }
struct Circle(f64);
struct Rect(f64, f64);
impl Shape for Circle { fn area(&self) -> f64 { 3.14159 * self.0 * self.0 } }
impl Shape for Rect { fn area(&self) -> f64 { self.0 * self.1 } }

fn main() {
    let shapes: Vec<Box<dyn Shape>> = vec![Box::new(Circle(1.0)), Box::new(Rect(2.0, 3.0))];
    let total: f64 = shapes.iter().map(|s| s.area()).sum();
    println!("{total:.3}");
    println!("{} vs {}", size_of::<&Circle>(), size_of::<&dyn Shape>());  // 8 vs 16
}
```

A `&dyn Shape` is a **fat pointer**: a pointer to the data plus a pointer to
the vtable for that type. That's the C function-pointer table, built by the
compiler. `Box<dyn Trait>` is an owned trait object on the heap.

**Which one?** It's the same trade-off as C++ templates vs virtual functions:

| | `impl Trait` / generics | `dyn Trait` |
|---|---|---|
| Dispatch | static: inlined, fastest | dynamic: vtable call |
| Code size | one copy per type | one copy |
| Mixed types in one `Vec` | no | yes |

And when the set of types is closed and you know all of them, an **enum**
(chapter 8) is usually better than either.

## Traits with generic power: blanket implementations

You can implement a trait for every type that satisfies another trait:

```rust
trait Describe { fn describe(&self) -> String; }

impl<T: std::fmt::Debug> Describe for T {
    fn describe(&self) -> String { format!("<<{self:?}>>") }
}

fn main() {
    println!("{} {}", 42.describe(), vec!["a", "b"].describe());
}
```

The standard library uses this everywhere. For example, anything that
implements `Display` automatically gets `.to_string()`.

:::std
API Guidelines **C-COMMON-TRAITS** and **C-DEBUG**: public types eagerly
implement `Debug`, `Clone`, `PartialEq`, `Eq`, `Hash`, `Default` and the
ordering traits where they make sense, because downstream code can't add them
later (the orphan rule).
:::

## Exercises & Projects

### Drills

- Implement `Display` for a struct and print it with `{}` and `{:>20}` (hint: `f.pad(...)` respects width).
- Try to implement `Display` for `Vec<i32>`. Read the orphan rule error (E0117). Fix it with a newtype wrapper.
- Print the sizes of `&dyn Shape`, `Box<dyn Shape>`, `&Circle`, `Box<Circle>`.
- Derive `PartialOrd` on a struct and sort a `Vec` of it with `sort_by(|a, b| a.partial_cmp(b).unwrap())`. Why does `f64` prevent deriving `Ord`?
- Implement `From<(f64, f64)> for V2` and use `.into()`.

### Exercises

1. `trait Animal`-free practice: `trait Plugin { fn name(&self) -> &str; fn run(&mut self, args: &[String]) -> Result<(), String>; }` with three plugins in a `Vec<Box<dyn Plugin>>`, dispatched by name from the command line.
2. Implement `Add`, `Sub`, `Mul`, `Div`, `Neg`, `Display`, `PartialOrd` for a `Rational` type that keeps lowest terms (`gcd`).
3. Implement `Index<(usize, usize)>` and `IndexMut` for your `Matrix` from chapter 7 so `m[(r, c)]` works.
4. `trait Observer { fn notify(&self, event: &str); }` and a `Subject` holding `Vec<Box<dyn Observer>>`. Then think about why storing `&dyn Observer` instead is hard (lifetimes, chapter 14).
5. Write a generic `fn largest<T: PartialOrd + Copy>(xs: &[T]) -> Option<T>` and call it with ints, floats and chars.

### ⭐ Project: plotter, a pluggable terminal and SVG plotting library

- **Time:** 1 week.
- **Roadmap:** Stage 3 fun-track tool; reused for every later project that needs a graph (benchmarks, the microbench, simulations).
- **Teaches:** trait design, `dyn` vs generics, `Display`/`From` impls, library API design.
- **MVP:**
  - `trait Canvas { fn size(&self) -> (usize, usize); fn set(&mut self, x: usize, y: usize, c: Color); fn text(&mut self, x: usize, y: usize, s: &str); }` with two backends: `TermCanvas` (braille or block characters, ANSI colors) and `SvgCanvas` (writes an `.svg` file).
  - `trait Plot { fn draw(&self, c: &mut dyn Canvas, bounds: Bounds); }` implemented by `LinePlot`, `ScatterPlot`, `BarChart`, `Histogram`.
  - Auto-scaled axes with "nice" tick values (1, 2, 5 × 10ⁿ), a legend, a title.
- **Extensions:**
  - Read CSV from stdin (`plotter line --x 0 --y 1 < data.csv`), so it works as a shell tool.
  - Log scales; multiple series; a live mode that redraws as stdin streams in.
- **Done when:** the same `Plot` renders identically shaped output on both canvases; used to draw at least one benchmark from an earlier project; README with screenshots of both backends.
