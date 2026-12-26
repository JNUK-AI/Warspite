/// Tests of the compiler on the host.
namespace host {
/// @par Satisfies
/// REQ-WS-001-033 REQ-WS-001-081 REQ-WS-001-089 REQ-WS-001-110
int run();
}

/// @par Satisfies
/// REQ-WS-001-033 REQ-WS-001-081 REQ-WS-001-089 REQ-WS-001-110
int main()
{
    return host::run();
}

// Use the production translation unit with a separate test entry.
#define main warspiteCommand
#include "../../src/compiler/main.cpp"
#include "vm_verifier.hpp"
#include <sstream>

/// Tests of the compiler on the host.
namespace host {

using compiler::StringMap;

/// @par Satisfies
/// REQ-WS-001-019 REQ-WS-001-091 REQ-WS-001-092 REQ-WS-001-024 REQ-WS-001-105 REQ-WS-001-033 REQ-WS-001-055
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
/// REQ-WS-001-019 REQ-WS-001-091 REQ-WS-001-092 REQ-WS-001-024 REQ-WS-001-105 REQ-WS-001-055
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
/// REQ-WS-001-019 REQ-WS-001-091 REQ-WS-001-092 REQ-WS-001-024 REQ-WS-001-105 REQ-WS-001-055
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
/// REQ-WS-001-105 REQ-WS-001-091 REQ-WS-001-055 REQ-WS-001-067 REQ-WS-001-098 REQ-WS-001-069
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
/// REQ-WS-001-019 REQ-WS-001-091 REQ-WS-001-092 REQ-WS-001-024 REQ-WS-001-105 REQ-WS-001-055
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
/// REQ-WS-001-092 REQ-WS-001-064 REQ-WS-001-097 REQ-WS-001-050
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
/// REQ-WS-001-020 REQ-WS-001-026 REQ-WS-001-090 REQ-WS-001-092 REQ-WS-001-105 REQ-WS-001-064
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
/// REQ-WS-001-067 REQ-WS-001-098 REQ-WS-001-069 REQ-WS-001-109
bool validCapabilities()
{
    const std::string source = "record Pair { a: i64, b: f64 }\n"
                               "capability Clock { fn now_ms() -> i64; fn snap(snap: int, then: int) -> Pair; }\n"
                               "capability Store { fn ping() -> int; fn put(k: text, v: int) -> int; fn send(bs: bytes, n: int) -> bytes; }\n"
                               "fn zero_pure() -> int { return 1; }\n"
                               "fn pair_caps(a: Store, b: Store) -> int { return a.ping() + b.put(\"k\", zero_pure()); }\n"
                               "fn use_caps(c: Clock, s: Store) -> i64 { let t = c.now_ms(); let p = c.snap(pair_caps(s, s), 2); let r = s.send(Bytes::empty(), 1); return t + p.a + I64::from_int(Bytes::len(r)); }";
    const std::string module = compiler::Compiler { }.compile(source);
    return module.contains("const $Caps = {") && module.contains("function $CallCap(") && module.contains("Object.create(null)");
}

/// @par Satisfies
/// REQ-WS-001-099 REQ-WS-001-084 REQ-WS-001-100 REQ-WS-001-089 REQ-WS-001-102 REQ-WS-001-103
bool invalidCollections()
{
    const std::string deep = std::string(127, '[') + "int" + std::string(127, ']');
    return allRejected({
               "record List { x: int } fn f() -> int { return 1; }",
               "record Bytes { x: int } fn f() -> int { return 1; }",
               "record Map { x: int } fn f() -> int { return 1; }",
               "fn bytes() -> int { return 0; }",
               "fn f() -> int { let x = List { a: 1 }; return 0; }",
               "fn f() -> int { let x = Text { a: 1 }; return 0; }",
               "fn f() -> int { let x = Bytes { a: 1 }; return 0; }",
               "fn f() -> int { let x = Map { a: 1 }; return 0; }",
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
               "fn f() -> bytes { return Bytes::empty; }",
               "fn f() -> bytes { return Bytes::empty(1); }",
               "fn f() -> bytes { return Bytes::nope(); }",
               "fn f() -> Option<bytes> { return Bytes::from_list(); }",
               "fn f() -> bytes { return Bytes<int>::empty(); }",
               "fn f() -> Map<int, int> { return Map::empty(); }",
               "fn f() -> Map<int, int> { return Map<int, int>::empty; }",
               "fn f() -> Map<int, int> { return Map<int, int>::nope(); }",
               "fn f() -> int { return Map::len(); }",
               "fn f() -> int { return Map::len(42); }",
               "fn f(m: Map<int, int, int>) -> int { return 0; }",
               "fn f(m: Option<Map<f64, int>>) -> int { return 0; }",
               "fn f(m: [Map<[int], int>]) -> int { return 0; }",
               "fn f(m: Map<int, f64>) -> bool { return m == m; }",
               "capability C { fn a() -> int; } fn f(m: Map<int, C>) -> int { return 0; }",
               "capability C { fn a() -> int; } fn f(m: Map<C, int>) -> int { return 0; }",
           })
        && rejected("fn f() -> int { let x = Option<" + deep + ">::None; return 0; }")
        && rejected("fn f() -> int { let x = Map<int, " + deep + ">::empty(); return 0; }")
        && rejected("fn f(x: " + deep + ") -> int { let y = [x]; return 0; }")
        && rejected("fn f(x: " + deep + ") -> int { let y = List::slice(x, 0, 0); return 0; }");
}

/// @par Satisfies
/// REQ-WS-001-099 REQ-WS-001-084 REQ-WS-001-100 REQ-WS-001-101 REQ-WS-001-102 REQ-WS-001-103 REQ-WS-001-104
bool validCollections()
{
    std::string dag = "record R0 { a: int, b: bytes, m: Map<int, text> }\n";
    for (int i = 1; i <= 40; ++i) {
        const std::string prev = "R" + std::to_string(i - 1);
        dag += "record R" + std::to_string(i) + " { a: " + prev + ", b: " + prev + " }\n";
    }
    dag += "union TokenKind { List, Text, Bytes, Map }\n"
           "fn same(x: R40, y: R40) -> bool { return x == y; }\n"
           "fn ops(s: text) -> Option<[int]> { let e = List<int>::empty(); let xs = [Text::len(s), 1,]; let ys = List::push(xs, 2); let zs = List::concat(e, ys); let ok = List::is_empty(zs); let h = List::get(zs, 0); return List::slice(zs, 0, List::len(zs)); }\n"
           "fn bops(s: text) -> Option<text> { let e = Bytes::empty(); let bp = Bytes::push(e, 65); let bl = Bytes::from_list([65, 66]); let n = Bytes::len(e) + List::len(Bytes::to_list(e)); let empty = Bytes::is_empty(e); let g = Bytes::get(e, 0); let sl = Bytes::slice(e, 0, 0); let u = Bytes::from_utf8(s); let c = Bytes::concat(e, e); return Bytes::to_utf8(c); }\n"
           "fn mops(m: Map<int, bytes>) -> bool { let e = Map<int, bytes>::empty(); let m1 = Map::set(e, 1, Bytes::empty()); let m2 = Map::remove(m1, 2); let h = Map::contains_key(m2, 1); let g = Map::get(m2, 1); let ks = Map::keys(m2); let vs = Map::values(m2); let n = Map::len(m2); let em = Map::is_empty(e); return (m == m2) && h && em; }\n"
           "fn euro() -> text { return \"\xe2\x82\xac\"; }";
    const std::string module = compiler::Compiler { }.compile(dag);
    return module.contains("function $ChargeN(") && module.contains("function $Eq(") && module.contains("function $text(")
        && module.contains("function $CheckBytes(") && module.contains("function $CheckMap(") && module.contains("function $Out(");
}

/// @par Satisfies
/// REQ-WS-001-033 REQ-WS-001-081 REQ-WS-001-089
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

/// Verify bytecode encoding, negative-zero rejection, and verifier soundness.
/// @par Satisfies
/// REQ-WS-001-111 REQ-WS-001-112 REQ-WS-001-113 REQ-WS-001-114 REQ-WS-001-115
/// REQ-WS-001-116 REQ-WS-001-117 REQ-WS-001-118 REQ-WS-001-119
bool checkBytecodeVerifier()
{
    const std::string src = "record Inner { x: int, y: int }\n"
                            "record Outer { a: int, b: Inner }\n"
                            "union U { A(int), B }\n"
                            "capability C { fn ping(v: int) -> int; }\n"
                            "fn f(c0: C, c1: C, c2: C, c3: C, c4: C, c5: C, u: U, v: int) -> int {\n"
                            "  let o = Outer { b: Inner { y: c5.ping(v), x: c0.ping(v) }, a: 1 };\n"
                            "  match u { U::A(x) { return x + o.a; } U::B { return o.b.x; } }\n"
                            "}\n"
                            "fn z() -> f64 { return -0.0; }\n";
    const std::string bc = compiler::Compiler { }.compileBytecode(src);
    if (bc.size() < 8U) {
        return false;
    }
    compiler::BcModule mod;
    std::string err;
    if (!compiler::decodeBytecodeModule(bc, mod, err) || !compiler::verifyBytecodeModule(mod, err)) {
        return false;
    }
    if (compiler::encodeBytecodeModule(mod) != bc) {
        return false;
    }
    std::string badMagic = bc;
    badMagic[0] = 'X';
    if (compiler::decodeBytecodeModule(badMagic, mod, err)) {
        return false;
    }
    std::string trailing = bc;
    trailing.push_back('\0');
    if (compiler::decodeBytecodeModule(trailing, mod, err)) {
        return false;
    }
    std::string badVer = bc;
    badVer[4] = '\2';
    if (compiler::decodeBytecodeModule(badVer, mod, err)) {
        return false;
    }
    return true;
}

/// Verify virtual machine execution, boundary ordering, and JSON runner.
/// @par Satisfies
/// REQ-WS-001-120 REQ-WS-001-121 REQ-WS-001-122 REQ-WS-001-123 REQ-WS-001-124
/// REQ-WS-001-125 REQ-WS-001-126 REQ-WS-001-127 REQ-WS-001-128 REQ-WS-001-129
/// REQ-WS-001-130 REQ-WS-001-131
bool checkVmAndStdio()
{
    const std::string src = "fn add(a: int, b: int) -> int { return a + b; }\n"
                            "fn id_b(x: bytes) -> bytes { return x; }\n"
                            "fn id_u(x: Option<bytes>) -> Option<bytes> { return x; }\n"
                            "fn id_m(m: Map<bytes, int>) -> Map<bytes, int> { return m; }\n"
                            "fn rne(x: f64) -> int { return Int::round_f64(x); }\n";
    const std::string bc = compiler::Compiler { }.compileBytecode(src);
    compiler::BcModule mod;
    std::string err;
    if (!compiler::decodeBytecodeModule(bc, mod, err) || !compiler::verifyBytecodeModule(mod, err)) {
        return false;
    }
    compiler::VmInstance vm(mod);
    const std::vector<compiler::HostValue> args {
        compiler::makeHostInt(20), compiler::makeHostInt(22)
    };
    const compiler::VmOutcome ok = vm.invoke("add", args);
    if (!std::get<0>(ok.result) || (std::get<1>(std::get<2>(ok.result).storage()) != 42)) {
        return false;
    }
    const std::vector<compiler::HostValue> bad {
        compiler::makeHostInt(2147483647), compiler::makeHostInt(1)
    };
    const compiler::VmOutcome ov = vm.invoke("add", bad);
    if (std::get<0>(ov.result) || (std::get<1>(ov.result) != "range_error")) {
        return false;
    }
    std::string outJson;
    std::string runErr;
    if (compiler::runVmStdio(R"({"bc_hex":"00","calls":[]})", false, true, outJson, runErr) != 1) {
        return false;
    }
    std::string deep(260U, '[');
    deep.append(260U, ']');
    if (compiler::runVmStdio(deep, false, true, outJson, runErr) != 1) {
        return false;
    }
    return true;
}

/// @par Satisfies
/// REQ-WS-001-110
bool checkCli()
{
    char command[] { "warspite" };
    char missing[] { "examples/cart.ws/missing" };
    char cart[] { "examples/cart.ws" };
    char targetBc[] { "--target=bc" };
    char* invalid[] { command, missing, nullptr };
    char* valid[] { command, cart, nullptr };
    char* bcArgs[] { command, targetBc, cart, nullptr };
    if ((warspiteCommand(1, invalid) != 2) || (warspiteCommand(2, invalid) != 1)) {
        return false;
    }
    std::ostringstream sink;
    std::streambuf* const prev { std::cout.rdbuf(sink.rdbuf()) };
    const int rcValid { warspiteCommand(2, valid) };
    sink.str("");
    const int rcBc { warspiteCommand(3, bcArgs) };
    std::cout.rdbuf(prev);
    return (rcValid == 0) && (rcBc == 0) && sink.str().starts_with("WSBC");
}

/// Check that every boolean flag in an assertion table holds.
/// @par Satisfies
/// REQ-WS-001-120
bool allOk(const std::vector<bool>& checks)
{
    for (const bool flag : checks) {
        if (!flag) {
            return false;
        }
    }
    return true;
}

/// Exercise numeric, text, list, and lowering paths in bytecode virtual machine.
/// @par Satisfies
/// REQ-WS-001-111 REQ-WS-001-112 REQ-WS-001-113 REQ-WS-001-114 REQ-WS-001-115
/// REQ-WS-001-121 REQ-WS-001-122 REQ-WS-001-123
bool checkVmArithmeticAndText()
{
    const std::string src = "record P { a: int, b: int }\nunion U { A(int), B, C }\ncapability K { fn op(x: int) -> int; }\n"
                            "fn low(k: K, x: int) -> int { return k.op(x); }\n"
                            "fn mid(k: K, x: int, f: bool) -> int { if f { return low(k, x); } return x; }\n"
                            "fn mk_opt(x: int) -> Option<int> { return Option<int>::Some(x); }\n"
                            "fn mk_res(x: int) -> Result<int, int> { return Result<int, int>::Ok(x); }\n"
                            "fn arith(a: int, b: int, c: i64, d: f64) -> f64 {\n"
                            "  let p = P { a: a, b: b }; let u1 = U::A(p.a); let u2 = U::B; let o0 = Option<int>::None; let e0 = Result<int, int>::Err(b);\n"
                            "  let s = \"\\n\\r\\t\\\"\\\\é€😀\"; let xs = [a, b];\n"
                            "  let ys = List::concat(List<int>::empty(), List::push(xs, 3));\n"
                            "  let g = List::get(ys, 0); let sl = List::slice(ys, 0, 2); let e = List::is_empty(ys);\n"
                            "  let tm = Text::is_empty(s) || Text::contains(s, \"é\") || Text::starts_with(s, \"a\") || Text::ends_with(s, \"z\");\n"
                            "  let tc = Text::concat(s, \"!\"); let cu = Text::code_unit_at(s, 0); let ts = Text::slice(s, 0, 1);\n"
                            "  let i3 = ((a + b) - a) * 2 / 2 % 3 + (-a); let i6 = ((c + 1i64) - 1i64) * 2i64 / 2i64 % 3i64 + (-c);\n"
                            "  let f1 = F64::abs(-d) + F64::from_int(Int::from_i64(i6)) + F64::from_i64(I64::from_int(i3));\n"
                            "  let r1 = Int::trunc_f64(d) + Int::floor_f64(d) + Int::ceil_f64(d) + Int::round_f64(d);\n"
                            "  let r2 = I64::trunc_f64(d) + I64::floor_f64(d) + I64::ceil_f64(d) + I64::round_f64(d);\n"
                            "  if (a < b) && (a <= b) && (b > a) && (b >= a) && (a != b) && tm && (!e) && (List::len(ys) + Text::len(s) > 0) {\n"
                            "    var t = 0; for v in ys { t = t + v; }\n"
                            "    return (f1 + F64::from_int(r1 + t) + F64::from_i64(r2)) - (-d) * 1.0 / 1.0;\n"
                            "  }\n  return d;\n}\n"
                            "fn mt(u: U) -> int { match u { U::A(v) { return v; } U::B { return 1; } else { return 2; } } }\n";
    const std::string bc = compiler::Compiler { }.compileBytecode(src);
    compiler::BcModule mod;
    std::string err;
    if (!compiler::decodeBytecodeModule(bc, mod, err) || !compiler::verifyBytecodeModule(mod, err)) {
        return false;
    }
    compiler::VmInstance vm(mod);
    const std::vector<compiler::HostValue> args { compiler::makeHostInt(1), compiler::makeHostInt(2), compiler::HostValue { compiler::VmStorage { 1, 5, 0.0, { }, { }, { } } }, compiler::HostValue { compiler::VmStorage { 2, 0, 2.5, { }, { }, { } } } };
    const compiler::HostCap cap { { "k", true, { { "op", true, true } } }, [](const std::string&, const std::vector<compiler::HostValue>& a) { return a[0U]; } };
    const StringMap<compiler::HostCap> caps { { "k", cap } };
    const std::vector<compiler::HostValue> i1v { compiler::makeHostInt(1) };
    const std::vector<compiler::HostValue> mc1 { compiler::HostValue { compiler::VmStorage { 10, 0, 0.0, u"k", { }, { } } }, compiler::makeHostInt(7), compiler::HostValue { compiler::VmStorage { 3, 1, 0.0, { }, { }, { } } } }, mc0 { compiler::HostValue { compiler::VmStorage { 10, 0, 0.0, u"k", { }, { } } }, compiler::makeHostInt(7), compiler::HostValue { compiler::VmStorage { 3, 0, 0.0, { }, { }, { } } } };
    const std::vector<compiler::HostValue> ua { compiler::HostValue { compiler::VmStorage { 8, static_cast<std::int64_t>(1ULL << 32U), 0.0, u"A", { }, { compiler::makeHostInt(9) } } } }, ub { compiler::HostValue { compiler::VmStorage { 8, 1, 0.0, u"B", { }, { } } } }, uc { compiler::HostValue { compiler::VmStorage { 8, 2, 0.0, u"C", { }, { } } } };
    const auto fbits = [](double x) { return std::bit_cast<std::uint64_t>(x); };
    return allOk({ std::get<0>(vm.invoke("arith", args).result), std::get<1>(std::get<2>(vm.invoke("mid", mc1, caps).result).storage()) == 7,
        std::get<1>(std::get<2>(vm.invoke("mid", mc0, caps).result).storage()) == 7, std::get<1>(std::get<2>(vm.invoke("mt", ua).result).storage()) == 9,
        std::get<1>(std::get<2>(vm.invoke("mt", ub).result).storage()) == 1, std::get<1>(std::get<2>(vm.invoke("mt", uc).result).storage()) == 2,
        fbits(compiler::vmRne(0.5)) == fbits(0.0), fbits(compiler::vmRne(1.5)) == fbits(2.0),
        fbits(compiler::vmRne(2.6)) == fbits(3.0), fbits(compiler::vmRne(4503599627370496.0)) == fbits(4503599627370496.0),
        fbits(compiler::vmRne(-2.5)) == fbits(-2.0), compiler::vmNear(1.0, 1.0, 0.0),
        std::get<0>(vm.invoke("mk_opt", i1v).result), std::get<0>(vm.invoke("mk_res", i1v).result),
        compiler::irDecodeTextLiteral("\"\\u0041\"") == u"A", !compiler::vmNear(1e308, -1e308, 1.0),
        !compiler::vmNear(1.0, 3.0, 1.0), compiler::vmNear(1.0, 1.5, 0.5),
        compiler::vmI32Op(14U, 6, 3) == 2, compiler::vmI64Op(14U, 6, 3) == 2, compiler::vmI64Op(13U, 2, 3) == 6,
        compiler::bcIntrinsicId("No::such") == 0U });
}

/// Exercise ascending equality cursor order and exact charges.
/// @par Satisfies
/// REQ-WS-001-125
bool checkVmEqualityCursor()
{
    const compiler::VmValue ls1 { compiler::VmStorage { 6, 0, 0.0, { }, { }, { compiler::makeHostInt(1) } } };
    const compiler::VmValue ls2 { compiler::VmStorage { 6, 0, 0.0, { }, { }, { compiler::makeHostInt(2) } } };
    const compiler::VmValue listA { compiler::VmStorage { 6, 0, 0.0, { }, { }, { compiler::makeHostInt(1), compiler::makeHostInt(2) } } };
    const compiler::VmValue listB { compiler::VmStorage { 6, 0, 0.0, { }, { }, { compiler::makeHostInt(3), compiler::makeHostInt(4) } } };
    const compiler::VmValue second { compiler::VmStorage { 6, 0, 0.0, { }, { }, { compiler::makeHostInt(10), compiler::makeHostInt(20) } } };
    const compiler::VmValue pairA { compiler::VmStorage { 7, 0, 0.0, { }, { }, { ls1, second } } }, pairB { compiler::VmStorage { 7, 0, 0.0, { }, { }, { ls2, second } } };
    const compiler::VmValue noneA { compiler::vmMakeOption(false, compiler::VmValue { }) };
    const compiler::VmValue noneB { compiler::vmMakeOption(false, compiler::VmValue { }) };
    const compiler::VmValue someA { compiler::vmMakeOption(true, compiler::makeHostInt(1)) };
    const compiler::VmValue mapA { compiler::VmStorage { 9, 0, 0.0, { }, { }, { compiler::makeHostInt(1), compiler::makeHostInt(10) } } };
    const compiler::VmValue mapB { compiler::VmStorage { 9, 0, 0.0, { }, { }, { compiler::makeHostInt(1), compiler::makeHostInt(20) } } };
    const auto eqCost = [](const compiler::VmValue& left, const compiler::VmValue& right) {
        std::int64_t remaining { 65536 };
        const bool equal { compiler::vmEq(remaining, left, right) };
        return std::pair<bool, std::int64_t> { equal, 65536 - remaining };
    };
    return allOk({ eqCost(listA, listB) == std::pair<bool, std::int64_t> { false, 1 },
        eqCost(pairA, pairB) == std::pair<bool, std::int64_t> { false, 2 },
        eqCost(noneA, noneB) == std::pair<bool, std::int64_t> { true, 1 },
        eqCost(someA, noneA) == std::pair<bool, std::int64_t> { false, 1 },
        eqCost(mapA, mapB) == std::pair<bool, std::int64_t> { false, 1 } });
}

/// Exercise bytes, UTF-8, map, equality, and text or list edge cases.
/// @par Satisfies
/// REQ-WS-001-121 REQ-WS-001-122 REQ-WS-001-123 REQ-WS-001-124 REQ-WS-001-125
bool checkVmBytesMapsEq()
{
    std::int64_t b { 65536 };
    const compiler::VmValue eB { compiler::vmBytesOp(b, 23U, { }) };
    const compiler::VmValue b1 { std::get<5>(compiler::vmBytesOp(b, 27U, { eB, compiler::makeHostInt(65) }).storage())[0U] };
    const compiler::VmValue b2 { compiler::vmBytesOp(b, 30U, { b1, compiler::makeVmBytes({ 66U }) }) };
    const compiler::VmValue uOk { compiler::vmBytesOp(b, 32U, { compiler::makeVmText(u"Aé€😀") }) };
    const compiler::VmValue dOk { compiler::vmBytesOp(b, 33U, { std::get<5>(uOk.storage())[0U] }) };
    const compiler::VmValue m0 { compiler::VmStorage { 9, 0, 0.0, { }, { }, { } } }, m1 { compiler::vmMapOp(b, 44U, { m0, b1, compiler::makeHostInt(1) }) };
    const compiler::VmValue m2 { compiler::vmMapOp(b, 44U, { m1, b2, compiler::makeHostInt(2) }) }, m3 { compiler::vmMapOp(b, 44U, { m2, b1, compiler::makeHostInt(9) }) };
    const compiler::VmValue m4 { compiler::vmMapOp(b, 45U, { m3, b1 }) }, tx { compiler::makeVmText(u"hi") }, emptyTx { compiler::makeVmText(u"") };
    const compiler::VmValue ls1 { compiler::VmStorage { 6, 0, 0.0, { }, { }, { compiler::makeHostInt(1) } } };
    const compiler::VmValue cBad { compiler::makeVmBytes({ 0xC0U, 0xAFU }) };
    return allOk({ compiler::vmEq(b, m2, m2), !compiler::vmEq(b, m2, m3), !compiler::vmEq(b, b1, b2),
        compiler::vmEq(b, b1, b1), compiler::vmEq(b, tx, tx), !compiler::vmEq(b, tx, b1),
        compiler::vmEq(b, dOk, dOk), !compiler::vmEq(b, dOk, cBad),
        std::get<1>(compiler::vmMapOp(b, 40U, { m3 }).storage()) == 2, std::get<1>(compiler::vmMapOp(b, 41U, { m0 }).storage()) == 1,
        std::get<1>(compiler::vmMapOp(b, 42U, { m3, b1 }).storage()) == 1, std::get<1>(compiler::vmMapOp(b, 43U, { m3, eB }).storage()) == 0,
        std::get<5>(compiler::vmMapOp(b, 46U, { m3 }).storage()).size() == 2U, std::get<5>(compiler::vmMapOp(b, 47U, { m3 }).storage()).size() == 2U,
        std::get<5>(compiler::vmMapOp(b, 45U, { m4, eB }).storage()).size() == 2U,
        std::get<1>(compiler::vmBytesOp(b, 24U, { b2 }).storage()) == 2, std::get<1>(compiler::vmBytesOp(b, 25U, { eB }).storage()) == 1,
        std::get<1>(compiler::vmBytesOp(b, 26U, { b2, compiler::makeHostInt(1) }).storage()) != 0,
        std::get<1>(compiler::vmBytesOp(b, 26U, { b2, compiler::makeHostInt(9) }).storage()) == 0,
        std::get<1>(compiler::vmBytesOp(b, 27U, { eB, compiler::makeHostInt(300) }).storage()) == 0,
        std::get<5>(compiler::vmBytesOp(b, 29U, { b2 }).storage()).size() == 2U, std::get<5>(compiler::vmBytesOp(b, 29U, { eB }).storage()).empty(),
        std::get<4>(compiler::vmBytesOp(b, 30U, { eB, eB }).storage()).empty(),
        std::get<1>(compiler::vmBytesOp(b, 28U, { compiler::VmValue { compiler::VmStorage { 6, 0, 0.0, { }, { }, { compiler::makeHostInt(0), compiler::makeHostInt(255) } } } }).storage()) != 0,
        std::get<1>(compiler::vmBytesOp(b, 28U, { compiler::VmValue { compiler::VmStorage { 6, 0, 0.0, { }, { }, { compiler::makeHostInt(256) } } } }).storage()) == 0,
        std::get<1>(compiler::vmBytesOp(b, 31U, { b2, compiler::makeHostInt(0), compiler::makeHostInt(1) }).storage()) != 0,
        std::get<1>(compiler::vmBytesOp(b, 31U, { b2, compiler::makeHostInt(1), compiler::makeHostInt(1) }).storage()) != 0,
        std::get<1>(compiler::vmBytesOp(b, 31U, { b2, compiler::makeHostInt(2), compiler::makeHostInt(1) }).storage()) == 0,
        std::get<1>(dOk.storage()) != 0, std::get<1>(compiler::vmBytesOp(b, 33U, { cBad }).storage()) == 0,
        std::get<1>(compiler::vmBytesOp(b, 33U, { compiler::makeVmBytes({ 0xEDU, 0xA0U, 0x80U }) }).storage()) == 0,
        std::get<1>(compiler::vmBytesOp(b, 33U, { compiler::makeVmBytes({ 0xE2U, 0x82U }) }).storage()) == 0,
        std::get<1>(compiler::vmBytesOp(b, 32U, { compiler::makeVmText(u"\xDC00") }).storage()) == 0,
        std::get<1>(compiler::vmBytesOp(b, 32U, { compiler::makeVmText(u"\xD800") }).storage()) == 0,
        std::get<3>(compiler::vmTextOp(b, 17U, { tx, tx }).storage()).size() == 4U, std::get<3>(compiler::vmTextOp(b, 17U, { emptyTx, emptyTx }).storage()).empty(),
        std::get<1>(compiler::vmTextOp(b, 18U, { tx, emptyTx }).storage()) == 1, std::get<1>(compiler::vmTextOp(b, 19U, { tx, compiler::makeVmText(u"h") }).storage()) == 1,
        std::get<1>(compiler::vmTextOp(b, 20U, { tx, compiler::makeVmText(u"i") }).storage()) == 1, std::get<1>(compiler::vmTextOp(b, 21U, { tx, compiler::makeHostInt(9) }).storage()) == 0,
        std::get<1>(compiler::vmTextOp(b, 22U, { tx, compiler::makeHostInt(0), compiler::makeHostInt(1) }).storage()) != 0,
        std::get<1>(compiler::vmTextOp(b, 22U, { tx, compiler::makeHostInt(1), compiler::makeHostInt(1) }).storage()) != 0,
        std::get<1>(compiler::vmTextOp(b, 22U, { tx, compiler::makeHostInt(3), compiler::makeHostInt(1) }).storage()) == 0,
        std::get<1>(compiler::vmListOp(b, 39U, { ls1, compiler::makeHostInt(0), compiler::makeHostInt(0) }).storage()) != 0,
        std::get<1>(compiler::vmListOp(b, 39U, { ls1, compiler::makeHostInt(2), compiler::makeHostInt(1) }).storage()) == 0,
        compiler::vmCmpKeyRaw(tx, compiler::makeVmText(u"hz")) < 0,
        compiler::vmCmpKey(b, compiler::makeHostInt(1), compiler::makeHostInt(2)) < 0,
        compiler::vmCmpKey(b, b1, b2) < 0, compiler::vmCmpKey(b, b2, b1) > 0 });
}

/// Exercise virtual machine boundary validation, cloning, and capability errors.
/// @par Satisfies
/// REQ-WS-001-126 REQ-WS-001-127 REQ-WS-001-128
bool checkVmBoundaries()
{
    const std::string src = "record R { b: bytes, x: int }\nunion U { P(bytes), E }\ncapability C { fn f(x: int) -> bytes; }\n"
                            "fn run_r(r: R) -> R { return r; }\nfn run_u(u: U) -> U { return u; }\n"
                            "fn run_res(r: Result<int, bytes>) -> Result<int, bytes> { return r; }\n"
                            "fn run_l(xs: [bytes]) -> [bytes] { return xs; }\n"
                            "fn run_c(c: C, x: int) -> bytes { return c.f(x); }\n"
                            "fn run_m(m: Map<bytes, [int]>) -> Map<bytes, [int]> { return m; }\n";
    const std::string bc = compiler::Compiler { }.compileBytecode(src);
    compiler::BcModule mod;
    std::string err;
    if (!compiler::decodeBytecodeModule(bc, mod, err) || !compiler::verifyBytecodeModule(mod, err)) {
        return false;
    }
    compiler::VmInstance vm(mod);
    const compiler::HostValue bv { compiler::makeVmBytes({ 1U, 2U }) };
    const compiler::HostCap c1 { { "c1", true, { { "f", true, true } } }, [bv](const std::string&, const std::vector<compiler::HostValue>&) { return bv; } };
    const compiler::HostCap c2 { { "c2", true, { { "f", true, false } } }, [bv](const std::string&, const std::vector<compiler::HostValue>&) { return bv; } };
    const compiler::HostCap c3 { { "c3", true, { { "f", true, true } } }, [&vm, bv](const std::string&, const std::vector<compiler::HostValue>&) { (void)vm.invoke("run_l", { }); return bv; } };
    const compiler::HostCap c4 { { "c4", true, { { "f", true, true } } }, [](const std::string&, const std::vector<compiler::HostValue>&) -> compiler::HostValue { throw std::runtime_error("boom"); } };
    const StringMap<compiler::HostCap> caps { { "c1", c1 }, { "c2", c2 }, { "c3", c3 }, { "c4", c4 } };
    const auto call = [&](const char* fn, const std::vector<compiler::HostValue>& a) { return vm.invoke(fn, a, caps); };
    const compiler::HostValue i1 { compiler::makeHostInt(1) };
    const compiler::HostValue rVal { compiler::VmStorage { 7, 0, 0.0, { }, { }, { bv, compiler::makeHostInt(3) } } };
    const compiler::HostValue uPay { compiler::VmStorage { 8, static_cast<std::int64_t>(1ULL << 32U), 0.0, u"P", { }, { bv } } };
    const compiler::HostValue uUnit { compiler::VmStorage { 8, 1, 0.0, u"E", { }, { } } };
    const compiler::HostValue resE { compiler::VmStorage { 8, static_cast<std::int64_t>((1ULL << 32U) | 1ULL), 0.0, u"Err", { }, { bv } } };
    const compiler::HostValue lVal { compiler::VmStorage { 6, 0, 0.0, { }, { }, { bv } } };
    const compiler::HostValue mVal { compiler::VmStorage { 9, 0, 0.0, { }, { }, { bv, compiler::VmValue { compiler::VmStorage { 6, 0, 0.0, { }, { }, { compiler::makeHostInt(4) } } } } } };
    const compiler::HostValue mDup { compiler::VmStorage { 9, 0, 0.0, { }, { }, { bv, i1, bv, compiler::makeHostInt(2) } } };
    const std::vector<bool> checks {
        std::get<0>(call("run_r", { rVal }).result), std::get<0>(call("run_u", { uPay }).result),
        std::get<0>(call("run_u", { uUnit }).result), std::get<0>(call("run_res", { resE }).result),
        std::get<0>(call("run_l", { lVal }).result), std::get<0>(call("run_m", { mVal }).result),
        std::get<0>(call("run_c", { compiler::HostValue { compiler::VmStorage { 10, 0, 0.0, u"c1", { }, { } } }, i1 }).result),
        std::get<1>(call("run_r", { }).result) == "argument_count",
        std::get<1>(call("run_c", { compiler::HostValue { compiler::VmStorage { 10, 0, 0.0, u"c2", { }, { } } }, i1 }).result) == "invalid_data",
        std::get<1>(call("run_c", { compiler::HostValue { compiler::VmStorage { 10, 0, 0.0, u"c3", { }, { } } }, i1 }).result) == "reentrant_call",
        std::get<1>(call("run_c", { compiler::HostValue { compiler::VmStorage { 10, 0, 0.0, u"c4", { }, { } } }, i1 }).result) == "capability_trap",
        !std::get<0>(call("run_u", { i1 }).result), !std::get<0>(call("run_r", { i1 }).result),
        !std::get<0>(call("run_m", { mDup }).result)
    };
    return allOk(checks);
}

/// Exercise numeric, conversion, and budget exhaustion traps.
/// @par Satisfies
/// REQ-WS-001-116 REQ-WS-001-121 REQ-WS-001-122 REQ-WS-001-123
bool checkNumericTraps()
{
    using TrapFn = bool (*)();
    const TrapFn traps[] {
        []() { return compiler::canonF64Bits(std::numeric_limits<double>::infinity()) == 0ULL; },
        []() { std::int64_t z { 0 }; compiler::vmCharge(z); return z == 0; },
        []() { return compiler::vmNear(1.0, 2.0, -1.0); },
        []() { return compiler::vmF64ToInt(1e12) == 0; },
        []() { return compiler::vmF64ToI64(1e20) == 0; },
        []() { return compiler::vmIntFromI64(3000000000LL) == 0; },
        []() { return compiler::vmI32Op(11U, 2147483647, 1) == 0; },
        []() { return compiler::vmI64Op(14U, 1, 0) == 0; }
    };
    for (const TrapFn fn : traps) {
        bool caught { false };
        bool completed { false };
        try {
            completed = fn();
        } catch (const std::exception&) {
            caught = true;
        }
        if (!caught || completed) {
            return false;
        }
    }
    return true;
}

/// Exercise bytecode decoder and verifier rejection branches.
/// @par Satisfies
/// REQ-WS-001-117 REQ-WS-001-118 REQ-WS-001-119
bool checkBcVerifyFailures()
{
    const std::string src = "record R { a: int }\ncapability C { fn p(x: int) -> int; }\nfn g(c: C, x: int) -> int { return c.p(x); }\nfn f(c: C, o: Option<int>) -> int { match o { Option::Some(v) { return g(c, v); } Option::None { return 0; } } }\n";
    const std::string bc { compiler::Compiler { }.compileBytecode(src) };
    compiler::BcModule base;
    compiler::BcModule tmp;
    std::string err;
    if (!compiler::decodeBytecodeModule(bc, base, err) || !compiler::verifyBytecodeModule(base, err)) {
        return false;
    }
    std::string badFlags { bc };
    badFlags[6] = 1;
    compiler::ByteReader emptyR { "", 0U };
    std::u16string ut;
    std::tuple<std::uint8_t, std::int64_t, std::uint64_t, std::u16string> kv;
    std::vector<std::uint32_t> uv;
    compiler::ByteReader badTagR { "\x09", 0U };
    compiler::ByteReader negZeroR { std::string("\x02\x00\x00\x00\x00\x00\x00\x00\x80", 9U), 0U };
    compiler::ByteReader txtR { std::string("\x04\x01\x00\x00\x00\x41\x00", 7U), 0U };
    using MutFn = void (*)(compiler::BcModule&);
    const MutFn muts[] {
        [](compiler::BcModule& m) { m.types.push_back({ "", 0U }); },
        [](compiler::BcModule& m) { m.schema.second[0U].first.assign("int"); },
        [](compiler::BcModule& m) { std::get<0>(m.schema.second[0U].second[0U]).assign("then"); },
        [](compiler::BcModule& m) { std::get<1>(m.schema.first[0U]).assign("then"); },
        [](compiler::BcModule& m) { std::get<0>(m.funcs[0U]).clear(); },
        [](compiler::BcModule& m) { std::get<6>(m.funcs[0U]).assign({ compiler::BcInstr { 16U, compiler::bcInternType(m, "text", 0U), 0U }, compiler::BcInstr { 8U, 0U, 0U } }); },
        [](compiler::BcModule& m) { std::get<6>(m.funcs[0U]).assign({ compiler::BcInstr { 32U, 99U, 0U }, compiler::BcInstr { 8U, 0U, 0U } }); },
        [](compiler::BcModule& m) { std::get<6>(m.funcs[0U]).assign({ compiler::BcInstr { 33U, 0U, 0U }, compiler::BcInstr { 8U, 0U, 0U } }); },
        [](compiler::BcModule& m) { std::get<6>(m.funcs[0U]).assign({ compiler::BcInstr { 34U, 9U, 0U }, compiler::BcInstr { 8U, 0U, 0U } }); },
        [](compiler::BcModule& m) { std::get<6>(m.funcs[0U]).push_back(compiler::BcInstr { 8U, 0U, 0U }); },
        [](compiler::BcModule& m) { std::get<6>(m.funcs[1U]).assign({ compiler::BcInstr { 31U, 1U, 1U }, compiler::BcInstr { 8U, 0U, 0U } }); },
        [](compiler::BcModule& m) { std::get<6>(m.funcs[0U]).assign({ compiler::BcInstr { 4U, 0U, 0U } }); },
        [](compiler::BcModule& m) { m.funcs.clear(); }
    };
    for (const MutFn mut : muts) {
        compiler::BcModule m { base };
        mut(m);
        if (compiler::verifyBytecodeModule(m, err)) {
            return false;
        }
    }
    return allOk({ !compiler::decodeBytecodeModule(bc.substr(0U, 5U), tmp, err),
        !compiler::decodeBytecodeModule(badFlags, tmp, err),
        !compiler::readBcTextConst(emptyR, ut, err), !compiler::readBcConst(emptyR, kv, err),
        !compiler::readU32Vec(emptyR, uv, err), !compiler::readBcConst(badTagR, kv, err),
        !compiler::readBcConst(negZeroR, kv, err), compiler::readBcConst(txtR, kv, err) });
}

/// Exercise bytecode index-bounds verifier errors and truncated decoding.
/// @par Satisfies
/// REQ-WS-001-117 REQ-WS-001-118 REQ-WS-001-119
bool checkBcBoundsAndTrunc()
{
    const std::string src = "record R { a: int }\ncapability C { fn p(x: int) -> int; }\nfn g(c: C, x: int) -> int { return c.p(x); }\n";
    const std::string bc { compiler::Compiler { }.compileBytecode(src) };
    compiler::BcModule base;
    compiler::BcModule tmp;
    std::string err;
    if (!compiler::decodeBytecodeModule(bc, base, err) || !compiler::verifyBytecodeModule(base, err)) {
        return false;
    }
    using MutFn = void (*)(compiler::BcModule&);
    const MutFn muts[] {
        [](compiler::BcModule& m) { m.schema.second[0U].first.clear(); },
        [](compiler::BcModule& m) { std::get<1>(m.schema.second[0U].second[0U]).assign({ 99U }); },
        [](compiler::BcModule& m) { std::get<2>(m.schema.first[0U]).assign({ { "a", 99U } }); },
        [](compiler::BcModule& m) { std::get<3>(m.funcs[0U]).assign({ { 99U, 0U } }); },
        [](compiler::BcModule& m) { std::get<4>(m.funcs[0U]).assign({ 99U }); }
    };
    for (const MutFn mut : muts) {
        compiler::BcModule m { base };
        mut(m);
        if (compiler::verifyBytecodeModule(m, err)) {
            return false;
        }
    }
    for (std::size_t n { 0U }; n < bc.size(); n += 3U) {
        if (compiler::decodeBytecodeModule(bc.substr(0U, n), tmp, err)) {
            return false;
        }
    }
    return true;
}

/// Exercise JSON parser, codec, and runner error and success paths.
/// @par Satisfies
/// REQ-WS-001-129 REQ-WS-001-130 REQ-WS-001-131
bool checkJsonCodecAndRunner()
{
    compiler::JsonValue jv;
    std::string err;
    std::string out;
    if (!compiler::parseJson("{\"a\":\"\\n\\r\\t\\b\\f\\\"\\\\\\/\\u0041\",\"b\":true,\"c\":false,\"d\":null,\"e\":1.5,\"f\":[]}", jv, err)) {
        return false;
    }
    for (const char* bad : { "", "\"unterm", "\"\\q\"", "\"\\u12\"", "\"\\uZZZZ\"", "\"\x01\"", "{\"a\" 1}", "{\"a\":1,\"a\":2}", "{\"a\":1} x", "xyz", "{1:2}", "[1 2]" }) {
        if (compiler::parseJson(bad, jv, err)) {
            return false;
        }
    }
    const std::string src = "record R { a: int, b: bytes }\nunion U { A(int), B }\ncapability K { fn p(x: int) -> int; }\n"
                            "fn fi(x: int) -> int { return x; }\nfn fl(x: i64) -> i64 { return x; }\nfn ff(x: f64) -> f64 { return x; }\n"
                            "fn fb(x: bool) -> bool { return x; }\nfn ft(x: text) -> text { return x; }\nfn fy(x: bytes) -> bytes { return x; }\n"
                            "fn fs(x: [int]) -> [int] { return x; }\nfn fm(x: Map<int, int>) -> Map<int, int> { return x; }\n"
                            "fn fr(x: R) -> R { return x; }\nfn fu(x: U) -> U { return x; }\nfn fk(k: K) -> int { return k.p(1); }\n";
    const std::string bc { compiler::Compiler { }.compileBytecode(src) };
    std::string hex;
    static const char kH[] { "0123456789abcdef" };
    for (const char ch : bc) {
        const std::uint32_t bv { static_cast<std::uint32_t>(static_cast<std::uint8_t>(ch)) };
        hex.push_back(kH[(bv >> 4U) & 0x0FU]);
        hex.push_back(kH[bv & 0x0FU]);
    }
    const std::string env { "{\"bc_hex\":\"" + hex + "\",\"calls\":[{\"fn\":\"fi\",\"args\":[{\"t\":\"int\",\"v\":5}]},"
                                                     "{\"fn\":\"fi\",\"args\":[]},{\"fn\":\"fi\",\"args\":[{\"t\":\"int\",\"v\":1},{\"t\":\"bool\",\"v\":1}]},{\"fn\":\"fi\",\"args\":[{\"t\":\"int\",\"v\":1.5}]},{\"fn\":\"fl\",\"args\":[{\"t\":\"i64\",\"v\":\"9\"}]},"
                                                     "{\"fn\":\"fl\",\"args\":[{\"t\":\"i64\",\"v\":\"abc\"}]},{\"fn\":\"ff\",\"args\":[{\"t\":\"f64\",\"v\":\"1.5\"}]},"
                                                     "{\"fn\":\"ff\",\"args\":[{\"t\":\"f64\",\"v\":\"NaN\"}]},{\"fn\":\"ff\",\"args\":[{\"t\":\"f64\",\"v\":\"bad\"}]},"
                                                     "{\"fn\":\"fb\",\"args\":[{\"t\":\"bool\",\"v\":true}]},{\"fn\":\"ft\",\"args\":[{\"t\":\"text\",\"v\":\"hi\"}]},"
                                                     "{\"fn\":\"ft\",\"args\":[{\"t\":\"text\",\"u16\":[65]}]},{\"fn\":\"fy\",\"args\":[{\"t\":\"bytes\",\"hex\":\"0aff\"}]},"
                                                     "{\"fn\":\"fs\",\"args\":[{\"t\":\"list\",\"v\":[{\"t\":\"int\",\"v\":1},{\"t\":\"int\",\"v\":2}]}]},"
                                                     "{\"fn\":\"fm\",\"args\":[{\"t\":\"map\",\"entries\":[[{\"t\":\"int\",\"v\":2},{\"t\":\"int\",\"v\":4}],[{\"t\":\"int\",\"v\":1},{\"t\":\"int\",\"v\":3}]]}]},"
                                                     "{\"fn\":\"fr\",\"args\":[{\"t\":\"record\",\"fields\":[[\"a\",{\"t\":\"int\",\"v\":1}],[\"b\",{\"t\":\"bytes\",\"hex\":\"01\"}]]}]},"
                                                     "{\"fn\":\"fu\",\"args\":[{\"t\":\"union\",\"tag\":\"A\",\"value\":{\"t\":\"int\",\"v\":7}}]},"
                                                     "{\"fn\":\"fu\",\"args\":[{\"t\":\"union\",\"tag\":\"B\"}]},{\"fn\":\"fk\",\"args\":[{\"t\":\"cap\",\"id\":\"k1\",\"ops\":{\"p\":[{\"ok\":{\"t\":\"int\",\"v\":9}}]}}]},"
                                                     "{\"fn\":\"fk\",\"args\":[{\"t\":\"cap\",\"id\":\"k2\",\"ops\":{\"p\":[{\"trap\":\"x\"}]}}]},"
                                                     "{\"fn\":\"fk\",\"args\":[{\"t\":\"cap\",\"id\":\"k3\",\"ops\":{\"p\":[{\"reenter\":{\"fn\":\"fi\",\"swallow\":true,\"fallback\":{\"t\":\"int\",\"v\":0}}}]}}]}]}" };
    return allOk({ compiler::runVmStdio(env, false, true, out, err) == 0, out.contains("\"status\":\"ok\""),
        out.contains("\"category\":\"argument_count\""), out.contains("capability_trap"), out.contains("reentrant_call"),
        compiler::runVmStdio("{\"bc_hex\":\"" + hex + "\",\"calls\":[{\"fn\":\"ft\",\"args\":[{\"t\":\"text\",\"u16\":[99999]}]}]}", false, true, out, err) == 1,
        compiler::runVmStdio("{\"bc_hex\":\"" + hex + "\",\"calls\":[{\"fn\":\"fy\",\"args\":[{\"t\":\"bytes\",\"hex\":\"zz\"}]}]}", false, true, out, err) == 1,
        compiler::runVmStdio("{\"bc_hex\":\"" + hex + "\",\"calls\":[{\"fn\":\"fk\",\"args\":[{\"t\":\"cap\",\"id\":\"k4\",\"ops\":{\"p\":[]}}]}]}", false, true, out, err) == 1,
        compiler::runVmStdio("{\"bc_hex\":\"" + hex + "\",\"calls\":[{\"fn\":\"nope\",\"args\":[]}]}", false, true, out, err) == 1,
        compiler::runVmStdio("{\"bc_hex\":\"zz\",\"calls\":[]}", false, true, out, err) == 1,
        checkJsonRunnerAdverse(hex, out, err),
        compiler::runCliMode("run-bc", "-", env).contains("\"outcomes\"") });
}

/// @par Satisfies
/// REQ-WS-001-033 REQ-WS-001-081 REQ-WS-001-089 REQ-WS-001-110
int run()
{
    using CheckFn = bool (*)();
    const CheckFn checks[] = {
        invalidSources, invalidCapabilities, invalidStatements,
        invalidTypeCases, invalidCollections, validSources,
        validCapabilities, validCollections, checkDepthLimits,
        checkCli, checkBytecodeVerifier, checkVmAndStdio,
        checkVmArithmeticAndText, checkVmEqualityCursor, checkVmBytesMapsEq,
        checkVmBoundaries, checkNumericTraps,
        checkBcVerifyFailures, checkBcBoundsAndTrunc, checkJsonCodecAndRunner,
        checkVmStorage, checkVmLogicalLowering,
        checkAdverseVerifier, checkVmOutcomeRecordCodec,
        checkVmMapComplexity, checkVmDeepEquality, checkVmJsonBoundaries
    };
    for (const CheckFn check : checks) {
        if (!check()) {
            return 1;
        }
    }
    return 0;
}
}
