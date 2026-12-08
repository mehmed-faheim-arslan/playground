# Strings and Formatting

## What to expect from this chapter

C strings are arrays of `char` ending in a zero byte, and every operation on
them (`strlen`, `strcpy`, `strcat`) is a chance to overflow a buffer or forget
the terminator. C++ replaces them with two types. **`std::string`** owns its
characters, grows as needed, knows its length and frees itself.
**`std::string_view`** is a non-owning view of characters someone else owns,
the C++ equivalent of Zig's `[]const u8`. Between them, and `std::format` for
building text, you'll rarely touch a `char*` again except at the boundary with
C.

## `std::string`

```cpp
#include <print>
#include <string>

int main()
{
    std::string s = "Hello";
    s += ", World";
    s.append("!");

    std::println("{} ({} chars)", s, s.size());
    std::println("World is at {}", s.find("World"));
    std::println("{}", s.substr(7, 5));
    std::println("{} {}", s.starts_with("Hell"), s.contains("lo, W"));
    std::println("{}", s == "Hello, World!");
}
```

```
Hello, World! (13 chars)
World is at 7
World
true true
true
```

- `+=`, `+` and `append` concatenate, growing the string as needed. No buffer
  sizes, no overflow.
- `size()` is the length, stored, not computed by scanning.
- `find` returns a position, or `std::string::npos` (the largest `size_t`) if
  not found. Always compare with `npos`, not `-1`.
- `substr(pos, count)` returns a **new** string (a copy).
- `starts_with`, `ends_with` (C++20) and `contains` (C++23) do what they say.
- `==`, `<` and friends compare contents, like `strcmp` but readable.

Characters are `char`, and `s[i]` indexes without bounds checking (like C);
`s.at(i)` checks and throws an exception (chapter 18) if `i` is out of range.

A `std::string` manages its own memory: it allocates when it grows and frees in
its destructor (chapter 12). Short strings (up to 15 characters with GCC's
library) are stored inside the `std::string` object itself, with no
allocation at all; that's the **small string optimization**.

### Getting a C string

C functions want `const char*`. `s.c_str()` gives a pointer to the characters,
null-terminated, valid until `s` is modified or destroyed:

```cpp-frag
std::FILE* f = std::fopen(path.c_str(), "r");
```

## `std::string_view`

A `std::string_view` is a pointer and a length referring to characters owned
by something else: a `std::string`, a string literal, a buffer. Copying one is
cheap (two words), and making a view of part of a string doesn't copy
anything:

```cpp-frag
std::string s = "Hello, World!";
std::string_view v = s;
v.remove_prefix(7);   // v is now "World!", still pointing into s
```

That makes `std::string_view` the standard parameter type for "a function
that reads text":

```cpp-frag
std::size_t count_words(std::string_view text);

count_words("a literal");     // no std::string built
count_words(some_string);     // no copy
count_words(line.substr(4));  // works too (though substr copies; v.substr doesn't)
```

It accepts literals, `std::string`s and other views without copying.
`std::string_view::substr` returns a view, so slicing a view costs nothing.

:::good Take `std::string_view` for read-only text parameters.
```cpp-avoid
bool is_keyword(const std::string& word);    // a literal argument builds a std::string
bool is_keyword(const char* word);           // no length; can't take a substring
```
```cpp-prefer
bool is_keyword(std::string_view word);
```
A `string_view` parameter accepts every kind of string without allocation and
carries its length. Pass it by value; it's two words. Core Guidelines SL.str.2:
"Use `std::string_view` ... to refer to character sequences."
:::

:::watch
A view doesn't keep anything alive (chapter 8). Two rules prevent almost every
`string_view` bug: never return a view of a local or a temporary, and never
store a view in a struct or container unless you can prove the owner outlives
it. When in doubt, store a `std::string`. And a `string_view` isn't
necessarily null-terminated, so you can't pass `v.data()` to a C function
expecting a C string; make a `std::string(v)` first.
:::

## Formatting with `std::format`

`std::format` returns a formatted `std::string`, with the same syntax as
`std::println`:

```cpp
#include <format>
#include <print>

int main()
{
    std::string line = std::format("{:>8}|{:<6}|{:^7}|{:08.3f}|{:+d}", "right", "left", "mid", 3.14159, 42);
    std::println("{}", line);
    std::println("{:?}", "tab\there"); // debug format: quotes and escapes
}
```

```
   right|left  |  mid  |0003.142|+42
"tab\there"
```

The format specification after the colon is `[fill][align][sign][#][0][width][.precision][type]`:

| Spec | Meaning |
|---|---|
| `<`, `>`, `^` | left, right, centre alignment |
| `*^10` | fill with `*`, centred, width 10 |
| `+` | always show the sign |
| `#` | alternate form: `0x` for hex, `0b` for binary |
| `08` | pad numbers with zeros to width 8 |
| `.3` | precision: digits after the point, or maximum string length |
| `d`, `x`, `X`, `b`, `o` | integer bases |
| `f`, `e`, `g` | fixed, scientific, general floats |
| `?` | debug: strings quoted and escaped (C++23) |
| `{0}`, `{1}` | argument by position |

Your own types can be formatted by specializing `std::formatter` (chapter 15).

## Numbers to text and back

| Conversion | Function | On error |
|---|---|---|
| text → int, fast, no exceptions | `std::from_chars` | returns an error code |
| text → int, convenient | `std::stoi`, `std::stol`, `std::stod` | throws |
| number → text | `std::format("{}", x)`, `std::to_string(x)` | |
| number → text into a buffer, no allocation | `std::to_chars` | returns an error code |

`std::from_chars` is the one to know: it doesn't allocate, doesn't throw,
doesn't depend on the locale, and tells you exactly how much it consumed:

```cpp
#include <charconv>
#include <print>
#include <string_view>

int main()
{
    std::string_view text = "1234xyz";
    int n{};
    auto [end, ec] = std::from_chars(text.data(), text.data() + text.size(), n);
    std::println("{} (read {} chars, ok: {})", n, end - text.data(), ec == std::errc{});
}
```

```
1234 (read 4 chars, ok: true)
```

It stops at the first character that isn't part of the number and points `end`
at it, so you can check whether the whole string was a number
(`end == text.data() + text.size()`). `ec` is `std::errc::invalid_argument` if
there was no number at all and `std::errc::result_out_of_range` if it didn't fit.
That's the C++ version of chapter 5's careful parsing, with the work done.

`std::to_string(3.5)` gives `"3.500000"` (always six decimals); prefer
`std::format("{}", 3.5)`, which gives `"3.5"`.

## Splitting and searching

`std::views::split` (chapter 23 covers ranges) splits a view on a delimiter,
keeping empty fields:

```cpp-frag
for (auto part : std::views::split(std::string_view{"a,b,,c"}, ',')) {
    std::print("[{}]", std::string_view{part});
}
// [a][b][][c]
```

For whitespace-separated words, or anything more complex, a small loop with
`find_first_of` and `find_first_not_of` is often clearest:

```cpp-frag
std::vector<std::string_view> words(std::string_view text)
{
    std::vector<std::string_view> out;
    std::size_t pos = text.find_first_not_of(' ');
    while (pos != std::string_view::npos) {
        std::size_t end = text.find(' ', pos);
        out.push_back(text.substr(pos, end - pos));
        pos = text.find_first_not_of(' ', end);
    }
    return out;
}
```

The returned views point into `text`, so they're valid as long as the text is.

## Reading lines

```cpp-frag
std::string line;
while (std::getline(std::cin, line)) {
    // line holds one line, without the '\n'
}
```

`std::getline` (in `<string>`, with `std::cin` from `<iostream>`) reads a line
of any length into a `std::string`, growing it as needed; the loop ends at end
of input. There's no `gets`-style overflow possible. Chapter 26 covers streams.

## Characters and Unicode

The `<cctype>` functions (`std::isdigit`, `std::toupper`, ...) are C's, with
C's trap: passing a negative `char` (any non-ASCII byte, where `char` is
signed) is undefined behavior. Cast first: `std::toupper(static_cast<unsigned
char>(c))`.

A `std::string` holds bytes. `"héllo"` is 6 bytes, because `é` is two bytes in
UTF-8, and `size()` counts bytes. As with Zig, most text processing works on
UTF-8 bytes as-is; for code points you need to decode UTF-8 yourself or use a
library (ICU, utfcpp). C++20 added `char8_t` and `u8"..."` literals for UTF-8,
but the standard library's support for them is thin, and most code keeps UTF-8
in plain `std::string`.

:::std
Professional C++ uses `std::string` for owned text, `std::string_view` for
read-only parameters, `std::format`/`std::println` for building and printing,
`std::from_chars`/`std::to_chars` for fast conversion, and `c_str()` only at C
boundaries. Text is UTF-8 in `std::string`. Core Guidelines SL.str.1 ("Use
`std::string` to own character sequences") and SL.str.2.
:::

## Summary

- `std::string` owns and grows; `size()`, `find` (compare with `npos`),
  `substr` (copies), `starts_with`, `contains`, `==`.
- `std::string_view` views characters owned elsewhere; take it by value for
  read-only parameters; never let it outlive the owner; it may not be
  null-terminated.
- `std::format` builds strings with checked format specs; `{:?}` for debugging.
- `std::from_chars` parses numbers without allocation or exceptions, reporting
  how much it read.
- `std::getline` reads lines safely; `<cctype>` needs `unsigned char`; strings
  hold UTF-8 bytes.

## Exercises & Projects

### Drills

- Concatenate strings with `+` and print `size()` and `capacity()` as the string grows past 15 characters.
- Search for a missing substring and compare the result with `npos` and with `-1`.
- Make a `string_view` of a temporary `std::string` and print it under ASan.
- Format 3.14159 with `{}`, `{:.2f}`, `{:10.3f}`, `{:<10}|` and `{:e}`.
- Parse `"42abc"`, `"abc"` and `"99999999999"` into an `int` with `std::from_chars` and print `ec` and the consumed length.
- Read lines from stdin with `std::getline` and print each with its length.

### Exercises

Test-first.

1. `bool is_palindrome(std::string_view s)` ignoring case and non-letters (careful with `<cctype>`).
2. `std::vector<std::string_view> split(std::string_view s, char sep)` keeping empty fields, tested against `std::views::split`.
3. `std::string replace_all(std::string_view s, std::string_view from, std::string_view to)`. What should `from == ""` do?
4. `std::optional<int> parse_int(std::string_view s)` with `std::from_chars` that rejects trailing characters and leading `+` (optional is chapter 17: `#include <optional>`, `return value;` on success, `return std::nullopt;` on failure, and test with `r.has_value()` and `*r`).
5. `std::string title_case(std::string_view s)`.

### ⭐ Project: fmtpara, a paragraph formatter

- **Time:** 1–2 sessions.
- **Roadmap:** text tools (the roadmap's `fmt`/`fold` family); the string skills every later parser uses.
- **Teaches:** `std::getline`, `std::string_view` splitting without copies, building output with `std::format`, careful width arithmetic.
- **MVP:**
  - Reads text from stdin; paragraphs are separated by blank lines.
  - Re-flows each paragraph to a width (default 72, `-w N` to change), one blank line between paragraphs.
  - `-j` justifies lines by spreading extra spaces between words (the last line of a paragraph stays ragged).
  - Words longer than the width go on their own line, unbroken.
- **Build it step by step:**
  1. Create the project with `play new cpp fmtpara` with a test target and README. *Check: `play test fmtpara` runs.*
  2. Write `std::vector<std::string_view> words(std::string_view text)`. *Check: tests for multiple spaces, tabs, leading and trailing whitespace, and empty input.*
  3. Write `std::vector<std::string> wrap(const std::vector<std::string_view>& words, std::size_t width)`, greedy. *Check: no line exceeds the width unless it's a single long word; test exact fits.*
  4. Write `std::string justify(const std::vector<std::string_view>& line, std::size_t width)`, distributing spaces with the extra ones on the left. *Check: every justified line is exactly `width` long, and a one-word line is left as is.*
  5. Read stdin with `std::getline`, collect paragraphs, and print. *Check: on `fmtpara -w 40 < some.txt`, `awk 'length > 40'` prints nothing (except single long words), and the words are unchanged: `tr -s ' \n' '\n' < some.txt` and the same on your output are identical. (Don't diff against GNU `fmt`: it aims for lines a little shorter than the width and balances them, so its output differs from a greedy wrap.)*
  6. Parse `-w` with `std::from_chars`, rejecting zero and non-numbers. *Check: `fmtpara -w 0` prints a message and exits with status 1.*
- **Extensions:**
  - Preserve indentation of the first line of each paragraph.
  - Count width in UTF-8 code points instead of bytes, so accented text wraps correctly.
- **Done when:** the plain mode keeps every word in order and fills lines greedily on several texts, justified lines are exact, the tests are clean under the sanitizers, and no word is ever copied before output.
