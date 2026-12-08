# Operators and Value Types

## What to expect from this chapter

In C, adding two vectors is `vec2_add(a, b)`, and comparing two structs is a
function you write field by field. In C++ you can give your types the same
operators the built-in types have: `a + b`, `a == b`, `a < b`, and even make
them printable with `std::println` and usable as keys in hash maps. A type that
behaves like a number or a string, copied freely, compared by value, with
operators where they're natural, is a **value type**, and good value types are
what make C++ code read like mathematics instead of like a list of function
calls.

This chapter covers operator overloading, the `==` and `<=>` comparisons the
compiler can write for you, making a type printable with `std::formatter`, and
hashing it for `std::unordered_map`. Then it covers when not to do any of this.

## A complete small value type

Here's the whole thing in one program; the sections below take it apart:

```cpp
#include <compare>
#include <format>
#include <print>
#include <set>
#include <unordered_set>
struct Vec2 {
    double x{}, y{};
    Vec2& operator+=(Vec2 o) { x += o.x; y += o.y; return *this; }
    friend Vec2 operator+(Vec2 a, Vec2 b) { return a += b; }
    friend Vec2 operator*(double k, Vec2 v) { return {k * v.x, k * v.y}; }
    friend bool operator==(const Vec2&, const Vec2&) = default;
};
struct Version {
    int major{}, minor{}, patch{};
    auto operator<=>(const Version&) const = default;
};
template <>
struct std::formatter<Vec2> : std::formatter<double> {
    auto format(const Vec2& v, std::format_context& ctx) const
    {
        auto out = std::format_to(ctx.out(), "(");
        out = std::formatter<double>::format(v.x, ctx);
        out = std::format_to(out, ", ");
        out = std::formatter<double>::format(v.y, ctx);
        return std::format_to(out, ")");
    }
};
template <>
struct std::hash<Version> {
    std::size_t operator()(const Version& v) const noexcept
    {
        return std::hash<int>{}(v.major) ^ (std::hash<int>{}(v.minor) << 1) ^ (std::hash<int>{}(v.patch) << 2);
    }
};
int main()
{
    Vec2 a{1, 2}, b{3, 4};
    auto c = a + b;
    c += 2.0 * a;
    std::println("{} {:.2f} {}", c, c, a == Vec2{1, 2});
    Version v1{1, 2, 3}, v2{1, 10, 0};
    std::println("{} {} {}", v1 < v2, v1 == v2, v2 >= v1);
    std::set<Version> s{v2, v1};
    std::println("{}", s.begin()->minor);
    std::unordered_set<Version> u{v1, v1, v2};
    std::println("{}", u.size());
}
```

```
(6, 10) (6.00, 10.00) true
true false true
2
2
```

## Arithmetic operators

An operator is a function with a special name, `operator+`, `operator+=`, and
so on. `a + b` calls `operator+(a, b)`.

```cpp-frag
Vec2& operator+=(Vec2 o) { x += o.x; y += o.y; return *this; }
friend Vec2 operator+(Vec2 a, Vec2 b) { return a += b; }
```

The canonical pattern is to write the compound assignment `+=` as a member
(it modifies the object and returns `*this` so assignments can chain), then
write `+` in terms of it. `operator+` takes `a` by value, so it has its own copy
to modify and return. Defining one from the other keeps them consistent.

`friend` makes `operator+` a non-member function defined inside the class.
Non-member operators treat both operands symmetrically, which matters for
mixed types: `2.0 * a` needs an `operator*(double, Vec2)`, which can't be a
member of `Vec2` because the left operand is a `double`.

## Comparisons: `==` and `<=>`

Writing `==`, `!=`, `<`, `<=`, `>` and `>=` by hand is six functions to get
consistent. C++20 reduces it to at most two, and lets the compiler write them:

```cpp-frag
struct Vec2 {
    ...
    friend bool operator==(const Vec2&, const Vec2&) = default;   // compares x, then y
};

struct Version {
    int major{}, minor{}, patch{};
    auto operator<=>(const Version&) const = default;  // all six comparisons
};
```

- `= default` on `operator==` generates member-by-member equality, and the
  compiler derives `!=` from it.
- `operator<=>`, the **three-way comparison** ("spaceship") operator, returns
  whether the left side is less, equal or greater. Defaulting it compares
  members in declaration order, lexicographically, which is exactly what version
  numbers need: `1.2.3 < 1.10.0`. From it the compiler generates `<`, `<=`, `>`
  and `>=`, and a defaulted `<=>` also implies a defaulted `==`.

A type with `<=>` works in `std::set`, `std::map` and `std::ranges::sort` with
no comparison function. If the default member order isn't the comparison you
want, write `operator<=>` yourself and return
`std::strong_ordering::less`/`equal`/`greater`.

:::good Default comparisons instead of writing them.
```cpp-avoid
bool operator==(const Version& a, const Version& b) { return a.major == b.major && a.minor == b.minor; }
bool operator<(const Version& a, const Version& b) { ... }   // forgot patch; forgot the other four
```
```cpp-prefer
struct Version {
    int major{}, minor{}, patch{};
    auto operator<=>(const Version&) const = default;
};
```
Hand-written comparisons drift out of sync with the members (a field added
later and forgotten) and with each other. The defaulted versions can't. Core
Guidelines C.161 and the C++20 guidance on `<=>`.
:::

## Printing your types

`std::println("{}", v)` works for a type if there's a specialization of
`std::formatter` for it. The simplest useful one inherits from the formatter of
a member type, so it supports that type's format specs too:

```cpp-frag
template <>
struct std::formatter<Vec2> : std::formatter<double> {
    auto format(const Vec2& v, std::format_context& ctx) const
    {
        auto out = std::format_to(ctx.out(), "(");
        out = std::formatter<double>::format(v.x, ctx);
        out = std::format_to(out, ", ");
        out = std::formatter<double>::format(v.y, ctx);
        return std::format_to(out, ")");
    }
};
```

`template <>` begins a **template specialization** (chapter 19): a version of
the standard `std::formatter` template for `Vec2`. Inheriting from
`std::formatter<double>` reuses its `parse`, so `{:.2f}` is accepted and
applied to each coordinate, which is why the program printed `(6.00, 10.00)`.
`format` writes the output through `ctx.out()`, an output iterator, with
`std::format_to`.

For a quick formatter without specs, inherit from `std::formatter<std::string_view>`
and format the whole thing into a string first. Older code makes types printable
with `operator<<` for `std::ostream` (chapter 26); with `std::println`, the
formatter is the one to write.

## Hashing your types

`std::unordered_map` and `std::unordered_set` (chapter 22) need a hash for their
key type. Provide one by specializing `std::hash`:

```cpp-frag
template <>
struct std::hash<Version> {
    std::size_t operator()(const Version& v) const noexcept
    {
        return std::hash<int>{}(v.major) ^ (std::hash<int>{}(v.minor) << 1)
             ^ (std::hash<int>{}(v.patch) << 2);
    }
};
```

The hash must agree with `==`: equal values must have equal hashes. Combining
member hashes with shifts and XOR is the common quick approach; it's adequate for
small types, and libraries like Boost provide `hash_combine` for better mixing.

## Other operators

| Operator | Typical use |
|---|---|
| `operator[]` | indexing a container type (return `T&` and `const T&` overloads) |
| `operator()` | function objects (chapter 23) |
| `operator*`, `operator->` | smart pointers and iterators (chapter 24) |
| `explicit operator bool` | "is this valid?", usable in `if (x)` but not as a number |
| `operator<<` | stream output (chapter 26) |
| unary `-`, `++`, `--` | numeric and iterator types |

Some can't be overloaded at all (`.`, `::`, `?:`, `sizeof`), and some shouldn't
be: overloading `&&`, `||` or `,` loses their short-circuit and ordering rules.

:::good Overload an operator only when its meaning is obvious.
```cpp-avoid
Path p = dir + "file.txt";       // concatenation with a separator? or without?
logger << level;                 // sets the level? prints it?
```
```cpp-prefer
Vec2 v = a + b;                  // vector addition: exactly what + means
auto p = dir / "file.txt";       // std::filesystem's established convention
```
Operators are for types where they mean what a reader already expects: numbers,
vectors, matrices, strings (`+` concatenates), iterators. Anything else deserves
a named function. Core Guidelines C.160: "Define operators primarily to mimic
conventional usage."
:::

:::std
Professional C++ value types are regular: copyable, with defaulted `==` and
`<=>` where member-wise comparison is right, compound assignment as members and
binary operators as non-member friends built on them, a `std::formatter`
specialization for printing, and a `std::hash` specialization when they're used
as keys. Core Guidelines C.11 ("Make concrete types regular"), C.160–C.170.
:::

## Summary

- Operators are functions named `operator+` and so on; write `+=` as a member
  returning `*this`, and `+` as a non-member friend using it.
- `= default` generates `==` member by member, and `<=>` generates all four
  ordering comparisons lexicographically.
- Specialize `std::formatter<T>` (inheriting from a member type's formatter) to
  make a type printable with `std::println` and its format specs.
- Specialize `std::hash<T>`, consistent with `==`, to use a type as an unordered
  key.
- Overload operators only where their meaning is conventional.

## Exercises & Projects

### Drills

- Remove `= default` from `operator==` and compare two `Vec2`s.
- Put two `Version`s in a `std::set` with and without `<=>` and read the error without it.
- Print a `Vec2` with `{}`, `{:.1f}` and `{:>8}` (which ones work, and why?).
- Use a `Version` as a key in `std::unordered_map` without a hash, and read the error.
- Write `2.0 * v` with `operator*` as a member, and read the error.
- Add `explicit operator bool` to a class and use it in an `if`, then try `int n = obj;`.

### Exercises

Test-first.

1. A `Rational` class (num/den kept normalized, from chapter 11's `Fraction`) with `+ - * /`, `==` and `<=>` (written by hand: why can't it be defaulted?), and a formatter printing `3/4`.
2. A `Money` type with `+`, `-`, multiplication by an integer, `<=>`, and a formatter printing `12.34`, rejecting `Money * Money` at compile time.
3. A `Color` struct (r, g, b) with defaulted comparisons, a formatter printing `#rrggbb`, and a `std::hash`, used in an `std::unordered_set`.
4. A `Polynomial` with `+`, `*`, evaluation with `operator()`, and a formatter printing `3x^2 + 2x + 1`.
5. Give chapter 11's `Date` defaulted `<=>` (does member order give the right answer?) and a formatter.

### ⭐ Project: matrix, a value type for linear algebra

- **Time:** 2 sessions.
- **Roadmap:** the matrix and vector types behind the ray tracer (chapter 23's extension, roadmap #14b) and the particle simulation; made generic in chapter 19.
- **Teaches:** a value type with natural operators, invariants on dimensions, `operator()` and `operator[]` for access, defaulted equality, a formatter, tests with floating-point tolerances.
- **MVP:**
  - `class Matrix` with `rows`, `cols` and a `std::vector<double>` of elements; constructors for zeros, from nested initializer lists (`Matrix{{1, 2}, {3, 4}}`), and `Matrix::identity(n)`.
  - `operator()(r, c)` for access (const and non-const), `+`, `-`, `*` (matrix product, scalar product), `+=` and friends, `transpose()`, and `==` (exact) plus `approx_equal(other, tolerance)`.
  - Dimension mismatches throw `std::invalid_argument` with both shapes in the message.
  - A `std::formatter<Matrix>` that aligns columns.
- **Build it step by step:**
  1. Create the project with `play new cpp matrix` with tests. *Check: `play test matrix` runs.*
  2. Write the storage, constructors and `operator()`, with `rows * cols` elements in row-major order. For `Matrix{{1, 2}, {3, 4}}`, take a `std::initializer_list<std::initializer_list<double>> rows` (from `<initializer_list>`: the type a braced list of values becomes; it has `size()`, `begin()` and `end()` and works in a range-for). Construction from a list with ragged rows throws. *Check: tests read back every element of a 2 × 3 matrix.*
  3. Write `+=`, `-=`, then `+` and `-` from them, checking dimensions. *Check: tests for correct sums and for the exception on mismatch.*
  4. Write matrix multiplication and scalar multiplication (`2.0 * m` and `m * 2.0`). *Check: `identity(n) * m == m`, and a 2 × 3 times 3 × 2 product matches a hand calculation.*
  5. Write `transpose`, `==` and `approx_equal`. *Check: `(a * b).transpose()` approximately equals `b.transpose() * a.transpose()` for random matrices.*
  6. Write the formatter, aligning each column to its widest element. *Check: `std::println("{}", m)` prints a neat grid.*
  7. Add `determinant()` and `inverse()` with Gaussian elimination and partial pivoting, throwing on singular matrices. *Check: `m * m.inverse()` approximately equals the identity for random invertible matrices.*
- **Extensions:**
  - A fixed-size `Mat<R, C>` with dimensions checked at compile time (chapter 19).
  - Time 500 × 500 multiplication and try loop orders (i-j-k versus i-k-j); explain the difference (chapter 31).
- **Done when:** every operation is tested, dimension errors throw with useful messages, the algebraic identity tests pass for random matrices, and the type is used without any accessor calls in the tests' arithmetic.
