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
/// REQ-WS-001-092
struct Expression final {
    /// Static Warspite type string.
    /// @par Satisfies
    /// REQ-WS-001-092
    std::string type;
    /// Emitted JavaScript expression text.
    /// @par Satisfies
    /// REQ-WS-001-092
    std::string js;
};

/// Fail when actual type does not equal expected type.
/// @par Satisfies
/// REQ-WS-001-092
inline void checkType(const Lexer& lex, const std::string& actual,
    const std::string& wanted)
{
    if (actual != wanted) {
        lex.fail("expected " + wanted + ", got " + actual);
    }
}

/// Reject capability handles in expression value positions.
/// @par Satisfies
/// REQ-WS-001-092
inline void requireDataValue(const Lexer& lex, const ModuleEnv& env,
    const std::string& typeStr)
{
    if (isCapabilityType(env, typeStr)) {
        lex.fail("capability handle cannot be used as a value");
    }
}

/// Return true when an operator orders numeric operands.
/// @par Satisfies
/// REQ-WS-001-092
inline bool isOrderOp(const std::string& op)
{
    return (op == "<") || (op == "<=") || (op == ">") || (op == ">=");
}

/// Check that a source text literal fits within 2147483647 UTF-16 code units.
/// @par Satisfies
/// REQ-WS-001-092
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
/// REQ-WS-001-092
inline Expression combineEquality(const Lexer& lex, const ModuleEnv& env,
    const std::string& op, const Expression& lhs,
    const Expression& rhs)
{
    if (!isEquatable(env, lhs.type)) {
        lex.fail("cannot compare " + lhs.type);
    }
    if (isScalarType(lhs.type) && (lhs.type != "bytes")) {
        return Expression { "bool", "(" + lhs.js + " " + op + "= " + rhs.js + ")" };
    }
    const std::string call = "$Eq(b, " + lhs.js + ", " + rhs.js + ", \"" + lhs.type + "\")";
    return Expression { "bool", (op == "==") ? call : ("(!" + call + ")") };
}

/// Emit checked numeric binary arithmetic for `int`, `i64`, and `f64` operands.
/// @par Satisfies
/// REQ-WS-001-026
inline Expression combineArithmetic(const Lexer& lex, const std::string& op,
    const Expression& lhs,
    const Expression& rhs)
{
    if (lhs.type == "f64") {
        if (op == "%") {
            lex.fail("remainder not allowed on f64");
        }
        return Expression { "f64", "$f64(" + lhs.js + " " + op + " " + rhs.js + ")" };
    }
    if ((lhs.type != "int") && (lhs.type != "i64")) {
        lex.fail("expected numeric type, got " + lhs.type);
    }
    if (op == "/") {
        const std::string fn = (lhs.type == "int") ? "$Idiv(" : "$I64div(";
        return Expression { lhs.type, fn + lhs.js + ", " + rhs.js + ")" };
    }
    if (op == "%") {
        const std::string fn = (lhs.type == "int") ? "$Irem(" : "$I64rem(";
        return Expression { lhs.type, fn + lhs.js + ", " + rhs.js + ")" };
    }
    const std::string guard = (lhs.type == "int") ? "$int(" : "$i64(";
    return Expression { lhs.type, guard + lhs.js + " " + op + " " + rhs.js + ")" };
}

/// Return true when an operator tests equality or inequality.
/// @par Satisfies
/// REQ-WS-001-039
inline bool isEqualityOp(const std::string& op)
{
    return (op == "==") || (op == "!=");
}

/// Combine equality, logical, or relational operators with typed operands.
/// @par Satisfies
/// REQ-WS-001-026
inline Expression combineBinary(const Lexer& lex, const ModuleEnv& env,
    const std::string& op, const Expression& lhs,
    const Expression& rhs)
{
    checkType(lex, rhs.type, lhs.type);
    if (isEqualityOp(op)) {
        return combineEquality(lex, env, op, lhs, rhs);
    }
    if ((op == "&&") || (op == "||")) {
        checkType(lex, lhs.type, "bool");
        return Expression { "bool", "(" + lhs.js + " " + op + " " + rhs.js + ")" };
    }
    if (isOrderOp(op)) {
        if ((lhs.type != "int") && (lhs.type != "i64") && (lhs.type != "f64")) {
            lex.fail("cannot order " + lhs.type);
        }
        return Expression { "bool", "(" + lhs.js + " " + op + " " + rhs.js + ")" };
    }
    return combineArithmetic(lex, op, lhs, rhs);
}

/// Apply one unary prefix operator to a typed operand.
/// @par Satisfies
/// REQ-WS-001-026
inline Expression applyPrefix(const Lexer& lex, const std::string& op,
    const Expression& operand)
{
    if (op == "!") {
        checkType(lex, operand.type, "bool");
        return Expression { "bool", "(!" + operand.js + ")" };
    }
    if (operand.type == "int") {
        return Expression { "int", "$int(-" + operand.js + ")" };
    }
    if (operand.type == "i64") {
        return Expression { "i64", "$i64(-" + operand.js + ")" };
    }
    if (operand.type == "f64") {
        return Expression { "f64", "$f64(-" + operand.js + ")" };
    }
    lex.fail("expected numeric type, got " + operand.type);
}

/// Return true when a name identifies one of the six polymorphic List
/// intrinsics.
/// @par Satisfies
/// REQ-WS-001-099
inline bool isListIntrinsicName(const std::string& member)
{
    return (member == "len") || (member == "is_empty") || (member == "get")
        || (member == "push") || (member == "concat") || (member == "slice");
}

/// Parse an explicit typed empty list constructor List<T>::empty().
/// @par Satisfies
/// REQ-WS-001-099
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
/// REQ-WS-001-099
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
/// REQ-WS-001-099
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
/// REQ-WS-001-099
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
/// REQ-WS-001-099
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

/// Return true when a name identifies one of the eight polymorphic Map
/// intrinsics.
/// @par Satisfies
/// REQ-WS-001-103
inline bool isMapIntrinsicName(const std::string& member)
{
    return (member == "len") || (member == "is_empty") || (member == "contains_key")
        || (member == "get") || (member == "set") || (member == "remove")
        || (member == "keys") || (member == "values");
}

/// Parse an explicit typed empty map constructor Map<K, V>::empty().
/// @par Satisfies
/// REQ-WS-001-103
inline Expression parseEmptyMapConstructor(Lexer& lex, const ModuleEnv& env)
{
    lex.need("<");
    const std::string keyType = parseType(lex, env);
    if (!isMapKeyType(keyType)) {
        lex.fail("invalid map key type " + keyType);
    }
    lex.need(",");
    const std::string valType = parseType(lex, env);
    lex.need(">");
    lex.need("::");
    if (lex.token != "empty") {
        lex.fail("expected empty after Map<K, V>::");
    }
    lex.advance();
    lex.need("(");
    lex.need(")");
    const std::string mapType = "Map<" + keyType + ", " + valType + ">";
    checkConstructedTypeDepth(lex, mapType);
    return Expression { mapType, "Object.freeze([])" };
}

/// Populate remaining parameter types and result type after reading Map::*
/// argument 1.
/// @par Satisfies
/// REQ-WS-001-103
inline void bindMapIntrinsicFirstArg(const Lexer& lex,
    const std::string& member,
    const std::string& firstType,
    std::vector<std::string>& expected,
    std::string& resultType)
{
    std::string keyType;
    std::string valType;
    if (!splitBinaryType(firstType, "Map<", keyType, valType)) {
        lex.fail("Map::" + member + " expects a map first argument");
    }
    expected = { firstType };
    if (member == "len") {
        resultType = "int";
    } else if (member == "is_empty") {
        resultType = "bool";
    } else if (member == "contains_key") {
        expected.push_back(keyType);
        resultType = "bool";
    } else if (member == "get") {
        expected.push_back(keyType);
        resultType = "Option<" + valType + ">";
    } else if (member == "set") {
        expected.push_back(keyType);
        expected.push_back(valType);
        resultType = firstType;
    } else if (member == "remove") {
        expected.push_back(keyType);
        resultType = firstType;
    } else if (member == "keys") {
        resultType = "[" + keyType + "]";
    } else {
        resultType = "[" + valType + "]";
    }
    checkConstructedTypeDepth(lex, resultType);
}

/// Format a completed polymorphic Map::* intrinsic call expression.
/// @par Satisfies
/// REQ-WS-001-103
inline std::string formatMapIntrinsicCall(const std::string& member,
    const std::string& mapType,
    const std::vector<std::string>& items)
{
    std::string keyType;
    std::string valType;
    splitBinaryType(mapType, "Map<", keyType, valType);
    if (member == "len") {
        return items[0] + ".length";
    }
    if (member == "is_empty") {
        return "(" + items[0] + ".length === 0)";
    }
    if (member == "contains_key") {
        return "$MapHas(b, " + items[0] + ", " + items[1] + ", \"" + keyType + "\")";
    }
    if (member == "get") {
        return "$MapGet(b, " + items[0] + ", " + items[1] + ", \"" + keyType + "\")";
    }
    if (member == "set") {
        return "$MapSet(b, " + items[0] + ", " + items[1] + ", " + items[2] + ", \"" + keyType + "\")";
    }
    if (member == "remove") {
        return "$MapRemove(b, " + items[0] + ", " + items[1] + ", \"" + keyType + "\")";
    }
    if (member == "keys") {
        return "$MapKeys(b, " + items[0] + ")";
    }
    return "$MapValues(b, " + items[0] + ")";
}

} // namespace compiler
