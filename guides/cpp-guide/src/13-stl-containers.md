# The Standard Library Containers

Remember the roadmap's data-structures lab: dynamic array, linked list,
stack, queue, hash table, each with tests? You built (or will build) those in
C, and you rebuilt a couple in this book. Good: now you know what's inside
the boxes. From here on, use the boxes.

## The lineup

| Container | What it is | Use when |
|---|---|---|
| `std::vector<T>` | dynamic array | **the default** |
| `std::array<T,N>` | fixed array | size known at compile time |
| `std::deque<T>` | chunked array, fast at both ends | queues that grow |
| `std::list<T>` | doubly linked list | you splice a lot and need stable iterators (rare) |
| `std::map<K,V>` | balanced tree (red-black), sorted | you need ordered keys or range queries |
| `std::unordered_map<K,V>` | hash table | fast lookup by key, no ordering |
| `std::set<T>` / `unordered_set<T>` | keys only | membership tests, dedupe |
| `std::priority_queue<T>` | binary heap (adapter) | "give me the biggest next": Dijkstra, schedulers |
| `std::stack<T>`, `std::queue<T>` | adapters over deque | when you want the restricted interface |
| `std::flat_map` (C++23) | sorted vector of pairs | small read-mostly maps (like your chapter 11 FlatMap) |

:::why
"Default to vector" isn't a slogan, it's physics. A vector's elements are
contiguous, so iterating it streams through the cache. A linked list or a tree
chases pointers to random addresses: each hop can be a cache miss costing
~100 ns. For many sizes, linear search in a vector beats a `std::map`
lookup. The roadmap's memory-hierarchy microbench (§12.3) is how you'll
*feel* this. Bjarne Stroustrup has a talk on exactly this; search "vector vs
list Stroustrup".
:::

## Maps

```cpp
#include <map>
#include <print>
#include <string>
#include <unordered_map>

int main()
{
    std::unordered_map<std::string, int> ages;
    ages["ada"] = 36;                 // insert or overwrite
    ages.insert({"alan", 41});        // insert only if absent
    ages.try_emplace("grace", 85);    // same, constructs in place

    if (auto it = ages.find("ada"); it != ages.end())
        std::println("ada is {}", it->second);

    if (ages.contains("linus")) std::println("found linus");   // C++20

    for (const auto &[name, age] : ages)      // order: unspecified!
        std::println("{} {}", name, age);

    std::map<std::string, int> sorted(ages.begin(), ages.end());
    for (const auto &[name, age] : sorted)    // order: alphabetical
        std::println("{} {}", name, age);
}
```

:::watch
`map[key]` **inserts** a default value if `key` is missing. So
`if (ages["linus"] == 0)` silently adds linus. Use `find` or `contains` for
lookups, `[]` only when you mean "insert or update". Also, `operator[]`
doesn't exist on a `const` map, because it might insert.
:::

The `if (init; cond)` form above (C++17) scopes the iterator to the `if`.
Handy.

## Iterators: pointers, generalized

Every container has `begin()` and `end()`, returning **iterators**. An iterator
is "a thing that points at an element": `*it` reads it, `++it` advances,
`it == end` means done. For a vector, the iterator basically *is* a pointer.
For a map, it's a pointer to a tree node with a smart `++`.

```cpp-frag
for (auto it = v.begin(); it != v.end(); ++it)  // what range-for expands to
    std::println("{}", *it);
```

`end()` points *one past* the last element: the same half-open range
`[begin, end)` idea as C's `p < arr + n`. Iterators are what make the
algorithms in the next chapter work on any container.

Iterator categories you'll hear about: *random access* (vector, deque,
array: `it + 5` works), *bidirectional* (map, list: only `++`/`--`), *forward*
(unordered_map). `std::sort` needs random access, which is why you can't
`std::sort` a `std::list` (it has its own `.sort()`).

## Hashing your own types

`std::unordered_map<Point, int>` needs to know how to hash a `Point`:

```cpp
#include <cstddef>
#include <functional>
#include <print>
#include <unordered_set>

struct Point {
    int x, y;
    bool operator==(const Point &) const = default;
};

template <>
struct std::hash<Point> {
    std::size_t operator()(const Point &p) const noexcept
    {
        std::size_t h = std::hash<int>{}(p.x);
        return h ^ (std::hash<int>{}(p.y) + 0x9e3779b9 + (h << 6) + (h >> 2));
    }
};

int main()
{
    std::unordered_set<Point> live{{1, 2}, {2, 2}, {3, 2}};
    std::println("{}", live.contains({2, 2}));
}
```

(That combination formula is boost's `hash_combine`. A sparse
`unordered_set<Point>` is a lovely way to run an infinite Game of Life.)

## Complexity cheat sheet

| Operation | vector | deque | list | map | unordered_map |
|---|---|---|---|---|---|
| index `[i]` | O(1) | O(1) | n/a | n/a | n/a |
| push/pop back | O(1)* | O(1) | O(1) | n/a | n/a |
| push/pop front | O(n) | O(1) | O(1) | n/a | n/a |
| insert middle | O(n) | O(n) | O(1)† | O(log n) | O(1) avg |
| find by key | O(n) | O(n) | O(n) | O(log n) | O(1) avg |
| iterate in order | ✓ | ✓ | ✓ | sorted | arbitrary |

\* amortized. † given an iterator to the spot.

## Exercises & Projects

### Drills

- Use `ages["linus"]` in a condition and then print `ages.size()`. Explain.
- Iterate an `unordered_map` of 10 entries twice, and on two different runs/compilers if you can. Is the order stable? Is it guaranteed?
- Put a `std::vector<int>` iterator in a variable, `push_back` 100 times, use the iterator under ASan.
- Use `std::priority_queue<int>` to print 10 random numbers largest-first, then smallest-first (`std::greater<int>`).
- Make an `unordered_map<Point,int>` without the `std::hash` specialization and read the error.

### Exercises

1. Rewrite `wordfreq` (chapter 5) with `std::unordered_map<std::string,int>`. Time both versions on a large book. Then try `std::map`. Table of results in a comment.
2. Implement an LRU cache (`get`, `put`, capacity) with `std::list` + `std::unordered_map<Key, list::iterator>`. Every operation O(1).
3. Infinite Game of Life on an `std::unordered_set<Point>`: compute the next generation by counting neighbors in an `unordered_map<Point,int>`. Run a Gosper glider gun for 1000 steps.
4. Dijkstra's shortest path on a grid maze read from a text file using `std::priority_queue`. Print the path drawn onto the maze.
5. Anagram groups: read a word list (`/usr/share/dict/words` if present) and print the 10 largest groups of anagrams using a map from sorted-letters to vector of words.

### ⭐ Project: minisearch, a small search engine

- **Time:** 1–2 weeks.
- **Roadmap:** Stage 2→3 bridge; a far more interesting resume line than "todo app". Uses everything from chapters 5–13. Sibling of codingchallenges "build your own grep/search".
- **Teaches:** choosing containers, inverted indexes, ranking, file walking (preview `std::filesystem::recursive_directory_iterator`; chapter 17 covers it fully).
- **MVP:**
  - `minisearch index DIR` walks a directory of text files and builds an inverted index: `unordered_map<std::string, std::vector<Posting>>` where a posting is `(doc id, term frequency)`.
  - `minisearch query "words here"` ranks documents by TF-IDF and prints the top 10 with scores and a snippet showing the first match in context.
  - Index saved to and loaded from a binary file of your own design (document the format in the README).
- **Extensions:**
  - Phrase queries (`"exact phrase"`) using stored positions.
  - BM25 ranking instead of TF-IDF; compare result quality on a corpus (e.g. the man pages, `man -k .` → dump text).
  - Prefix search with a trie or a sorted term list + `lower_bound`.
  - An interactive REPL mode with timing per query.
- **Done when:**
  - Indexes a 50 MB corpus in under ~10 s at `-O2` and answers queries in milliseconds (record your numbers).
  - Tests for tokenizer, scoring on a 3-document toy corpus with hand-computed expected scores.
  - README: architecture diagram, file format, container choices and why.
