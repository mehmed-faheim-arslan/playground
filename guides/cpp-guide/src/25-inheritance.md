# Inheritance and Polymorphism

## What to expect from this chapter

Chapter 16 modelled "one of several kinds" with `std::variant`, where the set of
kinds is fixed and every operation switches over it. The other classic approach
is **runtime polymorphism**: a base class declares operations as `virtual`
functions, each kind is a derived class that overrides them, and code that holds
a base-class reference calls the right override without knowing the concrete
type. That's what C programmers build by hand with a struct of function
pointers (a "vtable"), and what the Zig book's interfaces did explicitly.

This chapter covers inheritance, virtual functions, `override` and `final`,
abstract classes, the rule about virtual destructors, slicing, `dynamic_cast`,
and how to choose between inheritance, variants and templates. It also covers
when *not* to use inheritance, which is more often than older C++ books
suggest.

## A class hierarchy

```cpp
#include <memory>
#include <numbers>
#include <print>
#include <string>
#include <vector>
class Shape {
public:
    virtual ~Shape() = default;
    virtual double area() const = 0;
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
class Square final : public Shape {
public:
    explicit Square(double s) : s_{s} {}
    double area() const override { return s_ * s_; }
private:
    double s_;
};
void report(const Shape& s) { std::println("{} {:.2f}", s.name(), s.area()); }
int main()
{
    std::vector<std::unique_ptr<Shape>> shapes;
    shapes.push_back(std::make_unique<Circle>(1.0));
    shapes.push_back(std::make_unique<Square>(2.0));
    double total = 0;
    for (const auto& s : shapes) { report(*s); total += s->area(); }
    std::println("total {:.2f}", total);
    if (auto* c = dynamic_cast<Circle*>(shapes[0].get())) std::println("first is a {}", c->name());
    std::println("{} {}", sizeof(Circle), sizeof(double));
}
```

```
circle 3.14
shape 4.00
total 7.14
first is a circle
16 8
```

- `class Circle : public Shape` makes `Circle` a **derived class** of `Shape`:
  it has everything `Shape` has, and a `Circle` can be used wherever a `Shape&`
  or `Shape*` is expected. (`public` inheritance means "is a"; always write it.)
- `virtual double area() const = 0;` declares a **pure virtual** function: no
  implementation in `Shape`, and every concrete derived class must provide one.
  A class with a pure virtual function is **abstract**: you can't create a
  `Shape` itself (`cannot declare variable 'b' to be of abstract type 'B'`).
- `virtual std::string name() const` has a default implementation that derived
  classes may override; `Square` doesn't, so it reports `shape`.
- `override` on a derived function says "this overrides a virtual function", and
  the compiler checks it. Get the signature slightly wrong (forget `const`) and
  it's an error instead of a new, unrelated function:

```
error: 'double D::area()' marked 'override', but does not override
```

- `final` on a class forbids further derivation (and lets the compiler call its
  virtual functions directly).
- `report(const Shape& s)` calls `s.area()`, and at runtime the call goes to
  `Circle::area` or `Square::area` depending on the actual object: **dynamic
  dispatch**.

### How it works, and what it costs

Each class with virtual functions has a table of function pointers (the
**vtable**), and each object carries a hidden pointer to its class's table.
`sizeof(Circle)` is 16: the `double` plus the vtable pointer. A virtual call
loads the pointer and calls through the table, an indirect call that usually
can't be inlined. That's cheap for coarse operations (drawing a shape, handling
a request) and noticeable in tight inner loops, where variants or templates are
faster.

Polymorphic objects are usually held through pointers or references, and owned
by `std::unique_ptr<Base>` (chapter 14), as in the vector above: the vector
holds pointers of one type to objects of different types and sizes.

## Virtual destructors

If an object is ever deleted through a pointer to its base class, the base
class **must** have a virtual destructor. Otherwise only the base part is
destroyed:

```cpp-frag
struct Base { virtual void f() {} };             // no virtual destructor
struct Derived : Base { int* p = new int[100]; ~Derived() { delete[] p; } };

Base* b = new Derived;
delete b;   // undefined behavior: ~Derived never runs
```

GCC warns (`deleting object of polymorphic class type 'Base' which has
non-virtual destructor might cause undefined behavior`), and AddressSanitizer
reports `new-delete-type-mismatch`. `std::unique_ptr<Base>` deletes through a
`Base*`, so it has the same requirement.

:::good Give every polymorphic base class a public virtual destructor.
```cpp-avoid
class Shape {
public:
    virtual double area() const = 0;
};
```
```cpp-prefer
class Shape {
public:
    virtual ~Shape() = default;
    virtual double area() const = 0;
};
```
One line prevents a class of undefined behavior. Core Guidelines C.35: "A base
class destructor should be either public and virtual, or protected and
non-virtual."
:::

## Slicing

Copying a derived object into a base-class *value* copies only the base part:

```cpp
#include <print>
#include <string>
struct Animal { virtual ~Animal() = default; virtual std::string speak() const { return "..."; } };
struct Dog : Animal { std::string speak() const override { return "woof"; } };
void by_value(Animal a) { std::println("by value: {}", a.speak()); }
void by_ref(const Animal& a) { std::println("by ref: {}", a.speak()); }
int main() { Dog d; by_value(d); by_ref(d); }
```

```
by value: ...
by ref: woof
```

`by_value` receives an `Animal`, a new object built from the `Animal` part of
the `Dog`, so its `speak` is `Animal::speak`. That's **slicing**. Pass
polymorphic objects by reference or pointer, never by value, and consider
deleting the base class's copy operations so slicing can't compile (Core
Guidelines C.67: "A polymorphic class should suppress public copy/move").

## `dynamic_cast`

`dynamic_cast<Derived*>(base_ptr)` checks at runtime whether the object really
is a `Derived`, returning `nullptr` if not (for references, it throws
`std::bad_cast`). It's occasionally necessary, but every `dynamic_cast` is a
sign that an operation belongs in the base class as a virtual function, or that
the hierarchy should be a variant. Code that `dynamic_cast`s to each derived
type in turn is a `switch` on type, done slowly.

## `protected` and constructors

Members marked `protected` are accessible to derived classes but not to the
outside. Derived classes call base constructors in their member initializer
list: `Circle(double r) : Shape{"circle"}, r_{r} {}`. Base classes are
constructed before derived members, and destroyed after them.

## Choosing: inheritance, variant or templates

| Need | Use |
|---|---|
| A closed set of kinds, operations added often | `std::variant` + `std::visit` (chapter 16) |
| An open set: new kinds added by other code, plugins | a virtual interface |
| The concrete type is known at compile time; performance matters | templates and concepts (chapters 19–20) |
| Store "anything callable with this signature" | `std::function` / `std::move_only_function` |
| Reuse an implementation | composition (a member), not inheritance |

:::good Prefer composition to inheritance for reusing code.
```cpp-avoid
class Logger : public std::vector<std::string> { ... };   // "is a vector"? callers can push_back directly
```
```cpp-prefer
class Logger {
public:
    void log(std::string_view msg);
private:
    std::vector<std::string> lines_;                      // "has a vector"
};
```
Public inheritance exposes the whole base interface and ties your class to it
forever. Use it for "is a" relationships with virtual functions; use a member
for everything else. Core Guidelines C.120 ("Use class hierarchies to represent
concepts with inherent hierarchical structure (only)") and C.129.
:::

### Type erasure

`std::function` is an example of **type erasure**: a value type that holds any
object with a certain interface, using virtual functions inside but exposing
none of it. Writing your own type-erased wrapper (a `Shape` value class that
holds any type with `area()`, without inheritance) is an advanced technique
worth reading about once you're comfortable; Sean Parent's talk "Inheritance Is
the Base Class of Evil" is the classic introduction.

:::std
Modern C++ uses inheritance mainly for interfaces: an abstract base class with
pure virtual functions and a virtual destructor, implemented by `final` classes
that mark every override with `override`, owned by `std::unique_ptr<Base>`.
Deep hierarchies, implementation inheritance and `dynamic_cast` chains are code
smells. Closed sets use variants; compile-time polymorphism uses concepts. Core
Guidelines C.120–C.153.
:::

## Summary

- `class D : public B` derives `D` from `B`; `virtual` functions dispatch at
  runtime through a vtable; `= 0` makes them pure and the class abstract.
- `override` makes the compiler check overriding; `final` stops further
  derivation.
- Polymorphic base classes need a public virtual destructor, or deletion through
  a base pointer is undefined behavior.
- Passing by value slices; pass by reference or pointer, own with
  `std::unique_ptr<Base>`.
- `dynamic_cast` checks the runtime type; frequent use means the design should
  change.
- Use inheritance for open sets of kinds, variants for closed sets, templates for
  compile-time polymorphism, composition for reuse.

## Exercises & Projects

### Drills

- Remove `const` from an override that's marked `override` and read the error; then remove `override` too and see the warning.
- Instantiate an abstract class.
- Delete a derived object through a base pointer without a virtual destructor, under ASan.
- Pass a derived object to a function taking the base by value, and print from inside.
- Print `sizeof` of a class with and without one virtual function.
- `dynamic_cast` a base pointer to the wrong derived type and check for `nullptr`.

### Exercises

1. A `Logger` interface with `ConsoleLogger`, `FileLogger` and `MemoryLogger` (for tests), selected at runtime from a command-line option.
2. Rewrite chapter 16's shapes with inheritance, then add a `perimeter` operation and a `Triangle` kind. Count which code you had to change in each design.
3. Make a polymorphic base non-copyable (delete copy operations) and add a virtual `clone()` returning `std::unique_ptr<Base>` for deliberate copies.
4. Benchmark summing areas over a million shapes with virtual calls versus `std::variant` and `std::visit`, with `-O2`.
5. Write a tiny type-erased `AnyShape` value class (a `unique_ptr` to an internal abstract `Concept` with a templated `Model<T>`) holding any type with `area()`.

### ⭐ Project: exprlang, an expression interpreter

- **Time:** 3 sessions.
- **Roadmap:** the C++ ladder's expression interpreter, the core of the roadmap's interpreter projects (clox, #12); an AST of polymorphic nodes.
- **Teaches:** an abstract base class with virtual `eval` and `print`, `final` derived classes, `std::unique_ptr` ownership of a tree, a recursive-descent parser building it, errors with `std::expected` or exceptions, an environment of variables.
- **MVP:**
  - `class Expr` with `virtual double eval(Env&) const = 0;`, `virtual std::string to_string() const = 0;` and a virtual destructor; `final` subclasses `Number`, `Variable`, `Unary`, `Binary` (`+ - * / ^`), `Assign` and `Call` (built-ins `sin`, `cos`, `sqrt`, `max`).
  - A tokenizer and recursive-descent parser producing `std::unique_ptr<Expr>`, with errors that report the column.
  - A REPL: `x = 3`, `y = x * 2 + 1`, `sqrt(y)`; `to_string()` prints the parsed tree fully parenthesized.
  - Errors for unknown variables, unknown functions, wrong argument counts and division by zero.
- **Build it step by step:**
  1. Create the project with `play new cpp exprlang` with tests. *Check: `play test exprlang` runs.*
  2. Write `Expr`, `Number` and `Binary`, and build `(1 + 2) * 3` by hand with `std::make_unique`. *Check: it evaluates to 9 and prints `((1 + 2) * 3)`.*
  3. Write the tokenizer (chapter 9's string tools, a `std::vector<Token>`). *Check: tests for numbers, names, operators and an invalid character with its column.*
  4. Write the parser with precedence (expression, term, factor, power, unary, primary), returning `std::unique_ptr<Expr>` and reporting errors. *Check: precedence and associativity tests (`2 ^ 3 ^ 2` is right-associative: 512).*
  5. Add `Variable` and `Assign` with an `Env` (`std::unordered_map<std::string, double>`). *Check: `x = 3` then `x * x` gives 9; an unknown variable is an error naming it.*
  6. Add `Call` with a table of built-ins (`std::unordered_map<std::string, std::function<double(std::span<const double>)>>`) and argument-count checks. *Check: `max(1, 5, 3)` is 5; `sqrt(1, 2)` is an error.*
  7. Write the REPL with `std::getline`, printing results or errors, and run a session under ASan. *Check: no leaks after building and discarding hundreds of trees.*
- **Extensions:**
  - Rewrite the AST with `std::variant` instead of inheritance and compare the code and the speed.
  - User-defined functions: `def f(x) = x * x + 1`.
  - Constant folding as a separate pass that returns a new tree.
- **Done when:** precedence and associativity are tested, every error reports its location or name, ASan is clean, and the README compares the inheritance AST with the variant alternative.
