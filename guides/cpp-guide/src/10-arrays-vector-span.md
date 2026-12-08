# Arrays, `vector` and `span`

## What to expect from this chapter

C has one sequence type, the array, and it has three problems: it doesn't know
its size, it decays to a pointer when passed to a function, and its size is
fixed at compile time unless you `malloc`. C++ splits the job three ways:

- **`std::array<T, N>`**: a fixed-size array that's a real value (copyable,
  comparable, knows its size), with no overhead over a C array.
- **`std::vector<T>`**: a growable array that manages its own heap memory. This
  is the container you'll use most, by far.
- **`std::span<T>`**: a non-owning view of any contiguous sequence, the
  parameter type for "a function that works on some elements".

That's Zig's `[N]T`, `ArrayList(T)` and `[]T`, in C++ clothing.

## `std::array`

```cpp
#include <array>
#include <print>

int main()
{
    std::array<int, 4> a{1, 2, 3, 4};
    auto b = a;   // copies all four elements
    b[0] = 99;

    std::println("{} {}", a, b);
    std::println("equal? {}  size {}", a == b, a.size());
}
```

```
[1, 2, 3, 4] [99, 2, 3, 4]
equal? false  size 4
```

A `std::array` is a struct wrapping a C array, and behaves like a value: it
copies, compares with `==`, is passed to and returned from functions whole, and
`size()` is a compile-time constant. It never decays to a pointer. It costs
nothing over the C array inside it; `sizeof(std::array<int, 4>)` is 16.

Use it whenever the size is fixed and known at compile time: a 16-byte key,
a 3×3 matrix, a lookup table, the CHIP-8's 16 registers.

## `std::vector`

```cpp-frag
std::vector<int> v;          // empty
v.push_back(3);              // [3]
v.push_back(1);              // [3, 1]
std::vector<int> w{4, 1, 5}; // from a list
std::vector<int> z(10, 0);   // ten zeros (parentheses: chapter 3)
```

A `std::vector` holds its elements in one contiguous heap block, so it's as
fast to index and loop over as a C array, and `v.data()` gives a pointer for C
functions. It grows automatically, and frees its memory when it goes out of
scope (chapter 12): no `malloc`, no `realloc`, no `free`, no leaks.

The operations:

| Operation | Does |
|---|---|
| `push_back(x)`, `emplace_back(args...)` | add at the end (`emplace_back` builds the element in place) |
| `pop_back()` | remove the last (undefined if empty) |
| `v[i]`, `v.at(i)` | element `i`, unchecked / checked |
| `front()`, `back()` | first, last (undefined if empty) |
| `size()`, `empty()` | count, whether empty |
| `insert(pos, x)`, `erase(pos)` | in the middle (shifts: O(n)) |
| `std::erase(v, x)`, `std::erase_if(v, pred)` | remove matching elements (C++20) |
| `reserve(n)`, `capacity()` | pre-allocate, current allocation |
| `clear()`, `resize(n)` | empty it, change the size |

### Growth

A vector keeps spare capacity and grows geometrically when it runs out. With
GCC's library, `push_back` on an empty vector gives capacities of:

```
1 2 4 8 16 32
```

Each growth allocates a new block, moves the elements across and frees the old
one, which is why references into a vector are invalidated by growth (chapter
8). When you know the final size, `reserve` it once:

```cpp-frag
std::vector<Result> results;
results.reserve(inputs.size());
for (const auto& in : inputs) results.push_back(process(in));
```

### Removing elements

`std::erase_if` (C++20) removes every element matching a condition, in one
pass:

```cpp-frag
std::erase_if(v, [](int x) { return x % 2 == 0; });   // remove even numbers
```

The `[](int x) { ... }` is a lambda, an inline function (chapter 23). Before
C++20, the same took the "erase-remove idiom", which you'll still see in older
code: `v.erase(std::remove_if(v.begin(), v.end(), pred), v.end());`.

### Vectors of structs

```cpp-frag
struct Point { int x; int y; };
std::vector<Point> points;
points.push_back({1, 2});      // build a Point, then copy it in
points.emplace_back(3, 4);     // build the Point directly inside the vector
```

## Bounds checking

`v[i]` is unchecked, as in C: an out-of-range index is undefined behavior.
There are three ways to get checks.

`v.at(i)` checks every time, and throws `std::out_of_range` (chapter 18) if
`i` is too big. Uncaught, the program stops:

```
terminate called after throwing an instance of 'std::out_of_range'
  what():  vector::_M_range_check: __n (which is 6) >= this->size() (which is 3)
```

**Hardened mode** turns on checks in `operator[]` and many other library
functions, with no code changes. With GCC's library, define
`_GLIBCXX_ASSERTIONS`:

```sh
$ g++ -std=c++23 -D_GLIBCXX_ASSERTIONS -o prog prog.cpp && ./prog
.../stl_vector.h:1253: ... operator[](size_type) ...: Assertion '__n < this->size()' failed.
```

The cost is small (a comparison per access), and several Linux distributions
build their packages this way. C++26 standardizes the idea as "hardened
implementations".

**AddressSanitizer** catches out-of-bounds accesses on vectors and arrays in
development builds too, with one gap: an index past `size()` but inside the
vector's spare `capacity()` is still inside the allocation, so plain ASan
doesn't see it. Hardened mode does.

:::good Develop with hardened mode on, and consider shipping with it.
```cpp-avoid
for (std::size_t i = 0; i <= v.size(); ++i) total += v[i];   // reads one past the end, silently
```
```cpp-prefer
for (int x : v) total += x;   // can't go out of bounds
// and build with -D_GLIBCXX_ASSERTIONS so the remaining v[i] are checked
```
Most indexing can be replaced by range-for or algorithms (chapter 23), which
can't go out of bounds. For the rest, hardened mode gives you Zig-style bounds
checks for the price of a predictable branch. Core Guidelines ES.42 and the
bounds profile (Bounds.1–4).
:::

## `std::span`

A function that should work on "some ints", whether they're in a vector, an
array, a C array or part of one, takes a `std::span`:

```cpp
#include <array>
#include <print>
#include <span>
#include <vector>

int sum(std::span<const int> xs)
{
    int total = 0;
    for (int x : xs) total += x;
    return total;
}

int main()
{
    std::array<int, 4> a{1, 2, 3, 4};
    std::vector<int> v{10, 20, 30, 40};
    int c_array[]{5, 6, 7};

    std::println("{} {} {}", sum(a), sum(v), sum(c_array));
    std::println("{}", sum(std::span(v).subspan(1, 2))); // 20 + 30
}
```

```
10 100 18
50
```

A `std::span<const int>` is a pointer and a length, like a `std::string_view` for
any element type, or Zig's `[]const i32`. It converts automatically from any
contiguous container, doesn't own anything and costs nothing to pass.
`subspan(offset, count)` views part of it, and `first(n)` and `last(n)` the
ends. `std::span<int>` (without `const`) lets the function modify the elements.

:::good Take `std::span` instead of a pointer and a length, or a `const std::vector&`.
```cpp-avoid
double mean(const double* values, std::size_t count);
double mean(const std::vector<double>& values);   // rejects arrays and parts of vectors
```
```cpp-prefer
double mean(std::span<const double> values);
```
A span can't get its pointer and length out of sync, accepts every contiguous
sequence, and documents that the function doesn't own or resize it. Core
Guidelines F.24: "Use a `span<T>` ... to designate a half-open sequence."
:::

The same lifetime rule as `std::string_view` applies: a span doesn't keep its
elements alive, and it's invalidated when the vector it views grows.

## Two-dimensional data

A vector of vectors works and is easy to write:

```cpp-frag
std::vector<std::vector<char>> grid(3, std::vector<char>(4, '.'));
grid[1][2] = '#';
```

but each row is a separate allocation, which is slow for big grids. The usual
alternative is one vector indexed by `row * width + col`, wrapped in a small
class (chapter 11), or, when the size is fixed,
`std::array<std::array<char, 4>, 3>`. C++23 adds `std::mdspan`, a
multi-dimensional view over a flat buffer, but library support for it is still
arriving.

:::std
Professional C++ uses `std::vector` by default for sequences, `std::array` for
fixed sizes, and `std::span`/`std::string_view` for parameters. Raw `new[]` and
C arrays don't appear outside C interop. Builds for testing use sanitizers and
hardened library modes; many projects ship with hardened mode on. Core
Guidelines SL.con.1 ("Prefer using STL `array` or `vector` instead of a C
array") and SL.con.2 ("Prefer using STL `vector` by default").
:::

## Summary

- `std::array<T, N>`: fixed size, a value type, `size()` known at compile time.
- `std::vector<T>`: growable, contiguous, frees itself; `push_back`,
  `emplace_back`, `reserve`, `std::erase_if`. Growth invalidates references.
- `v[i]` is unchecked; `v.at(i)` throws; `-D_GLIBCXX_ASSERTIONS` checks
  `operator[]` and more.
- `std::span<T>` views any contiguous sequence; use it for parameters; it
  doesn't own and can dangle.
- Big 2-D grids: one vector and `row * width + col`.

## Exercises & Projects

### Drills

- Copy a `std::array`, change the copy, and compare the two with `==`.
- Print a vector's `capacity()` after each of 100 `push_back`s, then with `reserve(100)` first.
- Index past the end with `[]`, with `.at()`, and with `[]` under `-D_GLIBCXX_ASSERTIONS`.
- Pass an array, a vector and a C array to one `std::span<const int>` function.
- Remove all negative numbers from a vector with `std::erase_if`.
- Print `sizeof` of `std::array<int, 4>`, `std::vector<int>` and `std::span<int>`.

### Exercises

Test-first.

1. `std::vector<int> primes_below(int n)` with a sieve in a `std::vector<bool>` (and look up why `vector<bool>` is special).
2. `void rotate_grid(std::array<std::array<int, 3>, 3>& m)` rotating 90° clockwise. Test four rotations return to the start.
3. `std::vector<int> merge_sorted(std::span<const int> a, std::span<const int> b)`.
4. A `Matrix` stored as one `std::vector<double>` with `rows`, `cols` and an `at(r, c)` function, and matrix multiplication. Test with the identity.
5. `std::vector<int> unique_sorted(std::vector<int> v)` (taking it by value on purpose: why?) that sorts and removes duplicates.

### ⭐ Project: life++, Conway's Game of Life

- **Time:** 1–2 sessions.
- **Roadmap:** #4, Game of Life, ported to C++.
- **Teaches:** a flat `std::vector` grid, `std::span` parameters, `std::array` for fixed tables, value semantics for computing the next generation, terminal animation.
- **MVP:**
  - A `width × height` grid (default 60 × 24) that wraps at the edges, stored in one `std::vector<std::uint8_t>`.
  - Built-in patterns (glider, blinker, R-pentomino, Gosper glider gun) as `std::array`s of coordinates, chosen by name.
  - Animates in the terminal for N generations, then prints the live-cell count.
- **Build it step by step:**
  1. Create the project with `play new cpp life` with a test target and README. *Check: `play test life` runs.*
  2. Write `int neighbours(std::span<const std::uint8_t> cells, int w, int h, int r, int c)` with wrap-around (`(r + dr + h) % h`). *Check: tests in the middle, at a corner, and at the opposite edge.*
  3. Write `std::vector<std::uint8_t> step(std::span<const std::uint8_t> cells, int w, int h)` returning the next generation. *Check: a blinker alternates and repeats after two steps.*
  4. Store the patterns as `constexpr std::array<std::pair<int, int>, N>` and place one in the grid. *Check: a glider moves one cell diagonally every four steps, also across the edges.*
  5. Render with `\x1b[H` and one `std::print` per frame (build the frame in a `std::string` first), sleeping with `std::this_thread::sleep_for(std::chrono::milliseconds(80))`. *Check: smooth animation without flicker.*
  6. Read the pattern name and generation count from the arguments. *Check: unknown pattern names print the list of known ones and exit with status 1.*
  7. Build with `-O2 -D_GLIBCXX_ASSERTIONS` and time 10 000 generations of the glider gun. *Check: the time is in the README, and the hardened build produces the same final count.*
- **Extensions:**
  - Load `.cells` pattern files (after chapter 26).
  - Detect a stable or repeating state and stop.
  - Compare the time against your C (and Zig) version.
- **Done when:** the blinker and glider tests pass, the gun runs for 10 000 generations under ASan without errors, and the README compares the C and C++ versions.
