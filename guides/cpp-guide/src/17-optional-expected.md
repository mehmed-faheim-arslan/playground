# `std::optional` and `std::expected`

## What to expect from this chapter

C signals "no value" and "failure" with conventions: return `-1`, return
`NULL`, set `errno`, fill an output parameter and return a status code. Every
convention can be ignored, and the "special" return value is a real value of
the same type, so the compiler can't tell when you've forgotten to check.

C++ has three better tools. `std::optional<T>` (C++17) holds a `T` or nothing:
Zig's `?T`. `std::expected<T, E>` (C++23) holds a `T` or an error of type `E`:
Zig's error unions, with the error carrying any data you like. And exceptions,
next chapter, for errors that should travel far. This chapter covers the first
two, which are values: cheap, explicit, and visible in every signature.

## `std::optional`

```cpp-frag
std::optional<std::size_t> find_index(const std::vector<int>& v, int target)
{
    for (std::size_t i = 0; i < v.size(); ++i) {
        if (v[i] == target) return i;
    }
    return std::nullopt;
}
```

A `std::optional<std::size_t>` holds either a `std::size_t` or nothing
(`std::nullopt`). Returning `i` wraps it automatically. The caller can't use
the result as a number without asking:

| Operation | Does |
|---|---|
| `if (opt)`, `opt.has_value()` | is there a value? |
| `*opt`, `opt->member` | the value (undefined behavior if empty) |
| `opt.value()` | the value, or throws `std::bad_optional_access` |
| `opt.value_or(fallback)` | the value, or `fallback` |
| `opt.transform(f)` | `f(value)` wrapped in an optional, or empty (C++23) |
| `opt.and_then(f)` | `f(value)` where `f` returns an optional, or empty (C++23) |
| `opt.or_else(f)` | itself if non-empty, otherwise `f()` (C++23) |
| `opt = std::nullopt;`, `opt.reset()` | make it empty |

The usual shape is an `if` with an initializer:

```cpp-frag
if (auto i = find_index(v, 8)) {
    std::println("found at {}", *i);
}
```

`*opt` on an empty optional is undefined behavior, like dereferencing null.
Under hardened mode (`-D_GLIBCXX_ASSERTIONS`, chapter 10) it's caught:

```
.../optional:1251: ... std::optional<_Tp>::operator*() ...: Assertion 'this->_M_is_engaged()' failed.
```

A `std::optional<T>` stores the `T` inside itself plus a flag, with no heap
allocation: `sizeof(std::optional<int>)` is 8.

:::good Return `std::optional` instead of a sentinel value.
```cpp-avoid
int find_index(const std::vector<int>& v, int target);   // returns -1 if not found
```
```cpp-prefer
std::optional<std::size_t> find_index(const std::vector<int>& v, int target);
```
A sentinel forces a signed type for a value that's never negative, and nothing
stops a caller from indexing with `-1`. An optional makes "not found" a
different kind of value that must be checked. Core Guidelines F.20 and the
general advice to make interfaces precisely typed (I.4).
:::

`std::optional` is for a value that may be absent. Don't use it for "a pointer
that may be null" (a `T*` already says that) or for parameters, where an
overload or a default is usually clearer.

## `std::expected`

`std::optional` says "nothing". When the caller needs to know *why*, use
`std::expected<T, E>`: a `T` on success, or an `E` describing the failure.

```cpp
#include <charconv>
#include <expected>
#include <optional>
#include <print>
#include <string>
#include <string_view>
#include <vector>
std::optional<std::size_t> find_index(const std::vector<int>& v, int target)
{
    for (std::size_t i = 0; i < v.size(); ++i) if (v[i] == target) return i;
    return std::nullopt;
}
enum class ParseError { empty, bad_digit, too_big };
std::string_view describe(ParseError e)
{
    switch (e) {
    case ParseError::empty: return "empty input";
    case ParseError::bad_digit: return "not a number";
    case ParseError::too_big: return "number too big";
    }
    return "?";
}
std::expected<int, ParseError> parse_int(std::string_view s)
{
    if (s.empty()) return std::unexpected{ParseError::empty};
    int value{};
    auto [end, ec] = std::from_chars(s.data(), s.data() + s.size(), value);
    if (ec == std::errc::result_out_of_range) return std::unexpected{ParseError::too_big};
    if (ec != std::errc{} || end != s.data() + s.size()) return std::unexpected{ParseError::bad_digit};
    return value;
}
std::expected<int, ParseError> check_port(int n)
{
    if (n < 1 || n > 65535) return std::unexpected{ParseError::too_big};
    return n;
}
std::expected<int, ParseError> parse_port(std::string_view s)
{
    auto n = parse_int(s);
    if (!n) return std::unexpected{n.error()};
    return check_port(*n);
}
int main()
{
    std::vector<int> v{4, 8, 15};
    auto a = find_index(v, 8);
    auto b = find_index(v, 99);
    std::println("{} {} {}", *a, b.has_value(), b.value_or(0));
    std::println("{}", a.transform([](std::size_t i) { return i * 10; }).value_or(0));
    for (std::string_view s : {"42", "", "4x2", "99999999999", "70000"}) {
        auto r = parse_port(s);
        if (r) std::println("'{}' -> {}", s, *r);
        else std::println("'{}' -> error: {}", s, describe(r.error()));
    }
    auto doubled = parse_int("21").transform([](int x) { return x * 2; });
    std::println("{}", *doubled);
    auto chained = parse_int("8080").and_then(check_port);
    std::println("{}", chained.value());
    try { (void)parse_int("x").value(); } catch (const std::bad_expected_access<ParseError>& e) { std::println("caught: {}", e.what()); }
    std::println("{} {}", sizeof(std::optional<int>), sizeof(std::expected<int, ParseError>));
}
```

```
1 false 0
10
'42' -> 42
'' -> error: empty input
'4x2' -> error: not a number
'99999999999' -> error: number too big
'70000' -> error: number too big
42
8080
caught: bad access to std::expected without expected value
8 8
```

### Building results

- `return value;` returns success; it converts to `std::expected<T, E>`
  automatically.
- `return std::unexpected{error};` returns failure. `std::unexpected` marks the
  value as an error, so an `expected<int, int>` can't confuse the two.

### Using results

The interface mirrors `std::optional`: `if (r)` tests for success, `*r` is the
value, `r.error()` is the error, `r.value()` throws
`std::bad_expected_access<E>` on failure, and `r.value_or(x)` substitutes.

The error type is your choice. An `enum class` is the cheapest (here
`sizeof(std::expected<int, ParseError>)` is 8) and works with exhaustive
switches. A struct can carry details: a position, a file name, a message.
`std::error_code` is the standard type for operating-system errors.

### Passing errors up

The C++ equivalent of Zig's `try` is three lines:

```cpp-frag
auto n = parse_int(s);
if (!n) return std::unexpected{n.error()};
return check_port(*n);
```

It's more typing than `try` (C++ has no operator for it), but it's explicit,
and the error passes through every layer that can't handle it. For chains of
steps, the monadic functions (C++23) remove the boilerplate:

```cpp-frag
auto port = parse_int(text).and_then(check_port);              // stops at the first error
auto doubled = parse_int(text).transform([](int x) { return x * 2; });   // maps the value
auto fixed = parse_int(text).or_else([](ParseError) { return std::expected<int, ParseError>{80}; });
```

`and_then(f)` calls `f` with the value if there is one, and `f` must itself
return an `expected` with the same error type; on failure, the error passes
through untouched. `transform` maps the value with a function that can't fail.
`transform_error` maps the error type, which is how a lower layer's errors are
translated into a higher layer's (chapter 16 of the Zig book: translate at
boundaries).

:::good Return `std::expected` for failures the caller should handle.
```cpp-avoid
bool parse_port(std::string_view s, int& out);   // which failure? out unset on error?
int parse_port(std::string_view s);              // returns -1 on error, like C
```
```cpp-prefer
std::expected<int, ParseError> parse_port(std::string_view s);
```
The signature says it can fail and how, the value and the error can't be
confused, and `[[nodiscard]]` (which `std::expected` itself doesn't impose, so add
it to your functions) makes ignoring it a warning.
:::

## Optional, expected, or exception?

| Situation | Use |
|---|---|
| Absence is a normal answer (lookup, search, "next") | `std::optional<T>` |
| A failure the immediate caller will usually handle (parsing, validation) | `std::expected<T, E>` |
| A failure far from where it can be handled, or in a constructor | an exception (chapter 18) |
| A bug (broken invariant) | `assert`, or terminate |

Error codes in `expected` are local and visible; exceptions are long-range and
invisible. Both have their place, and many codebases use both: `expected` in
parsers and low-level code, exceptions for "the configuration file is missing,
abort this whole operation". Chapter 18 discusses the trade-off.

:::std
Modern C++ APIs return `std::optional` for lookups and `std::expected` (or
`tl::expected` / `boost::outcome` before C++23) for recoverable failures, with an
`enum class` or small struct as the error type and `std::error_code` for system
errors. Functions returning them are `[[nodiscard]]`. Sentinel values and
`bool`-plus-output-parameter APIs are legacy.
:::

## Summary

- `std::optional<T>`: a `T` or `std::nullopt`; test with `if (opt)`, read with
  `*opt` (undefined if empty), `value()` (throws), `value_or`.
- `std::expected<T, E>`: a `T` or an `E`; return `value` or
  `std::unexpected{error}`; read `*r` or `r.error()`.
- Pass errors up with `if (!r) return std::unexpected{r.error()};`, or chain with
  `and_then`, `transform`, `or_else` and `transform_error`.
- Both store their contents inline, with no allocation.
- Optional for absence, expected for local recoverable failure, exceptions for
  long-range failure.

## Exercises & Projects

### Drills

- Dereference an empty optional with and without `-D_GLIBCXX_ASSERTIONS`.
- Call `.value()` on an empty optional and on a failed expected, and catch each exception.
- Print `sizeof` of `optional<char>`, `optional<int>`, `optional<std::string>` and `expected<int, std::string>`.
- Chain three `transform`s on an optional.
- Return `std::unexpected` from a function whose error type is `int`, and see why `std::unexpected` is needed.
- Use `transform_error` to turn a `ParseError` into a `std::string`.

### Exercises

Test-first, testing every error.

1. `std::optional<int> max_of(std::span<const int>)` (empty input returns `nullopt`).
2. `std::expected<std::pair<int, int>, std::string> parse_time(std::string_view)` for `HH:MM`, with a message naming the problem.
3. `std::expected<Date, DateError> Date::try_parse(std::string_view)` for chapter 11's `Date`, replacing the throwing `parse`; then make `parse` call it.
4. A configuration lookup: `std::optional<std::string_view> get(std::string_view key)` over `key=value` lines, and `get_int` returning `std::expected<int, ConfigError>` distinguishing "missing" from "not a number".
5. Rewrite chapter 5's `baseconv++` `parse` to return `std::expected<std::uint64_t, ParseError>`.

### ⭐ Project: jsonparse, a JSON parser

- **Time:** 2–3 sessions.
- **Roadmap:** #10, the JSON parser, completing chapter 16's `jsonvalue`.
- **Teaches:** a recursive-descent parser returning `std::expected`, error values that carry a position and a message, passing errors up through every level, a depth limit, round-trip testing.
- **MVP:**
  - `std::expected<Json, ParseError> parse(std::string_view text)`, where `ParseError` holds a `line`, a `column` and a `message`.
  - The full JSON grammar: `null`, `true`, `false`, numbers (with `std::from_chars` for `double`), strings with all escapes including `\uXXXX` (and surrogate pairs) encoded to UTF-8, arrays and objects, whitespace.
  - A nesting limit (say 256) reported as an error, not a stack overflow.
  - `jsonparse FILE` (or stdin) prints the document pretty-printed, or the error with its line and column and the offending line with a caret.
- **Build it step by step:**
  1. Add a `parser.hpp`/`parser.cpp` to the `jsonvalue` project. Define `ParseError` and a `Parser` class holding the text and a position. *Check: `parse("")` returns an error "unexpected end of input" at line 1, column 1.*
  2. Write `parse_value` dispatching on the next character, with `null`, `true` and `false`. *Check: those three parse; `nul` and `tru` give errors at the right column.*
  3. Write numbers with `std::from_chars`, enforcing JSON's grammar (no leading zeros, no `+`, no trailing `.`). *Check: a table of valid and invalid numbers.*
  4. Write strings with escapes, decoding `\uXXXX` and surrogate pairs into UTF-8. *Check: the JSON text `"\u00e9"` becomes the two bytes of `é` (`C3 A9`), and `"\ud83d\ude00"` (a surrogate pair) becomes the four bytes of 😀 (`F0 9F 98 80`); a lone `"\ud83d"` is an error.*
  5. Write arrays and objects, recursing through `parse_value`, with the depth counter. Every recursive call checks its result: `if (!v) return std::unexpected{v.error()};`. *Check: nested documents parse; `[1,]` and `{"a" 1}` give errors with correct positions; 1000 nested `[` give the depth error.*
  6. Write the CLI with the caret display (as in the Zig book's chapter 16). *Check: a broken file shows the right line and column.*
  7. Round-trip: for several real JSON files (package manifests, API responses), `parse(to_string(parse(text)))` equals `parse(text)`. *Check: the round trip holds; `python3 -m json.tool` accepts your output.*
- **Extensions:**
  - Run the JSONTestSuite (github.com/nst/JSONTestSuite) `y_` and `n_` files and record how many you pass.
  - Measure parsing speed on a large file against Python's `json` module.
- **Done when:** every error carries a correct line and column, the depth limit works, real-world files round-trip, and no exception is thrown anywhere in the parser.
