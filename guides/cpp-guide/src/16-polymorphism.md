# Polymorphism: Virtual Functions and `std::variant`

"Polymorphism" means one piece of code working with many types. You've
already seen the compile-time kind: templates and concepts (chapter 12). This
chapter is the runtime kind, where *which code runs* is decided while the
program runs — and C++ has two very different ways to do it.

## The C way, for reference

In C, runtime polymorphism is a struct of function pointers:

```c
struct shape_vtable { double (*area)(const void *self); void (*destroy)(void *self); };
struct shape { const struct shape_vtable *vt; };
```

Every object carries a pointer to a table of functions. The Linux kernel's
`struct file_operations` is exactly this. Hold that picture; C++ virtual
functions compile to the same thing.

## Virtual functions

```cpp
#include <memory>
#include <numbers>
#include <print>
#include <string>
#include <vector>

class Shape {
public:
    virtual ~Shape() = default;              // ALWAYS virtual in a base class
    virtual double area() const = 0;         // pure virtual: must override
    virtual std::string name() const { return "shape"; }
};

class Circle : public Shape {
public:
    explicit Circle(double r) : r_{r} {}
    double area() const override { return std::numbers::pi * r_ * r_; }
    std::string name() const override { return "circle"; }
private:
    double r_;
};

class Rect : public Shape {
public:
    Rect(double w, double h) : w_{w}, h_{h} {}
    double area() const override { return w_ * h_; }
    std::string name() const override { return "rect"; }
private:
    double w_, h_;
};

int main()
{
    std::vector<std::unique_ptr<Shape>> shapes;
    shapes.push_back(std::make_unique<Circle>(1.0));
    shapes.push_back(std::make_unique<Rect>(2.0, 3.0));

    double total = 0;
    for (const auto &s : shapes) {
        std::println("{:>6}: {:.3f}", s->name(), s->area());   // dynamic dispatch
        total += s->area();
    }
    std::println("total: {:.3f}", total);
}
```

Things to notice:

- `virtual` marks functions that derived classes may replace. `= 0` makes it
  *pure* — `Shape` can't be instantiated; it's an interface.
- `override` on the derived version asks the compiler to check you actually
  overrode something. Misspell the name or forget `const` and it's an error
  instead of a silent new function. **Always write `override`.**
- **A base class with virtual functions needs a virtual destructor.**
  Otherwise destroying a `Circle` through a `unique_ptr<Shape>` runs only
  `~Shape` — undefined behavior and leaks. `-Wall` warns
  (`-Wdelete-non-virtual-dtor`).
- Polymorphic objects live behind pointers or references (`unique_ptr<Shape>`,
  `Shape&`). Copying a `Circle` into a `Shape` variable *slices* off the
  circle part.

Under the hood: each class with virtuals gets one **vtable** (array of
function pointers), each object gets a hidden **vptr** to its class's vtable,
and `s->area()` compiles to "load vptr, load slot, indirect call". Your C
struct, automated. Print `sizeof(Circle)` — it's 16: the `double` plus the
vptr.

## The cost, honestly

A virtual call is an indirect branch the compiler usually can't inline. For a
million shapes in a hot loop, that matters; for a plugin system or a GUI
event handler, it's irrelevant. Data-oriented designs (game engines) often
avoid virtuals in hot paths and keep each type in its own contiguous vector.

## Inheritance: keep it shallow

Inheritance is for **interfaces** — "this thing can be used as a Shape". It is
*not* a code-reuse mechanism; for reuse, use composition (a member) or free
functions. Deep hierarchies (`Animal → Mammal → Dog → GoldenRetriever`) are
the thing modern C++ moved away from. One level of interface + implementations
covers most real needs.

## `std::variant`: a closed set of types

If you know *all* the alternatives up front, there's a second option: a
type-safe tagged union.

```cpp
#include <cmath>
#include <numbers>
#include <print>
#include <variant>
#include <vector>

struct Circle { double r; };
struct Rect { double w, h; };
struct Triangle { double a, b, c; };

using Shape = std::variant<Circle, Rect, Triangle>;

template <class... Fs> struct overloaded : Fs... { using Fs::operator()...; };

double area(const Shape &s)
{
    return std::visit(overloaded{
        [](const Circle &c) { return std::numbers::pi * c.r * c.r; },
        [](const Rect &r) { return r.w * r.h; },
        [](const Triangle &t) {
            double p = (t.a + t.b + t.c) / 2;
            return std::sqrt(p * (p - t.a) * (p - t.b) * (p - t.c));
        },
    }, s);
}

int main()
{
    std::vector<Shape> shapes{Circle{1}, Rect{2, 3}, Triangle{3, 4, 5}};
    for (const auto &s : shapes) std::println("{:.3f}", area(s));
}
```

A `variant` is your C `struct { enum tag; union { ... }; }`, except the
compiler tracks the tag, destroys the right member, and `std::visit` **won't
compile if you forget a case**. No heap allocation, no pointers; values live
right in the vector. (The `overloaded` helper is a two-line idiom that lets
you pass several lambdas to `visit`; copy it.)

## Which one?

| | virtual functions | `std::variant` |
|---|---|---|
| Set of types | open — anyone can add a new subclass | closed — fixed in one place |
| Set of operations | fixed in the base class | open — anyone can write a new `visit` |
| Storage | heap, behind pointers | inline values |
| Adding a type | easy | touch every visit |
| Adding an operation | touch every class | easy |

This is the famous **expression problem**. Plugins, GUI widgets, OS drivers
→ virtuals. ASTs, messages, instruction sets, JSON values, events → variants.
(Rust's enums and Zig's tagged unions are variants built into the language;
Rust's `dyn Trait` is the virtual side.)

## Exercises & Projects

### Drills

- Remove `virtual` from `~Shape` and run under ASan with a derived class that owns a `std::string`. Read the report.
- Misspell an override (`aera`) with and without `override`.
- Copy a `Circle` into a `Shape` by value (make `Shape` non-abstract first) and call `name()`. That's slicing.
- Print `sizeof` of: a class with no virtuals, one virtual, five virtuals. Explain.
- Remove the `Triangle` lambda from `std::visit` and read the error.

### Exercises

1. Add a `Polygon` (vector of points, shoelace formula) to both designs. Count the lines you touched in each.
2. Write an `Animal`-free plugin system: `class Command { virtual std::string name() const = 0; virtual int run(std::span<const std::string>) = 0; }` with three commands registered in a map, dispatched from `argv`.
3. Write an event queue with `using Event = std::variant<KeyPress, MouseMove, Quit>` and a visitor-based dispatch loop.
4. Benchmark: sum areas of 10 million shapes as `vector<unique_ptr<Shape>>` vs `vector<variant<...>>` vs three separate `vector<Circle>`/`vector<Rect>`/... Explain the results with "cache" and "branch prediction".
5. Implement a tiny state machine (traffic light or vending machine) with `std::variant` states and transitions as visits.

### ⭐ Project: exprlang — an expression interpreter, two ways

- **Time:** 2 weeks.
- **Roadmap:** warm-up for #12 clox (Stage 3); reuses the calc tokenizer from ch. 4. Feeds the Weird Shelf "Your own esolang".
- **Teaches:** ASTs, both polymorphism styles, recursive evaluation, environments.
- **MVP:**
  - Language: numbers, `+ - * / %`, comparisons, `let x = expr;`, `if (c) a else b`, `print expr;`, blocks `{}`, `while`.
  - Tokenizer → recursive-descent parser → AST → tree-walking interpreter.
  - **Build the AST twice:** version A with a `Node` base class and virtual `eval`; version B with `std::variant` nodes and `std::visit`. Same tests for both.
  - Error messages with line:column for parse errors and runtime errors (division by zero, unknown variable).
- **Extensions:**
  - Functions with parameters and recursion (`fn fib(n) { ... }`) and closures.
  - A pretty-printer and a constant-folding pass (a second visitor — notice how much easier it is in variant land).
  - Compile the AST to a small bytecode and run it on a stack VM; compare speed to the tree walker on `fib(30)`.
- **Done when:**
  - 40+ script tests (`tests/*.expr` with expected output) pass on both versions.
  - README: grammar, the virtual vs variant comparison with your measured numbers and your opinion.
