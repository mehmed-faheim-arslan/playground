#pragma once

#include <cstddef>
#include <string_view>

// Count runs of non-space characters.
std::size_t count_words(std::string_view text);
