#include "words.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
  assert(MAX_BUFFER <= MAX_MEMORY);
  assert(count_words("hello world") == 2);
  assert(count_words("  one   two  three ") == 3);
  assert(count_words("") == 0);
  assert(count_words("   ") == 0);

  puts("all tests passed");
  return 0;
}
