# Containers: `ArrayList` and `HashMap`

## What to expect from this chapter

With allocators in hand, you can have the two data structures that most
programs are built from: a **growable array** and a **hash map**. C has
neither; every C project writes its own, or pulls in a library. Zig's standard
library has both, plus a priority queue, a double-ended queue, ordered maps and
a few more specialized containers.

They follow the allocator rules from chapter 21, and one rule of their own that
catches everyone at least once: growing a container can move its contents, so
pointers into it become invalid. This chapter covers the containers, the
allocator conventions they use, that rule, and how to own the strings you put
in a map.

## `ArrayList`

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    const gpa = init.gpa;

    var list: std.ArrayList(u32) = .empty;
    defer list.deinit(gpa);

    try list.append(gpa, 3);
    try list.append(gpa, 1);
    try list.appendSlice(gpa, &.{ 4, 1, 5 });

    std.debug.print("{any} (len {d})\n", .{ list.items, list.items.len });

    const last = list.pop(); // ?u32: null if empty
    std.debug.print("popped {?d}, now {any}\n", .{ last, list.items });
}
```

```
{ 3, 1, 4, 1, 5 } (len 5)
popped 5, now { 3, 1, 4, 1 }
```

`std.ArrayList(u32)` is a function call that returns a type (chapter 24 explains
how): a growable list of `u32`. It's C++'s `std::vector` or Rust's `Vec`.

- `.empty` (a decl literal) is an empty list. It allocates nothing yet.
- Every method that might allocate takes the allocator: `append(gpa, x)`.
  The list doesn't store one. That's the standard library's convention for
  containers: the allocator is passed where it's used, so you can see at each
  call that memory may be allocated.
- `list.items` is a plain slice of the current elements. Read, write, sort,
  loop over it with all the slice tools from chapter 12.
- `deinit(gpa)` frees the memory, with the same allocator. Write it on the line
  after the declaration.

### The methods you'll use

| Method | Does |
|---|---|
| `append(gpa, x)`, `appendSlice(gpa, xs)` | add to the end |
| `insert(gpa, i, x)` | insert at index `i`, shifting the rest |
| `pop()` | remove and return the last (`?T`) |
| `orderedRemove(i)` | remove index `i`, keeping order (shifts: O(n)) |
| `swapRemove(i)` | remove index `i` by moving the last element into it (O(1)) |
| `clearRetainingCapacity()` | empty it, keep the memory |
| `ensureTotalCapacity(gpa, n)` | make room for `n` elements up front |
| `appendAssumeCapacity(x)` | append without allocating (after `ensure...`) |
| `toOwnedSlice(gpa)` | hand the elements to the caller as a `[]T` they own |
| `print(gpa, fmt, args)` | (for `ArrayList(u8)`) format onto the end |

`ArrayList(u8)` is Zig's string builder:

```zig
const std = @import("std");

fn describe(gpa: std.mem.Allocator, names: []const []const u8) ![]u8 {
    var out: std.ArrayList(u8) = .empty;
    errdefer out.deinit(gpa);

    for (names, 0..) |name, i| {
        if (i > 0) try out.appendSlice(gpa, ", ");
        try out.print(gpa, "{d}:{s}", .{ i + 1, name });
    }
    return out.toOwnedSlice(gpa);
}

test "describe" {
    const s = try describe(std.testing.allocator, &.{ "ada", "grace" });
    defer std.testing.allocator.free(s);
    try std.testing.expectEqualStrings("1:ada, 2:grace", s);
}
```

`toOwnedSlice` returns exactly the elements as a slice the caller frees, and
leaves the list empty, so `deinit` afterwards would be harmless. The `errdefer`
covers the failure paths (chapter 17's rule: the list's memory leaves the
function on success).

### Capacity

An `ArrayList` keeps spare room (`capacity`) beyond `items.len`, and grows it
by a factor when it runs out, so a long run of `append`s is fast on average.
When you know the final size, reserve it first:

```zig-frag
try list.ensureTotalCapacity(gpa, input.len);
for (input) |x| list.appendAssumeCapacity(transform(x));   // can't fail now
```

One allocation instead of many, and the loop body can't fail.

When the maximum size is fixed and small, an `ArrayList` can work without an
allocator at all, on a buffer you provide:

```zig-frag
var storage: [16]u32 = undefined;
var list: std.ArrayList(u32) = .initBuffer(&storage);
try list.appendBounded(7);   // error.OutOfMemory when the buffer is full
```

## Growing moves things

This is the rule from the introduction, and it's the most important thing in
the chapter:

:::watch
When an `ArrayList` grows, it may allocate a new, larger block, copy the
elements across, and free the old block. **Any pointer or slice into
`list.items` from before the growth now points to freed memory.**

```zig-frag
var list: std.ArrayList(Point) = .empty;
try list.append(gpa, .{ .x = 1, .y = 1 });
const first = &list.items[0];        // pointer into the list
try list.append(gpa, .{ .x = 2, .y = 2 });   // may move everything
first.x = 10;                        // use after free (if it moved)
```

C++ calls this iterator invalidation, and it's just as dangerous in C with
`realloc`. In safe builds, `init.gpa` usually catches the write as a "write
after free". The fixes: store **indexes** instead of pointers (an index stays
valid when the list moves), reserve the capacity before taking pointers, or
take the pointer again after the last append.
:::

A related trap: passing `list.items` to a function and then changing `list` in
the same expression. Printing `list.items` and `list.pop()` as two arguments of
one `print` call shows the popped slot as `2863311530` (that's `0xaaaaaaaa`, the pattern Debug
builds write into undefined memory), because the slice was
taken first and the memory it covers was then marked undefined. Do one thing
per statement when a container is changing.

:::good Refer to elements by index when the container can grow.
```zig-avoid
const Node = struct { parent: ?*Node, ... };
var nodes: std.ArrayList(Node) = .empty;   // appending moves every Node
```
```zig-prefer
const Node = struct { parent: ?u32, ... };   // index into nodes.items
var nodes: std.ArrayList(Node) = .empty;
```
Indexes survive reallocation, are smaller than pointers (a `u32` instead of 8
bytes), and serialize trivially. This "array of structs with index links"
design is how the Zig compiler itself stores its syntax trees.
:::

## Hash maps

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    const gpa = init.gpa;

    var ages: std.StringHashMapUnmanaged(u32) = .empty;
    defer ages.deinit(gpa);

    try ages.put(gpa, "ada", 36);
    try ages.put(gpa, "grace", 85);
    try ages.put(gpa, "ada", 37); // replaces the old value

    std.debug.print("ada {?d}, bob {?d}, {d} entries\n", .{ ages.get("ada"), ages.get("bob"), ages.count() });

    if (ages.fetchRemove("grace")) |entry| {
        std.debug.print("removed {s} ({d})\n", .{ entry.key, entry.value });
    }
}
```

```
ada 37, bob null, 2 entries
removed grace (85)
```

Choose the map type by the key:

| Type | Keys |
|---|---|
| `std.AutoHashMapUnmanaged(K, V)` | integers, enums, pointers, simple structs (hashed by value) |
| `std.StringHashMapUnmanaged(V)` | `[]const u8`, hashed and compared by **contents** |
| `std.HashMapUnmanaged(K, V, Context, load)` | anything, with your own hash and equality |
| `std.array_hash_map.Auto(K, V)`, `.String(V)` | as above, but **remembers insertion order** |

C programmers often reach for `AutoHashMap` with string keys, but a slice is
a pointer and a length, and hashing those would make two equal strings at
different addresses different keys. So the compiler rejects slices as `Auto`
keys (`std.hash.autoHash does not allow slices here ([]const u8)`) and points
you to `StringHashMap`, which hashes and compares the text.

The "unmanaged" versions take the allocator in each call, like `ArrayList`.
Each also has a "managed" twin without the suffix (`std.AutoHashMap(K, V)`)
that stores the allocator: `.init(gpa)`, then `put(k, v)` and `deinit()`
without it. Both are fine; the unmanaged style matches `ArrayList` and is what
new standard-library code uses, so this book uses it.

### The methods

| Method | Does |
|---|---|
| `put(gpa, k, v)` | insert or replace |
| `get(k)` | `?V`: the value, or `null` |
| `getPtr(k)` | `?*V`: a pointer, to update in place |
| `contains(k)` | `bool` |
| `remove(k)` | `bool`: whether it was there |
| `fetchRemove(k)` | `?KV`: the removed entry |
| `getOrPut(gpa, k)` | find or insert, in one lookup |
| `count()` | number of entries |
| `iterator()`, `keyIterator()`, `valueIterator()` | loop over entries (order unspecified) |

### `getOrPut`

The most common map operation is "update the value for this key, creating it
if it's new", for counting, grouping or caching. Doing it with `get` then `put`
hashes the key twice. `getOrPut` does it once:

```zig
const std = @import("std");

pub fn main(init: std.process.Init) !void {
    const gpa = init.gpa;
    var counts: std.StringHashMapUnmanaged(u32) = .empty;
    defer counts.deinit(gpa);

    var words = std.mem.tokenizeScalar(u8, "the cat saw the other cat", ' ');
    while (words.next()) |word| {
        const entry = try counts.getOrPut(gpa, word);
        if (!entry.found_existing) entry.value_ptr.* = 0;
        entry.value_ptr.* += 1;
    }

    std.debug.print("the={?d} cat={?d} saw={?d}\n", .{ counts.get("the"), counts.get("cat"), counts.get("saw") });
}
```

```
the=2 cat=2 saw=1
```

`getOrPut` returns a pointer to the value slot (and to the key), plus whether
the key was already there. If it's new, the value is undefined, so initialize
it.

The same invalidation rule applies to hash maps: `value_ptr` is valid only
until the next insertion, which might grow the table.

### Who owns the keys?

A `StringHashMap` stores the key *slice*, not a copy of the text. In the word
counter above, the keys point into the string literal, which lives forever, so
that's fine. But if the words came from a buffer that's reused for each line
of a file, every key would end up pointing at the last line's text.

:::good Copy string keys into memory the map's owner controls.
```zig-avoid
while (try nextLine(&buf)) |line| {
    try seen.put(gpa, line, {});    // key points into buf, which is overwritten
}
```
```zig-prefer
while (try nextLine(&buf)) |line| {
    const entry = try seen.getOrPut(gpa, line);
    if (!entry.found_existing) entry.key_ptr.* = try arena.dupe(u8, line);
}
```
Copy the key only when it's new (`getOrPut` tells you), and copy it into an
arena whose lifetime matches the map's, so there's one `deinit` for all the
keys. If you copy with `gpa` instead, you must free every key before
`deinit`ing the map.
:::

### Iteration order

A hash map's iteration order is unspecified and changes as it grows. When you
need a predictable order, either sort the entries (copy them into an
`ArrayList` first) or use an **array hash map**, which keeps entries in
insertion order and lets you iterate with `keys()` and `values()` as slices:

```zig-frag
var settings: std.array_hash_map.String([]const u8) = .empty;
defer settings.deinit(gpa);
try settings.put(gpa, "name", "zig");
try settings.put(gpa, "version", "0.17.1");
for (settings.keys(), settings.values()) |k, v| std.debug.print("{s}={s}\n", .{ k, v });
```

Array hash maps iterate faster and keep order; ordinary hash maps remove
faster. Use the array version when you'll iterate more than you'll remove.

## Sorting

`std.mem.sort` sorts a slice in place. It takes a context and a "less than"
function:

```zig
const std = @import("std");

const Score = struct { name: []const u8, points: u32 };

fn byPointsDescending(_: void, a: Score, b: Score) bool {
    return a.points > b.points;
}

pub fn main() void {
    var scores = [_]Score{
        .{ .name = "ada", .points = 70 },
        .{ .name = "bob", .points = 95 },
        .{ .name = "cy", .points = 82 },
    };
    std.mem.sort(Score, &scores, {}, byPointsDescending);
    for (scores) |s| std.debug.print("{s} {d}\n", .{ s.name, s.points });

    var nums = [_]i32{ 5, -2, 9, 0 };
    std.mem.sort(i32, &nums, {}, std.sort.asc(i32));
    std.debug.print("{any}\n", .{nums});
}
```

```
bob 95
cy 82
ada 70
{ -2, 0, 5, 9 }
```

The context (here `{}`, the empty value of type `void`) is passed to every
comparison, for comparisons that need extra data, like a lookup table.
`std.sort.asc(T)` and `desc(T)` give ready-made comparisons for numbers.
`std.mem.sort` is stable (equal elements keep their order); `std.mem.sortUnstable`
is a little faster when you don't care.

## Other containers

| Container | What it is |
|---|---|
| `std.PriorityQueue(T, Context, compare)` | a binary heap: `push`, `pop` the smallest |
| `std.Deque(T)` | a ring buffer: push and pop at both ends |
| `std.MultiArrayList(T)` | a list of structs stored as one array per field (good for cache-friendly loops over one field) |
| `std.SinglyLinkedList`, `std.DoublyLinkedList` | intrusive linked lists (chapter 11) |
| `std.bit_set.Dynamic` | a growable bit set |
| `std.BufMap`, `std.BufSet` | string map and set that copy their keys |

The priority queue's comparison returns a `std.math.Order`:

```zig-frag
fn lessThan(_: void, a: u32, b: u32) std.math.Order {
    return std.math.order(a, b);
}
var queue: std.PriorityQueue(u32, void, lessThan) = .empty;
defer queue.deinit(gpa);
try queue.push(gpa, 5);
while (queue.pop()) |x| { ... }   // smallest first
```

:::std
Zig code uses the unmanaged containers with the allocator passed at each
call, `deinit` deferred on the line after creation, and `toOwnedSlice` to hand
results to callers. Long-lived references into containers are indexes, not
pointers. String keys are owned explicitly, usually by an arena. When the
maximum size is small and known, a fixed array or `initBuffer` replaces the
heap.
:::

## Summary

- `std.ArrayList(T)`: `.empty`, `append(gpa, x)`, `items` (a slice), `pop`,
  `deinit(gpa)`, `toOwnedSlice(gpa)`; `ArrayList(u8)` is a string builder with
  `print`.
- Reserve with `ensureTotalCapacity`; `initBuffer` for a fixed buffer.
- Growing a container invalidates pointers and slices into it: keep indexes.
- `std.StringHashMapUnmanaged(V)` for string keys, `AutoHashMapUnmanaged(K, V)`
  for others; `get`, `put`, `getOrPut`, `fetchRemove`, iteration.
- The map stores key slices, not copies: own your keys, usually in an arena.
- `std.array_hash_map.String`/`Auto` keep insertion order.
- `std.mem.sort(T, slice, context, lessThan)` sorts in place, stably.
- `PriorityQueue`, `Deque` and `MultiArrayList` cover the other common needs.

## Exercises & Projects

### Drills

- Append 100 numbers to an `ArrayList` and print its `capacity` after each append. How does it grow?
- Take a pointer to the first element, append until the list grows, then write through the pointer. Read the report.
- Use `AutoHashMapUnmanaged` with `[]const u8` keys and read the error.
- Count letters in a string with `getOrPut`.
- Sort a slice of structs by two keys (points descending, then name ascending).
- Print an `array_hash_map.String` and a `StringHashMapUnmanaged` with the same insertions and compare the orders.

### Exercises

Test-first, with `std.testing.allocator`.

1. `unique(gpa, xs: []const i32) ![]i32`, keeping the first occurrence of each value, in order. Use a hash map as a set (`void` values).
2. `groupByLength(gpa, words: []const []const u8)`, returning a map from length to an `ArrayList` of words. Free everything correctly (that's the exercise).
3. A two-sum solver: given numbers and a target, return the indexes of two that add up to it, in one pass with a map.
4. An LRU cache of 3 entries with a hash map and a `Deque` or a linked list, with `get` and `put` that evicts the least recently used entry.
5. Dijkstra's shortest paths on a small graph stored as `ArrayList`s of edges, with a `PriorityQueue`. Test it on a graph whose distances you've worked out by hand.

### ⭐ Project: wordfreq, the classic word counter

- **Time:** 2 sessions.
- **Roadmap:** the roadmap's word-frequency project (a coding-challenge classic), ported from C, where you had to write the hash table yourself.
- **Teaches:** `StringHashMapUnmanaged` with `getOrPut`, key ownership with an arena, sorting entries, `ArrayList` for results, measuring a real workload.
- **MVP:**
  - `wordfreq FILE` prints the 20 most frequent words with their counts, most frequent first, ties broken alphabetically.
  - Words are runs of letters and apostrophes, compared case-insensitively.
  - Until chapter 26, read the file with `@embedFile("book.txt")`, which takes a path relative to the source file, so put the book in `src/` next to `main.zig` (a public-domain book from Project Gutenberg is ideal), then switch to reading the file named on the command line.
  - Options: `-n N` for the number of words, and `--min-length L` to skip short words.
- **Build it step by step:**
  1. Create the project with `play new zig wordfreq`, download a book into it, and write a README with the spec and your time estimate. *Check: `@embedFile` compiles with your book.*
  2. Write `WordIterator` with `next() ?[]const u8`, returning slices of the text. *Check: tests for punctuation, apostrophes (`don't` is one word) and an empty text.*
  3. Lower-case each word into a fixed buffer, then count with `getOrPut`. Duplicate new keys into an arena. *Check: a test with a small text and known counts; `std.testing.allocator` reports no leaks.*
  4. Copy the entries into an `ArrayList(struct { word: []const u8, count: u32 })` and sort them by count descending, then word ascending. *Check: a test with ties.*
  5. Print the top N, aligned. *Check: the output for your book looks plausible ("the" near the top), and matches the shell pipeline `tr -cs "A-Za-z'" '\n' < book.txt | tr A-Z a-z | sort | uniq -c | sort -rn | head -20` closely (explain any differences).*
  6. Add the options, parsing arguments with `std.fmt.parseInt`. *Check: `-n 5 --min-length 6` gives five long words.*
  7. Time it on the whole book in ReleaseFast with `time`, and compare it with the shell pipeline and your C version. *Check: the timings are in the README.*
- **Extensions:**
  - Use `ensureTotalCapacity` on the map with an estimate and measure the difference.
  - Count bigrams (pairs of consecutive words) as well.
  - Read from stdin when no file is given (after chapter 25).
- **Done when:** the counts agree with the shell pipeline, there are no leaks, the README has the timing comparison, and it explains who owns each key.
