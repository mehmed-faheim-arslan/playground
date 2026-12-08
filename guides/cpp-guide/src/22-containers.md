# Containers

## What to expect from this chapter

C has arrays, and every other data structure is something you write: a linked
list here, a hash table there, each with its own bugs. The C++ standard library
has a dozen containers, all with the same style of interface, all managing
their own memory, and all tested by millions of programs. Chapter 10 covered
the one you'll use most, `std::vector`. This chapter covers the rest: ordered
and hashed maps and sets, double-ended queues, priority queues, and C++23's
flat maps, along with how to choose between them and the iterator-invalidation
rules that come with each.

## Maps

```cpp
#include <map>
#include <print>
#include <string>
#include <string_view>
#include <unordered_map>

int main()
{
    std::map<std::string, int, std::less<>> ages{{"ada", 36}, {"grace", 85}};

    std::println("bob? {}  size {}", ages.contains("bob"), ages.size());
    int b = ages["bob"]; // operator[] INSERTS "bob" with value 0
    std::println("bob = {}  size {}", b, ages.size());

    std::string_view key = "ada";
    if (auto it = ages.find(key); it != ages.end()) {
        std::println("{} -> {}", it->first, it->second);
    }

    auto [it, inserted] = ages.try_emplace("ada", 99); // doesn't overwrite
    std::println("inserted {}, value {}", inserted, it->second);
    ages.insert_or_assign("ada", 37); // does overwrite

    for (const auto& [name, age] : ages) std::print("{}={} ", name, age);
    std::println();

    std::unordered_map<std::string, int> counts;
    for (std::string w : {"the", "cat", "the"}) ++counts[w];
    std::println("the={} distinct={}", counts["the"], counts.size());
}
```

```
bob? false  size 2
bob = 0  size 3
ada -> 36
inserted false, value 36
ada=37 bob=0 grace=85
the=2 distinct=2
```

There are two map families:

- **`std::map<K, V>`** keeps keys **sorted**, as a balanced binary tree.
  Lookup, insertion and removal are O(log n), and iteration visits keys in
  order. Keys need `<` (or `<=>`, chapter 15).
- **`std::unordered_map<K, V>`** is a **hash table**. Lookup is O(1) on average,
  iteration order is unspecified. Keys need `==` and `std::hash` (chapter 15).

Both store key-value pairs (`std::pair<const K, V>`), which is why iteration with
a structured binding `const auto& [name, age]` works.

### `operator[]` inserts

The most common map bug in C++ is in the second line of output. `ages["bob"]`
on a missing key **inserts** it with a default-constructed value, then returns a
reference to it. That's exactly right for counting (`++counts[w]` starts at 0),
and exactly wrong for lookup: reading a missing key grows the map. And
`operator[]` doesn't exist on a `const` map, for that reason.

| To | Use |
|---|---|
| test for a key | `m.contains(k)` (C++20) |
| look up without inserting | `m.find(k)` (compare with `m.end()`), or `m.at(k)` (throws if missing) |
| insert only if absent | `m.try_emplace(k, args...)` (returns `{iterator, inserted}`) |
| insert or overwrite | `m.insert_or_assign(k, v)` |
| update or default-insert | `m[k]` |
| remove | `m.erase(k)` |

:::good Look up with `find` or `contains`; use `operator[]` only to insert or update.
```cpp-avoid
if (config["verbose"] == "yes") { ... }   // inserts "verbose" -> "" if missing
```
```cpp-prefer
if (auto it = config.find("verbose"); it != config.end() && it->second == "yes") { ... }
```
A lookup that silently modifies the map is surprising, breaks on `const` maps,
and can change iteration results elsewhere.
:::

### Heterogeneous lookup

`std::map<std::string, int, std::less<>>` has a third template argument: the
comparator. `std::less<>` (with empty angle brackets) is **transparent**: it
compares any two types that can be compared, so `ages.find(key)` with a
`std::string_view` key works **without building a `std::string`**. With the
default `std::less<std::string>`, every lookup with a literal or view creates a
temporary string. For `unordered_map`, the equivalent needs a transparent hash
and equality, more setup but the same benefit.

## Sets

`std::set<T>` and `std::unordered_set<T>` are maps without values: a collection
of unique keys. `std::set` is sorted, so it can answer range questions:

```cpp-frag
std::set<int> s{5, 1, 3, 1};    // {1, 3, 5}: duplicates dropped, sorted
*s.lower_bound(2)               // 3: the first element >= 2
```

`std::multimap` and `std::multiset` allow duplicate keys; `count(k)` tells how
many.

## Flat maps (C++23)

`std::flat_map<K, V>` and `std::flat_set<T>` keep sorted keys in a vector (keys
and values in two vectors, for the map). Lookup is a binary search, O(log n),
iteration is fast and cache-friendly, and memory use is minimal; insertion and
removal are O(n), because elements shift. They're the right choice for maps
that are built once and searched many times, or that stay small. GCC 15 and
later provide them in `<flat_map>` and `<flat_set>`.

## Sequences and adapters

| Container | What it is | Use for |
|---|---|---|
| `std::vector<T>` | contiguous, growable | the default (chapter 10) |
| `std::deque<T>` | blocks of elements; fast at both ends | queues, sliding windows |
| `std::list<T>` | doubly linked list | splicing, stable addresses (rarely) |
| `std::array<T, N>` | fixed size | known sizes (chapter 10) |
| `std::stack<T>` | adapter: push/pop/top | LIFO |
| `std::queue<T>` | adapter: push/pop/front | FIFO |
| `std::priority_queue<T>` | adapter: binary heap; `top()` is the largest | scheduling, Dijkstra |

`std::priority_queue` is a max-heap by default; for a min-heap, give it
`std::greater<>`:

```cpp-frag
std::priority_queue<int, std::vector<int>, std::greater<>> min_heap;
```

`std::list` sounds useful and usually isn't: each node is a separate
allocation, traversal jumps around memory, and `std::vector` beats it even for
insertions in the middle up to surprisingly large sizes. Reach for it only when
you need stable element addresses or O(1) splicing, and measure.

## Choosing a container

```
Need key → value lookup?
 ├─ yes: need sorted order or range queries?  → std::map (or std::flat_map if mostly read)
 │        otherwise                            → std::unordered_map
 └─ no:  need uniqueness?                      → std::set / std::unordered_set
          need fast insertion at the front too? → std::deque
          need "largest first"?                 → std::priority_queue
          otherwise                             → std::vector
```

:::good Start with `std::vector`; switch only for a reason you can name.
```cpp-avoid
std::list<Order> orders;               // "insertions are O(1)"
std::map<int, Item> items_by_index;    // dense integer keys 0..n
```
```cpp-prefer
std::vector<Order> orders;             // faster in practice for most workloads
std::vector<Item> items;               // index directly
```
Big-O hides constants and cache behavior, and contiguous memory wins most real
workloads. Core Guidelines SL.con.2 ("Prefer using STL `vector` by default
unless you have a reason to use a different container") and Per.7.
:::

## Iterator invalidation

Each container has rules for which operations invalidate iterators, references
and pointers to its elements (chapter 8's dangling references):

| Container | Insertion invalidates | Erasure invalidates |
|---|---|---|
| `vector` | all, if it reallocates; otherwise those after the point | those at and after the point |
| `deque` | all iterators (references survive at the ends) | varies; assume all |
| `list`, `map`, `set` | nothing | only the erased element |
| `unordered_map`/`set` | all iterators on rehash; references survive | only the erased element |
| `flat_map`/`flat_set` | all | all |

The safe habit is the same as the Zig book's: don't hold iterators or
references into a container across an operation that modifies it, unless you've
checked this table.

:::std
Professional C++ uses `std::vector` by default, `std::unordered_map` for
lookup-heavy maps, `std::map` when order matters, flat maps for read-mostly
data, and transparent comparators (`std::less<>`) for string keys. Third-party
hash maps (Abseil's `flat_hash_map`, Boost's `unordered_flat_map`) are common
where `std::unordered_map`'s node-based design is too slow. Lookups use `find`,
`contains` or `try_emplace`, never `operator[]` on a key that might be absent.
:::

## Summary

- `std::map` (sorted tree, O(log n)) and `std::unordered_map` (hash table,
  O(1) average) store key-value pairs; iterate with `const auto& [k, v]`.
- `operator[]` inserts missing keys; use `contains`, `find`, `at`,
  `try_emplace` and `insert_or_assign` deliberately.
- `std::less<>` enables lookup with `string_view` without temporary strings.
- Sets store unique keys; multi-versions allow duplicates; flat maps and sets
  (C++23) are sorted vectors.
- `deque`, `list`, `stack`, `queue` and `priority_queue` (max-heap; `std::greater<>`
  for min) cover the other shapes.
- Prefer `std::vector`; know each container's invalidation rules.

## Exercises & Projects

### Drills

- Read a missing key with `[]` and print the map's size before and after.
- Call `operator[]` on a `const std::map` and read the error.
- Look up a `std::string_view` in a map with and without `std::less<>`.
- Insert the same key with `try_emplace` and `insert_or_assign` and compare.
- Make a min-heap with `std::priority_queue` and pop everything.
- Print a `std::unordered_map` and a `std::map` with the same contents.

### Exercises

Test-first.

1. `std::vector<int> unique_in_order(std::span<const int>)` with an `unordered_set`.
2. Group anagrams: `std::map<std::string, std::vector<std::string>>` keyed by sorted letters.
3. An LRU cache with `std::list` and `std::unordered_map` of list iterators (one of the legitimate uses of `std::list`: why?).
4. Dijkstra's shortest paths with `std::priority_queue` on a small graph stored as `std::vector<std::vector<std::pair<int, int>>>`.
5. Benchmark `std::map`, `std::unordered_map` and `std::flat_map` for building and looking up a million random integer keys.

### ⭐ Project: wordfreq++

- **Time:** 2 sessions.
- **Roadmap:** the word-frequency challenge, ported from C (where you wrote the hash table yourself).
- **Teaches:** `std::unordered_map` counting, `std::string_view` keys with storage, copying into a `vector` and sorting, reading files, measuring.
- **MVP:**
  - `wordfreq FILE` prints the 20 most frequent words with counts, most frequent first, ties alphabetical; words are runs of letters and apostrophes, compared case-insensitively.
  - `-n N` and `--min-length L` options.
  - Reads the file in one go (`std::ifstream` and `std::istreambuf_iterator`, chapter 26 preview), counts with `std::unordered_map<std::string, int>`.
- **Build it step by step:**
  1. Create the project with `play new cpp wordfreq` with tests, and download a public-domain book. *Check: `play test wordfreq` runs.*
  2. Write `std::vector<std::string_view> words(std::string_view text)` returning views into the text. *Check: tests for punctuation, apostrophes and empty text.*
  3. Count lower-cased words with `++counts[key]`, where `key` is a `std::string` you build from the view and lower-case. (A `string_view` can't be passed to `operator[]` directly: the key type is `std::string`, and the conversion from a view is `explicit`. Lower-casing needs a copy anyway.) *Check: a small text with known counts.*
  4. Copy the map into a `std::vector<std::pair<std::string, int>>` and sort it with `std::ranges::sort` and a lambda (count descending, then word ascending), shaped like `std::ranges::sort(v, [](const auto& a, const auto& b) { return ...; });` (chapter 23 covers both). *Check: ties are alphabetical.*
  5. Print the top N with aligned columns, and add the options. *Check: matches the shell pipeline `tr -cs "A-Za-z'" '\n' < book.txt | tr A-Z a-z | sort | uniq -c | sort -rn | head -20`, or the differences are explained.*
  6. Optimize: `counts.reserve(...)`, and avoid creating a `std::string` per lookup (lower-case into a reusable buffer, or use a transparent hash). Time each change with `-O2`. *Check: a table of timings in the README.*
- **Extensions:**
  - Bigrams (pairs of consecutive words).
  - Compare `std::unordered_map` with `std::map` and `std::flat_map` for this workload.
- **Done when:** the counts match the shell pipeline, the timings are recorded, and the README compares this version with your C one (lines of code, speed, bugs found).
