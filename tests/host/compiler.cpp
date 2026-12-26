/// Tests of the compiler on the host.
namespace host {
/// @par Satisfies
/// REQ-WS-001-033 REQ-WS-001-066 REQ-WS-001-052 REQ-WS-001-017
int run();
}

/// @par Satisfies
/// REQ-WS-001-033 REQ-WS-001-066 REQ-WS-001-052 REQ-WS-001-017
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
/// REQ-WS-001-019 REQ-WS-001-054 REQ-WS-001-056 REQ-WS-001-024 REQ-WS-001-053 REQ-WS-001-033 REQ-WS-001-055
bool rejected(const std::string& source)
{
    try {
        compiler::Compiler { }.compile(source);
    } catch (const std::runtime_error&) {
        return true;
    }
    return false;
}

/// @par Satisfies
/// REQ-WS-001-019 REQ-WS-001-054 REQ-WS-001-056 REQ-WS-001-024 REQ-WS-001-053 REQ-WS-001-055
bool allRejected(const std::vector<const char*>& cases)
{
    for (const char* source : cases) {
        if (!rejected(source)) {
            return false;
        }
    }
    return true;
}

/// @par Satisfies
/// REQ-WS-001-019 REQ-WS-001-054 REQ-WS-001-056 REQ-WS-001-024 REQ-WS-001-053 REQ-WS-001-055
bool invalidSources()
{
    return allRejected({ "", "\xff", "\xc2", "\xed\xa0\x80", "\xe0\x80\x80", "\xf0\x80\x80\x80", "\xf4\x90\x80\x80",
        "\xef\xbb\xbf"
        "fn f() -> int { return 0; }",
        "fn", "fn then() -> int { return 1; }", "fn if() -> int {}", "fn i64() -> int { return 0; }",
        "fn a() -> nope {}", "fn f(a: [f64]) -> bool { return a == a; }",
        "fn p(x: int) -> int { x = 2; return x; }",
        "fn l(xs: [int]) -> int { for x in xs { x = 1; } return 0; }",
        "record Empty {} fn f() -> int { return 0; }",
        "record Then { then: int } fn f() -> int { return 0; }",
        "record Option { x: int } fn f() -> int { return 0; }",
        "record A { b: B } record B { a: A } fn f() -> int { return 0; }",
        "record P { a: int } fn f(p: P) -> int { p.a = 1; return p.a; }",
        "union Empty {} fn f() -> int { return 0; }",
        "union U { A, A } fn f() -> int { return 0; }",
        "union U { A } fn f() -> U { return U::A(1); }",
        "union U { A(int) } fn f() -> U { return U::A; }",
        "fn f() -> Option<int> { return Option::None; }",
        "fn f() -> Result<int, text> { return Result::Ok(1); }" });
}

/// @par Satisfies
/// REQ-WS-001-053 REQ-WS-001-054 REQ-WS-001-055 REQ-WS-001-067 REQ-WS-001-068 REQ-WS-001-069
bool invalidCapabilities()
{
    return allRejected({ "fn capability() -> int { return 0; }",
        "capability Empty {} fn f() -> int { return 0; }",
        "capability Bad { fn then() -> int; } fn f() -> int { return 0; }",
        "capability C { fn a() -> int; fn a() -> int; } fn f() -> int { return 0; }",
        "capability Option { fn a() -> int; } fn f() -> int { return 0; }",
        "capability C { fn a(x: int, x: int) -> int; } fn f() -> int { return 0; }",
        "capability C { fn a() -> int; } record R { c: C } fn f() -> int { return 0; }",
        "capability C { fn a() -> int; } fn f(c: C) -> int { let x = c; return 0; }",
        "capability C { fn a() -> int; } fn f(c: C) -> int { return c.a; }",
        "capability C { fn a() -> int; } fn f(c: C) -> C { return c; }",
        "capability C { fn a() -> int; } fn g(c: C) -> int { return c.a(); } fn f(c: C) -> int { return g((c)); }",
        "capability C { fn a() -> int; } fn f(c: C) -> int { c.a(); return 0; }",
        "capability C { fn a() -> int; } fn f(c: C) -> int { return c.missing(); }",
        "capability C { fn a(x: int) -> int; } fn f(c: C) -> int { return c.a(true); }",
        "capability C { fn a() -> int; } capability D { fn a() -> int; } fn g(c: C) -> int { return c.a(); } fn f(d: D) -> int { return g(d); }",
        "capability C { fn a() -> int; } fn f() -> int { return 0; } fn g(c: C) -> int { return f(c); }",
        "capability C { fn a() -> int; } fn g(c: C) -> int { return c.a(); } fn f(x: int) -> int { return g(x); }",
        "record R { a: int } fn f(r: R) -> int { return r.a(); }",
        "record R { a: int } fn f(r: R) -> int { return r.a.b; }",
        "capability C { fn a() -> int; } fn f(x: int) -> int { return x.a(); }",
        "fn f() -> int { return unknown.a(); }" });
}

/// @par Satisfies
/// REQ-WS-001-019 REQ-WS-001-054 REQ-WS-001-056 REQ-WS-001-024 REQ-WS-001-053 REQ-WS-001-055
bool invalidStatements()
{
    for (const char* statement : { "return 01;", "return 2147483648;", "return 01i64;", "return 9223372036854775808i64;",
             "return 01.5;", "return 1.0e;", "return 1.0e+;", "return 42i32;", "return f();", "return x;", "return false;",
             "return \"\\q\";", "return \"bad", "return \"\\", "x = 2;", "let x=1; x=2; return x;",
             "return 0; return 1;", "let x=1; let x=2;", "for i in 1 {}", "if true {return 1;}",
             "return Int::nope(1);", "return Option<int>::Missing;" }) {
        if (!rejected(std::string("fn f() -> int {") + statement + "}")) {
            return false;
        }
    }
    return true;
}

/// @par Satisfies
/// REQ-WS-001-056 REQ-WS-001-064 REQ-WS-001-065 REQ-WS-001-050
bool invalidTypeCases()
{
    return allRejected({ "fn f(a: f64, b: f64) -> bool { return a == b; }",
        "fn f(a: f64, b: f64) -> f64 { return a % b; }",
        "fn f(a: f64) -> f64 { return 1.0e309; }",
        "fn f(a: f64) -> f64 { return 1.e2; }",
        "fn f(a: f64) -> f64 { return 1.0e999999999999999999999; }",
        "fn f(a: int, b: i64) -> i64 { return a + b; }",
        "fn f(a: bool, b: bool) -> bool { return a < b; }",
        "fn f(a: text, b: text) -> text { return a + b; }",
        "fn f(a: bool) -> bool { return -a; }",
        "record P { a: int, b: int } fn f() -> P { return P { a: 1 }; }",
        "record P { a: int } fn f(p: P) -> int { return p.missing; }",
        "fn f(o: Option<int>) -> int { match o { Option::Some(v) { return v; } } }",
        "fn f(o: Option<int>) -> int { match o { Option::Some(v) { return v; } Option::None { return 0; } else { return 1; } } }",
        "fn f(o: Option<int>) -> int { match o { Option::Some(v) { return v; } Option::Some(w) { return w; } } }",
        "fn f(o: Option<int>) -> int { match o { Option::None(v) { return 0; } } }",
        "fn f(o: Option<int>) -> int { match o { Option::Some { return 0; } } }",
        "fn f(o: Option<int>) -> int { match o { else { return 0; } } }",
        "fn f(o: Option<int>) -> int { match o { Option::Some(v) { return v; } else { return 0; } Option::None { return 1; } } }",
        "fn f(o: Option<int>) -> int { match o { Result::Ok(v) { return v; } } }",
        "fn f() -> int { match 1 { Option::None { return 0; } } }",
        "fn f() -> Option<int> { return Int::from_i64(1i64); }" });
}

/// @par Satisfies
/// REQ-WS-001-020 REQ-WS-001-026 REQ-WS-001-057 REQ-WS-001-060 REQ-WS-001-053 REQ-WS-001-064
bool validSources()
{
    const std::string source = "// line\r\nrecord Pair { a: i64, b: f64, }\r"
                               "union Choice { One(Pair), None, }\r"
                               "fn near(x: int) -> int { return x; }\r"
                               "fn m0() -> int { return 42; }\r"
                               "fn sum(x: int, y: int) -> int { return (x + y) / 1 + (x % 1); }\r"
                               "fn a_1(items: [int]) -> int { var n = 0; for i in items { n = sum(i, n); } return -n; }\r"
                               "fn b(x: bool) -> bool { let y = !x; return y && false || (1 != 2); }\r"
                               "fn c(t: text) -> text { if t == \"é\" { return \"😀\"; } else { return \"a\\nb\"; } }\r"
                               "fn nums(x: int, y: i64, z: f64) -> f64 {\r"
                               "  let a_val = I64::from_int(x) + y - (-y) * 2i64 / 2i64 % 3i64;\r"
                               "  let b_val = Int::from_i64(a_val) + Int::trunc_f64(z) + Int::floor_f64(z) + Int::ceil_f64(z) + Int::round_f64(z);\r"
                               "  let c_val = I64::trunc_f64(z) + I64::floor_f64(z) + I64::ceil_f64(z) + I64::round_f64(z);\r"
                               "  let d_val = F64::from_int(b_val) + F64::from_i64(c_val) + F64::abs(-z) + 1.0e-400;\r"
                               "  if F64::near(d_val, 0.0, 1.0) && (d_val >= 0.0) { return d_val; } else { return -d_val; }\r"
                               "}\r"
                               "fn wrap(r: Result<Option<Choice>, text>) -> i64 {\r"
                               "  let p = Pair { b: 2.5, a: 1i64 };\r"
                               "  let q = Pair { a: 1i64, b: 2.5 };\r"
                               "  let v = Choice::One(p);\r"
                               "  let o = Option<Choice>::Some(v);\r"
                               "  let x = Result<Option<Choice>, text>::Ok(o);\r"
                               "  let y = Result<Option<Choice>, text>::Err(\"e\");\r"
                               "  let n = Option<Choice>::None;\r"
                               "  match r {\r"
                               "    Result::Ok(opt) { match opt { Option::Some(ch) { match ch { Choice::One(pair) { return pair.a + I64::from_int(m0() + near(1)); } else { return q.a; } } } Option::None { return 0i64; } } }\r"
                               "    Result::Err(msg) { return 0i64; }\r"
                               "  }\r"
                               "}";
    const std::string module = compiler::Compiler { }.compile(source);
    return module.contains("export { $$a_1 as a_1 };") && module.contains("function $Near(") && module.contains("const $M0 = _r;") && (module == compiler::Compiler { }.compile(source));
}

/// @par Satisfies
/// REQ-WS-001-067 REQ-WS-001-082 REQ-WS-001-069 REQ-WS-001-070
bool validCapabilities()
{
    const std::string source = "record Pair { a: i64, b: f64 }\n"
                               "capability Clock { fn now_ms() -> i64; fn snap(snap: int, then: int) -> Pair; }\n"
                               "capability Store { fn ping() -> int; fn put(k: text, v: int) -> int; }\n"
                               "fn zero_pure() -> int { return 1; }\n"
                               "fn pair_caps(a: Store, b: Store) -> int { return a.ping() + b.put(\"k\", zero_pure()); }\n"
                               "fn use_caps(c: Clock, s: Store) -> i64 { let t = c.now_ms(); let p = c.snap(pair_caps(s, s), 2); return t + p.a; }";
    const std::string module = compiler::Compiler { }.compile(source);
    return module.contains("const $Caps = {") && module.contains("function $CallCap(") && module.contains("Object.create(null)");
}

/// @par Satisfies
/// REQ-WS-001-083 REQ-WS-001-084 REQ-WS-001-085 REQ-WS-001-071
bool invalidCollections()
{
    const std::string deep = std::string(127, '[') + "int" + std::string(127, ']');
    return allRejected({
               "record List { x: int } fn f() -> int { return 1; }",
               "fn f() -> int { let x = List { a: 1 }; return 0; }",
               "fn f() -> int { let x = Text { a: 1 }; return 0; }",
               "fn f() -> int { return List::Variant; }",
               "fn f() -> [int] { return []; }",
               "fn f() -> [int] { return List::empty(); }",
               "fn f() -> [int] { return List<int>::empty; }",
               "fn f() -> [int] { return List<int>::nope(); }",
               "fn f() -> int { return List::len(); }",
               "fn f() -> int { return List::len(42); }",
               "fn f() -> [int] { return [1, 2.0]; }",
               "fn f() -> text { return \"a\" + \"b\"; }",
               "fn f(a: [f64], b: [f64]) -> bool { return a == b; }",
               "record R { v: f64 } fn f(a: Option<R>, b: Option<R>) -> bool { return a == b; }",
           })
        && rejected("fn f() -> int { let x = Option<" + deep + ">::None; return 0; }")
        && rejected("fn f(x: " + deep + ") -> int { let y = [x]; return 0; }")
        && rejected("fn f(x: " + deep + ") -> int { let y = List::slice(x, 0, 0); return 0; }");
}

/// @par Satisfies
/// REQ-WS-001-083 REQ-WS-001-084 REQ-WS-001-085 REQ-WS-001-086
bool validCollections()
{
    std::string dag = "record R0 { a: int, b: int }\n";
    for (int i = 1; i <= 40; ++i) {
        const std::string prev = "R" + std::to_string(i - 1);
        dag += "record R" + std::to_string(i) + " { a: " + prev + ", b: " + prev + " }\n";
    }
    dag += "union TokenKind { List, Text }\n"
           "fn same(x: R40, y: R40) -> bool { return x == y; }\n"
           "fn ops(s: text) -> Option<[int]> { let e = List<int>::empty(); let xs = [Text::len(s), 1,]; let ys = List::push(xs, 2); let zs = List::concat(e, ys); let ok = List::is_empty(zs); let h = List::get(zs, 0); return List::slice(zs, 0, List::len(zs)); }\n"
           "fn euro() -> text { return \"\xe2\x82\xac\"; }";
    const std::string module = compiler::Compiler { }.compile(dag);
    return module.contains("function $ChargeN(") && module.contains("function $Eq(") && module.contains("function $text(");
}

/// @par Satisfies
/// REQ-WS-001-033 REQ-WS-001-081 REQ-WS-001-071
bool checkDepthLimits()
{
    const std::string prefix = "fn f() -> int { return ";
    if (rejected(prefix + std::string(127, '-') + "1;}") || !rejected(prefix + std::string(128, '-') + "1;}")) {
        return false;
    }
    const std::string matchOk = "fn f(o: Option<int>) -> int { match " + std::string(127, '(') + "o" + std::string(127, ')') + " { Option::Some(v) { return v; } Option::None { return 0; } } }";
    const std::string matchBad = "fn f(o: Option<int>) -> int { match " + std::string(128, '(') + "o" + std::string(128, ')') + " { Option::Some(v) { return v; } Option::None { return 0; } } }";
    if (rejected(matchOk) || !rejected(matchBad)) {
        return false;
    }
    const std::string capZeroOk = "capability Clock { fn now_ms() -> i64; } fn f(c: Clock) -> i64 { return " + std::string(127, '(') + "c.now_ms()" + std::string(127, ')') + "; }";
    const std::string capZeroBad = "capability Clock { fn now_ms() -> i64; } fn f(c: Clock) -> i64 { return " + std::string(128, '(') + "c.now_ms()" + std::string(128, ')') + "; }";
    if (rejected(capZeroOk) || !rejected(capZeroBad)) {
        return false;
    }
    const std::string deepTypeOk = "fn f(x: " + std::string(127, '[') + "int" + std::string(127, ']') + ") -> int { return 0; }";
    const std::string deepTypeBad = "fn f(x: " + std::string(128, '[') + "int" + std::string(128, ']') + ") -> int { return 0; }";
    if (rejected(deepTypeOk) || !rejected(deepTypeBad)) {
        return false;
    }
    std::string blocks = "fn f() -> int {";
    for (unsigned int i = 0; i < 127; ++i) {
        blocks += "if true {";
    }
    if (rejected(blocks + std::string(127, '}') + "return 1;}")) {
        return false;
    }
    return rejected(blocks + "if true {}" + std::string(127, '}') + "return 1;}");
}

/// @par Satisfies
/// REQ-WS-001-017
bool checkCli()
{
    char command[] { "warspite" };
    char missing[] { "examples/cart.ws/missing" };
    char cart[] { "examples/cart.ws" };
    char* invalid[] = { command, missing, nullptr };
    char* valid[] = { command, cart, nullptr };
    if ((warspiteCommand(1, invalid) != 2) || (warspiteCommand(2, invalid) != 1)) {
        return false;
    }
    return warspiteCommand(2, valid) == 0;
}

/// @par Satisfies
/// REQ-WS-001-033 REQ-WS-001-081 REQ-WS-001-071 REQ-WS-001-017
int run()
{
    if (!invalidSources() || !invalidCapabilities() || !invalidStatements() || !invalidTypeCases() || !invalidCollections()) {
        return 1;
    }
    if (!validSources() || !validCapabilities() || !validCollections()) {
        return 1;
    }
    return (checkDepthLimits() && checkCli()) ? 0 : 1;
}
}
