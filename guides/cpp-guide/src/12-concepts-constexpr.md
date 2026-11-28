# Concepts, `constexpr`, and Compile-Time Programming

Last chapter ended with a complaint: templates accept anything, and when you
pass the wrong type the error appears deep inside the template. This chapter
fixes that with **concepts**, and then shows how much of your program can run
*inside the compiler*.

## Concepts: named requirements

```cpp
#include <concepts>
#include <print>

template <typename T>
concept Numeric = std::integral<T> || std::floating_point<T>;

template <Numeric T>
T square(T x) { return x * x; }

int main()
{
    std::println("{} {}", square(7), square(1.5));
    // square("hi");   // error: constraints not satisfied: Numeric<const char*> is false
}
```

A concept is a compile-time predicate on types. Writing `template <Numeric T>`
means "only instantiate this for types where `Numeric<T>` is true". Pass a
`const char *` and the error says, in one line, *which requirement failed*,
instead of failing on `x * x` somewhere inside.

The standard library ships many: `std::integral`, `std::floating_point`,
`std::same_as<T, U>`, `std::convertible_to`, `std::copyable`,
`std::totally_ordered`, `std::invocable<F, Args...>`, and range concepts like
`std::ranges::range`.

## `requires` expressions: define your own

You can require that certain *expressions* compile:

```cpp
#include <concepts>
#include <print>
#include <string>

template <typename T>
concept Shape = requires(const T &s) {
    { s.area() } -> std::convertible_to<double>;
    { s.name() } -> std::convertible_to<std::string>;
};

struct Circle { double r; double area() const { return 3.14159 * r * r; }
                std::string name() const { return "circle"; } };
struct Square { double a; double area() const { return a * a; }
                std::string name() const { return "square"; } };

void describe(const Shape auto &s)      // abbreviated template syntax
{
    std::println("{} with area {:.2f}", s.name(), s.area());
}

int main()
{
    describe(Circle{1});
    describe(Square{2});
}
```

`const Shape auto &s` is shorthand for a template with a constrained
parameter. Note what just happened: **two unrelated types, one function, no
inheritance, no virtual functions**. This is "static polymorphism", and it's
the compile-time cousin of what chapter 16 does at runtime. (Rust traits and
Zig's `anytype` + comptime checks are the same idea, as you'll see.)

## `constexpr` everything

Chapter 3 introduced `constexpr` functions. Since C++20, an enormous amount of
the language works at compile time: loops, `if`, local variables, even
`std::vector` and `std::string` (as long as they're freed before compile-time
evaluation ends).

```cpp
#include <array>
#include <cstdint>
#include <print>

constexpr std::array<std::uint32_t, 256> make_crc_table()
{
    std::array<std::uint32_t, 256> t{};
    for (std::uint32_t i = 0; i < 256; ++i) {
        std::uint32_t c = i;
        for (int k = 0; k < 8; ++k)
            c = (c & 1) ? 0xEDB88320u ^ (c >> 1) : c >> 1;
        t[i] = c;
    }
    return t;
}

constexpr auto crc_table = make_crc_table();     // computed while compiling

constexpr std::uint32_t crc32(const char *s, std::size_t n)
{
    std::uint32_t c = 0xFFFFFFFFu;
    for (std::size_t i = 0; i < n; ++i)
        c = crc_table[(c ^ static_cast<unsigned char>(s[i])) & 0xFF] ^ (c >> 8);
    return c ^ 0xFFFFFFFFu;
}

static_assert(crc32("123456789", 9) == 0xCBF43926u);   // the standard check value

int main()
{
    std::println("{:08x}", crc32("hello", 5));
}
```

That CRC table, which in C you'd either compute at startup or paste in as
256 magic numbers, is built by the compiler and baked into the binary. And
the `static_assert` proves the implementation is correct *before the program
exists*. (CRC32 shows up in PNG and zip; you'll use this in the PNG decoder.)

## `consteval` and `if constexpr`

- `consteval` functions **must** run at compile time (an "immediate function").
  Good for things that should never cost runtime, like compile-time format
  string checking (which is exactly how `std::println` checks your `{}`s).
- `if constexpr (cond)` picks a branch at compile time; the discarded branch
  isn't even instantiated. That lets one template handle different types
  differently:

```cpp
#include <print>
#include <string>
#include <type_traits>

template <typename T>
std::string describe(const T &v)
{
    if constexpr (std::is_integral_v<T>)
        return "integer " + std::to_string(v);
    else if constexpr (std::is_floating_point_v<T>)
        return "float " + std::to_string(v);
    else
        return "something else";
}

int main()
{
    std::println("{} | {} | {}", describe(4), describe(2.5), describe("x"));
}
```

## Type traits

`<type_traits>` is a library of compile-time questions and transformations:
`std::is_integral_v<T>`, `std::is_trivially_copyable_v<T>` (can I `memcpy`
it?), `std::remove_reference_t<T>`, `std::make_unsigned_t<T>`... They're how
generic code adapts to its types. You'll mostly read them, occasionally use
them in `if constexpr` and `static_assert`.

:::why
Compile-time computation moves work and *checks* from runtime to build time.
In embedded and systems code, the roadmap's main territory, that means smaller,
faster binaries and bugs caught before flashing hardware. Being able to say "if it compiles,
the lookup table is right" is very valuable.
:::

## Exercises & Projects

### Drills

- Call `square("hi")` and compare the error to calling the unconstrained `max_of` with a bad type from chapter 11.
- Write `concept Printable = requires(T v) { std::format("{}", v); };` and test it with `static_assert` on `int`, `std::string`, and a struct without a formatter.
- Remove `const` from `Circle::area` and see `describe` reject it. Why?
- Break the CRC table generator (change one constant) and watch the `static_assert` fail.
- Use `if constexpr` with `std::is_pointer_v<T>` to print a pointer's pointee or a value.

### Exercises

1. Write `concept Container` requiring `begin()`, `end()`, `size()`, and a `value_type`; constrain a generic `print_container`.
2. Make your `Vec<T>` (chapter 11) require `std::movable<T>` and see what error you get for `Vec<std::mutex>`.
3. Generate a compile-time sine table (`constexpr` Taylor series, 256 entries, fixed-point `int16_t`) and `static_assert` a few values within tolerance. (Embedded audio does exactly this.)
4. Write `consteval int parse_binary(const char *s)` so `parse_binary("1011")` is 11 and `parse_binary("1021")` fails to compile.
5. Write a compile-time `is_prime` and generate a `std::array` of the first 100 primes as a `constexpr` variable.

### ⭐ Project: Units, dimensional analysis in the type system

- **Time:** 1 week.
- **Roadmap:** Stage 3 fun-track; pairs with the N-body sim (§12.2) and any physics project. A rare and memorable thing to show: NASA's Mars Climate Orbiter was lost to a unit error.
- **Teaches:** non-type template parameters, operator templates, concepts, `constexpr`.
- **MVP:**
  - `template <int M, int L, int T> struct Quantity { double value; };`, where the parameters are the exponents of mass, length and time.
  - `+`/`-` only compile for identical dimensions; `*`/`/` add/subtract exponents (`Quantity<M1+M2, L1+L2, T1+T2>`).
  - Aliases `Meters`, `Seconds`, `Kilograms`, `Newtons`, `MetersPerSecond`; user-defined literals `5.0_m`, `2.0_s` (look up `operator""`).
  - `static_assert` tests: `Meters{} / Seconds{}` is `MetersPerSecond`; `Meters + Seconds` is a compile error. Prove the negative case with a concept: `template <class A, class B> concept Addable = requires(A a, B b) { a + b; };` then `static_assert(!Addable<Meters, Seconds>);`. (A bare `requires` expression outside a template doesn't work for this: an invalid expression there makes the program ill-formed instead of evaluating to `false`.)
- **Extensions:**
  - A formatter that prints `9.81 m·s⁻²`.
  - Add current, temperature; compile-time prefixes (`_km`, `_ms`).
  - Use it in a projectile simulation and show the generated assembly is identical to plain `double`s (`g++ -O2 -S`).
- **Done when:**
  - Zero runtime overhead demonstrated by assembly comparison in the README.
  - A "this must not compile" section in the README with three examples and the error messages.
