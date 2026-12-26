#pragma once

#include "expr.hpp"
#include "lexer.hpp"
#include "types.hpp"

#include <cstddef>
#include <map>
#include <set>
#include <string>
#include <utility>
#include <vector>

namespace compiler {

/// Track one open block frame for iterative statement and return checking.
/// @par Satisfies
/// REQ-WS-001-024
struct BlockFrame final {
    /// Continuation kind: 0 fn, 1 ifThen, 2 ifElse, 3 for, 4 matchArm, 5
    /// matchElse, 6 match.
    /// @par Satisfies
    /// REQ-WS-001-024
    int kind = 0;
    /// Saved local bindings restored when leaving this block.
    /// @par Satisfies
    /// REQ-WS-001-073
    std::map<std::string, Local> savedLocals;
    /// True when the current block has already hit a guaranteed return.
    /// @par Satisfies
    /// REQ-WS-001-024
    bool done = false;
    /// Branch result from the matching if-then block.
    /// @par Satisfies
    /// REQ-WS-001-024
    bool thenDone = false;
    /// True when all match arms seen so far always return.
    /// @par Satisfies
    /// REQ-WS-001-050
    bool allArmsDone = true;
    /// True when the match statement already included a trailing else arm.
    /// @par Satisfies
    /// REQ-WS-001-050
    bool hasElse = false;
    /// Scrutinee temporary JavaScript name and Warspite type pair for an active
    /// match.
    /// @par Satisfies
    /// REQ-WS-001-050
    std::pair<std::string, std::string> scrutinee;
    /// Variants explicitly covered by arms of the active match statement.
    /// @par Satisfies
    /// REQ-WS-001-050
    std::set<std::string> matchedVariants;
};

/// Return the expected number of variants for a matchable sum type.
/// @par Satisfies
/// REQ-WS-001-050
inline std::size_t variantCount(const ModuleEnv& env,
    const std::string& typeStr)
{
    if (typeStr.starts_with("Option<") || typeStr.starts_with("Result<")) {
        return 2;
    }
    if (env.types.contains(typeStr) && !env.types.at(typeStr).isRecord) {
        return env.types.at(typeStr).variants.size();
    }
    return 0;
}

/// Count open block frames excluding the outer match brace wrapper.
/// @par Satisfies
/// REQ-WS-001-033
inline std::size_t openBlockDepth(const std::vector<BlockFrame>& stack)
{
    std::size_t depth = 0;
    for (const BlockFrame& frame : stack) {
        if (frame.kind != 6) {
            ++depth;
        }
    }
    return depth;
}

/// Emit one indented JavaScript output line.
/// @par Satisfies
/// REQ-WS-001-073
inline void emitLine(std::string& output, std::size_t indent,
    const std::string& line)
{
    output += std::string(indent * 2, ' ') + line + "\n";
}

/// Check that the prefix name of a match arm matches the scrutinee type.
/// @par Satisfies
/// REQ-WS-001-050
inline bool matchPrefixOk(const std::string& scrutineeType,
    const std::string& prefix)
{
    if (scrutineeType.starts_with("Option<")) {
        return prefix == "Option";
    }
    if (scrutineeType.starts_with("Result<")) {
        return prefix == "Result";
    }
    return prefix == scrutineeType;
}

/// Open a trailing else arm for an active match statement.
/// @par Satisfies
/// REQ-WS-001-050
inline void openMatchElse(Lexer& lex, const ModuleEnv& env,
    std::vector<BlockFrame>& stack, std::size_t total,
    std::string& output)
{
    BlockFrame& mf = stack.back();
    if (mf.matchedVariants.empty()) {
        lex.fail("match requires at least one variant arm");
    }
    if (mf.matchedVariants.size() == total) {
        lex.fail("redundant else arm in exhaustive match");
    }
    mf.hasElse = true;
    emitLine(output, stack.size(), "else {");
    lex.need("{");
    stack.push_back(BlockFrame { 5, env.locals, false, false, true, false, { }, { } });
}

/// Open one explicit variant arm for an active match statement.
/// @par Satisfies
/// REQ-WS-001-050
inline void openExplicitMatchArm(Lexer& lex, ModuleEnv& env,
    std::vector<BlockFrame>& stack,
    std::string& output)
{
    BlockFrame& mf = stack.back();
    const std::string prefix = lex.token;
    if (!matchPrefixOk(mf.scrutinee.second, prefix)) {
        lex.fail("match arm type mismatch");
    }
    lex.advance();
    lex.need("::");
    const std::string vname = lex.token;
    lex.advance();
    bool hasPayload = false;
    std::string payloadType;
    if (!lookupVariant(env, mf.scrutinee.second, vname, hasPayload,
            payloadType)) {
        lex.fail("unknown variant " + vname);
    }
    if (mf.matchedVariants.contains(vname)) {
        lex.fail("duplicate match arm " + vname);
    }
    const bool firstArm = mf.matchedVariants.empty();
    mf.matchedVariants.insert(vname);
    std::string bindName;
    if (lex.take("(")) {
        if (!hasPayload) {
            lex.fail("unit variant " + vname + " cannot bind a value");
        }
        bindName = readValueName(lex, env, true);
        lex.need(")");
    } else if (hasPayload) {
        lex.fail("payload variant " + vname + " requires a binding");
    } else {
        // Unit variant takes no binding.
    }
    const std::string kw = firstArm ? "if (" : "else if (";
    emitLine(output, stack.size(),
        kw + mf.scrutinee.first + ".tag === \"" + vname + "\") {");
    lex.need("{");
    BlockFrame af { 4, env.locals, false, false, true, false, { }, { } };
    if (!bindName.empty()) {
        env.locals.emplace(bindName, Local { payloadType, false });
        emitLine(output, stack.size() + 1,
            "const _" + bindName + " = " + mf.scrutinee.first + ".value;");
    }
    stack.push_back(std::move(af));
}

/// Open the next arm block or close an active match statement.
/// @par Satisfies
/// REQ-WS-001-050
inline void openNextMatchArm(Lexer& lex, ModuleEnv& env,
    std::vector<BlockFrame>& stack,
    std::string& output)
{
    BlockFrame& mf = stack.back();
    const std::size_t total = variantCount(env, mf.scrutinee.second);
    if (lex.take("}")) {
        if (mf.matchedVariants.empty()) {
            lex.fail("empty match statement");
        }
        if (!mf.hasElse && (mf.matchedVariants.size() != total)) {
            lex.fail("non-exhaustive match statement");
        }
        const bool matchReturns = mf.allArmsDone && (mf.hasElse || (mf.matchedVariants.size() == total));
        stack.pop_back();
        stack.back().done = matchReturns;
        return;
    }
    if (mf.hasElse) {
        lex.fail("match arm after else");
    }
    if (openBlockDepth(stack) >= 128) {
        lex.fail("compiler nesting limit");
    }
    if (lex.take("else")) {
        openMatchElse(lex, env, stack, total, output);
        return;
    }
    openExplicitMatchArm(lex, env, stack, output);
}

/// Open a for loop block inside the active frame.
/// @par Satisfies
/// REQ-WS-001-073
inline void parseForStatement(Lexer& lex, ModuleEnv& env,
    std::vector<BlockFrame>& stack,
    std::string& output)
{
    const std::size_t indent = stack.size();
    const std::string id = readValueName(lex, env, true);
    lex.need("in");
    const Expression listExpr = parseExpression(lex, env);
    if (!listExpr.type.starts_with("[")) {
        lex.fail("expected list");
    }
    emitLine(output, indent, "for (const _" + id + " of " + listExpr.js + ") {");
    lex.need("{");
    if (openBlockDepth(stack) >= 128) {
        lex.fail("compiler nesting limit");
    }
    BlockFrame next { 3, env.locals, false, false, true, false, { }, { } };
    env.locals.emplace(
        id, Local { listExpr.type.substr(1, listExpr.type.size() - 2), false });
    emitLine(output, indent + 1, "$Charge(b);");
    stack.push_back(std::move(next));
}

/// Open an if, for, or match control-flow block inside the active frame.
/// @par Satisfies
/// REQ-WS-001-073
inline bool parseControlStatement(Lexer& lex, ModuleEnv& env,
    std::vector<BlockFrame>& stack,
    std::string& output)
{
    const std::size_t indent = stack.size();
    if (lex.take("if")) {
        const Expression cond = parseExpression(lex, env);
        checkType(lex, cond.type, "bool");
        emitLine(output, indent, "if (" + cond.js + ") {");
        lex.need("{");
        if (openBlockDepth(stack) >= 128) {
            lex.fail("compiler nesting limit");
        }
        stack.push_back(
            BlockFrame { 1, env.locals, false, false, true, false, { }, { } });
        return true;
    }
    if (lex.take("for")) {
        parseForStatement(lex, env, stack, output);
        return true;
    }
    if (lex.take("match")) {
        const Expression scr = parseExpression(lex, env, 1);
        if (variantCount(env, scr.type) == 0) {
            lex.fail("match requires union, Option, or Result");
        }
        const std::string tmp = "$M" + std::to_string(env.matchCounter);
        ++env.matchCounter;
        emitLine(output, indent, "const " + tmp + " = " + scr.js + ";");
        lex.need("{");
        stack.push_back(
            BlockFrame { 6, { }, false, false, true, false, { tmp, scr.type }, { } });
        return true;
    }
    return false;
}

/// Parse one statement at the top of the active block frame.
/// @par Satisfies
/// REQ-WS-001-073
inline void parseStatement(Lexer& lex, ModuleEnv& env,
    std::vector<BlockFrame>& stack,
    std::string& output)
{
    BlockFrame& cur = stack.back();
    if (cur.done) {
        lex.fail("unreachable statement");
    }
    if (parseControlStatement(lex, env, stack, output)) {
        return;
    }
    const std::size_t indent = stack.size();
    const std::string head = lex.token;
    if (lex.take("return")) {
        const Expression val = parseExpression(lex, env);
        checkType(lex, val.type, env.resultType);
        emitLine(output, indent, "return " + val.js + ";");
        lex.need(";");
        cur.done = true;
        return;
    }
    if (lex.take("let") || lex.take("var")) {
        const std::string id = readValueName(lex, env, true);
        lex.need("=");
        const Expression val = parseExpression(lex, env);
        requireDataBindingType(lex, env, val.type);
        env.locals.emplace(id, Local { val.type, head == "var" });
        const std::string decl = (head == "var") ? "let _" : "const _";
        emitLine(output, indent, decl + id + " = " + val.js + ";");
        lex.need(";");
        return;
    }
    const std::string id = readValueName(lex, env, false);
    checkWritableBinding(lex, env, id);
    lex.need("=");
    const Expression val = parseExpression(lex, env);
    checkType(lex, val.type, env.locals.at(id).type);
    emitLine(output, indent, "_" + id + " = " + val.js + ";");
    lex.need(";");
}

/// Close the current block frame and update parent return-analysis state.
/// @par Satisfies
/// REQ-WS-001-024
inline void closeBlockFrame(Lexer& lex, ModuleEnv& env,
    std::vector<BlockFrame>& stack,
    std::string& output)
{
    BlockFrame finished = std::move(stack.back());
    stack.pop_back();
    env.locals = std::move(finished.savedLocals);
    emitLine(output, stack.size(), "}");
    if (finished.kind == 1) {
        if (lex.take("else")) {
            emitLine(output, stack.size(), "else {");
            lex.need("{");
            stack.push_back(
                BlockFrame { 2, env.locals, false, finished.done, true, false, { }, { } });
        } else {
            stack.back().done = false;
        }
        return;
    }
    if (finished.kind == 2) {
        const bool both = finished.thenDone && finished.done;
        stack.back().done = both;
        return;
    }
    if ((finished.kind == 4) || (finished.kind == 5)) {
        const bool allDone = stack.back().allArmsDone && finished.done;
        stack.back().allArmsDone = allDone;
        return;
    }
    if (finished.kind == 3) {
        stack.back().done = false;
        return;
    }
}

/// Parse one complete function body iteratively and enforce return checking.
/// @par Satisfies
/// REQ-WS-001-073
inline bool parseFunctionBody(Lexer& lex, ModuleEnv& env, std::string& output)
{
    lex.need("{");
    std::vector<BlockFrame> stack;
    BlockFrame root;
    root.kind = 0;
    root.savedLocals = env.locals;
    stack.push_back(std::move(root));
    emitLine(output, 1, "$Charge(b);");
    for (;;) {
        if (stack.back().kind == 6) {
            openNextMatchArm(lex, env, stack, output);
            continue;
        }
        if (lex.take("}")) {
            if (stack.size() == 1) {
                const bool returned = stack.back().done;
                emitLine(output, 0, "}");
                return returned;
            }
            closeBlockFrame(lex, env, stack, output);
            continue;
        }
        parseStatement(lex, env, stack, output);
    }
}

} // namespace compiler
