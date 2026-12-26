#pragma once

#include "bc_format.hpp"

#include <cstddef>
#include <cstdint>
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

/// Decode the user record and union declaration entries.
/// @par Satisfies
/// REQ-WS-001-118
inline bool readBcDeclList(ByteReader& r, BcModule& mod, std::string& err)
{
    std::uint64_t count { 0ULL };
    if (!readLeUint(r, 4U, count)) {
        err = "truncated type declarations";
        return false;
    }
    for (std::uint64_t i { 0ULL }; i < count; ++i) {
        std::uint64_t kind { 0ULL };
        std::uint64_t fc { 0ULL };
        std::string name;
        if (!readLeUint(r, 1U, kind) || (kind > 1ULL) || !readBcStr(r, name) || !readLeUint(r, 4U, fc)) {
            err = "malformed type declaration";
            return false;
        }
        std::vector<std::pair<std::string, std::uint32_t>> fields;
        for (std::uint64_t j { 0ULL }; j < fc; ++j) {
            std::string fn;
            std::uint64_t ft { 0ULL };
            if (!readBcStr(r, fn) || !readLeUint(r, 4U, ft)) {
                err = "malformed field or variant";
                return false;
            }
            fields.emplace_back(std::move(fn), static_cast<std::uint32_t>(ft));
        }
        mod.schema.first.emplace_back(static_cast<std::uint8_t>(kind), std::move(name), std::move(fields));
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
        if (!readBcStr(r, name) || !readLeUint(r, 1U, tf) || (tf > 3ULL)) {
            err = "malformed type table entry";
            return false;
        }
        mod.types.emplace_back(std::move(name), static_cast<std::uint8_t>(tf));
    }
    return readBcDeclList(r, mod, err);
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
        instrs.push_back(BcInstr { static_cast<std::uint8_t>(op), static_cast<std::uint32_t>(a), static_cast<std::uint32_t>(b) });
    }
    return true;
}

/// Decode parameter list and instruction list following a function name.
/// @par Satisfies
/// REQ-WS-001-119
inline bool readBcFuncParams(ByteReader& r,
    std::vector<std::pair<std::uint32_t, std::uint8_t>>& params,
    std::string& err)
{
    std::uint64_t pc { 0ULL };
    if (!readLeUint(r, 4U, pc)) {
        err = "malformed function header";
        return false;
    }
    for (std::uint64_t j { 0ULL }; j < pc; ++j) {
        std::uint64_t pt { 0ULL };
        std::uint64_t cap { 0ULL };
        if (!readLeUint(r, 4U, pt) || !readLeUint(r, 1U, cap) || (cap > 1ULL)) {
            err = "malformed function parameter";
            return false;
        }
        params.emplace_back(static_cast<std::uint32_t>(pt), static_cast<std::uint8_t>(cap));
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
    std::vector<BcInstr> instrs;
    if (!readBcStr(r, name) || !readBcFuncParams(r, params, err)
        || !readU32Vec(r, locals, err) || !readLeUint(r, 4U, retT)
        || !readLeUint(r, 4U, maxS) || !readU32Vec(r, capArgs, err)
        || !readBcInstrs(r, instrs, err)) {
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

/// Check capability declaration names and operation signatures.
/// @par Satisfies
/// REQ-WS-001-118
inline bool verifyCapDecls(const BcModule& mod,
    std::set<std::string>& declNames, std::string& err)
{
    for (const std::pair<std::string,
             std::vector<std::tuple<std::string, std::vector<std::uint32_t>,
                 std::uint32_t>>>& c : mod.schema.second) {
        if (c.first.empty() || (c.first == "then") || !declNames.insert(c.first).second) {
            err = "invalid or duplicate capability declaration";
            return false;
        }
        for (const std::tuple<std::string, std::vector<std::uint32_t>, std::uint32_t>& op : c.second) {
            if (std::get<0>(op).empty() || (std::get<0>(op) == "then") || (std::get<2>(op) >= mod.types.size())) {
                err = "invalid capability operation";
                return false;
            }
            for (const std::uint32_t pt : std::get<1>(op)) {
                if (pt >= mod.types.size()) {
                    err = "capability parameter type index out of range";
                    return false;
                }
            }
        }
    }
    return true;
}

/// Check record and union declaration names and field type bounds.
/// @par Satisfies
/// REQ-WS-001-119
inline bool verifyTypeDeclEntries(const BcModule& mod,
    std::set<std::string>& declNames, std::string& err)
{
    for (const std::tuple<std::uint8_t, std::string,
             std::vector<std::pair<std::string, std::uint32_t>>>& d : mod.schema.first) {
        const std::string& name { std::get<1>(d) };
        if (name.empty() || (name == "then") || !declNames.insert(name).second) {
            err = "invalid or duplicate type declaration";
            return false;
        }
        for (const std::pair<std::string, std::uint32_t>& f : std::get<2>(d)) {
            const bool badType { (f.second != 0xFFFFFFFFU) && (f.second >= mod.types.size()) };
            if (f.first.empty() || (f.first == "then") || badType) {
                err = "invalid field or variant declaration";
                return false;
            }
        }
    }
    return true;
}

/// Check that type table entries are unique and declaration names are valid.
/// @par Satisfies
/// REQ-WS-001-118
inline bool verifyDeclsAndTypes(const BcModule& mod, std::string& err)
{
    std::set<std::string> seenTypes;
    for (const std::pair<std::string, std::uint8_t>& t : mod.types) {
        if (t.first.empty() || !seenTypes.insert(t.first).second) {
            err = "duplicate or empty type table entry";
            return false;
        }
    }
    std::set<std::string> declNames;
    if (!verifyTypeDeclEntries(mod, declNames, err)) {
        return false;
    }
    if (!verifyCapDecls(mod, declNames, err)) {
        return false;
    }
    for (const std::pair<std::string,
             std::vector<std::tuple<std::string, std::vector<std::uint32_t>,
                 std::uint32_t>>>& c : mod.schema.second) {
        if (seenTypes.contains(c.first)) {
            err = "capability name appears in type table";
            return false;
        }
    }
    return true;
}

/// Check CALL_FN target ordering and forwarded capability slot types.
/// @par Satisfies
/// REQ-WS-001-119
inline bool verifyCallFnTarget(const BcModule& mod, std::size_t fnIdx,
    const BcInstr& ins, std::string& err)
{
    if (ins.a >= fnIdx) {
        err = "CALL_FN target must precede caller";
        return false;
    }
    const std::vector<std::pair<std::uint32_t, std::uint8_t>>& params { std::get<3>(mod.funcs[fnIdx]) };
    const std::vector<std::uint32_t>& capArgs { std::get<5>(mod.funcs[fnIdx]) };
    std::size_t off { static_cast<std::size_t>(ins.b) };
    for (const std::pair<std::uint32_t, std::uint8_t>& cp : std::get<3>(mod.funcs[ins.a])) {
        if (cp.second != 0U) {
            const bool okSlot { (off < capArgs.size()) && (capArgs[off] < params.size()) && (params[capArgs[off]].second != 0U) && (params[capArgs[off]].first == cp.first) };
            if (!okSlot) {
                err = "CALL_FN capArgs slot mismatch or out of bounds";
                return false;
            }
            off += 1U;
        }
    }
    return true;
}

/// Check CALL_FN and CALL_CAP instruction bounds against module tables.
/// @par Satisfies
/// REQ-WS-001-118
inline bool verifyCallTarget(const BcModule& mod, std::size_t fnIdx,
    const BcInstr& ins, std::string& err)
{
    if (ins.op == 33U) {
        return verifyCallFnTarget(mod, fnIdx, ins, err);
    }
    const std::vector<std::pair<std::uint32_t, std::uint8_t>>& params { std::get<3>(mod.funcs[fnIdx]) };
    const bool isCap { (ins.a < params.size()) && (params[ins.a].second != 0U) };
    const std::uint32_t capIdx { isCap ? params[ins.a].first : 0U };
    const bool okCap { isCap && (capIdx < mod.schema.second.size()) && (ins.b < mod.schema.second[capIdx].second.size()) };
    err = okCap ? err : "CALL_CAP receiver or op out of range";
    return okCap;
}

/// Check one relational or intrinsic instruction operand constraint.
/// @par Satisfies
/// REQ-WS-001-118
inline bool verifyRelOrIntr(const BcModule& mod, const BcInstr& ins,
    std::string& err)
{
    if (ins.op == 32U) {
        const bool inRange { (ins.a >= 1U) && (ins.a <= 47U) };
        const std::uint32_t limit { (ins.a <= 33U) ? 1U : static_cast<std::uint32_t>(mod.types.size()) };
        if (!inRange || (ins.b >= limit)) {
            err = "invalid intrinsic operand";
            return false;
        }
        return true;
    }
    if ((ins.a >= mod.types.size()) || (ins.b != 0U)) {
        err = "relational operand out of range";
        return false;
    }
    const std::string& tn { mod.types[ins.a].first };
    static const std::set<std::string> kNumeric { "int", "i64", "f64" };
    if (!kNumeric.contains(tn)) {
        err = "relational opcode forbids non-numeric type";
        return false;
    }
    return true;
}

/// Check that unused operands equal zero and jump targets stay in bounds.
/// @par Satisfies
/// REQ-WS-001-118
inline bool verifyInstrOperands(const BcModule& mod, std::size_t fnIdx,
    std::string& err)
{
    const std::size_t slots { std::get<3>(mod.funcs[fnIdx]).size() + std::get<4>(mod.funcs[fnIdx]).size() };
    const std::vector<BcInstr>& instrs { std::get<6>(mod.funcs[fnIdx]) };
    // Kind: 0=const, 1=slot, 2=none, 3=jump, 4=type, 5=rel, 6=intr, 7=call, 8=skip.
    static constexpr std::uint8_t kKind[35] {
        0U, 1U, 1U, 2U, 2U, 3U, 3U, 3U, 2U, 4U, 2U, 4U, 4U, 4U, 4U, 4U,
        5U, 5U, 5U, 5U, 4U, 4U, 8U, 4U, 4U, 4U, 4U, 8U, 8U, 8U, 8U, 8U,
        6U, 7U, 7U
    };
    const std::size_t lim[5] { mod.consts.size(), slots, 1U, instrs.size(), mod.types.size() };
    for (const BcInstr& ins : instrs) {
        const std::uint8_t k { kKind[ins.op] };
        if ((k <= 4U) && ((ins.a >= lim[k]) || (ins.b != 0U))) {
            err = "instruction operand out of range";
            return false;
        }
        if (((k == 5U) || (k == 6U)) && !verifyRelOrIntr(mod, ins, err)) {
            return false;
        }
        if ((k == 7U) && !verifyCallTarget(mod, fnIdx, ins, err)) {
            return false;
        }
    }
    return true;
}

/// Merge refinement state into one target instruction and queue changes.
/// @par Satisfies
/// REQ-WS-001-119
inline void mergeRefState(
    std::size_t target,
    const std::map<std::uint32_t, std::uint32_t>& st,
    std::vector<std::map<std::uint32_t, std::uint32_t>>& refAt,
    std::vector<bool>& reach,
    std::vector<std::size_t>& work)
{
    if (target >= reach.size()) {
        return;
    }
    if (!reach[target]) {
        reach[target] = true;
        refAt[target] = st;
        work.push_back(target);
        return;
    }
    std::map<std::uint32_t, std::uint32_t> merged;
    for (const std::pair<const std::uint32_t, std::uint32_t>& kv : refAt[target]) {
        const std::map<std::uint32_t, std::uint32_t>::const_iterator it { st.find(kv.first) };
        if ((it != st.end()) && (it->second == kv.second)) {
            merged.emplace(kv.first, kv.second);
        }
    }
    if (merged != refAt[target]) {
        refAt[target] = std::move(merged);
        work.push_back(target);
    }
}

/// Advance refinement state across one branch or linear instruction.
/// @par Satisfies
/// REQ-WS-001-119
inline bool stepFlowInstruction(
    const std::vector<BcInstr>& instrs, std::size_t pc,
    std::vector<std::map<std::uint32_t, std::uint32_t>>& refAt,
    std::vector<bool>& reach, std::vector<std::size_t>& work)
{
    const BcInstr& ins { instrs[pc] };
    std::map<std::uint32_t, std::uint32_t> nextRef { refAt[pc] };
    if (ins.op == 2U) {
        nextRef.erase(ins.a);
    }
    if (ins.op == 5U) {
        mergeRefState(ins.a, nextRef, refAt, reach, work);
        return true;
    }
    if ((ins.op == 6U) || (ins.op == 7U)) {
        std::map<std::uint32_t, std::uint32_t> trueRef { nextRef };
        if ((pc > 0U) && (instrs[pc - 1U].op == 30U)) {
            (ins.op == 7U ? trueRef : nextRef)[instrs[pc - 1U].a] = instrs[pc - 1U].b;
        }
        mergeRefState(ins.a, trueRef, refAt, reach, work);
        mergeRefState(pc + 1U, nextRef, refAt, reach, work);
        return true;
    }
    if (ins.op == 8U) {
        return true;
    }
    if ((pc + 1U) >= instrs.size()) {
        return false;
    }
    mergeRefState(pc + 1U, nextRef, refAt, reach, work);
    return true;
}

/// Check that every instruction is reachable and UNWRAP_PAYLOAD is refined.
/// @par Satisfies
/// REQ-WS-001-119
inline bool verifyReachAndRefinement(const BcModule& mod, std::size_t fnIdx,
    std::string& err)
{
    const std::vector<BcInstr>& instrs { std::get<6>(mod.funcs[fnIdx]) };
    std::vector<bool> reach(instrs.size(), false);
    std::vector<std::map<std::uint32_t, std::uint32_t>> refAt(instrs.size());
    std::vector<std::size_t> work { 0U };
    reach[0U] = true;
    while (!work.empty()) {
        const std::size_t pc { work.back() };
        work.pop_back();
        const BcInstr& ins { instrs[pc] };
        if (ins.op == 31U) {
            const std::map<std::uint32_t, std::uint32_t>::const_iterator found { refAt[pc].find(ins.a) };
            if ((found == refAt[pc].end()) || (found->second != ins.b)) {
                err = "unrefined UNWRAP_PAYLOAD instruction";
                return false;
            }
        }
        if (!stepFlowInstruction(instrs, pc, refAt, reach, work)) {
            err = "missing RET at end of function";
            return false;
        }
    }
    for (const bool r : reach) {
        if (!r) {
            err = "unreachable instruction detected";
            return false;
        }
    }
    return true;
}

/// Check function name, return type, parameter, and local indices.
/// @par Satisfies
/// REQ-WS-001-119
inline bool verifyFuncHeader(const BcModule& mod, std::size_t i,
    std::set<std::string>& fnNames, std::string& err)
{
    const std::string& nm { std::get<0>(mod.funcs[i]) };
    if (nm.empty() || (nm == "then") || !fnNames.insert(nm).second || (std::get<1>(mod.funcs[i]) >= mod.types.size())) {
        err = "invalid function header";
        return false;
    }
    for (const std::pair<std::uint32_t, std::uint8_t>& p : std::get<3>(mod.funcs[i])) {
        if (p.first >= ((p.second != 0U) ? mod.schema.second.size() : mod.types.size())) {
            err = "function parameter type index out of range";
            return false;
        }
    }
    for (const std::uint32_t lt : std::get<4>(mod.funcs[i])) {
        if (lt >= mod.types.size()) {
            err = "function local type index out of range";
            return false;
        }
    }
    return true;
}

/// Verify declarations, capability confinement, operands, and control flow.
/// @par Satisfies
/// REQ-WS-001-119
inline bool verifyBytecodeModule(const BcModule& mod, std::string& err)
{
    if (mod.funcs.empty() || !verifyDeclsAndTypes(mod, err)) {
        err = err.empty() ? "empty function table" : err;
        return false;
    }
    std::set<std::string> fnNames;
    for (std::size_t i { 0U }; i < mod.funcs.size(); ++i) {
        if (!verifyFuncHeader(mod, i, fnNames, err)
            || !verifyInstrOperands(mod, i, err)
            || !verifyReachAndRefinement(mod, i, err)) {
            return false;
        }
    }
    return true;
}

} // namespace compiler
