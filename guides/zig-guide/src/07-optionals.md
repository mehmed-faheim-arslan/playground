# Optionals: NULL, but You Have to Check

Tony Hoare called the null reference his "billion-dollar mistake". In C, any
pointer might be `NULL`, nothing in the type says which ones, and forgetting
to check is a crash, or worse.

Zig's fix: **a normal pointer can never be null.** If a value might be
absent, its type says so with a `?`, and you can't use it until you've
checked.

## `?T`

```zig
const std = @import("std");

fn findFirstSpace(s: []const u8) ?usize {
    for (s, 0..) |c, i| {
        if (c == ' ') return i;
    }
    return null;
}

test "optionals" {
    const a = findFirstSpace("hello world");
    const b = findFirstSpace("nospace");

    if (a) |i| {                                    // unwrap with a capture
        try std.testing.expectEqual(5, i);
    } else unreachable;

    try std.testing.expect(b == null);
    try std.testing.expectEqual(5, a.?);            // .? : "I'm sure" (panics if null)
    try std.testing.expectEqual(0, b orelse 0);     // orelse: default value
}
```

The four ways to open an optional:

| Syntax | Meaning |
|---|---|
| `if (opt) \|v\| { ... } else { ... }` | branch on presence, `v` is the unwrapped value |
| `while (opt) \|v\|` | loop until null (iterators!) |
| `opt orelse default` | value or a fallback; the fallback can be `return`, `break`, or `unreachable` |
| `opt.?` | assert present: panics in safe builds if null. Use when you've proven it |

`orelse return error.NotFound` is a very common line. It turns "absent"
into an error and leaves early.

## Optional pointers cost nothing

```zig
const std = @import("std");

const Node = struct {
    value: i32,
    next: ?*Node,
};

test "optional pointers are plain pointers" {
    try std.testing.expectEqual(@sizeOf(*Node), @sizeOf(?*Node));   // null = address 0

    var c = Node{ .value = 3, .next = null };
    var b = Node{ .value = 2, .next = &c };
    const a = Node{ .value = 1, .next = &b };

    var sum: i32 = 0;
    var cur: ?*const Node = &a;
    while (cur) |n| : (cur = n.next) sum += n.value;
    try std.testing.expectEqual(6, sum);
}
```

`?*Node` uses address 0 for `null`, exactly like C, so it's the same size and
speed. The difference is that `*Node` can't be null, and `?*Node` can't be
dereferenced until you've checked it. `while (cur) |n| : (cur = n.next)` is
the linked-list walk from C, but you can't forget the null test.

:::why
In C, "can this pointer be NULL?" is answered in documentation, if at all.
In Zig it's answered by the type, everywhere, always. Function signatures
become honest: `fn find(...) ?*Item` tells every caller there might be
nothing, and the compiler makes sure they handle it.
:::

## Optionals of any type

`?u32`, `?[]const u8`, `?Point` all work. For non-pointer types there's an
extra flag byte (plus padding), like a `struct { T value; bool has; }`.
Comparisons: `opt == null` works; to compare with a value, unwrap first or
compare against `@as(?T, value)` as the tests above do.

## Exercises & Projects

### Drills

- Try to add `1` to a `?u32` without unwrapping. Read the error.
- Use `.?` on a null value in Debug. Read the panic.
- Write `const x = maybe orelse return;` in a `void` function.
- Print `@sizeOf(?u8)`, `@sizeOf(?u64)`, `@sizeOf(?*u8)`, `@sizeOf(?[]const u8)`. Explain each.
- Walk a 3-node linked list of `?*Node` with `while (cur) |n| : (cur = n.next)`.

### Exercises

1. `fn indexOf(haystack: []const u8, needle: []const u8) ?usize` (naive search), tested on edge cases (empty needle, needle longer than haystack, match at end). Compare with `std.mem.indexOf`.
2. `fn parseDigit(c: u8) ?u4` and use it to build `fn parseHex(s: []const u8) ?u64`.
3. `fn maxOf(xs: []const i32) ?i32`. What should it return for an empty slice, and why is `?i32` better than returning `minInt(i32)`?
4. A singly linked list with `?*Node` head where nodes live in a fixed array pool (no allocator yet): `push`, `pop` returning `?i32`, `find` returning `?*Node`.
5. `fn lastWord(s: []const u8) ?[]const u8` returning a sub-slice.

### ⭐ Project: roman — Roman numeral converter

- **Time:** 1 session.
- **Roadmap:** Stage 1 "small finished programs" in Zig; a tight exercise in "absent vs present" design.
- **Teaches:** optionals as return types, `orelse`, slices into caller-provided buffers, exhaustive tests.
- **MVP:**
  - `fn toRoman(buf: []u8, n: u16) ?[]const u8`: null for 0 or > 3999, or when the buffer is too small.
  - `fn fromRoman(s: []const u8) ?u16`: null on invalid input. *Strict* parsing that rejects `IIII`, `VV`, `IC`, `MMMM`.
  - Round-trip test over all 1..3999: `fromRoman(toRoman(n)) == n`.
  - A CLI: number → roman, roman → number, auto-detected.
- **Extensions:** lowercase input; an overline notation (`V̄` = 5000) for larger numbers; a `--table` mode.
- **Done when:** the round-trip test and 20 invalid-input tests pass; README explains your strictness rules.
