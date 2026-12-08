# Exceptions and Exception Safety

## What to expect from this chapter

Chapter 17's `std::expected` makes errors values that each caller passes up
explicitly. **Exceptions** are the other approach: `throw` an error object at
the point of failure, and the runtime unwinds the stack (running every
destructor on the way, chapter 12) until it reaches a `catch` that handles that
type. No intermediate function needs to mention the error at all.

That's powerful and dangerous in the same breath. It means errors can't be
ignored by accident and constructors can fail properly, but also that any call
might leave the current function without warning, so every function must be
written so that an early exit leaves things in a valid state. That property is
**exception safety**, and RAII is what makes it achievable. This chapter covers
the mechanics, the standard exception types, the safety guarantees, `noexcept`,
and how to choose between exceptions and `std::expected`.

## Throwing and catching

```cpp
#include <format>
#include <print>
#include <stdexcept>
#include <string>
#include <vector>
class ConfigError : public std::runtime_error {
public:
    ConfigError(const std::string& file, int line, const std::string& what)
        : std::runtime_error{std::format("{}:{}: {}", file, line, what)}, file_{file}, line_{line} {}
    const std::string& file() const { return file_; }
    int line() const { return line_; }
private:
    std::string file_;
    int line_;
};
int parse_level(const std::string& s)
{
    int n = std::stoi(s);
    if (n < 0 || n > 9) throw std::out_of_range{"level must be 0-9"};
    return n;
}
void load(const std::string& file)
{
    try {
        parse_level("12");
    } catch (const std::out_of_range& e) {
        throw ConfigError{file, 3, e.what()};
    }
}
int main()
{
    for (std::string s : {"5", "x", "12"}) {
        try {
            std::println("level {}", parse_level(s));
        } catch (const std::invalid_argument& e) {
            std::println("'{}': not a number ({})", s, e.what());
        } catch (const std::exception& e) {
            std::println("'{}': {}", s, e.what());
        }
    }
    try { load("app.conf"); } catch (const ConfigError& e) { std::println("{} (line {})", e.what(), e.line()); }
    std::vector<int> v;
    try { (void)v.at(3); } catch (const std::out_of_range& e) { std::println("{}", e.what()); }
}
```

```
level 5
'x': not a number (stoi)
'12': level must be 0-9
app.conf:3: level must be 0-9 (line 3)
vector::_M_range_check: __n (which is 3) >= this->size() (which is 0)
```

- **`throw expression;`** creates an exception object and starts unwinding. Any
  copyable type can be thrown, but by convention you throw a type derived from
  `std::exception`.
- **`try { ... } catch (const Type& e) { ... }`** runs the block, and if an
  exception of a matching type escapes it, runs the handler. Handlers are tried
  in order, and a handler for a base class catches derived classes too, so list
  the most specific first. GCC warns if you get it backwards:

```
warning: exception of type 'std::out_of_range' will be caught by earlier handler [-Wexceptions]
```

- **Catch by `const&`.** Catching by value copies the exception and **slices**
  it, cutting a derived exception down to the base type.
- **`e.what()`** returns the message.
- **`throw;`** alone, inside a handler, rethrows the current exception unchanged.
- **`catch (...)`** catches anything, for when you must clean up and rethrow or
  stop at a boundary.

`load` shows **translation**: it catches a low-level `std::out_of_range` and
throws a `ConfigError` that adds the file and line. It's the exception
version of chapter 17's `transform_error`.

### When nothing catches it

An exception that escapes `main` calls `std::terminate`, which aborts:

```
terminate called after throwing an instance of 'std::runtime_error'
  what():  unhandled
Aborted
```

Destructors may not run (whether the stack unwinds before `terminate` is
implementation-defined). So a program that throws should have a `try`/`catch`
in `main` that reports the error and returns a failure status.

## The standard exception types

```
std::exception
 ├── std::logic_error            bugs: preconditions violated
 │    ├── std::invalid_argument
 │    ├── std::out_of_range       (at(), stoi out of range)
 │    └── std::length_error
 ├── std::runtime_error           conditions outside the program's control
 │    ├── std::range_error, std::overflow_error
 │    └── std::system_error       (OS errors, with a std::error_code)
 ├── std::bad_alloc               out of memory (new, containers)
 ├── std::bad_optional_access, std::bad_expected_access, std::bad_variant_access
 └── std::format_error, ...
```

Derive your own from `std::runtime_error` (or `std::logic_error`), passing the
message to its constructor, and add members for structured details, as
`ConfigError` does with `file` and `line`. A program can then catch your type
for special handling, or `std::exception` for a generic message.

:::good Throw exceptions derived from `std::exception`, by value; catch by `const&`.
```cpp-avoid
throw "file not found";            // a const char*: no type to catch, no what()
throw new MyError{...};            // a pointer: who deletes it?
catch (std::exception e) { ... }   // copies and slices
```
```cpp-prefer
throw FileError{path, "not found"};
catch (const FileError& e) { ... }
catch (const std::exception& e) { ... }
```
A typed exception can be caught specifically and carries structured data. Core
Guidelines E.14 ("Use purpose-designed user-defined types as exceptions") and
E.15 ("Throw by value, catch exceptions from a hierarchy by reference").
:::

## Exception safety

Any function call might throw (allocating memory can throw `std::bad_alloc`,
for a start). So the question for every function that modifies state is: if an
exception passes through here, what state is left behind? There are three
levels of guarantee:

| Guarantee | Promise |
|---|---|
| **No-throw** | the function never throws (`noexcept`): destructors, moves, `swap` |
| **Strong** | if it throws, nothing changed: commit or roll back |
| **Basic** | if it throws, no leaks and every object is still valid (but may have changed) |

Every function should give at least the basic guarantee, and RAII is how:
if every resource is owned by an object, unwinding releases everything, and
nothing leaks.

The **strong** guarantee usually comes from the "do the work on a copy, then
commit with a no-throw swap" pattern:

```cpp-frag
void Inventory::apply(const std::vector<Change>& changes)
{
    auto updated = items_;               // copy: may throw, but nothing changed yet
    for (const auto& c : changes) {
        updated.apply(c);                // may throw: only the copy is affected
    }
    items_.swap(updated);                // no-throw commit
}
```

If anything throws before the `swap`, `items_` is untouched and the copy is
destroyed. That's the same all-or-nothing idea as the Zig book's `errdefer`
transaction, achieved by structure instead of by undo code. `std::vector`'s
`push_back` gives the strong guarantee, which is why it needs `noexcept` moves
(chapter 13).

## `noexcept`

`noexcept` on a function declares that it won't throw. If an exception tries to
leave a `noexcept` function anyway, the program terminates immediately:

```cpp-frag
void f() noexcept { throw std::runtime_error{"oops"}; }
// warning: 'throw' will always call 'terminate' [-Wterminate]
```

Mark these `noexcept`: destructors (implicitly), move constructors and move
assignments, `swap` functions, and simple functions that genuinely can't fail.
It lets containers choose faster paths and tells readers "no failure here".
Don't add it to functions that allocate or call things that might throw.

## Exceptions in constructors

A constructor has no return value, so it can't return an `expected`.
Throwing is how a constructor refuses to create an invalid object (chapter
11), and it's safe: if a constructor throws, the members that were already
constructed are destroyed, and the object never exists. That's the main reason
classes with invariants use exceptions even in codebases that prefer
`std::expected` elsewhere, sometimes alongside a `static` factory function
returning `std::expected` for callers that want to handle the failure locally.

## Cost

GCC and Clang implement exceptions with tables: code that doesn't throw runs at
full speed with no checks (the "zero-cost" model), and throwing is slow,
typically microseconds, because the runtime searches the tables while
unwinding. That makes exceptions right for errors that are rare and handled
far away, and wrong for control flow and for failures that happen often (a
parser rejecting most of its input, a lookup that usually misses).

Some domains disable exceptions altogether (`-fno-exceptions`): many game
engines, embedded systems, the Google and LLVM codebases. There,
`std::expected` and error codes carry everything, and the standard library
calls `std::abort` where it would have thrown.

:::good Use exceptions for rare, long-range failures; `std::expected` for local, expected ones.
```cpp-avoid
for (auto& line : lines) {
    try { values.push_back(std::stoi(line)); }   // half the lines are headers: slow, noisy
    catch (...) {}
}
```
```cpp-prefer
for (auto& line : lines) {
    if (auto v = parse_int(line)) values.push_back(*v);   // std::expected: cheap, explicit
}
```
An exception should mean "this operation can't continue": a missing file,
exhausted memory, a broken connection. If the caller will usually handle the
failure on the next line, it's a value, not an exception. Core Guidelines E.3
("Use exceptions for error handling only") and E.27 for codebases without them.
:::

:::std
Professional C++ codebases decide their policy deliberately: either exceptions
for errors that can't be handled locally (most application code, following the
Core Guidelines' E section), or no exceptions at all (`-fno-exceptions`, much
systems and game code) with `std::expected` throughout. Either way: RAII for
every resource so the basic guarantee is automatic, strong guarantees via
copy-and-swap where it matters, `noexcept` on destructors, moves and swaps, and a
top-level handler in `main`.
:::

## Summary

- `throw` an object derived from `std::exception`; `try`/`catch (const T&)`
  handles it; most-derived handlers first; `throw;` rethrows.
- Unwinding runs every destructor between the `throw` and the `catch`; an
  uncaught exception calls `std::terminate`.
- Guarantees: no-throw, strong (all or nothing, via copy-and-swap), basic (no
  leaks, valid state; automatic with RAII).
- `noexcept` declares a function won't throw; violating it terminates. Put it on
  destructors, moves and swaps.
- Constructors throw to refuse invalid objects.
- Exceptions cost nothing until thrown, and a lot when thrown: use them for rare,
  long-range failures and `std::expected` for local ones.

## Exercises & Projects

### Drills

- Throw from a function three calls deep with a `Tracer` (chapter 12) in each, and catch in `main`.
- Order a base-class handler before a derived one and read the warning.
- Catch by value and print a derived exception's `what()` through a base copy.
- Let an exception escape `main`, and check the exit status with `echo $?`.
- Throw inside a `noexcept` function.
- Call `std::stoi` on `"abc"` and on `"99999999999"` and catch each exception type.

### Exercises

1. A `FileError` derived from `std::runtime_error` with a `path()` member, thrown by chapter 12's `File` class, caught in `main` with a message that names the file.
2. A function that reads three numbers from strings and returns their sum, with tests that each kind of bad input throws the right exception type.
3. Give the `Stack` class from chapter 11's exercises a `push_many(std::span<const int>)` with the strong guarantee, where a value outside some allowed range (say negative) throws `std::invalid_argument`. Test that pushing `{1, 2, -3, 4}` throws and leaves the stack exactly as it was. (Making the element type's own copy throw needs a class template, chapter 19.)
4. Write a top-level `main` wrapper: `int main() { try { return run(); } catch (const std::exception& e) { std::println(stderr, "error: {}", e.what()); return 1; } }`, and use it in one of your projects.
5. Benchmark: parse a million numbers, 10% of them invalid, with exceptions (`std::stoi`) and with `std::from_chars`. Record the times.

### ⭐ Project: ledger, transfers with the strong guarantee

- **Time:** 1–2 sessions.
- **Roadmap:** the transaction idea from the Zig book's `txn` project, done the C++ way: exception safety by structure.
- **Teaches:** custom exception types, throwing from constructors, the strong guarantee with copy-and-swap, `noexcept`, fault injection in tests.
- **MVP:**
  - `class Account` (validating constructor; `withdraw`/`deposit` throwing `InsufficientFunds` and `AccountFrozen`, both derived from a `LedgerError : std::runtime_error` with an account id).
  - `class Bank` with `transfer(from, to, amount)` and `apply_batch(transfers)`, both with the **strong** guarantee: on any exception, every balance is unchanged.
  - A fault-injection hook called before each deposit, which tests make throw, to prove the guarantee at every step. Store it as a `std::function<void()>` member (from `<functional>`: a variable that holds any callable, chapter 23) and set it from a test with a lambda: `bank.before_deposit = [&] { if (++n == k) throw std::runtime_error{"injected"}; };`, testing `if (before_deposit) before_deposit();` before calling it.
  - The total of all balances never changes.
- **Build it step by step:**
  1. Create the project with `play new cpp ledger` with tests. *Check: `play test ledger` runs.*
  2. Write the exception hierarchy and `Account`. *Check: tests that each error is thrown with the right account id in the message, and caught as `LedgerError` and as `std::exception`.*
  3. Write `transfer` naively (withdraw, then deposit) and write a test where the deposit throws. *Check: the test fails: money vanished. Keep the failing test.*
  4. Fix `transfer` with copy-and-swap on the two accounts (or validate everything before changing anything). *Check: the test from step 3 passes.*
  5. Write `apply_batch` with copy-and-swap on the whole account table. *Check: a batch failing at its third transfer leaves every account as before.*
  6. Add the fault-injection hook and a test that, for every k from 0 to the number of deposits in a batch, makes the k-th throw and checks the bank is unchanged. *Check: passes for every k.*
  7. Mark `swap` and the move operations `noexcept` and add a `static_assert(std::is_nothrow_move_constructible_v<Bank>)`. *Check: it compiles.*
- **Extensions:**
  - A `std::expected`-based version of the same API, and a README comparison of the two.
  - Measure the cost of copy-and-swap for a bank of 1 000 000 accounts, and design a cheaper strong guarantee (an undo log).
- **Done when:** the fault-injection test passes at every step, the total is checked after every operation, and the README explains which guarantee each member function gives.
