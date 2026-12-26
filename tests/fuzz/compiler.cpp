#include <cstdlib>
#define main warspiteCommand
#include "../../src/compiler/main.cpp"

/// Tests of arbitrary input.
namespace fuzz {

/// @par Satisfies
/// REQ-WS-001-020 REQ-WS-001-055 REQ-WS-001-074 REQ-WS-001-024 REQ-WS-001-077
/// REQ-WS-001-073 REQ-WS-001-033 REQ-WS-001-062
std::string translate(const std::string& source)
{
    try {
        return compiler::Compiler { }.compile(source);
    } catch (const std::runtime_error&) {
        return { };
    }
}

/// Append one deterministic Warspite 0.4 statement selected by a fuzz byte.
/// @par Satisfies
/// REQ-WS-001-073 REQ-WS-001-045 REQ-WS-001-047 REQ-WS-001-080 REQ-WS-001-050
/// REQ-WS-001-069 REQ-WS-001-083 REQ-WS-001-084 REQ-WS-001-085
void appendFuzzStmt(std::string& out, uint8_t tag, std::size_t idx)
{
    const std::string name = "v" + std::to_string(idx);
    const unsigned int sel = tag % 10U;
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
    } else {
        out += "let " + name + " = Int::trunc_f64(f) + Int::floor_f64(f) + Int::ceil_f64(f); ";
    }
}

/// Build a multi-statement Warspite 0.4 module driven across all input bytes.
/// @par Satisfies
/// REQ-WS-001-073 REQ-WS-001-045 REQ-WS-001-047 REQ-WS-001-080 REQ-WS-001-050
/// REQ-WS-001-067 REQ-WS-001-082
std::string synthesiseModule(const uint8_t* data, size_t size)
{
    std::string out = "record R { a: int, b: f64 } union U { A(int), B } "
                      "capability C { fn ping(x: int) -> int; } "
                      "fn fwd(h: C) -> int { return h.ping(0); } "
                      "fn f(c: C, i: i64, f: f64, o: Option<f64>, r: Result<int, "
                      "text>, u: U, xs: [int]) -> i64 { ";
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

/// @par Satisfies
/// REQ-WS-001-020 REQ-WS-001-077 REQ-WS-001-073 REQ-WS-001-033
extern "C" int LLVMFuzzerTestOneInput(const uint8_t* data, size_t size)
{
    if (size == 0) {
        return 0;
    }
    const std::string input(data, data + size);
    if (translate(input) != translate(input)) {
        std::abort();
    }
    const std::string expression = "fn f() -> int { return " + input + "; }";
    if (translate(expression) != translate(expression)) {
        std::abort();
    }
    const std::string structured = synthesiseModule(data, size);
    if (translate(structured) != translate(structured)) {
        std::abort();
    }
    return 0;
}
} // namespace fuzz
