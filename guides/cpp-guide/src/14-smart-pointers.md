# Smart Pointers

## What to expect from this chapter

Containers own their elements, and most objects can live on the stack or as
members. But some things genuinely need a heap allocation with its own
lifetime: a tree whose nodes point to children, an object whose type is chosen
at runtime (chapter 25), something shared between several owners. In C that's
`malloc` and a `free` you must remember. C++'s `new` and `delete` are the same
deal with constructors attached, and the same bugs.

**Smart pointers** are RAII for heap objects: a small object that holds a
pointer and deletes the target in its destructor. `std::unique_ptr` is a sole
owner, with zero overhead over a raw pointer. `std::shared_ptr` is shared
ownership with a reference count. `std::weak_ptr` observes a shared object
without owning it. With them, `new` and `delete` disappear from application
code.

## `std::unique_ptr`

```cpp
#include <memory>
#include <print>
#include <string>

std::unique_ptr<std::string> make_greeting()
{
    return std::make_unique<std::string>("hello");
}

int main()
{
    auto p = make_greeting();
    std::println("{} ({} chars)", *p, p->size());

    auto q = std::move(p); // ownership moves to q
    std::println("p is empty: {}, q holds {}", p == nullptr, *q);
} // q's destructor deletes the string
```

```
hello (5 chars)
p is empty: true, q holds hello
```

- `std::make_unique<T>(args...)` allocates a `T`, constructs it with the
  arguments, and returns a `std::unique_ptr<T>` owning it. It replaces `new`.
- `*p` and `p->member` work as with a raw pointer. `p.get()` gives the raw
  pointer, for passing to code that only observes.
- When the `unique_ptr` is destroyed, it deletes its object. Exactly once, on
  every path.
- It's **move-only**. Copying would mean two owners, so it doesn't compile:

```
error: use of deleted function 'std::unique_ptr<_Tp, _Dp>::unique_ptr(const std::unique_ptr<_Tp, _Dp>&)'
```

  Moving transfers ownership and leaves the source null, which is chapter 13's
  movable handle, written once, generically.

And it's free: `sizeof(std::unique_ptr<int>)` is 8, a raw pointer, and with
optimization the generated code is identical to hand-written `new`/`delete`.

`unique_ptr` goes in containers (`std::vector<std::unique_ptr<Shape>>` is the
standard way to hold objects of different derived types, chapter 25) and as
class members, and the class becomes move-only automatically.

:::good Never write `new` or `delete` in application code.
```cpp-avoid
Widget* w = new Widget{args};
use(w);
delete w;                              // skipped by an early return or an exception
```
```cpp-prefer
auto w = std::make_unique<Widget>(args);
use(*w);                               // deleted automatically, on every path
```
A `new` without a matching `delete` on every path is a leak; a `delete` on the
wrong path is a double free. `make_unique` makes both impossible. Core
Guidelines R.11 ("Avoid calling `new` and `delete` explicitly") and R.23 ("Use
`make_unique()` to make `unique_ptr`s").
:::

### Custom deleters

A `unique_ptr` can own anything that needs releasing, not just `new`ed memory,
by giving it a deleter:

```cpp-frag
struct FileCloser {
    void operator()(std::FILE* f) const { std::fclose(f); }
};
using FilePtr = std::unique_ptr<std::FILE, FileCloser>;

FilePtr f{std::fopen("out.txt", "w")};
if (!f) throw std::runtime_error{"cannot open"};
std::fputs("hi\n", f.get());
// fclose runs when f is destroyed
```

`FileCloser` is a struct with an `operator()`, a **function object** (chapter
23), and because it's empty, `FilePtr` is still 8 bytes. This is the quickest
way to wrap a C library's "create/destroy" pair (chapter 29): one line per
resource type, and the movable-handle behavior comes for free.

## `std::shared_ptr`

When an object really has several owners, and it should live until the last
one is done with it, use `std::shared_ptr`:

```cpp-frag
auto config = std::make_shared<Config>(load_config());
Server server{config};     // the server keeps a shared_ptr
Logger logger{config};     // so does the logger
// the Config is deleted when the last of them is destroyed
```

A `shared_ptr` points to the object and to a **control block** holding a
reference count. Copying a `shared_ptr` increments the count (atomically, so
it's thread-safe), destroying one decrements it, and the object is deleted when
it reaches zero. `use_count()` shows the count.

That flexibility costs: a `shared_ptr` is 16 bytes (two pointers), copies do
atomic increments, and `make_shared` allocates the object and control block
together. More importantly, shared ownership makes lifetimes hard to reason
about: when *is* the object destroyed? Use it when ownership is genuinely
shared, and `unique_ptr` everywhere else.

:::good Prefer `unique_ptr`; use `shared_ptr` only for genuinely shared ownership.
```cpp-avoid
std::shared_ptr<Node> left, right;   // a tree: each node has exactly one parent
```
```cpp-prefer
std::unique_ptr<Node> left, right;   // single owner, zero overhead, clear lifetime
```
Most ownership is single: a parent owns its children, a container owns its
elements. `shared_ptr` "just in case" adds cost and hides who owns what. Core
Guidelines R.20 and R.21: "Use `unique_ptr` or `shared_ptr` to represent
ownership", "Prefer `unique_ptr` over `shared_ptr` unless you need to share
ownership."
:::

## Cycles and `std::weak_ptr`

Reference counting has one failure mode: a cycle. If `a` holds a `shared_ptr`
to `b` and `b` holds one to `a`, neither count ever reaches zero:

```cpp-frag
struct Node { std::shared_ptr<Node> other; };
auto a = std::make_shared<Node>();
auto b = std::make_shared<Node>();
a->other = b;
b->other = a;
// end of scope: both still referenced by each other: leaked
```

LeakSanitizer (part of ASan on Linux) reports it at exit:

```
==2402671==ERROR: LeakSanitizer: detected memory leaks
SUMMARY: AddressSanitizer: 64 byte(s) leaked in 2 allocation(s).
```

The fix is to make one direction a `std::weak_ptr`: a non-owning reference to
an object managed by `shared_ptr`s, which doesn't affect the count. To use it,
`lock()` it, which returns a `shared_ptr` (null if the object is gone):

```cpp-frag
struct Node {
    std::string name;
    std::shared_ptr<Node> next;   // owns forwards
    std::weak_ptr<Node> prev;     // observes backwards
};

if (auto p = node->prev.lock()) {
    std::println("previous is {}", p->name);
}
```

Parent pointers, back links and caches are the usual places for `weak_ptr`.

## Raw pointers and references as observers

Smart pointers express **ownership**. A function that just uses an object
doesn't care how it's owned, and shouldn't force its callers into a particular
smart pointer:

:::good Pass `T&` or `T*` to functions that only use an object.
```cpp-avoid
void draw(std::shared_ptr<Shape> s);        // copies a shared_ptr: atomic increment
void draw(const std::unique_ptr<Shape>& s); // only works for unique_ptr-owned shapes
```
```cpp-prefer
void draw(const Shape& s);                  // works for any Shape, however owned
void attach(std::unique_ptr<Shape> s);      // takes ownership: say so in the type
```
Take a smart pointer parameter only when the function participates in
ownership: by value to take it over (`unique_ptr`) or share it (`shared_ptr`).
Otherwise take a reference (or a raw pointer, if null is allowed). Call with
`draw(*p)` or `p.get()`. Core Guidelines R.30: "Take smart pointers as
parameters only to explicitly express lifetime semantics."
:::

So raw pointers aren't banned in modern C++; they mean "non-owning, may be
null". `T*` never owns. Everything that owns is a container, a smart pointer
or a RAII class.

:::std
Professional C++ has no `new`/`delete` outside low-level containers and
allocators: `std::make_unique` and `std::make_shared` instead, `unique_ptr` by
default, `shared_ptr` for real shared ownership, `weak_ptr` to break cycles, and
references or raw pointers for non-owning access. C resources are wrapped with
`unique_ptr` and a custom deleter. Core Guidelines R.3, R.11, R.20–R.24, R.30.
:::

## Summary

- `std::unique_ptr<T>` owns a heap object alone, deletes it automatically, is
  move-only, and costs nothing over a raw pointer. Create with
  `std::make_unique`.
- Custom deleters let `unique_ptr` own C resources (`FILE*`, handles).
- `std::shared_ptr<T>` shares ownership with an atomic reference count; 16 bytes;
  create with `std::make_shared`.
- Reference cycles leak; break them with `std::weak_ptr` and `lock()`.
- Functions that only use an object take `T&` or `T*`; smart pointer parameters
  mean ownership transfer or sharing.
- No `new` or `delete` in application code.

## Exercises & Projects

### Drills

- Copy a `unique_ptr` and read the error; then move it and check the source is null.
- Print `sizeof` of `unique_ptr<int>`, `shared_ptr<int>` and a `unique_ptr` with a function-pointer deleter (compare with an empty struct deleter).
- Print `use_count()` as you copy a `shared_ptr` into a vector and remove it again.
- Build a two-node `shared_ptr` cycle and read LeakSanitizer's report; fix it with `weak_ptr`.
- Wrap `fopen`/`fclose` in a `unique_ptr` with a custom deleter.
- Call `lock()` on a `weak_ptr` after the object is gone.

### Exercises

1. A singly linked list with `std::unique_ptr<Node> next` and `push_front`, `pop_front` and `size`. Then destroy a list of 1 000 000 nodes and see what happens (recursive destruction overflows the stack); write an iterative destructor.
2. A `std::vector<std::unique_ptr<Shape>>` where `Shape` is a struct with a `name`; sort it by name with `std::ranges::sort(v, [](const auto& a, const auto& b) { return a->name < b->name; });` from `<algorithm>` (algorithms and lambdas are chapter 23; copy this shape for now).
3. A cache: `std::unordered_map<std::string, std::weak_ptr<Image>>` that returns an existing `shared_ptr<Image>` if one is alive and loads a new one otherwise. Test that an image is reloaded after every user releases it.
4. Wrap `opendir`/`closedir` from `<dirent.h>` with `unique_ptr` and list a directory.
5. Find a C program of yours with `malloc`ed structs and rewrite its ownership with `unique_ptr`.

### ⭐ Project: treemap, a binary search tree map

- **Time:** 2 sessions.
- **Roadmap:** #5, the data-structures lab (the BST part), with ownership expressed in types.
- **Teaches:** `unique_ptr` for owned children, raw pointers for non-owning traversal, recursion with ownership, move-only classes, leak testing.
- **MVP:**
  - `class TreeMap` mapping `std::string` keys to `int` values, with nodes `struct Node { std::string key; int value; std::unique_ptr<Node> left, right; }`.
  - `insert_or_assign`, `find` (returning `const int*`, null if absent), `contains`, `erase`, `size`, `height`, and an in-order `for_each(callback)`.
  - `TreeMap` is move-only (copying would need a deep copy; add it as an extension).
  - Tests compare it with `std::map` on random operations; ASan reports no leaks. (`std::map<std::string, int>` from `<map>` is the standard library's ordered tree, chapter 22; for the tests you need only `m[key] = value`, `m.erase(key)`, `m.size()` and `m.contains(key)`.)
- **Build it step by step:**
  1. Create the project with `play new cpp treemap` with tests. *Check: `play test treemap` runs.*
  2. Write `insert_or_assign` iteratively, walking with a `std::unique_ptr<Node>*` (a pointer to the owning slot) so the new node can be stored in it. *Check: inserting 1 000 keys gives `size() == 1000` and `find` returns each value.*
  3. Write `find`, `contains` and `height`. *Check: height of a tree built from sorted keys is the key count (degenerate); from random keys it's much smaller.*
  4. Write in-order `for_each`. *Check: it visits keys in sorted order.*
  5. Write `erase`, covering no children, one child and two children (move the in-order successor's key and value up, then erase the successor). *Check: random erase/insert sequences match `std::map` after every step.*
  6. Make the destructor iterative, or at least test the recursion depth (a degenerate tree of 100 000 nodes). *Check: destroying a degenerate tree of 100 000 nodes doesn't crash.*
  7. Run the random test for 100 000 operations under ASan and UBSan. *Check: clean, no leaks.*
- **Extensions:**
  - Make it a template over key and value types (after chapter 19).
  - Balance it as a treap or AVL tree, and compare heights.
  - A deep-copy constructor and `operator=`, tested for independence.
- **Done when:** random tests match `std::map`, there are no leaks or crashes on degenerate trees, ownership is entirely in `unique_ptr`s, and the README explains why `shared_ptr` would be wrong here.
