#pragma once

#include "lexer.hpp"

#include <cstddef>
#include <map>
#include <set>
#include <string>
#include <utility>
#include <vector>

namespace compiler {

/// Track the static type and mutability permission of one local binding.
/// @par Satisfies
/// REQ-WS-001-062
struct Local final {
    /// Static Warspite type string of the binding.
    /// @par Satisfies
    /// REQ-WS-001-055
    std::string type;
    /// True when the binding was declared with var.
    /// @par Satisfies
    /// REQ-WS-001-062
    bool writable = false;
};

/// Store parameter types and return type for one declared module function.
/// @par Satisfies
/// REQ-WS-001-055
struct Signature final {
    /// Ordered parameter type strings.
    /// @par Satisfies
    /// REQ-WS-001-055
    std::vector<std::string> params;
    /// Declared return type string.
    /// @par Satisfies
    /// REQ-WS-001-055
    std::string result;
};

/// Describe one user-declared record or monomorphic union type.
/// @par Satisfies
/// REQ-WS-001-045
struct TypeDecl final {
    /// True for a record declaration and false for a union declaration.
    /// @par Satisfies
    /// REQ-WS-001-045
    bool isRecord = false;
    /// Ordered record fields as name and type pairs.
    /// @par Satisfies
    /// REQ-WS-001-045
    std::vector<std::pair<std::string, std::string>> fields;
    /// Ordered union variants as name and optional payload type pairs.
    /// @par Satisfies
    /// REQ-WS-001-047
    std::vector<std::pair<std::string, std::string>> variants;
    /// True when every nested scalar leaf excludes f64.
    /// @par Satisfies
    /// REQ-WS-001-100
    bool equatable = true;
    /// True when any nested value requires outgoing boundary cloning.
    /// @par Satisfies
    /// REQ-WS-001-100
    bool boundaryClone = false;
};

/// Describe one user-declared capability interface of synchronous host
/// operations.
/// @par Satisfies
/// REQ-WS-001-067
struct CapabilityDecl final {
    /// Ordered operation names and data-type signatures.
    /// @par Satisfies
    /// REQ-WS-001-067
    std::vector<std::pair<std::string, Signature>> ops;
};

/// Maintain module-level types, functions, and active block-local bindings.
/// @par Satisfies
/// REQ-WS-001-055
struct ModuleEnv final {
    /// Declared user records and unions indexed by type name.
    /// @par Satisfies
    /// REQ-WS-001-045
    std::map<std::string, TypeDecl> types;
    /// Ordered list of user type names for deterministic runtime emission.
    /// @par Satisfies
    /// REQ-WS-001-045
    std::vector<std::string> typeOrder;
    /// Declared capability interfaces indexed by UpperCamelCase name.
    /// @par Satisfies
    /// REQ-WS-001-067
    std::map<std::string, CapabilityDecl> capabilities;
    /// Ordered list of capability names for deterministic runtime emission.
    /// @par Satisfies
    /// REQ-WS-001-067
    std::vector<std::string> capOrder;
    /// Declared functions indexed by value name.
    /// @par Satisfies
    /// REQ-WS-001-055
    std::map<std::string, Signature> functions;
    /// Active visible bindings in the current function scope.
    /// @par Satisfies
    /// REQ-WS-001-055
    std::map<std::string, Local> locals;
    /// Name of the function currently being parsed.
    /// @par Satisfies
    /// REQ-WS-001-055
    std::string currentFunction;
    /// Declared return type of the current function.
    /// @par Satisfies
    /// REQ-WS-001-055
    std::string resultType;
    /// Counter for fresh match scrutinee temporaries inside one function.
    /// @par Satisfies
    /// REQ-WS-001-097
    std::size_t matchCounter = 0;
};

/// Return true when a token names one of the six scalar types.
/// @par Satisfies
/// REQ-WS-001-097
inline bool isScalarType(const std::string& tok)
{
    return (tok == "int") || (tok == "i64") || (tok == "f64") || (tok == "bool") || (tok == "text") || (tok == "bytes");
}

/// Return true when a token names a valid associative map key type.
/// @par Satisfies
/// REQ-WS-001-100
inline bool isMapKeyType(const std::string& tok)
{
    return (tok == "int") || (tok == "i64") || (tok == "bool") || (tok == "text") || (tok == "bytes");
}

/// Consume a valid lowercase value name and enforce scope freshness when
/// requested.
/// @par Satisfies
/// REQ-WS-001-055
inline std::string readValueName(Lexer& lex, const ModuleEnv& env, bool fresh)
{
    const std::string id = lex.token;
    if (!isLowerName(id)) {
        lex.fail("expected a lowercase name");
    }
    if (fresh && (env.locals.contains(id) || env.functions.contains(id) || (id == env.currentFunction))) {
        lex.fail("duplicate name " + id);
    }
    lex.advance();
    return id;
}

/// Reject assignment to immutable record fields, immutable bindings, or unknown
/// names.
/// @par Satisfies
/// REQ-WS-001-062
inline void checkWritableBinding(const Lexer& lex, const ModuleEnv& env,
    const std::string& id)
{
    if (lex.token == ".") {
        lex.fail("cannot assign to immutable record field");
    }
    if (!env.locals.contains(id) || !env.locals.at(id).writable) {
        lex.fail(id + " is not a var");
    }
}

/// Return true when a name refers to a declared capability interface.
/// @par Satisfies
/// REQ-WS-001-098
inline bool isCapabilityType(const ModuleEnv& env, const std::string& typeStr)
{
    return env.capabilities.contains(typeStr);
}

/// Return true when an UpperCamelCase name is already declared as a type or
/// capability.
/// @par Satisfies
/// REQ-WS-001-098
inline bool isDeclaredTypeOrCap(const ModuleEnv& env, const std::string& name)
{
    return env.types.contains(name) || env.capabilities.contains(name);
}

/// Reject local let or var bindings whose type is a capability handle.
/// @par Satisfies
/// REQ-WS-001-062
inline void requireDataBindingType(const Lexer& lex, const ModuleEnv& env,
    const std::string& typeStr)
{
    if (isCapabilityType(env, typeStr)) {
        lex.fail("capability handle cannot be bound locally");
    }
}

/// Enforce the 128-level maximum nesting depth for composite type expressions.
/// @par Satisfies
/// REQ-WS-001-089
inline void checkTypeDepth(const Lexer& lex, std::size_t nextDepth)
{
    if (nextDepth > 128) {
        lex.fail("compiler nesting limit");
    }
}

/// Compute the maximum syntactic nesting depth of a canonical type string.
/// @par Satisfies
/// REQ-WS-001-089
inline std::size_t measureTypeDepth(const std::string& typeStr)
{
    std::size_t depth = 0;
    std::size_t peak = 0;
    for (char ch : typeStr) {
        if ((ch == '[') || (ch == '<')) {
            ++depth;
            if (depth > peak) {
                peak = depth;
            }
        } else if ((ch == ']') || (ch == '>')) {
            if (depth > 0) {
                --depth;
            }
        } else {
            // Leaf type names and commas do not alter constructor nesting.
        }
    }
    return peak + 1;
}

/// Reject constructed or inferred composite type strings deeper than 128
/// levels.
/// @par Satisfies
/// REQ-WS-001-089
inline void checkConstructedTypeDepth(const Lexer& lex,
    const std::string& typeStr)
{
    if (measureTypeDepth(typeStr) > 128) {
        lex.fail("compiler nesting limit");
    }
}

/// Split the top-level arguments of a canonical Result or Map type string.
/// @par Satisfies
/// REQ-WS-001-097
inline bool splitBinaryType(const std::string& typeStr,
    const std::string& prefix, std::string& firstOut,
    std::string& secondOut)
{
    if (!typeStr.starts_with(prefix) || !typeStr.ends_with(">")) {
        return false;
    }
    const std::string inner = typeStr.substr(prefix.size(), typeStr.size() - prefix.size() - 1);
    int depth = 0;
    for (std::size_t i = 0; i < inner.size(); ++i) {
        const char ch = inner[i];
        if ((ch == '<') || (ch == '[')) {
            ++depth;
        } else if ((ch == '>') || (ch == ']')) {
            --depth;
        } else if ((ch == ',') && (depth == 0)) {
            const std::size_t start = inner.find_first_not_of(' ', i + 1);
            firstOut.assign(inner, 0, i);
            if (start == std::string::npos) {
                secondOut.clear();
            } else {
                secondOut.assign(inner, start, std::string::npos);
            }
            return !firstOut.empty() && !secondOut.empty();
        } else {
            // Keep scanning until a top-level comma separates both arguments.
        }
    }
    return false;
}

/// State entry for iterative parsing of nested composite type expressions.
/// @par Satisfies
/// REQ-WS-001-097
struct TypeFrame final {
    /// Constructor kind: 0 list, 1 option, 2/3 result, 4/5 map.
    /// @par Satisfies
    /// REQ-WS-001-097
    int kind = 0;
    /// Completed first argument when kind equals 3 or 5.
    /// @par Satisfies
    /// REQ-WS-001-097
    std::string first;
};

/// Parse one type leaf (scalar or declared user type name) at the current
/// token.
/// @par Satisfies
/// REQ-WS-001-045
inline std::string parseTypeLeaf(Lexer& lex, const ModuleEnv& env)
{
    const std::string tok = lex.token;
    if (isScalarType(tok)) {
        lex.advance();
        return tok;
    }
    if (isTypeName(tok) && env.types.contains(tok)) {
        lex.advance();
        return tok;
    }
    lex.fail("expected int, bool or text");
}

/// Advance past one opening composite type constructor or leaf type.
/// @par Satisfies
/// REQ-WS-001-097
inline bool openTypeStep(Lexer& lex, const ModuleEnv& env,
    std::vector<TypeFrame>& stack, std::string& current)
{
    checkTypeDepth(lex, stack.size() + 1);
    if (lex.take("[")) {
        stack.push_back(TypeFrame { 0, { } });
        return true;
    }
    if (lex.token == "Option") {
        lex.advance();
        lex.need("<");
        stack.push_back(TypeFrame { 1, { } });
        return true;
    }
    if (lex.token == "Result") {
        lex.advance();
        lex.need("<");
        stack.push_back(TypeFrame { 2, { } });
        return true;
    }
    if (lex.token == "Map") {
        lex.advance();
        lex.need("<");
        stack.push_back(TypeFrame { 4, { } });
        return true;
    }
    current = parseTypeLeaf(lex, env);
    return false;
}

/// Parse one type expression iteratively while enforcing the 128-level depth
/// limit.
/// @par Satisfies
/// REQ-WS-001-097
inline std::string parseType(Lexer& lex, const ModuleEnv& env)
{
    std::vector<TypeFrame> stack;
    std::string current;
    bool expectingType = true;
    for (;;) {
        if (expectingType) {
            expectingType = openTypeStep(lex, env, stack, current);
            continue;
        }
        if (stack.empty()) {
            return current;
        }
        TypeFrame frame = std::move(stack.back());
        stack.pop_back();
        if (frame.kind == 0) {
            lex.need("]");
            current = "[" + current + "]";
        } else if (frame.kind == 1) {
            lex.need(">");
            current = "Option<" + current + ">";
        } else if ((frame.kind == 2) || (frame.kind == 4)) {
            if ((frame.kind == 4) && !isMapKeyType(current)) {
                lex.fail("invalid map key type " + current);
            }
            lex.need(",");
            frame.kind = (frame.kind == 2) ? 3 : 5;
            frame.first = std::move(current);
            stack.push_back(std::move(frame));
            expectingType = true;
        } else {
            lex.need(">");
            const std::string head = (frame.kind == 3) ? "Result<" : "Map<";
            current = head + frame.first + ", " + current + ">";
        }
    }
}

/// Enqueue direct child types of one composite type or verify leaf equatability.
/// @par Satisfies
/// REQ-WS-001-100
inline bool stepEquatableType(const ModuleEnv& env, const std::string& cur,
    std::vector<std::string>& pending)
{
    if (cur.starts_with("[")) {
        pending.push_back(cur.substr(1, cur.size() - 2));
        return true;
    }
    if (cur.starts_with("Option<")) {
        pending.push_back(cur.substr(7, cur.size() - 8));
        return true;
    }
    std::string firstT;
    std::string secondT;
    if (splitBinaryType(cur, "Result<", firstT, secondT)
        || splitBinaryType(cur, "Map<", firstT, secondT)) {
        pending.push_back(std::move(firstT));
        pending.push_back(std::move(secondT));
        return true;
    }
    if (env.types.contains(cur)) {
        return env.types.at(cur).equatable;
    }
    return isMapKeyType(cur);
}

/// Return true when a canonical type contains no f64 leaf at any depth.
/// @par Satisfies
/// REQ-WS-001-100
inline bool isEquatable(const ModuleEnv& env, const std::string& typeStr)
{
    std::vector<std::string> pending { typeStr };
    while (!pending.empty()) {
        const std::string cur = std::move(pending.back());
        pending.pop_back();
        if (!stepEquatableType(env, cur, pending)) {
            return false;
        }
    }
    return true;
}

/// Enqueue direct child types or return true when a type requires cloning.
/// @par Satisfies
/// REQ-WS-001-100
inline bool stepBoundaryCloneType(const ModuleEnv& env, const std::string& cur,
    std::vector<std::string>& pending)
{
    if ((cur == "bytes") || cur.starts_with("Map<")) {
        return true;
    }
    if (cur.starts_with("[")) {
        pending.push_back(cur.substr(1, cur.size() - 2));
        return false;
    }
    if (cur.starts_with("Option<")) {
        pending.push_back(cur.substr(7, cur.size() - 8));
        return false;
    }
    std::string okT;
    std::string errT;
    if (splitBinaryType(cur, "Result<", okT, errT)) {
        pending.push_back(std::move(okT));
        pending.push_back(std::move(errT));
        return false;
    }
    if (env.types.contains(cur)) {
        return env.types.at(cur).boundaryClone;
    }
    return false;
}

/// Return true when a canonical type contains bytes or Map at any depth.
/// @par Satisfies
/// REQ-WS-001-100
inline bool needsBoundaryClone(const ModuleEnv& env, const std::string& typeStr)
{
    std::vector<std::string> pending { typeStr };
    while (!pending.empty()) {
        const std::string cur = std::move(pending.back());
        pending.pop_back();
        if (stepBoundaryCloneType(env, cur, pending)) {
            return true;
        }
    }
    return false;
}

/// Parse one function parameter type allowing a declared capability name at top
/// level.
/// @par Satisfies
/// REQ-WS-001-098
inline std::string parseParamType(Lexer& lex, const ModuleEnv& env)
{
    const std::string tok = lex.token;
    if (isTypeName(tok) && isCapabilityType(env, tok)) {
        lex.advance();
        return tok;
    }
    return parseType(lex, env);
}

/// Parse one record declaration and register it only after validating all
/// fields.
/// @par Satisfies
/// REQ-WS-001-045
inline void parseRecordDecl(Lexer& lex, ModuleEnv& env)
{
    const std::string name = lex.token;
    if (!isTypeName(name) || isReservedTypeName(name) || isDeclaredTypeOrCap(env, name)) {
        lex.fail("invalid or duplicate type name " + name);
    }
    lex.advance();
    lex.need("{");
    TypeDecl decl;
    decl.isRecord = true;
    std::set<std::string> seen;
    if (lex.token == "}") {
        lex.fail("empty record " + name);
    }
    do {
        const std::string field = readValueName(lex, env, false);
        if ((field == "then") || seen.contains(field)) {
            lex.fail("invalid or duplicate field " + field);
        }
        seen.insert(field);
        lex.need(":");
        const std::string ft = parseType(lex, env);
        if (!isEquatable(env, ft)) {
            decl.equatable = false;
        }
        if (needsBoundaryClone(env, ft)) {
            decl.boundaryClone = true;
        }
        decl.fields.emplace_back(field, ft);
        if (!lex.take(",")) {
            break;
        }
    } while (lex.token != "}");
    lex.need("}");
    env.types.emplace(name, std::move(decl));
    env.typeOrder.push_back(name);
}

/// Parse one monomorphic union declaration and register it after validating
/// variants.
/// @par Satisfies
/// REQ-WS-001-047
inline void parseUnionDecl(Lexer& lex, ModuleEnv& env)
{
    const std::string name = lex.token;
    if (!isTypeName(name) || isReservedTypeName(name) || isDeclaredTypeOrCap(env, name)) {
        lex.fail("invalid or duplicate type name " + name);
    }
    lex.advance();
    lex.need("{");
    TypeDecl decl;
    decl.isRecord = false;
    std::set<std::string> seen;
    if (lex.token == "}") {
        lex.fail("empty union " + name);
    }
    do {
        const std::string vname = lex.token;
        if (!isTypeName(vname) || seen.contains(vname)) {
            lex.fail("invalid or duplicate variant " + vname);
        }
        seen.insert(vname);
        lex.advance();
        std::string payload;
        if (lex.take("(")) {
            payload = parseType(lex, env);
            if (!isEquatable(env, payload)) {
                decl.equatable = false;
            }
            if (needsBoundaryClone(env, payload)) {
                decl.boundaryClone = true;
            }
            lex.need(")");
        }
        decl.variants.emplace_back(vname, payload);
        if (!lex.take(",")) {
            break;
        }
    } while (lex.token != "}");
    lex.need("}");
    env.types.emplace(name, std::move(decl));
    env.typeOrder.push_back(name);
}

/// Parse one synchronous operation signature inside a capability declaration.
/// @par Satisfies
/// REQ-WS-001-067
inline std::pair<std::string, Signature>
parseCapabilityOp(Lexer& lex, const ModuleEnv& env,
    std::set<std::string>& seenOps)
{
    lex.need("fn");
    const std::string opName = readValueName(lex, env, false);
    if ((opName == "then") || seenOps.contains(opName)) {
        lex.fail("invalid or duplicate capability operation " + opName);
    }
    seenOps.insert(opName);
    lex.need("(");
    Signature sig;
    std::set<std::string> seenParams;
    if (lex.token != ")") {
        do {
            const std::string paramName = readValueName(lex, env, false);
            if (seenParams.contains(paramName)) {
                lex.fail("duplicate capability parameter " + paramName);
            }
            seenParams.insert(paramName);
            lex.need(":");
            sig.params.push_back(parseType(lex, env));
        } while (lex.take(","));
    }
    lex.need(")");
    lex.need("->");
    sig.result = parseType(lex, env);
    lex.need(";");
    return { opName, std::move(sig) };
}

/// Parse one capability interface declaration and register it after checking
/// all operations.
/// @par Satisfies
/// REQ-WS-001-067
inline void parseCapabilityDecl(Lexer& lex, ModuleEnv& env)
{
    const std::string name = lex.token;
    if (!isTypeName(name) || isReservedTypeName(name) || isDeclaredTypeOrCap(env, name)) {
        lex.fail("invalid or duplicate capability name " + name);
    }
    lex.advance();
    lex.need("{");
    if (lex.token == "}") {
        lex.fail("empty capability " + name);
    }
    CapabilityDecl decl;
    std::set<std::string> seenOps;
    while (lex.token != "}") {
        decl.ops.push_back(parseCapabilityOp(lex, env, seenOps));
    }
    lex.need("}");
    env.capabilities.emplace(name, std::move(decl));
    env.capOrder.push_back(name);
}

/// Look up an operation signature on a declared capability interface.
/// @par Satisfies
/// REQ-WS-001-067
inline bool findCapabilityOp(const ModuleEnv& env, const std::string& capType,
    const std::string& opName, Signature& outSig)
{
    if (!env.capabilities.contains(capType)) {
        return false;
    }
    for (const std::pair<std::string, Signature>& item :
        env.capabilities.at(capType).ops) {
        if (item.first == opName) {
            outSig = item.second;
            return true;
        }
    }
    return false;
}

/// Look up a declared record field type by name.
/// @par Satisfies
/// REQ-WS-001-045
inline bool findRecordField(const ModuleEnv& env, const std::string& recType,
    const std::string& field, std::string& outType)
{
    if (!env.types.contains(recType)) {
        return false;
    }
    const TypeDecl& decl = env.types.at(recType);
    if (!decl.isRecord) {
        return false;
    }
    for (const std::pair<std::string, std::string>& item : decl.fields) {
        if (item.first == field) {
            outType = item.second;
            return true;
        }
    }
    return false;
}

/// Look up a variant payload for built-in Option and Result types.
/// @par Satisfies
/// REQ-WS-001-097
inline bool lookupBuiltinVariant(const std::string& typeStr,
    const std::string& variant, bool& hasPayload,
    std::string& payloadType, bool& matched)
{
    matched = true;
    if (typeStr.starts_with("Option<") && typeStr.ends_with(">")) {
        if (variant == "None") {
            hasPayload = false;
            payloadType.clear();
            return true;
        }
        if (variant == "Some") {
            hasPayload = true;
            payloadType = typeStr.substr(7, typeStr.size() - 8);
            return true;
        }
        return false;
    }
    std::string okT;
    std::string errT;
    if (splitBinaryType(typeStr, "Result<", okT, errT)) {
        if ((variant == "Ok") || (variant == "Err")) {
            hasPayload = true;
            payloadType = (variant == "Ok") ? okT : errT;
            return true;
        }
        return false;
    }
    matched = false;
    return false;
}

/// Look up a variant payload type for a user union, Option, or Result type.
/// @par Satisfies
/// REQ-WS-001-047
inline bool lookupVariant(const ModuleEnv& env, const std::string& typeStr,
    const std::string& variant, bool& hasPayload,
    std::string& payloadType)
{
    bool builtinMatched = false;
    const bool builtinOk = lookupBuiltinVariant(typeStr, variant, hasPayload,
        payloadType, builtinMatched);
    if (builtinMatched) {
        return builtinOk;
    }
    if (!env.types.contains(typeStr) || env.types.at(typeStr).isRecord) {
        return false;
    }
    for (const std::pair<std::string, std::string>& item :
        env.types.at(typeStr).variants) {
        if (item.first == variant) {
            hasPayload = !item.second.empty();
            payloadType = item.second;
            return true;
        }
    }
    return false;
}

} // namespace compiler
