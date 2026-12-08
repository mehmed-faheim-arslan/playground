# Classes

## What to expect from this chapter

In C, a struct is a bag of fields, and the rules about which field values make
sense live in comments and in every function that touches the struct. A C++
**class** keeps the data and its rules together: the data is private, the
functions that may change it are members, and **constructors** guarantee that
every object starts in a valid state. That guarantee, an **invariant** that
holds from construction until destruction, is what classes are for.

This chapter covers `struct` and `class`, member functions, constructors and
member initializer lists, access control, `const` member functions, `static`
members, and the rules for designing a class. Destructors are next chapter's
subject.

## `struct`: data with defaults

A C++ `struct` can do everything a C struct can, plus default member values:

```cpp-frag
struct Config {
    std::string name = "app";
    int port = 8080;
    bool verbose = false;
};

Config a;                         // all defaults
Config b{.port = 9000};           // designated initializer (C++20): name and verbose default
```

Designated initializers work as in C99, with one restriction: the fields must
be named in declaration order. A struct like this, all public data with no
constructors, is an **aggregate**, and that's the right design for plain data
with no rules to enforce: options, coordinates, results.

## `class`: data with rules

Here's a fraction that's always in lowest terms, with a positive denominator,
and never has a zero denominator:

```cpp
#include <print>
#include <stdexcept>

class Fraction {
public:
    Fraction(long num, long den) : num_{num}, den_{den}
    {
        if (den_ == 0) throw std::invalid_argument{"zero denominator"};
        normalize();
    }

    explicit Fraction(long whole) : Fraction(whole, 1) {}

    long num() const { return num_; }
    long den() const { return den_; }
    double value() const { return static_cast<double>(num_) / static_cast<double>(den_); }

    void scale(long k)
    {
        num_ *= k;
        normalize();
    }

private:
    void normalize();

    long num_;
    long den_;
};

void Fraction::normalize()
{
    long a = num_ < 0 ? -num_ : num_;
    long b = den_;
    while (b != 0) {
        long t = a % b;
        a = b;
        b = t;
    }
    if (a != 0) {
        num_ /= a;
        den_ /= a;
    }
    if (den_ < 0) {
        num_ = -num_;
        den_ = -den_;
    }
}

int main()
{
    Fraction f{6, -8};
    std::println("{}/{} = {}", f.num(), f.den(), f.value());
    f.scale(2);
    std::println("{}/{}", f.num(), f.den());
}
```

```
-3/4 = -0.75
-3/2
```

There's a lot here. Let's go through it.

### `public` and `private`

Members after `public:` are usable by anyone; members after `private:` only by
the class's own member functions. Try to reach `num_` from `main`:

```
error: 'long int Fraction::num_' is private within this context
```

That's the point. Because only `Fraction`'s members can change `num_` and
`den_`, and every one of them calls `normalize()` after changing them, *every*
`Fraction` in the program is in lowest terms with a positive denominator. No
caller can break that, by mistake or otherwise. In C, the same promise would be
a comment.

The only difference between `struct` and `class` is the default: `struct`
members are public unless you say otherwise, `class` members private. The
convention: `struct` for plain data, `class` for types with invariants. The
trailing underscore on private data (`num_`) is a common convention for
telling members from locals.

### Constructors

A **constructor** is a member function with the class's name and no return
type, called automatically when an object is created:

```cpp-frag
Fraction(long num, long den) : num_{num}, den_{den}
{
    ...
}
```

The part between `:` and `{` is the **member initializer list**: it initializes
each member directly, before the body runs. Initialize members there rather
than by assignment in the body; for some members (references, `const` members,
classes without a default constructor) it's the only way, and it's never
slower. Members are initialized in the order they're **declared** in the class,
whatever the order in the list (`-Wall` warns when the two disagree).

If the arguments are invalid, the constructor **throws an exception** (chapter
18), and no object is created. That's how a constructor refuses to create an
object that would break the invariant.

`Fraction(long whole) : Fraction(whole, 1) {}` is a **delegating constructor**:
it calls the other constructor to do the work.

### `explicit`

A constructor taking one argument also acts as an implicit conversion. Without
`explicit`, `Fraction f = 3;` would compile, and so would passing `3` to a
function expecting a `Fraction`. That's occasionally useful and usually a bug,
so mark single-argument constructors `explicit`:

```
error: could not convert '3' from 'int' to 'Fraction'
```

Now you must write `Fraction{3}`. Core Guidelines C.46: "By default, declare
single-argument constructors `explicit`."

### `const` member functions

`long num() const` promises not to modify the object. You can only call `const`
member functions on a `const` object (or through a `const&`):

```cpp-frag
const Fraction half{1, 2};
half.value();     // fine: value() is const
half.scale(2);    // error: passing 'const Fraction' as 'this' argument discards qualifiers
```

And inside a `const` member function, the compiler rejects any change to the
members (`increment of member ... in read-only object`). Mark every member
function that doesn't modify the object `const`; otherwise it can't be called on
`const` references, which is how most objects are passed (chapter 7).

### Defining members outside the class

`void Fraction::normalize() { ... }` defines a member function outside the
class body. `Fraction::` says which class it belongs to. In real code, the
class definition goes in a header and the longer member functions in a `.cpp`
file; short functions are usually defined in the class body, which makes them
implicitly `inline`.

### `this`

Inside a member function, the members are in scope by name (`num_`), and
`this` is a pointer to the object the function was called on. You rarely need
to write it, except to return the object itself (`return *this;`) or to
distinguish a member from a parameter with the same name.

## `static` members

A `static` member belongs to the class, not to any one object:

```cpp-frag
class Fraction {
public:
    static Fraction half() { return {1, 2}; }   // a named constructor
    static constexpr long max_den = 1'000'000;  // a class constant
    ...
};

auto h = Fraction::half();
```

Static member functions have no `this`; static data members are effectively
globals scoped by the class. Named constructors like `half()` are a common use:
they give a meaningful name to a particular way of building an object.

## The layout cost

A class with no virtual functions (chapter 25) is laid out exactly like a C
struct with the same data members: `sizeof(Fraction)` is 16, two `long`s.
Member functions take no space in objects; `f.value()` compiles to a call of an
ordinary function with `&f` as a hidden first argument. Access control is a
compile-time check only. That's the zero-overhead principle from the Foreword:
the guarantee costs nothing at runtime.

## Designing a class

:::good Establish the invariant in the constructor; keep data private.
```cpp-avoid
struct Range {
    int lo, hi;              // anyone can set lo > hi
};
bool contains(const Range& r, int x) { return r.lo <= x && x <= r.hi; }
```
```cpp-prefer
class Range {
public:
    Range(int lo, int hi) : lo_{lo}, hi_{hi}
    {
        if (lo_ > hi_) throw std::invalid_argument{"Range: lo > hi"};
    }
    bool contains(int x) const { return lo_ <= x && x <= hi_; }
    int lo() const { return lo_; }
    int hi() const { return hi_; }
private:
    int lo_, hi_;
};
```
If a type has a rule that relates its members, make the members private and
check the rule in the constructor and every mutating member function. If it has
no such rule, a plain `struct` is better than a class with getters and setters
for everything. Core Guidelines C.2: "Use `class` if the class has an invariant;
use `struct` if the data members can vary independently."
:::

:::good Make member functions `const` unless they modify the object.
```cpp-avoid
double value() { return double(num_) / den_; }   // can't be called on a const Fraction
```
```cpp-prefer
double value() const { return static_cast<double>(num_) / static_cast<double>(den_); }
```
Most objects are passed as `const&`, and a non-`const` member function can't
be called through one. Core Guidelines Con.2: "By default, make member
functions `const`."
:::

:::std
Professional C++ uses aggregates (`struct` with default member values) for
plain data and classes with private data and validating constructors for types
with invariants. Single-argument constructors are `explicit`, member functions
that don't modify are `const`, members are initialized in the member
initializer list or with default member initializers, and classes live in a
header/source pair named after the class. Core Guidelines C.2, C.9 ("Minimize
exposure of members"), C.41 ("A constructor should create a fully initialized
object"), C.46, C.48 ("Prefer default member initializers").
:::

## Summary

- `struct`: public by default, for plain data; default member values and
  designated initializers (`{.port = 9000}`).
- `class`: private by default, for types with invariants; the constructor
  establishes the invariant, member functions preserve it.
- Member initializer lists initialize members in declaration order;
  delegating constructors reuse each other.
- `explicit` stops one-argument constructors from being implicit conversions.
- `const` member functions don't modify the object and are the only ones
  callable on `const` objects.
- `static` members belong to the class; named constructors are a common use.
- A class without virtual functions is laid out like a C struct; access control
  costs nothing at runtime.

## Exercises & Projects

### Drills

- Access a private member from outside the class and read the error.
- Call a non-`const` member function on a `const` object.
- Remove `explicit` from a one-argument constructor and pass an `int` where the class is expected.
- Initialize members in the initializer list in a different order from their declaration, with `-Wall`.
- Print `sizeof` of a class with two `int` members and five member functions.
- Create a struct with a designated initializer that names fields out of order.

### Exercises

Test-first.

1. A `Range` class as in the good-practice block, with `overlaps(const Range&)` and `intersect(const Range&)` returning an `std::optional<Range>` (the shape from chapter 9's exercise: `return Range{lo, hi};` or `return std::nullopt;`).
2. A `Temperature` class that stores kelvin internally, with named constructors `from_celsius` and `from_fahrenheit`, accessors for each scale, and a constructor that rejects values below absolute zero.
3. A `Stack` class over a `std::vector<int>` with `push`, `pop` (throwing on empty), `top`, `size` and `empty`, where the vector is private.
4. A `Money` class holding cents as `std::int64_t` with `from_string("12.34")`, addition and formatting. Why is a class better than a raw `int64_t` here?
5. Rewrite chapter 7's `stats` summary struct and decide, field by field, whether it should become a class.

### ⭐ Project: datekit, a `Date` class

- **Time:** 2 sessions.
- **Roadmap:** the calendar logic from chapter 6's `cal++`, turned into a reusable value type; used again for log analysis in chapter 23.
- **Teaches:** invariants enforced by a constructor, private data, `const` member functions, named constructors, a header/source pair, tests at the edges.
- **MVP:**
  - `class Date` that can only hold valid dates (1 January 1 to 31 December 9999): the constructor throws `std::invalid_argument` for 30 February.
  - Members: `year()`, `month()`, `day()`, `day_of_week()`, `day_of_year()`, `is_leap_year()`, `add_days(int)` (returning a new `Date`), `days_until(const Date&)`.
  - Named constructors `Date::parse("2026-11-29")` and `Date::from_days(long)` (days since 1 January 1).
  - A `to_string()` producing ISO 8601 (`2026-11-29`).
- **Build it step by step:**
  1. Create `datekit/` with `date.hpp`, `date.cpp`, `main.cpp` and tests, as in chapters 2 and 4. *Check: `play test datekit` runs.*
  2. Write the constructor with validation, reusing chapter 6's leap-year and days-in-month logic as private static helpers. *Check: tests that 29 February 2024 is accepted, 29 February 2023 and 31 April are rejected, and year 0 is rejected.*
  3. Store the date as a day count internally (days since 1 January 1), computing year, month and day in the accessors, or store y/m/d and convert when needed. Write down your choice and the trade-off. *Check: the accessors return what the constructor received, for 10 000 random valid dates.*
  4. Write `from_days` and the conversion back, a public `long to_days() const`. *Check: `from_days(d.to_days()) == d` field by field for every day of 2024, and day 0 is 1 January 1.*
  5. Write `add_days` and `days_until`. *Check: adding 1 to 31 December 2024 gives 1 January 2025; adding -1 to 1 March 2024 gives 29 February 2024; `days_until` across a leap day is right.*
  6. Write `day_of_week` from the day count, and `parse` and `to_string` with `std::from_chars` and `std::format("{:04}-{:02}-{:02}", ...)`. *Check: 29 November 2026 is a Sunday; `parse` rejects `2026-13-01`, `2026-1-1` and `abc`.*
  7. Write a CLI: `datekit 2026-11-29 +30` prints the date 30 days later and its weekday. *Check: matches `date -d "2026-11-29 +30 days"`.*
- **Extensions:**
  - Compare with `std::chrono::year_month_day`: write `to_chrono()` and test your arithmetic against it.
  - Comparison operators (after chapter 15).
- **Done when:** no `Date` with an invalid date can be constructed, all members are tested at month, year and leap-day boundaries, every accessor is `const`, and the CLI matches `date`.
