#pragma once

#include "lexer.hpp"
#include "types.hpp"

#include <cstddef>
#include <map>
#include <string>
#include <vector>

namespace compiler {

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

/// Resolve one qualified built-in intrinsic name for integer or floating-point
/// types.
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

/// Format a completed pure intrinsic call expression from evaluated arguments.
/// @par Satisfies
/// REQ-WS-001-041
inline std::string formatIntrinsicCall(const std::string& prefix,
    const std::vector<std::string>& items,
    const std::string& suffix)
{
    std::string js = prefix;
    for (std::size_t i = 0; i < items.size(); ++i) {
        if (i != 0) {
            js += ", ";
        }
        js += items[i];
    }
    js += suffix;
    return js;
}

/// Look up an earlier module function signature for an unqualified call.
/// @par Satisfies
/// REQ-WS-001-061
inline Signature resolveUserCall(const Lexer& lex, const ModuleEnv& env,
    const std::string& id)
{
    if (!env.functions.contains(id)) {
        lex.fail("unknown or forward call " + id);
    }
    return env.functions.at(id);
}

/// Consume one bare capability handle argument matching expectedCapType without
/// parentheses.
/// @par Satisfies
/// REQ-WS-001-061
inline std::string
consumeCapabilityForwardArg(Lexer& lex, const ModuleEnv& env,
    const std::string& expectedCapType)
{
    const std::string id = readValueName(lex, env, false);
    if (!env.locals.contains(id) || (env.locals.at(id).type != expectedCapType)) {
        lex.fail("expected capability handle of type " + expectedCapType);
    }
    return "_" + id;
}

/// Format a completed module function call forwarding the shared budget
/// counter.
/// @par Satisfies
/// REQ-WS-001-061
inline std::string formatUserCall(const std::string& prefix,
    const std::vector<std::string>& items,
    const std::string& suffix)
{
    std::string js = prefix;
    for (const std::string& item : items) {
        js += ", ";
        js += item;
    }
    js += suffix;
    return js;
}

/// Validate a capability receiver binding and look up the requested operation
/// signature.
/// @par Satisfies
/// REQ-WS-001-069
inline Signature resolveCapabilityOp(const Lexer& lex, const ModuleEnv& env,
    const std::string& receiver,
    const std::string& opName)
{
    if (!env.locals.contains(receiver)) {
        lex.fail("unknown receiver " + receiver);
    }
    const std::string& recType = env.locals.at(receiver).type;
    if (!isCapabilityType(env, recType)) {
        lex.fail("records have no methods");
    }
    Signature sig;
    if (!findCapabilityOp(env, recType, opName, sig)) {
        lex.fail("unknown capability operation " + opName);
    }
    return sig;
}

/// Format a completed synchronous capability operation call through the runtime
/// guard.
/// @par Satisfies
/// REQ-WS-001-069
inline std::string formatCapabilityCall(const std::string& prefix,
    const std::vector<std::string>& items,
    const std::string& suffix)
{
    std::string js = prefix;
    for (std::size_t i = 0; i < items.size(); ++i) {
        if (i != 0) {
            js += ", ";
        }
        js += items[i];
    }
    js += suffix;
    return js;
}

} // namespace compiler
