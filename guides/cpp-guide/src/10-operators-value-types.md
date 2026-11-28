# Operator Overloading and Value Types

Your `Rational` from chapter 6 works, but using it is clunky:

```cpp-frag
Rational r = a.add(b.mul(c)).sub(d);   // what
```

You want `a + b * c - d`. C++ lets you define what operators mean for your
types. Used well, it makes your types feel built-in. Used badly, it's how
people end up with `<<` meaning "print" (oh wait, that one's in the standard
library).

## Operators are functions with funny names

`a + b` on class types calls `operator+(a, b)` (or `a.operator+(b)`). That's
it. You write a function named `operator+`:

```cpp
#include <cmath>
#include <print>

struct Vec2 {
    double x{}, y{};

    Vec2 &operator+=(Vec2 o) { x += o.x; y += o.y; return *this; }
    Vec2 &operator*=(double s) { x *= s; y *= s; return *this; }
    double length() const { return std::sqrt(x * x + y * y); }

    friend Vec2 operator+(Vec2 a, Vec2 b) { return a += b; }
    friend Vec2 operator-(Vec2 a, Vec2 b) { return {a.x - b.x, a.y - b.y}; }
    friend Vec2 operator*(Vec2 v, double s) { return v *= s; }
    friend Vec2 operator*(double s, Vec2 v) { return v *= s; }
    friend Vec2 operator-(Vec2 v) { return {-v.x, -v.y}; }       // unary minus
    friend bool operator==(Vec2, Vec2) = default;                  // memberwise ==
};

int main()
{
    Vec2 pos{1, 2}, vel{0.5, -1};
    double dt = 0.1;
    pos += vel * dt;
    Vec2 back = -(pos - Vec2{1, 2}) * 2.0;
    std::println("pos=({:.2f},{:.2f}) back=({:.2f},{:.2f}) |vel|={:.3f}",
                 pos.x, pos.y, back.x, back.y, vel.length());
    std::println("{}", Vec2{1, 1} == Vec2{1, 1});
}
```

The pattern to copy:

1. Implement the **compound** operators (`+=`, `*=`) as members; they modify
   `*this` and return `*this` by reference.
2. Implement the **binary** operators (`+`, `*`) as `friend` free functions in
   terms of the compound ones. Free functions let `2.0 * v` work as well as
   `v * 2.0`, because a member can't put your type on the right.

`friend` inside a class body defines a free function that can see private
members. Here it's mainly a convenient place to put them.

## Comparisons: the spaceship

C++20 added `operator<=>` ("spaceship"), which gives you all six comparisons
from one function. For memberwise comparison, just default it:

```cpp
#include <compare>
#include <print>
#include <string>

struct Version {
    int major, minor, patch;
    auto operator<=>(const Version &) const = default;   // lexicographic by member order
    bool operator==(const Version &) const = default;
};

int main()
{
    Version a{1, 4, 2}, b{1, 10, 0};
    std::println("{} {} {}", a < b, a == b, a >= b);   // true false false
}
```

When the "natural" ordering isn't memberwise (like `Rational`: compare
`a/b < c/d` as `a*d < c*b`), write it yourself:

```cpp-frag
std::strong_ordering operator<=>(const Rational &o) const
{
    return num_ * o.den_ <=> o.num_ * den_;     // dens are positive by invariant
}
bool operator==(const Rational &) const = default;  // OK: always normalized
```

Notice how the invariant (lowest terms, positive denominator) makes both of
these *correct*. Good invariants make operators easy.

## Printing your types

To use your type with `std::println("{}", r)`, specialize `std::formatter`.
The simplest way is to inherit from the string formatter:

```cpp
#include <format>
#include <print>
#include <string>

struct Point { int x, y; };

template <>
struct std::formatter<Point> : std::formatter<std::string> {
    auto format(const Point &p, std::format_context &ctx) const
    {
        return std::formatter<std::string>::format(std::format("({}, {})", p.x, p.y), ctx);
    }
};

int main()
{
    std::println("p = {}, padded = [{:>10}]", Point{3, 4}, Point{1, 2});
}
```

(The older way, `std::ostream &operator<<(std::ostream &, const Point &)`, is
what `std::cout << p` uses. You'll see it in every older codebase. Both are
fine to know.)

## The other operators

| Operator | Typical use | Note |
|---|---|---|
| `operator[]` | containers, matrices | provide `const` and non-`const` versions |
| `operator()` | function objects, deleters, comparators | you used it in chapter 9's `FileCloser` |
| `operator bool` | "is this valid?" | make it `explicit operator bool()` |
| `operator<<` / `>>` | streams | or bit shifts for bitsets |
| `operator->`, `operator*` | smart-pointer-likes, iterators | |
| `++`, `--` | iterators, counters | `T &operator++()` prefix, `T operator++(int)` postfix |

C++23 even allows multi-argument `operator[]`, so `m[r, c]` works for your
`Matrix`.

## Value types

A **value type** is one that behaves like an `int`: copying gives an
independent copy, `==` compares contents, it can live on the stack, in
vectors, in maps. `std::string`, `Vec2`, `Rational`, `Version` are all value
types. Most of your types should be value types. They're easy to reason
about (no aliasing surprises), easy to test (construct, operate, compare),
and they work with every standard algorithm.

:::tip
**The principle of least astonishment:** an operator should do what it does
for `int`. `+` shouldn't modify its operands. `==` should be symmetric and
consistent with `<=>`. If you have to explain what `*` means for your type,
it should be a named function instead (`dot()`, `cross()`).
:::

## Exercises & Projects

### Drills

- Make `operator*` for `Vec2` a member instead of a friend; try `2.0 * v`. Read the error. Put it back.
- Write `operator+` that modifies its left argument "for speed" and find a test that breaks.
- Default `<=>` on a struct `{std::string name; int age;}` and sort a vector of them. Which member wins?
- Write a formatter for `Vec2` and print with `{:>20}`.
- Implement both prefix and postfix `++` on a `Counter`; print which one runs for `++c` and `c++`.

### Exercises

1. Give `Rational` (chapter 6) the full set: `+ - * /` (and compound forms), unary `-`, `<=>`, `==`, and a formatter. Rewrite its tests with operators.
2. Write `struct Vec3` with `+ - * /`, `dot`, `cross`, `length`, `normalized`. You'll reuse it verbatim in the ray tracer (chapter 18). Make every operation `constexpr` and `static_assert` a few.
3. Write `class Matrix2D` with `operator[](r, c)` (C++23) and `operator*` for matrix multiplication; check dimensions.
4. Write `class Bitset64` with `operator[]` (read), `set/reset/flip`, `&`, `|`, `^`, `~`, `<<`, `>>`, `count()`. Compare behaviour with `std::bitset<64>`.
5. Write `struct Money` storing cents in `std::int64_t`; `+`, `-`, `* int`, comparison, formatting as `$1,234.56`. Explain in a comment why it isn't `double`.

### ⭐ Project: BigInt, arbitrary-precision integers

- **Time:** 1–2 weeks.
- **Roadmap:** feeds Weird Shelf "Deep-zoom Mandelbrot" (§12.3) and any crypto toys (RSA demo). A rare, interview-friendly showcase of operators and algorithms together.
- **Teaches:** value-type design, operator overloading, `<=>`, formatting, schoolbook algorithms.
- **MVP:**
  - `class BigInt` storing sign + magnitude in base 10⁹ (or 2³²) limbs in a `std::vector<std::uint32_t>`.
  - Construct from `long long` and from decimal string; `to_string()`; formatter support.
  - `+ - *` and comparison; normalization invariant (no leading zero limbs; zero is never negative).
- **Extensions:**
  - Division and modulo (Knuth's Algorithm D, or long division in base 10⁹ for a simpler first cut).
  - Karatsuba multiplication above a threshold; measure the crossover point.
  - `pow_mod`, then a toy RSA: generate keys with Miller–Rabin, encrypt a message.
  - Compute 1000! and the 10,000th Fibonacci number; check digits against Python.
- **Done when:**
  - A randomized test compares 10,000 random operations against Python's integers (generate test vectors with a tiny Python script; your C++ reads them).
  - 1000! computes in under a second at `-O2`.
  - README: representation diagram, complexity of each operation, benchmark table.
