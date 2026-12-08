# Concepts

## What to expect from this chapter

Chapter 19's templates accept any type, and find out whether it works only
when they're instantiated, deep inside the template body. **Concepts** (C++20)
let a template state its requirements up front: "`T` must be totally ordered",
"`R` must be a random-access range", "`S` must have an `area()` returning a
number". The compiler checks the requirements at the call site, picks between
overloads based on them, and when a type doesn't qualify, says which
requirement failed.

Concepts also document. `template <std::integral T>` tells a reader what `T`
may be, which `template <typename T>` never did. This chapter covers the
standard concepts, the three ways to apply them, writing your own with
`requires` expressions, and overloading on concepts.

## Constraining a template

```cpp-frag
#include <concepts>

template <std::totally_ordered T>
T max_of(T a, T b)
{
    return a > b ? a : b;
}
```

`std::totally_ordered T` instead of `typename T` means "any `T` that satisfies
the concept `std::totally_ordered`": it has `<`, `>`, `<=`, `>=`, `==` and `!=`,
with consistent meanings. Call it with a type that doesn't:

```cpp-err
#include <concepts>

template <std::totally_ordered T>
T max_of(T a, T b) { return a > b ? a : b; }

struct S {};

int main() { max_of(S{}, S{}); }
```

```
error: no matching function for call to 'max_of(S, S)'
  ...
        • constraints not satisfied
          • required for the satisfaction of '__weakly_eq_cmp_with<_Tp, _Tp>' [with _Tp = S]
          • required for the satisfaction of 'equality_comparable<_Tp>' [with _Tp = S]
          • required for the satisfaction of 'totally_ordered<T>' [with T = S]
```

Honesty first: this message is *longer* than chapter 19's unconstrained one
(about 60 lines against 7 for this tiny example). The benefit isn't length. It's
**where** and **what**: the error is at your call, not inside the template, and
it names the requirement you broke (`S` isn't `equality_comparable`, so it isn't
`totally_ordered`). Read from the bottom of the "required for" chain up.

The difference is dramatic with library templates. `std::sort` on a
`std::list` (which can't be sorted that way: its iterators aren't
random-access) produces 34 lines of errors from inside `<bits/stl_algo.h>`.
The constrained `std::ranges::sort` says at the call:

```
error: no match for call to '(const std::ranges::__sort_fn) (std::__cxx11::list<int>&)'
        • constraints not satisfied
          • required for the satisfaction of 'random_access_range<_Range>' [with _Range = std::__cxx11::list<int>&]
```

The list isn't a random-access range. (Sort a list with its member `l.sort()`.)

## The standard concepts

The `<concepts>`, `<iterator>` and `<ranges>` headers define the concepts you'll
use most:

| Concept | Satisfied by |
|---|---|
| `std::integral<T>`, `std::floating_point<T>` | integer types; `float`, `double`, ... |
| `std::signed_integral<T>`, `std::unsigned_integral<T>` | as named |
| `std::same_as<T, U>`, `std::convertible_to<From, To>` | type relationships |
| `std::derived_from<D, B>` | `D` inherits from `B` |
| `std::equality_comparable<T>`, `std::totally_ordered<T>` | `==`; all six comparisons |
| `std::copyable<T>`, `std::movable<T>`, `std::regular<T>` | value-type behavior |
| `std::invocable<F, Args...>`, `std::predicate<F, Args...>` | callable with those arguments (returning `bool`) |
| `std::ranges::range<R>`, `std::ranges::random_access_range<R>` | iterable; with random access |

## Three ways to write a constraint

```cpp-frag
// 1. a concept instead of `typename`
template <std::integral T>
T gcd(T a, T b);

// 2. a requires-clause, for anything more complex
template <typename T>
    requires std::integral<T> && (sizeof(T) >= 4)
T gcd_wide(T a, T b);

// 3. an abbreviated function template: `Concept auto`
auto gcd_any(std::integral auto a, std::integral auto b);
```

All three constrain the same way. Use the first for simple single-concept
parameters, the second when the condition combines concepts or involves
several parameters, and the third for short functions and lambdas.

## Writing your own concepts

A **requires expression** lists operations a type must support; a `concept`
names it:

```cpp-frag
template <typename T>
concept Shape = requires(const T& s) {
    { s.area() } -> std::convertible_to<double>;
    { s.name() } -> std::convertible_to<std::string>;
};
```

Read it as: "a `T` is a `Shape` if, for a `const T& s`, `s.area()` compiles and
returns something convertible to `double`, and `s.name()` compiles and returns
something convertible to `std::string`". Nothing is ever executed; it's checked
at compile time. A concept is just a compile-time `bool`, so
`static_assert(Shape<Square>);` tests it.

That's **structural** typing: any type with the right operations is a `Shape`,
without inheriting from anything, much like Zig's `anytype` with the
requirements written down.

## The whole picture

```cpp
#include <concepts>
#include <list>
#include <print>
#include <ranges>
#include <string>
#include <vector>
template <std::totally_ordered T>
T max_of(T a, T b) { return a > b ? a : b; }
template <typename T>
concept Shape = requires(const T& s) {
    { s.area() } -> std::convertible_to<double>;
    { s.name() } -> std::convertible_to<std::string>;
};
struct Square { double side; double area() const { return side * side; } std::string name() const { return "square"; } };
void describe(const Shape auto& s) { std::println("{} with area {}", s.name(), s.area()); }
std::string kind(std::integral auto) { return "integer"; }
std::string kind(std::floating_point auto) { return "floating point"; }
template <std::ranges::range R>
    requires std::integral<std::ranges::range_value_t<R>>
auto total(const R& r) { long long t = 0; for (auto x : r) t += x; return t; }
int main()
{
    std::println("{}", max_of(3, 9));
    describe(Square{3});
    std::println("{} {}", kind(42), kind(4.2));
    std::println("{} {}", total(std::vector{1, 2, 3}), total(std::list{4, 5}));
    static_assert(Shape<Square>);
    static_assert(!Shape<int>);
}
```

```
9
square with area 9
integer floating point
6 9
```

Three things to notice in that program:

- `describe(const Shape auto& s)` accepts `Square` (or any future type with
  `area()` and `name()`), and rejects anything else at the call, with
  "constraints not satisfied" naming `Shape`.
- `kind` is **overloaded on concepts**: one version for integers, one for
  floating point. The compiler picks the one whose constraints are satisfied
  (and if both are, the more constrained one). That replaces older tricks like
  `std::enable_if` and tag dispatch, which you'll still see in older code.
- `total` constrains a range *and* its element type with a requires-clause, so
  it works for a `std::vector` and a `std::list` of integers and nothing else.

:::good Constrain every template parameter.
```cpp-avoid
template <typename T>
T average(const std::vector<T>& v);    // works for strings? for pointers?
```
```cpp-prefer
template <typename T>
    requires std::integral<T> || std::floating_point<T>
T average(const std::vector<T>& v);
```
An unconstrained template accepts types it can't handle and fails somewhere
inside. A constrained one documents its requirements, fails at the call, and
can be overloaded cleanly. Core Guidelines T.10 ("Specify concepts for all
template arguments") and T.11 ("Whenever possible use standard concepts").
:::

:::good Prefer standard concepts; define your own around meaningful abstractions.
```cpp-avoid
template <typename T>
concept HasPlus = requires(T a, T b) { a + b; };   // syntax, not meaning
```
```cpp-prefer
template <typename T>
concept Number = std::integral<T> || std::floating_point<T>;
```
A concept should describe a kind of thing (a number, a shape, a range), not a
single operation. Single-operation concepts are easy to satisfy by accident
(`std::string` has `+`). Core Guidelines T.20 ("Avoid 'concepts' without
meaningful semantics").
:::

:::std
Modern C++ code constrains templates with standard concepts where they fit and
with small named concepts for domain abstractions, overloads on concepts
instead of `enable_if`, tests concepts with `static_assert`, and uses the
constrained `std::ranges` algorithms. Core Guidelines T.10–T.26.
:::

## Summary

- A concept is a named compile-time predicate on types; `template <Concept T>`,
  `requires` clauses and `Concept auto` parameters apply it.
- Constraint failures are reported at the call site, naming the unsatisfied
  concept; read the "required for" chain from the bottom.
- `<concepts>`, `<iterator>` and `<ranges>` provide `integral`,
  `totally_ordered`, `invocable`, `random_access_range` and many more.
- `requires (const T& x) { { expr } -> concept; }` checks that expressions
  compile and what they return; `concept Name = ...;` names it.
- Overloads can be selected by concept; the more constrained one wins.
- Constrain every template parameter; prefer standard concepts.

## Exercises & Projects

### Drills

- Call a `std::totally_ordered`-constrained function with a struct that has no comparisons, and find the concept in the error.
- `std::sort` and `std::ranges::sort` a `std::list` and compare the errors.
- `static_assert` that `int` is `std::integral` and `double` isn't.
- Write `void show(std::floating_point auto x)` and call it with an `int`.
- Add `bool operator==(const S&) const = default;` and `<=>` to a struct and confirm it now satisfies `std::totally_ordered`.
- Write a two-line concept and test it with `static_assert` on three types.

### Exercises

1. Constrain chapter 19's `max_of`, `sum_all` and `RingBuffer` with appropriate standard concepts.
2. A `concept Container` requiring `begin()`, `end()` and `size()`, and a `print_container(const Container auto&)`; test with vector, list, string and a type that should fail.
3. Overload `describe(auto x)` three ways: for `std::integral`, for `std::floating_point`, and for `std::ranges::range` (printing each element).
4. A `Hashable` concept (there's `std::hash<T>{}(x)` returning `std::size_t`) and a function template that builds an `std::unordered_set` from a vector, constrained by it.
5. Constrain chapter 19's `Mat` multiplication so `T` must be a `Number` (your concept), and test that `Mat<std::string, 2, 2>` is rejected at the right place.

### ⭐ Project: genalgo, a small constrained algorithm library

- **Time:** 2 sessions.
- **Roadmap:** the "generic algorithms" exercise behind the roadmap's data-structures lab; the C++ answer to C's `qsort(void*, ...)`.
- **Teaches:** writing constrained function templates, standard concepts for ranges and callables, custom concepts, concept-based overloading, testing with `static_assert` and runtime tests.
- **MVP:**
  - `my::find_if(range, pred)`, `my::count_if`, `my::accumulate(range, init, op)`, `my::min_element`, `my::is_sorted`, `my::binary_search`, `my::insertion_sort`, `my::merge_sort`, each a function template constrained with `std::ranges::range`/`random_access_range`, `std::predicate`, `std::invocable` and `std::totally_ordered` (or a custom comparator).
  - Each checked against the `std::ranges` version on random data.
  - Negative tests: a comment-documented list of calls that must not compile (sorting a list, a predicate returning a string, comparing a type without `<`), each confirmed by trying it.
- **Build it step by step:**
  1. Create the project with `play new cpp genalgo` with tests; the library is `genalgo.hpp`. *Check: `play test genalgo` runs.*
  2. Write `find_if` and `count_if` with `std::ranges::range R` and `std::predicate<std::ranges::range_reference_t<R>> P`. *Check: tests on vectors, lists, strings and arrays, with lambdas.*
  3. Write `accumulate` with an `std::invocable` operation. *Check: summing, multiplying, and concatenating strings.*
  4. Write `min_element`, `is_sorted` and `binary_search`, the last requiring `random_access_range`. *Check: `binary_search` on a `std::list` doesn't compile; agree with `std::ranges` on random sorted vectors.*
  5. Write `insertion_sort` and `merge_sort`, with an optional comparator defaulting to `std::ranges::less`. *Check: random tests against `std::ranges::sort`, including sorting descending with `std::ranges::greater`.*
  6. Write the negative tests: for each, a short file that must fail to compile, and a Makefile target that compiles each and expects failure (`! $(CXX) ... 2>/dev/null`). *Check: `make negative` passes.*
  7. Time `merge_sort` against `std::ranges::sort` on a million ints with `-O2`. *Check: recorded in the README.*
- **Extensions:**
  - Make `merge_sort` work on any `std::ranges::bidirectional_range`, and compare with `std::ranges::stable_sort`.
  - Add projections (a third parameter that maps elements before comparing), as `std::ranges` algorithms have.
- **Done when:** every algorithm matches `std::ranges` on random tests, every template parameter is constrained, the negative-compile tests pass, and the README shows one of your constraint errors next to the unconstrained equivalent.
