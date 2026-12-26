#include "lexer.hpp"
#include "parser.hpp"
#include "runtime.hpp"
#include "types.hpp"

#include <cstddef>
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
#include <string>
#include <utility>

namespace compiler {

/// Emit the module-level type descriptor table for user records and unions.
/// @par Satisfies
/// REQ-WS-001-093
inline std::string emitTypesTable(const ModuleEnv& env)
{
    std::string out = "const $Types = {";
    if (!env.typeOrder.empty()) {
        out += "\n";
        for (std::size_t i = 0; i < env.typeOrder.size(); ++i) {
            const std::string& name = env.typeOrder[i];
            const TypeDecl& decl = env.types.at(name);
            if (decl.isRecord) {
                appendRecordSpec(out, name, decl.fields, decl.boundaryClone);
            } else {
                appendUnionSpec(out, name, decl.variants, decl.boundaryClone);
            }
            out += (i + 1 < env.typeOrder.size()) ? ",\n" : "\n";
        }
    }
    out += "};\n";
    return out;
}

/// Emit the disjoint module-level capability operation table.
/// @par Satisfies
/// REQ-WS-001-093
inline std::string emitCapsTable(const ModuleEnv& env)
{
    std::string out = "const $Caps = {";
    if (!env.capOrder.empty()) {
        out += "\n";
        for (std::size_t i = 0; i < env.capOrder.size(); ++i) {
            const std::string& name = env.capOrder[i];
            appendCapabilitySpec(out, name, env.capabilities.at(name).ops);
            out += (i + 1 < env.capOrder.size()) ? ",\n" : "\n";
        }
    }
    out += "};\n";
    return out;
}

/// Emit one exported wrapper with non-reentrancy and arity guards.
/// @par Satisfies
/// REQ-WS-001-093
inline void emitFunctionWrapper(
    std::string& bodyOut,
    const ModuleEnv& env,
    const std::string& args,
    const std::string& checks)
{
    bodyOut += "export { $$" + env.currentFunction + " as " + env.currentFunction + " };\n";
    bodyOut += "function $$" + env.currentFunction + "(" + args + ") {\n";
    bodyOut += "  if ($Active) {\n    $Reentered = true;\n    throw new "
               "TypeError(\"reentrant call\");\n  }\n";
    bodyOut += "  $Active = true;\n  try {\n";
    bodyOut += "    if (arguments.length !== " + std::to_string(env.locals.size()) + ") throw new TypeError(\"argument count\");\n";
    bodyOut += "    const b = {left: 65536};\n";
    const std::string call = "$" + env.currentFunction + "(" + checks + ")";
    if (needsBoundaryClone(env, env.resultType)) {
        bodyOut += "    return $Out(b, " + call + ", \"" + env.resultType + "\");\n";
    } else {
        bodyOut += "    return " + call + ";\n";
    }
    bodyOut += "  } finally {\n    $Active = false;\n    $Reentered = false;\n  }\n}\n";
}

/// Parse one function declaration and emit its exported wrapper and checked
/// body.
/// @par Satisfies
/// REQ-WS-001-093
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
    std::string checks = "b";
    std::string params = "b";
    if (lex.token != ")") {
        do {
            const std::string id = readValueName(lex, env, true);
            lex.need(":");
            const std::string paramType = parseParamType(lex, env);
            env.locals.emplace(id, Local { paramType, false });
            sig.params.push_back(paramType);
            if (!args.empty()) {
                args += ", ";
            }
            args += "_" + id;
            params += ", _" + id;
            const std::string helper = isCapabilityType(env, paramType) ? "$CheckCap(b, _" : "$Check(b, _";
            checks += ", " + helper + id + ", \"" + paramType + "\")";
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

/// Compile Warspite 0.5 source modules into standalone ECMAScript modules.
/// @par Satisfies
/// REQ-WS-001-017
class Compiler final {
public:
    /// Translate one UTF-8 Warspite module into JavaScript text.
    /// @par Satisfies
    /// REQ-WS-001-017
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
        std::size_t functionCount = 0;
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
        if (functionCount == 0) {
            lex.fail("module requires at least one function");
        }
        return runtimePreamble() + emitTypesTable(env) + emitCapsTable(env) + bodyOut;
    }
};

} // namespace compiler

/// Command line entry point reading one source file or standard input.
/// @par Satisfies
/// REQ-WS-001-017
int main(int argc, char** argv)
{
    if (argc != 2) {
        std::cerr << "usage: warspite file.ws | -\n";
        return 2;
    }
    try {
        std::ifstream file;
        if (std::string(argv[1]) != "-") {
            file.open(argv[1], std::ios::binary);
            if (!file) {
                throw std::runtime_error("cannot open input");
            }
        }
        std::istream& in = file.is_open() ? file : std::cin;
        const std::string source(std::istreambuf_iterator<char>(in), { });
        std::cout << compiler::Compiler { }.compile(source);
        return std::cout ? 0 : 1;
    } catch (const std::exception& e) {
        std::cerr << argv[1] << ":" << e.what() << "\n";
        return 1;
    }
}
