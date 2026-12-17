#include "words.hpp"

std::size_t count_words(std::string_view text)
{
    std::size_t count = 0;
    bool in_word = false;
    for (char ch : text) {
        if (ch == ' ') {
            in_word = false;
        } else if (!in_word) {
            ++count;
            in_word = true;
        }
    }
    return count;
}
