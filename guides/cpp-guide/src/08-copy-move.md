# Copy, Move, and the Rules of Zero, Three, and Five

Last chapter's `File` class had two odd lines:

```cpp-frag
File(const File &) = delete;
File &operator=(const File &) = delete;
```

This chapter explains them, and in doing so explains the most C++-specific
idea in C++: **move semantics**.

## The problem: what does copying an owner mean?

In C, `struct buffer a = b;` copies the bytes of the struct. If the struct
contains a pointer to heap memory, now *two* structs point at the same block,
and whoever frees it second has a double-free. You've hit this.

C++ lets a class *define* what copying means, through two special members:

- **copy constructor** `T(const T &other)`: making a new object from an existing one,
- **copy assignment** `T &operator=(const T &other)`: overwriting an existing object.

If you don't write them, the compiler generates them: memberwise copy. For a
class whose members are `std::string` and `std::vector`, that's correct:
each member deep-copies itself. For a class holding a raw owning pointer,
it's the C double-free bug again.

## Let's write one by hand: a tiny buffer

```cpp
#include <algorithm>
#include <cstddef>
#include <print>
#include <utility>

class Buffer {
public:
    explicit Buffer(std::size_t n) : size_{n}, data_{new int[n]{}} {}
    ~Buffer() { delete[] data_; }

    // copy: allocate our own block and copy the contents (deep copy)
    Buffer(const Buffer &o) : size_{o.size_}, data_{new int[o.size_]}
    {
        std::copy(o.data_, o.data_ + size_, data_);
    }
    Buffer &operator=(const Buffer &o)
    {
        if (this != &o) {
            Buffer tmp{o};          // copy first (if this throws, *this is untouched)
            swap(tmp);              // then swap; tmp's destructor frees our old block
        }
        return *this;
    }

    // move: steal the block, leave the source empty
    Buffer(Buffer &&o) noexcept
        : size_{std::exchange(o.size_, 0)}, data_{std::exchange(o.data_, nullptr)} {}
    Buffer &operator=(Buffer &&o) noexcept
    {
        Buffer tmp{std::move(o)};
        swap(tmp);
        return *this;
    }

    void swap(Buffer &o) noexcept { std::swap(size_, o.size_); std::swap(data_, o.data_); }
    int &operator[](std::size_t i) { return data_[i]; }
    std::size_t size() const { return size_; }

private:
    std::size_t size_;
    int *data_;
};

int main()
{
    Buffer a{4};
    a[0] = 42;
    Buffer b = a;               // copy: b has its own block
    b[0] = 7;
    Buffer c = std::move(a);    // move: c takes a's block; a is now empty
    std::println("b[0]={} c[0]={} a.size()={}", b[0], c[0], a.size());
}
```

(`new int[n]{}` / `delete[]` are C++'s `calloc`/`free`. You'll basically never
write them outside of exercises like this one; the next chapter
is for.)

## Moves: "you're about to die anyway, give me your stuff"

Look at the move constructor: `Buffer(Buffer &&o)`. The `&&` is an **rvalue
reference**: a reference to an object that's about to go away (a temporary,
or something you explicitly gave up with `std::move`). Since it's going away,
we don't need to copy its heap block: we *steal the pointer* and set the
source's pointer to null so its destructor frees nothing.

A move is three pointer-sized copies instead of an allocation and a memcpy.
This is why returning a `std::vector` by value is cheap, why `push_back` of a
temporary string doesn't copy the characters, and why sorting a vector of
strings is fast.

:::watch
**`std::move` doesn't move anything.** It's a cast that says "treat this as
an rvalue; I'm done with it". The actual stealing happens in the move
constructor that then gets picked. After `std::move(x)`, `x` is in a "valid
but unspecified" state: you may assign to it or destroy it, but don't read it.
Using a moved-from object is a classic C++ bug, and one Rust makes a
compile error. Remember that when you get there.
:::

## The rule of zero, three, and five

- **Rule of zero** (the goal): if your class only holds members that manage
  themselves (`std::string`, `std::vector`, `std::unique_ptr`), write *none* of
  the special members. The generated ones are correct, including moves.
- **Rule of three** (old C++): if you write any of destructor / copy ctor /
  copy assignment, you probably need all three.
- **Rule of five** (modern): add move constructor and move assignment to that
  list.

In practice: **write rule-of-five classes only for low-level resource
wrappers** (like `Buffer` or `File`), keep them tiny, and build everything else
out of them with the rule of zero.

## Choosing semantics: three common shapes

| Shape | Copy | Move | Example |
|---|---|---|---|
| Value type | deep copy | steal | `std::string`, `std::vector`, `Buffer` above |
| Unique owner | `= delete` | steal | `File`, `std::unique_ptr`, `std::thread` |
| Immovable | `= delete` | `= delete` | `std::mutex` (others hold pointers to it) |

So `File` from last chapter should get move operations: a file handle can't
be meaningfully duplicated, but ownership of it can be handed off, for example
returning a `File` from a factory function.

## Pass by value, then move

Remember the chapter 4 table row "function will keep its own copy anyway → by
value"? Here's why:

```cpp-frag
class Person {
public:
    explicit Person(std::string name) : name_{std::move(name)} {}
private:
    std::string name_;
};
Person p{"Ada"};              // temporary → moved into parameter → moved into member
std::string n = "Grace";
Person q{n};                  // copied once into the parameter, then moved
```

One signature handles both cases optimally. That's the idiom for
constructors that store their arguments.

:::std
Core Guidelines **C.20** (rule of zero: if you can avoid defining default
operations, do) and **C.21** (if you define or delete any copy, move or
destructor function, define or delete them all). **C.66**: make move
operations `noexcept`. clang-tidy checks all three.
:::

## Exercises & Projects

### Drills

- Add `std::println` to each special member of `Buffer` and run: `Buffer b = a;`, `b = a;`, `Buffer c = std::move(a);`, `c = Buffer{8};`, returning a `Buffer` from a function. Which ran? Any surprises (copy elision)?
- Remove the copy constructor from `Buffer` (keep the destructor) and run `Buffer b = a;` under ASan. Read the double-free report.
- Read a moved-from `std::string` and print it. What do you get? (Unspecified, usually empty. Don't rely on it.)
- Mark the move constructor not-`noexcept` and push 10 `Buffer`s into a `std::vector<Buffer>`, printing which special members run on reallocation. Now restore `noexcept`. Why does `vector` care?
- Give `File` from chapter 7 a move constructor and move assignment.

### Exercises

1. Write `class String` (your own, `char *` + length) with all five special members, `c_str()`, `append()`, and `operator[]`. Test it hard under ASan.
2. Write a function `std::vector<std::string> make_names(int n)` and prove with a counting class that returning it doesn't copy the elements.
3. Write `class UniqueFd` wrapping a POSIX file descriptor: move-only, `release()` and `reset(int)` members, `get()`. Use it to `open`/`read`/`close`.
4. Measure: push 1,000,000 `std::string`s of length 100 into a vector with `push_back(s)` vs `push_back(std::move(s))` vs `emplace_back(...)`. Report times.
5. Write the copy-and-swap assignment for `String` and explain in a comment why it's exception-safe.

### ⭐ Project: Vec, your C dynarray rebuilt in C++

- **Time:** 1 week.
- **Roadmap:** #5 Data-structures lab (§12 Stage 2), C++ edition. In chapter 11 it becomes `Vec<T>`.
- **Teaches:** rule of five, exception safety, growth strategy, raw memory.
- **MVP:**
  - `class IntVec`: `push_back`, `pop_back`, `operator[]`, `at` (throws), `size`, `capacity`, `reserve`, `clear`, `begin()`/`end()` returning `int*` so range-for works.
  - All five special members; move operations `noexcept`; copy uses copy-and-swap.
  - Growth factor documented in README (2× vs 1.5×; look up why folly picked 1.5×).
- **Extensions:**
  - `insert(pos, value)` and `erase(pos)` with correct element shifting.
  - `shrink_to_fit()`; comparison `operator==`.
  - Benchmark against `std::vector<int>` for 10M pushes with and without `reserve`.
- **Done when:**
  - 40+ asserts (incl. self-assignment, move-from then reuse via assignment, copying an empty vec) pass under ASan/UBSan.
  - Valgrind or ASan reports zero leaks.
  - README: diagram of size/capacity, growth factor, benchmark table.
