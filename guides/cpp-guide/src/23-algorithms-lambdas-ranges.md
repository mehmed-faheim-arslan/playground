# Algorithms, Lambdas and Ranges

## What to expect from this chapter

Most loops do one of a handful of things: find something, count things, sort,
transform each element, keep some elements, sum them up. C writes each one by
hand, every time, with every chance of an off-by-one. The C++ standard library
has them all as **algorithms**, tested and often faster than hand-written loops,
and since C++20 they work on whole containers (**ranges**) and compose into
pipelines (**views**). The glue is the **lambda**, an inline function that can
capture local variables, which replaces C's function-pointer-plus-`void*`
callbacks.

This chapter covers lambdas and their captures, the `std::ranges` algorithms,
projections, views and pipelines, and when a plain loop is still better.

## Lambdas

```cpp
#include <algorithm>
#include <print>
#include <vector>

int main()
{
    std::vector<int> v{5, 3, 8, 1, 9, 2};
    int threshold = 4;

    auto is_big = [threshold](int x) { return x > threshold; };

    std::println("{} big values, first is {}",
                 std::ranges::count_if(v, is_big), *std::ranges::find_if(v, is_big));
}
```

```
3 big values, first is 5
```

`[threshold](int x) { return x > threshold; }` is a **lambda expression**: an
unnamed function written where it's used. The parts:

- `[threshold]`, the **capture list**: local variables the lambda can use, here
  `threshold` copied in.
- `(int x)`, the parameters, as for any function.
- `{ return x > threshold; }`, the body. The return type is deduced.

Under the hood, a lambda is an object of an unnamed class with an `operator()`
and the captured variables as members, a **function object**. Because the
compiler knows exactly which function it is, a lambda passed to an algorithm is
usually inlined completely, which is why `std::ranges::sort` with a lambda beats
C's `qsort` with a function pointer.

### Captures

| Capture | Means |
|---|---|
| `[]` | nothing |
| `[x]` | copy `x` |
| `[&x]` | refer to `x` |
| `[=]` | copy whatever the body uses |
| `[&]` | refer to whatever the body uses |
| `[this]`, `[*this]` | the current object, by pointer or by copy |
| `[n = 0]`, `[p = std::move(ptr)]` | a new member, initialized as given |

```cpp
#include <print>

int main()
{
    int counter = 0;
    auto increment = [&counter] { ++counter; }; // changes the outer variable
    increment();
    increment();

    auto next_id = [n = 0]() mutable { return ++n; }; // its own state
    next_id();
    std::println("{} {}", counter, next_id());
}
```

This prints `2 2`. A lambda's copied captures are `const` unless it's marked
`mutable`.

:::watch
A lambda that captures by reference must not outlive what it refers to. This
compiles cleanly:

```cpp-frag
std::function<int()> make()
{
    int local = 42;
    return [&local] { return local; };   // returns a reference to a dead local
}
```

and AddressSanitizer (with `ASAN_OPTIONS=detect_stack_use_after_return=1`)
reports `stack-use-after-return` when it's called. Capture by value (`[local]`
or `[=]`) for lambdas that are stored or returned; capture by reference for
lambdas used immediately, like algorithm arguments. Core Guidelines F.52 and
F.53.
:::

### Generic lambdas and `std::function`

A lambda with `auto` parameters is a template (chapter 19):

```cpp-frag
auto add = [](auto a, auto b) { return a + b; };
add(1, 2);                          // 3
add(std::string{"a"}, "b");         // "ab"
```

Every lambda has its own unique type, so to store "some function taking an
`int` and returning an `int`" in a member or a container, use `std::function`:

```cpp-frag
std::function<int(int)> f = [](int x) { return x + 1; };
std::vector<std::function<void()>> callbacks;
```

`std::function` erases the lambda's type and may allocate, so it's slower to
call; prefer templates or `auto` where the type can be known.

## Algorithms

The `std::ranges` algorithms (in `<algorithm>`, C++20) take a whole container:

| Algorithm | Does |
|---|---|
| `find`, `find_if`, `contains` | first matching element (an iterator; compare with `end()`) |
| `count`, `count_if`, `all_of`, `any_of`, `none_of` | counting and testing |
| `sort`, `stable_sort`, `partial_sort`, `nth_element` | ordering |
| `min`, `max`, `minmax`, `min_element`, `max_element` | extremes |
| `copy`, `copy_if`, `transform`, `fill`, `reverse`, `rotate` | modifying sequences |
| `remove`, `remove_if`, `unique` | (use `std::erase_if` for containers) |
| `binary_search`, `lower_bound`, `upper_bound`, `equal_range` | searching sorted ranges |
| `fold_left` (C++23) | reduce to a single value |

And from `<numeric>`, `std::accumulate`, `std::iota` and friends, which take
iterator pairs (`v.begin(), v.end()`, chapter 24). C++23 added range versions
of only some of them: `std::ranges::iota(v, 1)` exists, and `fold_left`
replaces `accumulate`.

```cpp-frag
std::ranges::sort(v);                                    // ascending
std::ranges::sort(v, std::ranges::greater{});            // descending
auto total = std::ranges::fold_left(v, 0, std::plus{});  // sum
bool has_neg = std::ranges::any_of(v, [](int x) { return x < 0; });
```

### Projections

Most `std::ranges` algorithms take a **projection**: a function applied to each
element before comparing. To sort people by age, project to the member:

```cpp-frag
struct Person { std::string name; int age; };

std::ranges::sort(people, {}, &Person::age);               // {} = default comparison
auto oldest = std::ranges::max(people, {}, &Person::age);
```

`&Person::age` is a pointer to a data member, and projecting through it reads
the member. No comparison lambda to write, and nothing to get backwards.

:::good Use an algorithm instead of a raw loop when one fits.
```cpp-avoid
bool found = false;
for (std::size_t i = 0; i < v.size(); ++i) {
    if (v[i].id == target) { found = true; break; }
}
```
```cpp-prefer
bool found = std::ranges::contains(v, target, &Item::id);
```
The algorithm's name says what the loop does, it can't be off by one, and it's
often faster. Core Guidelines ES.1 ("Prefer the standard library to other
libraries and to 'handcrafted code'") and P.3 ("Express intent").
:::

## Views and pipelines

A **view** is a lazy, non-owning range adaptor: it describes a transformation
of a range without computing or storing anything until you iterate. Views
compose with `|`:

```cpp
#include <print>
#include <ranges>
#include <vector>

int main()
{
    std::vector<int> v{1, 2, 3, 5, 8, 9};

    auto squares_of_odds = v | std::views::filter([](int x) { return x % 2 == 1; })
                             | std::views::transform([](int x) { return x * x; });
    std::println("{}", squares_of_odds);

    std::vector<int> owned = squares_of_odds | std::ranges::to<std::vector>();
    std::println("{} {}", owned, std::views::iota(1, 6) | std::views::reverse);
    std::println("{}", std::views::iota(0, 10) | std::views::chunk(4));
}
```

```
[1, 9, 25, 81]
[1, 9, 25, 81] [5, 4, 3, 2, 1]
[[0, 1, 2, 3], [4, 5, 6, 7], [8, 9]]
```

Nothing is computed when `squares_of_odds` is defined; the filter and transform
run element by element as `std::println` iterates. `std::ranges::to<std::vector>()`
(C++23) materializes a view into a container.

The views you'll use most:

| View | Produces |
|---|---|
| `views::filter(pred)`, `views::transform(f)` | matching elements; mapped elements |
| `views::take(n)`, `views::drop(n)`, `views::take_while`, `views::drop_while` | prefixes and suffixes |
| `views::reverse`, `views::iota(a, b)` | reversed; the numbers `a..b-1` |
| `views::enumerate(r)` (C++23) | `(index, element)` pairs |
| `views::zip(a, b)` (C++23) | pairs of elements from both |
| `views::split(r, sep)`, `views::join`, `views::chunk(n)`, `views::slide(n)` | reshaping |
| `views::keys`, `views::values` | the keys or values of a map |

`enumerate` and `zip` give the indexed and parallel loops from the Zig book's
`for (a, b, 0..)`:

```cpp-frag
for (auto [i, person] : std::views::enumerate(people)) std::print("{}:{} ", i, person.name);
for (auto [name, score] : std::views::zip(names, scores)) { ... }
```

:::watch
Views don't own their elements, so a view of a temporary container dangles, as
`std::string_view` does. And some views (`filter`) cache state, so iterating a
`const` view or iterating twice can surprise you. Build a pipeline and use it
immediately, or materialize it with `std::ranges::to`.
:::

## When a loop is better

Algorithms and pipelines are clearer for single, standard operations. For logic
with several steps, early exits with different results, or state carried across
iterations in more than one variable, a plain range-for is often easier to read
than a long pipeline of lambdas. The goal is clarity: pick whichever says what
the code does most directly.

:::std
Modern C++ uses `std::ranges` algorithms with projections, views for simple
pipelines, lambdas capturing by reference only when used immediately and by
value when stored, `std::function` only where type erasure is needed, and
`std::ranges::to` to materialize results. Core Guidelines F.50 ("Use a lambda
when a function won't do"), F.52, F.53, ES.1.
:::

## Summary

- Lambdas `[captures](params) { body }` are inline function objects; `[x]`
  copies, `[&x]` refers, `[n = 0]` creates a member; `mutable` allows changing
  copies.
- Never let a reference-capturing lambda outlive what it captures.
- `auto` parameters make generic lambdas; `std::function` stores any callable.
- `std::ranges` algorithms take whole containers; projections like
  `&Person::age` select what to compare.
- Views (`filter`, `transform`, `take`, `enumerate`, `zip`, ...) compose lazily
  with `|`; `std::ranges::to` materializes them; views don't own.
- Use an algorithm when one fits; a plain loop when the logic is genuinely
  custom.

## Exercises & Projects

### Drills

- Capture a variable by value and by reference, change the original, and call both lambdas.
- Return a reference-capturing lambda from a function and run it under ASan with `detect_stack_use_after_return=1`.
- Sort a vector of structs by two different members with projections.
- Print `views::iota(1, 20) | views::filter(is_prime) | views::take(5)`.
- `views::enumerate` a vector of strings.
- Materialize a view into a `std::set` with `std::ranges::to<std::set>()`.

### Exercises

Test-first.

1. Rewrite three loops from earlier projects (stats, baseconv, wordfreq++) with algorithms, and compare readability and speed.
2. `top_k(std::span<const int>, std::size_t k)` with `std::ranges::partial_sort_copy` or `nth_element`.
3. A pipeline that reads lines (chapter 9's `getline`), keeps those containing a word, numbers them with `enumerate`, and prints the first ten.
4. `std::vector<std::string> words_by_length(std::vector<std::string>)` sorted by length then alphabetically, with a single `sort` and a comparator lambda.
5. A run-length encoder using `std::ranges::adjacent_find` or `views::chunk_by` (C++23).

### ⭐ Project: minisearch, a tiny search engine

- **Time:** 2–3 sessions.
- **Roadmap:** the C++ ladder's "mini search engine": the string tools from chapter 9, the containers from chapter 22 and this chapter's algorithms in one program; reports with chapter 7's `stats`.
- **Teaches:** an inverted index with `std::unordered_map`, algorithms with projections, set intersection, ranking, lambdas, views for output.
- **MVP:**
  - `minisearch DIR` indexes every `.txt` file in a directory (chapter 26's `std::filesystem`; use `std::filesystem::directory_iterator` from the docs for now), then answers queries from stdin.
  - The index maps each lower-cased word to a sorted `std::vector` of `(document, count)`.
  - A query of several words returns documents containing **all** of them, ranked by a score (sum of counts, or TF-IDF as an extension), top 10, with the score.
  - Index statistics at startup (documents, distinct words, average document length) computed with your `stats` library.
- **Build it step by step:**
  1. Create the project with `play new cpp minisearch` with tests, reusing your `words` and lower-casing functions from chapter 9. *Check: `play test minisearch` runs.*
  2. Write `Index::add(doc_id, text)`, counting words per document into a `std::unordered_map<std::string, std::vector<Posting>>`. *Check: a test indexes two small documents and checks the postings of a shared word.*
  3. Write `Index::search(std::span<const std::string>)`: fetch each word's postings, intersect them by document id (`std::ranges::set_intersection` with a projection, on postings sorted by document), and score. *Check: a test where only one of three documents contains both words.*
  4. Rank with `std::ranges::sort` by score descending, then document id, and take the top 10 with `views::take`. *Check: ties are ordered deterministically.*
  5. Load a directory of text files (download a few Project Gutenberg books). *Check: indexing finishes, and statistics print at startup.*
  6. Write the query loop over `std::getline`, printing results with `views::enumerate` for ranks. *Check: queries return plausible documents; an unknown word returns nothing.*
  7. Time indexing and a query with `-O2`, and profile the slowest part (chapter 31 preview: `perf record`). *Check: timings and the slowest function recorded in the README.*
- **Extensions:**
  - TF-IDF scoring, and compare rankings.
  - Phrase queries (store positions in the postings).
  - Prefix queries with a `std::map` of words and `lower_bound`.
- **Done when:** multi-word queries return exactly the documents containing all words, ranking is deterministic and tested, and the code has no hand-written loop that an algorithm with a projection would express more clearly.
