# Types, `auto`, `const`, and `constexpr`

Good news: all your C types are here. `int`, `double`, `char`, `unsigned`,
`int32_t` (spelled `std::int32_t` from `<cstdint>`), pointers, arrays,
structs. They work the same. This chapter is about the four things C++ adds
to the *everyday* business of declaring variables.

## `bool` is a real type

C99 bolted on `_Bool`; C++ has always had `bool` with `true` and `false`
built in. Comparisons produce `bool`. Use it.

## Brace initialization: the safe one

C++ has a bunch of ways to initialize things. Learn this one first:

```cpp
#include <print>

int main()
{
    int a{42};          // brace init
    double d{3.5};
    int zero{};         // value-initialized: 0. Never garbage.
    // int bad{3.7};    // ERROR: narrowing double -> int is refused

    int c = 3.7;        // old style: silently truncates to 3 (-Wconversion warns)
    std::println("{} {} {} {}", a, d, zero, c);
}
```

Braces refuse **narrowing conversions**: the silent "you lost data" casts that
C does without asking. `int x{};` gives you zero, not stack garbage. That
alone kills a whole class of C bugs.

:::watch
There's one famous trap: `std::vector<int> v{10};` is a vector containing
*one* element, 10. `std::vector<int> v(10);` is ten zeros. Braces prefer
"list of elements" when the type supports it. We'll meet `vector` in chapter 5;
just file this away.
:::

## `auto`: let the compiler write the type

```cpp-frag
auto n = 42;          // int
auto pi = 3.14159;    // double
auto big = 42ull;     // unsigned long long
auto name = "beej";   // const char*   (not std::string!)
```

`auto` means "the type of the initializer, exactly". It's not dynamic typing
The type is fixed at compile time; the compiler just fills it in. Use it
when the type is obvious from the right-hand side or painfully long to write
(iterator types in chapter 13 are a good example). Don't use it when the reader
needs to know the type and can't see it.

## `const`: same idea, more teeth

`const` means what it meant in C ("I promise not to modify this"), but C++
leans on it much harder, and so will you:

```cpp-frag
const int max_users = 100;      // a real constant: usable as an array size
const double tau = 6.283185307;
```

In C, `const int n = 10; int arr[n];` is a VLA (or an error). In C++, a
`const` integer initialized with a constant *is* a compile-time constant. So
**retire `#define` for constants.** `#define MAX 100` has no type, no scope,
and shows up in error messages as a mysterious `100`.

## `constexpr`: "compute this while compiling"

`constexpr` goes further: the value *must* be computable at compile time, and
functions can be `constexpr` too:

```cpp
#include <print>

constexpr long factorial(int n)
{
    long r = 1;
    for (int i = 2; i <= n; ++i) r *= i;
    return r;
}

int main()
{
    constexpr long f10 = factorial(10);   // computed by the compiler
    static_assert(factorial(5) == 120);   // checked at compile time!
    int arr[factorial(4)] = {};           // 24 elements
    std::println("{} {}", f10, sizeof arr / sizeof arr[0]);
}
```

That `static_assert` is a test that runs *in the compiler*. If you break
`factorial`, the program doesn't build. We'll go much deeper in chapter 12,
but start sprinkling `constexpr` on small pure functions now.

## Fixed-width integers and the overflow story

Same as C: `<cstdint>` gives `std::uint8_t`, `std::int64_t`, etc. And the
same rules: **signed overflow is undefined behavior; unsigned wraps.** C++ did
not fix that. UBSan (`-fsanitize=undefined`) catches it at runtime; that's why
it's in the daily-driver flags.

```cpp-frag
#include <cstdint>
#include <limits>
std::uint8_t b = 250;
b += 10;                                       // wraps to 4: fine, defined
int big = std::numeric_limits<int>::max();     // INT_MAX, the C++ way
```

`std::numeric_limits<T>` (from `<limits>`) replaces the `INT_MAX`-style
macros and works for any numeric type, including ones that don't exist yet
when you write your generic code.

## Casts with names

C has one cast, `(int)x`, and it does *anything*: convert numbers, drop
`const`, reinterpret bits. C++ splits that into named casts so you (and grep)
can see which one you meant:

| Cast | Use for |
|---|---|
| `static_cast<int>(3.7)` | ordinary conversions (numbers, `void*` → `T*`) |
| `const_cast<T*>(p)` | removing `const` (smell: almost never) |
| `reinterpret_cast<std::uint8_t*>(p)` | "treat these bytes as" (low-level, hexview!) |
| `std::bit_cast<std::uint32_t>(1.0f)` | copy the bit pattern safely (C++20, `<bit>`) |

Rule: use `static_cast` by default; if you need the others, leave a comment
saying why. Compile with `-Wold-style-cast` to catch C casts sneaking in.

:::std
C++ Core Guidelines **ES.20** "Always initialize an object" and **Con.1**
"By default, make objects immutable" are the rules behind brace
initialization and `const`-by-default. Use named casts only; `-Wold-style-cast`
and clang-tidy's `cppcoreguidelines-pro-type-cstyle-cast` enforce it.
:::

## Exercises & Projects

### Drills

- Write `int x{3.0};` and `int y{3};`. Which compiles? Why does `3.0` fail even though it's a whole number?
- Declare `auto a = 5u; auto b = 5.0f; auto c = 'x'; auto d = 5 / 2.0;` and print `sizeof` of each. Predict the types first.
- Make a `constexpr int square(int)` and `static_assert(square(7) == 49);`. Now change the assert to 50 and read the error.
- Use `std::numeric_limits` to print the min/max of `std::int8_t`, `int`, `long long`, `float`, `double`. (Careful: printing an `int8_t` with `{}` prints a number in C++23 `std::print`, but `std::cout` prints a char. Try both.)
- Print the bits of `1.0f` with `std::bit_cast<std::uint32_t>` in hex. Compare with the IEEE-754 layout on Wikipedia.

### Exercises

1. Write `constexpr bool is_prime(int n)` and use `static_assert` to check five primes and five non-primes.
2. Write a temperature table (−40 to 120 °F in steps of 10) using `constexpr` for every constant and `{:>8.2f}` formatting. No `#define` anywhere.
3. Read a number, and print it as `int8_t`, `uint8_t`, `int16_t`, `uint16_t` after `static_cast`. Explain each result for inputs 200, 300, and −1.
4. Write a function that safely adds two `int`s and reports overflow using `__builtin_add_overflow` (GCC) and again by comparing against `numeric_limits` *before* adding.
5. Build a `constexpr` lookup table: an array of the first 20 Fibonacci numbers computed by a `constexpr` function, and `static_assert` that element 19 is 4181.

### ⭐ Project: conv++ (port of roadmap #1)

- **Time:** 1–2 sessions.
- **Roadmap:** #1 Number base converter (§12, Stage 1), the same spec in C++. Put it in `src/cpp/conv` (the playground Makefile is C/Zig only; a one-file `g++` line or your own Makefile is fine).
- **Teaches:** brace init, `constexpr`, named casts, `std::print` formatting, input validation with streams.
- **MVP:**
  - Menu loop: decimal → binary / octal / hex, and back; quit.
  - Digits generated by your own loop (not `{:b}`; use `{:b}` only in tests to check yourself).
  - Garbage input is rejected and re-prompted: on failure, `std::cin.clear()` then `std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n')`.
- **Extensions:**
  - Any base 2–36; parse with your own function, return `-1` on bad digits for now (chapter 15 introduces `std::optional` and `std::expected`).
  - Show 8/16/32-bit two's-complement views of negative numbers using `static_cast` to unsigned types.
  - A `static_assert`-based self-test of the digit conversion for a handful of constants.
- **Done when:**
  - Behaves identically to your C version on the same inputs (diff the outputs!).
  - Zero warnings with `-Wconversion -Wold-style-cast` added.
  - README notes: what got shorter vs the C version, what got longer, estimate vs actual.
