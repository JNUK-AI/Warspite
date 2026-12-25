#include <cstdlib>
#define main warspiteCommand
#include "../../src/compiler/main.cpp"

/// Tests of arbitrary input.
namespace fuzz {

/// @par Satisfies
/// REQ-WS-001 REQ-WS-002 REQ-WS-003 REQ-WS-004 REQ-WS-010 REQ-WS-012 REQ-WS-013
string translate(const string& source)
{
    try {
        return Compiler { }.compile(source);
    } catch (const std::runtime_error&) {
        return { };
    }
}

/// @par Satisfies
/// REQ-WS-001 REQ-WS-010 REQ-WS-012 REQ-WS-013
extern "C" int LLVMFuzzerTestOneInput(const uint8_t* data, size_t size)
{
    if (size == 0)
        return 0;
    const string input(data, data + size);
    if (translate(input) != translate(input))
        std::abort();
    const string expression = "fn f() -> int {return " + input + ";}";
    if (translate(expression) != translate(expression))
        std::abort();
    return 0;
}
}
