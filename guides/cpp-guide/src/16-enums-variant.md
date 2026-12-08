# `enum class` and `std::variant`

## What to expect from this chapter

Two kinds of "one of these" come up constantly. Sometimes it's a choice among
names: a suit, a direction, a log level, an opcode. Sometimes each choice
carries different data: a shape that's a circle (with a radius) or a rectangle
(with a width and height), a token that's a number or a name, a message that's
a login or a logout.

C uses `enum` for the first, with integers leaking out everywhere, and a struct
with an enum tag and a union for the second, with nothing stopping you reading
the wrong member. C++ has **`enum class`** for the first: scoped, strongly
typed, no implicit conversions. And **`std::variant`** for the second: a
type-safe tagged union, which is Zig's `union(enum)` as a library type. This
chapter covers both, and `std::visit`, the C++ equivalent of an exhaustive
`switch` over a tagged union.

## `enum class`

```cpp-frag
enum class Suit { clubs, diamonds, hearts, spades };

Suit s = Suit::hearts;
if (s == Suit::hearts) { ... }
```

Compared with C's `enum`:

- **Scoped names.** The enumerators are `Suit::hearts`, not `hearts`, so two
  enums can both have `red`. Write `hearts` alone and you get `'hearts' was not
  declared in this scope; did you mean 'Suit::hearts'?`
- **No implicit conversion to `int`.** `int x = Suit::hearts;` is an error
  (`cannot convert 'Suit' to 'int'`). Comparing two different enum types, or
  doing arithmetic on them, doesn't compile.
- **A chosen underlying type**: `enum class Suit : std::uint8_t { ... }` makes it
  one byte.

When you need the number (an opcode for a file format, an index), convert
explicitly:

```cpp-frag
enum class Opcode : std::uint8_t { nop = 0x00, load = 0x10, store = 0x11, halt = 0xff };

auto byte = std::to_underlying(Opcode::store);   // 0x11, as std::uint8_t (C++23)
auto op = static_cast<Opcode>(0x11);             // Opcode::store
```

`static_cast` from an integer doesn't check that the value is one of the
enumerators: `static_cast<Opcode>(0x42)` is a valid `Opcode` with no name. Code
reading enum values from outside must validate them, usually with a `switch`.

`using enum Suit;` (C++20) brings the enumerators into scope for a block, which
is handy in a `switch` with many cases.

:::good Use `enum class`, not plain `enum`, and not `bool` or `int` for named choices.
```cpp-avoid
enum Color { red, green };        // red and green leak into the surrounding scope
void draw(Shape s, bool filled, bool dashed);
draw(s, true, false);             // which is which?
```
```cpp-prefer
enum class Color { red, green };
enum class Fill { outline, solid };
enum class Line { solid, dashed };
void draw(Shape s, Fill fill, Line line);
draw(s, Fill::solid, Line::solid);
```
Scoped enums don't collide, don't convert to numbers by accident, and make call
sites self-describing. Core Guidelines Enum.3 ("Prefer class enums over 'plain'
enums") and Enum.5.
:::

As chapter 6 showed, `-Wswitch` warns when a `switch` over an enum class misses
an enumerator, as long as there's no `default`. That's how you get Zig-style
exhaustiveness checking for enums.

## `std::variant`

A `std::variant<A, B, C>` holds exactly one value, of type `A`, `B` or `C`,
and knows which:

```cpp
#include <cstdint>
#include <numbers>
#include <print>
#include <string>
#include <utility>
#include <variant>
#include <vector>
enum class Suit : std::uint8_t { clubs, diamonds, hearts, spades };
enum class Opcode : std::uint8_t { nop = 0x00, load = 0x10, store = 0x11, halt = 0xff };
struct Circle { double r; };
struct Rect { double w, h; };
struct Point {};
using Shape = std::variant<Circle, Rect, Point>;
template <typename... Fs> struct overloaded : Fs... { using Fs::operator()...; };
double area(const Shape& s)
{
    return std::visit(overloaded{
        [](const Circle& c) { return std::numbers::pi * c.r * c.r; },
        [](const Rect& r) { return r.w * r.h; },
        [](const Point&) { return 0.0; },
    }, s);
}
int main()
{
    Suit s = Suit::hearts;
    std::println("{} {}", std::to_underlying(s), sizeof(Suit));
    auto op = static_cast<Opcode>(0x11);
    std::println("{} {}", op == Opcode::store, std::to_underlying(Opcode::halt));
    std::vector<Shape> shapes{Circle{1}, Rect{2, 3}, Point{}};
    for (const auto& sh : shapes) std::println("{} {:.2f}", sh.index(), area(sh));
    Shape x = Rect{1, 1};
    std::println("{} {}", std::holds_alternative<Rect>(x), std::get_if<Circle>(&x) == nullptr);
    x = Circle{2};
    if (auto* c = std::get_if<Circle>(&x)) std::println("circle r={}", c->r);
    std::println("{}", sizeof(Shape));
    try { (void)std::get<Rect>(x); } catch (const std::bad_variant_access& e) { std::println("bad access: {}", e.what()); }
    using enum Suit;
    std::println("{}", std::to_underlying(spades));
}
```

```
2 1
true 255
0 3.14
1 6.00
2 0.00
true true
circle r=2
24
bad access: std::get: wrong index for variant
3
```

Each alternative is an ordinary struct with its own data; the variant stores
one of them plus an index saying which. `sizeof(Shape)` is 24: the largest
alternative (`Rect`, 16 bytes) plus the index, rounded up for alignment, like
Zig's tagged unions.

### Getting at the value

| Operation | Does |
|---|---|
| `v.index()` | which alternative (0, 1, 2, ...) |
| `std::holds_alternative<T>(v)` | is it a `T`? |
| `std::get_if<T>(&v)` | a `T*`, or `nullptr` if it isn't a `T` |
| `std::get<T>(v)` | the `T`, or throws `std::bad_variant_access` |
| `v = Circle{2};` | change which alternative it holds |
| `std::visit(f, v)` | call `f` with the current alternative |

`std::get_if` in an `if` with an initializer is the way to handle one
alternative:

```cpp-frag
if (auto* c = std::get_if<Circle>(&shape)) {
    std::println("circle of radius {}", c->r);
}
```

### `std::visit`: handling every alternative

`std::visit(f, v)` calls `f` with whatever `v` holds, with the right type. To
give a different lambda for each alternative, the usual trick is the
`overloaded` helper, three lines you copy into a header once:

```cpp-frag
template <typename... Fs>
struct overloaded : Fs... {
    using Fs::operator()...;
};
```

It builds one function object that inherits the call operators of all the
lambdas you give it (a variadic template, chapter 19; you don't need to
understand it to use it). Then:

```cpp-frag
double area(const Shape& s)
{
    return std::visit(overloaded{
        [](const Circle& c) { return std::numbers::pi * c.r * c.r; },
        [](const Rect& r) { return r.w * r.h; },
        [](const Point&) { return 0.0; },
    }, s);
}
```

And here's the payoff: **the visit must handle every alternative**. Leave out
the `Point` lambda and it doesn't compile. The error is ugly (it comes from
inside the standard library):

```
error: no type named 'type' in 'struct std::invoke_result<main()::<lambda(A)>, B&>'
```

but it's a compile error, which is the point. Add an alternative to `Shape` and
every `visit` that doesn't handle it stops compiling, as with Zig's switches.

:::good Model "one of these, each with its own data" as a variant, not a tag plus fields.
```cpp-avoid
struct Event {
    enum Kind { key, click, resize } kind;
    char key_code;        // only for key
    int x, y;             // only for click
    int width, height;    // only for resize
};
```
```cpp-prefer
struct Key { char code; };
struct Click { int x, y; };
struct Resize { int width, height; };
using Event = std::variant<Key, Click, Resize>;
```
The struct version can hold nonsense combinations and makes every reader
remember which fields go with which kind. The variant can only hold valid
alternatives, and `std::visit` checks every case is handled. Core Guidelines C.181
("Avoid 'naked' unions") and C.182.
:::

### `std::monostate`

A variant is never empty (except in one corner case after an exception during
assignment). If you need a "nothing yet" alternative, put `std::monostate`, an
empty type, first: `std::variant<std::monostate, int, std::string>` default
constructs to `monostate`. Often `std::optional<std::variant<...>>` says it more
clearly.

## Variant or virtual functions?

Chapter 25 covers the other way to model alternatives: a base class with
virtual functions, and a derived class per alternative. The choice is the same
as Zig's tagged unions versus interfaces:

| Situation | Use |
|---|---|
| You know all the alternatives; operations are added often | `std::variant` and `std::visit` |
| Others need to add alternatives without changing your code | a base class with virtual functions |
| Alternatives are named choices without data | `enum class` |

Variants are values (copyable, no heap allocation), and visiting is fast.
Virtual functions need pointers or references and usually heap allocation,
but are open to extension.

:::std
Professional C++ uses `enum class` with an explicit underlying type where size
matters, converts with `std::to_underlying` and `static_cast` only at
boundaries, and leaves `default` out of switches over enums. Closed sets of
alternatives with data are `std::variant`s handled with `std::visit` and an
`overloaded` helper. Core Guidelines Enum.1–Enum.8, C.181–C.182.
:::

## Summary

- `enum class` names are scoped, don't convert to integers implicitly, and can
  have a chosen underlying type; `std::to_underlying` and `static_cast` convert
  explicitly; values from outside need validating.
- `std::variant<A, B, C>` holds exactly one alternative and its index; size is
  the largest alternative plus the index.
- Access with `index`, `holds_alternative`, `get_if` (pointer or null) and `get`
  (throws).
- `std::visit` with `overloaded{lambdas...}` handles every alternative and fails
  to compile if one is missing.
- Variants for closed sets of alternatives; virtual functions for open sets;
  enum classes for data-free choices.

## Exercises & Projects

### Drills

- Assign an `enum class` value to an `int` and read the error; fix it with `std::to_underlying`.
- Use an enumerator without its scope and read the suggestion.
- `static_cast<Suit>(42)` and print the result's underlying value.
- Print `sizeof` of `std::variant<char, int>`, `std::variant<int, double>` and `std::variant<int, std::string>`.
- Leave a lambda out of a `std::visit` and find the useful line in the error.
- `std::get` the wrong alternative and catch `std::bad_variant_access`.

### Exercises

Test-first.

1. `enum class Direction { north, east, south, west }` with `turn_right`, `opposite` and a formatter (chapter 15), with switches that have no `default`.
2. `std::optional<Opcode> decode_opcode(std::uint8_t byte)` that validates with a switch and returns `std::nullopt` for unknown bytes.
3. A `Token = std::variant<Number, Identifier, Plus, Minus, LParen, RParen>` and a `to_string(const Token&)` with `std::visit`.
4. Add `perimeter(const Shape&)` and a `Triangle` alternative to the chapter's shapes; notice which code the compiler makes you update.
5. A `Result` variant `std::variant<int, std::string>` (value or error message) and a function that sums a vector of them, skipping errors. Then read ahead to chapter 17's `std::expected` and compare.

### ⭐ Project: jsonvalue, a JSON value type

- **Time:** 2 sessions.
- **Roadmap:** #10, the JSON parser: this chapter builds the value type and the writer; chapter 17 adds the parser with `std::expected`.
- **Teaches:** a recursive `std::variant`, `std::visit` with `overloaded`, enum classes, escaping strings, a formatter, value semantics for a tree.
- **MVP:**
  - `class Json` wrapping `std::variant<std::nullptr_t, bool, double, std::string, Array, Object>`, where `Array = std::vector<Json>` and `Object = std::vector<std::pair<std::string, Json>>` (insertion order kept).
  - Constructors from `nullptr`, `bool`, numbers, strings, and initializer lists for arrays; `kind()` returning an `enum class Kind`; accessors `as_number()`, `as_string()` and so on that throw on the wrong kind; `operator[]` for object keys and array indexes.
  - `std::string to_string(int indent = 0) const`, producing valid JSON with escaped strings, compact or pretty-printed.
  - `operator==` comparing values (defaulted, if the variant allows).
- **Build it step by step:**
  1. Create the project with `play new cpp jsonvalue` with tests. *Check: `play test jsonvalue` runs.*
  2. Declare `Json` with its variant member. `std::vector<Json>` inside `Json` is allowed even though `Json` is incomplete at that point (since C++17); check that it compiles. Watch two overload traps: with only `Json(bool)` and `Json(std::string)`, `"text"` (a `const char*`) picks `bool`, because a pointer-to-`bool` conversion is built in and beats the user-defined conversion to `std::string`, so add a `Json(const char*)` constructor; and with `Json(bool)` and `Json(double)`, `Json j = 3;` is ambiguous, so add `Json(int)` too. *Check: `Json j = 3;`, `Json j = 3.0;` and `Json k = "text";` construct the number, number and string alternatives (test with `kind()` in the next step, or `index()` for now).*
  3. Write `kind()` with `std::visit` and an `enum class Kind`, and the throwing accessors. *Check: `as_string()` on a number throws `std::runtime_error` naming both kinds.*
  4. Write `to_string` for scalars with string escaping (`"`, `\`, control characters as `\u00XX`). *Check: tests for each escape; numbers print without trailing zeros (`std::format("{}", d)`).*
  5. Add arrays and objects, compact first, then indented. *Check: a nested value prints as JSON that `python3 -m json.tool` accepts.*
  6. Add `operator[]` for objects (finding a key, throwing if missing) and arrays, and `==`. *Check: build a document by hand and read nested values back.*
  7. Add a `std::formatter<Json>` that uses `to_string()`. *Check: `std::println("{}", doc)` prints it.*
- **Extensions:**
  - `Object` as `std::map<std::string, Json>` instead, and compare (ordering, lookup speed, duplicate keys).
  - Integers as a separate alternative (`std::int64_t`) so large integers survive round trips exactly.
- **Done when:** every kind round-trips through `to_string` into valid JSON, wrong-kind access throws with a clear message, `std::visit` is exhaustive everywhere, and the type is ready for chapter 17's parser.
