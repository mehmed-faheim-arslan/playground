# Control Flow

## What to expect from this chapter

C++ keeps all of C's control flow, `if`, `while`, `do`/`while`, `for`,
`switch`, `break`, `continue` and `goto`, and adds three things you'll use
constantly: the **range-based `for`** loop, **initializers** inside `if` and
`switch`, and attributes that tell the compiler what you mean, like
`[[fallthrough]]`. The chapter is short on new syntax and long on the
warnings that make C's old traps visible.

## Range-based `for`

```cpp
#include <print>
#include <vector>

int main()
{
    std::vector<int> v{3, 8, 1, 9};

    for (int x : v) std::print("{} ", x);
    std::println();

    for (auto& x : v) x *= 2; // a reference: changes the elements

    for (std::size_t i = 0; const auto& x : v) std::print("{}:{} ", i++, x);
    std::println();
}
```

```
3 8 1 9
0:6 1:16 2:2 3:18
```

`for (int x : v)` runs the body once per element, with `x` a **copy** of each
element. That's the loop you'll write most: it works on arrays, every standard
container, strings and ranges, it can't run off the end, and there's no index
to get wrong.

To change the elements, loop by **reference**: `for (auto& x : v)` (references
are chapter 8; for now, `&` means "the element itself, not a copy"). To avoid
copying large elements you only read, loop by `const auto&`, which is the
usual form for strings and structs.

The third loop shows an **init-statement** in a range-for (C++20): `std::size_t
i = 0;` is declared before the colon and lives only in the loop. That's how you
get an index alongside each element without declaring the counter outside.

:::good Loop over the elements; use `const auto&` for anything bigger than a number.
```cpp-avoid
for (int i = 0; i < names.size(); i++) {      // sign-compare warning, index bugs
    std::string name = names[i];              // a copy per iteration
    std::println("{}", name);
}
```
```cpp-prefer
for (const auto& name : names) {
    std::println("{}", name);
}
```
The range-for can't be off by one, can't compare a signed index with an
unsigned size, and with `const auto&` doesn't copy each string. Core Guidelines
ES.71: "Prefer a range-for-statement to a for-statement when there is a choice."
:::

## `if` and `switch` with initializers

A variable that's only needed for one test can be declared in the `if`:

```cpp-frag
if (auto it = ages.find("ada"); it != ages.end()) {
    std::println("found {}", it->second);
}
// it doesn't exist here
```

Here `ages` is a `std::map<std::string, int>` (chapter 22). Its `find`
returns an iterator (chapter 24), a pointer-like position that equals
`ages.end()` when the key is absent, and `it->second` is the value. The part
before the `;` runs first, and the name is in scope in the condition
and in both branches, then gone. In C you'd declare `it` before the `if` and
leave it around for the rest of the function. The same works for `switch`:
`switch (auto c = next(); c) { ... }`.

C++17 also has `if constexpr`, which chooses a branch at compile time; it
belongs with templates in chapter 21.

## `switch`

C++'s `switch` is C's, fall-through and all. Two warnings make it safe to use.

**Fall-through.** Forgetting `break` is the classic `switch` bug, and
`-Wimplicit-fallthrough` (included in `-Wextra`) catches it:

```cpp-frag
switch (n) {
case 1:
    std::println("one");
case 2:   // warning: this statement may fall through [-Wimplicit-fallthrough=]
    std::println("two");
    break;
}
```

When falling through is what you want, say so with the `[[fallthrough]];`
attribute on its own line just before the next `case`, and the warning goes
away. Now every fall-through in your code is either a bug the compiler points
at, or marked as intended.

**Missing cases.** For a `switch` over an `enum class` (chapter 16), `-Wswitch`
(in `-Wall`) warns when a value isn't handled and there's no `default`:

```cpp-frag
enum class Light { red, amber, green };
switch (light) {
case Light::red: return "red";
case Light::amber: return "amber";
}   // warning: enumeration value 'green' not handled in switch [-Wswitch]
```

That's the same benefit as Zig's exhaustive switches, as a warning instead of an
error. Keep it working by **not** writing `default:` in switches over enums,
so a new enumerator produces a warning everywhere it needs handling. With
`-Werror`, it's an error.

:::good Leave out `default` in switches over enums.
```cpp-avoid
switch (token.kind) {
case Kind::number: return parse_number();
case Kind::name: return parse_name();
default: return nullptr;   // silently swallows every kind added later
}
```
```cpp-prefer
switch (token.kind) {
case Kind::number: return parse_number();
case Kind::name: return parse_name();
case Kind::comma:
case Kind::end: return nullptr;
}
std::unreachable();   // C++23: every enumerator returned above
```
Without `default`, adding an enumerator makes the compiler list every switch
that needs updating. `std::unreachable()` (from `<utility>`) after the switch
tells the compiler control can't reach there; reaching it anyway is undefined
behavior, so only use it when every case really returns.
:::

## Loops

`while`, `do`/`while` and the three-part `for` are exactly C's:

```cpp-frag
int i = 0;
do {
    ++i;
} while (i < 3);

for (int j = 10; j > 0; j -= 3) { ... }
```

The counting-down trap with unsigned types from the Zig book applies, and in
C++ it doesn't panic, it wraps:

:::watch
```cpp-frag
for (std::size_t i = v.size() - 1; i >= 0; --i)   // i >= 0 is always true
```
`std::size_t` is unsigned, so `i >= 0` is always true, `--i` wraps from 0 to
the maximum value, and `v[i]` reads far out of bounds. (`-Wextra` warns:
`comparison of unsigned expression in '>= 0' is always true`.) Loop with a signed index, or decrement first:
`for (std::size_t i = v.size(); i-- > 0;)`, or iterate in reverse with
`std::views::reverse` (chapter 23).
:::

### Leaving nested loops

C++ has no labeled `break`. The options, in order of preference:

1. **Put the loops in a function** and `return` from it. Usually the nested
   loop is a search, and a function named after what it finds reads best.
2. **A lambda** called immediately, when the code is too local for a named
   function (chapter 23).
3. **`goto`** to a label just after the loops. It's legal C++, and this is the
   one use the Core Guidelines tolerate (ES.76: "Avoid goto"; the exception is
   breaking out of nested loops).

## The conditional operator

`cond ? a : b` is C's, and is fine for short, simple choices:
`std::println("{}", n > 0 ? "positive" : "non-positive");`. When the branches
need statements, use `if`, or a lambda to compute a `const` value (chapter 23).

## Attributes

`[[fallthrough]]` is one of a family of **attributes**: annotations in double
brackets that tell the compiler something about your intent. The ones you'll
meet:

| Attribute | Means |
|---|---|
| `[[fallthrough]]` | the fall-through to the next case is intended |
| `[[nodiscard]]` | warn if a function's result is ignored (chapter 7) |
| `[[maybe_unused]]` | don't warn that this name is unused |
| `[[likely]]`, `[[unlikely]]` | a branch-probability hint for the optimizer |
| `[[deprecated("reason")]]` | warn on any use |

They change warnings and optimization, not meaning, and the compiler ignores
attributes it doesn't know.

:::std
Professional C++ uses range-for wherever there's no need for the index,
narrows variable scope with `if`/`switch` initializers, compiles with
`-Wimplicit-fallthrough` and `-Wswitch` (often `-Wswitch-enum`), marks
intended fall-through with `[[fallthrough]]`, and leaves `default` out of
switches over enums. Nested-loop exits are functions or lambdas.
:::

## Summary

- `for (const auto& x : container)` is the default loop; `auto&` to modify;
  C++20 allows an init-statement before the colon.
- `if (init; cond)` and `switch (init; value)` keep helper variables scoped.
- `switch` falls through as in C: `-Wimplicit-fallthrough` catches it,
  `[[fallthrough]];` marks intent. `-Wswitch` catches unhandled enumerators,
  so leave out `default` for enums; `std::unreachable()` after a complete switch.
- Unsigned countdown loops wrap; use a signed index or `i-- > 0`.
- No labeled `break`: return from a function, use a lambda, or (rarely) `goto`.
- Attributes like `[[nodiscard]]` and `[[maybe_unused]]` state intent.

## Exercises & Projects

### Drills

- Loop over a vector by value and modify `x`; print the vector. Then loop by `auto&`.
- Write a `switch` without a `break` and read the warning; then add `[[fallthrough]];`.
- Switch over an `enum class` with one enumerator missing and read the warning.
- Write the broken unsigned countdown loop, read the warning, and fix it two ways.
- Use an `if` initializer with `std::map::find`.
- Break out of two nested loops by moving them into a function.

### Exercises

Test-first.

1. `int collatz_steps(std::uint64_t n)`. Test 1, 27 (111 steps) and 97 (118 steps). Find the `n` below 10 000 with the most steps.
2. `std::optional<std::pair<int, int>> find_zero(const std::vector<std::vector<int>>& grid)` returning the row and column of the first zero (optional is chapter 17; copy the shape: `return std::pair{r, c};` and `return std::nullopt;`).
3. FizzBuzz from 1 to 100 with a `switch` on `(i % 3 == 0) + 2 * (i % 5 == 0)`. Is it clearer than `if`/`else`?
4. `bool is_prime(std::uint32_t n)` with a loop stopping at the square root, careful of overflow in `d * d <= n`. Test `4'294'967'291` (the largest 32-bit prime).
5. A `classify(char c)` with a switch using fall-through deliberately for grouped cases, and `[[fallthrough]]` where needed.

### ⭐ Project: cal++, a calendar printer

- **Time:** 1–2 sessions.
- **Roadmap:** Zig ladder's `cal` ported to C++ (the roadmap's port-first strategy: if you built it in Zig, compare the two).
- **Teaches:** nested loops, range-for, `switch` over an enum class without `default`, careful off-by-one reasoning, aligned output.
- **MVP:**
  - `cal 2026 11` prints the month with a centred header and weekday names, weeks starting on Monday.
  - `cal 2026` prints all twelve months, three across.
  - Years 1 to 9999 (proleptic Gregorian); invalid input gives a message and status 1.
- **Build it step by step:**
  1. Create the project with `play new cpp cal` with a README (spec, estimate). *Check: `play run cal` builds cleanly.*
  2. Test-first: `is_leap_year` and `days_in_month`. *Check: February in 1900, 2000 and 2024, and April, pass.*
  3. `int weekday(int y, int m, int d)` (0 = Monday) with Sakamoto's method. *Check: 1 January 2000 is a Saturday (5); 29 November 2026 is a Sunday (6).*
  4. Declare `enum class Month { january = 1, ..., december };` and `std::string_view month_name(Month)` as a switch with no `default`. *Check: remove one case and read the `-Wswitch` warning, then restore it.*
  5. Print one month into an `std::array<std::string, 8>` of lines (header, weekdays, up to six weeks) instead of printing directly. *Check: November 2026 matches `cal -m 11 2026` character for character.*
  6. Print a year by printing line `k` of three months side by side for each `k`. *Check: `cal 2026` matches the system's year view.*
  7. Validate arguments with `std::stoi` and range checks. *Check: `cal 2026 13; echo $?` prints a message and 1.*
- **Extensions:**
  - Highlight today in reverse video when stdout is a terminal (`isatty(1)` from `<unistd.h>`).
  - Use `std::chrono::year_month_day` from `<chrono>` instead of your own date code, and compare.
- **Done when:** output matches the system `cal` for every month you test, the month-name switch has no `default`, and the README compares this version with your Zig `cal` if you built it.
