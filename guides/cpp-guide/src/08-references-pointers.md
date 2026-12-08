# References and Pointers

## What to expect from this chapter

C++ has C's pointers, unchanged, and adds **references**: another name for an
existing object. A reference can't be null and can't be pointed somewhere else,
so it's the safer tool for the most common reason C passes pointers, "let the
function see (or change) my variable". This chapter covers references,
`nullptr`, when to use a pointer instead, and the bug that both share and C++
makes easier to commit than C: the **dangling reference**.

## References

```cpp
#include <print>

void bump(int& n)
{
    ++n; // changes the caller's variable
}

int main()
{
    int x = 1;
    int& r = x; // r is another name for x
    r = 5;
    bump(x);
    std::println("{} {}", x, &r == &x);
}
```

```
6 true
```

- `int& r = x;` declares a **reference** to `x`. From then on, `r` *is* `x`:
  assigning to `r` assigns to `x`, and `&r` is `x`'s address. There's no
  separate object.
- A reference must be initialized (`'r' declared as reference but not
  initialized`) and can never be made to refer to something else. `r = y;`
  assigns `y`'s value to `x`; it doesn't rebind `r`.
- There's no null reference. A function taking `int&` can assume it was given
  a real `int`.
- `bump(x)` passes `x` by reference with no `&` at the call site. That's the
  main criticism of references: the call doesn't show that `x` may change.
  Naming functions clearly, and using `const T&` for everything that doesn't
  change, are the compensation.

### `const` references

A `const T&` parameter gives a function read access without a copy, which is
why chapter 7 recommended it for expensive inputs:

```cpp-frag
std::size_t count_words(const std::string& text);   // no copy; can't modify text
```

A `const` reference can also bind to a **temporary**, and that extends the
temporary's life to the reference's:

```cpp-frag
std::string make();
const std::string& s = make();   // the returned string lives as long as s
```

That rule is what lets you pass `count_words("some literal")`: a temporary
`std::string` is created for the call and lives until the call ends. But the
lifetime extension only applies to a reference bound *directly* to the
temporary, which leads to the dangers below.

## Pointers

Pointers work exactly as in C: `&x` takes an address, `*p` dereferences,
`p->member` accesses through a pointer, and pointer arithmetic is the same. Two
things change.

**`nullptr`** is the null pointer. It has its own type (`std::nullptr_t`), so
it can't be mistaken for the integer 0 when overloads are involved. `NULL`
is still there, a macro from the C headers (`<cstddef>`, `<cstdio>`, ...) that
expands to an integer constant (GCC's is a builtin, `__null`), so with
overloads `f(int)` and `f(int*)`, `f(NULL)` is ambiguous or picks the `int`
one, never the pointer one. Don't use it.

```cpp-frag
void bump_if(int* n)
{
    if (n != nullptr) ++*n;
}
bump_if(&x);
bump_if(nullptr);
```

**Owning raw pointers are out.** In modern C++, a raw pointer (`T*`) is a
non-owning "may be null" reference. Memory you own lives in containers
(chapter 10) and smart pointers (chapter 14), never behind a raw pointer you
must remember to `delete`.

### References or pointers?

| Use | When |
|---|---|
| `T` (by value) | the function needs its own copy, or `T` is cheap |
| `const T&` | read-only access, never null |
| `T&` | the function modifies the caller's object, never null |
| `T*` / `const T*` | "may be absent" (null is a valid value), or C interop |
| `std::optional<T>` | an optional *value* (chapter 17) |
| smart pointers | ownership (chapter 14) |

:::good Use a reference when null isn't a valid argument.
```cpp-avoid
void render(const Scene* scene)   // must the callee check for null? can the caller pass it?
{
    draw(scene->root);
}
```
```cpp-prefer
void render(const Scene& scene)   // there is always a scene
{
    draw(scene.root);
}
```
A pointer parameter makes every reader ask whether null is allowed. A
reference answers it. Core Guidelines F.60: "Prefer `T*` over `T&` when 'no
argument' is a valid option", and the converse.
:::

The `const` placements on pointers read right to left, as in C:

```cpp-frag
const int* p1;        // pointer to const int: can't change *p1
int* const p2 = &x;   // const pointer to int: can't change p2
const int* const p3 = &x;   // neither
```

## Dangling references

A reference or pointer to an object that no longer exists is **dangling**, and
using it is undefined behavior. This is C's use-after-free, and C++ adds ways
to create it that look innocent.

### Returning a reference to a local

```cpp-err
int& counter()
{
    int count = 0;
    return count;   // count dies here
}

int main() { return counter(); }
```

In C++23 this is an error:

```
error: cannot bind non-const lvalue reference of type 'int&' to an rvalue of type 'int'
```

(The message is indirect: C++23 treats a returned local as an rvalue, which
can't bind to `int&`. Older standards only warned.) Returning a `const int&` to a
local is still only a warning. Return by value instead; it's cheap, and
chapter 13 shows why even large objects return cheaply.

### References into a container that grows

```cpp-frag
std::vector<int> v{1, 2, 3};
int& first = v[0];
v.push_back(4);   // may move every element to new memory
std::println("{}", first);
```

Under AddressSanitizer:

```
==2383589==ERROR: AddressSanitizer: heap-use-after-free on address 0x7bfd87de0010 ...
READ of size 4 at 0x7bfd87de0010 thread T0
```

`push_back` may reallocate, moving every element and freeing the old memory,
so `first` refers to freed memory. Without the sanitizer, the program printed
a value, possibly even the right one. It's the same rule as Zig's `ArrayList`
(and C's `realloc`): growing a container invalidates references, pointers and
iterators into it. Keep an index instead, or take the reference after the last
insertion.

### Views of temporaries

The worst version produces **no warning at all**:

```cpp-frag
std::string make();
std::string_view v = make();   // the string is destroyed at the end of this line
std::println("{}", v);         // reads freed memory
```

A `std::string_view` (chapter 9) is a non-owning view, like a Zig slice. Unlike
`const std::string&`, it doesn't extend the temporary's lifetime, so the string
is destroyed at the semicolon. GCC has a warning for some related patterns
(`-Wdangling-reference`, in `-Wall`), for example binding a reference to the
result of a function that returns a reference to its argument:

```cpp-frag
const int& first(const std::vector<int>& v) { return v[0]; }
const int& r = first(std::vector<int>{1, 2});
// warning: possibly dangling reference to a temporary [-Wdangling-reference]
```

but it can't catch everything. AddressSanitizer catches most of what reaches
runtime (with `detect_stack_use_after_return` enabled for stack cases).

:::watch
The rule from the Zig book holds unchanged: **never keep a reference, pointer
or view to something that lives shorter than the reference.** Views
(`std::string_view`, `std::span`) are for parameters and short-lived locals;
store owning types (`std::string`, `std::vector`) in members and containers.
:::

:::good Store owners; pass views.
```cpp-avoid
struct User {
    std::string_view name;   // views memory someone else owns: until when?
};
```
```cpp-prefer
struct User {
    std::string name;        // owns its characters
};
void greet(std::string_view name);   // a view is fine for the duration of a call
```
A view member makes the object's validity depend on some other object's
lifetime, which no type checks. Core Guidelines F.43 and ES.65 ("Don't
dereference an invalid pointer") are about exactly this.
:::

## Rvalue references, briefly

You'll see `T&&` in signatures. It's an **rvalue reference**, a reference that
binds to temporaries and to objects explicitly given up with `std::move`, and
it's the basis of move semantics (chapter 13). Until then, read `T&&` as "a
reference to something whose contents may be taken".

:::std
Professional C++ passes non-null objects by reference, uses raw pointers only
as non-owning, nullable references, writes `nullptr`, never `NULL` or `0`, keeps
views short-lived, and runs tests under AddressSanitizer to catch dangling
references. Core Guidelines F.15–F.17 (parameter passing), F.60 (pointers for
optional arguments), R.3 ("A raw pointer is non-owning").
:::

## Summary

- `T& r = x;` makes `r` another name for `x`: must be initialized, can't be
  null, can't be rebound.
- `const T&` reads without copying and can bind to temporaries (extending their
  life when bound directly).
- Pointers are C's; use `nullptr`; raw pointers don't own memory.
- Reference when null isn't allowed, pointer when it is, value when cheap or
  when you need a copy.
- Dangling references are undefined behavior: references to locals, to elements
  of a container that grew, and views of temporaries (`string_view` of a
  returned `std::string`, with no warning).
- Store owners, pass views; test under AddressSanitizer.

## Exercises & Projects

### Drills

- Declare a reference without initializing it, and read the error.
- Assign through a reference, then "rebind" it with `r = y;` and print both variables.
- Return a reference to a local, then a `const` reference to a local, and compare the diagnostics.
- Take a reference to `v[0]`, push back until the vector grows, and run under ASan.
- Bind a `std::string_view` to a function's returned `std::string` and print it under ASan.
- Overload `void f(int)` and `void f(int*)`, then call `f(nullptr)`, `f(0)` and `f(NULL)`. Which overload does each pick, and what does GCC say about the last?

### Exercises

Test-first.

1. `void swap_ints(int& a, int& b)`; then compare it with `std::swap`.
2. `int* find_first(std::vector<int>& v, int target)` returning `nullptr` when not found; use the result to change the element. Test both cases.
3. `void trim_in_place(std::string& s)` removing leading and trailing spaces.
4. `const std::string& longest(const std::vector<std::string>& words)`; what should it do for an empty vector? Write the test that shows why returning a reference is risky here, and change the design.
5. Write a struct holding a `std::string_view` to a temporary, show the bug under ASan, and fix it.

### ⭐ Project: inplace, algorithms that modify their input

- **Time:** 1 session.
- **Roadmap:** the in-place array algorithms from the C guide, now with references; preparation for chapter 23's algorithms.
- **Teaches:** reference and `const` reference parameters, pointer parameters for optional outputs, avoiding dangling references, index-based design.
- **MVP:**
  - `void reverse(std::vector<int>& v)`, `void rotate_left(std::vector<int>& v, int k)` (any `k`, including negative), `int partition(std::vector<int>& v, int pivot)` (returns the split index), and `void dutch_flag(std::vector<int>& v, int low, int high)`.
  - `bool min_max(const std::vector<int>& v, int* min_out, int* max_out)`, where each output pointer may be null if the caller doesn't need it.
  - Each function tested against a reference implementation using copies and the standard library.
- **Build it step by step:**
  1. Create the project with `play new cpp inplace` with a test target. *Check: `play test inplace` runs.*
  2. Write `reverse` with two indexes and `std::swap`. *Check: tests for empty, one, two and odd lengths.*
  3. Write `rotate_left` with three reversals. *Check: compared with `std::rotate` on a copy, for `k` from -20 to 20 and several lengths.*
  4. Write `partition` (Lomuto or Hoare). *Check: every element before the returned index is less than `pivot`, every element after is not, and the vector holds the same multiset (sort copies and compare).*
  5. Write `dutch_flag`. *Check: the three regions are correct on random input.*
  6. Write `min_max` with nullable output pointers. *Check: calls with both, one and neither output.*
  7. Run the tests under ASan and UBSan with random inputs of many sizes. *Check: clean.*
- **Extensions:**
  - Quicksort from `partition`, tested against `std::sort`.
  - Rewrite every function to take `std::span<int>` (chapter 10) instead of `std::vector<int>&`, and explain what that gains.
- **Done when:** every function matches its reference implementation on random tests, no function returns a reference or pointer into its input that could dangle, and the README explains each parameter-type choice.
