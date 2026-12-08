# RAII and Destructors

## What to expect from this chapter

This is the most important chapter in the book. Everything that makes modern
C++ safer than C (`std::string`, `std::vector`, smart pointers, locks that
can't be left locked) is built on one mechanism: the **destructor**, a member
function that runs automatically when an object's lifetime ends. Tie a resource
to an object, acquiring it in the constructor and releasing it in the
destructor, and the resource can't leak. The idiom has an awkward name,
**RAII** ("Resource Acquisition Is Initialization"), and it's how C++ does what
C does with `goto cleanup` and Zig does with `defer`, except that you write the
cleanup once, in the type, instead of at every use.

## Destructors

```cpp
#include <print>
#include <string>

class Tracer {
public:
    explicit Tracer(std::string name) : name_{std::move(name)}
    {
        std::println("construct {}", name_);
    }
    ~Tracer() { std::println("destroy {}", name_); }

private:
    std::string name_;
};

void work()
{
    Tracer a{"a"};
    Tracer b{"b"};
    std::println("work done");
}

int main()
{
    Tracer outer{"outer"};
    work();
}
```

```
construct outer
construct a
construct b
work done
destroy b
destroy a
destroy outer
```

`~Tracer()` is the destructor: the class name with a `~`, no parameters, no
return type. It runs when the object's lifetime ends:

- a local variable, at the closing brace of its scope;
- a member, when the object containing it is destroyed;
- an element of a container, when it's removed or the container is destroyed;
- a heap object owned by a smart pointer, when the owner releases it (chapter 14).

Objects in a scope are destroyed in **reverse order of construction**, like
Zig's `defer`s, for the same reason: later objects may depend on earlier ones.

(`std::move(name)` in the initializer list moves the string into the member
instead of copying it; chapter 13 explains.)

## Destructors run on every exit

The point isn't that destructors run at the end of a scope. It's that they run
on **every** way out of a scope, including early `return`s and exceptions:

```cpp
#include <print>
#include <stdexcept>
#include <string>

class Tracer {
public:
    explicit Tracer(std::string name) : name_{std::move(name)} { std::println("construct {}", name_); }
    ~Tracer() { std::println("destroy {}", name_); }

private:
    std::string name_;
};

void work()
{
    Tracer a{"a"};
    Tracer b{"b"};
    throw std::runtime_error{"boom"}; // leaves work() early
}

int main()
{
    try {
        work();
    } catch (const std::exception& e) {
        std::println("caught {}", e.what());
    }
}
```

```
construct a
construct b
destroy b
destroy a
caught boom
```

The exception (chapter 18) leaves `work` halfway through, and both destructors
still run, in order, before the `catch`. This is **stack unwinding**, and it's
what makes exceptions safe in C++: as long as every resource is owned by an
object with a destructor, an error anywhere releases everything on the way out.

## A RAII class

Here's the pattern, wrapping a C `FILE*`:

```cpp-frag
class File {
public:
    File(const char* path, const char* mode) : f_{std::fopen(path, mode)}
    {
        if (f_ == nullptr) throw std::runtime_error{std::string{"cannot open "} + path};
    }
    ~File() { std::fclose(f_); }

    File(const File&) = delete;             // not copyable: see below
    File& operator=(const File&) = delete;

    void write(std::string_view s) { std::fwrite(s.data(), 1, s.size(), f_); }

private:
    std::FILE* f_;
};

void save(const char* path)
{
    File f{path, "w"};       // acquire
    f.write("hello\n");
    if (something_failed()) return;   // f is closed
    f.write("more\n");
}                            // f is closed
```

Three rules make it work:

1. **Acquire in the constructor, and throw if you can't.** Then every `File`
   object has an open file. There's no "is it open?" state to check.
2. **Release in the destructor.** It runs exactly once per object, on every
   path.
3. **Decide what copying means.** Here it must be forbidden: two `File`
   objects owning the same `FILE*` would both `fclose` it. `= delete` removes
   the copy constructor and copy assignment, so `File b = a;` doesn't compile.

The third rule matters more than it looks. Leave the copy operations in and
the compiler generates them, copying the pointer:

```cpp-frag
File a{"/tmp/x.txt", "w"};
File b = a;   // compiles if copying isn't deleted
```

```
==2394981==ERROR: AddressSanitizer: attempting double-free on 0x7cce7dde0080 in thread T0:
```

Both destructors close the same file. Chapter 13 shows how to make such a type
*movable* (ownership transferred, not shared), which is usually what you want.

:::good Wrap every resource in a class whose destructor releases it.
```cpp-avoid
std::FILE* f = std::fopen(path, "r");
if (!f) return error();
char* buf = static_cast<char*>(std::malloc(4096));
if (!buf) { std::fclose(f); return error(); }
if (!read_header(f, buf)) { std::free(buf); std::fclose(f); return error(); }
// ... every exit repeats the cleanup
```
```cpp-prefer
File f{path, "r"};                 // closes itself
std::vector<char> buf(4096);       // frees itself
if (!read_header(f, buf)) return error();
```
With RAII, cleanup is written once, in the type, and the compiler calls it on
every path, including exceptions. There's nothing to forget. Core Guidelines
R.1: "Manage resources automatically using resource handles and RAII."
:::

## You already use RAII

Every standard library type that owns something is a RAII type:

| Type | Acquires | Destructor releases |
|---|---|---|
| `std::string`, `std::vector` | heap memory | frees it |
| `std::unique_ptr`, `std::shared_ptr` | a heap object | deletes it (chapter 14) |
| `std::ifstream`, `std::ofstream` | a file | closes it (chapter 26) |
| `std::lock_guard`, `std::scoped_lock` | a mutex lock | unlocks it (chapter 30) |
| `std::jthread` | a thread | joins it (chapter 30) |

That's why the previous chapters never called `free`: the vector's destructor
did it. In well-written C++, `delete`, `free`, `fclose` and `unlock` appear only
inside destructors of small wrapper classes, never in application code.

## Rules for destructors

**Destructors must not throw.** A destructor can run during stack unwinding,
while an exception is already in flight, and a second exception at that point
terminates the program. Destructors are implicitly `noexcept`; if the release
can fail (flushing a buffer, closing a network connection), provide an explicit
`close()` that reports the error, and let the destructor do a best-effort
release that ignores it. That's the same advice the Zig book gave about
`defer`.

**Don't call a destructor yourself.** It runs automatically; calling it too
means it runs twice.

**The rule of zero.** If your class's members are all RAII types (strings,
vectors, smart pointers, your own wrappers), you don't need to write a
destructor at all: the compiler-generated one destroys each member, and each
member cleans up after itself. Write a destructor only in the small class that
directly owns a raw resource. Chapter 13 states the full rule.

:::good Prefer the rule of zero: compose from RAII members.
```cpp-avoid
class Document {
    char* text_;            // must free
    std::FILE* log_;        // must close
public:
    ~Document() { std::free(text_); std::fclose(log_); }
    // ... and copy/move to get right, too
};
```
```cpp-prefer
class Document {
    std::string text_;      // frees itself
    File log_;              // closes itself
    // no destructor, and the right copy/move behavior comes for free
};
```
A class that owns raw resources must get its destructor, copy and move
operations all right. A class built from RAII members gets all of them right
automatically. Core Guidelines C.20: "If you can avoid defining default
operations, do."
:::

## A generic scope guard

Sometimes you need a one-off cleanup without a whole class: undoing a change,
restoring a setting. A **scope guard** is a small RAII class holding a function
to call in its destructor (it uses a template and a lambda, chapters 19 and 23,
so read the shape for now):

```cpp-frag
template <typename F>
class ScopeExit {
public:
    explicit ScopeExit(F f) : f_{std::move(f)} {}
    ~ScopeExit() { f_(); }
    ScopeExit(const ScopeExit&) = delete;
    ScopeExit& operator=(const ScopeExit&) = delete;
private:
    F f_;
};

ScopeExit restore{[&] { terminal.restore_mode(); }};   // runs at end of scope
```

That's exactly Zig's `defer`, built from a destructor. Libraries such as GSL
(`gsl::finally`) provide one; there's a proposal for `std::scope_exit` too.

:::std
Professional C++ manages every resource through RAII: standard containers and
smart pointers for memory, standard or small hand-written wrapper classes for
OS handles, and lock guards for mutexes. Raw `new`/`delete`, `malloc`/`free`
and `fclose` appear only inside such wrappers. Classes follow the rule of zero
where possible. Destructors never throw. Core Guidelines R.1, C.20, C.36 ("A
destructor must not fail"), E.6 ("Use RAII to prevent leaks").
:::

## Summary

- A destructor (`~T()`) runs automatically when an object's lifetime ends: end of
  scope, destruction of its owner, removal from a container.
- Objects are destroyed in reverse order of construction, on every exit,
  including exceptions (stack unwinding).
- RAII: acquire in the constructor (throw if you can't), release in the
  destructor, and decide what copying means (often `= delete`).
- All standard owning types are RAII; in application code, cleanup calls
  appear nowhere.
- Destructors must not throw. Rule of zero: compose classes from RAII members
  and write no destructor.
- A scope guard is `defer` built from a destructor.

## Exercises & Projects

### Drills

- Add a `Tracer` to a nested block and to a struct member, and predict the order of the output.
- Throw an exception through a function with three `Tracer`s.
- Copy a `File`-like class that doesn't delete copying, and run it under ASan.
- Delete the copy constructor and read the error when you try to copy.
- Return early from a function holding a `std::vector` and a `Tracer`; confirm both are destroyed.
- Write a class with a `std::string` and a `std::vector` member and no destructor, and run it under ASan.

### Exercises

1. A `Timer` class that prints how long its scope took when destroyed, using `std::chrono::steady_clock`.
2. A `Fd` class wrapping a POSIX file descriptor from `open()`, closing it with `close()`, with copying deleted.
3. A `TempDir` class that creates a directory with `mkdtemp` and removes it in the destructor. Test that the directory exists inside the scope and not after it.
4. A `ChangeDir` class that `chdir`s into a directory and changes back in its destructor, even if an exception is thrown in between.
5. Write the `ScopeExit` template above and use it to restore a global setting on every exit path, tested with an early return and an exception.

### ⭐ Project: raii-kit

- **Time:** 1–2 sessions.
- **Roadmap:** the resource-management layer every later systems project in C++ uses; the C++ answer to the C guide's cleanup chains.
- **Teaches:** constructors that acquire or throw, destructors that release, deleted copying, exception safety through unwinding, measuring with destructors.
- **MVP:**
  - `File` (around `FILE*`), `Fd` (around a POSIX descriptor), `TempDir`, `Timer` and `ScopeExit`, each in its own header with tests.
  - Every class acquires in its constructor, throws `std::system_error` (with `errno`) on failure, and releases in its destructor; none is copyable.
  - A demo program that copies one file to another through a temporary directory and reports the time, with every resource released on every path.
- **Build it step by step:**
  1. Create the project with `play new cpp raii-kit`, with a test target. *Check: `play test raii-kit` runs.*
  2. Write `File` with `read_line` and `write`, throwing `std::system_error{errno, std::generic_category(), path}` on open failure. *Check: a test that opening a missing file throws, and the message names the file.*
  3. Write `Fd`. Make the destructor tolerate a failed `close` (ignore it; why?). *Check: a test opens and reads `/etc/hostname` (or any file) with `::read`.*
  4. Write `TempDir` with `path()`. `rmdir` only removes an empty directory, and the demo below puts a file in it, so remove the contents too: `std::filesystem::remove_all(path_, ec)` from `<filesystem>` (chapter 26) does it, and the `std::error_code ec` overload doesn't throw, which a destructor must not. *Check: the directory exists inside the scope and is gone after it, even when the test throws inside the scope.*
  5. Write `Timer` and `ScopeExit`. *Check: a `ScopeExit` runs exactly once on normal exit, on early return and on exception.*
  6. Write the demo: copy `argv[1]` to a file in a `TempDir`, then to `argv[2]`, timing it. Make the second copy fail by passing a destination in a missing directory. *Check: the program reports the error, and `ls /tmp` shows the temporary directory was removed anyway.*
  7. Run everything under ASan with `detect_leaks=1` (the default on Linux). *Check: no leaks, no double closes.*
- **Extensions:**
  - Make `File` and `Fd` movable (after chapter 13).
  - A `MappedFile` wrapping `mmap`/`munmap`, exposing the contents as a `std::span<const std::byte>`.
- **Done when:** every class releases its resource on every path, copying any of them is a compile error, the failure-path demo leaves nothing behind, and ASan is clean.
