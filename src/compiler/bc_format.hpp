#pragma once

#include "ir.hpp"

#include <bit>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <map>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace compiler {

/// Fixed 9-byte encoded bytecode instruction with two 32-bit operands.
/// @par Satisfies
/// REQ-WS-001-114
struct BcInstr final {
    /// Opcode number in range 0 to 34.
    /// @par Satisfies
    /// REQ-WS-001-114
    std::uint8_t op = 0U;
    /// Primary unsigned 32-bit operand or zero when unused.
    /// @par Satisfies
    /// REQ-WS-001-114
    std::uint32_t a = 0U;
    /// Secondary unsigned 32-bit operand or zero when unused.
    /// @par Satisfies
    /// REQ-WS-001-114
    std::uint32_t b = 0U;
};

/// Canonical bytecode module sections ready for encoding or verification.
/// @par Satisfies
/// REQ-WS-001-114
struct BcModule final {
    /// Canonical type table entries with equatable and clone flag bits.
    /// @par Satisfies
    /// REQ-WS-001-114
    std::vector<std::pair<std::string, std::uint8_t>> types;
    /// Declared user types and capability interfaces in declaration order.
    /// @par Satisfies
    /// REQ-WS-001-114
    std::pair<
        std::vector<std::tuple<std::uint8_t, std::string,
            std::vector<std::pair<std::string, std::uint32_t>>>>,
        std::vector<std::pair<std::string,
            std::vector<std::tuple<std::string, std::vector<std::uint32_t>,
                std::uint32_t>>>>>
        schema;
    /// Tagged constant pool entries storing scalars and text code units.
    /// @par Satisfies
    /// REQ-WS-001-114
    std::vector<std::tuple<std::uint8_t, std::int64_t, std::uint64_t,
        std::u16string>>
        consts;
    /// Lowered function table entries in source declaration order.
    /// @par Satisfies
    /// REQ-WS-001-114
    std::vector<std::tuple<std::string, std::uint32_t, std::uint32_t,
        std::vector<std::pair<std::uint32_t, std::uint8_t>>,
        std::vector<std::uint32_t>, std::vector<std::uint32_t>,
        std::vector<BcInstr>>>
        funcs;
};

/// Return the canonical type index for typeName, inserting it when missing.
/// @par Satisfies
/// REQ-WS-001-115
inline std::uint32_t bcInternType(BcModule& mod, const std::string& typeName,
    std::uint8_t flags)
{
    for (std::size_t i { 0U }; i < mod.types.size(); ++i) {
        if (mod.types[i].first == typeName) {
            return static_cast<std::uint32_t>(i);
        }
    }
    const std::uint32_t idx { static_cast<std::uint32_t>(mod.types.size()) };
    mod.types.emplace_back(typeName, flags);
    return idx;
}

/// Normalise negative zero to positive zero and reject non-finite doubles.
/// @par Satisfies
/// REQ-WS-001-116
inline std::uint64_t canonF64Bits(double value)
{
    if (!std::isfinite(value)) {
        throw std::runtime_error("non-finite floating-point constant");
    }
    if (std::fpclassify(value) == FP_ZERO) {
        return 0ULL;
    }
    return std::bit_cast<std::uint64_t>(value);
}

/// Append one unsigned 16-bit integer in little-endian byte order.
/// @par Satisfies
/// REQ-WS-001-116
inline void writeLeU16(std::string& out, std::uint16_t value)
{
    const std::uint32_t wide { static_cast<std::uint32_t>(value) };
    out.push_back(static_cast<char>(wide & 0xFFU));
    out.push_back(static_cast<char>((wide >> 8U) & 0xFFU));
}

/// Append one unsigned 32-bit integer in little-endian byte order.
/// @par Satisfies
/// REQ-WS-001-116
inline void writeLeU32(std::string& out, std::uint32_t value)
{
    out.push_back(static_cast<char>(value & 0xFFU));
    out.push_back(static_cast<char>((value >> 8U) & 0xFFU));
    out.push_back(static_cast<char>((value >> 16U) & 0xFFU));
    out.push_back(static_cast<char>((value >> 24U) & 0xFFU));
}

/// Append one unsigned 64-bit integer in little-endian byte order.
/// @par Satisfies
/// REQ-WS-001-116
inline void writeLeU64(std::string& out, std::uint64_t value)
{
    writeLeU32(out, static_cast<std::uint32_t>(value & 0xFFFFFFFFULL));
    writeLeU32(out, static_cast<std::uint32_t>((value >> 32U) & 0xFFFFFFFFULL));
}

/// Append one `UTF-8` string prefixed by its 32-bit byte length.
/// @par Satisfies
/// REQ-WS-001-116
inline void writeBcStr(std::string& out, const std::string& text)
{
    writeLeU32(out, static_cast<std::uint32_t>(text.size()));
    out.append(text);
}

/// Append one function entry and its capability side-table to the stream.
/// @par Satisfies
/// REQ-WS-001-115
inline void writeBcFunction(
    std::string& out,
    const std::tuple<std::string, std::uint32_t, std::uint32_t,
        std::vector<std::pair<std::uint32_t, std::uint8_t>>,
        std::vector<std::uint32_t>, std::vector<std::uint32_t>,
        std::vector<BcInstr>>& fn)
{
    writeBcStr(out, std::get<0>(fn));
    const std::vector<std::pair<std::uint32_t, std::uint8_t>>& params { std::get<3>(fn) };
    writeLeU32(out, static_cast<std::uint32_t>(params.size()));
    for (const std::pair<std::uint32_t, std::uint8_t>& p : params) {
        writeLeU32(out, p.first);
        out.push_back(static_cast<char>(p.second));
    }
    const std::vector<std::uint32_t>& locals { std::get<4>(fn) };
    writeLeU32(out, static_cast<std::uint32_t>(locals.size()));
    for (const std::uint32_t loc : locals) {
        writeLeU32(out, loc);
    }
    writeLeU32(out, std::get<1>(fn));
    writeLeU32(out, std::get<2>(fn));
    const std::vector<std::uint32_t>& capArgs { std::get<5>(fn) };
    writeLeU32(out, static_cast<std::uint32_t>(capArgs.size()));
    for (const std::uint32_t slot : capArgs) {
        writeLeU32(out, slot);
    }
    const std::vector<BcInstr>& instrs { std::get<6>(fn) };
    writeLeU32(out, static_cast<std::uint32_t>(instrs.size()));
    for (const BcInstr& ins : instrs) {
        out.push_back(static_cast<char>(ins.op));
        writeLeU32(out, ins.a);
        writeLeU32(out, ins.b);
    }
}

/// Append type declarations and capability interfaces to the binary stream.
/// @par Satisfies
/// REQ-WS-001-116
inline void writeBcSchemas(std::string& out, const BcModule& mod)
{
    writeLeU32(out, static_cast<std::uint32_t>(mod.schema.first.size()));
    for (const std::tuple<std::uint8_t, std::string,
             std::vector<std::pair<std::string, std::uint32_t>>>& d :
        mod.schema.first) {
        out.push_back(static_cast<char>(std::get<0>(d)));
        writeBcStr(out, std::get<1>(d));
        writeLeU32(out, static_cast<std::uint32_t>(std::get<2>(d).size()));
        for (const std::pair<std::string, std::uint32_t>& f : std::get<2>(d)) {
            writeBcStr(out, f.first);
            writeLeU32(out, f.second);
        }
    }
    writeLeU32(out, static_cast<std::uint32_t>(mod.schema.second.size()));
    for (const std::pair<std::string,
             std::vector<std::tuple<std::string, std::vector<std::uint32_t>,
                 std::uint32_t>>>& c : mod.schema.second) {
        writeBcStr(out, c.first);
        writeLeU32(out, static_cast<std::uint32_t>(c.second.size()));
        for (const std::tuple<std::string, std::vector<std::uint32_t>,
                 std::uint32_t>& op : c.second) {
            writeBcStr(out, std::get<0>(op));
            writeLeU32(out, static_cast<std::uint32_t>(std::get<1>(op).size()));
            for (const std::uint32_t pt : std::get<1>(op)) {
                writeLeU32(out, pt);
            }
            writeLeU32(out, std::get<2>(op));
        }
    }
}

/// Append the constant pool entries to the binary stream.
/// @par Satisfies
/// REQ-WS-001-116
inline void writeBcConsts(std::string& out, const BcModule& mod)
{
    writeLeU32(out, static_cast<std::uint32_t>(mod.consts.size()));
    for (const std::tuple<std::uint8_t, std::int64_t, std::uint64_t,
             std::u16string>& k : mod.consts) {
        const std::uint8_t tag { std::get<0>(k) };
        out.push_back(static_cast<char>(tag));
        if (tag == 0U) {
            writeLeU32(out, static_cast<std::uint32_t>(std::get<1>(k)));
        } else if (tag == 1U) {
            writeLeU64(out, static_cast<std::uint64_t>(std::get<1>(k)));
        } else if (tag == 2U) {
            writeLeU64(out, canonF64Bits(std::bit_cast<double>(std::get<2>(k))));
        } else if (tag == 3U) {
            out.push_back(static_cast<char>((std::get<1>(k) != 0) ? 1U : 0U));
        } else {
            const std::u16string& txt { std::get<3>(k) };
            writeLeU32(out, static_cast<std::uint32_t>(txt.size()));
            for (const char16_t u : txt) {
                writeLeU16(out, static_cast<std::uint16_t>(u));
            }
        }
    }
}

/// Encode a canonical bytecode module into its binary little-endian stream.
/// @par Satisfies
/// REQ-WS-001-116
inline std::string encodeBytecodeModule(const BcModule& mod)
{
    std::string out;
    out.append("WSBC", 4U);
    writeLeU16(out, 1U);
    writeLeU16(out, 0U);
    writeLeU32(out, static_cast<std::uint32_t>(mod.types.size()));
    for (const std::pair<std::string, std::uint8_t>& t : mod.types) {
        writeBcStr(out, t.first);
        out.push_back(static_cast<char>(t.second));
    }
    writeBcSchemas(out, mod);
    writeBcConsts(out, mod);
    writeLeU32(out, static_cast<std::uint32_t>(mod.funcs.size()));
    for (const std::tuple<std::string, std::uint32_t, std::uint32_t,
             std::vector<std::pair<std::uint32_t, std::uint8_t>>,
             std::vector<std::uint32_t>, std::vector<std::uint32_t>,
             std::vector<BcInstr>>& fn : mod.funcs) {
        writeBcFunction(out, fn);
    }
    return out;
}

/// Add one tagged scalar or text constant to the pool and return its index.
/// @par Satisfies
/// REQ-WS-001-115
inline std::uint32_t bcAddConst(BcModule& mod, std::uint8_t tag,
    std::int64_t iVal, std::uint64_t bits,
    const std::u16string& text)
{
    const std::uint64_t cleanBits {
        (tag == 2U) ? canonF64Bits(std::bit_cast<double>(bits)) : bits
    };
    for (std::size_t i { 0U }; i < mod.consts.size(); ++i) {
        const std::tuple<std::uint8_t, std::int64_t, std::uint64_t,
            std::u16string>& e { mod.consts[i] };
        if ((std::get<0>(e) == tag) && (std::get<1>(e) == iVal)
            && (std::get<2>(e) == cleanBits) && (std::get<3>(e) == text)) {
            return static_cast<std::uint32_t>(i);
        }
    }
    const std::uint32_t idx { static_cast<std::uint32_t>(mod.consts.size()) };
    mod.consts.emplace_back(tag, iVal, cleanBits, text);
    return idx;
}

/// Map a qualified built-in intrinsic name to its closed identifier 1 to 47.
/// @par Satisfies
/// REQ-WS-001-115
inline std::uint32_t bcIntrinsicId(const std::string& name)
{
    static const char* const kNames[47] { "F64::abs", "F64::near", "I64::from_int", "F64::from_int", "Int::from_i64", "F64::from_i64", "Int::trunc_f64", "Int::floor_f64", "Int::ceil_f64", "Int::round_f64", "I64::trunc_f64", "I64::floor_f64", "I64::ceil_f64", "I64::round_f64", "Text::len", "Text::is_empty", "Text::concat", "Text::contains", "Text::starts_with", "Text::ends_with", "Text::code_unit_at", "Text::slice", "Bytes::empty", "Bytes::len", "Bytes::is_empty", "Bytes::get", "Bytes::push", "Bytes::from_list", "Bytes::to_list", "Bytes::concat", "Bytes::slice", "Bytes::from_utf8", "Bytes::to_utf8", "List::len", "List::is_empty", "List::get", "List::push", "List::concat", "List::slice", "Map::len", "Map::is_empty", "Map::contains_key", "Map::get", "Map::set", "Map::remove", "Map::keys", "Map::values" };
    for (std::uint32_t i { 0U }; i < 47U; ++i) {
        if (name == kNames[i]) {
            return i + 1U;
        }
    }
    return 0U;
}

/// Emit one scalar or text constant instruction from an intermediate expression.
/// @par Satisfies
/// REQ-WS-001-115
inline void bcEmitIrScalar(const IrModule& ir, const IrExpr& ex,
    BcModule& bc, std::vector<BcInstr>& instrs)
{
    if (ex.kind == 0U) {
        const std::int32_t iv { static_cast<std::int32_t>(ir.pool[ex.childStart]) };
        instrs.push_back(BcInstr { 0U, bcAddConst(bc, 0U, static_cast<std::int64_t>(iv), 0ULL, { }), 0U });
        return;
    }
    if ((ex.kind == 1U) || (ex.kind == 2U)) {
        const std::uint64_t lo { static_cast<std::uint64_t>(ir.pool[ex.childStart]) };
        const std::uint64_t hi { static_cast<std::uint64_t>(ir.pool[ex.childStart + 1U]) };
        const std::uint64_t bits { lo | (hi << 32U) };
        const std::int64_t iv { (ex.kind == 1U) ? static_cast<std::int64_t>(bits) : 0 };
        instrs.push_back(BcInstr { 0U, bcAddConst(bc, ex.kind, iv, (ex.kind == 2U) ? bits : 0ULL, { }), 0U });
        return;
    }
    if (ex.kind == 3U) {
        instrs.push_back(BcInstr { 0U, bcAddConst(bc, 3U, static_cast<std::int64_t>(ex.payload), 0ULL, { }), 0U });
        return;
    }
    std::u16string txt;
    for (std::uint32_t i { 0U }; i < ex.childCount; ++i) {
        txt.push_back(static_cast<char16_t>(ir.pool[ex.childStart + i]));
    }
    instrs.push_back(BcInstr { 0U, bcAddConst(bc, 4U, 0, 0ULL, txt), 0U });
}

/// Emit one postfix intermediate expression node into bytecode instructions.
/// @par Satisfies
/// REQ-WS-001-115
inline void bcEmitIrPost(const IrModule& ir, const IrExpr& ex,
    BcModule& bc, std::vector<std::uint32_t>& capArgs,
    std::vector<BcInstr>& instrs)
{
    if (ex.kind <= 4U) {
        bcEmitIrScalar(ir, ex, bc, instrs);
        return;
    }
    static constexpr std::uint8_t kOp[21] {
        0U, 0U, 0U, 0U, 0U, 1U, 9U, 10U, 0U, 0U, 0U,
        22U, 23U, 26U, 2U, 27U, 28U, 29U, 32U, 33U, 34U
    };
    if (ex.kind == 15U) {
        for (std::uint32_t i { 0U }; i < ex.payload; ++i) {
            instrs.push_back(BcInstr { 1U, ir.pool[ex.childStart + ex.payload + i], 0U });
        }
        instrs.push_back(BcInstr { 27U, ex.typeIdx, ex.payload });
        return;
    }
    if (ex.kind == 19U) {
        const std::uint32_t off { static_cast<std::uint32_t>(capArgs.size()) };
        for (std::uint32_t i { 0U }; i < ex.typeIdx; ++i) {
            capArgs.push_back(ir.pool[ex.childStart + (ex.childCount - ex.typeIdx) + i]);
        }
        instrs.push_back(BcInstr { 33U, ex.payload, off });
        return;
    }
    const std::uint8_t op { (ex.kind == 8U) ? static_cast<std::uint8_t>(ex.payload) : kOp[ex.kind] };
    // Encoding mode: 0=(pay,0), 1=(pay,ty), 2=(ty,0), 3=(0,0), 4=(ty,cnt), 5=(ty,pay).
    static constexpr std::uint8_t kFmt[21] {
        0U, 0U, 0U, 0U, 0U, 0U, 2U, 3U, 2U, 0U, 0U,
        4U, 2U, 2U, 0U, 0U, 5U, 5U, 1U, 0U, 1U
    };
    const std::uint32_t opsA[6] { ex.payload, ex.payload, ex.typeIdx, 0U, ex.typeIdx, ex.typeIdx };
    const std::uint32_t opsB[6] { 0U, ex.typeIdx, 0U, 0U, ex.childCount, ex.payload };
    const std::uint8_t fmt { kFmt[ex.kind] };
    instrs.push_back(BcInstr { op, opsA[fmt], opsB[fmt] });
}

/// Lower one intermediate expression tree iteratively into linear instructions.
/// @par Satisfies
/// REQ-WS-001-115
inline void bcEmitIrExpr(const IrModule& ir, std::uint32_t rootId,
    BcModule& bc, std::vector<std::uint32_t>& capArgs,
    std::vector<BcInstr>& instrs)
{
    std::vector<std::pair<std::uint8_t, std::uint32_t>> work { { 0U, rootId } };
    while (!work.empty()) {
        const std::pair<std::uint8_t, std::uint32_t> cur { work.back() };
        work.pop_back();
        if (cur.first == 2U) {
            const std::uint32_t jEnd { static_cast<std::uint32_t>(instrs.size()) };
            instrs.push_back(BcInstr { 5U, 0U, 0U });
            instrs[cur.second].a = static_cast<std::uint32_t>(instrs.size());
            const std::pair<std::uint8_t, std::uint32_t> right { work.back() };
            work.pop_back();
            work.emplace_back(3U, jEnd);
            work.push_back(right);
        } else if (cur.first == 3U) {
            instrs[cur.second].a = static_cast<std::uint32_t>(instrs.size());
        } else if (cur.first == 4U) {
            work.emplace_back(2U, static_cast<std::uint32_t>(instrs.size()));
            work.emplace_back(5U, cur.second);
            instrs.push_back(BcInstr { static_cast<std::uint8_t>(16U - cur.second), 0U, 0U });
        } else if (cur.first == 5U) {
            instrs.push_back(BcInstr { 0U, bcAddConst(bc, 3U, static_cast<std::int64_t>(cur.second == 10U), 0ULL, { }), 0U });
        } else if (cur.first == 1U) {
            bcEmitIrPost(ir, ir.exprs[cur.second], bc, capArgs, instrs);
        } else {
            const IrExpr& ex { ir.exprs[cur.second] };
            if ((ex.kind == 9U) || (ex.kind == 10U)) {
                work.insert(work.end(), { { 0U, ir.pool[ex.childStart + 1U] }, { 4U, ex.kind }, { 0U, ir.pool[ex.childStart] } });
                continue;
            }
            work.emplace_back(1U, cur.second);
            const std::uint32_t kids { (ex.kind <= 4U) ? 0U : (ex.childCount - ((ex.kind == 15U) ? ex.payload : (static_cast<std::uint32_t>(ex.kind == 19U) * ex.typeIdx))) };
            for (std::uint32_t i { kids }; i > 0U; --i) {
                work.emplace_back(0U, ir.pool[ex.childStart + i - 1U]);
            }
        }
    }
}

/// Emit one loop header or match arm continuation for bytecode lowering.
/// The last tag test must reach an explicit default with zero instructions.
/// @par Satisfies
/// REQ-WS-001-115
inline void bcEmitIrControl(const IrModule& ir,
    const std::tuple<std::uint8_t, std::uint32_t, std::uint32_t>& cur,
    std::vector<std::tuple<std::uint8_t, std::uint32_t, std::uint32_t>>& work,
    std::tuple<BcModule&, std::vector<std::uint32_t>&, std::vector<BcInstr>&,
        std::vector<std::pair<std::uint32_t, std::uint32_t>>&,
        std::vector<std::uint32_t>&>& ctx)
{
    BcModule& bc { std::get<0>(ctx) };
    std::vector<BcInstr>& instrs { std::get<2>(ctx) };
    const std::uint32_t a { std::get<1>(cur) };
    const std::uint32_t b { std::get<2>(cur) };
    if (std::get<0>(cur) == 3U) {
        const IrStmt& st { ir.stmts[a] };
        const std::uint32_t intT { bcInternType(bc, "int", 1U) };
        const std::uint32_t c0 { bcAddConst(bc, 0U, 0, 0ULL, { }) };
        const std::uint32_t c1 { bcAddConst(bc, 0U, 1, 0ULL, { }) };
        const std::uint32_t headPc { static_cast<std::uint32_t>(instrs.size()) + 6U };
        instrs.insert(instrs.end(), { { 2U, ir.pool[st.childStart], 0U }, { 1U, ir.pool[st.childStart], 0U }, { 24U, st.slot, 0U }, { 2U, ir.pool[st.childStart + 1U], 0U }, { 0U, c0, 0U }, { 2U, ir.pool[st.childStart + 2U], 0U }, { 1U, ir.pool[st.childStart + 2U], 0U }, { 1U, ir.pool[st.childStart + 1U], 0U }, { 16U, intT, 0U }, { 6U, 0U, 0U }, { 4U, 0U, 0U }, { 1U, ir.pool[st.childStart], 0U }, { 1U, ir.pool[st.childStart + 2U], 0U }, { 25U, st.slot, 0U }, { 2U, ir.pool[st.childStart + 3U], 0U } });
        work.insert(work.end(), { { 4U, headPc, headPc + 3U }, { 1U, 2U, ir.pool[st.childStart + 2U] }, { 1U, 11U, intT }, { 1U, 0U, c1 }, { 1U, 1U, ir.pool[st.childStart + 2U] }, { 0U, ir.pool[st.childStart + 4U], 0U } });
        return;
    }
    if (std::get<0>(cur) == 5U) {
        if (ir.pool[b] == 0xFFFFFFFFU) {
            std::get<3>(ctx).back().second = static_cast<std::uint32_t>(instrs.size());
            work.emplace_back(0U, ir.pool[b + 2U], 0U);
            return;
        }
        const std::uint32_t testPc { static_cast<std::uint32_t>(instrs.size()) };
        instrs.insert(instrs.end(), { { 30U, a, ir.pool[b] }, { 6U, 0U, 0U } });
        std::get<3>(ctx).emplace_back(testPc + 1U, testPc);
        work.emplace_back(2U, testPc + 1U, 0U);
        if ((ir.pool[b + 3U] & 1U) == 0U) {
            work.emplace_back(7U, 0U, 0U);
        }
        work.emplace_back(0U, ir.pool[b + 2U], 0U);
        if (ir.pool[b + 1U] != 0xFFFFFFFFU) {
            instrs.insert(instrs.end(), { { 31U, a, ir.pool[b] }, { 2U, ir.pool[b + 1U], 0U } });
        }
        return;
    }
    const std::uint32_t joinPc { static_cast<std::uint32_t>(instrs.size()) };
    for (std::size_t i { a }; i < std::get<3>(ctx).size(); ++i) {
        instrs[std::get<3>(ctx)[i].first].a = (instrs[std::get<3>(ctx)[i].first].a >= joinPc) ? std::get<3>(ctx)[i].second : instrs[std::get<3>(ctx)[i].first].a;
    }
    for (std::size_t i { b }; i < std::get<4>(ctx).size(); ++i) {
        instrs[std::get<4>(ctx)[i]].a = joinPc;
    }
    std::get<3>(ctx).resize(a);
    std::get<4>(ctx).resize(b);
}

/// Dispatch one intermediate statement node onto the lowering worklist.
/// @par Satisfies
/// REQ-WS-001-115
inline void bcPushIrStmt(
    const IrModule& ir, std::uint32_t stmtId,
    std::vector<std::tuple<std::uint8_t, std::uint32_t, std::uint32_t>>& work,
    std::tuple<BcModule&, std::vector<std::uint32_t>&, std::vector<BcInstr>&,
        std::vector<std::pair<std::uint32_t, std::uint32_t>>&,
        std::vector<std::uint32_t>&>& ctx)
{
    const IrStmt& st { ir.stmts[stmtId] };
    BcModule& bc { std::get<0>(ctx) };
    std::vector<std::uint32_t>& capArgs { std::get<1>(ctx) };
    std::vector<BcInstr>& instrs { std::get<2>(ctx) };
    if (st.kind <= 1U) {
        work.emplace_back(1U, (st.kind == 0U) ? 8U : 2U, (st.kind == 0U) ? 0U : st.slot);
        bcEmitIrExpr(ir, st.expr, bc, capArgs, instrs);
    } else if (st.kind == 2U) {
        bcEmitIrExpr(ir, st.expr, bc, capArgs, instrs);
        const std::uint32_t jF { static_cast<std::uint32_t>(instrs.size()) };
        instrs.push_back(BcInstr { 6U, 0U, 0U });
        const std::uint8_t nextM { static_cast<std::uint8_t>((st.childCount == 2U) ? (8U + (st.slot & 1U)) : 2U) };
        work.insert(work.end(), { { nextM, jF, (st.childCount == 2U) ? ir.pool[st.childStart + 1U] : 0U }, { 0U, ir.pool[st.childStart], 0U } });
    } else if (st.kind == 3U) {
        work.emplace_back(3U, stmtId, 0U);
        bcEmitIrExpr(ir, st.expr, bc, capArgs, instrs);
    } else if (st.kind == 4U) {
        bcEmitIrExpr(ir, st.expr, bc, capArgs, instrs);
        instrs.push_back(BcInstr { 2U, st.slot, 0U });
        work.emplace_back(6U, static_cast<std::uint32_t>(std::get<3>(ctx).size()), static_cast<std::uint32_t>(std::get<4>(ctx).size()));
        for (std::uint32_t i { st.childCount }; i > 0U; i -= 4U) {
            work.emplace_back(5U, st.slot, st.childStart + i - 4U);
        }
    } else {
        for (std::uint32_t i { st.childCount }; i > 0U; --i) {
            work.emplace_back(0U, ir.pool[st.childStart + i - 1U], 0U);
        }
    }
}

/// Lower one intermediate statement tree iteratively into linear instructions.
/// @par Satisfies
/// REQ-WS-001-115
inline void bcEmitIrStmt(const IrModule& ir, std::uint32_t rootId,
    BcModule& bc, std::vector<std::uint32_t>& capArgs,
    std::vector<BcInstr>& instrs)
{
    std::vector<std::tuple<std::uint8_t, std::uint32_t, std::uint32_t>> work { { 0U, rootId, 0U } };
    std::vector<std::pair<std::uint32_t, std::uint32_t>> armJumps;
    std::vector<std::uint32_t> endJumps;
    std::tuple<BcModule&, std::vector<std::uint32_t>&, std::vector<BcInstr>&,
        std::vector<std::pair<std::uint32_t, std::uint32_t>>&,
        std::vector<std::uint32_t>&>
        ctx { bc, capArgs, instrs, armJumps, endJumps };
    while (!work.empty()) {
        const std::tuple<std::uint8_t, std::uint32_t, std::uint32_t> cur { work.back() };
        work.pop_back();
        const std::uint8_t m { std::get<0>(cur) };
        const std::uint32_t a { std::get<1>(cur) };
        const std::uint32_t b { std::get<2>(cur) };
        if (m == 0U) {
            bcPushIrStmt(ir, a, work, ctx);
        } else if ((m == 3U) || (m == 5U) || (m == 6U)) {
            bcEmitIrControl(ir, cur, work, ctx);
        } else if (m == 1U) {
            instrs.push_back(BcInstr { static_cast<std::uint8_t>(a), b, 0U });
        } else if (m == 2U) {
            instrs[a].a = static_cast<std::uint32_t>(instrs.size());
        } else if (m == 4U) {
            instrs.push_back(BcInstr { 5U, a, 0U });
            instrs[b].a = static_cast<std::uint32_t>(instrs.size());
        } else if (m == 7U) {
            endJumps.push_back(static_cast<std::uint32_t>(instrs.size()));
            instrs.push_back(BcInstr { 5U, 0U, 0U });
        } else if (m == 8U) {
            const std::uint32_t jEnd { static_cast<std::uint32_t>(instrs.size()) };
            instrs.push_back(BcInstr { 5U, 0U, 0U });
            instrs[a].a = static_cast<std::uint32_t>(instrs.size());
            work.insert(work.end(), { { 2U, jEnd, 0U }, { 0U, b, 0U } });
        } else {
            instrs[a].a = static_cast<std::uint32_t>(instrs.size());
            work.emplace_back(0U, b, 0U);
        }
    }
}

} // namespace compiler
