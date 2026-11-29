# `defer` and `errdefer`

## What to expect from this chapter

Every resource a program acquires has to be released: memory freed, files
closed, locks unlocked, temporary changes undone. In C, the release code
goes at the end of the function, and every early `return` in between either
duplicates it or jumps to it with `goto cleanup`. Miss one path and you have
a leak, or a lock that's never released.

Zig's answer is two keywords. `defer` runs a statement when the current scope
ends, however it ends. `errdefer` runs one only if the scope ends by returning
an error. Together they let you write the release code right next to the
acquire code, once, and have it run on every path. You'll use them in every
chapter from here on, starting with allocators in chapter 21.

## `defer`

```zig
const std = @import("std");

pub fn main() void {
    std.debug.print("open\n", .{});
    defer std.debug.print("close\n", .{});

    std.debug.print("work\n", .{});
}
```

```
open
work
close
```

`defer` takes a statement (or a block) and schedules it to run when the
enclosing **scope** exits. The scope here is `main`'s body, so `close` prints
last, even though it was written second.

The point is the *however it ends* part. A scope can end by reaching its
closing brace, by `return`, by `break` or `continue` out of a loop body, or by
an error passed up with `try`. The deferred statement runs in every case.

### The C problem, and the Zig solution

Here's a function that acquires two resources, in C:

```c
int process(const char *in_path, const char *out_path) {
    FILE *in = fopen(in_path, "r");
    if (!in) return -1;
    FILE *out = fopen(out_path, "w");
    if (!out) { fclose(in); return -1; }
    if (copy(in, out) != 0) { fclose(out); fclose(in); return -1; }
    fclose(out);
    fclose(in);
    return 0;
}
```

Each exit has to release exactly what's been acquired so far, in the right
order. Add a third resource and every exit changes. The Zig version:

```zig-frag
fn process(io: std.Io, in_path: []const u8, out_path: []const u8) !void {
    const in = try std.Io.Dir.cwd().openFile(io, in_path, .{});
    defer in.close(io);

    const out = try std.Io.Dir.cwd().createFile(io, out_path, .{});
    defer out.close(io);

    try copy(io, in, out);
}
```

Each `defer` sits right under the line that acquired the resource. If the
second `openFile` fails, `try` returns, and only the first `defer` has been
reached, so only `in` is closed. If `copy` fails, both are closed. If
everything succeeds, both are closed. There's no path to get wrong, and adding
a third resource is two lines. (Files are chapter 26; you only need the shape
here.)

:::good Write the `defer` on the line right after the acquire.
```zig-avoid
const a = try acquire();
const b = try acquire();
doWork(a, b);
release(b);
release(a);
```
```zig-prefer
const a = try acquire();
defer release(a);
const b = try acquire();
defer release(b);
doWork(a, b);
```
When acquire and release are next to each other, you can check them by
looking at two lines, and a reviewer can spot a missing one at a glance. Code
between them can return early without leaking.
:::

## Order and scope

Several `defer`s run in **reverse** order, last declared first:

```zig
const std = @import("std");

pub fn main() void {
    defer std.debug.print("1\n", .{});
    defer std.debug.print("2\n", .{});
    {
        defer std.debug.print("inner block ends\n", .{});
    }
    std.debug.print("body\n", .{});
}
```

```
inner block ends
body
2
1
```

Reverse order is what you want: resources acquired later often depend on
earlier ones (a file inside a directory, a lock protecting a buffer), so they
must be released first. It's the same order a C function's cleanup labels end
up in, without having to arrange it.

`defer` belongs to the nearest enclosing **block**, not the function. The
inner block's `defer` ran when *that block* ended. That matters in loops: a
`defer` inside a loop body runs at the end of each iteration.

```zig
const std = @import("std");

pub fn main() void {
    for (0..3) |i| {
        std.debug.print("start {d}\n", .{i});
        defer std.debug.print("end {d}\n", .{i});
        if (i == 1) continue;
        std.debug.print("middle {d}\n", .{i});
    }
}
```

```
start 0
middle 0
end 0
start 1
end 1
start 2
middle 2
end 2
```

The `continue` in iteration 1 still ran its `defer`. So a loop that opens a
file per iteration closes each one before opening the next, which is exactly
right. (Go programmers: this is different from Go, where `defer` is
function-scoped and piles up until the function returns.)

## When the deferred expression is evaluated

The deferred statement is evaluated when it *runs*, not when it's declared:

```zig
const std = @import("std");

pub fn main() void {
    var count: u32 = 1;
    defer std.debug.print("count at exit: {d}\n", .{count});
    count = 42;
}
```

This prints `count at exit: 42`. The `defer` sees the variable's value at the
end of the scope. That's usually what you want (release the resource you
have *now*), but it means a `defer` that refers to a variable you later change
will act on the new value.

And `defer` runs *after* a `return` value has been computed:

```zig
const std = @import("std");

fn value() u32 {
    var x: u32 = 1;
    defer x = 99;
    return x;
}

pub fn main() void {
    std.debug.print("{d}\n", .{value()});
}
```

This prints `1`. `return x` computed the result first; the `defer` changed `x`
afterwards, too late to matter.

## What you can't do in a `defer`

A deferred statement can't leave the scope it's cleaning up:

```zig-err
fn f() !void {
    defer return;
}

pub fn main() void {
    f() catch {};
}
```

```
error: cannot return from defer expression
```

And it can't use `try`:

```
error: 'try' not allowed inside defer expression
```

Both rules have the same reason. A `defer` might be running *because* an error
is already on its way out; returning a second error would have to throw one
of them away. So cleanup code that can fail must decide on the spot what to do
about it:

```zig-frag
defer file.close(io);                          // close can't fail in this API
defer flushLog() catch |err| log.warn("flush failed: {t}", .{err});
```

That's why most release functions in the standard library (`close`, `free`,
`deinit`, `unlock`) return `void`: so they can be used in `defer`. If you
write a resource type, give it a release function that can't fail.

:::watch
If an operation at the end really can fail and the caller needs to know
(flushing buffered output, committing a transaction), don't put it in a
`defer`. Call it explicitly with `try` before returning, and use the `defer`
only for the part that can't fail. Chapter 25's buffered writer is the classic
case: `try writer.flush();` at the end of the function, not in a `defer`.
:::

## `errdefer`

`errdefer` is a `defer` that runs only when the scope exits by **returning an
error**:

```zig
const std = @import("std");

fn step(name: []const u8, fail: bool) !void {
    std.debug.print("acquire {s}\n", .{name});
    errdefer std.debug.print("  undo {s} (error)\n", .{name});
    defer std.debug.print("  done with {s} (always)\n", .{name});
    if (fail) return error.Failed;
}

pub fn main() void {
    step("a", false) catch {};
    step("b", true) catch {};
}
```

```
acquire a
  done with a (always)
acquire b
  done with b (always)
  undo b (error)
```

What's it for? Functions that build something and hand it to the caller. On
success, the caller now owns the result, so the function must *not* release
it. On failure, the caller gets nothing, so the function must release
everything it acquired. `errdefer` expresses exactly that:

```zig-frag
fn createBuffers(gpa: std.mem.Allocator) !Buffers {
    const input = try gpa.alloc(u8, 4096);
    errdefer gpa.free(input);        // only if a later step fails

    const output = try gpa.alloc(u8, 4096);
    errdefer gpa.free(output);

    try validate(input, output);

    return .{ .input = input, .output = output };   // success: caller owns both
}
```

If the second allocation fails, the first `errdefer` frees `input`. If
`validate` fails, both are freed. If everything succeeds, neither `errdefer`
runs, and the caller receives two buffers that it will `free` (probably with a
`defer`). This is the pattern you'll write in every `init` function that
acquires more than one thing.

:::good Use `errdefer` for anything you return; `defer` for anything you don't.
```zig-avoid
const buf = try gpa.alloc(u8, n);
defer gpa.free(buf);      // frees the buffer we're about to return!
try fill(buf);
return buf;
```
```zig-prefer
const buf = try gpa.alloc(u8, n);
errdefer gpa.free(buf);   // freed only if fill fails
try fill(buf);
return buf;               // the caller frees it
```
Ask of each resource: does it leave this function? If yes, `errdefer` (clean up
only on failure). If no, `defer` (always clean up). A `defer` on a returned
resource is a use-after-free bug: the caller gets memory that's already been
released.
:::

:::watch
Older Zig code (and some tutorials) writes `errdefer |err| ...` to capture
the error being returned. Zig 0.17.1 doesn't accept that syntax. If cleanup
needs to know the error, log it where you return it, or restructure the
function so the caller does the logging.
:::

### `errdefer` and `try` together

Notice that `errdefer` makes `try` safe to use anywhere in a function that
holds resources. In C, an early return in the middle of building something is
a leak unless you remember the cleanup. In Zig, every `try` after an
`errdefer` is automatically covered. That's why chapter 15 said `try` marks
every exit: `defer` and `errdefer` are what make all those exits safe.

## Undoing changes, not just releasing resources

Resources aren't only memory and files. Anything a function changes and must
put back on failure fits the same pattern:

```zig-frag
fn transfer(from: *Account, to: *Account, amount: u64) !void {
    try from.withdraw(amount);
    errdefer from.deposit(amount) catch unreachable;   // put it back if the rest fails
    try to.deposit(amount);
}
```

If `to.deposit` fails (say, the account is frozen), the `errdefer` puts the
money back, and the function leaves both accounts as they were. The
`catch unreachable` needs a justification: re-depositing what was just
withdrawn can't exceed any limit, so it can't fail. That's the chapter
project's shape.

:::std
Every resource acquisition in idiomatic Zig is followed on the next line by
its `defer` or `errdefer`, and reviewers check for it the way C reviewers check
every exit path. Types that hold resources have a `deinit` that returns
`void`, so it can be deferred: `var list = ...; defer list.deinit(gpa);`.
Operations that can fail at the end (flush, commit) are called explicitly with
`try`, never deferred.
:::

## Summary

- `defer stmt;` runs `stmt` when the enclosing block exits, by any path:
  falling off the end, `return`, `break`, `continue` or an error.
- Several `defer`s run in reverse order. They're block-scoped, so in a loop
  they run every iteration.
- The deferred statement sees variables as they are when it runs, after the
  return value has been computed.
- A `defer` can't `return` or use `try`; release functions should return
  `void`.
- `errdefer stmt;` runs only when the scope returns an error: use it for
  resources the function hands to its caller on success.
- Write the `defer` or `errdefer` on the line after the acquire.

## Exercises & Projects

### Drills

- Write three `defer`s that print 1, 2, 3 and predict the order.
- Put a `defer` inside a `for` loop with a `continue` and a `break`, and trace the output.
- Write `defer return;` and `defer try f();` and read both errors.
- Change a variable after deferring a print of it.
- Write a function with an `errdefer` and call it once successfully and once failing.
- Put a `defer` that frees a buffer before `return buf;` and explain the bug.

### Exercises

Test-first. Use counters in a struct to stand for resources, so tests can check that everything acquired was released.

1. A `Tracker` struct that counts `acquire()` and `release()` calls. Write a function that acquires three resources with `try` in between, and test with failures injected at each point that `acquired == released` afterwards.
2. Rewrite the C `process` function above in Zig against the `Tracker` (instead of files). Test every failure point.
3. Use chapter 11's pool: write `allocThree(pool) !struct { *Node, *Node, *Node }` that returns three nodes or none, with `errdefer` releasing partial allocations. Test that a pool with only two free nodes is unchanged after a failed call.
4. Write a `withIndent(depth: *usize)` pattern: increment a depth counter on entry and `defer` the decrement, and use it in a recursive function that prints a tree with indentation. Test that the depth is back to 0 afterwards, even when the function returns an error halfway.
5. Find a C function you've written with a `goto cleanup`, and rewrite it with `defer` and `errdefer`.

### ⭐ Project: txn, all-or-nothing transfers

- **Time:** 1–2 sessions.
- **Roadmap:** Zig ladder step 5; the "undo on failure" pattern behind database transactions and every multi-step `init` function.
- **Teaches:** `errdefer` for undoing changes, cleanup on every error path, invariants checked by tests, error injection.
- **MVP:**
  - `Bank` with a fixed array of accounts (`balance: u64`, `limit: u64`, `frozen: bool`).
  - `transfer(bank, from, to, amount) !void` that either completes or leaves both accounts unchanged.
  - `applyBatch(bank, transfers: []const Transfer) !void` that applies a list of transfers **all or nothing**: if any one fails, every earlier transfer in the batch is undone.
  - The total money in the bank never changes, which tests check after every operation.
- **Build it step by step:**
  1. Create the project with `make new PROJECT=txn KIND=zig` and a README with the spec and your time estimate. *Check: `make run PROJECT=txn` runs the template.*
  2. Write `Account` with `withdraw(self: *Account, amount: u64) error{Insufficient, Frozen}!void` and `deposit(...) error{OverLimit, Frozen}!void`. *Check: tests for each error and for success.*
  3. Write `Bank.total()` and a test helper `expectTotal(bank, expected)`. *Check: a new bank's total is the sum of its starting balances.*
  4. Write `transfer` with `try from.withdraw(amount)` followed by an `errdefer` that deposits it back. Justify the `catch unreachable` in a comment, or find a reason it isn't justified and handle it. *Check: transfers to a frozen account and over the limit both fail, and in each case both balances and the total are unchanged.*
  5. Write `applyBatch`. Undoing earlier transfers is harder than one `errdefer`, because the number of transfers isn't fixed. Keep a count of how many succeeded, and use one `errdefer` that reverses transfers `count - 1` down to `0`. *Check: a batch whose third transfer fails leaves every account exactly as before.*
  6. Add error injection: a `fail_after: ?usize` field on `Bank` that makes the n-th `deposit` fail. Write a test that, for every n from 0 to the number of deposits in a batch, runs the batch with that injected failure and checks the bank is unchanged. *Check: the test passes for every n.*
  7. Write a `main` that runs a few batches and prints the accounts after each. *Check: the output shows the failed batch had no effect.*
- **Extensions:**
  - A transaction log: record each applied transfer in a fixed array, and print it.
  - Nested batches, where a batch can contain a sub-batch that may fail without failing the whole.
- **Done when:** the injected-failure test passes for every failure point, the total is checked after every operation in the tests, and the README explains each `defer` and `errdefer` in the code.
