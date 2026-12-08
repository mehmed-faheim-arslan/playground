#include <print>

// `play test` builds every .cpp file in the project except main.cpp, plus the
// files in tests/, under the sanitizers. Put code under test in its own
// .hpp/.cpp pair and include the .hpp.

int main()
{
    static_assert(MAX_BUFFER <= MAX_MEMORY);
    std::println("all tests passed");
}
