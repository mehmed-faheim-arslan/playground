# Strings, `string_view`, Vectors, and Arrays

This is the chapter where C++ starts paying rent. In C, a string is a
`char *` and a prayer. A growable array is a struct you write yourself, with
a `realloc` you get wrong the first three times. C++ ships both, done right.

## `std::string`

```cpp
#include <print>
#include <string>

int main()
{
    std::string s = "hello";
    s += ", world";                 // grows as needed — no buffer size
    s.push_back('!');
    std::println("{} ({} chars)", s, s.size());

    if (s.starts_with("hello")) std::println("polite");
    auto pos = s.find("world");     // index, or std::string::npos
    if (pos != std::string::npos)
        std::println("world at {}", pos);
    std::string sub = s.substr(7, 5);      // "world"
    std::println("[{}] first='{}' last='{}'", sub, s.front(), s.back());

    std::string a = "apple", b = "banana";
    if (a < b) std::println("apple sorts first");   // == < > just work
}
```

What you get: it owns its memory, frees itself (chapter 7 tells you how),
grows automatically, knows its length (`size()` is O(1), no `strlen`), and
compares with `==`. `s.c_str()` hands you a null-terminated `const char *`
when you need to talk to C.

:::watch
`s[i]` does no bounds check (same speed as C). `s.at(i)` checks and throws
on out-of-range. Under the sanitizer build, also add
`-D_GLIBCXX_ASSERTIONS` to the compile line — it makes `[]` checked in debug
builds of libstdc++. Do it; it catches real bugs.
:::

## Conversions

```cpp-frag
int n = std::stoi("42");                 // throws on garbage
std::string t = std::to_string(3.5);     // "3.500000"
```

`std::stoi` throws exceptions on bad input (chapter 15). For parsing you
control, `std::from_chars` in `<charconv>` is the fast, non-throwing,
locale-free one — same spirit as `strtol` but better:

```cpp
#include <charconv>
#include <print>
#include <string_view>

int main()
{
    std::string_view text = "1234xyz";
    int value = 0;
    auto [ptr, ec] = std::from_chars(text.data(), text.data() + text.size(), value);
    if (ec == std::errc{})
        std::println("parsed {}, stopped at '{}'", value, *ptr);
}
```

## `std::string_view`: a pointer and a length

A `string_view` is a non-owning window onto characters that live somewhere
else — literally a `const char *` plus a `size_t`. It's cheap to copy, and
taking substrings of it allocates nothing.

```cpp-frag
int count_spaces(std::string_view s)     // accepts string, literal, or another view
{
    int n = 0;
    for (char c : s) if (c == ' ') ++n;
    return n;
}
```

Use it for **read-only string parameters**. Don't store one unless you're
sure the owner outlives it — a view into a string that got destroyed is a
dangling pointer with a nice name.

## The range-based `for`

You just saw it: `for (char c : s)`. It works on anything with a beginning
and an end: strings, vectors, arrays, maps. Variations:

```cpp-frag
for (char c : s)          // copy of each element
for (char &c : s)         // reference: modify in place
for (const auto &x : v)   // read-only, no copies — the default for big elements
```

## `std::vector`: the dynamic array you wrote in C, finished

```cpp
#include <print>
#include <vector>

int main()
{
    std::vector<int> v;             // empty
    for (int i = 0; i < 10; ++i)
        v.push_back(i * i);         // amortized O(1), just like your dynarray

    std::println("size={} capacity={}", v.size(), v.capacity());
    v.pop_back();
    v.insert(v.begin(), -1);        // insert at front (O(n), like memmove)
    for (int x : v) std::print("{} ", x);
    std::println("");
    std::println("{}", v);          // C++23 can print ranges directly: [-1, 0, 1, ...]

    std::vector<double> zeros(5);         // five 0.0s
    std::vector<int> filled(3, 7);        // 7 7 7
    std::vector<int> listed{1, 2, 3};     // 1 2 3
    std::vector<std::vector<int>> grid(4, std::vector<int>(6));  // 4x6 of zeros
    grid[2][3] = 9;
}
```

The size/capacity split is exactly your C dynamic array: `size` elements in
use, `capacity` allocated, doubling when full. The difference is that this one
has been tuned for decades and frees itself.

:::watch
**Iterator invalidation.** `push_back` may reallocate, which moves every
element. Any pointer, reference, or iterator into the vector you were holding
is now dangling. You know this bug from C (`realloc` moved the block). Same
bug, same cure: hold *indices*, not pointers, across pushes — or `reserve()`
up front.
:::

## `std::array`: a C array that behaves

```cpp-frag
#include <array>
std::array<int, 4> a{1, 2, 3, 4};   // fixed size, on the stack, no heap
a.size();                           // 4 — it knows!
auto b = a;                          // copies (C arrays can't be assigned)
```

It's a struct wrapping a C array: zero overhead, but it doesn't decay to a
pointer, can be copied and compared, and knows its size. Use it instead of
raw `int a[4]` in new code.

## `std::span`: the view for arrays

`string_view` is to `string` what **`std::span<T>`** is to arrays: a pointer +
length, non-owning. A function taking `std::span<const int>` accepts a
vector, a `std::array`, or a C array — no templates needed:

```cpp-frag
#include <span>
long sum(std::span<const int> xs) { long s = 0; for (int x : xs) s += x; return s; }
```

This is the C idiom `f(int *p, size_t n)` with the two halves glued
together so they can't disagree. Zig calls it a slice, Rust calls it a slice;
you'll see it in every language you learn after this.

## Exercises & Projects

### Drills

- Build a `std::string` by appending 100,000 characters one at a time, then print `size()` and `capacity()`. Do the same after calling `reserve(100000)` first.
- Print `"hello"` reversed using a range-for and `std::string::insert`, then with `std::string(s.rbegin(), s.rend())`.
- Create `std::vector<int> a{5};` and `std::vector<int> b(5);`. Print both. Explain.
- Take a reference to `v[0]`, `push_back` 1000 elements, then print through the reference. Run under ASan. Read the report.
- Write `void f(std::span<const int>)` and call it with a `std::vector`, a `std::array`, and a C array.

### Exercises

1. Write `std::vector<std::string_view> split(std::string_view s, char delim)`. Test it on `"a,b,,c"`, `""`, and `","`. Decide (and document) what empty fields do.
2. Write `std::string trim(std::string_view)` removing leading/trailing whitespace, and `bool is_palindrome(std::string_view)` ignoring case and non-letters.
3. Read all lines of stdin into a `std::vector<std::string>`, then print them in reverse order with line numbers (`tac -n`).
4. Implement the sieve of Eratosthenes with `std::vector<bool>` up to 10,000,000 and time it. Then try `std::vector<char>`. Which is faster and why? (Hint: `vector<bool>` is a bit-packed specialization — a famous wart.)
5. Write a Caesar/ROT-n cipher over a `std::string` in place using `for (char &c : s)`.

### ⭐ Project: wordfreq

- **Time:** 2–3 sessions.
- **Roadmap:** sibling of roadmap #3 (wc clone); a warm-up for #6 core-utils and the search engine in ch. 13.
- **Teaches:** strings, `string_view` splitting, vectors, sorting (preview: `std::sort` with a comparison lambda — just copy the shape for now: `std::sort(v.begin(), v.end(), [](const auto &a, const auto &b){ return a.count > b.count; });`).
- **MVP:**
  - Read text from stdin (or a file named on the command line), split into lowercase words (letters and apostrophes).
  - Count frequencies *without a hash map* (we haven't met it): a sorted `std::vector<std::pair<std::string,int>>` and binary search (`std::lower_bound`), or sort-then-count. Explain your choice in the README.
  - Print the top N (default 10) as an aligned table with a bar of `#` scaled to the largest count.
- **Extensions:**
  - `--stop words.txt` excludes stop words.
  - Bigram mode: count pairs of adjacent words.
  - Time it on a big book from Project Gutenberg; in chapter 13, swap in `std::unordered_map` and compare.
- **Done when:**
  - Output matches `tr -cs "A-Za-z'" '\n' < book.txt | tr A-Z a-z | sort | uniq -c | sort -rn | head` for the same N.
  - Handles empty input, a file of only punctuation, and a missing file (error to stderr, exit 1).
  - README with timing numbers.
