#include "words.hpp"
#include <print>

// MAX_MEMORY, MAX_BUFFER and NO_MALLOC come from ./constraints (passed as -D flags).

int main(int argc, char **argv)
{
    const std::string_view text = argc > 1 ? argv[1] : "hello world";
    std::println("words: {}", count_words(text));
    std::println("{{name}}: memory budget {} bytes, buffers up to {} bytes", MAX_MEMORY, MAX_BUFFER);
}
