#include "words.hpp"
#include <cassert>
#include <print>

int main()
{
    static_assert(MAX_BUFFER <= MAX_MEMORY);
    assert(count_words("hello world") == 2);
    assert(count_words("  one   two  three ") == 3);
    assert(count_words("") == 0);
    assert(count_words("   ") == 0);

    std::println("all tests passed");
}
