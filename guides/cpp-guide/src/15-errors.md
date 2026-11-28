# Errors: Exceptions, `optional`, and `expected`

C gives you one error-handling tool: return a special value (`-1`, `NULL`)
and maybe set `errno`. It's simple, explicit, and nobody checks it.

C++ gives you three tools. Knowing which to use when is most of the skill.

## Exceptions

```cpp
#include <print>
#include <stdexcept>
#include <string>
#include <vector>

double average(const std::vector<double> &v)
{
    if (v.empty()) throw std::invalid_argument("average of empty vector");
    double s = 0;
    for (double x : v) s += x;
    return s / static_cast<double>(v.size());
}

int main()
{
    try {
        std::println("{}", average({1, 2, 3}));
        std::println("{}", average({}));          // throws
        std::println("never printed");
    } catch (const std::invalid_argument &e) {
        std::println(stderr, "bad input: {}", e.what());
    } catch (const std::exception &e) {           // catch-all for std errors
        std::println(stderr, "error: {}", e.what());
    }
}
```

`throw` unwinds the stack: every function between the `throw` and the
matching `catch` exits immediately, **running destructors on the way** (that's
why RAII and exceptions are a pair). Catch by `const &`, most specific type
first.

The standard hierarchy: `std::exception` → `std::logic_error` (bugs:
`invalid_argument`, `out_of_range`) and `std::runtime_error` (the world was
uncooperative: `system_error`, `filesystem_error`). Derive your own from
`std::runtime_error` and you get `what()` for free.

**Use exceptions for:** errors that are rare and that the immediate caller
usually *can't* handle: out of memory, corrupted file deep in a parser,
constructor failure (constructors have no return value, so exceptions are the
*only* way they can fail).

:::watch
Exceptions are invisible in signatures: `int parse(std::string_view)` may or
may not throw and nothing tells you. Mark functions that never throw
`noexcept` (moves, destructors, swaps, simple getters). It documents intent
and lets `std::vector` use moves on reallocation. Some codebases (games,
embedded, Google historically) compile with `-fno-exceptions` and use the
tools below exclusively.
:::

## Exception safety, in one paragraph

When something throws halfway through an operation, what state is your
object in? The three guarantees: **basic** (no leaks, object still valid but
contents unspecified), **strong** (either it fully succeeded or nothing
changed; copy-and-swap from chapter 8 gives you this), **nothrow**. Aim for
basic everywhere (RAII gives it to you almost free) and strong where it's
cheap.

## `std::optional`: "maybe there's a value"

For "no result" that isn't really an error (lookup failed, line is empty,
parse found nothing), use `std::optional<T>`:

```cpp
#include <optional>
#include <print>
#include <string_view>

std::optional<int> parse_digit(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    return std::nullopt;                  // "nothing"
}

int main()
{
    for (char c : std::string_view{"7x"}) {
        if (auto d = parse_digit(c))      // converts to bool
            std::println("{} is digit {}", c, *d);
        else
            std::println("{} is not a digit", c);
    }
    std::println("{}", parse_digit('q').value_or(-1));
}
```

It's a `T` plus a `bool`, on the stack, no allocation. It replaces "return -1
and hope -1 isn't a valid answer" and "return a pointer that might be NULL".
C++23 adds chaining: `.and_then(f)`, `.transform(f)`, `.or_else(f)`.

## `std::expected`: "a value, or a reason why not"

`optional` says *that* it failed. `std::expected<T, E>` (C++23) says *why*:

```cpp
#include <charconv>
#include <expected>
#include <print>
#include <string>
#include <string_view>

enum class ParseError { Empty, NotANumber, OutOfRange };

std::string_view to_string(ParseError e)
{
    switch (e) {
    case ParseError::Empty:      return "empty input";
    case ParseError::NotANumber: return "not a number";
    case ParseError::OutOfRange: return "out of range";
    }
    return "?";
}

std::expected<int, ParseError> parse_port(std::string_view s)
{
    if (s.empty()) return std::unexpected(ParseError::Empty);
    int v = 0;
    auto [p, ec] = std::from_chars(s.data(), s.data() + s.size(), v);
    if (ec != std::errc{} || p != s.data() + s.size())
        return std::unexpected(ParseError::NotANumber);
    if (v < 1 || v > 65535) return std::unexpected(ParseError::OutOfRange);
    return v;
}

int main()
{
    for (std::string_view s : {"8080", "", "http", "70000"}) {
        auto r = parse_port(s);
        if (r) std::println("'{}' -> port {}", s, *r);
        else   std::println("'{}' -> error: {}", s, to_string(r.error()));
    }
}
```

This is the same idea as Rust's `Result<T, E>` and Zig's error unions: the
error is part of the return type, so the caller can't forget it exists. The
`enum class` (a scoped, strongly typed enum: `ParseError::Empty`, with no
implicit conversion to int) is the natural error type.

## Which one?

| Situation | Tool |
|---|---|
| "not found" / "no value" is a normal outcome | `std::optional<T>` |
| caller should handle failure, needs to know why (parsing, validation, I/O in a loop) | `std::expected<T, E>` |
| rare, can't be handled locally, or a constructor failed | exception |
| a bug (violated precondition) | `assert`: crash loudly in debug builds |

## Assertions: for bugs, not errors

`assert(index < size)` from `<cassert>` documents an assumption and aborts
if it's false (in builds without `-DNDEBUG`). Errors are things the world does
to you: bad input, a missing file. Bugs are things *you* did. Don't handle
bugs; find them.

:::std
Policies differ by company, and you must follow the codebase's: the Core
Guidelines recommend exceptions for errors (**E.2**), while Google's style
guide and much embedded and game code ban them (`-fno-exceptions`) and use
error codes or `expected`-style types. Whatever the policy, **E.15** applies:
throw by value, catch by reference.
:::

## Exercises & Projects

### Drills

- Throw from a function three calls deep with a `Noisy` object (chapter 7) in each frame. Watch the destructors during unwinding.
- Throw an `int` and catch it with `catch (const std::exception &)`. What happens? Add `catch (...)`.
- Mark a function `noexcept` and throw from it. What happens?
- Write `std::optional<std::size_t> find_index(std::span<const int>, int)`.
- Chain `parse_port(s).transform([](int p){ return p + 1; })` and print the result or error.

### Exercises

1. Write a `Config` loader for `key = value` lines: return `std::expected<Config, ConfigError>` where the error carries the line number and a message. Duplicate keys and malformed lines are errors.
2. Convert your `Rational::parse` (chapter 6) to return `std::expected`. Keep the constructor throwing. Explain the split in a comment.
3. Write a function using `std::optional` chaining: parse a string → if valid, look it up in a map → if found, transform it. No `if`s.
4. Write a custom exception `class FileError : public std::runtime_error` carrying the path and `errno`, and use it in your RAII `File` class.
5. Write the same small parser three ways (exceptions / optional / expected) and compare call-site readability in a README table.

### ⭐ Project: JSON parser (roadmap #10, C++ edition)

- **Time:** 1–2 weeks.
- **Roadmap:** #10 JSON parser (§12 Pre-Stage 3) and codingchallenges "Build Your Own JSON Parser". After yours works, read nlohmann/json or simdjson's API and compare designs.
- **Teaches:** recursive descent, `std::variant` value trees (preview of chapter 16), `std::expected` error reporting with positions.
- **MVP:**
  - `using Value = std::variant<std::nullptr_t, bool, double, std::string, Array, Object>` where `Array` and `Object` are structs wrapping `std::vector<Value>` / `std::map<std::string, Value>` (the wrapper structs are how you make a recursive variant).
  - `std::expected<Value, ParseError> parse(std::string_view)`. Errors carry line, column and a message: `3:14: expected ',' or '}'`.
  - Full string escapes including `\uXXXX` → UTF-8 (and surrogate pairs).
  - A pretty-printer `dump(const Value&, int indent)`.
- **Extensions:**
  - Run the JSONTestSuite (github.com/nst/JSONTestSuite) `y_`/`n_` files and report your pass rate.
  - A query mini-language: `jq`-style `.users[0].name`.
  - Max nesting depth limit (defends against stack exhaustion, a real security issue).
  - Benchmark against `python -m json.tool` on a 100 MB file.
- **Done when:**
  - Passes all of codingchallenges' step tests and ≥95% of JSONTestSuite `y_`/`n_` cases.
  - `parse(dump(v)) == v` round-trip property tested on random generated values.
  - README: grammar, error format, benchmark.
