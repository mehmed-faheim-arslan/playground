# Functions

## What to expect from this chapter

Functions in C++ start as C functions and gain several features: overloading
(several functions with one name), default arguments, returning several values
as a struct with structured bindings, `[[nodiscard]]` to stop results being
ignored, `auto` return types, and `constexpr` functions that can run at compile
time. This chapter covers each, and how to choose a parameter type, which in
C++ is a real decision with three common answers.

## Declaring and defining

```cpp-frag
double area(double radius);              // declaration (usually in a header)

double area(double radius)               // definition
{
    return 3.14159 * radius * radius;
}
```

As in C, a function must be declared before it's called, which is what headers
are for. Unlike Zig, the order of definitions in a file matters.

### Every path should return

```cpp-frag
int sign(int x)
{
    if (x > 0) return 1;
}   // warning: control reaches end of non-void function [-Wreturn-type]
```

Falling off the end of a non-`void` function and using the result is undefined
behavior. It's a warning in GCC (`-Wall`), so treat it as the error it should be.

## Overloading

Several functions can share a name if their parameter lists differ:

```cpp-frag
double area(double radius) { return 3.14159 * radius * radius; }
double area(double width, double height) { return width * height; }

area(1.0);        // the first
area(2.0, 3.0);   // the second
```

The compiler picks the best match for the arguments (**overload resolution**).
It's how `std::abs` works for `int`, `long` and `double` without C's
`abs`/`labs`/`fabs` names, and how `std::println` accepts either a format
string alone or a `FILE*` (like `stderr`) first. (Taking *any number* of
arguments is a different feature, variadic templates, in chapter 19.)

When no overload is a clearly better match, it's an error:

```cpp-err
void f(long) {}
void f(double) {}

int main()
{
    f(1);   // int converts equally well to long and to double
}
```

```
error: call of overloaded 'f(int)' is ambiguous
```

:::good Overload only when the functions do the same thing.
```cpp-avoid
void process(const std::string& path);   // reads a file
void process(int fd);                    // writes a socket
```
```cpp-prefer
void load_file(const std::string& path);
void send_to(int fd);
```
Overloads should be interchangeable from the reader's point of view, differing
only in the argument types: `area` of a circle and of a rectangle. When the
behavior differs, different names are clearer. Core Guidelines C.162:
"Overload operations that are roughly equivalent."
:::

## Default arguments

```cpp-frag
std::string greet(const std::string& name, const std::string& greeting = "Hello")
{
    return greeting + ", " + name + "!";
}

greet("Ada");           // "Hello, Ada!"
greet("Grace", "Hi");   // "Hi, Grace!"
```

Defaults go at the end of the parameter list (`default argument missing for
parameter 2` otherwise), and belong on the declaration in the header, not
repeated on the definition. For more than one or two optional settings, an
options struct with default member values (chapter 11) is clearer than a row of
defaults.

## Choosing parameter types

C passes everything by value, and uses pointers for "large" and "modify".
C++ adds references (chapter 8), and the rules of thumb (Core Guidelines F.15
to F.17) are:

| The function... | Parameter type | Example |
|---|---|---|
| reads a cheap value (numbers, small structs, views) | by value | `int n`, `std::string_view s` |
| reads an expensive value | `const T&` | `const std::vector<int>& v` |
| modifies the caller's object | `T&` | `std::vector<int>& out` |
| keeps a copy of the argument | by value, then move (chapter 13) | `std::string name` |

```cpp-frag
int sum(const std::vector<int>& values);   // reads: no copy, can't modify
void normalize(std::vector<double>& values); // modifies the caller's vector
```

"Cheap" means roughly two or three machine words or less. `const T&` avoids
copying a whole vector to read it, and the `const` promises the function won't
change it; the compiler enforces that.

## Returning several values

Return a struct, and unpack it at the call site with a structured binding:

```cpp
#include <algorithm>
#include <print>
#include <utility>

struct DivResult {
    int quotient;
    int remainder;
};

DivResult divide(int a, int b)
{
    return {a / b, a % b};
}

std::pair<int, int> min_max(int a, int b, int c)
{
    return {std::min({a, b, c}), std::max({a, b, c})};
}

int main()
{
    auto [q, r] = divide(17, 5);
    auto [lo, hi] = min_max(4, -2, 9);
    std::println("{} {} {} {}", q, r, lo, hi);
}
```

```
3 2 -2 9
```

`return {a / b, a % b};` builds the return value from a brace list, using the
declared return type. A named struct (`DivResult`) documents what each value
is, and is better than `std::pair` or `std::tuple` (whose members are
`.first`, `.second`, or `std::get<0>`) for anything that's part of an API.
Core Guidelines F.21: "To return multiple 'out' values, prefer returning a
struct."

## `[[nodiscard]]`

```cpp-frag
[[nodiscard]] int parse(const char* text);

parse("42");   // warning: ignoring return value of 'int parse(const char*)', declared with attribute 'nodiscard'
```

`[[nodiscard]]` on a function makes ignoring its result a warning. Put it on
any function whose only purpose is its result (`parse`, `size`, `empty`,
`find`) and on any function returning an error that must be checked. The
standard library uses it heavily: calling `v.empty();` when you meant
`v.clear();` gets you a warning.

:::good Mark functions whose result matters `[[nodiscard]]`.
```cpp-avoid
bool save(const Document& doc);   // callers can silently ignore a failed save
```
```cpp-prefer
[[nodiscard]] bool save(const Document& doc);
```
It turns a forgotten check, C's most common error-handling bug, into a
warning, at no cost. Chapter 17's `std::expected` and chapter 18's exceptions
are stronger tools for errors, but `[[nodiscard]]` belongs on them too.
:::

## `auto` return types

```cpp-frag
auto twice(int x) { return 2 * x; }   // returns int
```

The return type is deduced from the `return` statements. It's handy for short
functions and essential in templates (chapter 19), but for public API, write
the type: it's documentation, and the reader shouldn't have to read the body to
learn what a function returns.

## `constexpr` functions

A `constexpr` function can run at compile time when its arguments are
constants, and at runtime otherwise:

```cpp
#include <print>

constexpr long long factorial(int n)
{
    return n <= 1 ? 1 : n * factorial(n - 1);
}

static_assert(factorial(10) == 3'628'800); // checked by the compiler

int main()
{
    std::println("{}", factorial(20));
}
```

This prints `2432902008176640000`. The `static_assert` is a test that runs
during compilation (chapter 4). Compile-time evaluation is also checked for
undefined behavior: `factorial(25)` overflows `long long`, and in a
`static_assert` that's a compile error rather than a silent wrong answer.
Chapter 21 goes further.

## Functions as values

A function's name converts to a pointer to it, as in C:

```cpp-frag
int square(int x) { return x * x; }
int apply(int (*f)(int), int x) { return f(x); }

apply(square, 7);   // 49
```

C++ has better tools for passing behavior around: lambdas (chapter 23), which
can capture local variables, and `std::function`, which can hold any callable.
Function pointers remain the right type for C interop (chapter 29).

## `inline` and the one-definition rule

A function defined in a header and included in several `.cpp` files would be
defined several times, which the linker rejects. Marking it `inline` says
"identical definitions in several files are fine; keep one". It has nothing to
do with inlining calls any more (the optimizer decides that). Functions defined
inside a class body and `constexpr` functions are implicitly `inline`, and
templates (chapter 19) follow the same rule, so all three can live in headers.

:::std
Professional C++ follows the Core Guidelines' function rules: small functions
with one purpose (F.2, F.3), `const T&` for expensive inputs and by-value for
cheap ones (F.16), return values instead of output parameters (F.20), structs for
several results (F.21), `[[nodiscard]]` on functions whose result must be used,
and `constexpr` where a function can be evaluated at compile time (F.4).
:::

## Summary

- Declare before use; falling off a non-`void` function is undefined behavior
  (`-Wreturn-type` warns).
- Overloads share a name with different parameters; ambiguous calls are errors.
  Overload only equivalent operations.
- Default arguments go at the end, on the declaration.
- Parameters: cheap values by value, expensive inputs by `const T&`, outputs as
  return values, `T&` only to modify the caller's object.
- Return several values as a struct; unpack with `auto [a, b] = f();`.
- `[[nodiscard]]` warns when a result is ignored.
- `constexpr` functions run at compile time when they can; `inline` allows a
  definition in a header.

## Exercises & Projects

### Drills

- Write two overloads that make a call ambiguous, then fix it with a cast.
- Ignore the result of a `[[nodiscard]]` function and read the warning.
- Write a function that doesn't return on one path, with and without `-Wall`.
- Put a default argument before a parameter without one.
- `static_assert` a `constexpr` function's result; then make it overflow at compile time.
- Pass a function to another through a function pointer.

### Exercises

Test-first with `check.hpp`.

1. `int gcd(int a, int b)` recursively and iteratively; test they agree on a thousand pairs.
2. Overloads `double average(const std::vector<int>&)` and `double average(const std::vector<double>&)`. Decide what an empty vector returns, and test it.
3. `struct Roots { int count; double x1; double x2; }; Roots solve_quadratic(double a, double b, double c);` with tests for zero, one and two real roots.
4. A `constexpr` function `bool is_prime(int)` with `static_assert` tests, and the same function called at runtime on user input.
5. Find a C function of yours with output parameters and rewrite it to return a struct.

### ⭐ Project: stats, a small statistics library

- **Time:** 1–2 sessions.
- **Roadmap:** Zig ladder's "statlib" step, in C++; a library with a tested API, used by later projects (chapter 23's search engine reports with it).
- **Teaches:** function design, parameter types, overloading, returning structs, `[[nodiscard]]`, `constexpr`, tests for edge cases.
- **MVP:**
  - `stats.hpp` and `stats.cpp` with `mean`, `median`, `mode`, `variance`, `stddev`, `percentile(p)`, and `summary`, which returns a struct with count, min, max, mean and stddev.
  - All take `const std::vector<double>&`; `mean` and `summary` are also overloaded for `std::vector<int>`.
  - Every function is `[[nodiscard]]`; behavior on empty input is documented and tested.
  - A small CLI reads numbers from the command line and prints the summary.
- **Build it step by step:**
  1. Create the project with `play new cpp stats`, with `stats.hpp`, `stats.cpp`, `main.cpp` and `tests/stats_test.cpp` (chapter 4). *Check: `play test stats` runs an empty test file successfully.*
  2. Write `mean` test-first, including the empty-vector decision (return NaN, or 0, or document a precondition and `assert`; choose and justify it). *Check: tests pass.*
  3. Write `median` (sort a copy: the parameter is `const&`, so take a copy inside and sort it with `std::ranges::sort(copy);` from `<algorithm>`, explained in chapter 23) and `mode` (which value if there's a tie? decide and test). *Check: odd and even lengths, and ties.*
  4. Write `variance` and `stddev` (population or sample? support both with a parameter that has a default). *Check: compare against hand-calculated values with `check::near` (or your chapter 4 extension).*
  5. Write `percentile(values, p)` with linear interpolation. *Check: `p = 0`, `50` and `100` agree with `min`, `median` and `max`.*
  6. Write `summary` returning a named struct, and the `int` overloads. *Check: a structured binding unpacks the summary at the call site.*
  7. Write the CLI with `std::stod` on each argument. *Check: `stats 1 2 3 4` prints a summary; the test suite is clean under the sanitizers.*
- **Extensions:**
  - Read numbers from stdin, one per line (`std::getline`, chapter 9).
  - A histogram printed with `#` bars.
- **Done when:** every function has edge-case tests, the empty-input behavior is consistent and documented, and the library is used, unchanged, by the CLI.
