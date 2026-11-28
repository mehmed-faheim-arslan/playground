# Smart Pointers: Ownership You Can See

So far our heap memory has hidden inside `std::vector` and `std::string`. But
sometimes you need one object on the heap: a tree node, a big object you
want to hand around, something polymorphic (chapter 16). In C that's
`malloc` + "remember who frees it". In modern C++ it's a smart pointer, and
the type itself says who frees it.

## `std::unique_ptr`: one owner

```cpp
#include <memory>
#include <print>
#include <string>

struct Monster {
    std::string name;
    int hp;
    ~Monster() { std::println("{} freed", name); }
};

std::unique_ptr<Monster> spawn(std::string name)
{
    return std::make_unique<Monster>(std::move(name), 100);
}

int main()
{
    auto m = spawn("goblin");           // m owns the goblin
    m->hp -= 30;
    std::println("{} has {} hp", m->name, m->hp);

    auto boss = std::move(m);           // ownership moves; m is now null
    if (!m) std::println("m is empty now");
}                                       // boss destroyed -> goblin freed
```

A `unique_ptr<T>` is a raw pointer with a destructor that calls `delete`. It's
**move-only** (copying it would mean two owners, which is the double-free you
used to debug). It costs nothing: same size as a raw pointer, same speed.

:::why
Ownership is now in the **type system**. A function returning
`std::unique_ptr<T>` says "you own this now". A function taking `T*` or `T&`
says "I'll look at it but not keep it". You can read a function signature and
know who frees what, which C can only tell you in comments. Rust takes
this idea and makes the compiler *check* it everywhere.
:::

**Always create with `std::make_unique<T>(args...)`**, not `new`. You should be
able to grep a modern codebase for `new ` and find almost nothing.

## A linked list, the C++ way

```cpp
#include <memory>
#include <print>

struct Node {
    int value;
    std::unique_ptr<Node> next;
};

int main()
{
    std::unique_ptr<Node> head;
    for (int i = 3; i >= 1; --i)
        head = std::make_unique<Node>(i, std::move(head));   // push front

    for (Node *p = head.get(); p; p = p->next.get())         // observe with raw ptrs
        std::print("{} ", p->value);
    std::println("");
}   // whole list freed automatically, node by node
```

Two lessons. First: the list frees itself with zero cleanup code. Second:
**raw pointers are still fine for observing**. `head.get()` gives a
non-owning `Node*`. The rule isn't "never use raw pointers", it's **"raw
pointers never own."**

:::watch
That automatic freeing is *recursive*: destroying `head` destroys `head->next`,
which destroys its `next`... A list of a million nodes can overflow the stack.
For long lists write a destructor that unlinks iteratively. (Classic interview
follow-up, and the reason linked lists are a famously hard exercise in Rust.)
:::

## `std::shared_ptr`: shared ownership, counted

Sometimes there genuinely isn't one owner, for example a texture used by several
sprites, freed when the last sprite is gone.

```cpp
#include <memory>
#include <print>

int main()
{
    auto tex = std::make_shared<int>(42);       // refcount 1
    {
        auto alias = tex;                       // refcount 2 (copyable!)
        std::println("count = {}", tex.use_count());
    }                                           // refcount 1
    std::println("count = {}", tex.use_count());
}                                               // refcount 0 -> freed
```

It's reference counting: copies increment an atomic counter, destructors
decrement it, last one frees. That costs something (an extra control block,
atomic operations), so it's not the default. **Reach for `unique_ptr` first;
use `shared_ptr` only when you can name the reason ownership is shared.**

## Cycles and `std::weak_ptr`

Reference counting has one famous failure: if A holds a `shared_ptr` to B and
B holds one to A, their counts never reach zero. Leak. The fix is
`std::weak_ptr`, a non-owning handle that can check if the object still
exists:

```cpp-frag
struct TreeNode {
    std::vector<std::shared_ptr<TreeNode>> children;  // parent owns children
    std::weak_ptr<TreeNode> parent;                    // child observes parent
};
// later:
if (auto p = node->parent.lock()) { /* p is a shared_ptr; parent alive */ }
```

Rule: ownership should form a **tree** (or DAG). Back-pointers are weak or raw.

## Passing smart pointers to functions

| Signature | Means |
|---|---|
| `void f(const Widget &w)` | f uses a widget; doesn't care who owns it (the default) |
| `void f(Widget *w)` | same, but may be null |
| `void f(std::unique_ptr<Widget> w)` | f **takes ownership** (caller must `std::move`) |
| `void f(std::shared_ptr<Widget> w)` | f **shares ownership** (keeps a copy) |
| `void f(std::unique_ptr<Widget> &w)` | f might reseat the caller's pointer (rare) |

Don't pass `const std::shared_ptr<T>&` everywhere "for speed"; pass `T&`
unless the function actually participates in ownership.

## Custom deleters: RAII for C libraries

`unique_ptr` can call any cleanup function, which turns C library handles
into RAII types in one line:

```cpp
#include <cstdio>
#include <memory>

struct FileCloser { void operator()(std::FILE *f) const { if (f) std::fclose(f); } };
using FilePtr = std::unique_ptr<std::FILE, FileCloser>;

int main()
{
    FilePtr f{std::fopen("/etc/hostname", "r")};
    if (!f) return 1;
    char line[256];
    if (std::fgets(line, sizeof line, f.get())) std::fputs(line, stdout);
}
```

That's your chapter 7 `File` class, written in two lines. Use this for SDL
windows, sqlite handles, `FILE*`s, OpenSSL contexts, or anything with a
`create`/`destroy` pair.

:::std
Core Guidelines **R.11**: avoid calling `new` and `delete` explicitly.
**R.20**: use `unique_ptr` or `shared_ptr` to represent ownership. **R.21**:
prefer `unique_ptr` over `shared_ptr` unless ownership is shared. The CERT C++
standard adds **MEM51-CPP**: properly deallocate dynamically allocated
resources.
:::

## Exercises & Projects

### Drills

- Try to copy a `unique_ptr`. Read the error. Then move it and print whether the source is null.
- Print `sizeof(std::unique_ptr<int>)`, `sizeof(int*)`, and `sizeof(std::shared_ptr<int>)`. Explain the difference.
- Build the A↔B `shared_ptr` cycle with destructors that print. Observe that nothing prints. Fix it with `weak_ptr`.
- Build a 1,000,000-node `unique_ptr` list and let it destruct. Did it crash? (Try with a smaller stack: `ulimit -s 1024`.) Write the iterative destructor.
- Wrap `std::malloc`/`std::free` in a `unique_ptr` with a lambda deleter: `std::unique_ptr<char, decltype(&std::free)> p{static_cast<char*>(std::malloc(10)), &std::free};`.

### Exercises

1. Write a singly linked `class IntList` with `push_front`, `pop_front`, `reverse()` (in place, no allocation), iteration, and an iterative destructor. Links are owning `unique_ptr`s; traversal uses observing raw pointers.
2. Write a doubly linked list where `next` is `unique_ptr` and `prev` is a raw pointer. Explain in a comment why `prev` can't be `unique_ptr`.
3. Write an `ObjectPool<Particle>`-lite: a `std::vector<std::unique_ptr<Particle>>` where dead particles are removed with `std::erase_if` (C++20).
4. Write a texture cache: `std::shared_ptr<Texture> get(std::string name)` that returns the cached texture if alive (store `weak_ptr`s in the cache) or loads a new one.
5. Wrap a C API you know (e.g. `opendir`/`closedir`) with a custom-deleter `unique_ptr` and list a directory.

### ⭐ Project: Ordered map, a binary search tree with `unique_ptr`

- **Time:** 1 week.
- **Roadmap:** #5 dslab continued (trees); the shape reappears in the Rust book (`Option<Box<Node>>`); compare them later.
- **Teaches:** ownership modeling, recursion over owned structures, observing pointers.
- **MVP:**
  - `class TreeMap` mapping `std::string` → `int`: `insert` (overwrites), `find` (returns `const int*` or `nullptr`), `erase`, `size`, in-order `for_each`.
  - Children are `std::unique_ptr<Node>`; no `new`/`delete` in your code.
  - `erase` handles all three cases (leaf, one child, two children). The two-child case is the real test of your ownership thinking.
- **Extensions:**
  - `height()`, and a pretty-printer that draws the tree sideways in the terminal.
  - Make it self-balancing: AVL rotations (rotations with `unique_ptr` are an excellent puzzle) or a treap.
  - `lower_bound(key)` and range queries.
- **Done when:**
  - A randomized test inserts/erases 100,000 keys, mirroring every operation in `std::map`, and checks they agree after each step.
  - ASan clean, no leaks.
  - README with complexity table and (if balanced) a height-vs-n graph or table.
