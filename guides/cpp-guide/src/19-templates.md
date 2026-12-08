# Templates

## What to expect from this chapter

You've been using templates since chapter 2: `std::vector<int>`,
`std::optional<std::string>`, `std::unique_ptr<Node>`. A template is code with
holes for types (or values), which the compiler fills in to make a separate,
fully typed, fully optimized version for each set of arguments you use. It's
how C++ does generic code without C's `void *` (which loses type checking) or
macros (which lose everything else), and it's what Zig does with `comptime T:
type`.

This chapter covers writing function templates and class templates, how the
compiler deduces template arguments, non-type parameters, specialization, and
variadic templates. Chapter 20 adds **concepts**, which turn template errors
from pages of noise into one clear line.

## Function templates

```cpp
#include <print>
#include <string>

template <typename T>
T max_of(T a, T b)
{
    return a > b ? a : b;
}

int main()
{
    std::println("{}", max_of(3, 7));                     // T = int
    std::println("{}", max_of(2.5, 1.5));                 // T = double
    std::println("{}", max_of<std::string>("pear", "apple")); // T given explicitly
}
```

```
7
2.5
pear
```

`template <typename T>` declares a template parameter `T` that stands for a
type. When you call `max_of(3, 7)`, the compiler **deduces** `T = int` from the
arguments and **instantiates** `max_of<int>`: a real function, compiled just as
if you'd written it for `int`. `max_of(2.5, 1.5)` instantiates a second one for
`double`. There's no runtime cost and no indirection; it's code generation with
type checking.

(`typename` and `class` mean the same thing in a template parameter list. This
book uses `typename`.)

### Deduction failures

Every argument deducing `T` must agree:

```cpp-err
template <typename T>
T max_of(T a, T b) { return a > b ? a : b; }

int main() { return max_of(1, 2.0); }
```

GCC 16 lays the explanation out as a tree:

```
error: no matching function for call to 'max_of(int, double)'
  • there is 1 candidate
    • candidate 1: 'template<class T> T max_of(T, T)'
      • template argument deduction/substitution failed:
        •   deduced conflicting types for parameter 'T' ('int' and 'double')
```

Fix it by converting an argument, or by naming the type: `max_of<double>(1,
2.0)`.

### Errors inside templates

The template body is checked when it's instantiated. Call `max_of` with a type
that has no `>`, and the error points *inside* the template:

```
error: no match for 'operator>' (operand types are 'S' and 'S')
```

For a three-line template that's fine. For a template from the standard
library, the error can be dozens of lines deep in library internals, the
infamous C++ template error. Chapter 20's concepts fix that by stating
requirements on `T` up front.

## Class templates

```cpp
#include <array>
#include <cstddef>
#include <print>

template <typename T, std::size_t N>
class RingBuffer {
public:
    void push(const T& x)
    {
        data_[head_] = x;
        head_ = (head_ + 1) % N;
        if (size_ < N) ++size_;
    }
    std::size_t size() const { return size_; }
    const T& oldest() const { return data_[(head_ + N - size_) % N]; }

private:
    std::array<T, N> data_{};
    std::size_t head_ = 0;
    std::size_t size_ = 0;
};

int main()
{
    RingBuffer<int, 3> rb;
    for (int i = 1; i <= 5; ++i) rb.push(i);
    std::println("{} {}", rb.size(), rb.oldest()); // holds 3, 4, 5
}
```

This prints `3 3`. `RingBuffer<int, 3>` is a type; `RingBuffer` alone isn't,
until you give it arguments.

`std::size_t N` is a **non-type template parameter**: a value known at compile
time, here the capacity. It becomes part of the type (`RingBuffer<int, 3>` and
`RingBuffer<int, 4>` are different types), and the storage is a fixed
`std::array<T, N>` with no heap allocation. That's the same trade-off as Zig's
comptime parameters: a fixed size is faster and checked at compile time, but
each distinct `N` is separate code.

### Class template argument deduction

For class templates, the arguments can often be deduced from the constructor
(CTAD, C++17):

```cpp-frag
template <typename T>
struct Pair { T first; T second; };

Pair p{1, 2};            // Pair<int>
std::vector v{1.5, 2.5}; // std::vector<double>
std::pair q{1, "one"};   // std::pair<int, const char*>
```

## Templates live in headers

The compiler needs a template's full definition wherever it's instantiated, so
templates are defined in headers, not split into a declaration and a separate
`.cpp` file. That's why most of the standard library is headers, and why heavy
template use makes compilation slower: every file that uses `std::vector<int>`
compiles `std::vector<int>`. Modules (chapter 33) reduce the cost.

## Specialization

A template can have a different implementation for particular arguments:

```cpp-frag
template <typename T>
std::string type_name() { return "something"; }

template <>
std::string type_name<int>() { return "int"; }   // a full specialization for int
```

You've already specialized two standard templates, `std::formatter` and
`std::hash` (chapter 15): that's the main way you'll use specialization,
plugging your types into generic library code. Class templates can also be
partially specialized (for example, for all pointer types) when a family of
arguments needs a different layout; `std::vector<bool>`'s bit-packing is the
famous (and much regretted) example.

## Variadic templates and fold expressions

A template can take any number of arguments:

```cpp
#include <print>

template <typename... Ts>
auto sum(Ts... xs)
{
    return (xs + ... + 0); // fold expression: x1 + (x2 + (... + 0))
}

template <typename... Ts>
void print_all(const Ts&... xs)
{
    ((std::print("{} ", xs)), ...); // call print once per argument
    std::println("({} args)", sizeof...(xs));
}

int main()
{
    std::println("{} {}", sum(1, 2, 3), sum(1.5, 2));
    print_all(1, "two", 3.0);
}
```

```
6 3.5
1 two 3 (3 args)
```

`typename... Ts` is a **parameter pack**: zero or more types. `Ts... xs`
declares a matching pack of function parameters. A **fold expression** like
`(xs + ... + 0)` expands the pack with an operator; `(expr, ...)` repeats an
expression for each element using the comma operator. `sizeof...(xs)` counts
the arguments. This is how `std::println`, `std::make_unique` and
`std::tuple` accept any number of arguments, type-safely, with no
`va_list`. And it's the mechanism behind chapter 16's `overloaded` helper.

## Generic code with `auto` parameters

C++20 allows `auto` in a function's parameter list, which makes it a template
without the `template` line:

```cpp-frag
auto add(auto a, auto b) { return a + b; }   // same as template <typename A, typename B>
```

It's convenient for short helpers and lambdas, with the same costs and error
messages as any template. Chapter 20 shows how to constrain it.

:::good Write a template only when you have two real uses.
```cpp-avoid
template <typename T>
class ConfigLoader { ... };   // instantiated for exactly one T, ever
```
```cpp-prefer
class ConfigLoader { ... };   // ordinary code: faster to compile, clearer errors
```
Templates cost compile time, make errors longer and move code into headers.
Generalize when a second, real use appears, not in anticipation. Core
Guidelines T.1 ("Use templates to raise the level of abstraction of code") is
about real abstraction; T.2 and T.3 cover algorithms and containers, the main uses.
:::

:::good Prefer a constrained template to `void*` or a macro.
```cpp-avoid
void sort(void* base, std::size_t n, std::size_t size, int (*cmp)(const void*, const void*));
#define MAX(a, b) ((a) > (b) ? (a) : (b))
```
```cpp-prefer
template <typename T> T max_of(T a, T b);   // (with a concept, chapter 20)
std::ranges::sort(v);                       // typed, inlined, often faster than qsort
```
`void*` generics throw away type checking and prevent inlining; macros evaluate
arguments twice and ignore scope. Templates keep both the types and the speed.
Core Guidelines T.5, ES.31.
:::

:::std
Professional C++ uses the standard library's templates constantly and writes
its own mainly for containers, algorithms and small utilities, defined in
headers, with concepts (chapter 20) on every template parameter in modern code.
Specializations of `std::formatter` and `std::hash` integrate user types.
Variadic templates are mostly library internals.
:::

## Summary

- `template <typename T>` makes a function or class generic; each set of
  arguments is instantiated as separate, fully typed code.
- Function template arguments are deduced from call arguments and must agree;
  class template arguments can be deduced from constructors (CTAD).
- Errors appear at instantiation, often deep inside the template.
- Non-type parameters (`std::size_t N`) put compile-time values in the type.
- Templates are defined in headers.
- Specializations customize a template for particular arguments
  (`std::formatter`, `std::hash`).
- Variadic templates take any number of arguments; fold expressions expand them;
  `auto` parameters make abbreviated function templates.

## Exercises & Projects

### Drills

- Call `max_of(1, 2.0)` and read the whole error tree. Fix it two ways.
- Call `max_of` with a struct that has no `>`.
- Instantiate `RingBuffer` with two different `N` and print whether they're the same type (`std::is_same_v`).
- Use CTAD to create a `std::pair`, a `std::vector` and a `std::array`.
- Write a variadic `count_args(...)` that returns `sizeof...`.
- Specialize a function template for `std::string`.

### Exercises

Test-first.

1. `template <typename T> void swap_values(T& a, T& b)`, tested with ints, strings and a move-only type (`std::unique_ptr<int>`), which forces you to use `std::move`.
2. `template <typename T, std::size_t N> class FixedStack` with `push` (throwing when full), `pop` and `top`.
3. `template <typename Container> auto sum_all(const Container& c)` working for a vector, an array and a list of ints or doubles.
4. A variadic `template <typename... Ts> std::string join(std::string_view sep, const Ts&... xs)` that formats each argument with `std::format("{}", x)`.
5. Make chapter 14's `TreeMap` a `template <typename K, typename V>`, with tests for `<std::string, int>` and `<int, std::string>`.

### ⭐ Project: mat, a compile-time-sized matrix

- **Time:** 2 sessions.
- **Roadmap:** chapter 15's `Matrix`, made generic: the vector and matrix types for the ray tracer (#14b) and 3-D graphics, with dimensions checked at compile time.
- **Teaches:** class templates with type and non-type parameters, operators on templates, deduction and CTAD, `static_assert` on template parameters, specialization.
- **MVP:**
  - `template <typename T, std::size_t R, std::size_t C> class Mat` storing a `std::array<T, R * C>`, with `operator()(r, c)`, `+`, `-`, scalar `*`, `transpose()` returning `Mat<T, C, R>`, and `==`.
  - Matrix multiplication `Mat<T, R, K> * Mat<T, K, C> -> Mat<T, R, C>` as a function template, so multiplying mismatched sizes is a **compile** error.
  - Aliases `using Vec3 = Mat<double, 3, 1>;` and `using Mat4 = Mat<double, 4, 4>;`, with `dot` and `cross` for `Vec3`.
  - A `std::formatter` specialization for every `Mat<T, R, C>` (a partial specialization: `template <typename T, std::size_t R, std::size_t C> struct std::formatter<Mat<T, R, C>>`).
- **Build it step by step:**
  1. Create the project with `play new cpp mat` with tests; everything lives in `mat.hpp`. *Check: `play test mat` runs.*
  2. Write the class template with storage, `operator()`, and a constructor from `std::initializer_list<T>` that throws on the wrong count. *Check: a `Mat<int, 2, 3>` reads back its six elements.*
  3. Write `+`, `-`, scalar `*` and `==` as **hidden friends**: `friend` functions defined inside the class body, as chapter 15 did for `Vec2`. They're found only through their arguments, which keeps them out of every other overload set, and inside a class template they can just say `Mat` for the current type. *Check: tests on `int` and `double` matrices.*
  4. Write multiplication as a free function template. *Check: a 2×3 times 3×2 product is right, and a commented-out 2×3 times 2×3 line fails to compile (keep the line commented out, with the compiler's error quoted in the README).*
  5. Write `transpose`, `identity()` (as a static member, only for square matrices: `static_assert(R == C)` inside it), `dot` and `cross`. *Check: `cross(x_axis, y_axis) == z_axis`; calling `identity()` on a non-square type fails to compile.*
  6. Write the formatter. *Check: `std::println("{}", Mat4::identity())` prints a 4×4 grid.*
  7. Compare with chapter 15's runtime-sized `Matrix` on 4×4 multiplications in a loop, built with `-O2`. *Check: the timings are in the README, with an explanation of the difference.*
- **Extensions:**
  - Rotation, scaling and translation matrices for 3-D graphics, and transforming a `Vec3`.
  - A `Mat` specialization for `T = bool` that packs bits.
- **Done when:** dimension errors are compile errors, every operation is tested for at least two element types, the formatter works for any size, and the README compares the two matrix designs.
