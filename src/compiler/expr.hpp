#pragma once

#include "lexer.hpp"
#include "types.hpp"

#include <cstddef>
#include <map>
#include <set>
#include <string>
#include <utility>
#include <vector>

namespace compiler {

/// Store the static type and emitted JavaScript text of an expression.
/// @par Satisfies
/// REQ-WS-001-025
struct Expression final {
    /// Static Warspite type string.
    /// @par Satisfies
    /// REQ-WS-001-025
    std::string type;
    /// Emitted JavaScript expression text.
    /// @par Satisfies
    /// REQ-WS-001-025
    std::string js;
};

/// Return the binary operator precedence level or zero for non-operators.
/// @par Satisfies
/// REQ-WS-001-037
inline int binaryPrecedence(const std::string& op)
{
    static const std::map<std::string, int> table = {
        { "||", 1 }, { "&&", 2 }, { "==", 3 }, { "!=", 3 },
        { "<", 4 }, { ">", 4 }, { "<=", 4 }, { ">=", 4 },
        { "+", 5 }, { "-", 5 }, { "*", 6 }, { "/", 6 }, { "%", 6 }
    };
    const std::map<std::string, int>::const_iterator found = table.find(op);
    return (found == table.end()) ? 0 : found->second;
}

/// Fail when actual type does not equal expected type.
/// @par Satisfies
/// REQ-WS-001-025
inline void checkType(const Lexer& lex, const std::string& actual, const std::string& wanted)
{
    if (actual != wanted) {
        lex.fail("expected " + wanted + ", got " + actual);
    }
}

/// Enforce the 128-level maximum expression nesting depth inside a statement.
/// @par Satisfies
/// REQ-WS-001-051
inline void checkExprDepth(const Lexer& lex, std::size_t depth, bool strict)
{
    if (strict ? (depth >= 128) : (depth > 128)) {
        lex.fail("compiler nesting limit");
    }
}

/// Return true when a type permits direct equality operators in Warspite 0.2.
/// @par Satisfies
/// REQ-WS-001-039
inline bool supportsEquality(const std::string& typeStr)
{
    return (typeStr == "int") || (typeStr == "i64") || (typeStr == "bool") || (typeStr == "text");
}

/// Emit checked numeric binary arithmetic for `int`, `i64`, and `f64` operands.
/// @par Satisfies
/// REQ-WS-001-026
inline Expression combineArithmetic(
    const Lexer& lex,
    const std::string& op,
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

/// Return true when an operator orders numeric operands.
/// @par Satisfies
/// REQ-WS-001-025
inline bool isOrderOp(const std::string& op)
{
    return (op == "<") || (op == "<=") || (op == ">") || (op == ">=");
}

/// Combine equality, logical, or relational operators with typed operands.
/// @par Satisfies
/// REQ-WS-001-025
inline Expression combineBinary(
    const Lexer& lex,
    const std::string& op,
    const Expression& lhs,
    const Expression& rhs)
{
    checkType(lex, rhs.type, lhs.type);
    if (isEqualityOp(op)) {
        if (!supportsEquality(lhs.type)) {
            lex.fail("cannot compare " + lhs.type);
        }
        return Expression { "bool", "(" + lhs.js + " " + op + "= " + rhs.js + ")" };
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
inline Expression applyPrefix(const Lexer& lex, const std::string& op, const Expression& operand)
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

/// Describe a built-in pure intrinsic call signature and lowering template.
/// @par Satisfies
/// REQ-WS-001-041
struct IntrinsicSpec final {
    /// Expected argument types in order.
    /// @par Satisfies
    /// REQ-WS-001-041
    std::vector<std::string> params;
    /// Result type of the intrinsic call.
    /// @par Satisfies
    /// REQ-WS-001-041
    std::string result;
    /// JavaScript call prefix before the comma-joined argument list.
    /// @par Satisfies
    /// REQ-WS-001-041
    std::string prefix;
    /// JavaScript call suffix after the comma-joined argument list.
    /// @par Satisfies
    /// REQ-WS-001-041
    std::string suffix;
};

/// Resolve one qualified built-in intrinsic name for integer or floating-point types.
/// @par Satisfies
/// REQ-WS-001-041
inline bool resolveIntrinsic(const std::string& qualified, IntrinsicSpec& out)
{
    static const std::map<std::string, IntrinsicSpec> table = {
        { "F64::abs", { { "f64" }, "f64", "$f64(Math.abs(", "))" } },
        { "F64::near", { { "f64", "f64", "f64" }, "bool", "$Near(", ")" } },
        { "I64::from_int", { { "int" }, "i64", "BigInt(", ")" } },
        { "F64::from_int", { { "int" }, "f64", "$f64(", ")" } },
        { "Int::from_i64", { { "i64" }, "int", "$I64ToInt(", ")" } },
        { "F64::from_i64", { { "i64" }, "f64", "$f64(Number(", "))" } },
        { "Int::trunc_f64", { { "f64" }, "int", "$F2i(Math.trunc(", "))" } },
        { "Int::floor_f64", { { "f64" }, "int", "$F2i(Math.floor(", "))" } },
        { "Int::ceil_f64", { { "f64" }, "int", "$F2i(Math.ceil(", "))" } },
        { "Int::round_f64", { { "f64" }, "int", "$F2i($Rne(", "))" } },
        { "I64::trunc_f64", { { "f64" }, "i64", "$F2i64(Math.trunc(", "))" } },
        { "I64::floor_f64", { { "f64" }, "i64", "$F2i64(Math.floor(", "))" } },
        { "I64::ceil_f64", { { "f64" }, "i64", "$F2i64(Math.ceil(", "))" } },
        { "I64::round_f64", { { "f64" }, "i64", "$F2i64($Rne(", "))" } },
    };
    const std::map<std::string, IntrinsicSpec>::const_iterator found = table.find(qualified);
    if (found == table.end()) {
        return false;
    }
    out = found->second;
    return true;
}

/// Consume chained postfix field projections without increasing expression depth.
/// @par Satisfies
/// REQ-WS-001-046
inline Expression applyPostfix(Lexer& lex, const ModuleEnv& env, Expression base)
{
    while (lex.take(".")) {
        const std::string field = readValueName(lex, env, false);
        std::string fieldType;
        if (!findRecordField(env, base.type, field, fieldType)) {
            lex.fail("unknown field " + field + " on " + base.type);
        }
        base.type = fieldType;
        base.js = "(" + base.js + "." + field + ")";
    }
    return base;
}

/// State frame for iterative precedence-climbing and nested expression parsing.
/// @par Satisfies
/// REQ-WS-001-037
struct ExprFrame final {
    /// Frame kind: 0 paren, 1 prefix, 2 binary, 3 call, 4 record, 5 variant.
    /// @par Satisfies
    /// REQ-WS-001-037
    int kind = 0;
    /// Minimum precedence when resuming a binary frame.
    /// @par Satisfies
    /// REQ-WS-001-037
    int minPrec = 1;
    /// Operator or active field name.
    /// @par Satisfies
    /// REQ-WS-001-026
    std::string op;
    /// Stored left operand for binary frames.
    /// @par Satisfies
    /// REQ-WS-001-026
    Expression lhs;
    /// Accumulated call arguments or record field initialiser expressions.
    /// @par Satisfies
    /// REQ-WS-001-046
    std::vector<std::string> items;
    /// Expected parameter types for calls or written field names for records.
    /// @par Satisfies
    /// REQ-WS-001-041
    std::vector<std::string> expected;
    /// Record field names already supplied in a record literal.
    /// @par Satisfies
    /// REQ-WS-001-046
    std::set<std::string> seen;
    /// Result wrapper prefix for calls, variants, or active record field type.
    /// @par Satisfies
    /// REQ-WS-001-048
    std::string prefix;
    /// Result wrapper suffix for calls or variants.
    /// @par Satisfies
    /// REQ-WS-001-048
    std::string suffix;
    /// Result type of the enclosing frame.
    /// @par Satisfies
    /// REQ-WS-001-048
    std::string resultType;
};

/// Return the minimum binary operator precedence permitted by the active frame.
/// @par Satisfies
/// REQ-WS-001-037
inline int activeMinPrec(const std::vector<ExprFrame>& stack)
{
    if (stack.empty()) {
        return 1;
    }
    const ExprFrame& top = stack.back();
    if (top.kind == 1) {
        return 7;
    }
    return (top.kind == 2) ? top.minPrec : 1;
}

/// Build a call frame for a user function call.
/// @par Satisfies
/// REQ-WS-001-025
inline ExprFrame makeUserCallFrame(const Lexer& lex, const ModuleEnv& env, const std::string& id)
{
    if (!env.functions.contains(id)) {
        lex.fail("unknown or forward call " + id);
    }
    const Signature& sig = env.functions.at(id);
    return ExprFrame {
        3, 1, "user", { }, { }, sig.params, { }, "$" + id + "(b", ")", sig.result
    };
}

/// Build a call frame for a qualified built-in intrinsic call.
/// @par Satisfies
/// REQ-WS-001-041
inline ExprFrame makeIntrinsicFrame(const Lexer& lex, const std::string& qualified)
{
    IntrinsicSpec spec;
    if (!resolveIntrinsic(qualified, spec)) {
        lex.fail("unknown intrinsic " + qualified);
    }
    return ExprFrame {
        3, 1, "intrinsic", { }, { }, spec.params, { }, spec.prefix, spec.suffix, spec.result
    };
}

/// Start a record construction frame for a declared record type name.
/// @par Satisfies
/// REQ-WS-001-046
inline ExprFrame makeRecordFrame(const Lexer& lex, const ModuleEnv& env, const std::string& typeName)
{
    if (!env.types.contains(typeName) || !env.types.at(typeName).isRecord) {
        lex.fail("unknown record type " + typeName);
    }
    ExprFrame frame;
    frame.kind = 4;
    frame.resultType = typeName;
    return frame;
}

/// Read optional explicit type arguments on Option and Result constructors.
/// @par Satisfies
/// REQ-WS-001-048
inline std::string readConstructorType(Lexer& lex, const ModuleEnv& env, const std::string& typeName)
{
    if ((typeName != "Option") && (typeName != "Result")) {
        return typeName;
    }
    if (lex.token != "<") {
        lex.fail("missing type arguments for " + typeName);
    }
    lex.advance();
    const std::string first = parseType(lex, env);
    if (typeName == "Option") {
        lex.need(">");
        return "Option<" + first + ">";
    }
    lex.need(",");
    const std::string second = parseType(lex, env);
    lex.need(">");
    return "Result<" + first + ", " + second + ">";
}

/// Push a variant payload frame or produce a unit variant expression.
/// @par Satisfies
/// REQ-WS-001-048
inline bool startVariantAtom(
    Lexer& lex,
    const ModuleEnv& env,
    const std::string& fullType,
    std::vector<ExprFrame>& stack,
    Expression& out)
{
    const std::string member = lex.token;
    if (member.empty()) {
        lex.fail("expected variant or intrinsic name");
    }
    lex.advance();
    if (isLower(member.front())) {
        if (fullType.find('<') != std::string::npos) {
            lex.fail("unexpected intrinsic on parameterised type");
        }
        lex.need("(");
        stack.push_back(makeIntrinsicFrame(lex, fullType + "::" + member));
        return false;
    }
    bool hasPayload = false;
    std::string payloadType;
    if (!lookupVariant(env, fullType, member, hasPayload, payloadType)) {
        lex.fail("unknown variant " + member + " on " + fullType);
    }
    if (!hasPayload) {
        if (lex.token == "(") {
            lex.fail("unit variant " + member + " takes no payload");
        }
        out = Expression { fullType, "Object.freeze({ tag: \"" + member + "\" })" };
        return true;
    }
    lex.need("(");
    stack.push_back(ExprFrame { 5, 1, { }, { }, { }, { payloadType }, { }, "Object.freeze({ tag: \"" + member + "\", value: ", " })", fullType });
    return false;
}

/// Start a qualified expression after consuming an UpperCamelCase type name.
/// @par Satisfies
/// REQ-WS-001-048
inline bool startTypeAtom(
    Lexer& lex,
    const ModuleEnv& env,
    const std::string& typeName,
    std::vector<ExprFrame>& stack,
    Expression& out)
{
    const std::string fullType = readConstructorType(lex, env, typeName);
    if (lex.take("{")) {
        if (fullType != typeName) {
            lex.fail("unexpected record literal");
        }
        stack.push_back(makeRecordFrame(lex, env, typeName));
        return false;
    }
    lex.need("::");
    return startVariantAtom(lex, env, fullType, stack, out);
}

/// Parse a literal or variable atom when the token does not open a group.
/// @par Satisfies
/// REQ-WS-001-037
inline bool startValueAtom(
    Lexer& lex,
    const ModuleEnv& env,
    std::vector<ExprFrame>& stack,
    Expression& out)
{
    const std::string tok = lex.token;
    if (!tok.empty() && isDigit(tok.front())) {
        std::string ty;
        std::string js;
        if (!parseNumericLiteral(tok, ty, js)) {
            lex.fail("invalid numeric literal");
        }
        lex.advance();
        out = Expression { ty, js };
        return true;
    }
    if (tok.starts_with('"')) {
        lex.advance();
        out = Expression { "text", tok };
        return true;
    }
    if (lex.take("true") || lex.take("false")) {
        out = Expression { "bool", tok };
        return true;
    }
    const std::string id = readValueName(lex, env, false);
    if (lex.take("(")) {
        stack.push_back(makeUserCallFrame(lex, env, id));
        return false;
    }
    if (!env.locals.contains(id)) {
        lex.fail("unknown variable " + id);
    }
    out = Expression { env.locals.at(id).type, "_" + id };
    return true;
}

/// Start one primary atom and report whether a completed value was produced.
/// @par Satisfies
/// REQ-WS-001-037
inline bool startAtom(
    Lexer& lex,
    const ModuleEnv& env,
    std::vector<ExprFrame>& stack,
    Expression& out)
{
    const std::string tok = lex.token;
    if (lex.take("(")) {
        stack.push_back(ExprFrame { 0, 1, { }, { }, { }, { }, { }, { }, { }, { } });
        return false;
    }
    if (lex.take("!") || lex.take("-")) {
        stack.push_back(ExprFrame { 1, 1, tok, { }, { }, { }, { }, { }, { }, { } });
        return false;
    }
    if (!tok.empty() && isUpper(tok.front())) {
        if (!isTypeName(tok)) {
            lex.fail("invalid type name " + tok);
        }
        lex.advance();
        return startTypeAtom(lex, env, tok, stack, out);
    }
    return startValueAtom(lex, env, stack, out);
}

/// Complete a call frame after the parser reads all argument expressions.
/// @par Satisfies
/// REQ-WS-001-025
inline Expression finishCallFrame(Lexer& lex, const ExprFrame& frame)
{
    lex.need(")");
    std::string js = frame.prefix;
    for (std::size_t i = 0; i < frame.items.size(); ++i) {
        if ((frame.op == "user") || (i != 0)) {
            js += ", ";
        }
        js += frame.items[i];
    }
    js += frame.suffix;
    return Expression { frame.resultType, js };
}

/// Emit an out-of-order record literal evaluating left-to-right into declared key order.
/// @par Satisfies
/// REQ-WS-001-046
inline void emitOrderedRecord(std::string& out, const TypeDecl& decl, const ExprFrame& frame)
{
    std::map<std::string, std::string> paramMap;
    std::string params;
    std::string args;
    for (std::size_t i = 0; i < frame.expected.size(); ++i) {
        const std::string param = "$F" + std::to_string(i);
        paramMap.emplace(frame.expected[i], param);
        if (i != 0) {
            params += ", ";
            args += ", ";
        }
        params += param;
        args += frame.items[i];
    }
    out.append("((");
    out.append(params);
    out.append(") => Object.freeze({ ");
    for (std::size_t i = 0; i < decl.fields.size(); ++i) {
        if (i != 0) {
            out.append(", ");
        }
        out.append(decl.fields[i].first);
        out.append(": ");
        out.append(paramMap.at(decl.fields[i].first));
    }
    out.append(" }))(");
    out.append(args);
    out.append(")");
}

/// Complete a record literal frame with declared own-property key order.
/// @par Satisfies
/// REQ-WS-001-046
inline Expression finishRecordFrame(const Lexer& lex, const ModuleEnv& env, const ExprFrame& frame)
{
    const TypeDecl& decl = env.types.at(frame.resultType);
    if (frame.seen.size() != decl.fields.size()) {
        lex.fail("missing fields in record " + frame.resultType);
    }
    bool ordered = true;
    for (std::size_t i = 0; i < decl.fields.size(); ++i) {
        if (frame.expected[i] != decl.fields[i].first) {
            ordered = false;
            break;
        }
    }
    std::string js;
    if (!ordered) {
        emitOrderedRecord(js, decl, frame);
        return Expression { frame.resultType, js };
    }
    js = "Object.freeze({ ";
    for (std::size_t i = 0; i < frame.items.size(); ++i) {
        if (i != 0) {
            js += ", ";
        }
        js += frame.expected[i] + ": " + frame.items[i];
    }
    js += " })";
    return Expression { frame.resultType, js };
}

/// Prepare a call argument or record field before parsing the next atom.
/// @par Satisfies
/// REQ-WS-001-046
inline bool prepareOperand(
    Lexer& lex,
    const ModuleEnv& env,
    std::vector<ExprFrame>& stack,
    Expression& current)
{
    if (stack.empty()) {
        return false;
    }
    ExprFrame& top = stack.back();
    if (top.kind == 3) {
        if (top.items.size() == top.expected.size()) {
            current = applyPostfix(lex, env, finishCallFrame(lex, top));
            stack.pop_back();
            return true;
        }
        if (!top.items.empty()) {
            lex.need(",");
        }
        return false;
    }
    if (top.kind != 4) {
        return false;
    }
    if (lex.take("}")) {
        current = applyPostfix(lex, env, finishRecordFrame(lex, env, top));
        stack.pop_back();
        return true;
    }
    const std::string field = readValueName(lex, env, false);
    std::string fieldType;
    if (!findRecordField(env, top.resultType, field, fieldType) || top.seen.contains(field)) {
        lex.fail("invalid or duplicate field " + field);
    }
    top.op = field;
    top.prefix = fieldType;
    top.seen.insert(field);
    lex.need(":");
    return false;
}

/// Complete one call, record, or variant expression frame at the top of the stack.
/// @par Satisfies
/// REQ-WS-001-048
inline bool closeCompositeFrame(
    Lexer& lex,
    const ModuleEnv& env,
    std::vector<ExprFrame>& stack,
    Expression& current)
{
    ExprFrame& top = stack.back();
    if (top.kind == 3) {
        checkType(lex, current.type, top.expected[top.items.size()]);
        top.items.push_back(current.js);
        if (top.items.size() != top.expected.size()) {
            return true;
        }
        current = applyPostfix(lex, env, finishCallFrame(lex, top));
        stack.pop_back();
        return false;
    }
    if (top.kind == 4) {
        checkType(lex, current.type, top.prefix);
        top.expected.push_back(top.op);
        top.items.push_back(current.js);
        if (lex.take(",")) {
            return true;
        }
        lex.need("}");
        current = applyPostfix(lex, env, finishRecordFrame(lex, env, top));
        stack.pop_back();
        return false;
    }
    lex.need(")");
    checkType(lex, current.type, top.expected[0]);
    current = applyPostfix(lex, env, Expression { top.resultType, top.prefix + current.js + top.suffix });
    stack.pop_back();
    return false;
}

/// Complete the top expression frame and report whether another atom is needed.
/// @par Satisfies
/// REQ-WS-001-037
inline bool closeTopFrame(
    Lexer& lex,
    const ModuleEnv& env,
    std::vector<ExprFrame>& stack,
    Expression& current)
{
    ExprFrame& top = stack.back();
    if (top.kind == 2) {
        current = combineBinary(lex, top.op, top.lhs, current);
        stack.pop_back();
        return false;
    }
    if (top.kind == 1) {
        current = applyPostfix(lex, env, applyPrefix(lex, top.op, current));
        stack.pop_back();
        return false;
    }
    if (top.kind == 0) {
        lex.need(")");
        stack.pop_back();
        current = applyPostfix(lex, env, std::move(current));
        return false;
    }
    return closeCompositeFrame(lex, env, stack, current);
}

/// Parse one Warspite 0.2 expression iteratively with a 128-level depth limit.
/// @par Satisfies
/// REQ-WS-001-037
inline Expression parseExpression(Lexer& lex, const ModuleEnv& env, std::size_t baseDepth = 1)
{
    std::vector<ExprFrame> stack;
    bool needAtom = true;
    Expression current;
    for (;;) {
        if (needAtom) {
            checkExprDepth(lex, baseDepth + stack.size(), false);
            if (prepareOperand(lex, env, stack, current)) {
                needAtom = false;
                continue;
            }
            if (startAtom(lex, env, stack, current)) {
                current = applyPostfix(lex, env, std::move(current));
                needAtom = false;
            }
            continue;
        }
        const int prec = binaryPrecedence(lex.token);
        if ((prec != 0) && (prec >= activeMinPrec(stack))) {
            checkExprDepth(lex, baseDepth + stack.size(), true);
            const std::string op = lex.token;
            stack.push_back(ExprFrame { 2, prec + 1, op, std::move(current), { }, { }, { }, { }, { }, { } });
            lex.advance();
            needAtom = true;
            continue;
        }
        if (stack.empty()) {
            return current;
        }
        needAtom = closeTopFrame(lex, env, stack, current);
    }
}

}
