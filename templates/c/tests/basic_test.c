#include <assert.h>
#include <stdio.h>

// `play test` builds every .c file in the project except main.c, plus the files
// in tests/, so put code under test in its own .c/.h pair and include the .h.

int main(void) {
  assert(MAX_BUFFER <= MAX_MEMORY);
  puts("all tests passed");
  return 0;
}
