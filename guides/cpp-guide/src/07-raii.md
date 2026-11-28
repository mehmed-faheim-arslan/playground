# RAII: Destructors and the End of Cleanup Code

If you only remember one chapter of this book, make it this one.

Here is some C you have written, or will write, or will debug in someone else's
code at 2am:

```c
int process(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) return -1;
    char *buf = malloc(4096);
    if (!buf) { fclose(f); return -1; }
    if (fread(buf, 1, 4096, f) == 0) { free(buf); fclose(f); return -1; }
    /* ... 50 lines with 6 more early returns ... */
    free(buf);
    fclose(f);
    return 0;
}
```

Every early return has to remember every resource acquired so far. Miss one
and you leak. People invent `goto cleanup;` patterns to cope. It's still
fragile.

## Destructors

A **destructor** is a member function named `~ClassName()` that runs
*automatically* when an object's lifetime ends — when it goes out of scope, on
every path: normal end of block, `return`, `break`, or an exception flying
through.

```cpp
#include <print>

struct Noisy {
    const char *name;
    explicit Noisy(const char *n) : name{n} { std::println("hello {}", name); }
    ~Noisy() { std::println("goodbye {}", name); }
};

int main()
{
    Noisy a{"a"};
    {
        Noisy b{"b"};
        Noisy c{"c"};
        std::println("inner scope ending");
    }   // c destroyed, then b — reverse order of construction
    std::println("main ending");
}       // a destroyed
```

Output:

```
hello a
hello b
hello c
inner scope ending
goodbye c
goodbye b
main ending
goodbye a
```

Destruction is in **reverse order of construction**, which is exactly what
cleanup needs: the thing acquired last is released first.

## The idea: tie resources to object lifetimes

**RAII** — "Resource Acquisition Is Initialization", the worst-named good idea
in programming — means: *acquire a resource in a constructor, release it in
the destructor.* Then the compiler writes your cleanup code, on every path,
forever.

```cpp
#include <cstdio>
#include <print>
#include <stdexcept>
#include <string>

class File {
public:
    File(const std::string &path, const char *mode)
        : fp_{std::fopen(path.c_str(), mode)}
    {
        if (!fp_) throw std::runtime_error("cannot open " + path);
    }
    ~File() { if (fp_) std::fclose(fp_); }

    File(const File &) = delete;             // no copying (chapter 8 explains)
    File &operator=(const File &) = delete;

    std::size_t read(void *buf, std::size_t n) { return std::fread(buf, 1, n, fp_); }

private:
    std::FILE *fp_;
};

int main(int argc, char **argv)
{
    if (argc < 2) return 1;
    try {
        File f{argv[1], "rb"};
        unsigned char buf[16];
        std::size_t n = f.read(buf, sizeof buf);
        for (std::size_t i = 0; i < n; ++i) std::print("{:02x} ", buf[i]);
        std::println("");
    } catch (const std::exception &e) {
        std::println(stderr, "error: {}", e.what());
        return 1;
    }
}   // no fclose anywhere in main — and none can be forgotten
```

Now look at what you *already* used: `std::string` frees its buffer in its
destructor. `std::vector` too. That's why you never called `free` in chapter
5. The standard library is RAII all the way down.

:::why
RAII is the single biggest practical difference between C and C++. It's also
the seed of Rust's entire ownership system — Rust's `Drop` trait *is* a
destructor, and the borrow checker exists to make RAII impossible to misuse.
Learn it deeply here and Rust will feel like "C++ with the rules enforced".
:::

## Resources aren't just memory

Anything with a "release" step fits the pattern:

| Resource | Acquire | Release (in destructor) |
|---|---|---|
| heap memory | `new` / `malloc` | `delete` / `free` |
| file | `fopen` / `open` | `fclose` / `close` |
| lock | `mutex.lock()` | `mutex.unlock()` — `std::lock_guard` |
| socket | `socket()` | `close()` |
| GPU buffer, SDL window, DB transaction | `create` | `destroy`, `rollback` unless committed |
| terminal raw mode | `tcsetattr` raw | restore old settings |

That last one is a great example for the text editor (roadmap #19): wrap
raw mode in a class and your terminal is restored even if the program throws.

## Scope guards

Sometimes you want a one-off "run this when the scope ends" without writing a
class. You can build a tiny generic one with a lambda (chapter 14 explains
lambdas fully):

```cpp
#include <print>
#include <utility>

template <typename F>
class ScopeExit {
public:
    explicit ScopeExit(F f) : f_{std::move(f)} {}
    ~ScopeExit() { f_(); }
    ScopeExit(const ScopeExit &) = delete;
    ScopeExit &operator=(const ScopeExit &) = delete;
private:
    F f_;
};

int main()
{
    ScopeExit bye{[] { std::println("cleanup ran"); }};
    std::println("doing work");
}
```

This is Zig's `defer` and Go's `defer`, built from destructors. (Zig made it
a keyword precisely because C doesn't have destructors.)

## The rules for destructors

- **Never let an exception escape a destructor.** Destructors are `noexcept`
  by default; throwing from one calls `std::terminate`. If cleanup can fail
  (like `fclose` flushing to a full disk), offer an explicit `close()` that
  reports errors, and have the destructor do a best-effort fallback.
- If your class owns a resource, decide what copying means — usually "not
  allowed" (`= delete`) or "transfer ownership" (moves, next chapter).
- If your class owns nothing directly (all members are strings, vectors, other
  RAII types), **write no destructor at all**. The members clean themselves.
  This is the *rule of zero* and it's the goal.

## Exercises & Projects

### Drills

- Run the `Noisy` program. Add a `Noisy d` inside a `for` loop running 3 times — predict the output.
- Add an early `return` in the inner block of `Noisy` and confirm destructors still run.
- Throw an exception from inside the inner block, catch it in `main`, and watch the destructors run during unwinding.
- Make the `File` destructor print something, then construct a `File` on a missing path. Does its destructor run? (No — construction never finished. Why is that the right answer?)
- Try to copy a `File`. Read the error mentioning `deleted function`.

### Exercises

1. Write `class Timer` that records `std::chrono::steady_clock::now()` in its constructor and prints the elapsed milliseconds with a label in its destructor. Use it to time your sieve from chapter 5.
2. Write `class Indent` for pretty-printing trees: constructing one increases a global indent level, destroying it decreases. Use it in a recursive directory-ish printer.
3. Write `class RawMode` that puts the terminal in raw mode (`termios`, `tcgetattr`/`tcsetattr`) and restores it in its destructor. Read keys until `q` and print their codes.
4. Write a `Malloced` class wrapping `malloc`/`free` for a C library that hands you malloc'd buffers. Delete copying.
5. Rewrite the C `process()` function at the top of this chapter in C++ with no explicit cleanup calls and every early return preserved.

### ⭐ Project: hexview++ (roadmap #2, ported)

- **Time:** ~1 week (less if your C hexview is done — then it's a port).
- **Roadmap:** #2 hexview (§12 Stage 1). Compare line by line with your C version afterward.
- **Teaches:** RAII file handling, `std::vector<unsigned char>` buffers, formatting, CLI args.
- **MVP:**
  - `hexview++ FILE` prints offset, 16 hex bytes, and the ASCII column exactly like `xxd` (`xxd` output is the spec; diff against it).
  - Files are read in fixed chunks through your RAII `File` class (no `fclose` in client code).
  - Errors (missing file, unreadable file, directory) → message on stderr, exit 1.
- **Extensions:**
  - `-n N` bytes, `-s OFFSET` start, `-c COLS` width, `-g GROUP` grouping (match `xxd` flag semantics).
  - Reverse mode `-r`: hex dump back to binary (round-trip test: `xxd file | hexview++ -r | cmp - file`).
  - Colorize: NUL bytes dim, printable green, high bytes yellow (ANSI codes; only when `isatty(1)`).
- **Done when:**
  - `diff <(xxd f) <(./hexview++ f)` is empty for: empty file, 1 byte, 15/16/17 bytes, a 10 MB random file.
  - ASan/UBSan clean; zero warnings.
  - README includes a "C vs C++" section: lines of code, which bugs from the C version became impossible.
