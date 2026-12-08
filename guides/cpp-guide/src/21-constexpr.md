# `constexpr` and Compile-Time Programming

## What to expect from this chapter

C does work at compile time with the preprocessor, a separate language that
knows nothing about types. Zig does it with `comptime`: ordinary code run by
the compiler. Modern C++ is close to Zig here. A `constexpr` function is
ordinary C++ that the compiler *can* run while compiling, and since C++20 that
includes loops, `std::vector`, `std::string` and most of the language. Add
`consteval` (must run at compile time), `constinit` (must be initialized at
compile time), `if constexpr` (choose code at compile time) and type traits
(ask questions about types), and you can build lookup tables, validate
constants, and generate specialized code without a single macro.

## Computing at compile time

```cpp
#include <array>
#include <cstdint>
#include <print>
#include <string>
#include <string_view>
#include <type_traits>
#include <vector>
constexpr std::array<std::uint32_t, 256> make_crc_table()
{
    std::array<std::uint32_t, 256> table{};
    for (std::uint32_t i = 0; i < 256; ++i) {
        std::uint32_t c = i;
        for (int k = 0; k < 8; ++k) c = (c & 1) ? 0xEDB88320u ^ (c >> 1) : c >> 1;
        table[i] = c;
    }
    return table;
}
constexpr auto crc_table = make_crc_table();
constexpr std::uint32_t crc32(std::string_view data)
{
    std::uint32_t c = 0xFFFFFFFFu;
    for (unsigned char b : data) c = crc_table[(c ^ b) & 0xFFu] ^ (c >> 8);
    return c ^ 0xFFFFFFFFu;
}
static_assert(crc32("123456789") == 0xCBF43926u);
consteval int square(int x) { return x * x; }
constexpr int count_primes_below(int n)
{
    std::vector<bool> sieve(static_cast<std::size_t>(n), true);
    int count = 0;
    for (int i = 2; i < n; ++i) {
        if (!sieve[static_cast<std::size_t>(i)]) continue;
        ++count;
        for (int j = i * i; j < n; j += i) sieve[static_cast<std::size_t>(j)] = false;
    }
    return count;
}
static_assert(count_primes_below(100) == 25);
template <typename T>
std::string describe(T x)
{
    if constexpr (std::is_integral_v<T>) return std::to_string(x) + " (integer)";
    else if constexpr (std::is_floating_point_v<T>) return std::to_string(x) + " (float)";
    else return std::string{x} + " (text)";
}
constinit int counter = square(4);
int main()
{
    std::println("{:#x} {:#x}", crc32("hello"), crc_table[1]);
    std::println("{} {}", square(12), counter);
    std::println("{} | {} | {}", describe(42), describe(2.5), describe("hi"));
    std::println("{}", count_primes_below(1000));
}
```

```
0x3610a686 0x77073096
144 16
42 (integer) | 2.500000 (float) | hi (text)
168
```

The CRC-32 table (the same one the Zig book built with `comptime`) is computed
by `make_crc_table()`, an ordinary function with loops, marked `constexpr`.
Because `crc_table` is a `constexpr` variable, the compiler must evaluate the
call while compiling, and the program contains the 256 numbers, not the code
that computed them. `static_assert(crc32("123456789") == 0xCBF43926u);` then
runs the checksum itself in the compiler, against the standard check value: a
test that costs nothing at runtime.

## `constexpr`, `consteval` and `constinit`

| Keyword | On | Means |
|---|---|---|
| `constexpr` | a variable | must be computed at compile time; it's `const` |
| `constexpr` | a function | *may* run at compile time, when called in a constant context with constant arguments; otherwise runs normally |
| `consteval` | a function | *must* run at compile time ("immediate function") |
| `constinit` | a variable | must be initialized at compile time, but may change later |

A `constexpr` function is used both ways: `crc32("hello")` in `main` runs at
runtime (or is folded by the optimizer), `crc32("123456789")` in a
`static_assert` runs in the compiler. One function, no duplication.

A `consteval` function can only be called with constant arguments:

```cpp-err
consteval int square(int x) { return x * x; }

int main(int argc, char**) { return square(argc); }
```

```
error: call to consteval function 'square(argc)' is not a constant expression
error: 'argc' is not a constant expression
```

Use it when computing at runtime would be a mistake, for example a function
that validates a format string (that's how `std::format`'s compile-time checks
work: `std::format_string`'s constructor is `consteval`).

`constinit` solves an old C++ problem: global variables initialized by running
code at startup, in an unspecified order across files (the "static
initialization order fiasco"). A `constinit` global is guaranteed to be
initialized before the program starts, or the build fails.

## Undefined behavior is an error at compile time

Code evaluated at compile time is checked for undefined behavior, and any is a
compile error:

```cpp-err
constexpr int f(int n)
{
    int a[3]{};
    return a[n];
}

static_assert(f(3) == 0);

int main() {}
```

```
error: non-constant condition for static assertion
error: array subscript value '3' is outside the bounds of array 'a' of type 'int [3]'
```

Out-of-bounds access, signed overflow (chapter 7's `factorial(25)`), reading an
uninitialized variable, all become errors. That makes `static_assert` tests of
`constexpr` functions surprisingly strong: they run your code in a checker that
catches what sanitizers catch at runtime.

## Allocation at compile time

Since C++20, `constexpr` functions can use `std::vector` and `std::string`, as
`count_primes_below` does with its sieve. The rule is that compile-time
allocations must be freed before the evaluation finishes ("transient
allocation"). So this doesn't compile:

```cpp-frag
constexpr std::vector<int> v{1, 2};
// error: ... is not a constant expression because it refers to a result of 'operator new'
```

Compute with a vector inside the function, and return a `std::array` (fixed size)
or a single value.

## `if constexpr`

`if constexpr (condition)` chooses a branch at compile time, and the branch not
taken isn't compiled for that instantiation:

```cpp-frag
template <typename T>
std::string describe(T x)
{
    if constexpr (std::is_integral_v<T>) return std::to_string(x) + " (integer)";
    else if constexpr (std::is_floating_point_v<T>) return std::to_string(x) + " (float)";
    else return std::string{x} + " (text)";
}
```

For `describe("hi")`, the `std::to_string(x)` branches would not compile (there's
no `to_string` for `const char*`), and they don't need to: they're discarded.
With a plain `if`, every branch must compile for every `T`. That's the same as
Zig's comptime `if` on a type, and it's one of the two main tools (with concept
overloading, chapter 20) for generic code that differs by type.

## Type traits

`<type_traits>` answers questions about types at compile time:

| Trait | Question |
|---|---|
| `std::is_integral_v<T>`, `std::is_floating_point_v<T>` | what kind of number? |
| `std::is_same_v<T, U>` | the same type? |
| `std::is_trivially_copyable_v<T>` | can it be copied with `memcpy`? |
| `std::is_nothrow_move_constructible_v<T>` | is moving `noexcept`? (chapter 13) |
| `std::remove_cvref_t<T>` | `T` without `const`, `volatile` and `&` |
| `std::underlying_type_t<E>` | an enum's integer type |
| `std::conditional_t<cond, A, B>` | `A` if `cond`, else `B` |

The `_v` versions are `bool` constants and the `_t` versions are types. Most of
what used to need traits is now clearer with concepts (`std::integral<T>` is
`std::is_integral_v<T>` as a concept), but traits are what `if constexpr` and
`static_assert` usually test.

:::good Replace macros and runtime initialization with `constexpr`.
```cpp-avoid
#define KB(n) ((n) * 1024)
static std::uint32_t crc_table[256];
void init_crc_table() { ... }   // must be called before first use, once
```
```cpp-prefer
constexpr std::size_t kb(std::size_t n) { return n * 1024; }
constexpr auto crc_table = make_crc_table();   // computed by the compiler
```
A `constexpr` function is type-checked, scoped, debuggable and testable with
`static_assert`. A `constexpr` table can't be used before it's initialized,
because it's initialized before the program exists. Core Guidelines Con.5 ("Use
`constexpr` for values that can be computed at compile time"), F.4, ES.31.
:::

:::good Test `constexpr` functions with `static_assert`.
```cpp-avoid
// tests only at runtime, so UB in the function shows only under a sanitizer
```
```cpp-prefer
static_assert(crc32("") == 0);
static_assert(crc32("123456789") == 0xCBF43926u);
static_assert(count_primes_below(100) == 25);
```
Compile-time tests run on every build, can't be skipped, and run in an
evaluator that rejects undefined behavior. Keep runtime tests too, for the
values only known at runtime. Core Guidelines P.5: "Prefer compile-time
checking to run-time checking."
:::

:::watch
As with Zig's comptime, it's possible to move too much to compile time. A
256-entry table is a good trade; generating megabytes of data at compile time
makes builds slow and binaries big, and compile-time evaluation has limits
(GCC's are set with `-fconstexpr-ops-limit` and `-fconstexpr-loop-limit`; the
GCC manual lists the defaults). Compute what
must be known at compile time, and small tables.
:::

:::std
Modern C++ uses `constexpr` for constants and pure functions wherever possible,
`consteval` for functions that must not run at runtime, `constinit` for globals
that must not be dynamically initialized, `if constexpr` and concepts instead of
SFINAE tricks, and `static_assert` tests alongside runtime tests. Lookup tables
are `constexpr` arrays built by `constexpr` functions.
:::

## Summary

- `constexpr` functions are ordinary code the compiler can run; `constexpr`
  variables force it.
- `consteval`: must run at compile time. `constinit`: initialized at compile
  time, mutable afterwards.
- Undefined behavior during constant evaluation is a compile error, which makes
  `static_assert` tests strong.
- Compile-time code can use `std::vector` and `std::string`, but allocations
  must be freed before the evaluation ends.
- `if constexpr` discards the untaken branch per instantiation; type traits
  (`std::is_integral_v`, ...) ask questions about types.
- Build lookup tables at compile time; replace function-like macros with
  `constexpr` functions.

## Exercises & Projects

### Drills

- Call a `consteval` function with a runtime value and read the error.
- Index out of bounds in a `constexpr` function under `static_assert`.
- Make `count_primes_below(1'000'000)` a `static_assert` and see whether your compiler hits a limit.
- Return a `std::vector` from a `constexpr` function into a `constexpr` variable.
- Write a template with `if constexpr` and the same template with a plain `if`, and call it with a `const char*`.
- Print `std::is_trivially_copyable_v` for `int`, `std::string` and a struct of two ints.

### Exercises

1. A `constexpr` function `fibonacci(int)` with `static_assert` tests, and a `constexpr std::array` of the first 90 Fibonacci numbers.
2. A `consteval` function that validates a hexadecimal colour string like `"#ff8800"` and returns an `std::uint32_t`, so that `color("#zz0000")` is a compile error.
3. A `constexpr` `popcount_table` (`std::array<std::uint8_t, 256>`) and a `popcount32` using it, tested against `std::popcount` with `static_assert` for a few values and at runtime for many.
4. A function template `to_bytes(const T& value)` returning `std::array<std::byte, sizeof(T)>`, constrained with `std::is_trivially_copyable_v` (use `std::bit_cast`).
5. A `constexpr` sorting function for `std::array` (insertion sort), and a `static_assert` that sorting `{3, 1, 2}` gives `{1, 2, 3}`.

### ⭐ Project: units, dimensional analysis at compile time

- **Time:** 2–3 sessions.
- **Roadmap:** the "compile-time units" project from the C++ ladder; the kind of type-level checking the roadmap's simulation projects benefit from (mixing up metres and seconds becomes a compile error).
- **Teaches:** non-type template parameters, `constexpr` arithmetic on types, operators on templates, `if constexpr`, `static_assert` as the test suite, formatters for templates.
- **MVP:**
  - `template <int M, int L, int T> struct Quantity { double value; };` with dimensions mass, length and time as exponents; aliases `Mass`, `Length`, `Time`, `Velocity = Quantity<0, 1, -1>`, `Acceleration`, `Force`, `Energy`, and `Scalar = Quantity<0, 0, 0>`.
  - `+` and `-` only between identical dimensions (a compile error otherwise), `*` and `/` that add and subtract exponents, and comparisons.
  - Unit constructors `meters(5)`, `kilograms(2)`, `seconds(3)`, and user-defined literals `5.0_m`, `3.0_s`, `2.0_kg`.
  - A `std::formatter` that prints `9.81 m·s^-2` from the exponents.
  - The test suite is mostly `static_assert`: correct results, and (with a `requires` expression) that invalid combinations don't compile.
- **Build it step by step:**
  1. Create the project with `play new cpp units` with tests, everything in `units.hpp`. *Check: `play test units` runs.*
  2. Write `Quantity` and `+`/`-` for matching dimensions. *Check: `static_assert((meters(1) + meters(2)).value == 3)`; adding metres and seconds is a compile error (confirm by hand, then encode it with a concept: `template <typename A, typename B> concept Addable = requires(A a, B b) { a + b; };` and `static_assert(!Addable<Length, Time>);`).*
  3. Write `*` and `/` returning `Quantity<M1 + M2, L1 + L2, T1 + T2>`. *Check: `meters(10) / seconds(2)` has type `Velocity` (`static_assert(std::is_same_v<...>)`).*
  4. Make everything `constexpr` and add the user-defined literals (`constexpr Length operator""_m(long double v)`). *Check: `static_assert((2.0_kg * 9.81_m / (1.0_s * 1.0_s)).value > 19)`.*
  5. Write `std::formatter<Quantity<M, L, T>>` (a partial specialization) building the unit string from the exponents with `if constexpr` or loops. *Check: `std::println("{}", 2.0_kg * 9.81_m / (1.0_s * 1.0_s))` prints `19.62 kg·m·s^-2`.*
  6. Write a small physics program (a falling object's position and energy over time) using only `Quantity` types. *Check: it compiles; deliberately swapping two variables in a formula fails to compile.*
  7. Check zero overhead: compile a function adding two `Length`s and a function adding two `double`s with `-O2 -S`, and compare the assembly. *Check: identical; note it in the README.*
- **Extensions:**
  - Add more dimensions (current, temperature) and derived units (newton, joule) with their own formatting.
  - Compare with `std::chrono::duration`, which does the same for time, and with the `mp-units` library.
- **Done when:** physics formulas with the wrong units fail to compile, the arithmetic has zero runtime overhead (assembly compared), and most tests are `static_assert`s.
