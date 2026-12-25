#include <cstdlib>
#define main warspiteCommand
#include "../../src/compiler/main.cpp"

/// Tests of arbitrary input.
namespace fuzz {

/// @par Satisfies
/// REQ-WS-001-002 REQ-WS-001-006 REQ-WS-001-008 REQ-WS-001-007 REQ-WS-001-014 REQ-WS-001-005 REQ-WS-001-016 REQ-WS-001-018
string translate(const string& source)
{
    try {
        return Compiler { }.compile(source);
    } catch (const std::runtime_error&) {
        return { };
    }
}

/// @par Satisfies
/// REQ-WS-001-002 REQ-WS-001-014 REQ-WS-001-005 REQ-WS-001-016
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
