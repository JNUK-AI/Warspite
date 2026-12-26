#pragma once

#include "lexer.hpp"

#include <cstddef>
#include <cstdint>
#include <map>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace compiler {

/// Store one flat typed intermediate expression node.
/// @par Satisfies
/// REQ-WS-001-111
struct IrExpr final {
    /// Expression kind code matching parser lowering rules.
    /// @par Satisfies
    /// REQ-WS-001-111
    std::uint8_t kind = 0U;
    /// Canonical type table index or auxiliary count for this expression.
    /// @par Satisfies
    /// REQ-WS-001-111
    std::uint32_t typeIdx = 0U;
    /// Node payload index for constants, slots, calls, or intrinsics.
    /// @par Satisfies
    /// REQ-WS-001-111
    std::uint32_t payload = 0U;
    /// First child index inside the flat expression child pool.
    /// @par Satisfies
    /// REQ-WS-001-111
    std::uint32_t childStart = 0U;
    /// Number of child entries stored for this expression.
    /// @par Satisfies
    /// REQ-WS-001-111
    std::uint32_t childCount = 0U;
};

/// Store one flat typed intermediate statement node.
/// @par Satisfies
/// REQ-WS-001-112
struct IrStmt final {
    /// Statement kind code for bindings, branches, loops, or returns.
    /// @par Satisfies
    /// REQ-WS-001-112
    std::uint8_t kind = 0U;
    /// Primary expression node index or zero when unused.
    /// @par Satisfies
    /// REQ-WS-001-112
    std::uint32_t expr = 0U;
    /// Target local slot index or zero when unused.
    /// @par Satisfies
    /// REQ-WS-001-112
    std::uint32_t slot = 0U;
    /// First child statement index inside the flat statement pool.
    /// @par Satisfies
    /// REQ-WS-001-112
    std::uint32_t childStart = 0U;
    /// Number of child statement entries for this node.
    /// @par Satisfies
    /// REQ-WS-001-112
    std::uint32_t childCount = 0U;
};

/// Store one flat intermediate module shared by both compiler targets.
/// @par Satisfies
/// REQ-WS-001-113
struct IrModule final {
    /// Canonical type strings in intern order.
    /// @par Satisfies
    /// REQ-WS-001-113
    std::vector<std::string> types;
    /// Declared records and unions in source declaration order.
    /// @par Satisfies
    /// REQ-WS-001-113
    std::vector<std::tuple<std::uint8_t, std::string,
        std::vector<std::pair<std::string, std::string>>>>
        typeDecls;
    /// Declared capabilities and operation signatures in source order.
    /// @par Satisfies
    /// REQ-WS-001-113
    std::vector<std::pair<std::string,
        std::vector<std::tuple<std::string, std::vector<std::string>, std::string>>>>
        capDecls;
    /// Declared functions with parameter flags, return type, and body range.
    /// @par Satisfies
    /// REQ-WS-001-113
    std::vector<std::tuple<std::string,
        std::vector<std::pair<std::string, std::string>>, std::string,
        std::uint32_t, std::uint32_t>>
        functions;
    /// Flat arena of expression nodes.
    /// @par Satisfies
    /// REQ-WS-001-113
    std::vector<IrExpr> exprs;
    /// Flat arena of statement nodes.
    /// @par Satisfies
    /// REQ-WS-001-113
    std::vector<IrStmt> stmts;
    /// Flat child index pool referenced by expressions and statements.
    /// @par Satisfies
    /// REQ-WS-001-113
    std::vector<std::uint32_t> pool;
};

/// Append one expression node and return its index inside the module arena.
/// @par Satisfies
/// REQ-WS-001-111
inline std::uint32_t irAddExpr(IrModule& mod, const IrExpr& node)
{
    const std::uint32_t idx { static_cast<std::uint32_t>(mod.exprs.size()) };
    mod.exprs.push_back(node);
    return idx;
}

/// Append one statement node and return its index inside the module arena.
/// @par Satisfies
/// REQ-WS-001-112
inline std::uint32_t irAddStmt(IrModule& mod, const IrStmt& node)
{
    const std::uint32_t idx { static_cast<std::uint32_t>(mod.stmts.size()) };
    mod.stmts.push_back(node);
    return idx;
}

/// Append child indices to the flat arena pool and return the starting offset.
/// @par Satisfies
/// REQ-WS-001-112
inline std::uint32_t irAppendPool(IrModule& mod,
    const std::vector<std::uint32_t>& ids)
{
    const std::uint32_t start { static_cast<std::uint32_t>(mod.pool.size()) };
    mod.pool.insert(mod.pool.end(), ids.begin(), ids.end());
    return start;
}

/// Intern one canonical type string in the intermediate module and return its index.
/// @par Satisfies
/// REQ-WS-001-113
inline std::uint32_t irInternType(IrModule& mod, const std::string& typeName)
{
    for (std::size_t i { 0U }; i < mod.types.size(); ++i) {
        if (mod.types[i] == typeName) {
            return static_cast<std::uint32_t>(i);
        }
    }
    const std::uint32_t idx { static_cast<std::uint32_t>(mod.types.size()) };
    mod.types.push_back(typeName);
    return idx;
}

/// Intern one type and check the canonical table postcondition.
/// @par Satisfies
/// REQ-WS-001-113
inline void requireIrType(IrModule& mod, const std::string& typeName)
{
    const std::uint32_t index { irInternType(mod, typeName) };
    if (mod.types[index] != typeName) {
        throw std::runtime_error("type interning failure");
    }
}

/// Map one binary operator token to its canonical bytecode opcode (11 to 21).
/// @par Satisfies
/// REQ-WS-001-111
inline std::uint8_t irBinaryOpCode(const std::string& op)
{
    static const StringMap<std::uint8_t> kOps {
        { "+", 11U }, { "-", 12U }, { "*", 13U }, { "/", 14U },
        { "%", 15U }, { "<", 16U }, { "<=", 17U }, { ">", 18U },
        { ">=", 19U }, { "==", 20U }, { "!=", 21U }
    };
    const StringMap<std::uint8_t>::const_iterator found { kOps.find(op) };
    return (found == kOps.end()) ? static_cast<std::uint8_t>(0U) : found->second;
}

/// Decode one validated string literal token into exact `UTF-16` code units.
/// @par Satisfies
/// REQ-WS-001-111
inline std::u16string irDecodeTextLiteral(const std::string& tok)
{
    static const std::map<char, char16_t> kEsc {
        { 'n', u'\n' }, { 'r', u'\r' }, { 't', u'\t' }, { '\\', u'\\' }, { '"', u'"' }
    };
    std::u16string out;
    std::size_t i { 1U };
    const std::size_t end { tok.size() - 1U };
    while (i < end) {
        const std::uint32_t c { static_cast<std::uint32_t>(static_cast<std::uint8_t>(tok[i])) };
        if (c == 0x5CU) {
            const char esc { tok[i + 1U] };
            i += 2U;
            if (esc != 'u') {
                const std::map<char, char16_t>::const_iterator it { kEsc.find(esc) };
                out.push_back((it != kEsc.end()) ? it->second : static_cast<char16_t>(esc));
                continue;
            }
            std::uint32_t cp { 0U };
            for (std::size_t k { 0U }; k < 4U; ++k) {
                const char h { tok[i + k] };
                const std::uint32_t d { ((h >= '0') && (h <= '9')) ? static_cast<std::uint32_t>(h - '0') : (10U + static_cast<std::uint32_t>((h >= 'a') ? (h - 'a') : (h - 'A'))) };
                cp = (cp << 4U) | d;
            }
            i += 4U;
            out.push_back(static_cast<char16_t>(cp));
        } else if (c <= 0x7FU) {
            out.push_back(static_cast<char16_t>(c));
            i += 1U;
        } else if (c < 0xE0U) {
            out.push_back(static_cast<char16_t>(((c & 0x1FU) << 6U) | (static_cast<std::uint32_t>(static_cast<std::uint8_t>(tok[i + 1U])) & 0x3FU)));
            i += 2U;
        } else if (c < 0xF0U) {
            const std::uint32_t b1 { static_cast<std::uint32_t>(static_cast<std::uint8_t>(tok[i + 1U])) };
            const std::uint32_t b2 { static_cast<std::uint32_t>(static_cast<std::uint8_t>(tok[i + 2U])) };
            out.push_back(static_cast<char16_t>(((c & 0x0FU) << 12U) | ((b1 & 0x3FU) << 6U) | (b2 & 0x3FU)));
            i += 3U;
        } else {
            const std::uint32_t b1 { static_cast<std::uint32_t>(static_cast<std::uint8_t>(tok[i + 1U])) };
            const std::uint32_t b2 { static_cast<std::uint32_t>(static_cast<std::uint8_t>(tok[i + 2U])) };
            const std::uint32_t b3 { static_cast<std::uint32_t>(static_cast<std::uint8_t>(tok[i + 3U])) };
            const std::uint32_t cp { (((c & 0x07U) << 18U) | ((b1 & 0x3FU) << 12U) | ((b2 & 0x3FU) << 6U) | (b3 & 0x3FU)) - 0x10000U };
            out.push_back(static_cast<char16_t>(0xD800U | (cp >> 10U)));
            out.push_back(static_cast<char16_t>(0xDC00U | (cp & 0x3FFU)));
            i += 4U;
        }
    }
    return out;
}

} // namespace compiler
