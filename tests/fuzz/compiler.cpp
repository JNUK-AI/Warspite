#include <cassert>
#define main warspiteCommand
#include "../../src/compiler/main.cpp"

/// Tests of arbitrary input.
namespace fuzz {

/// @par Satisfies
/// REQ-WS-001-020 REQ-WS-001-055 REQ-WS-001-092 REQ-WS-001-024 REQ-WS-001-108
/// REQ-WS-001-091 REQ-WS-001-033 REQ-WS-001-062
std::string translate(const std::string& source)
{
    try {
        return compiler::Compiler { }.compile(source);
    } catch (const std::runtime_error&) {
        return { };
    }
}

/// Append one deterministic Warspite 0.5 statement selected by a fuzz byte.
/// @par Satisfies
/// REQ-WS-001-091 REQ-WS-001-045 REQ-WS-001-047 REQ-WS-001-097 REQ-WS-001-050
/// REQ-WS-001-069 REQ-WS-001-099 REQ-WS-001-084 REQ-WS-001-100 REQ-WS-001-102 REQ-WS-001-103
void appendFuzzStmt(std::string& out, uint8_t tag, std::size_t idx)
{
    const std::string name = "v" + std::to_string(idx);
    const unsigned int sel = tag % 12U;
    if (sel == 0U) {
        out += "let " + name + " = R { b: F64::abs(f), a: c.ping(1) }; ";
    } else if (sel == 1U) {
        out += "var " + name + " = i / 2i64 % 3i64; " + name + " = " + name + " - (-1i64); ";
    } else if (sel == 2U) {
        out += "if F64::near(f, 0.0, 1.0) && !false { let " + name + " = R { a: fwd(c), b: 2.5 }; } else { let " + name + " = Option<int>::None; } ";
    } else if (sel == 3U) {
        out += "match o { Option::Some(" + name + ") { let y = I64::round_f64(" + name + "); } Option::None { } } ";
    } else if (sel == 4U) {
        out += "match r { Result::Ok(" + name + ") { let z = Int::round_f64(f) + " + name + "; } Result::Err(" + name + ") { } } ";
    } else if (sel == 5U) {
        out += "match u { U::A(" + name + ") { let q = F64::from_int(" + name + "); } else { } } ";
    } else if (sel == 6U) {
        out += "for " + name + " in xs { let w = I64::from_int(" + name + "); } ";
    } else if (sel == 7U) {
        out += "let " + name + " = List::push(List<int>::empty(), List::len([1, 2,])); ";
    } else if (sel == 8U) {
        out += "let " + name + " = Text::concat(\"a\", \"b\") == \"ab\" && (xs == xs); ";
    } else if (sel == 9U) {
        out += "let " + name + " = Bytes::concat(bs, Bytes::empty()) == bs && Bytes::len(bs) >= 0; ";
    } else if (sel == 10U) {
        out += "let " + name + " = Map::set(Map<text, bytes>::empty(), \"k\", bs) == m; ";
    } else {
        out += "let " + name + " = Int::trunc_f64(f) + Int::floor_f64(f) + Int::ceil_f64(f); ";
    }
}

/// Build a multi-statement Warspite 0.5 module driven across all input bytes.
/// @par Satisfies
/// REQ-WS-001-091 REQ-WS-001-045 REQ-WS-001-047 REQ-WS-001-097 REQ-WS-001-050
/// REQ-WS-001-067 REQ-WS-001-098 REQ-WS-001-102 REQ-WS-001-103
std::string synthesiseModule(const uint8_t* data, size_t size)
{
    std::string out = "record R { a: int, b: f64 } union U { A(int), B } "
                      "capability C { fn ping(x: int) -> int; } "
                      "fn fwd(h: C) -> int { return h.ping(0); } "
                      "fn f(c: C, i: i64, f: f64, o: Option<f64>, r: Result<int, "
                      "text>, u: U, xs: [int], bs: bytes, m: Map<text, bytes>) -> i64 { ";
    const std::size_t count = (size < 6U) ? size : 6U;
    for (std::size_t idx = 0; idx < count; ++idx) {
        appendFuzzStmt(out, data[idx], idx);
    }
    const std::string raw(data, data + size);
    out += "return i + I64::trunc_f64(F64::from_i64(i)) + I64::floor_f64(f) + "
           "I64::ceil_f64(f); } "
        + raw;
    return out;
}

/// Check canonical string ordering without library size subtraction.
/// @par Satisfies
/// REQ-WS-001-090
void checkStringOrdering()
{
    const compiler::StringLess less;
    const std::string low { "z" };
    const std::string high { "\xC3\xA9" };
    const std::string nul { "a\0", 2U };
    const std::string one { "a\1", 2U };
    assert(less("a", "aa"));
    assert(!less("aa", "a"));
    assert(less(low, high));
    assert(!less(high, low));
    assert(less(nul, one));
}

/// Compile, verify, execute, and mutate a valid module across bytecode and virtual machine paths.
/// @par Satisfies
/// REQ-WS-001-116 REQ-WS-001-117 REQ-WS-001-118 REQ-WS-001-119 REQ-WS-001-128
void checkBytecodeAndVm(const uint8_t* data, size_t size)
{
    const int32_t xVal { static_cast<int32_t>(data[0U]) - 128 };
    const int32_t yVal { (size > 1U) ? static_cast<int32_t>(data[1U]) : 1 };
    const std::string valid {
        "fn entry(x: int, y: int) -> int { let xs = [x, y, x + y]; "
        "if (x >= y) && (y != 0) { return List::len(xs) + (x / y); } return List::len(xs) + x; }"
    };
    const std::string bc { compiler::Compiler { }.compileBytecode(valid) };
    compiler::BcModule mod;
    std::string err;
    assert(compiler::decodeBytecodeModule(bc, mod, err));
    assert(compiler::verifyBytecodeModule(mod, err));
    assert(compiler::encodeBytecodeModule(mod) == bc);
    compiler::VmInstance vm(mod);
    const std::vector<compiler::HostValue> args { compiler::makeHostInt(xVal), compiler::makeHostInt(yVal) };
    const compiler::VmOutcome res { vm.invoke("entry", args) };
    assert(std::get<0>(res.result) || !std::get<1>(res.result).empty());
    if (!bc.empty()) {
        std::string mutated { bc };
        const std::size_t pos { static_cast<std::size_t>(data[0U]) % mutated.size() };
        const uint8_t delta { (size > 2U) ? data[2U] : static_cast<uint8_t>(1U) };
        const unsigned int orig { static_cast<unsigned int>(static_cast<uint8_t>(mutated[pos])) };
        mutated[pos] = static_cast<char>(orig ^ static_cast<unsigned int>(delta));
        compiler::BcModule mMod;
        std::string mErr;
        if (compiler::decodeBytecodeModule(mutated, mMod, mErr)
            && compiler::verifyBytecodeModule(mMod, mErr)) {
            assert(compiler::encodeBytecodeModule(mMod) == mutated);
        }
    }
}

/// @par Satisfies
/// REQ-WS-001-020 REQ-WS-001-108 REQ-WS-001-091 REQ-WS-001-033
/// REQ-WS-001-116 REQ-WS-001-117 REQ-WS-001-118 REQ-WS-001-119
extern "C" int LLVMFuzzerTestOneInput(const uint8_t* data, size_t size)
{
    if (size == 0) {
        return 0;
    }
    checkStringOrdering();
    checkBytecodeAndVm(data, size);
    const std::string input(data, data + size);
    assert(translate(input) == translate(input));
    compiler::BcModule rawMod;
    std::string err;
    if (compiler::decodeBytecodeModule(input, rawMod, err)
        && compiler::verifyBytecodeModule(rawMod, err)) {
        assert(compiler::encodeBytecodeModule(rawMod) == input);
    }
    const std::string expression = "fn f() -> int { return " + input + "; }";
    assert(translate(expression) == translate(expression));
    const std::string structured = synthesiseModule(data, size);
    assert(translate(structured) == translate(structured));
    return 0;
}
} // namespace fuzz
