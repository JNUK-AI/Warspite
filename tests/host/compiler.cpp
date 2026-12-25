/// Tests of the compiler on the host.
namespace host {
/// @par Satisfies
/// REQ-WS-001-016 REQ-WS-001-017
int run();
}

/// @par Satisfies
/// REQ-WS-001-016 REQ-WS-001-017
int main()
{
    return host::run();
}

// Use the production translation unit with a separate test entry.
#define main warspiteCommand
#include "../../src/compiler/main.cpp"

/// Tests of the compiler on the host.
namespace host {

/// @par Satisfies
/// REQ-WS-001-002 REQ-WS-001-006 REQ-WS-001-008 REQ-WS-001-007 REQ-WS-001-005 REQ-WS-001-016 REQ-WS-001-018
bool rejected(const string& source)
{
    try {
        Compiler { }.compile(source);
    } catch (const std::runtime_error&) {
        return true;
    }
    return false;
}

/// @par Satisfies
/// REQ-WS-001-002 REQ-WS-001-006 REQ-WS-001-008 REQ-WS-001-007 REQ-WS-001-005 REQ-WS-001-018
bool invalidSources()
{
    for (const char* source : { "", "\xff", "\xc2", "\xed\xa0\x80", "fn", "fn then() -> int { return 1; }",
             "fn if() -> int {}", "fn a() -> nope {}", "fn f(a: [int]) -> bool { return a == a; }",
             "fn p(x: int) -> int { x = 2; return x; }",
             "fn l(xs: [int]) -> int { for x in xs { x = 1; } return 0; }" }) {
        if (!rejected(source))
            return false;
    }
    for (const char* statement : { "return 01;", "return 2147483648;", "return f();", "return x;", "return false;",
             "return \"\\q\";", "return \"bad", "x = 2;", "let x=1; x=2; return x;", "return 0; return 1;", "let x=1; let x=2;", "for i in 1 {}", "if true {return 1;}" }) {
        if (!rejected(string("fn f() -> int {") + statement + "}"))
            return false;
    }
    return true;
}

/// @par Satisfies
/// REQ-WS-001-002 REQ-WS-001-009 REQ-WS-001-011 REQ-WS-001-014 REQ-WS-001-005
bool validSources()
{
    const string source = "// line\r\nfn sum(x: int, y: int) -> int {return x+y;}\r"
                          "fn a_1(items: [int]) -> int {var n=0; for i in items {n=sum(i,n);} return -n;}"
                          "fn b(x: bool) -> bool {let y=!x; return y && false || (1 != 2);}"
                          "fn c(t: text) -> text {if t==\"é\" {return \"😀\";} else {return \"a\\nb\";}}";
    const string module = Compiler { }.compile(source);
    return module.contains("export { $$a_1 as a_1 };") && (module == Compiler { }.compile(source));
}

/// @par Satisfies
/// REQ-WS-001-016 REQ-WS-001-017
int run()
{
    if (!invalidSources() || !validSources())
        return 1;
    const string prefix = "fn f() -> int {return ";
    if (rejected(prefix + string(127, '-') + "1;}") || !rejected(prefix + string(128, '-') + "1;}"))
        return 1;
    string blocks = "fn f() -> int {";
    for (unsigned int i = 0; i < 127; ++i)
        blocks += "if true {";
    if (rejected(blocks + string(127, '}') + "return 1;}"))
        return 1;
    if (!rejected(blocks + "if true {}" + string(127, '}') + "return 1;}"))
        return 1;
    char command[] { "warspite" };
    char missing[] { "examples/cart.ws/missing" };
    char cart[] { "examples/cart.ws" };
    char* invalid[] = { command, missing, nullptr };
    char* valid[] = { command, cart, nullptr };
    if ((warspiteCommand(1, invalid) != 2) || (warspiteCommand(2, invalid) != 1))
        return 1;
    return warspiteCommand(2, valid);
}
}
