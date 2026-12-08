#include <stdio.h>

// MAX_MEMORY, MAX_BUFFER and NO_MALLOC come from ./constraints (passed as -D flags).

int main(void) {
  printf("{{name}}: memory budget %lld bytes, buffers up to %lld bytes\n",
         (long long)MAX_MEMORY, (long long)MAX_BUFFER);
  return 0;
}
