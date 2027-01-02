#include "bc_flow.hpp"
#include "bc_format.hpp"
#include "ir.hpp"
#include "lexer.hpp"
#include "parser.hpp"
#include "runtime.hpp"
#include "types.hpp"
#include "vm_stdio.hpp"
#if defined(WARSPITE_EXTERNAL_WSBC)
#include <wsbc/Runtime.hpp>
#endif

#include <array>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <iterator>
#include <map>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace compiler {

/// Emit the module-level type and capability descriptor tables.
/// @par Satisfies
/// REQ-WS-001-105
inline std::string emitTypesTable(const ModuleEnv& env)
{
    std::string out { "const $Types = {" };
    if (!env.typeOrder.empty()) {
        out += "\n";
        for (std::size_t i { 0U }; i < env.typeOrder.size(); ++i) {
            const std::string& name { env.typeOrder[i] };
            const TypeDecl& decl { env.types.at(name) };
            decl.isRecord ? appendRecordSpec(out, name, decl.fields, decl.boundaryClone) : appendUnionSpec(out, name, decl.variants, decl.boundaryClone);
            out += ((i + 1U) < env.typeOrder.size()) ? ",\n" : "\n";
        }
    }
    out += "};\nconst $Caps = {";
    if (!env.capOrder.empty()) {
        out += "\n";
        for (std::size_t i { 0U }; i < env.capOrder.size(); ++i) {
            appendCapabilitySpec(out, env.capOrder[i], env.capabilities.at(env.capOrder[i]).ops);
            out += ((i + 1U) < env.capOrder.size()) ? ",\n" : "\n";
        }
    }
    return out + "};\n";
}

/// Emit one exported wrapper with non-reentrancy and arity guards.
/// @par Satisfies
/// REQ-WS-001-105
inline void emitFunctionWrapper(std::string& bodyOut, const ModuleEnv& env,
    const std::string& args, const std::string& checks)
{
    bodyOut += "export { $$" + env.currentFunction + " as " + env.currentFunction + " };\n";
    bodyOut += "function $$" + env.currentFunction + "(" + args + ") {\n";
    bodyOut += "  if ($Active) {\n    $Reentered = true;\n    throw new TypeError(\"reentrant call\");\n  }\n";
    bodyOut += "  $Active = true;\n  try {\n";
    bodyOut += "    if (arguments.length !== " + std::to_string(env.locals.size()) + ") throw new TypeError(\"argument count\");\n";
    bodyOut += "    const b = {left: 65536};\n";
    const std::string call { "$" + env.currentFunction + "(" + checks + ")" };
    bodyOut += needsBoundaryClone(env, env.resultType) ? ("    return $Out(b, " + call + ", \"" + env.resultType + "\");\n") : ("    return " + call + ";\n");
    bodyOut += "  } finally {\n    $Active = false;\n    $Reentered = false;\n  }\n}\n";
}

/// Parse one function declaration and emit its exported wrapper and body.
/// @par Satisfies
/// REQ-WS-001-105
inline void parseFunction(Lexer& lex, ModuleEnv& env, std::string& bodyOut)
{
    lex.need("fn");
    env.locals.clear();
    env.currentFunction.clear();
    env.matchCounter = 0;
    env.currentFunction = readValueName(lex, env, true);
    if (env.currentFunction == "then") {
        lex.fail("then is reserved for module loading");
    }
    lex.need("(");
    Signature sig;
    std::string args;
    std::string checks { "b" };
    std::string params { "b" };
    if (lex.token != ")") {
        do {
            const std::string id { readValueName(lex, env, true) };
            lex.need(":");
            const std::string paramType { parseParamType(lex, env) };
            env.locals.emplace(id, Local { paramType, false });
            sig.params.push_back(paramType);
            args += (args.empty() ? "" : ", ") + ("_" + id);
            params += ", _" + id;
            checks += ", " + std::string(isCapabilityType(env, paramType) ? "$CheckCap(b, _" : "$Check(b, _") + id + ", \"" + paramType + "\")";
        } while (lex.take(","));
    }
    lex.need(")");
    lex.need("->");
    env.resultType = parseType(lex, env);
    sig.result = env.resultType;
    emitFunctionWrapper(bodyOut, env, args, checks);
    bodyOut += "function $" + env.currentFunction + "(" + params + ") {\n";
    if (!parseFunctionBody(lex, env, bodyOut)) {
        lex.fail(env.currentFunction + " may finish without returning");
    }
    env.functions.emplace(env.currentFunction, std::move(sig));
}

/// Intern one type name in both the intermediate and bytecode tables.
/// @par Satisfies
/// REQ-WS-001-110
inline std::uint32_t lowerIrIntern(std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&>& fe, const std::string& ty)
{
    requireIrType(std::get<2>(fe), ty);
    return bcInternType(std::get<3>(fe), ty, static_cast<std::uint8_t>(static_cast<std::uint32_t>(isEquatable(std::get<1>(fe), ty)) | (static_cast<std::uint32_t>(needsBoundaryClone(std::get<1>(fe), ty)) << 1U)));
}

/// Lower one binary expression iteratively using an explicit operator stack.
/// @par Satisfies
/// REQ-WS-001-105
inline std::pair<std::uint32_t, std::string> lowerIrExpr(std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&>& fe, std::tuple<StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, std::vector<std::uint32_t>&, std::uint32_t&>& st);

/// Lower one list literal, numeric literal, or record literal into the arena.
/// @par Satisfies
/// REQ-WS-001-105
inline std::pair<std::uint32_t, std::string> lowerIrRecordOrEmpty(std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&>& fe, std::tuple<StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, std::vector<std::uint32_t>&, std::uint32_t&>& st, const std::string& full)
{
    if (isDigit(full.front())) {
        static const StringMap<std::uint8_t> kLitKind { { "int", 0U }, { "i64", 1U }, { "f64", 2U } };
        std::string ty;
        std::string js;
        if (!parseNumericLiteral(full, ty, js)) {
            std::get<0>(fe).fail("invalid numeric literal");
        }
        const std::uint8_t k { kLitKind.at(ty) };
        const std::int64_t pI { std::stoll(k == 2U ? "0" : full.substr(0U, full.size() - (3U * static_cast<std::size_t>(k == 1U)))) };
        const std::uint64_t raw { (std::array<std::uint64_t, 3> { static_cast<std::uint64_t>(static_cast<std::uint32_t>(static_cast<std::int32_t>(pI))), static_cast<std::uint64_t>(pI), std::bit_cast<std::uint64_t>(std::strtod(full.c_str(), nullptr)) })[k] };
        const std::uint32_t wa[2] { static_cast<std::uint32_t>(raw), static_cast<std::uint32_t>(raw >> 32U) };
        const std::uint32_t cnt { static_cast<std::uint32_t>(1U + static_cast<std::size_t>(k != 0U)) };
        return { irAddExpr(std::get<2>(fe), IrExpr { k, lowerIrIntern(fe, ty), 0U, irAppendPool(std::get<2>(fe), std::vector<std::uint32_t>(wa, wa + cnt)), cnt }), ty };
    }
    if (full == "[") {
        std::vector<std::uint32_t> els;
        std::string et;
        while (std::get<0>(fe).token != "]") {
            const std::pair<std::uint32_t, std::string> ev { lowerIrExpr(fe, st) };
            els.push_back(ev.first);
            et = "[" + ev.second + "]";
            if (!std::get<0>(fe).take(",")) {
                break;
            }
        }
        std::get<0>(fe).need("]");
        return { irAddExpr(std::get<2>(fe), IrExpr { 11U, lowerIrIntern(fe, et), 0U, irAppendPool(std::get<2>(fe), els), static_cast<std::uint32_t>(els.size()) }), et };
    }
    StringMap<std::uint32_t> scratch;
    std::vector<std::uint32_t> kids;
    while (std::get<0>(fe).token != "}") {
        const std::string fn { std::get<0>(fe).token };
        std::get<0>(fe).advance();
        std::get<0>(fe).need(":");
        const std::pair<std::uint32_t, std::string> fv { lowerIrExpr(fe, st) };
        std::get<3>(st).push_back(lowerIrIntern(fe, fv.second));
        scratch[fn] = std::get<4>(st) + static_cast<std::uint32_t>(std::get<3>(st).size()) - 1U;
        kids.push_back(irAddExpr(std::get<2>(fe), IrExpr { 14U, 0U, scratch[fn], irAppendPool(std::get<2>(fe), { fv.first }), 1U }));
        if (!std::get<0>(fe).take(",")) {
            break;
        }
    }
    std::get<0>(fe).need("}");
    for (const std::pair<std::string, std::string>& df : std::get<1>(fe).types.at(full).fields) {
        kids.push_back(scratch.at(df.first));
    }
    return { irAddExpr(std::get<2>(fe), IrExpr { 15U, lowerIrIntern(fe, full), static_cast<std::uint32_t>(std::get<1>(fe).types.at(full).fields.size()), irAppendPool(std::get<2>(fe), kids), static_cast<std::uint32_t>(kids.size()) }), full };
}

/// Parse one parenthesised argument list into arena node identifiers.
/// @par Satisfies
/// REQ-WS-001-105
inline std::vector<std::uint32_t> lowerIrCallArgs(std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&>& fe, std::tuple<StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, std::vector<std::uint32_t>&, std::uint32_t&>& st, std::string& firstT)
{
    std::vector<std::uint32_t> args;
    if (!std::get<0>(fe).take("(")) {
        return args;
    }
    while (std::get<0>(fe).token != ")") {
        const std::pair<std::uint32_t, std::string> av { lowerIrExpr(fe, st) };
        if (firstT.empty()) {
            firstT = av.second;
        }
        args.push_back(av.first);
        if (!std::get<0>(fe).take(",")) {
            break;
        }
    }
    std::get<0>(fe).need(")");
    return args;
}

/// Lower one qualified intrinsic, empty collection, or variant constructor.
/// @par Satisfies
/// REQ-WS-001-105
inline std::pair<std::uint32_t, std::string> lowerIrUpper(std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&>& fe, std::tuple<StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, std::vector<std::uint32_t>&, std::uint32_t&>& st, const std::string& base)
{
    static const StringSet kCols { "List", "Map" };
    static const StringSet kSums { "Option", "Result" };
    static const StringMap<std::uint32_t> kSumVar { { "None", 0U }, { "Some", 1U }, { "Ok", 0U }, { "Err", 1U } };
    static void (*const kBind[2])(const Lexer&, const std::string&, const std::string&, std::vector<std::string>&, std::string&) { &bindListIntrinsicFirstArg, &bindMapIntrinsicFirstArg };
    std::get<0>(fe).advance();
    std::string full { base };
    std::string colTy;
    if (std::get<0>(fe).take("<")) {
        const std::string t1 { parseType(std::get<0>(fe), std::get<1>(fe)) };
        const std::string t2 { std::get<0>(fe).take(",") ? parseType(std::get<0>(fe), std::get<1>(fe)) : "" };
        colTy = t2.empty() ? ("[" + t1 + "]") : ("Map<" + t1 + ", " + t2 + ">");
        full += "<" + t1 + (t2.empty() ? "" : (", " + t2)) + ">";
        std::get<0>(fe).need(">");
    }
    if (std::get<0>(fe).take("{")) {
        return lowerIrRecordOrEmpty(fe, st, full);
    }
    std::get<0>(fe).need("::");
    const std::string mem { std::get<0>(fe).token };
    std::get<0>(fe).advance();
    std::string firstT;
    const std::vector<std::uint32_t> args { lowerIrCallArgs(fe, st, firstT) };
    if (!isLower(mem.front())) {
        const bool isSum { kSums.contains(base) };
        std::uint32_t vIdx { isSum ? kSumVar.at(mem) : 0U };
        while (!isSum && (std::get<1>(fe).types.at(full).variants[vIdx].first != mem)) {
            vIdx += 1U;
        }
        return { irAddExpr(std::get<2>(fe), IrExpr { 17U, lowerIrIntern(fe, full), vIdx, irAppendPool(std::get<2>(fe), args), static_cast<std::uint32_t>(args.size()) }), full };
    }
    if ((static_cast<int>(kCols.contains(base)) * static_cast<int>(mem == "empty")) != 0) {
        return { irAddExpr(std::get<2>(fe), IrExpr { static_cast<std::uint8_t>(12U + static_cast<std::uint32_t>(base == "Map")), lowerIrIntern(fe, colTy), 0U, 0U, 0U }), colTy };
    }
    std::string resT;
    std::uint32_t bOp { 0U };
    if (kCols.contains(base)) {
        bOp = lowerIrIntern(fe, firstT);
        std::vector<std::string> exp;
        kBind[static_cast<std::size_t>(base == "Map")](std::get<0>(fe), mem, firstT, exp, resT);
    } else {
        resT = requireIntrinsic(std::get<0>(fe), base + "::" + mem).result;
    }
    return { irAddExpr(std::get<2>(fe), IrExpr { 18U, bOp, bcIntrinsicId(base + "::" + mem), irAppendPool(std::get<2>(fe), args), static_cast<std::uint32_t>(args.size()) }), resT };
}

/// Lower one identifier, module call, or capability operation call.
/// @par Satisfies
/// REQ-WS-001-105
inline std::pair<std::uint32_t, std::string> lowerIrIdent(std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&>& fe, std::tuple<StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, std::vector<std::uint32_t>&, std::uint32_t&>& st, const std::string& id)
{
    std::get<0>(fe).advance();
    if (std::get<0>(fe).take("(")) {
        const Signature& sig { std::get<1>(fe).functions.at(id) };
        std::vector<std::uint32_t> args;
        std::vector<std::uint32_t> caps;
        for (std::size_t i { 0U }; i < sig.params.size(); ++i) {
            if (isCapabilityType(std::get<1>(fe), sig.params[i])) {
                caps.push_back(std::get<2>(st).at(std::get<0>(fe).token));
                std::get<0>(fe).advance();
            } else {
                args.push_back(lowerIrExpr(fe, st).first);
            }
            if ((i + 1U) < sig.params.size()) {
                std::get<0>(fe).need(",");
            }
        }
        std::get<0>(fe).need(")");
        const std::uint32_t cc { static_cast<std::uint32_t>(caps.size()) };
        args.insert(args.end(), caps.begin(), caps.end());
        return { irAddExpr(std::get<2>(fe), IrExpr { 19U, cc, std::get<0>(st).at(id), irAppendPool(std::get<2>(fe), args), static_cast<std::uint32_t>(args.size()) }), sig.result };
    }
    const std::string& recTy { std::get<1>(fe).locals.at(id).type };
    if ((std::get<0>(fe).token != ".") || !isCapabilityType(std::get<1>(fe), recTy)) {
        return { irAddExpr(std::get<2>(fe), IrExpr { 5U, lowerIrIntern(fe, recTy), std::get<2>(st).at(id), 0U, 0U }), recTy };
    }
    std::get<0>(fe).need(".");
    const std::string opName { std::get<0>(fe).token };
    std::get<0>(fe).advance();
    std::get<0>(fe).need("(");
    Signature sig;
    if (!findCapabilityOp(std::get<1>(fe), recTy, opName, sig)) {
        std::get<0>(fe).fail("unknown capability operation " + opName);
    }
    std::vector<std::uint32_t> args;
    for (std::size_t i { 0U }; i < sig.params.size(); ++i) {
        args.push_back(lowerIrExpr(fe, st).first);
        if ((i + 1U) < sig.params.size()) {
            std::get<0>(fe).need(",");
        }
    }
    std::get<0>(fe).need(")");
    std::uint32_t opIdx { 0U };
    while (std::get<1>(fe).capabilities.at(recTy).ops[opIdx].first != opName) {
        opIdx += 1U;
    }
    return { irAddExpr(std::get<2>(fe), IrExpr { 20U, opIdx, std::get<2>(st).at(id), irAppendPool(std::get<2>(fe), args), static_cast<std::uint32_t>(args.size()) }), sig.result };
}

/// Lower one primary expression including prefix operators and field reads.
/// @par Satisfies
/// REQ-WS-001-105
inline std::pair<std::uint32_t, std::string> lowerIrPrimary(std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&>& fe, std::tuple<StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, std::vector<std::uint32_t>&, std::uint32_t&>& st)
{
    static const StringSet kPre { "!", "-" };
    static const StringSet kBools { "true", "false" };
    static std::pair<std::uint32_t, std::string> (*const kSym[2])(std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&>&, std::tuple<StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, std::vector<std::uint32_t>&, std::uint32_t&>&, const std::string&) { &lowerIrIdent, &lowerIrUpper };
    std::vector<std::uint8_t> prefixes;
    while (kPre.contains(std::get<0>(fe).token)) {
        prefixes.push_back(static_cast<std::uint8_t>(6U + static_cast<std::uint32_t>(std::get<0>(fe).token == "!")));
        std::get<0>(fe).advance();
    }
    const std::string tok { std::get<0>(fe).token };
    std::pair<std::uint32_t, std::string> res;
    if (std::get<0>(fe).take("(")) {
        res = lowerIrExpr(fe, st);
        std::get<0>(fe).need(")");
    } else if (std::get<0>(fe).take("[")) {
        res = lowerIrRecordOrEmpty(fe, st, "[");
    } else if (kBools.contains(tok)) {
        std::get<0>(fe).advance();
        res = { irAddExpr(std::get<2>(fe), IrExpr { 3U, lowerIrIntern(fe, "bool"), static_cast<std::uint32_t>(tok == "true"), 0U, 0U }), "bool" };
    } else if (tok.starts_with('"')) {
        const std::u16string rawU { irDecodeTextLiteral(tok) };
        const std::vector<std::uint32_t> units(rawU.begin(), rawU.end());
        std::get<0>(fe).advance();
        res = { irAddExpr(std::get<2>(fe), IrExpr { 4U, lowerIrIntern(fe, "text"), 0U, irAppendPool(std::get<2>(fe), units), static_cast<std::uint32_t>(units.size()) }), "text" };
    } else if (isDigit(tok.front())) {
        std::get<0>(fe).advance();
        res = lowerIrRecordOrEmpty(fe, st, tok);
    } else {
        res = kSym[static_cast<std::size_t>(isUpper(tok.front()))](fe, st, tok);
    }
    while (std::get<0>(fe).take(".")) {
        const std::string fn { std::get<0>(fe).token };
        std::get<0>(fe).advance();
        std::size_t idx { 0U };
        while (std::get<1>(fe).types.at(res.second).fields[idx].first != fn) {
            idx += 1U;
        }
        res = { irAddExpr(std::get<2>(fe), IrExpr { 16U, lowerIrIntern(fe, res.second), static_cast<std::uint32_t>(idx), irAppendPool(std::get<2>(fe), { res.first }), 1U }), std::get<1>(fe).types.at(res.second).fields[idx].second };
    }
    for (std::size_t i { prefixes.size() }; i > 0U; --i) {
        res = { irAddExpr(std::get<2>(fe), IrExpr { prefixes[i - 1U], lowerIrIntern(fe, res.second), 0U, irAppendPool(std::get<2>(fe), { res.first }), 1U }), res.second };
    }
    return res;
}

/// Lower one binary expression iteratively using an explicit operator stack.
/// @par Satisfies
/// REQ-WS-001-105
inline std::pair<std::uint32_t, std::string> lowerIrExpr(std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&>& fe, std::tuple<StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, std::vector<std::uint32_t>&, std::uint32_t&>& st)
{
    Lexer& lex { std::get<0>(fe) };
    ModuleEnv& env { std::get<1>(fe) };
    IrModule& ir { std::get<2>(fe) };
    BcModule& bc { std::get<3>(fe) };
    const auto reduce = [&](std::vector<std::pair<std::uint32_t, std::string>>& vals, const std::string& op) {
        const std::pair<std::uint32_t, std::string> rhs { vals.back() };
        vals.pop_back();
        const std::pair<std::uint32_t, std::string> lhs { vals.back() };
        vals.pop_back();
        requireIrType(ir, lhs.second);
        const std::uint32_t tIdx { bcInternType(bc, lhs.second, static_cast<std::uint8_t>(static_cast<std::uint32_t>(isEquatable(env, lhs.second)) | (static_cast<std::uint32_t>(needsBoundaryClone(env, lhs.second)) << 1U))) };
        if ((op == "&&") || (op == "||")) {
            vals.emplace_back(irAddExpr(ir, IrExpr { static_cast<std::uint8_t>(9U + static_cast<std::uint32_t>(op == "||")), tIdx, 0U, irAppendPool(ir, { lhs.first, rhs.first }), 2U }), "bool");
            return;
        }
        const std::uint8_t bcOp { irBinaryOpCode(op) };
        vals.emplace_back(irAddExpr(ir, IrExpr { 8U, tIdx, bcOp, irAppendPool(ir, { lhs.first, rhs.first }), 2U }), (bcOp >= 16U) ? "bool" : lhs.second);
    };
    std::vector<std::pair<std::uint32_t, std::string>> vals { lowerIrPrimary(fe, st) };
    std::vector<std::pair<std::string, int>> ops;
    for (;;) {
        const int prec { binaryPrecedence(lex.token) };
        if (prec == 0) {
            break;
        }
        const std::string op { lex.token };
        lex.advance();
        while (!ops.empty() && (ops.back().second >= prec)) {
            reduce(vals, ops.back().first);
            ops.pop_back();
        }
        ops.emplace_back(op, prec);
        vals.push_back(lowerIrPrimary(fe, st));
    }
    while (!ops.empty()) {
        reduce(vals, ops.back().first);
        ops.pop_back();
    }
    return vals.back();
}

/// Parse one match arm header and push its frame onto the block stack.
/// @par Satisfies
/// REQ-WS-001-105
inline void lowerIrMatchArm(
    std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&>& fe,
    std::tuple<StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, std::vector<std::uint32_t>&, std::uint32_t&>& st,
    std::vector<std::tuple<std::uint8_t, std::uint32_t, std::uint32_t, std::vector<std::uint32_t>, StringMap<Local>, StringMap<std::uint32_t>, bool, std::vector<std::uint32_t>>>& stk)
{
    Lexer& lex { std::get<0>(fe) };
    ModuleEnv& env { std::get<1>(fe) };
    IrModule& ir { std::get<2>(fe) };
    if (std::get<0>(stk.back()) != 4U) {
        const std::pair<std::uint32_t, std::string> sv { lowerIrExpr(fe, st) };
        std::get<3>(st).push_back(lowerIrIntern(fe, sv.second));
        lex.need("{");
        stk.emplace_back(4U, sv.first, std::get<4>(st) + static_cast<std::uint32_t>(std::get<3>(st).size()) - 1U, std::vector<std::uint32_t> { }, env.locals, std::get<2>(st), true, std::vector<std::uint32_t> { irInternType(ir, sv.second) });
        return;
    }
    const StringMap<Local> oL { env.locals };
    const StringMap<std::uint32_t> oS { std::get<2>(st) };
    std::uint32_t vIdx { 0xFFFFFFFFU };
    std::uint32_t bSl { 0xFFFFFFFFU };
    if (!lex.take("else")) {
        const std::string scrT { ir.types[std::get<7>(stk.back())[0U]] };
        lex.advance();
        lex.need("::");
        const std::string vn { lex.token };
        lex.advance();
        bool hp { false };
        std::string pt;
        if (!lookupVariant(env, scrT, vn, hp, pt)) {
            lex.fail("unknown variant " + vn + " on " + scrT);
        }
        vIdx = static_cast<std::uint32_t>(scrT.starts_with("Option<") ? (vn != "None") : (vn != "Ok"));
        if (!scrT.starts_with("Option<") && !scrT.starts_with("Result<")) {
            vIdx = 0U;
            while (env.types.at(scrT).variants[vIdx].first != vn) {
                vIdx += 1U;
            }
        }
        if (lex.take("(")) {
            const std::string bind { lex.token };
            lex.advance();
            lex.need(")");
            bSl = std::get<4>(st) + static_cast<std::uint32_t>(std::get<3>(st).size());
            std::get<3>(st).push_back(lowerIrIntern(fe, pt));
            env.locals[bind] = Local { pt, false };
            std::get<2>(st)[bind] = bSl;
        }
    }
    lex.need("{");
    stk.emplace_back(5U, vIdx, bSl, std::vector<std::uint32_t> { }, oL, oS, false, std::vector<std::uint32_t> { });
}

/// Finalise one closing brace frame on the iterative block lowering stack.
/// @par Satisfies
/// REQ-WS-001-110
inline std::uint32_t lowerIrCloseBlock(std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&>& fe, std::tuple<StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, std::vector<std::uint32_t>&, std::uint32_t&>& st, std::vector<std::tuple<std::uint8_t, std::uint32_t, std::uint32_t, std::vector<std::uint32_t>, StringMap<Local>, StringMap<std::uint32_t>, bool, std::vector<std::uint32_t>>>& stk)
{
    Lexer& lex { std::get<0>(fe) };
    ModuleEnv& env { std::get<1>(fe) };
    IrModule& ir { std::get<2>(fe) };
    std::tuple<std::uint8_t, std::uint32_t, std::uint32_t, std::vector<std::uint32_t>, StringMap<Local>, StringMap<std::uint32_t>, bool, std::vector<std::uint32_t>>& fr { stk.back() };
    const std::uint8_t fk { std::get<0>(fr) };
    const std::size_t isM { static_cast<std::size_t>(fk == 4U) };
    const std::uint8_t sKind[2] { 5U, 4U };
    const std::uint32_t tagA[2] { 0U, std::get<1>(fr) };
    const std::uint32_t tagB[2] { 0U, std::get<2>(fr) };
    const std::uint32_t blkId { irAddStmt(ir, IrStmt { sKind[isM], tagA[isM], tagB[isM], irAppendPool(ir, std::get<3>(fr)), static_cast<std::uint32_t>(std::get<3>(fr).size()) }) };
    const bool blkDone { std::get<6>(fr) };
    const std::uint32_t exprId { std::get<1>(fr) };
    const std::uint32_t aux { std::get<2>(fr) };
    const std::vector<std::uint32_t> extra { std::get<7>(fr) };
    if (fk != 4U) {
        env.locals = std::get<4>(fr);
        std::get<2>(st) = std::get<5>(fr);
    }
    stk.pop_back();
    if (stk.empty()) {
        return blkId;
    }
    if (fk == 4U) {
        std::get<3>(stk.back()).push_back(blkId);
        std::get<6>(stk.back()) = blkDone;
    } else if ((fk == 1U) && lex.take("else")) {
        lex.need("{");
        stk.emplace_back(2U, exprId, blkId, std::vector<std::uint32_t> { }, env.locals, std::get<2>(st), false, std::vector<std::uint32_t> { static_cast<std::uint32_t>(blkDone) });
    } else if (fk == 1U) {
        std::get<3>(stk.back()).push_back(irAddStmt(ir, IrStmt { 2U, exprId, 0U, irAppendPool(ir, { blkId }), 1U }));
        std::get<6>(stk.back()) = false;
    } else if (fk == 2U) {
        std::get<3>(stk.back()).push_back(irAddStmt(ir, IrStmt { 2U, exprId, extra[0U], irAppendPool(ir, { aux, blkId }), 2U }));
        std::get<6>(stk.back()) = (static_cast<int>(extra[0U] != 0U) * static_cast<int>(blkDone)) != 0;
    } else if (fk == 3U) {
        std::get<3>(stk.back()).push_back(irAddStmt(ir, IrStmt { 3U, exprId, aux, irAppendPool(ir, { extra[0U], extra[1U], extra[2U], extra[3U], blkId }), 5U }));
    } else {
        std::get<3>(stk.back()).insert(std::get<3>(stk.back()).end(), { exprId, aux, blkId, static_cast<std::uint32_t>(blkDone) });
        std::get<6>(stk.back()) = (static_cast<int>(std::get<6>(stk.back())) * static_cast<int>(blkDone)) != 0;
    }
    return 0xFFFFFFFFU;
}

/// Lower one validated function block iteratively into the statement arena.
/// @par Satisfies
/// REQ-WS-001-110
inline std::uint32_t lowerIrBlock(std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&>& fe, std::tuple<StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, std::vector<std::uint32_t>&, std::uint32_t&>& st)
{
    std::vector<std::tuple<std::uint8_t, std::uint32_t, std::uint32_t, std::vector<std::uint32_t>, StringMap<Local>, StringMap<std::uint32_t>, bool, std::vector<std::uint32_t>>> stk;
    std::get<0>(fe).need("{");
    stk.emplace_back(0U, 0U, 0U, std::vector<std::uint32_t> { }, std::get<1>(fe).locals, std::get<2>(st), false, std::vector<std::uint32_t> { });
    while (!stk.empty()) {
        if (std::get<0>(fe).take("}")) {
            const std::uint32_t done { lowerIrCloseBlock(fe, st, stk) };
            if (done != 0xFFFFFFFFU) {
                return done;
            }
        } else if ((std::get<0>(stk.back()) == 4U) || std::get<0>(fe).take("match")) {
            lowerIrMatchArm(fe, st, stk);
        } else if (std::get<0>(fe).take("return")) {
            std::get<3>(stk.back()).push_back(irAddStmt(std::get<2>(fe), IrStmt { 0U, lowerIrExpr(fe, st).first, 0U, 0U, 0U }));
            std::get<0>(fe).need(";");
            std::get<6>(stk.back()) = true;
        } else if (std::get<0>(fe).take("if")) {
            stk.emplace_back(1U, lowerIrExpr(fe, st).first, 0U, std::vector<std::uint32_t> { }, std::get<1>(fe).locals, std::get<2>(st), false, std::vector<std::uint32_t> { });
            std::get<0>(fe).need("{");
        } else if (std::get<0>(fe).take("for")) {
            const std::string id { std::get<0>(fe).token };
            std::get<0>(fe).advance();
            std::get<0>(fe).need("in");
            const std::pair<std::uint32_t, std::string> lv { lowerIrExpr(fe, st) };
            const std::string ety { lv.second.substr(1U, lv.second.size() - 2U) };
            const std::uint32_t b { std::get<4>(st) + static_cast<std::uint32_t>(std::get<3>(st).size()) };
            std::get<3>(st).insert(std::get<3>(st).end(), { lowerIrIntern(fe, lv.second), lowerIrIntern(fe, "int"), lowerIrIntern(fe, "int"), lowerIrIntern(fe, ety) });
            stk.emplace_back(3U, lv.first, lowerIrIntern(fe, lv.second), std::vector<std::uint32_t> { }, std::get<1>(fe).locals, std::get<2>(st), false, std::vector<std::uint32_t> { b, b + 1U, b + 2U, b + 3U });
            std::get<1>(fe).locals[id] = Local { ety, false };
            std::get<2>(st)[id] = b + 3U;
            std::get<0>(fe).need("{");
        } else {
            const bool isDecl { std::get<0>(fe).take("let") || std::get<0>(fe).take("var") };
            const std::string id { std::get<0>(fe).token };
            std::get<0>(fe).advance();
            std::get<0>(fe).need("=");
            const std::pair<std::uint32_t, std::string> ev { lowerIrExpr(fe, st) };
            std::get<0>(fe).need(";");
            if (isDecl) {
                std::get<2>(st)[id] = std::get<4>(st) + static_cast<std::uint32_t>(std::get<3>(st).size());
                std::get<3>(st).push_back(lowerIrIntern(fe, ev.second));
                std::get<1>(fe).locals[id] = Local { ev.second, true };
            }
            std::get<3>(stk.back()).push_back(irAddStmt(std::get<2>(fe), IrStmt { 1U, ev.first, std::get<2>(st).at(id), 0U, 0U }));
        }
    }
    return 0U;
}

/// Lower one function header or capability declaration into module tables.
/// @par Satisfies
/// REQ-WS-001-110
inline void lowerIrDecl(std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&>& fe, std::tuple<StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, std::vector<std::uint32_t>&, std::uint32_t&>& st, const std::string& kw)
{
    if (kw == "fn") {
        std::get<1>(fe).locals.clear();
        std::get<2>(st).clear();
        std::get<3>(st).clear();
        const std::string fnName { std::get<0>(fe).token };
        std::get<0>(fe).advance();
        std::get<0>(fe).need("(");
        std::vector<std::pair<std::uint32_t, std::uint8_t>> params;
        std::vector<std::pair<std::string, std::string>> irParams;
        Signature sig;
        for (std::get<4>(st) = 0U; std::get<0>(fe).token != ")"; std::get<4>(st) += 1U) {
            const std::string pid { std::get<0>(fe).token };
            std::get<0>(fe).advance();
            std::get<0>(fe).need(":");
            const std::string pty { parseParamType(std::get<0>(fe), std::get<1>(fe)) };
            std::get<1>(fe).locals.emplace(pid, Local { pty, false });
            std::get<2>(st).emplace(pid, std::get<4>(st));
            sig.params.push_back(pty);
            irParams.emplace_back(pid, pty);
            const bool isCap { isCapabilityType(std::get<1>(fe), pty) };
            params.emplace_back(isCap ? std::get<1>(st).at(pty) : lowerIrIntern(fe, pty), static_cast<std::uint8_t>(isCap));
            (void)std::get<0>(fe).take(",");
        }
        std::get<0>(fe).need(")");
        std::get<0>(fe).need("->");
        sig.result = parseType(std::get<0>(fe), std::get<1>(fe));
        std::get<0>(st)[fnName] = static_cast<std::uint32_t>(std::get<3>(fe).funcs.size());
        std::get<1>(fe).functions.emplace(fnName, sig);
        std::get<2>(fe).functions.emplace_back(fnName, std::move(irParams), sig.result, 0U, 0U);
        std::get<3>(fe).funcs.emplace_back(fnName, lowerIrIntern(fe, sig.result), 256U, std::move(params), std::vector<std::uint32_t> { }, std::vector<std::uint32_t> { }, std::vector<BcInstr> { });
        return;
    }
    parseCapabilityDecl(std::get<0>(fe), std::get<1>(fe));
    const std::string& nm { std::get<1>(fe).capOrder.back() };
    std::vector<std::tuple<std::string, std::vector<std::uint32_t>, std::uint32_t>> ops;
    std::vector<std::tuple<std::string, std::vector<std::string>, std::string>> irOps;
    for (const std::pair<std::string, Signature>& op : std::get<1>(fe).capabilities.at(nm).ops) {
        std::vector<std::uint32_t> ps;
        for (const std::string& pt : op.second.params) {
            ps.push_back(lowerIrIntern(fe, pt));
        }
        ops.emplace_back(op.first, std::move(ps), lowerIrIntern(fe, op.second.result));
        irOps.emplace_back(op.first, op.second.params, op.second.result);
    }
    std::get<1>(st)[nm] = static_cast<std::uint32_t>(std::get<3>(fe).schema.second.size());
    std::get<2>(fe).capDecls.emplace_back(nm, std::move(irOps));
    std::get<3>(fe).schema.second.emplace_back(nm, std::move(ops));
}

/// Lower one validated Warspite 0.6 source module to canonical bytecode bytes.
/// @par Satisfies
/// REQ-WS-001-110
inline std::string lowerValidatedToBytecode(const std::string& input)
{
    Lexer lex;
    ModuleEnv env;
    IrModule ir;
    BcModule bc;
    lex.source = normaliseSource(input);
    lex.advance();
    StringMap<std::uint32_t> fnMap;
    StringMap<std::uint32_t> capMap;
    StringMap<std::uint32_t> slotMap;
    std::vector<std::uint32_t> locals;
    std::uint32_t paramCount { 0U };
    std::tuple<Lexer&, ModuleEnv&, IrModule&, BcModule&> fe { lex, env, ir, bc };
    std::tuple<StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, StringMap<std::uint32_t>&, std::vector<std::uint32_t>&, std::uint32_t&> st { fnMap, capMap, slotMap, locals, paramCount };
    while (!lex.token.empty()) {
        const std::string kw { lex.token };
        lex.advance();
        if ((kw == "record") || (kw == "union")) {
            (kw == "record") ? parseRecordDecl(lex, env) : parseUnionDecl(lex, env);
            const std::vector<std::pair<std::string, std::string>>& src { (kw == "record") ? env.types.at(env.typeOrder.back()).fields : env.types.at(env.typeOrder.back()).variants };
            std::vector<std::pair<std::string, std::uint32_t>> entries;
            for (const std::pair<std::string, std::string>& e : src) {
                entries.emplace_back(e.first, e.second.empty() ? 0xFFFFFFFFU : lowerIrIntern(fe, e.second));
            }
            ir.typeDecls.emplace_back(static_cast<std::uint8_t>(kw != "record"), env.typeOrder.back(), src);
            bc.schema.first.emplace_back(static_cast<std::uint8_t>(kw != "record"), env.typeOrder.back(), std::move(entries));
            continue;
        }
        lowerIrDecl(fe, st, kw);
        if (kw != "fn") {
            continue;
        }
        const std::uint32_t bodyId { lowerIrBlock(fe, st) };
        std::vector<BcInstr> instrs { BcInstr { 4U, 0U, 0U } };
        std::vector<std::uint32_t> capArgs;
        bcEmitIrStmt(ir, bodyId, bc, capArgs, instrs);
        std::get<3>(ir.functions.back()) = bodyId;
        std::get<4>(ir.functions.back()) = static_cast<std::uint32_t>(locals.size());
        std::get<4>(bc.funcs.back()).swap(locals);
        std::get<5>(bc.funcs.back()).swap(capArgs);
        std::get<6>(bc.funcs.back()).swap(instrs);
        std::uint32_t peak { 0U };
        std::string peakErr;
        if (verifyReachAndRefinement(bc, bc.funcs.size() - 1U, peakErr, &peak) && (peak > 256U)) {
            std::get<2>(bc.funcs.back()) = peak;
        }
    }
    const std::string encoded { encodeBytecodeModule(bc) };
    BcModule check;
    std::string err;
    return (decodeBytecodeModule(encoded, check, err) && verifyBytecodeModule(check, err)) ? encoded : throw std::runtime_error(err);
}

/// Compile Warspite 0.6 source modules into JavaScript or canonical bytecode.
/// @par Satisfies
/// REQ-WS-001-110
class Compiler final {
public:
    /// Translate one `UTF-8` Warspite module into JavaScript text.
    /// @par Satisfies
    /// REQ-WS-001-110
    std::string compile(const std::string& input) const
    {
        Lexer lex;
        lex.source = normaliseSource(input);
        lex.advance();
        if (lex.token.empty()) {
            lex.fail("empty module");
        }
        ModuleEnv env;
        std::string bodyOut;
        std::size_t functionCount { 0U };
        while (!lex.token.empty()) {
            if (lex.take("record")) {
                parseRecordDecl(lex, env);
            } else if (lex.take("union")) {
                parseUnionDecl(lex, env);
            } else if (lex.take("capability")) {
                parseCapabilityDecl(lex, env);
            } else {
                parseFunction(lex, env, bodyOut);
                ++functionCount;
            }
        }
        if (functionCount == 0U) {
            lex.fail("module requires at least one function");
        }
        return runtimePreamble() + emitTypesTable(env) + bodyOut;
    }

    /// Translate one `UTF-8` Warspite module into verified canonical bytecode.
    /// @par Satisfies
    /// REQ-WS-001-110
    std::string compileBytecode(const std::string& input) const
    {
        const std::string js { compile(input) };
        if (js.empty()) {
            throw std::runtime_error("empty compiler output");
        }
        return lowerValidatedToBytecode(input);
    }
};

/// Run one verified runner command (`--run` or `--run-bc`) returning `JSON`.
/// @par Satisfies
/// REQ-WS-001-110
inline std::string runCliMode(const std::string& mode, const std::string& inputArg, const std::string& data)
{
    std::string outJson;
    std::string err;
    const bool isRunBc { mode == "run-bc" };
    const bool isStdin { inputArg == "-" };
    if ((static_cast<int>(isRunBc) * static_cast<int>(isStdin)) != 0) {
#if defined(WARSPITE_EXTERNAL_WSBC)
        if (wsbc::runBatch(data, outJson, err) != 0) {
#else
        if (runVmStdio(data, false, true, outJson, err) != 0) {
#endif
            throw std::runtime_error(err);
        }
        return outJson;
    }
    JsonValue root;
    const std::string batch { isStdin ? data : std::string(std::istreambuf_iterator<char>(std::cin), { }) };
    if (!parseJson(batch, root, err)) {
        throw std::runtime_error(err);
    }
    const JsonValue* callsNode { &root };
    const bool isEnv { (static_cast<int>(isStdin) * static_cast<int>(!isRunBc)) != 0 };
    if (isEnv) {
        const StringMap<JsonValue>& rfs { root.children.second };
        const int bad { static_cast<int>(std::get<0>(root.scalar) != 6) + static_cast<int>(!rfs.contains("source") || (std::get<0>(rfs.at("source").scalar) != 4)) + static_cast<int>(!rfs.contains("calls")) };
        if (bad != 0) {
            throw std::runtime_error("missing source or calls");
        }
        callsNode = &rfs.at("calls");
    }
    const std::string bcBytes { isRunBc ? data : Compiler { }.compileBytecode(isEnv ? std::get<3>(root.children.second.at("source").scalar) : data) };
    BcModule mod;
    if (!decodeBytecodeModule(bcBytes, mod, err) || !verifyBytecodeModule(mod, err) || (runJsonBatch(mod, *callsNode, outJson, err) != 0)) {
        throw std::runtime_error(err);
    }
    return outJson;
}

} // namespace compiler

/// Command line entry point supporting JavaScript, bytecode, and runner modes.
/// @par Satisfies
/// REQ-WS-001-110
int main(int argc, char** argv)
{
    static const compiler::StringMap<std::string> kModes { { "--target=js", "js" }, { "--target=bc", "bc" }, { "--run", "run" }, { "--run-bc", "run-bc" } };
    static const std::set<int> kOkArgc { 2, 3 };
    const bool okArgc { kOkArgc.contains(argc) };
    const std::string inputArg { okArgc ? argv[argc - 1] : "" };
    const compiler::StringMap<std::string>::const_iterator found { kModes.find((argc == 3) ? argv[1] : "--target=js") };
    const int badCli { static_cast<int>(!okArgc) + (static_cast<int>(argc == 2) * static_cast<int>(inputArg.starts_with("--"))) + static_cast<int>(found == kModes.end()) };
    if (badCli != 0) {
        std::cerr << "usage: warspite [--target=js|bc | --run | --run-bc] file.ws | -\n";
        return 2;
    }
    try {
        std::ifstream file;
        if (inputArg != "-") {
            file.open(inputArg, std::ios::binary);
            if (!file) {
                throw std::runtime_error("cannot open input");
            }
        }
        const std::string data(std::istreambuf_iterator<char>(file.is_open() ? file : std::cin), { });
        if (found->second == "js") {
            std::cout << compiler::Compiler { }.compile(data);
        } else if (found->second == "bc") {
            std::cout << compiler::Compiler { }.compileBytecode(data);
        } else {
            std::cout << compiler::runCliMode(found->second, inputArg, data);
        }
        return static_cast<int>(!static_cast<bool>(std::cout));
    } catch (const std::exception& e) {
        std::cerr << inputArg << ":" << e.what() << "\n";
        return 1;
    }
}
