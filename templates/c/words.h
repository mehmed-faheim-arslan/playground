#ifndef WORDS_H
#define WORDS_H

#include <stddef.h>

// Count runs of non-space characters in a null-terminated string.
size_t count_words(const char *text);

#endif
