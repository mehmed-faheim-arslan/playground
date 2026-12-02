# Numbers and Conversions

## What to expect from this chapter

C++'s arithmetic types are C's, with C's rules: integer promotion, the usual
arithmetic conversions, unsigned wraparound, and undefined behavior on signed
overflow. If you've read the Zig book, this is the chapter where C++ is least
like Zig: nothing is checked by default, and conversions happen silently.

What C++ adds is a set of tools for doing it right: fixed-width types,
`std::numeric_limits` instead of `INT_MAX`, `static_cast` for conversions you
mean, `std::cmp_less` and `std::in_range` for mixed-sign comparisons, `<bit>`
for bit manipulation, and warnings and sanitizers that catch the rest. This
chapter covers the traps and the tools.

## The types

| Type | Size (typical 64-bit Linux) | Notes |
|---|---|---|
| `bool` | 1 | `true`/`false`; converts to and from integers (unlike Zig) |
| `char` | 1 | may be signed or unsigned, depending on the platform |
| `short`, `int`, `long`, `long long` | 2, 4, 8, 8 | `long` is 4 bytes on Windows |
| `float`, `double`, `long double` | 4, 8, 16 | IEEE 754 in practice |
| `std::int8_t` ... `std::int64_t`, `std::uint8_t` ... `std::uint64_t` | exact | from `<cstdint>` |
| `std::size_t` | 8 | the type of `sizeof` and container sizes |
| `std::ptrdiff_t` | 8 | the difference of two pointers |
| `std::byte` | 1 | a byte as raw memory, not a number (chapter 31) |

Use `int` for ordinary counting and arithmetic, the fixed-width types where
the size is part of the meaning (file formats, protocols, hardware), and
`std::size_t` for sizes and indexes, which is what the standard library uses.

Limits come from `std::numeric_limits`, a template that works for every
arithmetic type (instead of C's `INT_MAX`, `UINT8_MAX`, `DBL_EPSILON`, ...):

```cpp
#include <cstdint>
#include <limits>
#include <print>

int main()
{
    std::println("{}", std::numeric_limits<int>::max());
    std::println("{}", std::numeric_limits<std::uint8_t>::max());
    std::println("{}", std::numeric_limits<double>::epsilon());
}
```

```
2147483647
255
2.220446049250313e-16
```

## Overflow

**Unsigned** arithmetic wraps around, as defined behavior:

```cpp-frag
unsigned u = 0;
u -= 1;   // 4294967295, by definition
```

**Signed** overflow is undefined behavior, as in C. The compiler is allowed to
assume it never happens, and optimizers use that assumption. Here's an
overflow with UBSan:

```cpp-frag
int x = std::numeric_limits<int>::max();
std::println("{}", x + 1);
```

```
runtime error: signed integer overflow: 2147483647 + 1 cannot be represented in type 'int'
-2147483648
```

Without the sanitizer, the program printed `-2147483648` too, and that's the
danger: it *looks* like wrapping, so the bug goes unnoticed until the
optimizer, assuming overflow can't happen, removes a check that depended on it.
That's why `-fsanitize=undefined` is in every development build.

When overflow is a possibility you must handle, check for it. GCC and Clang
provide builtins that compute the wrapped result and report overflow:

```cpp-frag
int result;
if (__builtin_add_overflow(a, b, &result)) {
    // overflowed: handle it
}
```

C++26 standardizes the same thing as `ckd_add`, `ckd_sub` and `ckd_mul` from
`<stdckdint.h>` (GCC 16 already provides it with `-std=c++26`). Until you can
use C++26, the builtins are the portable-enough choice for GCC and Clang.

:::good Use unsigned types for bits and wraparound, not to mean "never negative".
```cpp-avoid
unsigned count = items.size() - skipped;   // wraps to 4 billion if skipped > size
for (unsigned i = n - 1; i >= 0; --i) {}   // i >= 0 is always true: an infinite loop
```
```cpp-prefer
int count = static_cast<int>(items.size()) - skipped;   // can go negative, visibly
for (int i = n - 1; i >= 0; --i) {}
```
Unlike Zig, where `0 - 1` on an unsigned type is a caught error, C++ wraps
silently, so `unsigned` doesn't protect you from negative values; it hides
them. Core Guidelines ES.101 and ES.106: use unsigned for bit manipulation, not
to try to avoid negative values.
:::

## Conversions

### Integer promotion

Arithmetic on types smaller than `int` first converts them to `int`:

```cpp-frag
std::uint8_t b = 200, c = 100;
auto s = b + c;   // s is an int: 300, and sizeof(s) is 4
```

That's C's **integer promotion**, and it surprises people in both directions:
it prevents overflow in small types (good), and it means `b + c` assigned back
to a `std::uint8_t` silently truncates (bad). `-Wconversion` warns about the
second.

### Mixed signs

Comparing a signed and an unsigned value converts the signed one to unsigned:

```cpp
#include <print>
#include <utility>

int main()
{
    int neg = -1;
    unsigned one = 1;
    std::println("{}", neg < one);               // -1 becomes 4294967295
    std::println("{}", std::cmp_less(neg, one)); // compares the real values
}
```

```
false
true
```

`-1 < 1u` is `false` in C and C++, and the compiler warns
(`comparison of integer expressions of different signedness`). The C++20
functions `std::cmp_equal`, `std::cmp_less`, `std::cmp_greater` and friends
compare the mathematical values, like Zig's comparisons. `std::in_range<T>(x)`
asks whether `x` fits in `T`:

```cpp-frag
std::in_range<std::uint8_t>(300)   // false
std::in_range<std::uint8_t>(200)   // true
```

### Explicit conversions

C has one cast syntax, `(int)x`, for every kind of conversion, from harmless
to dangerous. C++ splits them into named casts that say what you mean:

| Cast | For |
|---|---|
| `static_cast<T>(x)` | ordinary conversions: `double` to `int`, `int` to `enum`, widening or narrowing |
| `std::bit_cast<T>(x)` | reinterpret the same bits as another type of the same size |
| `const_cast<T>(x)` | remove `const` (a sign something's wrong) |
| `reinterpret_cast<T>(x)` | between unrelated pointer types (chapter 31) |

```cpp
#include <bit>
#include <cstdint>
#include <print>

int main()
{
    double d = 3.99;
    std::println("{} {}", static_cast<int>(d), static_cast<int>(-d)); // truncates toward zero
    std::println("{:#x}", std::bit_cast<std::uint32_t>(1.0f));        // the float's bits
}
```

```
3 -3
0x3f800000
```

Converting a floating-point value that doesn't fit into an integer is
undefined behavior. Check the range before `static_cast`.

:::good Use named casts, never C casts.
```cpp-avoid
int n = (int)v.size();
auto* p = (Header*)buffer;
```
```cpp-prefer
int n = static_cast<int>(v.size());
Header h = std::bit_cast<Header>(bytes);   // when sizes match and Header is trivially copyable
```
A C cast will do a `static_cast`, a `const_cast` or a `reinterpret_cast`,
whichever compiles, so it can silently do something more dangerous than you
meant. Named casts are greppable and say which conversion you intended. Core
Guidelines ES.48 and ES.49: avoid casts; if you must, use a named cast.
:::

## Division and remainder

Integer division truncates toward zero, and the remainder takes the sign of the
dividend. Since C++11 that's defined, not implementation-defined:

```cpp-frag
-7 / 2   // -3
-7 % 2   // -1
```

Division by zero is undefined behavior (UBSan reports it). For a remainder that
is always non-negative, as for wrapping an index, write
`((a % n) + n) % n`.

`std::midpoint(a, b)` (in `<numeric>`) computes the average of two integers
without overflow, which `(a + b) / 2` doesn't:
`std::midpoint(2'000'000'000, 2'100'000'000)` is `2050000000`.

## Shifts and bits

Shifting by the width of the type or more, or by a negative amount, is
undefined behavior:

```
runtime error: shift exponent 32 is too large for 32-bit type 'int'
```

Shifting a negative value left was undefined before C++20 and is now defined
(two's complement). Still, do bit manipulation on unsigned types.

The `<bit>` header (C++20) has the operations C programmers write by hand or
with compiler intrinsics:

```cpp
#include <bit>
#include <cstdint>
#include <print>

int main()
{
    std::uint32_t x = 0b1100'1010;
    std::println("popcount {}", std::popcount(x));      // 4
    std::println("leading zeros {}", std::countl_zero(x)); // 24
    std::println("trailing zeros {}", std::countr_zero(x)); // 1
    std::println("{:#x}", std::byteswap(std::uint32_t{0x11223344}));
    std::println("{:#x}", std::rotl(std::uint8_t{0x81}, 1));
}
```

```
popcount 4
leading zeros 24
trailing zeros 1
0x44332211
0x3
```

Also: `std::has_single_bit` (is it a power of two?), `std::bit_ceil` and
`std::bit_floor` (round to a power of two), `std::bit_width`, and
`std::endian::native` for the machine's byte order. They take unsigned types
only, which is the compiler enforcing the advice above. `'` is a digit separator
in any number literal: `0b1100'1010`, `1'000'000`.

## Floating point

`float` and `double` are IEEE 754, and everything in the Zig book's floats
chapter applies: `0.1 + 0.2 == 0.3` is `false`, compare with a tolerance,
keep money in integers. Two C++ specifics: `std::numeric_limits<double>`
gives `epsilon()`, `infinity()` and `quiet_NaN()`, and `<cmath>` has
`std::isnan`, `std::isfinite`, `std::fma` and the usual functions, all in
namespace `std`.

:::std
Professional C++ compiles with `-Wconversion -Wsign-conversion` (or at least
`-Wsign-compare`), uses `std::size_t` for sizes, fixed-width types for
external formats, named casts only, `std::cmp_*` and `std::in_range` for mixed
comparisons, and `<bit>` instead of hand-rolled bit tricks. Signed overflow is
tested for with sanitizers, and checked explicitly where input can cause it.
:::

## Summary

- C's types and rules: `<cstdint>` for fixed widths, `std::size_t` for sizes,
  `std::numeric_limits<T>` for limits.
- Unsigned arithmetic wraps; signed overflow is undefined behavior. Catch it
  with `-fsanitize=undefined`; check it with `__builtin_add_overflow` (or C++26
  `ckd_add`).
- Small types promote to `int`; mixed-sign comparisons convert to unsigned.
  Use `std::cmp_less` and friends, `std::in_range`, and `-Wconversion`.
- `static_cast` for value conversions, `std::bit_cast` for bits, never C casts.
- Division truncates toward zero; division by zero and oversized shifts are
  undefined.
- `<bit>` has `popcount`, `countl_zero`, `byteswap`, `rotl` and more.

## Exercises & Projects

### Drills

- Overflow an `int` at runtime with and without `-fsanitize=undefined`.
- Print `-1 < 1u` and `std::cmp_less(-1, 1u)`, and read the warning.
- Add two `std::uint8_t` values of 200 and print the result and its `sizeof`.
- Print `-7 / 2`, `-7 % 2`, `7 / -2` and `7 % -2`. Predict them first.
- Shift `1` by 32 under UBSan.
- Print `std::popcount`, `std::countl_zero` and `std::bit_width` for 1, 128 and 255 as `unsigned`.

### Exercises

Test-first with `check.hpp`.

1. `bool checked_add(int a, int b, int& out)` with `__builtin_add_overflow`, tested at both ends of `int`.
2. `std::uint32_t fnv1a(std::string_view s)`, the 32-bit FNV-1a hash (wrapping is the algorithm: use `std::uint32_t`). Check the test vectors (`""` is `0x811c9dc5`, `"a"` is `0xe40c292c`).
3. `int wrap_index(int i, int n)` that maps any `i` (including negative) into `0..n-1`.
4. `bool is_power_of_two(std::uint64_t x)` with `x & (x - 1)`, then with `std::has_single_bit`. Test 0.
5. Print every fixed-width integer type's minimum and maximum, from `std::int8_t` to `std::uint64_t`, using `std::numeric_limits`. Then print an `std::int8_t` holding 65 with `std::println` and with `std::cout <<`: one prints `65`, the other `A`, because `std::int8_t` is a `char` type underneath.

### ⭐ Project: baseconv++

- **Time:** 1–2 sessions.
- **Roadmap:** #1, the base converter, ported from C; compare its overflow handling with the C and Zig versions.
- **Teaches:** choosing integer types, digit arithmetic, overflow detection, `static_cast`, `std::in_range`, formatted output in several bases.
- **MVP:**
  - `baseconv 255 10 2` converts 255 from base 10 to base 2. Bases 2 to 36, digits `0–9a–z` in either case.
  - Your own `parse` and `format` (not `std::from_chars`), tested against `std::from_chars` and `std::format`.
  - Values up to `std::uint64_t`'s maximum; larger input is rejected with a message, never wrapped.
  - Invalid digits and bases give messages on stderr and exit status 1.
- **Build it step by step:**
  1. Create the project with `play new cpp baseconv`, with a README holding the spec and estimate. *Check: `play run baseconv` builds cleanly with `-Wconversion`.*
  2. Write `int digit_value(char c)` returning 0–35 or -1. Test it first: `'0'`, `'9'`, `'a'`, `'Z'`, `'!'`. *Check: tests pass.*
  3. Write `bool parse(std::string_view text, int base, std::uint64_t& out)`, using `__builtin_mul_overflow` and `__builtin_add_overflow`. *Check: tests for `"ff"`/16, `"777"`/8, `"19"`/8 (invalid) and `"18446744073709551616"`/10 (overflow).*
  4. Compare with `std::from_chars(text.data(), text.data() + text.size(), value, base)` on a dozen inputs. *Check: they agree on every valid input.*
  5. Write `std::string format(std::uint64_t value, int base)`. *Check: `format(0, 2) == "0"` and `format(255, 16) == "ff"`.*
  6. Round-trip test for many values and every base from 2 to 36. *Check: passes, including the maximum `std::uint64_t`.*
  7. Write `main` with argument checking and exit statuses. *Check: `baseconv ff 16 10` prints 255; `baseconv 12 99 10; echo $?` prints a message and 1; the whole test suite runs clean under the sanitizers.*
- **Extensions:**
  - Signed input with `std::int64_t`, including the most negative value (whose absolute value doesn't fit).
  - Accept `0x`, `0o` and `0b` prefixes when the base is `0`.
- **Done when:** the round-trip tests pass, no input causes undefined behavior (UBSan is silent), and the README compares overflow handling across your C, Zig and C++ versions.
