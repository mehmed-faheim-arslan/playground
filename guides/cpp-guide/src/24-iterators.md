# Iterators and Your Own Containers

## What to expect from this chapter

The standard algorithms in chapter 23 work on vectors, lists, maps, strings and
arrays, even though those containers store their elements completely
differently. What connects them is the **iterator**: an object that points at an
element and can move to the next one, with the same interface whatever the
container. Algorithms are written in terms of iterators, so any container that
provides them gets every algorithm, and range-for, for free.

This chapter covers iterators and their categories, how to give your own
container iterators so that the standard library accepts it, generators
(C++23's simplest way to produce a sequence), and what it takes to write a
container that manages raw storage, which is the chapter project.

## Iterators

An iterator generalizes a pointer into an array:

```cpp-frag
std::vector<int> v{1, 2, 3};
auto it = v.begin();      // points at the first element
*it;                      // 1
++it;                     // now at the second
it == v.end();            // false: end() is one past the last
*std::next(v.begin(), 2); // 3
std::distance(v.begin(), v.end());   // 3
```

`begin()` points at the first element and `end()` one **past** the last, so a
range is the half-open interval `[begin, end)`, and an empty range has
`begin() == end()`. A range-for loop is shorthand for:

```cpp-frag
for (auto it = c.begin(); it != c.end(); ++it) {
    auto& x = *it;
    ...
}
```

so anything with `begin()` and `end()` returning iterators works in a range-for.

### Iterator categories

Containers offer different kinds of movement, and the iterator's **category**
says which:

| Category (C++20 concept) | Supports | Example containers |
|---|---|---|
| `std::input_iterator` | `*it`, `++it`, single pass | stream readers, generators |
| `std::forward_iterator` | multiple passes | `std::forward_list`, unordered containers |
| `std::bidirectional_iterator` | also `--it` | `std::list`, `std::map`, `std::set` |
| `std::random_access_iterator` | also `it + n`, `it[n]`, `it1 - it2`, `<` | `std::deque` |
| `std::contiguous_iterator` | elements adjacent in memory | `std::vector`, `std::array`, `std::string` |

Algorithms require a minimum category: `std::ranges::sort` needs random access,
which is why chapter 20's `std::ranges::sort` on a `std::list` failed with
"`random_access_range` not satisfied", and `std::span` needs contiguous.

## Making your own container iterable

Here's a ring buffer that keeps the last N values, with a forward iterator, and
a generator:

```cpp
#include <algorithm>
#include <cstddef>
#include <generator>
#include <iterator>
#include <print>
#include <ranges>
#include <vector>
template <typename T>
class Ring {
public:
    explicit Ring(std::size_t cap) : data_(cap) {}
    void push(const T& x) { data_[(start_ + size_) % data_.size()] = x; if (size_ < data_.size()) ++size_; else start_ = (start_ + 1) % data_.size(); }
    class iterator {
    public:
        using value_type = T;
        using difference_type = std::ptrdiff_t;
        iterator() = default;
        iterator(const Ring* r, std::size_t i) : ring_{r}, i_{i} {}
        const T& operator*() const { return ring_->data_[(ring_->start_ + i_) % ring_->data_.size()]; }
        iterator& operator++() { ++i_; return *this; }
        iterator operator++(int) { auto old = *this; ++i_; return old; }
        bool operator==(const iterator& o) const { return i_ == o.i_; }
    private:
        const Ring* ring_ = nullptr;
        std::size_t i_ = 0;
    };
    iterator begin() const { return {this, 0}; }
    iterator end() const { return {this, size_}; }
private:
    std::vector<T> data_;
    std::size_t start_ = 0, size_ = 0;
};
static_assert(std::forward_iterator<Ring<int>::iterator>);
static_assert(std::ranges::forward_range<Ring<int>>);
std::generator<int> fibonacci()
{
    int a = 0, b = 1;
    while (true) { co_yield a; auto t = a + b; a = b; b = t; }
}
int main()
{
    Ring<int> r{3};
    for (int i = 1; i <= 5; ++i) r.push(i);
    for (int x : r) std::print("{} ", x);
    std::println("| max {} count>3 {}", *std::ranges::max_element(r), std::ranges::count_if(r, [](int x) { return x > 3; }));
    std::println("{}", r | std::views::transform([](int x) { return x * 10; }));
    for (int f : fibonacci() | std::views::take(10)) std::print("{} ", f);
    std::println();
    std::vector<int> v{1, 2, 3};
    auto it = v.begin();
    std::println("{} {} {}", *std::next(it, 2), std::distance(v.begin(), v.end()), *(v.end() - 1));
}
```

```
3 4 5 | max 5 count>3 2
[30, 40, 50]
0 1 1 2 3 5 8 13 21 34
3 3 3
```

The nested `iterator` class needs:

- `value_type` and `difference_type` member types, so generic code can ask what
  it points at;
- `operator*` returning a reference to the element;
- `++it` and `it++`;
- `operator==` (and `!=` is generated from it);
- a default constructor.

With those, `static_assert(std::forward_iterator<Ring<int>::iterator>)` passes,
and `begin()`/`end()` on the container make it a `std::ranges::forward_range`.
From then on, range-for, `std::ranges::max_element`, `count_if` and every view
(`views::transform` above) work on `Ring`. The `static_assert`s are worth
keeping in your code: if you break the iterator, the error appears there, not
deep in some algorithm.

For random-access iterators you'd add `--`, `+=`, `-`, `[]` and `<=>`, and for
mutable access a non-`const` `begin()`/`end()` returning an iterator whose
`operator*` returns `T&`.

:::good Check your iterator against the standard concept.
```cpp-avoid
// an iterator that "works in my range-for" but fails in std::ranges::find with 40 lines of errors
```
```cpp-prefer
static_assert(std::forward_iterator<Ring<int>::iterator>);
static_assert(std::ranges::forward_range<Ring<int>>);
```
The concept states exactly what the standard library requires, and the
`static_assert` reports which requirement is missing at the point of definition.
:::

## Generators

Writing an iterator class is a lot of ceremony for "produce these values one at
a time". C++23's `std::generator` (in `<generator>`) does it with a function:

```cpp-frag
std::generator<int> fibonacci()
{
    int a = 0, b = 1;
    while (true) {
        co_yield a;            // hand a value to the caller, and pause here
        auto t = a + b;
        a = b;
        b = t;
    }
}

for (int f : fibonacci() | std::views::take(10)) std::print("{} ", f);
```

`fibonacci` is a **coroutine**: `co_yield` produces a value and suspends the
function, and the next `++` on the iterator resumes it right after the
`co_yield`. The infinite loop is fine, because the caller only asks for ten
values. A generator is an input range, so it works with range-for and views.
It allocates a coroutine frame on the heap, so it's slower than a hand-written
iterator in hot loops, and much faster to write everywhere else. (Coroutines
are also the basis of asynchronous I/O libraries, which are beyond this book.)

## Owning raw storage

Containers like `std::vector` separate **allocating memory** from
**constructing objects in it**: a vector with capacity 8 and size 3 has memory
for 8 elements and only 3 constructed objects. C++ has tools for exactly that:

| Tool | Does |
|---|---|
| `std::allocator<T>{}.allocate(n)` | raw memory for `n` `T`s, no constructors run |
| `std::allocator<T>{}.deallocate(p, n)` | free it |
| `std::construct_at(p, args...)` | construct a `T` at address `p` |
| `std::destroy_at(p)` | run the destructor of the `T` at `p` |
| `std::uninitialized_move(first, last, dest)` | move-construct a range into raw memory |

This is the deepest C++ you'll write in this book, and it's where the rules from
chapters 12, 13 and 18 meet: every constructed object must be destroyed exactly
once, moves must be used where they're `noexcept`, and if a constructor throws
halfway through growing, the container must be left valid. The chapter project
is exactly this.

:::good Write a container only when the standard ones can't do the job.
```cpp-avoid
template <typename T> class MyVector { ... };   // in application code
```
```cpp-prefer
std::vector<T>;   // and std::array, std::deque, std::flat_map, boost::container ...
```
A correct container is hundreds of lines of subtle code (exception safety,
allocator support, iterator invalidation). Write one to learn how they work, or
when profiling proves you need a different structure (a ring buffer, a
fixed-capacity inline vector), and test it hard.
:::

:::std
Professional C++ containers provide `begin()`/`end()` (and `const` versions),
iterators that satisfy the appropriate standard concept (checked with
`static_assert`), and the member types generic code expects. Generators are used
for lazy sequences where performance isn't critical. Custom storage management
uses `std::allocator_traits`, `std::construct_at` and the `uninitialized_*`
algorithms, never raw `malloc` and placement `new` scattered through the code.
:::

## Summary

- An iterator points at an element; `begin()` and `end()` (one past the last)
  define a half-open range; range-for uses them.
- Categories: input, forward, bidirectional, random access, contiguous;
  algorithms require a minimum category.
- A custom iterator needs `value_type`, `difference_type`, `*`, `++`, `==` and a
  default constructor; `static_assert` it against the standard concept, and the
  whole standard library works with your container.
- `std::generator` with `co_yield` produces a lazy sequence from a function.
- Containers separate allocation (`std::allocator`) from construction
  (`std::construct_at`, `std::destroy_at`).

## Exercises & Projects

### Drills

- Remove `difference_type` from `Ring::iterator` and read the `static_assert` failure.
- Call `std::ranges::sort` on a `Ring` and read which concept fails.
- Print `std::distance` and `std::next` results on a `std::list`.
- Write a generator for the squares of 1 to infinity and print the first 10 with `views::take`.
- Check `std::contiguous_iterator` for `std::vector<int>::iterator` and `std::deque<int>::iterator`.
- Iterate a `Ring` with a manual `begin()`/`end()` loop.

### Exercises

1. A `Range` class (`Range{1, 10, 2}` is 1, 3, 5, 7, 9) with a forward iterator, usable in range-for and with `std::ranges::count`.
2. A `Fixed2D<T, R, C>` grid with a `rows()` view that yields each row as a `std::span<T>`.
3. A generator `read_lines(std::istream&)` yielding each line, used in a pipeline with `views::filter`.
4. Make chapter 14's `TreeMap` iterable in key order with a forward iterator that walks the tree using a stack of node pointers.
5. A generator that yields the permutations of a vector (in lexicographic order, with `std::ranges::next_permutation`).

### ⭐ Project: vec, your own `std::vector`

- **Time:** 3 sessions.
- **Roadmap:** #5, the data-structures lab's dynamic array, done the C++ way: the container behind everything else.
- **Teaches:** separating allocation from construction, the rule of five on a container, `noexcept` moves, the strong guarantee during growth, random-access iterators, testing with counting and throwing element types.
- **MVP:**
  - `template <typename T> class Vec` with `data_`, `size_`, `capacity_`, using `std::allocator<T>` for memory and `std::construct_at`/`std::destroy_at` for objects.
  - `push_back(const T&)`, `push_back(T&&)`, `emplace_back(args...)`, `pop_back`, `operator[]`, `at`, `size`, `capacity`, `reserve`, `clear`, `begin`/`end` (pointers are valid random-access iterators).
  - All five special members, with deep copy and `noexcept` move.
  - Growth that moves elements when `T`'s move constructor is `noexcept` and copies otherwise (`std::move_if_noexcept`), leaving the vector unchanged if construction throws.
- **Build it step by step:**
  1. Create the project with `play new cpp vec` with tests and a `Counted` test type that counts constructions, copies, moves and destructions in static counters. *Check: `play test vec` runs.*
  2. Write storage, `reserve` (allocate, move elements over with `std::uninitialized_move` or a loop of `construct_at`, destroy the old ones, deallocate), destructor and `push_back`. *Check: after pushing 100 `Counted`s and destroying the `Vec`, constructions equal destructions.*
  3. Write `emplace_back` with a variadic template (chapter 19) forwarding its arguments (`std::forward<Args>(args)...`). *Check: emplacing constructs exactly once, with no copy or move.*
  4. Write copy and move construction and assignment. *Check: copies are deep and independent; a move transfers the buffer (no element constructions); self-assignment is safe.*
  5. Use `std::move_if_noexcept` during growth. *Check: with a `Counted` whose move is `noexcept`, growth only moves; with one whose move isn't, growth only copies.*
  6. Add a `ThrowOnCopy` test type that throws on the k-th copy, and make growth strongly exception-safe: build the new buffer completely before touching the old one, and clean up the partly built buffer if a construction throws. *Check: for every k, a throwing growth leaves the `Vec` with its old contents and no leaks under ASan.*
  7. Add `static_assert(std::ranges::contiguous_range<Vec<int>>)` and use your `Vec` with `std::ranges::sort` and views. *Check: compiles and sorts.*
- **Extensions:**
  - `insert` and `erase` in the middle, with the same exception-safety care.
  - A small-buffer version, `SmallVec<T, N>`, that stores up to N elements inline.
  - Benchmark against `std::vector` with `-O2`.
- **Done when:** constructions always equal destructions, growth is strongly exception-safe for every failure point, ASan is clean, the standard algorithms accept it, and the README explains `move_if_noexcept`.
