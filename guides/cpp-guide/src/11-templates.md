# Templates: Write It Once

Your `IntVec` from chapter 8 holds `int`s. Now you need one for `double`.
And `std::string`. And `Vec2`. In C your options were: copy-paste the file
and find-replace the type, write it with `void *` and `elem_size` and lose all
type checking, or a macro like `DEFINE_VEC(int)` that generates the code.

C++ templates are that macro approach done properly: the compiler generates a
separate, fully type-checked version for every type you use.

## Function templates

```cpp
#include <print>
#include <string>

template <typename T>
T max_of(T a, T b)
{
    return (a < b) ? b : a;
}

int main()
{
    std::println("{}", max_of(3, 7));                 // T = int
    std::println("{}", max_of(2.5, 1.5));             // T = double
    std::println("{}", max_of(std::string{"pear"}, std::string{"apple"}));
    // max_of(3, 2.5);   // ERROR: T can't be both int and double
    std::println("{}", max_of<double>(3, 2.5));       // explicit: T = double
}
```

`template <typename T>` says "T is a type parameter". When you call
`max_of(3, 7)`, the compiler **deduces** `T = int` and stamps out
`int max_of(int, int)`. That generated function is called an
*instantiation*. The machine code is identical to what you'd have written by
hand: zero cost again.

The body is checked when it's instantiated: `max_of` works for any `T` that
supports `<` and copying. Call it with a type that has no `<` and you get an
error *inside the template*, which produces the long template errors C++ is known for. Chapter 12's
concepts fix the error messages; for now, read the first error and look for
"required from here", which points at *your* line.

## Class templates

```cpp
#include <cstddef>
#include <print>
#include <stdexcept>

template <typename T, std::size_t N>
class RingBuffer {
public:
    bool push(const T &v)
    {
        if (full()) return false;
        data_[(head_ + count_) % N] = v;
        ++count_;
        return true;
    }
    T pop()
    {
        if (empty()) throw std::out_of_range("empty ring");
        T v = data_[head_];
        head_ = (head_ + 1) % N;
        --count_;
        return v;
    }
    bool empty() const { return count_ == 0; }
    bool full() const { return count_ == N; }
    std::size_t size() const { return count_; }

private:
    T data_[N]{};
    std::size_t head_ = 0, count_ = 0;
};

int main()
{
    RingBuffer<int, 4> rb;
    for (int i = 1; i <= 5; ++i)
        if (!rb.push(i)) std::println("full at {}", i);
    while (!rb.empty()) std::print("{} ", rb.pop());
    std::println("");
}
```

Two kinds of template parameters here: `typename T` (a type) and
`std::size_t N` (a **value** known at compile time). `RingBuffer<int, 4>` and
`RingBuffer<int, 8>` are different types. `std::array<T, N>` is built exactly
this way.

:::tip
**Templates live in headers.** The compiler needs the full template body at
the point of instantiation, so you can't put template member functions in a
`.cpp` file the way you did for `Fraction`. Put the whole template in the
`.hpp`. This is also why C++ builds are slow: every file that includes
`<vector>` compiles the vector template again.
:::

## Class template argument deduction

Since C++17 the compiler can often deduce class template arguments from the
constructor:

```cpp-frag
std::vector v{1, 2, 3};          // std::vector<int>
std::pair p{1, 2.5};             // std::pair<int, double>
```

## Templates are how the standard library works

Now you can read the types you've been using: `std::vector<T>`,
`std::unique_ptr<T, Deleter>`, `std::array<T, N>`, `std::span<T>`. And the
"generic algorithm" idea of chapter 14 is just function templates that accept
*iterators* of any type.

## A peek under the hood

Templates are a compile-time code generator. You can see the instantiations:

```sh
g++ -std=c++23 -c ring.cpp && nm -C ring.o | grep RingBuffer
```

You'll see `RingBuffer<int, 4ul>::push(int const&)` and the other members, one set per
`T, N` combination you used. Use 20 different `T`s and you get 20 copies.
This is **code bloat**, the price of zero-cost generics. Rust generics
("monomorphization") and Zig's `comptime` generics make the same trade-off.

## Type aliases

```cpp-frag
using Grid = std::vector<std::vector<int>>;
template <typename T> using Matrix = std::vector<std::vector<T>>;  // alias template
```

`using` replaces C's `typedef` and can be templated.

## Exercises & Projects

### Drills

- Call `max_of(3, 2.5)` and read the deduction error. Fix it two ways.
- Call `max_of` with a struct that has no `<`. Find the "required from here" line.
- Make `RingBuffer<std::string, 3>` and push 4 strings.
- Run `nm -C` on a file that uses `max_of` with three types. Count the instantiations.
- Write `template <typename T> void print_all(const std::vector<T> &v)` and call it with ints and strings.

### Exercises

1. Write `template <typename T> T sum(std::span<const T> xs)` and `average` (returns `double`). Test with `int`, `double`, and your `Rational` from chapter 10 (it should Just Work if `Rational` has `+`).
2. Write `template <typename T> class Stack` backed by `std::vector<T>`, with `push`, `pop` (returns `T`), `top` (returns `const T&`), `empty`.
3. Write `template <typename K, typename V> class FlatMap`: a sorted `std::vector<std::pair<K,V>>` with binary-search `find`, `insert`, `erase`. Benchmark against `std::map` for 1,000 and 1,000,000 elements.
4. Write `template <typename T, std::size_t R, std::size_t C> class Mat` with compile-time dimensions so that multiplying a 2×3 by a 2×3 *fails to compile*.
5. Write `template <typename F> auto time_it(F f)` that calls `f()` and returns elapsed microseconds. Use it on three earlier exercises.

### ⭐ Project: Vec&lt;T&gt; and RingBuffer&lt;T&gt;, your generic toolkit

- **Time:** 1 week.
- **Roadmap:** #5 dslab, now generic. The ring buffer becomes the audio buffer in the chiptune tracker and the event queue in CHIP-8.
- **Teaches:** class templates, raw storage for non-default-constructible types, iterator basics.
- **MVP:**
  - Convert `IntVec` into `template <typename T> class Vec`. All five special members, `noexcept` moves.
  - Elements must *not* be default-constructed in unused capacity: allocate raw storage (`std::allocator<T>` or `::operator new`) and construct elements with `std::construct_at`, destroy with `std::destroy_at`. This is how `std::vector` really works, and the real test of this project.
  - `emplace_back(Args&&...)` using `std::forward` (look up "perfect forwarding"; copy the shape).
  - `RingBuffer<T>` with runtime capacity on top of the same raw-storage technique.
- **Extensions:**
  - A real iterator type so `std::sort(v.begin(), v.end())` works.
  - A `Vec` of a type with a noisy constructor/destructor proves construct/destroy counts match exactly.
- **Done when:**
  - Works with `Vec<std::string>`, `Vec<std::unique_ptr<int>>` (move-only!), and a type with no default constructor.
  - Construction/destruction counter test: counts equal at program end; ASan clean.
  - README explains why `new T[cap]` is wrong for a vector.
