/// Tests of the compiler on the host.
namespace host {
/// @par Satisfies
/// REQ-WS-013 REQ-WS-014
int run();
}

/// @par Satisfies
/// REQ-WS-013 REQ-WS-014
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
/// REQ-WS-001 REQ-WS-002 REQ-WS-003 REQ-WS-004 REQ-WS-012 REQ-WS-013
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
/// REQ-WS-001 REQ-WS-002 REQ-WS-003 REQ-WS-004 REQ-WS-012
bool invalidSources()
{
    for (const char* source : { "", "\xff", "\xc2", "\xed\xa0\x80", "fn", "fn then() -> int { return 1; }",
             "fn if() -> int {}", "fn a() -> nope {}", "fn f(a: [int]) -> bool { return a == a; }" }) {
        if (!rejected(source))
            return false;
    }
    for (const char* statement : { "return 01;", "return 2147483648;", "return f();", "return x;", "return false;",
             "return \"\\q\";", "return \"bad", "x = 2;", "return 0; return 1;", "let x=1; let x=2;", "for i in 1 {}", "if true {return 1;}" }) {
        if (!rejected(string("fn f() -> int {") + statement + "}"))
            return false;
    }
    return true;
}

/// @par Satisfies
/// REQ-WS-001 REQ-WS-005 REQ-WS-006 REQ-WS-010 REQ-WS-012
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
/// REQ-WS-013 REQ-WS-014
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
    char missing[] { "examples/cart.wsp/missing" };
    char cart[] { "examples/cart.wsp" };
    char* invalid[] = { command, missing, nullptr };
    char* valid[] = { command, cart, nullptr };
    if ((warspiteCommand(1, invalid) != 2) || (warspiteCommand(2, invalid) != 1))
        return 1;
    return warspiteCommand(2, valid);
}
}
