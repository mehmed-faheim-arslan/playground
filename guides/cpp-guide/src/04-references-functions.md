# References, Functions, and Overloading

In C, if you want a function to change the caller's variable, you pass a
pointer and the caller writes `&x`. You've done this a thousand times:

```c
void inc(int *p) { (*p)++; }
inc(&x);
```

C++ keeps pointers, but adds a second tool for this exact job.

## References: a name for an existing thing

```cpp
#include <print>

void inc(int &n)    // n is a reference to the caller's int
{
    ++n;            // no *, no ->
}

int main()
{
    int x = 1;
    inc(x);         // no &
    int &alias = x; // alias IS x, by another name
    alias += 10;
    std::println("{}", x);   // 12
}
```

A reference is like a pointer that:

- must be initialized (there's no "null reference"),
- can never be re-seated to point at something else,
- is used with plain syntax: no `*` or `->`.

Under the hood it's (usually) just a pointer. The difference is the
*promises*: a reference always refers to a real object. That's why functions
taking references don't need `if (p == NULL)` checks.

:::tip
**When to use which:** reference when "there is definitely a thing here";
pointer when "there might be nothing" (`nullptr`) or when you need to re-point
it (walking an array, linked lists). C++ spells null `nullptr`; stop using
`NULL` and `0`.
:::

## `const &`: the default way to pass big things

Here's the idiom you'll write more than any other in C++:

```cpp-frag
void print_report(const Report &r);     // read-only, no copy
```

Passing a struct by value copies it. Passing a pointer avoids the copy but
lets the function modify it and makes the caller write `&`. `const &` is
both: no copy, no modification, natural syntax. The rule of thumb:

| Parameter type | Pass as |
|---|---|
| small and cheap (`int`, `double`, pointers, `std::string_view`) | by value: `int n` |
| big, read only (`std::string`, `std::vector`, your structs) | `const T &` |
| function must modify the caller's object | `T &` |
| function will keep its own copy anyway | by value, then move (chapter 8) |

## Overloading: same name, different parameters

In C you'd write `abs`, `labs`, `fabs`. In C++ one name can have several
versions, chosen by argument types at compile time:

```cpp
#include <print>
#include <string>

double area(double radius) { return 3.14159265 * radius * radius; }
double area(double w, double h) { return w * h; }
std::string describe(int n) { return "int " + std::to_string(n); }
std::string describe(double d) { return "double " + std::to_string(d); }

int main()
{
    std::println("{} {}", area(2.0), area(3.0, 4.0));
    std::println("{} | {}", describe(7), describe(7.5));
}
```

This is what all that name mangling was for: `area(double)` and
`area(double, double)` get different symbol names in the object file.

:::watch
Overloads + implicit conversions can surprise you. `describe('a')` calls the
`int` version (char promotes to int). `describe(7.5f)` calls `double`. If two
overloads are equally good, you get an "ambiguous call" error. Keep overload
sets small and obviously different.
:::

## Default arguments

```cpp-frag
void log(std::string_view msg, int level = 1, bool timestamp = true);
log("hi");            // level 1, timestamp
log("hi", 3);         // level 3, timestamp
```

Defaults go in the *declaration* (header), and only trailing parameters can
have them.

## Returning things

Return values by value. Really. Even big ones:

```cpp-frag
std::vector<int> primes_below(int n);   // returning a whole vector is fine
```

This looks like it copies the whole array. It doesn't: the
compiler constructs the result directly in the caller's variable (*return
value optimization*, guaranteed in many cases since C++17), and otherwise
*moves* it (chapter 8), which is three pointer copies. Output parameters
(`void f(int *out)`) are a C habit you can drop.

Need to return two things? Return a struct, or `std::pair`/`std::tuple`, and
unpack with **structured bindings**:

```cpp
#include <print>

struct DivResult { int quot; int rem; };

DivResult divide(int a, int b) { return {a / b, a % b}; }

int main()
{
    auto [q, r] = divide(17, 5);
    std::println("{} rem {}", q, r);
}
```

## Never return a reference to a local

```cpp-frag
int &bad()
{
    int x = 42;
    return x;        // x dies here; the reference dangles
}
```

This is the C "return pointer to local" bug in a new costume. GCC warns
(`-Wreturn-local-addr`), ASan catches it at runtime. A reference is only as
good as the lifetime of what it refers to, which is the problem
Rust's borrow checker was built to solve, and you'll meet it again there.

## `namespace`: your own prefix

```cpp-frag
namespace geom {
    double area(double r);
}
geom::area(2.0);
```

Put your project's code in a namespace. **Never** write `using namespace std;`
in a header; in a `.cpp` file it's tolerable for tiny programs but you'll see
this book doesn't: `std::` is five characters and tells the reader where things live.

:::std
Core Guidelines **F.16**: pass cheap-to-copy types by value and others by
`const&` (the table above). **F.20**: prefer return values to output
parameters. **I.11**: never transfer ownership through a raw pointer or
reference. Reviewers quote these IDs.
:::

## Exercises & Projects

### Drills

- Write `void swap_ints(int &a, int &b)` and use it. Then write the pointer version and compare call sites.
- Try `int &r;` with no initializer. Read the error.
- Write overloads `twice(int)` and `twice(double)` and call `twice('a')`, `twice(2.5f)`, `twice(3L)`. Predict which run. Which one is ambiguous?
- Write the dangling-reference function above and compile with `-Wall`. Then run it under `-fsanitize=address`.
- Return a `std::pair<int, int>` from a function and unpack it with `auto [a, b]`.

### Exercises

1. Write `void stats(const std::vector<int> &v, int &min, int &max, double &mean)`. Then rewrite it to return a struct with structured bindings. Which one reads better at the call site?
2. Write an overload set `clamp(int, int, int)` and `clamp(double, double, double)`. Then discover `std::clamp` in `<algorithm>` exists and works for both. (This happens a lot. The standard library is big.)
3. Write a function with a default argument in a header and its definition in a `.cpp`. Put the default in the definition instead and read what happens.
4. Write `namespace text { int count_vowels(std::string_view s); int count_words(std::string_view s); }` and use both from `main`.
5. Write a recursive `long long power(long long base, unsigned exp)` using fast exponentiation (square-and-multiply). Count multiplications for exp=1000.

### ⭐ Project: calc, a REPL calculator

- **Time:** 2–3 sessions.
- **Roadmap:** Stage 1 "small finished programs"; this REPL's tokenizer comes back in the JSON parser (ch. 15) and expression interpreter (ch. 16).
- **Teaches:** references for out-params vs return structs, overloading, namespaces, line-oriented input.
- **MVP:**
  - Read lines like `3 + 4 * 2`, `(1 + 2) / 3`, `2 ^ 10`; print the result. Use two-stack *shunting-yard* or recursive descent; record your choice in the README.
  - Integer mode and floating mode (`:int` / `:float` commands) implemented with overloaded `apply(op, a, b)` functions.
  - Errors (division by zero, mismatched parens, unknown token) print a message with a caret under the offending column: `^`.
- **Extensions:**
  - Variables: `x = 3 * 4`, then `x + 1`.
  - `ans` holds the last result; `:hex` mode prints results in hex.
  - Functions `sqrt`, `min(a, b)`, `max(a, b)`.
- **Done when:**
  - A test file of 30 expressions with expected outputs passes via `./calc < tests.txt | diff - expected.txt`.
  - No crash on any input you can type, including empty lines and EOF.
  - README with grammar written out (BNF-style) and lessons learned.
