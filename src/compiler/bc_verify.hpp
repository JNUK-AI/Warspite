#pragma once

#include "bc_format.hpp"
#include "collections.hpp"

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <functional>
#include <iterator>
#include <map>
#include <set>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace compiler {

/// Maintain bounded little-endian cursor state while decoding bytecode.
/// @par Satisfies
/// REQ-WS-001-117
struct ByteReader final {
    /// Raw immutable input byte buffer.
    /// @par Satisfies
    /// REQ-WS-001-117
    const std::string& data;
    /// Current read offset in bytes.
    /// @par Satisfies
    /// REQ-WS-001-117
    std::size_t pos = 0U;
};

/// Read an unsigned little-endian integer of width 1, 2, 4, or 8 bytes.
/// @par Satisfies
/// REQ-WS-001-117
inline bool readLeUint(ByteReader& r, std::size_t width, std::uint64_t& out)
{
    if ((r.data.size() - r.pos) < width) {
        return false;
    }
    std::uint64_t acc { 0ULL };
    for (std::size_t i { 0U }; i < width; ++i) {
        const std::uint64_t byte { static_cast<std::uint8_t>(r.data[r.pos + i]) };
        acc |= (byte << static_cast<unsigned int>(i * 8U));
    }
    out = acc;
    r.pos += width;
    return true;
}

/// Read one length-prefixed `UTF-8` string with bounds checking.
/// @par Satisfies
/// REQ-WS-001-117
inline bool readBcStr(ByteReader& r, std::string& out)
{
    std::uint64_t len { 0ULL };
    if (!readLeUint(r, 4U, len) || ((r.data.size() - r.pos) < len)) {
        return false;
    }
    out.assign(r.data, r.pos, static_cast<std::size_t>(len));
    r.pos += static_cast<std::size_t>(len);
    return true;
}

/// Decode one `UTF-16` text constant from the bytecode reader.
/// @par Satisfies
/// REQ-WS-001-117
inline bool readBcTextConst(ByteReader& r, std::u16string& out, std::string& err)
{
    std::uint64_t units { 0ULL };
    if (!readLeUint(r, 4U, units) || (units > 2147483647ULL)
        || (((r.data.size() - r.pos) / 2U) < units)) {
        err = "invalid text constant length";
        return false;
    }
    out.clear();
    out.reserve(static_cast<std::size_t>(units));
    for (std::uint64_t i { 0ULL }; i < units; ++i) {
        std::uint64_t u { 0ULL };
        if (!readLeUint(r, 2U, u)) {
            err = "truncated text constant";
            return false;
        }
        out.push_back(static_cast<char16_t>(u));
    }
    return true;
}

/// Decode one tagged constant pool entry rejecting negative zero and non-finite
/// values.
/// @par Satisfies
/// REQ-WS-001-117
inline bool readBcConst(
    ByteReader& r,
    std::tuple<std::uint8_t, std::int64_t, std::uint64_t, std::u16string>& out,
    std::string& err)
{
    std::uint64_t tag { 0ULL };
    if (!readLeUint(r, 1U, tag) || (tag > 4ULL)) {
        err = "malformed constant tag";
        return false;
    }
    if (tag == 4ULL) {
        std::u16string txt;
        const bool ok { readBcTextConst(r, txt, err) };
        out = { 4U, 0, 0ULL, std::move(txt) };
        return ok;
    }
    static constexpr std::size_t kWidths[4] { 4U, 8U, 8U, 1U };
    std::uint64_t raw { 0ULL };
    if (!readLeUint(r, kWidths[tag], raw)) {
        err = "truncated constant";
        return false;
    }
    const bool isNanInf { (raw & 0x7FF0000000000000ULL) == 0x7FF0000000000000ULL };
    if (((tag == 2ULL) && (isNanInf || (raw == 0x8000000000000000ULL))) || ((tag == 3ULL) && (raw > 1ULL))) {
        err = "non-canonical constant";
        return false;
    }
    const bool isF64 { tag == 2ULL };
    const std::int64_t iVals[4] { static_cast<std::int64_t>(static_cast<std::int32_t>(static_cast<std::uint32_t>(raw))), static_cast<std::int64_t>(raw), 0, static_cast<std::int64_t>(raw) };
    out = { static_cast<std::uint8_t>(tag), iVals[tag], isF64 ? raw : 0ULL, { } };
    return true;
}

/// Decode one sequence of length-prefixed unsigned 32-bit indices.
/// @par Satisfies
/// REQ-WS-001-118
inline bool readU32Vec(ByteReader& r, std::vector<std::uint32_t>& out,
    std::string& err)
{
    std::uint64_t count { 0ULL };
    if (!readLeUint(r, 4U, count)) {
        err = "truncated index vector";
        return false;
    }
    for (std::uint64_t i { 0ULL }; i < count; ++i) {
        std::uint64_t v { 0ULL };
        if (!readLeUint(r, 4U, v)) {
            err = "truncated index entry";
            return false;
        }
        out.push_back(static_cast<std::uint32_t>(v));
    }
    return true;
}

/// Decode the type table and user type declaration sections.
/// @par Satisfies
/// REQ-WS-001-117
inline bool readBcTypeSection(ByteReader& r, BcModule& mod, std::string& err)
{
    std::uint64_t count { 0ULL };
    if (!readLeUint(r, 4U, count)) {
        err = "truncated type table";
        return false;
    }
    for (std::uint64_t i { 0ULL }; i < count; ++i) {
        std::string name;
        std::uint64_t tf { 0ULL };
        const bool okName { readBcStr(r, name) };
        const bool okFlags { readLeUint(r, 1U, tf) };
        if (((!okName) + (!okFlags) + (tf > 3ULL)) != 0) {
            err = "malformed type table entry";
            return false;
        }
        mod.types.emplace_back(std::move(name), static_cast<std::uint8_t>(tf));
    }
    if (!readLeUint(r, 4U, count)) {
        err = "truncated type declarations";
        return false;
    }
    for (std::uint64_t i { 0ULL }; i < count; ++i) {
        std::uint64_t kind { 0ULL };
        std::uint64_t fc { 0ULL };
        std::string name;
        const bool okKind { readLeUint(r, 1U, kind) };
        const bool okName { readBcStr(r, name) };
        const bool okCount { readLeUint(r, 4U, fc) };
        if (((!okKind) + (!okName) + (!okCount) + (kind > 1ULL)) != 0) {
            err = "malformed type declaration";
            return false;
        }
        std::vector<std::pair<std::string, std::uint32_t>> fields;
        for (std::uint64_t j { 0ULL }; j < fc; ++j) {
            std::string fn;
            std::uint64_t ft { 0ULL };
            const bool okField { readBcStr(r, fn) };
            const bool okType { readLeUint(r, 4U, ft) };
            if (((!okField) + (!okType)) != 0) {
                err = "malformed field or variant";
                return false;
            }
            fields.emplace_back(std::move(fn), static_cast<std::uint32_t>(ft));
        }
        mod.schema.first.emplace_back(static_cast<std::uint8_t>(kind), std::move(name), std::move(fields));
    }
    return true;
}

/// Decode the capability declaration section.
/// @par Satisfies
/// REQ-WS-001-117
inline bool readBcCapSection(ByteReader& r, BcModule& mod, std::string& err)
{
    std::uint64_t count { 0ULL };
    if (!readLeUint(r, 4U, count)) {
        err = "truncated capability declarations";
        return false;
    }
    for (std::uint64_t i { 0ULL }; i < count; ++i) {
        std::string name;
        std::uint64_t oc { 0ULL };
        if (!readBcStr(r, name) || !readLeUint(r, 4U, oc)) {
            err = "malformed capability declaration";
            return false;
        }
        std::vector<std::tuple<std::string, std::vector<std::uint32_t>, std::uint32_t>> ops;
        for (std::uint64_t j { 0ULL }; j < oc; ++j) {
            std::string on;
            std::vector<std::uint32_t> ps;
            std::uint64_t rt { 0ULL };
            if (!readBcStr(r, on) || !readU32Vec(r, ps, err) || !readLeUint(r, 4U, rt)) {
                err = "malformed capability op";
                return false;
            }
            ops.emplace_back(std::move(on), std::move(ps), static_cast<std::uint32_t>(rt));
        }
        mod.schema.second.emplace_back(std::move(name), std::move(ops));
    }
    return true;
}

/// Decode one instruction list following the function metadata header.
/// @par Satisfies
/// REQ-WS-001-118
inline bool readBcInstrs(ByteReader& r, std::vector<BcInstr>& instrs,
    std::string& err)
{
    std::uint64_t ic { 0ULL };
    if (!readLeUint(r, 4U, ic) || (ic == 0ULL) || (((r.data.size() - r.pos) / 9U) < ic)) {
        err = "invalid instruction count";
        return false;
    }
    instrs.reserve(static_cast<std::size_t>(ic));
    for (std::uint64_t j { 0ULL }; j < ic; ++j) {
        std::uint64_t op { 0ULL };
        std::uint64_t a { 0ULL };
        std::uint64_t b { 0ULL };
        if (!readLeUint(r, 1U, op) || !readLeUint(r, 4U, a) || !readLeUint(r, 4U, b) || (op > 34ULL)) {
            err = "malformed instruction";
            return false;
        }
        static constexpr std::uint8_t kOpUnused[35] { 2U, 2U, 2U, 3U, 3U, 2U, 2U, 2U, 3U, 2U, 3U, 2U, 2U, 2U, 2U, 2U, 2U, 2U, 2U, 2U, 2U, 2U, 0U, 2U, 2U, 2U, 2U, 0U, 0U, 0U, 0U, 0U, 4U, 0U, 0U };
        const std::uint8_t rule { kOpUnused[op] };
        const int badA { static_cast<int>((rule & 1U) != 0U) * static_cast<int>(a != 0ULL) };
        const int mono { static_cast<int>((rule & 4U) != 0U) * static_cast<int>(a >= 1ULL) * static_cast<int>(a <= 33ULL) };
        const int badB { (static_cast<int>((rule & 2U) != 0U) + mono) * static_cast<int>(b != 0ULL) };
        if ((badA + badB) != 0) {
            err = "malformed instruction";
            return false;
        }
        instrs.push_back(BcInstr { static_cast<std::uint8_t>(op), static_cast<std::uint32_t>(a), static_cast<std::uint32_t>(b) });
    }
    return true;
}

/// Decode one function header, side-table, and instruction list.
/// @par Satisfies
/// REQ-WS-001-117
inline bool readBcFunction(ByteReader& r, BcModule& mod, std::string& err)
{
    std::string name;
    std::vector<std::pair<std::uint32_t, std::uint8_t>> params;
    std::vector<std::uint32_t> locals;
    std::vector<std::uint32_t> capArgs;
    std::uint64_t retT { 0ULL };
    std::uint64_t maxS { 0ULL };
    std::uint64_t pc { 0ULL };
    std::vector<BcInstr> instrs;
    const bool okName { readBcStr(r, name) };
    const bool okCount { readLeUint(r, 4U, pc) };
    if (((!okName) + (!okCount)) != 0) {
        err = "malformed function header";
        return false;
    }
    for (std::uint64_t j { 0ULL }; j < pc; ++j) {
        std::uint64_t pt { 0ULL };
        std::uint64_t cap { 0ULL };
        const bool okType { readLeUint(r, 4U, pt) };
        const bool okCap { readLeUint(r, 1U, cap) };
        if (((!okType) + (!okCap) + (cap > 1ULL)) != 0) {
            err = "malformed function parameter";
            return false;
        }
        params.emplace_back(static_cast<std::uint32_t>(pt), static_cast<std::uint8_t>(cap));
    }
    const bool okLocals { readU32Vec(r, locals, err) };
    const bool okReturn { readLeUint(r, 4U, retT) };
    const bool okStack { readLeUint(r, 4U, maxS) };
    const bool okCaps { readU32Vec(r, capArgs, err) };
    const bool okInstrs { readBcInstrs(r, instrs, err) };
    if (((!okLocals) + (!okReturn) + (!okStack) + (!okCaps) + (!okInstrs)) != 0) {
        if (err.empty()) {
            err = "invalid function body metadata";
        }
        return false;
    }
    mod.funcs.emplace_back(std::move(name), static_cast<std::uint32_t>(retT), static_cast<std::uint32_t>(maxS),
        std::move(params), std::move(locals), std::move(capArgs), std::move(instrs));
    return true;
}

/// Validate the fixed magic header, version, and flags prefix.
/// @par Satisfies
/// REQ-WS-001-118
inline bool readBcHeader(ByteReader& r, std::string& err)
{
    std::uint64_t version { 0ULL };
    std::uint64_t flags { 0ULL };
    const bool ok { (r.data.size() >= 8U) && (r.data.compare(0U, 4U, "WSBC") == 0)
        && readLeUint(r, 2U, version) && readLeUint(r, 2U, flags)
        && (version == 1ULL) && (flags == 0ULL) };
    if (!ok) {
        err = "invalid bytecode header";
    }
    return ok;
}

/// Decode one complete canonical binary bytecode stream into a BcModule.
/// @par Satisfies
/// REQ-WS-001-118
inline bool decodeBytecodeModule(const std::string& bytes, BcModule& mod,
    std::string& err)
{
    mod = BcModule { };
    ByteReader r { bytes, 4U };
    std::uint64_t kc { 0ULL };
    std::uint64_t fc { 0ULL };
    if (!readBcHeader(r, err) || !readBcTypeSection(r, mod, err)
        || !readBcCapSection(r, mod, err) || !readLeUint(r, 4U, kc)) {
        return false;
    }
    for (std::uint64_t i { 0ULL }; i < kc; ++i) {
        std::tuple<std::uint8_t, std::int64_t, std::uint64_t, std::u16string> kv;
        if (!readBcConst(r, kv, err)) {
            return false;
        }
        mod.consts.push_back(std::move(kv));
    }
    if (!readLeUint(r, 4U, fc) || (fc == 0ULL)) {
        err = "bytecode requires at least one function";
        return false;
    }
    for (std::uint64_t i { 0ULL }; i < fc; ++i) {
        if (!readBcFunction(r, mod, err)) {
            return false;
        }
    }
    if (r.pos != r.data.size()) {
        err = "trailing bytes after function table";
        return false;
    }
    return true;
}

/// Check record and union declarations and build their type environment.
/// @par Satisfies REQ-WS-001-118
inline bool verifyTypeDeclEntries(const BcModule& mod, ModuleEnv& env,
    StringSet& declNames, std::string& err)
{
    using Decl = std::tuple<std::uint8_t, std::string, std::vector<std::pair<std::string, std::uint32_t>>>;
    const auto canonical = [&](const std::string& text) {
        try {
            Lexer lex { text, "", 0U, 0U };
            lex.advance();
            return (static_cast<int>(parseType(lex, env) == text) * static_cast<int>(lex.token.empty())) != 0;
        } catch (const std::runtime_error&) {
            return false;
        }
    };
    const auto fail = [&](const char* message) { err = message; return false; };
    for (const Decl& d : mod.schema.first) {
        const std::string& name { std::get<1>(d) };
        const std::vector<std::pair<std::string, std::uint32_t>>& members { std::get<2>(d) };
        const int bad { static_cast<int>(std::get<0>(d) > 1U) + static_cast<int>(!isTypeName(name))
            + static_cast<int>(isReservedTypeName(name)) + static_cast<int>(!declNames.insert(name).second)
            + static_cast<int>(members.empty()) };
        if (bad != 0)
            return fail("invalid or duplicate type declaration");
        TypeDecl decl;
        decl.isRecord = std::get<0>(d) == 0U;
        StringSet memberNames;
        for (const std::pair<std::string, std::uint32_t>& f : members) {
            const bool valid { decl.isRecord ? isLowerName(f.first) : isTypeName(f.first) };
            const bool unit { f.second == 0xFFFFFFFFU };
            const int badMember { static_cast<int>(!valid) + static_cast<int>(f.first == "then")
                + static_cast<int>(!memberNames.insert(f.first).second) + static_cast<int>(decl.isRecord) * static_cast<int>(unit)
                + static_cast<int>(!unit) * static_cast<int>(f.second >= mod.types.size()) };
            if (badMember != 0)
                return fail("invalid field or variant declaration");
            std::string typeName;
            if (!unit) {
                typeName = mod.types[f.second].first;
                if (!canonical(typeName))
                    return fail("non-canonical or forward field type");
                decl.equatable = (static_cast<int>(decl.equatable) * static_cast<int>(isEquatable(env, typeName))) != 0;
                decl.boundaryClone = (static_cast<int>(decl.boundaryClone) + static_cast<int>(needsBoundaryClone(env, typeName))) != 0;
            }
            std::vector<std::pair<std::string, std::string>>* destinations[2] { &decl.variants, &decl.fields };
            destinations[decl.isRecord]->emplace_back(f.first, typeName);
        }
        env.typeOrder.push_back(name);
        env.types.emplace(name, std::move(decl));
    }
    return true;
}

/// Check capability declarations and add them to the type environment.
/// @par Satisfies REQ-WS-001-118
inline bool verifyCapDecls(const BcModule& mod, ModuleEnv& env,
    StringSet& declNames, std::string& err)
{
    using Op = std::tuple<std::string, std::vector<std::uint32_t>, std::uint32_t>;
    using Cap = std::pair<std::string, std::vector<Op>>;
    const auto canonical = [&](const std::string& text) {
        try {
            Lexer lex { text, "", 0U, 0U };
            lex.advance();
            return (static_cast<int>(parseType(lex, env) == text) * static_cast<int>(lex.token.empty())) != 0;
        } catch (const std::runtime_error&) {
            return false;
        }
    };
    const auto fail = [&](const char* message) { err = message; return false; };
    for (const Cap& c : mod.schema.second) {
        const int bad { static_cast<int>(!isTypeName(c.first)) + static_cast<int>(isReservedTypeName(c.first))
            + static_cast<int>(!declNames.insert(c.first).second) + static_cast<int>(c.second.empty()) };
        if (bad != 0)
            return fail("invalid or duplicate capability declaration");
        CapabilityDecl decl;
        StringSet opNames;
        for (const Op& op : c.second) {
            const std::string& name { std::get<0>(op) };
            const int badOp { static_cast<int>(!isLowerName(name)) + static_cast<int>(name == "then")
                + static_cast<int>(!opNames.insert(name).second) + static_cast<int>(std::get<2>(op) >= mod.types.size()) };
            if (badOp != 0)
                return fail("invalid capability operation");
            Signature sig;
            for (const std::uint32_t pt : std::get<1>(op)) {
                if ((pt >= mod.types.size()) || !canonical(mod.types[pt].first))
                    return fail("invalid capability parameter type");
                sig.params.push_back(mod.types[pt].first);
            }
            if (!canonical(mod.types[std::get<2>(op)].first))
                return fail("invalid capability result type");
            sig.result = mod.types[std::get<2>(op)].first;
            decl.ops.emplace_back(name, std::move(sig));
        }
        env.capOrder.push_back(c.first);
        env.capabilities.emplace(c.first, std::move(decl));
    }
    return true;
}

/// Check canonical type strings, exact flags, and all declaration sections.
/// @par Satisfies REQ-WS-001-118
inline bool verifyDeclsAndTypes(const BcModule& mod, std::string& err)
{
    ModuleEnv env;
    StringSet declNames;
    if (!verifyTypeDeclEntries(mod, env, declNames, err) || !verifyCapDecls(mod, env, declNames, err)) {
        return false;
    }
    const auto canonical = [&](const std::string& text) {
        try {
            Lexer lex { text, "", 0U, 0U };
            lex.advance();
            return (static_cast<int>(parseType(lex, env) == text) * static_cast<int>(lex.token.empty())) != 0;
        } catch (const std::runtime_error&) {
            return false;
        }
    };
    StringSet seen;
    for (const std::pair<std::string, std::uint8_t>& t : mod.types) {
        if (t.first.empty() || !seen.insert(t.first).second || !canonical(t.first)) {
            err = "non-canonical or duplicate type";
            return false;
        }
        const std::uint8_t flags { static_cast<std::uint8_t>(static_cast<std::uint32_t>(isEquatable(env, t.first))
            | (static_cast<std::uint32_t>(needsBoundaryClone(env, t.first)) << 1U)) };
        if (t.second != flags) {
            err = "incorrect type flags";
            return false;
        }
    }
    return true;
}

/// Check function names, signatures, local indices, and capability slots.
/// @par Satisfies REQ-WS-001-118
inline bool verifyFuncHeader(const BcModule& mod, std::size_t i,
    StringSet& fnNames, std::string& err)
{
    using Fn = std::tuple<std::string, std::uint32_t, std::uint32_t,
        std::vector<std::pair<std::uint32_t, std::uint8_t>>, std::vector<std::uint32_t>, std::vector<std::uint32_t>, std::vector<BcInstr>>;
    const Fn& fn { mod.funcs[i] };
    const std::string& name { std::get<0>(fn) };
    const std::vector<std::pair<std::uint32_t, std::uint8_t>>& params { std::get<3>(fn) };
    const int bad { static_cast<int>(!isLowerName(name)) + static_cast<int>(name == "then")
        + static_cast<int>(!fnNames.insert(name).second) + static_cast<int>(std::get<1>(fn) >= mod.types.size())
        + static_cast<int>(std::get<6>(fn).empty()) };
    if (bad != 0) {
        err = "invalid function header";
        return false;
    }
    for (const std::pair<std::uint32_t, std::uint8_t>& p : params) {
        const std::size_t limit { (p.second != 0U) ? mod.schema.second.size() : mod.types.size() };
        if (((p.second > 1U) + (p.first >= limit)) != 0) {
            err = "function parameter type index out of range";
            return false;
        }
    }
    for (const std::uint32_t lt : std::get<4>(fn)) {
        if (lt >= mod.types.size()) {
            err = "function local type index out of range";
            return false;
        }
    }
    for (const std::uint32_t slot : std::get<5>(fn)) {
        if (((slot >= params.size()) + ((slot < params.size()) && (params[slot].second == 0U))) != 0) {
            err = "invalid forwarded capability slot";
            return false;
        }
    }
    return true;
}

/// Resolve one intrinsic signature and its container operand.
/// @par Satisfies REQ-WS-001-118
inline bool verifyIntrinsicSignature(const BcModule& mod, const BcInstr& ins,
    Signature& out, std::string& err)
{
    static const char* const kNames[47] { "F64::abs", "F64::near", "I64::from_int", "F64::from_int", "Int::from_i64", "F64::from_i64", "Int::trunc_f64", "Int::floor_f64", "Int::ceil_f64", "Int::round_f64", "I64::trunc_f64", "I64::floor_f64", "I64::ceil_f64", "I64::round_f64", "Text::len", "Text::is_empty", "Text::concat", "Text::contains", "Text::starts_with", "Text::ends_with", "Text::code_unit_at", "Text::slice", "Bytes::empty", "Bytes::len", "Bytes::is_empty", "Bytes::get", "Bytes::push", "Bytes::from_list", "Bytes::to_list", "Bytes::concat", "Bytes::slice", "Bytes::from_utf8", "Bytes::to_utf8", "List::len", "List::is_empty", "List::get", "List::push", "List::concat", "List::slice", "Map::len", "Map::is_empty", "Map::contains_key", "Map::get", "Map::set", "Map::remove", "Map::keys", "Map::values" };
    const int bad { static_cast<int>(ins.op != 32U) + static_cast<int>(ins.a == 0U) + static_cast<int>(ins.a > 47U)
        + static_cast<int>(ins.a <= 33U) * static_cast<int>(ins.b != 0U)
        + static_cast<int>(ins.a > 33U) * static_cast<int>(ins.b >= mod.types.size()) };
    if (bad != 0) {
        err = "invalid intrinsic operand";
        return false;
    }
    const std::string qualified { kNames[ins.a - 1U] };
    try {
        if (ins.a <= 33U) {
            IntrinsicSpec spec;
            if (!resolveIntrinsic(qualified, spec)) {
                err = "unknown intrinsic";
                return false;
            }
            out = Signature { spec.params, spec.result };
            return true;
        }
        Lexer lex { };
        const std::string container { mod.types[ins.b].first };
        const std::string member { qualified.substr(qualified.find("::") + 2U) };
        if (ins.a <= 39U) {
            bindListIntrinsicFirstArg(lex, member, container, out.params, out.result);
        } else {
            bindMapIntrinsicFirstArg(lex, member, container, out.params, out.result);
        }
        return true;
    } catch (const std::runtime_error&) {
        err = "intrinsic container or result type mismatch";
        return false;
    }
}

/// Resolve one call signature and check targets and capability confinement.
/// @par Satisfies REQ-WS-001-118
inline bool verifyCallTarget(const BcModule& mod, std::size_t fnIdx,
    const BcInstr& ins, Signature& out, std::string& err)
{
    using Fn = std::tuple<std::string, std::uint32_t, std::uint32_t,
        std::vector<std::pair<std::uint32_t, std::uint8_t>>, std::vector<std::uint32_t>, std::vector<std::uint32_t>, std::vector<BcInstr>>;
    using Param = std::pair<std::uint32_t, std::uint8_t>;
    const auto fail = [&](const char* message) { err = message; return false; };
    if ((ins.op != 32U) + (ins.op != 33U) + (ins.op != 34U) == 3)
        return fail("unknown call opcode");
    if (ins.op == 32U)
        return verifyIntrinsicSignature(mod, ins, out, err);
    const std::vector<Param>& params { std::get<3>(mod.funcs[fnIdx]) };
    const std::vector<std::uint32_t>& capArgs { std::get<5>(mod.funcs[fnIdx]) };
    try {
        if (ins.op == 33U) {
            if ((static_cast<int>(ins.a >= fnIdx) + static_cast<int>(ins.b > capArgs.size())) != 0)
                return fail("CALL_FN target or capability offset invalid");
            const Fn& callee { mod.funcs.at(ins.a) };
            const std::vector<Param>& cp { std::get<3>(callee) };
            if ((static_cast<int>(std::none_of(params.begin(), params.end(), [](const Param& p) { return p.second != 0U; })) * static_cast<int>(std::any_of(cp.begin(), cp.end(), [](const Param& p) { return p.second != 0U; }))) != 0)
                return fail("zero-capability function calls a capability function");
            std::size_t off { ins.b };
            for (const Param& p : cp) {
                if (p.second == 0U)
                    out.params.push_back(mod.types.at(p.first).first);
                else {
                    const std::uint32_t slot { capArgs.at(off) };
                    const Param& forwarded { params.at(slot) };
                    if ((static_cast<int>(forwarded.second == 0U) + static_cast<int>(forwarded.first != p.first)) != 0)
                        return fail("CALL_FN capability slot mismatch");
                    off += 1U;
                }
            }
            out.result = mod.types.at(std::get<1>(callee)).first;
            return true;
        }
        const Param& receiver { params.at(ins.a) };
        if (receiver.second == 0U)
            return fail("CALL_CAP receiver is not a capability");
        const std::tuple<std::string, std::vector<std::uint32_t>, std::uint32_t>& op { mod.schema.second.at(receiver.first).second.at(ins.b) };
        for (const std::uint32_t pt : std::get<1>(op)) {
            out.params.push_back(mod.types.at(pt).first);
        }
        out.result = mod.types.at(std::get<2>(op)).first;
        return true;
    } catch (const std::out_of_range&) {
        return fail("call target or capability slot out of range");
    }
}

} // namespace compiler
