# Algorithms, Lambdas, and Ranges

Here's a loop you've written in C:

```c
int count = 0;
for (size_t i = 0; i < n; i++)
    if (scores[i] >= 50) count++;
```

And here it is in C++:

```cpp-frag
auto passed = std::ranges::count_if(scores, [](int s) { return s >= 50; });
```

The second one says *what* it does. The name `count_if` tells you there's no
early exit, no side effect, no off-by-one. This chapter is about the
`<algorithm>` library and the little anonymous functions — lambdas — that
make it pleasant.

## Lambdas

A lambda is a function you write inline, right where you need it:

```cpp
#include <algorithm>
#include <print>
#include <string>
#include <vector>

int main()
{
    auto square = [](int x) { return x * x; };
    std::println("{}", square(9));

    int threshold = 50;
    std::vector<int> scores{12, 80, 50, 49, 97};
    auto above = [threshold](int s) { return s >= threshold; };   // captures threshold
    std::println("{} passed", std::ranges::count_if(scores, above));

    int calls = 0;
    auto counter = [&calls] { ++calls; };     // captures by reference
    counter(); counter();
    std::println("called {} times", calls);

    std::vector<std::string> names{"grace", "Ada", "linus", "Ken"};
    std::ranges::sort(names, [](const std::string &a, const std::string &b) {
        return a.size() < b.size();           // custom ordering
    });
    std::println("{}", names);
}
```

Anatomy: `[captures](params) { body }`. The **capture list** is the new
part. C callbacks need a `void *ctx` to carry state; a lambda carries its
state *inside itself*:

| Capture | Meaning |
|---|---|
| `[]` | nothing — like a plain C function |
| `[x]` | copy `x` into the lambda |
| `[&x]` | refer to `x` (lambda must not outlive it!) |
| `[=]` / `[&]` | everything used, by copy / by reference |
| `[this]` | the current object (inside member functions) |
| `[v = std::move(v)]` | init-capture: move something in |

Under the hood a lambda is an unnamed struct with the captures as members and
an `operator()` — you wrote exactly that by hand with `FileCloser` in chapter
9. The compiler can inline it completely, which is why `std::sort` with a
lambda is faster than C's `qsort` with a function pointer.

:::watch
`[&]` capture + storing the lambda for later = dangling references. If a lambda
outlives the scope it was created in (stored in a member, passed to a thread,
returned), capture **by value**. This is the lambda version of "returning a
pointer to a local".
:::

## `std::function`: storing any callable

When you need to store "some callable with this signature" — a callback in a
struct, a table of commands — use `std::function`:

```cpp
#include <functional>
#include <map>
#include <print>
#include <string>

int main()
{
    std::map<std::string, std::function<double(double, double)>> ops{
        {"+", [](double a, double b) { return a + b; }},
        {"*", [](double a, double b) { return a * b; }},
        {"max", [](double a, double b) { return a > b ? a : b; }},
    };
    for (const auto &[name, fn] : ops)
        std::println("{} -> {}", name, fn(3, 4));
}
```

It has a small cost (type erasure, maybe a heap allocation). Templates/`auto`
parameters are zero-cost; `std::function` is flexible. Use templates in hot
paths, `std::function` for stored callbacks.

## The algorithms you'll actually use

Everything below has a classic iterator form (`std::sort(v.begin(), v.end())`)
and a C++20 ranges form (`std::ranges::sort(v)`). Prefer ranges.

| Want to... | Algorithm |
|---|---|
| sort / check sorted | `sort`, `stable_sort`, `is_sorted`, `nth_element`, `partial_sort` |
| search | `find`, `find_if`, `binary_search`, `lower_bound`, `upper_bound`, `equal_range` |
| count / test | `count`, `count_if`, `all_of`, `any_of`, `none_of` |
| transform | `transform`, `for_each`, `fill`, `iota` (`<numeric>`), `generate` |
| reduce | `std::accumulate`, `std::reduce`, `std::ranges::fold_left` (C++23) |
| reorder | `reverse`, `rotate`, `shuffle`, `partition`, `unique` |
| min/max | `min_element`, `max_element`, `minmax_element`, `clamp` |
| remove | `std::erase(v, x)`, `std::erase_if(v, pred)` (C++20) |

`nth_element` deserves a special mention: it finds the k-th smallest element
in O(n) on average — medians and top-k without a full sort.

## Ranges and views: pipelines

Views are lazy, non-owning adaptors you can chain with `|`:

```cpp
#include <print>
#include <ranges>
#include <vector>

int main()
{
    std::vector<int> v{1, 2, 3, 4, 5, 6, 7, 8, 9, 10};

    auto evens_squared = v
        | std::views::filter([](int x) { return x % 2 == 0; })
        | std::views::transform([](int x) { return x * x; });

    for (int x : evens_squared) std::print("{} ", x);   // 4 16 36 64 100
    std::println("");

    for (auto [i, x] : std::views::enumerate(v) | std::views::take(3))
        std::println("v[{}] = {}", i, x);

    auto squares = std::views::iota(1, 6)
        | std::views::transform([](int x) { return x * x; })
        | std::ranges::to<std::vector>();                 // materialize (C++23)
    std::println("{}", squares);
}
```

Nothing is computed until you iterate — `filter` and `transform` just wrap
the range. No temporary vectors. Useful views: `filter`, `transform`, `take`,
`drop`, `reverse`, `iota`, `enumerate`, `zip`, `split`, `chunk`, `keys`,
`values`, `join`.

:::tip
Write the plain loop first if the pipeline gets hard to read. Algorithms are
for clarity; a 6-stage view pipeline with nested lambdas is not clear. Rust's
iterators and Zig's... well, Zig's `for` loops — are the same trade-off.
:::

## Exercises & Projects

### Drills

- Rewrite three loops from your earlier exercises as algorithms. Did any get less clear?
- Make a lambda capturing a local by reference, store it in a `std::function`, return it from a function, and call it. Run under ASan.
- Sort a `vector<std::string>` case-insensitively with a lambda.
- Use `std::ranges::nth_element` to find the median of 1,000,001 random ints. Check against a full sort.
- Print `sizeof` of a lambda that captures nothing, one int, and two doubles.

### Exercises

1. Write `top_k(const std::vector<T>&, k, comp)` using `std::partial_sort_copy`, and compare to `nth_element` + sort.
2. Implement run-length encoding with `std::ranges::chunk_by` (C++23) or a manual loop; decode it back and test the round-trip.
3. Build a command table `std::unordered_map<std::string, std::function<void(std::span<const std::string>)>>` and a mini shell that dispatches `echo`, `sum`, `sort`, `quit`.
4. Use `std::views::zip` to compute the dot product of two vectors, then a moving average with `std::views::slide`.
5. Rewrite the Dijkstra from chapter 13 so that the "neighbors" function is a lambda passed in — then reuse it for an 8-direction grid and a weighted graph.

### ⭐ Project: logscope — a log analyzer

- **Time:** 1 week.
- **Roadmap:** codingchallenges-style data tool (§13); practices exactly the skills used in backend/infra interviews: parsing, aggregation, top-k.
- **Teaches:** algorithms, lambdas, views, maps, efficient parsing with `string_view`.
- **MVP:**
  - Parse a web server access log (Common/Combined Log Format; generate a few million lines with a script, or use a real one) without copying each line into new strings (`string_view` + `from_chars`).
  - Report: requests per status code, top 10 paths, top 10 IPs, requests per minute (as a terminal histogram), p50/p95/p99 response size via `nth_element`.
  - Filters on the command line: `--status 5xx`, `--since 10:00`, `--path-prefix /api`, composed as a vector of predicate lambdas.
- **Extensions:**
  - `--follow` mode that tails a growing file and refreshes the report every second.
  - Detect anomalies: minutes whose count is > 3σ from the rolling mean.
  - Process the file in parallel chunks (come back after chapter 19).
- **Done when:**
  - Processes 1 GB in a reasonable time (record MB/s at `-O2`) with flat memory use.
  - Output checked against `awk`/`sort | uniq -c` one-liners on a sample file.
  - README with architecture, performance numbers, and one flame graph (`perf record -g`, see chapter 20).
