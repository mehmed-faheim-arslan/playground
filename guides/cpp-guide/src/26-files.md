# Streams, Files and `std::filesystem`

## What to expect from this chapter

C's `FILE*` API works in C++, and you've already wrapped it in RAII (chapter
12). C++ adds two things of its own. **Streams** (`std::ifstream`,
`std::ofstream`, `std::stringstream`) are typed, RAII file and string I/O with
the `<<` and `>>` operators, older than `std::format` and still everywhere in
C++ code. And **`std::filesystem`** (C++17) is a portable library for paths,
directories, file metadata and file operations, replacing a pile of POSIX and
Windows calls.

This chapter covers reading and writing files with streams, the stream state
model you must understand to check errors, `std::filesystem`, and its two
error-handling styles.

## Writing and reading text files

```cpp
#include <fstream>
#include <print>
#include <string>

int main()
{
    {
        std::ofstream out{"hello.txt"};
        out << "hello\n" << 42 << '\n';
        std::println(out, "formatted {}", 3.5); // C++23: println to any stream
    } // out is closed (and flushed) here

    std::ifstream in{"hello.txt"};
    std::string line;
    int n = 0;
    while (std::getline(in, line)) std::println("{}: {}", ++n, line);
}
```

```
1: hello
2: 42
3: formatted 3.5
```

- `std::ofstream out{"hello.txt"}` opens a file for writing (creating or
  truncating it); `std::ifstream` opens one for reading. The destructor closes
  the file, so the block around the writer guarantees it's flushed and closed
  before the reader opens it.
- `out << value` writes a value as text; `std::println(out, ...)` writes
  formatted text with the `std::format` syntax.
- `std::getline(in, line)` reads a line; the loop ends at end of file.

Opening modes are flags: `std::ios::app` to append, `std::ios::binary` for
binary data (no newline translation on Windows), `std::ios::in | std::ios::out`
for both.

### Checking for errors

A stream has **state flags**, and it reports errors by setting them rather than
by throwing or returning codes:

| Flag | Set when | Test |
|---|---|---|
| `failbit` | an operation failed (couldn't open, couldn't parse) | `if (!stream)`, `stream.fail()` |
| `eofbit` | end of input reached | `stream.eof()` |
| `badbit` | a serious I/O error | `stream.bad()` |

A stream converts to `bool` (true if no failure), which is what `if (!in)` and
`while (std::getline(in, line))` test. Once a failure flag is set, every further
operation does nothing until you `clear()` it.

```cpp-frag
std::ifstream in{path};
if (!in) {
    // couldn't open: the reason is in errno
}
```

Streams don't say *why* opening failed; on POSIX systems, `errno` holds the
reason right after the failed open, so wrap it in a `std::system_error`:

```cpp-frag
std::string read_all(const std::filesystem::path& p)
{
    std::ifstream in{p, std::ios::binary};
    if (!in) throw std::system_error{errno, std::generic_category(), p.string()};
    return {std::istreambuf_iterator<char>{in}, {}};
}
// "missing.txt: No such file or directory"
```

The `return` line reads the whole file into a string by constructing it from a
pair of stream iterators (chapter 24), the idiomatic C++ way to slurp a file.

:::watch
Parsing with `>>` fails silently and sticks. Read `"10 20 x"` into three
`int`s with `ss >> a >> b >> c` and the third extraction fails, `c` is set to 0,
and the stream stays failed: every following read does nothing. If you parse
with `>>`, check the stream after every extraction. For anything beyond trivial
input, read lines with `std::getline` and parse them with `std::from_chars`
(chapter 9), which reports exactly what went wrong.
:::

:::good Read lines and parse explicitly; check every stream operation.
```cpp-avoid
int n;
std::cin >> n;                   // fails on "abc"; n is 0; the failure is ignored
process(n);
```
```cpp-prefer
std::string line;
if (!std::getline(std::cin, line)) return no_input();
auto n = parse_int(line);        // std::expected<int, ParseError> (chapter 17)
if (!n) return report(n.error());
```
Stream extraction mixes reading and parsing, and its error model (sticky flags,
partial reads) is easy to get wrong. Separating them makes every failure
explicit.
:::

### Binary files

```cpp-frag
std::ofstream bin{"data.bin", std::ios::binary};
std::uint32_t x = 0x11223344;
bin.write(reinterpret_cast<const char*>(&x), sizeof x);   // native byte order
```

`write` and `read` move raw bytes; the `reinterpret_cast` views the integer as
bytes (chapter 31). As in the Zig book, writing native integers ties the file to
the machine's byte order: for portable formats, write each field's bytes in a
defined order (with `std::byteswap` when `std::endian::native` differs).

### String streams

`std::istringstream` reads from a string and `std::ostringstream` writes to one,
with the same interface as file streams. They were the C++ way to format
strings before `std::format`; now they're mainly useful for testing code that
takes a `std::istream&` or `std::ostream&`, which is the reason to write I/O
functions against those base types rather than against files:

```cpp-frag
std::size_t count_lines(std::istream& in);    // works on files, std::cin and string streams

std::istringstream fake{"a\nb\nc\n"};
assert(count_lines(fake) == 3);
```

## `std::filesystem`

```cpp-frag
namespace fs = std::filesystem;

fs::create_directories("demo/sub");              // mkdir -p
fs::file_size("demo/hello.txt");                 // bytes
fs::exists(p); fs::is_directory(p); fs::is_regular_file(p);
fs::copy_file(from, to, fs::copy_options::overwrite_existing);
fs::rename(from, to);
fs::remove(p); fs::remove_all("demo");           // rm; rm -r (returns the count)
fs::temp_directory_path();                       // e.g. /tmp
```

### Paths

`fs::path` holds a path and knows its parts:

```cpp-frag
fs::path p = "demo/sub/data.bin";
p.filename()      // "data.bin"
p.stem()          // "data"
p.extension()     // ".bin"
p.parent_path()   // "demo/sub"
fs::path{"a"} / "b" / "c.txt"   // "a/b/c.txt": operator/ joins with the right separator
```

That `/` is the one place this book endorses an unusual operator overload
(chapter 15): it's idiomatic, and it handles separators correctly on every
platform.

### Walking directories

```cpp-frag
for (const auto& entry : fs::recursive_directory_iterator{"demo"}) {
    std::println("{} {}", entry.path().string(), entry.is_directory() ? "dir" : "file");
}
```

```
demo/sub dir
demo/sub/data.bin file
demo/hello.txt file
```

`fs::directory_iterator` lists one directory; `fs::recursive_directory_iterator`
walks the whole tree. Each `directory_entry` may cache metadata the directory
read already returned (on Linux, GCC caches the file type, so `is_directory()`
usually costs no extra system call; `file_size()` still does a `stat`). The order is whatever the file
system returns, so sort if the output is for people.

### Two error styles

Every `std::filesystem` function that can fail comes in two versions:

```cpp-frag
auto size = fs::file_size("nope.txt");   // throws fs::filesystem_error
// "filesystem error: cannot get file size: No such file or directory [nope.txt]"

std::error_code ec;
auto size2 = fs::file_size("nope.txt", ec);   // never throws; sets ec
if (ec) std::println("{}", ec.message());     // "No such file or directory"
```

The throwing version includes the path in its message, and suits code where a
missing file means the whole operation fails. The `std::error_code` version
suits loops over many files where one failure shouldn't stop the rest, like
skipping an unreadable file while walking a directory.

:::good Use `std::filesystem` instead of string manipulation and POSIX calls.
```cpp-avoid
std::string path = dir + "/" + name;                 // wrong separator on Windows, doubled slashes
std::string ext = name.substr(name.rfind('.'));      // breaks on names with no dot
stat(path.c_str(), &st);                             // POSIX only
```
```cpp-prefer
fs::path path = dir / name;
auto ext = path.extension();
auto size = fs::file_size(path, ec);
```
`std::filesystem` handles separators, edge cases and platform differences, and
its errors carry the path. Core Guidelines SL.io (prefer the standard library's
facilities) and general portability advice.
:::

:::std
Modern C++ code reads text with `std::getline`, parses with `std::from_chars`,
writes with `std::print`/`std::println` (to `FILE*` or streams), writes I/O
functions against `std::istream&`/`std::ostream&` for testability, and uses
`std::filesystem` with the `error_code` overloads in loops. Formatted extraction
with `>>` is used only for trivial input. Performance-critical I/O often bypasses
streams for `FILE*`, `read`/`write` or memory mapping.
:::

## Summary

- `std::ifstream`/`std::ofstream` open files in their constructors and close them
  in their destructors; `<<`, `std::println(stream, ...)` and `std::getline`
  read and write text; `std::ios::binary` with `read`/`write` for bytes.
- Streams signal errors with sticky state flags; test with `if (!stream)`; take the
  reason from `errno`; `clear()` resets.
- Avoid parsing with `>>`: read lines and parse with `std::from_chars`.
- Write I/O functions against `std::istream&`/`std::ostream&`; test with string
  streams.
- `std::filesystem`: `path` (with `/`, `filename`, `extension`), directory
  iteration, metadata and operations, each throwing or reporting through a
  `std::error_code`.

## Exercises & Projects

### Drills

- Open a missing file with `std::ifstream` and print the reason from `errno`.
- Parse `"10 20 x 30"` with `>>` into four `int`s and print the values and the stream state.
- Write `count_lines(std::istream&)` and test it with an `std::istringstream`.
- Print the filename, stem, extension and parent of three paths, including one with no extension and one ending in `/`.
- List the current directory with `fs::directory_iterator`, sorted by size.
- Call `fs::file_size` on a missing file both ways.

### Exercises

1. `cp SRC DST` with streams in binary mode and a 64 KiB buffer, refusing to overwrite without `-f`.
2. `tree DIR` printing a sorted tree with indentation, directories first.
3. `du DIR` summing file sizes recursively, skipping unreadable entries using the `error_code` overloads.
4. A CSV reader `std::vector<std::vector<std::string>> read_csv(std::istream&)` for simple unquoted CSV, tested with string streams.
5. A safe `write_file_atomic(path, contents)`: write to `path.tmp`, then `fs::rename` over the original.

### ⭐ Project: dupefind, find duplicate files

- **Time:** 2 sessions.
- **Roadmap:** #8, the duplicate file finder.
- **Teaches:** `std::filesystem` directory walking with per-file error handling, file sizes, streaming reads in binary mode, hashing, grouping with `std::unordered_map`, tests in temporary directories.
- **MVP:**
  - `dupefind DIR` prints groups of identical files (with each group's wasted space) and a total.
  - Groups by size first, then by a hash of the contents (a streaming 64-bit FNV-1a over 64 KiB chunks), then confirms with a byte-by-byte comparison.
  - Unreadable files and directories are reported and skipped; the scan continues.
  - Symbolic links aren't followed.
- **Build it step by step:**
  1. Create the project with `play new cpp dupefind` with tests. Write a test helper that creates a tree of files with given contents under `fs::temp_directory_path()` and removes it afterwards (a RAII class from chapter 12). *Check: the helper creates and removes a tree.*
  2. Walk the tree with `fs::recursive_directory_iterator` and `fs::directory_options::skip_permission_denied`, collecting regular files and sizes with the `error_code` overloads. `entry.is_regular_file()` follows symbolic links, so test `entry.is_symlink()` first to skip them. *Check: counts and sizes for the test tree; symlinks skipped.*
  3. Group by size in `std::unordered_map<std::uintmax_t, std::vector<fs::path>>` and drop singletons. *Check: a test tree with two equal files and one same-size different file gives one group of three.*
  4. Write `std::uint64_t hash_file(const fs::path&)` streaming in binary chunks. *Check: the hash of a file equals the hash of the same bytes held in memory.*
  5. Subgroup by hash, then confirm candidates with a byte-by-byte comparison (`std::ranges::equal` over two `std::istreambuf_iterator` ranges). *Check: exactly the duplicate groups you created are found.*
  6. Print the groups sorted by wasted space, with sizes formatted (`4.2 MiB`). *Check: the output for the test tree matches the expectation exactly.*
  7. Run it on a real directory and compare with `fdupes -r` or `jdupes -r`. *Check: same groups; timing in the README.*
- **Extensions:**
  - `--delete` with confirmation, keeping the first file of each group.
  - Hash only the first 4 KiB in a first pass, and the rest only for files that still match.
  - Parallel hashing (after chapter 30).
- **Done when:** the tests pass in temporary directories, unreadable files don't stop the scan, results match an independent tool, and no duplicate is reported without a byte-by-byte check.
