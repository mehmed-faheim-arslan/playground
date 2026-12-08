# Copy and Move

## What to expect from this chapter

In C, assigning a struct copies its bytes, and a struct holding a pointer ends
up with two pointers to the same memory. In C++, a class decides what copying
means, through its **copy constructor** and **copy assignment operator**, and
for classes like `std::string` and `std::vector` copying means a real, deep copy
of the contents.

Deep copies are expensive, and many are pointless: the source is a temporary
about to be destroyed anyway. C++11's answer was **move semantics**: a second
pair of operations that *steal* the source's resources instead of duplicating
them. Moves are why returning a vector from a function, or putting a string into
a container, is cheap. This chapter covers both, the rules for when you need
to write them (usually you don't), and `std::move`, the most misunderstood
function in the standard library.

## Watching copies and moves

Here's a class that prints whenever it's copied or moved:

```cpp
#include <print>
#include <string>
#include <utility>

struct Noisy {
    std::string name;

    explicit Noisy(std::string n) : name{std::move(n)} {}
    Noisy(const Noisy& other) : name{other.name} { std::println("copy {}", name); }
    Noisy(Noisy&& other) noexcept : name{std::move(other.name)} { std::println("move {}", name); }
    Noisy& operator=(const Noisy& other)
    {
        name = other.name;
        std::println("copy-assign {}", name);
        return *this;
    }
    Noisy& operator=(Noisy&& other) noexcept
    {
        name = std::move(other.name);
        std::println("move-assign {}", name);
        return *this;
    }
};

Noisy make()
{
    Noisy n{"made"};
    return n;
}

int main()
{
    Noisy a{"a"};
    Noisy b = a;            // copy
    Noisy c = std::move(a); // move
    std::println("a.name after the move: '{}'", a.name);
    Noisy d = make();       // neither! (see below)
    b = c;                  // copy assignment
    b = std::move(d);       // move assignment
}
```

```
copy a
move a
a.name after the move: ''
copy-assign a
move-assign made
```

The four special member functions, and their signatures:

| Operation | Signature | Called for |
|---|---|---|
| copy constructor | `T(const T& other)` | `T b = a;`, passing by value |
| move constructor | `T(T&& other) noexcept` | `T b = std::move(a);`, returning, temporaries |
| copy assignment | `T& operator=(const T& other)` | `b = a;` |
| move assignment | `T& operator=(T&& other) noexcept` | `b = std::move(a);`, `b = make();` |

`T&&` is an **rvalue reference**: a reference that binds to temporaries
(**rvalues**) and to objects you've explicitly said you're done with.

### `std::move` doesn't move

`std::move(a)` doesn't move anything. It's a cast: it turns `a` into an rvalue
reference, which says "I'm done with `a`; its contents may be taken". Whether
anything is actually taken depends on what receives it. Passed to a move
constructor, the move constructor takes `a`'s string buffer, leaving `a.name`
empty.

The moved-from object is still a valid object, and its destructor will run, but
its value is "valid but unspecified". For standard library types, the only
things you should do with it are destroy it or assign a new value to it.

:::watch
Using an object after moving from it is a bug that compiles cleanly:

```cpp-frag
std::string s = "hello";
std::vector<std::string> v;
v.push_back(std::move(s));
std::println("{}", s);   // probably prints nothing; don't rely on anything
```

clang-tidy's `bugprone-use-after-move` check catches most of these (chapter
32). Move from a variable only as its last use.
:::

## Copy elision

`Noisy d = make();` printed nothing at all. `make()` builds `n`, returns it, and
`d` is initialized from the result, which could take a copy or a move, but the
compiler constructs `n` directly in `d`'s storage and skips both. That's **copy
elision** (here "named return value optimization", NRVO). Returning a temporary
(`return Noisy{"x"};`) is guaranteed to be elided since C++17; returning a named
local is elided by every major compiler in practice, and moved if not.

The consequence: **returning by value is cheap**. Return vectors, strings and
your own objects by value, and don't use output parameters to avoid copies
(chapter 7's advice now has its justification).

:::good Return by value; don't `std::move` a local in a return statement.
```cpp-avoid
std::vector<int> build()
{
    std::vector<int> v = compute();
    return std::move(v);   // blocks NRVO: forces a move instead of nothing
}
```
```cpp-prefer
std::vector<int> build()
{
    std::vector<int> v = compute();
    return v;              // elided, or moved at worst
}
```
`return std::move(local)` makes the return a cast expression, which disables
the elision, so it's never faster and sometimes slower. GCC warns
(`-Wpessimizing-move`, in `-Wall`). Core Guidelines F.48: "Don't `return
std::move(local)`."
:::

## When the compiler writes them for you

If you declare none of the special member functions, the compiler generates
them all, member by member: the copy constructor copies each member, the move
constructor moves each member, and so on. For a class whose members are
strings, vectors and numbers, that's exactly right.

This leads to the two rules that decide whether you write any of this code.

**The rule of zero.** If every member manages itself (chapter 12), declare none
of the special members. The generated ones are correct, and they're `noexcept`
when the members' are. Almost every class you write should follow this rule.

**The rule of five.** If a class directly owns a resource and needs a custom
destructor, it almost certainly needs custom copy and move operations too (or
must delete them): the generated copy would copy the raw handle, and both
copies would release it (the double free from chapter 12). So declare all five:
destructor, copy constructor, copy assignment, move constructor, move
assignment, either defining or deleting each.

Declaring a destructor or a copy operation stops the compiler from generating
the move operations, so a class that declares only a destructor silently copies
where it could move. That's another reason to follow the rule of zero, and to
write `= default` explicitly when you want the generated version.

### A movable handle

Chapter 12's `File` deleted its copy operations. Here's how to make it
**movable**, so ownership can be transferred (returned from a function, stored
in a vector) but not duplicated:

```cpp-frag
class File {
public:
    File(const char* path, const char* mode);
    ~File() { if (f_ != nullptr) std::fclose(f_); }

    File(const File&) = delete;
    File& operator=(const File&) = delete;

    File(File&& other) noexcept : f_{std::exchange(other.f_, nullptr)} {}
    File& operator=(File&& other) noexcept
    {
        if (this != &other) {
            if (f_ != nullptr) std::fclose(f_);
            f_ = std::exchange(other.f_, nullptr);
        }
        return *this;
    }

private:
    std::FILE* f_;
};
```

The move constructor takes the pointer and leaves `nullptr` in the source
(`std::exchange` returns the old value and stores the new one), so the
moved-from `File`'s destructor does nothing. The move assignment closes its own
file first, then takes the other's. That's the whole rule-of-five pattern for an
owning handle, and it's exactly what `std::unique_ptr` (chapter 14) does
generically, which is why you'll rarely write it.

## `noexcept` on moves matters

Mark move operations `noexcept`. It's not just documentation: `std::vector`
uses the move constructor to relocate elements when it grows only if the move
can't throw; otherwise, to keep its strong exception guarantee (chapter 18), it
copies. Here's `Noisy` growing a vector from capacity 1 to 2, with and without
`noexcept` on its move constructor:

```
with noexcept:       without noexcept:
move x               move x
move y               move y
move x               copy x
```

The last line is the relocation of `x` into the new memory. Without
`noexcept`, every growth of a vector of strings would copy every string. The
generated move operations are `noexcept` automatically when the members' are,
another win for the rule of zero.

## Passing by value to keep a copy

Chapter 7's last parameter rule: a function that **keeps** a copy of its
argument should take it by value and move it into place:

```cpp-frag
class Person {
public:
    explicit Person(std::string name) : name_{std::move(name)} {}
private:
    std::string name_;
};

Person p1{"Ada"};             // the temporary string is moved: no copy
std::string n = "Grace";
Person p2{n};                 // one copy, into the parameter; then a move
Person p3{std::move(n)};      // no copy at all
```

One constructor handles every case with at most one copy, which happens only
when the caller keeps their own string. That's the pattern in Tracer's
constructor in chapter 12.

:::good Follow the rule of zero; when you can't, follow the rule of five.
```cpp-avoid
class Buffer {
    char* data_;
public:
    ~Buffer() { delete[] data_; }
    // copy and move left to the compiler: copying copies the pointer -> double delete
};
```
```cpp-prefer
class Buffer {
    std::vector<char> data_;   // rule of zero: nothing to write
};
```
A class whose members manage themselves needs no special members and gets
correct, `noexcept` copies and moves for free. Write the five only in a small
class that owns one raw resource, and then write (or delete) all five. Core
Guidelines C.20, C.21 ("If you define or `=delete` any copy, move, or destructor
function, define or `=delete` them all"), C.66 ("Make move operations
`noexcept`").
:::

:::std
Professional C++ classes are rule-of-zero almost everywhere. Owning handles
that can't use a standard type implement or delete all five special members,
with `noexcept` moves. Functions return by value, take sink parameters by value
and `std::move` them into place, and never `return std::move(local)`. clang-tidy
checks for use-after-move.
:::

## Summary

- Copy constructor and copy assignment duplicate; move constructor and move
  assignment take the source's resources, leaving it valid but unspecified.
- `T&&` binds to temporaries and to `std::move(x)`; `std::move` is only a cast.
  Don't use an object after moving from it.
- Copy elision constructs returned objects in place; return by value, and never
  `return std::move(local)`.
- Rule of zero: let the compiler generate everything. Rule of five: a class with a
  custom destructor needs custom (or deleted) copy and move operations.
- Make moves `noexcept`, or `std::vector` copies instead of moving when it grows.
- Sink parameters: take by value, then `std::move` into the member.

## Exercises & Projects

### Drills

- Run the `Noisy` example and predict each line before you look.
- Remove `noexcept` from the move constructor and watch a vector growth copy instead of move.
- Write `return std::move(local);` and read the `-Wpessimizing-move` warning.
- Print a `std::string` after moving from it, then assign it a new value and print again.
- Give a class only a destructor and check (with prints) whether it's moved or copied when returned from a vector-growth.
- Make chapter 12's `File` movable and move it into a `std::vector<File>`.

### Exercises

Test-first, counting copies and moves with static counters in a test type.

1. Write `std::vector<std::string> split(std::string_view)` returning by value, and show (with a counting type) that returning costs no copies.
2. A `Person` class with a sink constructor; test that constructing from a temporary, an lvalue and `std::move(lvalue)` costs 0, 1 and 0 copies.
3. Make your chapter 12 `Fd` movable, with tests that the moved-from object doesn't close the descriptor.
4. A class that stores a `std::unique_ptr` member (chapter 14 preview: it's move-only); confirm the compiler deletes its copy operations automatically.
5. Explain, with a test, what happens when you `std::move` a `const` object.

### ⭐ Project: strbuf, your own string class

- **Time:** 2 sessions.
- **Roadmap:** the classic C++ exercise in the rule of five, and a look inside `std::string`; preparation for chapter 24's own containers.
- **Teaches:** all five special members, deep copy, `noexcept` move, self-assignment safety, `std::exchange`, testing ownership with sanitizers.
- **MVP:**
  - `class StrBuf` owning a heap buffer (`char* data_`, `std::size_t size_`, `std::size_t capacity_`), always null-terminated.
  - Constructors from `const char*` and `std::string_view`, `size()`, `c_str()`, `append(std::string_view)` with geometric growth, `operator==` and `operator[]`.
  - Correct copy (deep), move (stealing, `noexcept`), copy and move assignment (self-assignment safe), and destructor.
  - Tests that count allocations, and pass under ASan.
- **Build it step by step:**
  1. Create the project with `play new cpp strbuf` with tests. *Check: `play test strbuf` runs.*
  2. Write the constructors, destructor, `size`, `c_str` and `operator[]`, allocating with `new char[capacity_ + 1]`. (`new T[n]` is C++'s `malloc` for arrays, and it must be released with `delete[] p`, never `free` or plain `delete`; chapter 14 covers `new`. The operators are member functions with the same shape as `operator=` above: `char& operator[](std::size_t i)` plus a `const` overload returning `char`, and `bool operator==(const StrBuf& other) const`; chapter 15 covers operators in full.) *Check: construct, read back, and no leaks reported by ASan.*
  3. Write `append` with doubling growth. *Check: appending 10 000 single characters works, and capacity grows geometrically (count reallocations).*
  4. Write the copy constructor and copy assignment (use copy-and-swap, or check `this != &other`). *Check: copies are independent (modify one, the other is unchanged); `s = s;` is safe.*
  5. Write the move operations with `std::exchange`, leaving the source empty but valid. *Check: a moved-from `StrBuf` has size 0 and can be assigned to; moving allocates nothing (count allocations).*
  6. Put `StrBuf`s in a `std::vector` and grow it. *Check: with a counter in the copy constructor, growth copies zero times. Remove `noexcept` and see it copy.*
  7. Run everything under ASan and UBSan. *Check: clean, including self-assignment and moved-from cases.*
- **Extensions:**
  - Small-string optimization: store strings up to 15 bytes inside the object, and test both modes.
  - `std::formatter<StrBuf>` so it prints with `std::println` (chapter 15).
- **Done when:** all five special members are tested, vector growth never copies, ASan is clean, and the README explains each special member and why the rule of zero makes you glad `std::string` exists.
