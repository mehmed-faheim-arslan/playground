# Variables, Types and Initialization

## What to expect from this chapter

Declaring a variable looks the same in C++ as in C, `int count = 0;`, and for
simple cases it is the same. But C++ adds several ways to initialize, a type
inference keyword (`auto`), two kinds of constant (`const` and `constexpr`),
and one notorious parsing trap. This chapter sorts them out and gives you the
rules modern C++ code follows: initialize everything, prefer braces, prefer
`const`, and let the compiler work out types when they're obvious.

## Declaring and initializing

Here are four ways to give an `int` the value 5:

```cpp-frag
int a = 5;     // copy initialization: C's syntax
int b(5);      // direct initialization: constructor-call syntax
int c{5};      // brace (list) initialization: C++11
int d = {5};   // copy-list initialization
```

For an `int` they all do the same thing. They differ in what they allow, and
the difference that matters is **narrowing**:

```cpp-err
int main()
{
    char c{300};   // 300 doesn't fit in a char
    return c;
}
```

```
error: narrowing conversion of '300' from 'int' to 'char' [-Wnarrowing]
```

Braces refuse conversions that can lose information. `char c = 300;` compiles
(with a warning under `-Wconversion`) and stores whatever `300` becomes in a
`char`, which is 44 on a typical machine. With braces, the compiler stops you.

When the value isn't a constant, the C++ standard still says narrowing in
braces is an error, but GCC only *warns* by default:

```cpp-frag
double d = 3.7;
int x{d};   // GCC: warning: narrowing conversion of 'd' from 'double' to 'int'
```

Add `-pedantic-errors` (or `-Werror`) to make GCC treat it as the error the
standard says it is.

Braces have one more advantage: `T x{};` with empty braces **value-initializes**,
which for numbers means zero. `int z{};` is 0, every time, for every type that
has a sensible "empty" value.

:::good Initialize every variable, preferably with braces.
```cpp-avoid
int total;                 // indeterminate: reading it is undefined behavior
double ratio = count / 3;  // integer division, then a silent conversion
char c = 300;              // compiles; stores 44
```
```cpp-prefer
int total{};               // 0
double ratio = count / 3.0;
char c{'A'};
```
An uninitialized local is the same trap as in C: its value is whatever was on
the stack. Braces give you zero when you write `{}` and a compile error when the
value doesn't fit. Core Guidelines ES.20 ("Always initialize an object") and
ES.23 ("Prefer the `{}` initializer syntax").
:::

### The most vexing parse

Here's the trap. With a class type, empty parentheses don't do what they look
like:

```cpp-frag
struct Widget {};
Widget w();   // NOT a Widget: declares a function named w that returns a Widget
```

C++ inherited C's rule that anything that *can* be read as a declaration *is*
one, and `Widget w();` can be read as a function declaration. GCC warns
(`empty parentheses were disambiguated as a function declaration`), and the
first time you call `w.something()` you get a baffling error. Write
`Widget w;` or `Widget w{};`. Braces never have this problem, which is another
reason to prefer them.

### When braces mean something else

Braces have one surprise of their own. For types that take a *list* of values,
like `std::vector`, braces mean "these are the elements":

```cpp
#include <print>
#include <vector>

int main()
{
    std::vector<int> a(3, 7); // parentheses: 3 elements, each 7
    std::vector<int> b{3, 7}; // braces: 2 elements, 3 and 7
    std::println("{} {}", a, b);
}
```

```
[7, 7, 7] [3, 7]
```

That's the one place where you need parentheses: calling a container's
"count and value" constructor. Everywhere else, braces.

## `auto`

`auto` asks the compiler to deduce a variable's type from its initializer:

```cpp
#include <print>
#include <string>

int main()
{
    auto a = 42;        // int
    auto b = 42u;       // unsigned int
    auto c = 3.0f;      // float
    auto d = "hi";      // const char*: a C string literal, not std::string
    using namespace std::string_literals;
    auto e = "hi"s;     // std::string, thanks to the s suffix

    std::println("{} {} {} {} {}", a, b, c, d, e);
}
```

`auto` doesn't make a variable dynamically typed; it's still exactly one type,
fixed at compile time. It only saves you writing it. That matters most with
long type names (iterators, chapter 24, are the classic case) and for
avoiding mismatches: `auto n = v.size();` is always the right type, while
`int n = v.size();` silently converts.

Watch the literal types: `"hi"` is a `const char*` (a C string), and `"hi"s`
is a `std::string`. The `using namespace std::string_literals;` line enables
the `s` suffix; it's one of the few `using namespace` directives that's normal
to write (inside a function).

:::good Use `auto` when the type is obvious or doesn't matter; spell it out when it's a decision.
```cpp-avoid
std::vector<std::string>::const_iterator it = names.begin();
auto port = 8080;             // is this meant to be a uint16_t?
```
```cpp-prefer
auto it = names.begin();
std::uint16_t port = 8080;
```
`auto` removes noise where the type is visible on the right-hand side or
irrelevant to the reader. Where the type is the point (a protocol field, a
public API, a width chosen deliberately), write it. Core Guidelines ES.11:
"Use `auto` to avoid redundant repetition of type names."
:::

## `const` and `constexpr`

`const` means "this won't change after initialization", as in C, but C++ uses
it far more, and it's enforced:

```cpp-err
int main()
{
    const int x = 5;
    x = 6;
}
```

```
error: assignment of read-only variable 'x'
```

`constexpr` goes further: the value must be **known at compile time**, and the
compiler computes it.

```cpp-frag
constexpr int kBufferSize = 4 * 1024;      // computed by the compiler
constexpr double kPi = 3.141592653589793;
std::array<char, kBufferSize> buffer{};    // usable wherever a constant is required
```

A `constexpr` variable can be used as an array size, a template argument
(chapter 19) or a `case` label, like a C `#define` constant, but it has a type
and a scope, and the debugger can see it. Functions can be `constexpr` too
(chapter 7), and then the compiler can run them while compiling:

```cpp-err
constexpr int square(int x) { return x * x; }

int main()
{
    int n = 3;
    constexpr int y = square(n);   // n isn't a constant
    return y;
}
```

```
error: the value of 'n' is not usable in a constant expression
```

Make `n` `constexpr` (or `const` with a constant initializer) and it compiles,
with `y` computed before the program runs. Chapter 21 is about compile-time
programming.

:::good Replace `#define` constants with `constexpr`.
```cpp-avoid
#define BUFFER_SIZE 4096
#define PI 3.14159
```
```cpp-prefer
constexpr std::size_t kBufferSize = 4096;
constexpr double kPi = 3.14159;
```
A macro is text substitution: no type, no scope, invisible to the debugger,
and it can collide with any identifier anywhere. A `constexpr` variable has all
four. Core Guidelines ES.31: "Don't use macros for constants or functions."
:::

### `const` by default

As in Zig, the habit to build is: make a variable `const` unless it needs to
change. C++ won't tell you when you forgot (there's no "never mutated" error),
so this is a discipline rather than a rule. It pays off: a reader of a long
function can treat every `const` as settled and focus on the few variables
that change.

## Scope, shadowing and lifetime

Scopes work as in C: a variable declared in a block lives until the closing
brace. C++ allows **shadowing** (an inner variable with the same name as an
outer one), and `-Wshadow` warns about it:

```cpp-frag
int x = 1;
{
    int x = 2;   // warning: declaration of 'x' shadows a previous local [-Wshadow]
}
```

Add `-Wshadow` to your flags; shadowing is almost always a mistake.

A `static` local variable is initialized once, the first time control reaches
it, and keeps its value between calls, as in C:

```cpp
#include <print>

int nextId()
{
    static int counter = 0; // initialized once
    return ++counter;
}

int main()
{
    nextId();
    nextId();
    std::println("{}", nextId());
}
```

This prints `3`. In C++ that one-time initialization is also thread-safe: if
several threads call `nextId()` for the first time at once, exactly one
initializes `counter`.

## Structured bindings

A pair, a struct or an array can be unpacked into names in one declaration:

```cpp
#include <print>
#include <utility>

int main()
{
    const auto [quotient, remainder] = std::pair{17 / 5, 17 % 5};
    std::println("{} remainder {}", quotient, remainder);
}
```

This prints `3 remainder 2`. You'll use structured bindings with functions that
return several values (chapter 7) and when looping over maps (chapter 22).

## Type aliases

`using` gives a type a new name, replacing C's `typedef`, and reads in the
natural order:

```cpp-frag
using Bytes = std::vector<unsigned char>;
using Callback = void (*)(int);          // compare: typedef void (*Callback)(int);
```

## Names

C++ has no single official style, but most code bases follow one of a few
conventions. This book uses a common one:

| Kind | Style | Example |
|---|---|---|
| variables, functions | `snake_case` or `camelCase` (pick one per project) | `line_count`, `parseHeader` |
| types | `PascalCase` | `Tokenizer`, `HexView` |
| constants | `kPascalCase` | `kBufferSize` |
| macros (avoid them) | `ALL_CAPS` | `NDEBUG` |
| namespaces | `lowercase` | `greet`, `hexview` |

The standard library itself uses `snake_case` for everything
(`std::string_view`, `push_back`). Whatever your project chooses, the rule that
matters is consistency, enforced by clang-tidy's naming checks (chapter 33).

:::std
Professional C++ initializes every variable, uses braces except for container
size constructors, marks everything `const` or `constexpr` that can be, uses
`auto` where the type is obvious from the right-hand side, has no `#define`
constants, and compiles with `-Wshadow`. These map to Core Guidelines ES.20,
ES.23, ES.11, Con.4 and ES.31.
:::

## Summary

- Initialize everything. Braces (`int x{5};`) reject narrowing; `{}` gives zero.
  GCC only warns on non-constant narrowing unless you add `-pedantic-errors`.
- `Widget w();` declares a function (the most vexing parse); write `Widget w{};`.
- For containers, `(n, value)` and `{a, b}` mean different things.
- `auto` deduces a fixed type; `"hi"` is `const char*`, `"hi"s` is `std::string`.
- `const`: won't change. `constexpr`: computed at compile time; replaces
  `#define` constants.
- Shadowing is allowed but warned about with `-Wshadow`; `static` locals are
  initialized once, thread-safely.
- Structured bindings unpack pairs, structs and arrays; `using` declares type
  aliases.

## Exercises & Projects

### Drills

- Write `char c{300};` and `char c = 300;` and compare the diagnostics. Print the second one's value.
- Write `int x{d};` for a `double d` with and without `-pedantic-errors`.
- Declare `std::string s();` and try to call `s.size()`. Read the error.
- Print `std::vector<int>(3, 7)` and `std::vector<int>{3, 7}`.
- Declare `auto x = "text";` and `auto y = "text"s;` and print `sizeof` of each.
- Shadow a variable and compile with and without `-Wshadow`.

### Exercises

1. Write a program that declares one variable of each fundamental type (`bool`, `char`, `int`, `long long`, `float`, `double`) with `{}` and prints each. Then initialize each with a value that narrows and note which ones the compiler catches.
2. Replace every `#define` in a header from one of your C projects with `constexpr` variables, and compile a file that uses them.
3. Use a `static` local to write `int callCount()` and a `constexpr` function `int cube(int)` used to size a `std::array`.
4. Unpack `std::pair{3, "three"}` with a structured binding, and a C-style array `int rgb[3]` too.
5. Write `using Matrix = std::array<std::array<double, 3>, 3>;` and declare a zero matrix with `{}`.

### ⭐ Project: receipt

- **Time:** 1 session.
- **Roadmap:** warm-up; the first program where every variable is deliberately `const`, `constexpr` or mutable.
- **Teaches:** brace initialization, `constexpr` constants instead of macros, `auto`, structured bindings, aligned formatted output.
- **MVP:**
  - A fixed list of items (name, unit price in cents, quantity) in the program, for now as parallel `constexpr` arrays or an array of `std::pair` (structs come in chapter 11).
  - Prints a receipt: item lines with aligned columns, subtotal, tax at a `constexpr` rate, and total, with prices in cents converted to `12.34` for display only.
  - A discount code given as an argument applies a percentage from a small table.
- **Build it step by step:**
  1. Create the project with `play new cpp receipt` and write the spec and estimate in its README. *Check: `play run receipt` builds with no warnings.*
  2. Declare the items and `constexpr` tax rate (as an integer in basis points, like `825` for 8.25%). *Check: there are no `#define`s and no floating-point prices anywhere.*
  3. Print one line per item, `name` left-aligned in 20 columns and the line total right-aligned, with `{:<20}` and `{:>8}`. Format cents as `{}.{:02}` (dollars `cents / 100`, then `cents % 100`); since that's two arguments, right-align by padding the dollars part instead, e.g. `{:>5}.{:02}`. *Check: columns line up for names of different lengths.*
  4. Compute subtotal, tax (rounded to the nearest cent, explain your rounding in a comment) and total. *Check: a hand-calculated total for your item list matches.*
  5. Add discount codes as an array of `std::pair<std::string_view, int>` and look up `argv[1]` with a loop and a structured binding (`for (const auto& [code, percent] : codes)`). *Check: a valid code reduces the total; an invalid one prints a message to stderr and exits with status 1.*
  6. Review: every variable is `const`/`constexpr` unless it's an accumulator. *Check: you can name each non-`const` variable and why it changes.*
- **Extensions:**
  - Read items from a file (after chapter 26).
  - Several tax rates per item category, chosen with an `enum class` (after chapter 16).
- **Done when:** totals are exact to the cent, the output is aligned, it compiles cleanly with `-Wall -Wextra -Wconversion -Wshadow`, and the README explains why money is in integer cents.
