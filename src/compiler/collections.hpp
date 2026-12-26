#pragma once

#include "calls.hpp"
#include "lexer.hpp"
#include "types.hpp"

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace compiler {

/// Store the static type and emitted JavaScript text of an expression.
/// @par Satisfies
/// REQ-WS-001-074
struct Expression final {
    /// Static Warspite type string.
    /// @par Satisfies
    /// REQ-WS-001-074
    std::string type;
    /// Emitted JavaScript expression text.
    /// @par Satisfies
    /// REQ-WS-001-074
    std::string js;
};

/// Fail when actual type does not equal expected type.
/// @par Satisfies
/// REQ-WS-001-074
inline void checkType(const Lexer& lex, const std::string& actual,
    const std::string& wanted)
{
    if (actual != wanted) {
        lex.fail("expected " + wanted + ", got " + actual);
    }
}

/// Reject capability handles in expression value positions.
/// @par Satisfies
/// REQ-WS-001-074
inline void requireDataValue(const Lexer& lex, const ModuleEnv& env,
    const std::string& typeStr)
{
    if (isCapabilityType(env, typeStr)) {
        lex.fail("capability handle cannot be used as a value");
    }
}

/// Return true when an operator orders numeric operands.
/// @par Satisfies
/// REQ-WS-001-074
inline bool isOrderOp(const std::string& op)
{
    return (op == "<") || (op == "<=") || (op == ">") || (op == ">=");
}

/// Check that a source text literal fits within 2147483647 UTF-16 code units.
/// @par Satisfies
/// REQ-WS-001-074
inline void checkTextLiteralBounds(const Lexer& lex, const std::string& tok)
{
    std::uint64_t units { 0 };
    for (std::size_t i { 1 }; (i + 1) < tok.size();) {
        const unsigned char b = static_cast<unsigned char>(tok[i]);
        if (b == '\\') {
            i += 2;
            units += 1;
        } else if (b < 0x80U) {
            i += 1;
            units += 1;
        } else if (b < 0xE0U) {
            i += 2;
            units += 1;
        } else if (b < 0xF0U) {
            i += 3;
            units += 1;
        } else {
            i += 4;
            units += 2;
        }
        if (units > 2147483647ULL) {
            lex.fail("text literal exceeds maximum length");
        }
    }
}

/// Lower equality and inequality operators for equatable scalar and composite
/// types.
/// @par Satisfies
/// REQ-WS-001-074
inline Expression combineEquality(const Lexer& lex, const ModuleEnv& env,
    const std::string& op, const Expression& lhs,
    const Expression& rhs)
{
    if (!isEquatable(env, lhs.type)) {
        lex.fail("cannot compare " + lhs.type);
    }
    if (isScalarType(lhs.type)) {
        return Expression { "bool", "(" + lhs.js + " " + op + "= " + rhs.js + ")" };
    }
    const std::string call = "$Eq(b, " + lhs.js + ", " + rhs.js + ", \"" + lhs.type + "\")";
    return Expression { "bool", (op == "==") ? call : ("(!" + call + ")") };
}

/// Return true when a name identifies one of the six polymorphic List
/// intrinsics.
/// @par Satisfies
/// REQ-WS-001-083
inline bool isListIntrinsicName(const std::string& member)
{
    return (member == "len") || (member == "is_empty") || (member == "get")
        || (member == "push") || (member == "concat") || (member == "slice");
}

/// Parse an explicit typed empty list constructor List<T>::empty().
/// @par Satisfies
/// REQ-WS-001-083
inline Expression parseEmptyListConstructor(Lexer& lex, const ModuleEnv& env)
{
    lex.need("<");
    const std::string elemType = parseType(lex, env);
    lex.need(">");
    lex.need("::");
    if (lex.token != "empty") {
        lex.fail("expected empty after List<T>::");
    }
    lex.advance();
    lex.need("(");
    lex.need(")");
    const std::string listType = "[" + elemType + "]";
    checkConstructedTypeDepth(lex, listType);
    return Expression { listType, "Object.freeze([])" };
}

/// Populate remaining parameter types and result type after reading List::*
/// argument 1.
/// @par Satisfies
/// REQ-WS-001-083
inline void bindListIntrinsicFirstArg(const Lexer& lex,
    const std::string& member,
    const std::string& firstType,
    std::vector<std::string>& expected,
    std::string& resultType)
{
    if (!firstType.starts_with("[") || !firstType.ends_with("]")) {
        lex.fail("List::" + member + " expects a list first argument");
    }
    const std::string elem = firstType.substr(1, firstType.size() - 2);
    expected = { firstType };
    if (member == "len") {
        resultType = "int";
    } else if (member == "is_empty") {
        resultType = "bool";
    } else if (member == "get") {
        expected.push_back("int");
        resultType = "Option<" + elem + ">";
    } else if (member == "push") {
        expected.push_back(elem);
        resultType = firstType;
    } else if (member == "concat") {
        expected.push_back(firstType);
        resultType = firstType;
    } else {
        expected.push_back("int");
        expected.push_back("int");
        resultType = "Option<" + firstType + ">";
    }
    checkConstructedTypeDepth(lex, resultType);
}

/// Format a completed polymorphic List::* intrinsic call expression.
/// @par Satisfies
/// REQ-WS-001-083
inline std::string formatListIntrinsicCall(const std::string& member,
    const std::vector<std::string>& items)
{
    if (member == "len") {
        return items[0] + ".length";
    }
    if (member == "is_empty") {
        return "(" + items[0] + ".length === 0)";
    }
    if (member == "get") {
        return "$ListGet(" + items[0] + ", " + items[1] + ")";
    }
    if (member == "push") {
        return "$ListPush(b, " + items[0] + ", " + items[1] + ")";
    }
    if (member == "concat") {
        return "$ListConcat(b, " + items[0] + ", " + items[1] + ")";
    }
    return "$ListSlice(b, " + items[0] + ", " + items[1] + ", " + items[2] + ")";
}

/// Validate one element of a non-empty list literal and record its element type.
/// @par Satisfies
/// REQ-WS-001-083
inline void checkListLiteralElement(const Lexer& lex, const ModuleEnv& env,
    const std::string& elemType,
    std::vector<std::string>& expected,
    std::string& resultType)
{
    requireDataValue(lex, env, elemType);
    if (expected.empty()) {
        const std::string listType = "[" + elemType + "]";
        checkConstructedTypeDepth(lex, listType);
        expected = { elemType };
        resultType = listType;
    } else {
        checkType(lex, elemType, expected[0]);
    }
}

/// Format a completed non-empty list literal expression through $List.
/// @par Satisfies
/// REQ-WS-001-083
inline std::string formatListLiteral(const std::vector<std::string>& items)
{
    std::string js = "$List(b, [";
    for (std::size_t i = 0; i < items.size(); ++i) {
        if (i != 0) {
            js += ", ";
        }
        js += items[i];
    }
    js += "])";
    return js;
}

} // namespace compiler
