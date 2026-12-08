#include <print>

// MAX_MEMORY, MAX_BUFFER and NO_MALLOC come from ./constraints (passed as -D flags).

int main()
{
    std::println("{{name}}: memory budget {} bytes, buffers up to {} bytes", MAX_MEMORY, MAX_BUFFER);
}
