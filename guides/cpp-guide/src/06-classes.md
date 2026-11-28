# Classes: Structs That Protect Themselves

You've written this C a hundred times:

```c
struct stack { int *data; size_t len, cap; };
void stack_init(struct stack *s);
void stack_push(struct stack *s, int x);
int  stack_pop(struct stack *s);
```

A struct, plus a family of functions that take a pointer to it as the first
argument, plus a gentlemen's agreement that nobody touches `len` directly.
A C++ class is *that pattern*, with the compiler enforcing the agreement.

## Member functions

```cpp
#include <print>
#include <vector>

struct Counter {
    int value = 0;               // default member initializer

    void increment() { ++value; }          // member function
    int get() const { return value; }      // const: promises not to modify
};

int main()
{
    Counter c;          // value is 0
    c.increment();
    c.increment();
    std::println("{}", c.get());
}
```

`c.increment()` is, under the hood, `Counter::increment(&c)`. The hidden
pointer is called **`this`**: inside a member function, `value` means
`this->value`. There is nothing more to it.

The `const` after `get()` is important: it means "this function doesn't
modify the object", so you can call it on a `const Counter`. Mark every
member function that doesn't modify state `const`. If you forget, you'll find
out when you pass your object by `const &` and can't call anything.

## Access control: `private` and `public`

```cpp
#include <print>
#include <stdexcept>
#include <vector>

class Stack {
public:
    void push(int x) { data_.push_back(x); }
    int pop()
    {
        if (data_.empty()) throw std::out_of_range("pop on empty stack");
        int x = data_.back();
        data_.pop_back();
        return x;
    }
    bool empty() const { return data_.empty(); }
    std::size_t size() const { return data_.size(); }

private:
    std::vector<int> data_;     // nobody outside can touch this
};

int main()
{
    Stack s;
    s.push(1); s.push(2);
    std::println("{} {}", s.pop(), s.size());
    // s.data_.clear();   // ERROR: 'data_' is private
}
```

`class` and `struct` are *the same thing* in C++ except for the default:
`struct` members are public by default, `class` members private. Convention:
`struct` for plain bundles of data with no rules, `class` when there's an
**invariant** to protect. (The trailing underscore on `data_` is a common
naming convention for private members; pick one style and stick to it.)

## Invariants: the actual point

An **invariant** is something that's always true about a valid object:
"`len <= cap`", "the fraction is in lowest terms", "the denominator is never
zero". In C, anyone can break your invariant by poking a field. With private
members, *only your member functions can*, so you only have to check them.

That's the whole philosophy of classes in one sentence: **make invalid states
impossible to reach from outside.**

## Constructors

A constructor is a member function with the class's name and no return type.
It runs when the object is created, and its job is to establish the invariant:

```cpp
#include <numeric>
#include <print>
#include <stdexcept>

class Fraction {
public:
    Fraction(long num, long den) : num_{num}, den_{den}   // member init list
    {
        if (den_ == 0) throw std::invalid_argument("zero denominator");
        normalize();
    }
    explicit Fraction(long whole) : Fraction(whole, 1) {} // delegating ctor

    long num() const { return num_; }
    long den() const { return den_; }

private:
    void normalize()
    {
        if (den_ < 0) { num_ = -num_; den_ = -den_; }
        long g = std::gcd(num_, den_);
        if (g != 0) { num_ /= g; den_ /= g; }
    }
    long num_, den_;
};

int main()
{
    Fraction f{6, -8};
    std::println("{}/{}", f.num(), f.den());   // -3/4
}
```

The part after the colon, `: num_{num}, den_{den}`, is the **member
initializer list**. Members are initialized there, before the body runs. Use
it always; assigning in the body works but initializes twice.

:::watch
Members are initialized in the order they're **declared in the class**, not
the order you write them in the init list. If `den_` were declared before
`num_` and its initializer used `num_`, you'd read garbage. `-Wall` warns
(`-Wreorder`). Keep the two orders the same.
:::

**`explicit`** on a one-argument constructor stops sneaky implicit
conversions. Without it, a function taking `Fraction` would silently accept
`5`. Make single-argument constructors `explicit` unless you specifically want
the conversion.

## Static members and free functions

`static` members belong to the class, not to any object, like a global
with a namespace:

```cpp-frag
class Id {
public:
    static int next() { return counter_++; }
private:
    static inline int counter_ = 0;
};
```

And not everything needs to be a member. If a function can be written using
only the public interface, make it a free function in the same namespace.
Fewer members touching private data = fewer places invariants can break.

## Header and source split

For real projects, the class definition goes in `fraction.hpp` and member
function bodies in `fraction.cpp`:

```cpp-frag
// fraction.hpp
#pragma once
class Fraction {
public:
    Fraction(long num, long den);
    long num() const;
private:
    long num_, den_;
};

// fraction.cpp
#include "fraction.hpp"
Fraction::Fraction(long num, long den) : num_{num}, den_{den} { /* ... */ }
long Fraction::num() const { return num_; }
```

`#pragma once` is the universally supported replacement for include guards.
Functions defined *inside* the class body are implicitly `inline` and may live
in the header.

:::std
Core Guidelines **C.2**: use `class` when there is an invariant, `struct` when
the members vary independently. **C.41**: a constructor should create a fully
initialized object. **C.46**: make single-argument constructors `explicit`.
Naming is a house style (chapter 22 compares the standard library, Google and
LLVM conventions); the rule is to be consistent.
:::

## Exercises & Projects

### Drills

- Remove `const` from `Counter::get()`, then call it on a `const Counter c2;`. Read the error.
- Make a `class` with no `public:` and try to call anything. Then switch to `struct`.
- Write the reordered-initializer bug on purpose and find the `-Wreorder` warning.
- Write a function `void show(Fraction f)` and call `show(5)` with and without `explicit` on the one-arg constructor.
- Print `sizeof(Counter)` and `sizeof(Stack)`. Methods take no space. Why?

### Exercises

1. Write `class BankAccount` with deposit/withdraw/balance. Invariant: balance never negative; withdraw fails (returns `false`) instead of going negative. Keep a `std::vector` of transactions and a `history()` printer.
2. Write `class Temperature` storing Kelvin internally with named constructors `static Temperature from_celsius(double)` and `from_fahrenheit(double)`. Reject below absolute zero.
3. Write `class Matrix` (rows × cols, `std::vector<double>` storage, row-major) with `at(r, c)`, `rows()`, `cols()`, `transpose()`, and `multiply(const Matrix&)` that throws on dimension mismatch.
4. Split exercise 3 into `matrix.hpp`/`matrix.cpp`/`main.cpp` and build with one g++ command, then with a Makefile.
5. Write `class Grid` for Conway's Game of Life with `step()` and `print()`; the edges wrap (torus). Run a glider for 20 generations.

### ⭐ Project: Rational, a number type with an invariant

- **Time:** 2 sessions now; operators are added in chapter 10.
- **Roadmap:** Stage 1 "design from a spec" practice; the same object later gets operators (ch. 10) and becomes a template (ch. 11).
- **Teaches:** invariants, constructors, `explicit`, `const` correctness, header/source split.
- **MVP:**
  - `class Rational` with `long long` numerator/denominator; always in lowest terms with a positive denominator; zero denominator throws `std::invalid_argument`.
  - Member functions `add`, `sub`, `mul`, `div` returning new `Rational`s (no mutation), `to_double()`, `to_string()` (e.g. `"-3/4"`, `"2"`).
  - Parse from `"3/4"`, `"-7"`, `" 10 / -4 "` via a `static Rational parse(std::string_view)`.
- **Extensions:**
  - Overflow-safe multiplication: reduce cross terms with `gcd` before multiplying; detect overflow with `__builtin_mul_overflow` and throw.
  - `to_mixed()` → `"-1 1/4"`; `from_double(0.75, max_den)` via continued fractions.
- **Done when:**
  - A `test.cpp` with 25+ `assert`s passes (`#include <cassert>`), covering signs, zero, normalization, parse errors.
  - No public data members; every non-mutating member is `const`.
  - README explains the invariant in one sentence and how each constructor enforces it.
