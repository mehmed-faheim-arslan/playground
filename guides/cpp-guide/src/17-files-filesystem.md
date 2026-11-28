# Files, Streams, and `std::filesystem`

You can keep using `fopen`/`fread`. They're in `<cstdio>`, and wrapped in a
`unique_ptr` (chapter 9) they're perfectly good C++. But C++ has its own I/O
library, iostreams, which you'll see everywhere, plus `std::filesystem` for
everything that `opendir`/`stat` used to do.

## Reading and writing text files

```cpp
#include <fstream>
#include <print>
#include <string>

int main()
{
    {
        std::ofstream out{"notes.txt"};          // opens (truncates) for writing
        if (!out) { std::println(stderr, "cannot write"); return 1; }
        out << "first line\n" << "second " << 42 << '\n';
        std::println(out, "third line, formatted: {:.2f}", 3.14159);   // C++23
    }                                             // closed here (RAII)

    std::ifstream in{"notes.txt"};
    if (!in) { std::println(stderr, "cannot read"); return 1; }
    std::string line;
    int n = 0;
    while (std::getline(in, line))               // false at EOF or error
        std::println("{:3}: {}", ++n, line);
}
```

Streams are RAII objects (no `close` needed) and convert to `false` when the
last operation failed. The read-loop idiom is `while (std::getline(in,
line))`, the equivalent of checking `fgets` for NULL.

## Reading a whole file

```cpp-frag
#include <fstream>
#include <sstream>
std::string slurp(const std::filesystem::path &p)
{
    std::ifstream in{p, std::ios::binary};
    if (!in) throw std::runtime_error("cannot open " + p.string());
    std::ostringstream ss;
    ss << in.rdbuf();
    return ss.str();
}
```

## Binary files

Open with `std::ios::binary` and use `read`/`write` with byte buffers:

```cpp
#include <cstdint>
#include <fstream>
#include <print>
#include <vector>

int main(int argc, char **argv)
{
    if (argc < 2) return 1;
    std::ifstream in{argv[1], std::ios::binary};
    if (!in) return 1;
    std::vector<char> buf(4096);
    std::uint64_t total = 0, zeros = 0;
    while (in.read(buf.data(), static_cast<std::streamsize>(buf.size())) || in.gcount() > 0) {
        auto got = static_cast<std::size_t>(in.gcount());
        total += got;
        for (std::size_t i = 0; i < got; ++i) zeros += (buf[i] == 0);
    }
    std::println("{} bytes, {} zero bytes", total, zeros);
}
```

The `|| in.gcount() > 0` handles the last, partial chunk: `read` reports
failure when it couldn't fill the whole buffer, but `gcount()` tells you how
much it did get. (This is the same short-read lesson as `fread` returning
less than requested.)

:::watch
Reading a struct straight from bytes (`in.read(reinterpret_cast<char*>(&hdr),
sizeof hdr)`) works only for trivially copyable types and bakes in your
machine's endianness and padding. For file formats (BMP, PNG, your own),
read bytes and assemble fields explicitly: `uint32_t v = b[0] | b[1] << 8 |
...`. `std::endian` and `std::byteswap` (C++23, `<bit>`) help.
:::

## String streams

`std::istringstream` lets you use `>>` on a string, which is handy for quick parsing:

```cpp-frag
std::istringstream ss{"10 20 30"};
int a, b, c;
ss >> a >> b >> c;
```

For serious parsing prefer `string_view` + `from_chars` (chapter 5); for
building strings, prefer `std::format`.

## `std::filesystem`

```cpp
#include <filesystem>
#include <print>
#include <system_error>

namespace fs = std::filesystem;

int main(int argc, char **argv)
{
    fs::path root = argc > 1 ? argv[1] : ".";
    std::error_code ec;
    std::uintmax_t total = 0;
    int files = 0;

    for (const auto &entry : fs::recursive_directory_iterator(
             root, fs::directory_options::skip_permission_denied, ec)) {
        if (entry.is_regular_file(ec)) {
            total += entry.file_size(ec);
            ++files;
            if (entry.path().extension() == ".cpp")
                std::println("{}", entry.path().string());
        }
    }
    std::println("{} files, {} bytes under {}", files, total, root.string());
}
```

`fs::path` handles separators and joins with `/` (`root / "src" /
"main.cpp"`). The library covers `exists`, `is_directory`, `file_size`,
`last_write_time`, `create_directories`, `copy`, `rename`, `remove_all`,
`temp_directory_path`, and permissions.

**Two error modes:** most functions throw `fs::filesystem_error` by default,
or take a trailing `std::error_code &` and report through it instead. When
walking a real file system, where permission errors and files vanishing
mid-walk are *normal*, use the `error_code` overloads.

## Command-line arguments, properly

`main(int argc, char **argv)` is unchanged. Turn it into something nicer
right away:

```cpp-frag
std::vector<std::string_view> args(argv + 1, argv + argc);
for (auto a : args) if (a == "--verbose") verbose = true;
```

For real tools, write a small flag parser once (it's an exercise below) and
reuse it.

## Exercises & Projects

### Drills

- Write a file, then read it back line by line with numbering (the example above). Then make the file unwritable (`chmod -w`) and check your error message.
- Count lines, words, bytes of a file with `std::ifstream` and compare with `wc`.
- Use `fs::path` to print the stem, extension, parent, and filename of `/usr/lib/libc.so.6`.
- Walk your home directory with and without `skip_permission_denied` and `error_code`. What changes?
- Read a 32-bit little-endian integer from a binary file byte by byte; check against `xxd`.

### Exercises

1. `tree` clone: print a directory tree with `├──`/`└──` connectors, sizes, and a summary line. Sort entries: directories first, then alphabetical.
2. `du -sh` clone: total size per immediate subdirectory, sorted, human-readable (K/M/G).
3. Write a reusable argument parser: `--flag`, `--key=value`, `--key value`, `-abc` bundles, and positional args. Use it in all later projects.
4. Read and write a BMP file: generate a 256×256 gradient, then write a filter (grayscale, invert) that reads a BMP and writes a new one. Handle row padding correctly.
5. A `tail -f` clone: print the last N lines of a file, then follow appends (poll `file_size` every 200 ms).

### ⭐ Project: dupefind++ (roadmap #8)

- **Time:** a few days.
- **Roadmap:** #8 Duplicate file finder (§12 Stage 2) and codingchallenges "duplicate files". C++ edition with `std::filesystem`.
- **Teaches:** recursive walking with error handling, hashing, staged filtering for performance.
- **MVP:**
  - `dupefind DIR...` finds files with identical content.
  - Stage 1: group by size (`unordered_map<uintmax_t, vector<path>>`); skip unique sizes.
  - Stage 2: hash the first 4 KB of same-size files. Stage 3: full hash (FNV-1a 64 or your own CRC32 from chapter 12; collisions are possible, so stage 4 confirms with a byte comparison).
  - Output groups with sizes and total wasted space.
- **Extensions:**
  - `--delete-dups` with an interactive confirm, or `--hardlink` to replace duplicates with hard links (test on a scratch directory!).
  - Ignore patterns (`--exclude '*.o'`), minimum size, follow-symlinks flag (and avoid symlink loops).
  - Parallel hashing (after chapter 19).
- **Done when:**
  - Handles permission-denied directories, files deleted mid-walk, symlinks, and empty files without crashing.
  - A test script creates a known directory layout with planted duplicates and checks the output.
  - README: the staged-filter design and timing on your home directory.
