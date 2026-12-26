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

/// Resolve one qualified built-in Text intrinsic call signature and lowering.
/// @par Satisfies
/// REQ-WS-001-084
inline bool resolveTextIntrinsic(const std::string& qualified,
    IntrinsicSpec& out)
{
    static const StringMap<IntrinsicSpec> table = {
        { "Text::len", { { "text" }, "int", "", ".length" } },
        { "Text::is_empty", { { "text" }, "bool", "(", ".length === 0)" } },
        { "Text::concat", { { "text", "text" }, "text", "$TextConcat(b, ", ")" } },
        { "Text::contains", { { "text", "text" }, "bool", "$TextContains(b, ", ")" } },
        { "Text::starts_with", { { "text", "text" }, "bool", "$TextStarts(b, ", ")" } },
        { "Text::ends_with", { { "text", "text" }, "bool", "$TextEnds(b, ", ")" } },
        { "Text::code_unit_at", { { "text", "int" }, "Option<int>", "$TextCodeAt(", ")" } },
        { "Text::slice", { { "text", "int", "int" }, "Option<text>", "$TextSlice(b, ", ")" } },
    };
    const StringMap<IntrinsicSpec>::const_iterator found = table.find(qualified);
    if (found == table.end()) {
        return false;
    }
    out = found->second;
    return true;
}

/// Resolve one qualified built-in Bytes intrinsic call signature and lowering.
/// @par Satisfies
/// REQ-WS-001-102
inline bool resolveBytesIntrinsic(const std::string& qualified,
    IntrinsicSpec& out)
{
    static const StringMap<IntrinsicSpec> table = {
        { "Bytes::empty", { { }, "bytes", "new Uint8Array(0)", "" } },
        { "Bytes::len", { { "bytes" }, "int", "", ".length" } },
        { "Bytes::is_empty", { { "bytes" }, "bool", "(", ".length === 0)" } },
        { "Bytes::get", { { "bytes", "int" }, "Option<int>", "$BytesGet(", ")" } },
        { "Bytes::push", { { "bytes", "int" }, "Option<bytes>", "$BytesPush(b, ", ")" } },
        { "Bytes::from_list", { { "[int]" }, "Option<bytes>", "$BytesFromList(b, ", ")" } },
        { "Bytes::to_list", { { "bytes" }, "[int]", "$BytesToList(b, ", ")" } },
        { "Bytes::concat", { { "bytes", "bytes" }, "bytes", "$BytesConcat(b, ", ")" } },
        { "Bytes::slice", { { "bytes", "int", "int" }, "Option<bytes>", "$BytesSlice(b, ", ")" } },
        { "Bytes::from_utf8", { { "text" }, "Option<bytes>", "$BytesFromUtf8(b, ", ")" } },
        { "Bytes::to_utf8", { { "bytes" }, "Option<text>", "$BytesToUtf8(b, ", ")" } },
    };
    const StringMap<IntrinsicSpec>::const_iterator found = table.find(qualified);
    if (found == table.end()) {
        return false;
    }
    out = found->second;
    return true;
}

/// Resolve one qualified built-in intrinsic name for numeric, text, or byte
/// types.
/// @par Satisfies
/// REQ-WS-001-041
inline bool resolveIntrinsic(const std::string& qualified, IntrinsicSpec& out)
{
    if (qualified.starts_with("Text::")) {
        return resolveTextIntrinsic(qualified, out);
    }
    if (qualified.starts_with("Bytes::")) {
        return resolveBytesIntrinsic(qualified, out);
    }
    static const StringMap<IntrinsicSpec> table = {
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
    const StringMap<IntrinsicSpec>::const_iterator found = table.find(qualified);
    if (found == table.end()) {
        return false;
    }
    out = found->second;
    return true;
}

/// Resolve one qualified built-in intrinsic or reject the call.
/// @par Satisfies
/// REQ-WS-001-041
inline IntrinsicSpec requireIntrinsic(const Lexer& lex, const std::string& qualified)
{
    IntrinsicSpec spec;
    if (!resolveIntrinsic(qualified, spec)) {
        lex.fail("unknown intrinsic " + qualified);
    }
    return spec;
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
/// REQ-WS-001-096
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
/// REQ-WS-001-096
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
/// REQ-WS-001-096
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

/// Format the argTypes and returnType suffix for a capability call expression.
/// @par Satisfies
/// REQ-WS-001-069
inline std::string formatCapCallSuffix(const ModuleEnv& env,
    const Signature& sig)
{
    bool anyClone = false;
    for (const std::string& paramType : sig.params) {
        if (needsBoundaryClone(env, paramType)) {
            anyClone = true;
            break;
        }
    }
    if (!anyClone) {
        return "], null, \"" + sig.result + "\")";
    }
    std::string suffix = "], [";
    for (std::size_t i = 0; i < sig.params.size(); ++i) {
        if (i != 0) {
            suffix += ", ";
        }
        if (needsBoundaryClone(env, sig.params[i])) {
            suffix += "\"" + sig.params[i] + "\"";
        } else {
            suffix += "\"\"";
        }
    }
    suffix += "], \"" + sig.result + "\")";
    return suffix;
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
