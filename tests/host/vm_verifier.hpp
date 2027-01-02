#pragma once

#include <array>
#include <bit>
#include <cstdint>
#include <map>
#include <span>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

#ifndef main
#define main warspiteStandaloneMain
#include "../../src/compiler/main.cpp"
#endif

namespace host {

using compiler::BcInstr;
using compiler::BcModule;
using compiler::Compiler;
using compiler::decodeBytecodeModule;
using compiler::decodeHostJson;
using compiler::encodeHostJson;
using compiler::encodeOutcomeJson;
using compiler::JsonValue;
using compiler::parseJson;
using compiler::StringMap;
using compiler::verifyBytecodeModule;
using compiler::vmEq;
using compiler::VmInstance;
using compiler::VmOutcome;

static_assert(std::is_const_v<std::remove_reference_t<decltype(std::declval<compiler::VmValue&>().storage())>>);

/// Add one function to a synthetic bytecode module.
/// @par Satisfies
/// REQ-WS-001-119
inline BcModule makeVerifierModule(std::vector<std::pair<std::string, std::uint8_t>> types,
    std::uint32_t result, std::uint32_t maxStack, std::vector<std::uint32_t> locals,
    const std::vector<BcInstr>& instructions)
{
    BcModule mod;
    mod.types = std::move(types);
    mod.funcs.emplace_back("f", result, maxStack,
        std::vector<std::pair<std::uint32_t, std::uint8_t>> { }, std::move(locals),
        std::vector<std::uint32_t> { }, instructions);
    return mod;
}

/// Append one signed 32-bit constant to a synthetic module.
/// @par Satisfies
/// REQ-WS-001-119
inline void addVerifierInt(BcModule& mod, std::int64_t value)
{
    mod.consts.emplace_back(0U, value, 0ULL, std::u16string { });
}

/// Append one finite binary64 constant to a synthetic module.
/// @par Satisfies
/// REQ-WS-001-119
inline void addVerifierF64(BcModule& mod, double value)
{
    mod.consts.emplace_back(2U, 0, std::bit_cast<std::uint64_t>(value), std::u16string { });
}

/// Return true when the verifier rejects a synthetic module.
/// @par Satisfies
/// REQ-WS-001-119
inline bool verifierRejected(const BcModule& mod)
{
    std::string error;
    return !verifyBytecodeModule(mod, error);
}

/// Check that the instruction discards one stack value and preserves the following result.
/// @par Satisfies
/// REQ-WS-001-128
inline bool checkVerifierPop()
{
    BcModule mod { makeVerifierModule({ { "int", 1U } }, 0U, 4U, { },
        { { 4U, 0U, 0U }, { 0U, 0U, 0U }, { 3U, 0U, 0U }, { 0U, 1U, 0U }, { 8U, 0U, 0U } }) };
    addVerifierInt(mod, 5);
    addVerifierInt(mod, 7);
    std::string error;
    if (!verifyBytecodeModule(mod, error)) {
        return false;
    }
    VmInstance vm(mod);
    const VmOutcome outcome { vm.invoke("f", { }) };
    return std::get<0>(outcome.result) && (std::get<1>(std::get<2>(outcome.result).storage()) == 7)
        && (std::get<3>(outcome.result) == 1);
}

/// Check rejection of invalid stack depth, local assignment, and return types.
/// @par Satisfies
/// REQ-WS-001-119
inline bool checkVerifierFlowRejections()
{
    std::vector<BcModule> bad;
    bad.push_back(makeVerifierModule({ { "int", 1U } }, 0U, 0U, { }, { { 8U, 0U, 0U } }));
    bad.push_back(makeVerifierModule({ { "int", 1U } }, 0U, 1U, { 0U },
        { { 1U, 0U, 0U }, { 8U, 0U, 0U } }));
    BcModule shallow { makeVerifierModule({ { "int", 1U } }, 0U, 0U, { },
        { { 0U, 0U, 0U }, { 8U, 0U, 0U } }) };
    addVerifierInt(shallow, 5);
    bad.push_back(std::move(shallow));
    BcModule wrongReturn { makeVerifierModule({ { "int", 1U }, { "bool", 1U } }, 1U, 1U, { },
        { { 0U, 0U, 0U }, { 8U, 0U, 0U } }) };
    addVerifierInt(wrongReturn, 5);
    bad.push_back(std::move(wrongReturn));
    BcModule wrongAdd { makeVerifierModule({ { "int", 1U }, { "bool", 1U } }, 0U, 2U, { },
        { { 0U, 0U, 0U }, { 0U, 1U, 0U }, { 11U, 0U, 0U }, { 8U, 0U, 0U } }) };
    addVerifierInt(wrongAdd, 5);
    wrongAdd.consts.emplace_back(3U, 1, 0ULL, std::u16string { });
    bad.push_back(std::move(wrongAdd));
    for (const BcModule& mod : bad) {
        if (!verifierRejected(mod)) {
            return false;
        }
    }
    return true;
}

/// Check rejection of invalid equality, composite operands, flags, and cycles.
/// @par Satisfies
/// REQ-WS-001-118 REQ-WS-001-119
inline bool checkVerifierCompositeRejections()
{
    std::vector<BcModule> bad;
    BcModule floating { makeVerifierModule({ { "f64", 0U }, { "bool", 1U } }, 1U, 2U, { },
        { { 4U, 0U, 0U }, { 0U, 0U, 0U }, { 0U, 1U, 0U }, { 20U, 0U, 0U }, { 8U, 0U, 0U } }) };
    addVerifierF64(floating, 1.5);
    addVerifierF64(floating, 2.5);
    bad.push_back(std::move(floating));
    BcModule field { makeVerifierModule({ { "int", 1U }, { "R", 1U } }, 0U, 1U, { },
        { { 4U, 0U, 0U }, { 0U, 0U, 0U }, { 27U, 1U, 1U }, { 28U, 1U, 77U }, { 8U, 0U, 0U } }) };
    field.schema.first.emplace_back(0U, "R",
        std::vector<std::pair<std::string, std::uint32_t>> { { "x", 0U } });
    addVerifierInt(field, 5);
    bad.push_back(std::move(field));
    BcModule cyclic { makeVerifierModule({ { "A", 0U }, { "B", 0U }, { "int", 1U } }, 2U, 1U, { },
        { { 4U, 0U, 0U }, { 0U, 0U, 0U }, { 8U, 0U, 0U } }) };
    cyclic.schema.first.emplace_back(0U, "A",
        std::vector<std::pair<std::string, std::uint32_t>> { { "b", 1U } });
    cyclic.schema.first.emplace_back(0U, "B",
        std::vector<std::pair<std::string, std::uint32_t>> { { "a", 0U } });
    addVerifierInt(cyclic, 5);
    bad.push_back(std::move(cyclic));
    BcModule variant { makeVerifierModule({ { "int", 1U }, { "Option<int>", 1U } }, 1U, 1U, { },
        { { 4U, 0U, 0U }, { 0U, 0U, 0U }, { 29U, 1U, 77U }, { 8U, 0U, 0U } }) };
    addVerifierInt(variant, 5);
    bad.push_back(std::move(variant));
    BcModule flags { makeVerifierModule({ { "f64", 1U }, { "bool", 1U } }, 1U, 1U, { },
        { { 0U, 0U, 0U }, { 8U, 0U, 0U } }) };
    flags.consts.emplace_back(3U, 1, 0ULL, std::u16string { });
    bad.push_back(std::move(flags));
    for (const BcModule& mod : bad) {
        if (!verifierRejected(mod)) {
            return false;
        }
    }
    return true;
}

/// Check rejection of invalid scalar operations and control-flow merges.
/// @par Satisfies
/// REQ-WS-001-119
inline bool checkVerifierScalarAdverse()
{
    std::vector<BcModule> bad;
    bad.push_back(makeVerifierModule({ { "int", 1U } }, 0U, 1U, { }, { { 3U, 0U, 0U }, { 8U, 0U, 0U } }));
    bad.push_back(makeVerifierModule({ { "int", 1U } }, 0U, 0U, { }, { { 35U, 0U, 0U } }));
    bad.push_back(makeVerifierModule({ { "int", 1U } }, 0U, 1U, { }, { { 9U, 77U, 0U }, { 8U, 0U, 0U } }));
    BcModule tag { makeVerifierModule({ { "int", 1U } }, 0U, 1U, { }, { { 0U, 0U, 0U }, { 8U, 0U, 0U } }) };
    tag.consts.emplace_back(5U, 0, 0ULL, std::u16string { });
    bad.push_back(std::move(tag));
    BcModule remainder { makeVerifierModule({ { "f64", 0U } }, 0U, 2U, { },
        { { 0U, 0U, 0U }, { 0U, 0U, 0U }, { 15U, 0U, 0U }, { 8U, 0U, 0U } }) };
    addVerifierF64(remainder, 1.5);
    bad.push_back(std::move(remainder));
    BcModule merge { makeVerifierModule({ { "int", 1U }, { "bool", 1U }, { "text", 1U } }, 0U, 1U, { },
        { { 0U, 0U, 0U }, { 6U, 4U, 0U }, { 0U, 1U, 0U }, { 5U, 5U, 0U }, { 0U, 2U, 0U }, { 8U, 0U, 0U } }) };
    merge.consts.emplace_back(3U, 1, 0ULL, std::u16string { });
    merge.consts.emplace_back(0U, 5, 0ULL, std::u16string { });
    merge.consts.emplace_back(4U, 0, 0ULL, std::u16string { u"x" });
    bad.push_back(std::move(merge));
    BcModule assigned { makeVerifierModule({ { "int", 1U }, { "bool", 1U } }, 0U, 1U, { 0U },
        { { 0U, 0U, 0U }, { 6U, 5U, 0U }, { 0U, 1U, 0U }, { 2U, 0U, 0U }, { 5U, 6U, 0U }, { 5U, 6U, 0U }, { 1U, 0U, 0U }, { 8U, 0U, 0U } }) };
    assigned.consts.emplace_back(3U, 1, 0ULL, std::u16string { });
    assigned.consts.emplace_back(0U, 5, 0ULL, std::u16string { });
    bad.push_back(std::move(assigned));
    for (const BcModule& mod : bad) {
        if (!verifierRejected(mod)) {
            return false;
        }
    }
    return true;
}

/// Check rejection of invalid composite types, counts, and refinements.
/// @par Satisfies
/// REQ-WS-001-118 REQ-WS-001-119
inline bool checkVerifierCompositeAdverse()
{
    std::vector<BcModule> bad;
    BcModule nested { makeVerifierModule({ { "A", 1U }, { "B", 1U }, { "[B]", 1U }, { "Option<A>", 1U }, { "int", 1U } },
        4U, 1U, { }, { { 0U, 0U, 0U }, { 8U, 0U, 0U } }) };
    nested.schema.first.emplace_back(0U, "A", std::vector<std::pair<std::string, std::uint32_t>> { { "b", 2U } });
    nested.schema.first.emplace_back(0U, "B", std::vector<std::pair<std::string, std::uint32_t>> { { "a", 3U } });
    addVerifierInt(nested, 5);
    bad.push_back(std::move(nested));
    BcModule key { makeVerifierModule({ { "int", 1U }, { "f64", 0U }, { "Map<f64, int>", 2U } },
        0U, 1U, { }, { { 0U, 0U, 0U }, { 8U, 0U, 0U } }) };
    addVerifierInt(key, 5);
    bad.push_back(std::move(key));
    std::string deep;
    for (std::size_t i { 0U }; i < 129U; ++i) {
        deep += "Option<";
    }
    deep += "int";
    for (std::size_t i { 0U }; i < 129U; ++i) {
        deep += ">";
    }
    BcModule depth { makeVerifierModule({ { "int", 1U }, { deep, 1U } }, 0U, 1U, { }, { { 0U, 0U, 0U }, { 8U, 0U, 0U } }) };
    addVerifierInt(depth, 5);
    bad.push_back(std::move(depth));
    BcModule flags { makeVerifierModule({ { "int", 1U }, { "[int]", 0U } }, 0U, 1U, { }, { { 0U, 0U, 0U }, { 8U, 0U, 0U } }) };
    addVerifierInt(flags, 5);
    bad.push_back(std::move(flags));
    BcModule count { makeVerifierModule({ { "int", 1U }, { "[int]", 1U } }, 1U, 2U, { },
        { { 0U, 0U, 0U }, { 22U, 1U, 2U }, { 8U, 0U, 0U } }) };
    addVerifierInt(count, 5);
    bad.push_back(std::move(count));
    BcModule tag { makeVerifierModule({ { "int", 1U }, { "Option<int>", 1U }, { "bool", 1U } }, 2U, 2U, { 1U },
        { { 0U, 0U, 0U }, { 29U, 1U, 1U }, { 2U, 0U, 0U }, { 30U, 0U, 77U }, { 8U, 0U, 0U } }) };
    addVerifierInt(tag, 5);
    bad.push_back(std::move(tag));
    BcModule unwrap { makeVerifierModule({ { "int", 1U }, { "Option<int>", 1U } }, 0U, 2U, { 1U },
        { { 0U, 0U, 0U }, { 29U, 1U, 1U }, { 2U, 0U, 0U }, { 31U, 0U, 1U }, { 8U, 0U, 0U } }) };
    addVerifierInt(unwrap, 5);
    bad.push_back(std::move(unwrap));
    for (const BcModule& mod : bad) {
        if (!verifierRejected(mod)) {
            return false;
        }
    }
    return true;
}

/// Check rejection of invalid intrinsic and capability call signatures.
/// @par Satisfies
/// REQ-WS-001-118 REQ-WS-001-119
inline bool checkVerifierCallAdverse()
{
    std::vector<BcModule> bad;
    BcModule fixed { makeVerifierModule({ { "f64", 0U } }, 0U, 1U, { }, { { 0U, 0U, 0U }, { 32U, 1U, 1U }, { 8U, 0U, 0U } }) };
    addVerifierF64(fixed, 1.5);
    bad.push_back(std::move(fixed));
    BcModule container { makeVerifierModule({ { "int", 1U } }, 0U, 1U, { }, { { 0U, 0U, 0U }, { 32U, 34U, 0U }, { 8U, 0U, 0U } }) };
    addVerifierInt(container, 5);
    bad.push_back(std::move(container));
    BcModule argument { makeVerifierModule({ { "int", 1U }, { "text", 1U } }, 0U, 1U, { },
        { { 0U, 0U, 0U }, { 32U, 15U, 0U }, { 8U, 0U, 0U } }) };
    addVerifierInt(argument, 5);
    bad.push_back(std::move(argument));
    BcModule receiver { makeVerifierModule({ { "int", 1U } }, 0U, 1U, { }, { { 34U, 0U, 0U }, { 8U, 0U, 0U } }) };
    std::get<3>(receiver.funcs[0]).emplace_back(0U, 0U);
    bad.push_back(std::move(receiver));
    const auto callModule = [](bool callerCap) {
        BcModule mod { makeVerifierModule({ { "int", 1U } }, 0U, 1U, { }, { { 33U, 0U, 0U }, { 8U, 0U, 0U } }) };
        mod.schema.second.emplace_back("C", std::vector<std::tuple<std::string, std::vector<std::uint32_t>, std::uint32_t>> { { "ping", { 0U }, 0U } });
        BcModule callee { makeVerifierModule({ { "int", 1U } }, 0U, 1U, { }, { { 0U, 0U, 0U }, { 34U, 0U, 0U }, { 8U, 0U, 0U } }) };
        std::get<0>(callee.funcs[0]) = "g";
        std::get<3>(callee.funcs[0]).emplace_back(0U, 1U);
        mod.funcs.insert(mod.funcs.begin(), callee.funcs[0]);
        if (callerCap) {
            std::get<3>(mod.funcs[1]).emplace_back(0U, 1U);
        }
        addVerifierInt(mod, 7);
        return mod;
    };
    bad.push_back(callModule(false));
    bad.push_back(callModule(true));
    for (const BcModule& mod : bad) {
        if (!verifierRejected(mod)) {
            return false;
        }
    }
    return true;
}

/// Check deep-copy ownership across invocation and value copies.
/// @par Satisfies
/// REQ-WS-001-107 REQ-WS-001-120 REQ-WS-001-126 REQ-WS-001-127
inline bool checkVmStorage()
{
    const std::string source { "fn id(xs: [bytes]) -> [bytes] { return xs; }\n" };
    const std::string bc { Compiler { }.compileBytecode(source) };
    BcModule mod;
    std::string error;
    if (!decodeBytecodeModule(bc, mod, error) || !verifyBytecodeModule(mod, error)) {
        return false;
    }
    VmInstance vm(mod);
    compiler::HostValue input { compiler::VmStorage { 6, 0, 0.0, { }, { },
        { compiler::makeVmBytes({ 1U, 2U }) } } };
    const VmOutcome outcome { vm.invoke("id", std::span<const compiler::HostValue> { &input, 1U }) };
    if (!std::get<0>(outcome.result)) {
        return false;
    }
    const compiler::VmValue& output { std::get<2>(outcome.result) };
    const std::vector<compiler::VmValue>& inputChildren { std::get<5>(input.storage()) };
    const std::vector<compiler::VmValue>& outputChildren { std::get<5>(output.storage()) };
    if ((inputChildren.size() != 1U) || (outputChildren.size() != 1U)) {
        return false;
    }
    const std::vector<std::uint8_t>& inputBytes { std::get<4>(inputChildren[0U].storage()) };
    const std::vector<std::uint8_t>& outputBytes { std::get<4>(outputChildren[0U].storage()) };
    if ((inputChildren.data() == outputChildren.data()) || (inputBytes.data() == outputBytes.data())) {
        return false;
    }
    const std::vector<std::uint8_t> expected { 1U, 2U };
    const compiler::VmValue copied { output };
    const std::vector<compiler::VmValue>& copiedChildren { std::get<5>(copied.storage()) };
    const std::vector<std::uint8_t>& copiedBytes { std::get<4>(copiedChildren[0U].storage()) };
    if ((copiedChildren.data() == outputChildren.data()) || (copiedBytes.data() == outputBytes.data())) {
        return false;
    }
    input = compiler::makeHostInt(9);
    return (outputChildren.size() == 1U) && (outputBytes == expected)
        && (copiedBytes == expected);
}

/// Build one host boolean for logical lowering checks.
/// @par Satisfies
/// REQ-WS-001-115
inline compiler::HostValue logicalBool(bool value)
{
    return compiler::HostValue { compiler::VmStorage { 3, static_cast<std::int64_t>(value), 0.0, { }, { }, { } } };
}

/// Check both logical operators for every boolean input pair.
/// @par Satisfies
/// REQ-WS-001-106 REQ-WS-001-115
inline bool checkVmLogicalOps(VmInstance& vm)
{
    for (std::uint32_t bits { 0U }; bits < 4U; ++bits) {
        const bool a { (bits & 2U) != 0U };
        const bool b { (bits & 1U) != 0U };
        const std::array<compiler::HostValue, 2> args { logicalBool(a), logicalBool(b) };
        const VmOutcome out { vm.invoke("ops", args) };
        if (!std::get<0>(out.result) || (std::get<3>(out.result) != 3)) {
            return false;
        }
        const std::vector<compiler::VmValue>& values { std::get<5>(std::get<2>(out.result).storage()) };
        if ((values.size() != 2U)
            || (std::get<1>(values[0U].storage()) != static_cast<std::int64_t>(a && b))
            || (std::get<1>(values[1U].storage()) != static_cast<std::int64_t>(a || b))) {
            return false;
        }
    }
    return true;
}

/// Check short-circuit values, skipped charges, and required right traps.
/// @par Satisfies
/// REQ-WS-001-106 REQ-WS-001-108 REQ-WS-001-115
inline bool checkVmLogicalShortcuts(VmInstance& vm)
{
    std::vector<compiler::HostValue> values(65535U, compiler::makeHostInt(0));
    const compiler::HostValue pad { compiler::VmStorage { 6, 0, 0.0, { }, { }, std::move(values) } };
    std::array<compiler::HostValue, 3> args { pad, logicalBool(false), compiler::makeVmText(u"x") };
    const VmOutcome andSkip { vm.invoke("and_skip", args) };
    const VmOutcome orTrap { vm.invoke("or_skip", args) };
    args[1U] = logicalBool(true);
    const VmOutcome orSkip { vm.invoke("or_skip", args) };
    const VmOutcome andTrap { vm.invoke("and_skip", args) };
    const auto ok = [](const VmOutcome& out, bool value) {
        return std::get<0>(out.result) && (std::get<3>(out.result) == 65536)
            && (std::get<1>(std::get<2>(out.result).storage()) == static_cast<std::int64_t>(value));
    };
    const auto trap = [](const VmOutcome& out) {
        return !std::get<0>(out.result) && (std::get<1>(out.result) == "budget_exhausted")
            && (std::get<3>(out.result) == 65536);
    };
    return (ok(andSkip, false)) && (ok(orSkip, true)) && (trap(orTrap)) && (trap(andTrap));
}

/// Check logical bytecode lowering and exact short-circuit accounting.
/// @par Satisfies
/// REQ-WS-001-106 REQ-WS-001-115
inline bool checkVmLogicalLowering()
{
    const std::string source { "fn ops(a: bool, b: bool) -> [bool] { return [a && b, a || b]; }\n"
                               "fn and_skip(pad: [int], flag: bool, s: text) -> bool { return flag && Text::contains(s, \"x\"); }\n"
                               "fn or_skip(pad: [int], flag: bool, s: text) -> bool { return flag || Text::contains(s, \"x\"); }\n" };
    const std::string bc { Compiler { }.compileBytecode(source) };
    BcModule mod;
    std::string error;
    if (!decodeBytecodeModule(bc, mod, error) || !verifyBytecodeModule(mod, error)) {
        return false;
    }
    VmInstance vm(mod);
    return checkVmLogicalOps(vm) && checkVmLogicalShortcuts(vm);
}

/// Check valid >256 operand stack lowering and arity-before-reset ordering.
/// @par Satisfies
/// REQ-WS-001-106 REQ-WS-001-115
inline bool checkAuditStackAndArity()
{
    std::string wide { "fn wide() -> [int] { return [" };
    for (std::size_t i { 0U }; i < 257U; ++i) {
        wide += (i == 0U) ? "1" : ", 1";
    }
    wide += "]; }";
    BcModule wMod;
    std::string err;
    const std::string wBc { Compiler { }.compileBytecode(wide) };
    if (!decodeBytecodeModule(wBc, wMod, err) || !verifyBytecodeModule(wMod, err)) {
        return false;
    }
    VmInstance wVm(wMod);
    const VmOutcome wOut { wVm.invoke("wide", { }) };
    const VmOutcome arity { wVm.invoke("wide", std::vector<compiler::HostValue> { compiler::makeHostInt(1) }) };
    return std::get<0>(wOut.result) && (std::get<5>(std::get<2>(wOut.result).storage()).size() == 257U)
        && !std::get<0>(arity.result) && (std::get<1>(arity.result) == "argument_count") && (std::get<3>(arity.result) == 0);
}

/// Check non-sum tag rejection, jump-join refinement, unused operands, and CALL_FN offset bounds.
/// @par Satisfies
/// REQ-WS-001-117 REQ-WS-001-118 REQ-WS-001-119
inline bool checkVerifierSumAndJoinAdverse()
{
    std::string err;
    const auto rejTag = [&err](const std::string& src, const std::vector<BcInstr>& ops) {
        BcModule m;
        if (!decodeBytecodeModule(Compiler { }.compileBytecode(src), m, err)) {
            return false;
        }
        std::get<6>(m.funcs[0U]) = ops;
        return !verifyBytecodeModule(m, err);
    };
    const bool badSum { (rejTag("fn f(xs: [int]) -> bool { return true; }", { { 30U, 0U, 0U }, { 8U, 0U, 0U } }))
        && (rejTag("fn f(m: Map<int, int>) -> bool { return true; }", { { 30U, 0U, 0U }, { 8U, 0U, 0U } }))
        && (rejTag("record R { a: int }\nfn f(r: R) -> bool { return true; }", { { 30U, 0U, 0U }, { 8U, 0U, 0U } })) };
    const bool badJoin { rejTag("fn f(o: Option<int>, b: bool) -> int { return 0; }",
        { { 1U, 1U, 0U }, { 1U, 1U, 0U }, { 7U, 5U, 0U }, { 3U, 0U, 0U }, { 30U, 0U, 1U },
            { 7U, 8U, 0U }, { 0U, 0U, 0U }, { 8U, 0U, 0U }, { 31U, 0U, 1U }, { 8U, 0U, 0U } }) };
    std::string raw { Compiler { }.compileBytecode("fn f() -> int { return 1; }") };
    if (raw.size() < 26U) {
        return false;
    }
    raw[raw.size() - 26U] = '\x01';
    BcModule badDec;
    const bool badOp { !decodeBytecodeModule(raw, badDec, err) };
    BcModule offMod;
    if (!decodeBytecodeModule(Compiler { }.compileBytecode("fn g() -> int { return 1; }\nfn h() -> int { return g(); }\n"), offMod, err)) {
        return false;
    }
    std::get<6>(offMod.funcs[1U])[1U].b = 99U;
    return badSum && badJoin && badOp && !verifyBytecodeModule(offMod, err);
}

/// Check non-finite f64 inputs and JSON float token validation.
/// @par Satisfies
/// REQ-WS-001-126 REQ-WS-001-130
inline bool checkNonFiniteFloatAdverse()
{
    BcModule fMod;
    std::string err;
    if (!decodeBytecodeModule(Compiler { }.compileBytecode("fn idf(x: f64) -> f64 { return x; }"), fMod, err) || !verifyBytecodeModule(fMod, err)) {
        return false;
    }
    VmInstance fVm(fMod);
    const VmOutcome nanOut { fVm.invoke("idf", std::array<compiler::HostValue, 1> { compiler::HostValue { compiler::VmStorage { 2, 0, std::numeric_limits<double>::quiet_NaN(), { }, { }, { } } } }) };
    const VmOutcome infOut { fVm.invoke("idf", std::array<compiler::HostValue, 1> { compiler::HostValue { compiler::VmStorage { 2, 0, std::numeric_limits<double>::infinity(), { }, { }, { } } } }) };
    const std::string fRes { compiler::runCliMode("run", "-", "{\"source\":\"fn idf(x: f64) -> f64 { return x; }\",\"calls\":[{\"fn\":\"idf\",\"args\":[{\"t\":\"f64\",\"v\":1e400}]},{\"fn\":\"idf\",\"args\":[{\"t\":\"f64\",\"v\":\"1e400\"}]},{\"fn\":\"idf\",\"args\":[{\"t\":\"f64\",\"v\":\"nan\"}]},{\"fn\":\"idf\",\"args\":[{\"t\":\"f64\",\"v\":\"0x10\"}]},{\"fn\":\"idf\",\"args\":[{\"t\":\"f64\",\"v\":\" 1.0\"}]}]}") };
    const bool nanOk { (!std::get<0>(nanOut.result)) && (std::get<1>(nanOut.result) == "range_error") };
    const bool infOk { (!std::get<0>(infOut.result)) && (std::get<1>(infOut.result) == "range_error") };
    return nanOk && infOk && fRes.contains("\"category\":\"range_error\"") && fRes.contains("\"category\":\"invalid_data\"") && !fRes.contains("\"status\":\"ok\"");
}

/// Check protocol errors and large [bytes] output cloning.
/// @par Satisfies
/// REQ-WS-001-110 REQ-WS-001-127 REQ-WS-001-130 REQ-WS-001-131
inline bool checkBoundaryAndProtocolAdverse()
{
    const auto throwsRun = [](const std::string& req) {
        try {
            const std::string res { compiler::runCliMode("run", "-", req) };
            return res.empty();
        } catch (const std::exception&) {
            return true;
        }
    };
    const std::string capSrc { compiler::formatJsonStr("capability Source { fn get() -> int; }\nfn go(s: Source) -> int { return s.get(); }\n") };
    const std::string recSrc { compiler::formatJsonStr("record Pair { a: int, b: int }\nfn gp(p: Pair) -> int { return p.a; }\n") };
    const int okCnt { static_cast<int>(throwsRun("{\"source\":123,\"calls\":[]}"))
        + static_cast<int>(throwsRun("{\"source\":" + capSrc + ",\"calls\":[{\"fn\":\"go\",\"args\":[{\"t\":\"cap\",\"id\":\"s\",\"ops\":{\"get\":[{\"bad\":1}]}}]}]}"))
        + static_cast<int>(throwsRun("{\"source\":" + capSrc + ",\"calls\":[{\"fn\":\"go\",\"args\":[{\"t\":\"cap\",\"id\":\"s\",\"ops\":{\"get\":[{\"ok\":{\"t\":\"bytes\",\"hex\":\"zz\"}}]}}]}]}"))
        + static_cast<int>(throwsRun("{\"source\":" + recSrc + ",\"calls\":[{\"fn\":\"gp\",\"args\":[{\"t\":\"record\",\"fields\":[[1,{\"t\":\"int\",\"v\":1}]]}]}]}")) };
    const bool protoOk { okCnt == 4 };
    const std::string recBad { compiler::runCliMode("run", "-", "{\"source\":" + recSrc + ",\"calls\":[{\"fn\":\"gp\",\"args\":[{\"t\":\"record\",\"fields\":123}]}]}") };
    BcModule cloneMod;
    std::string err;
    const bool decOk { decodeBytecodeModule(Compiler { }.compileBytecode("fn many() -> [bytes] { var xs = List<bytes>::empty(); for i in [1,2,3,4,5,6,7,8] { xs = List::push(xs, Bytes::empty()); } return xs; }"), cloneMod, err) };
    if ((!decOk) || (!verifyBytecodeModule(cloneMod, err))) {
        return false;
    }
    VmInstance cloneVm(cloneMod);
    const VmOutcome cloneOut { cloneVm.invoke("many", { }) };
    const bool outOk { (std::get<0>(cloneOut.result)) && (std::get<5>(std::get<2>(cloneOut.result).storage()).size() == 8U) };
    return (checkNonFiniteFloatAdverse()) && protoOk && (recBad.contains("\"category\":\"invalid_data\"")) && outOk;
}

/// Check host regressions for maxStack > 256, capability returns, and entry order.
/// @par Satisfies
/// REQ-WS-001-106 REQ-WS-001-109 REQ-WS-001-115 REQ-WS-001-126 REQ-WS-001-131
inline bool checkAuditRegressions()
{
    if (!checkAuditStackAndArity() || !checkVerifierSumAndJoinAdverse() || !checkBoundaryAndProtocolAdverse()) {
        return false;
    }
    const std::string capSrc { "record Pair { a: int, b: int }\ncapability Source { fn get() -> Pair; fn num() -> f64; }\nfn gp(s: Source) -> Pair { return s.get(); }\nfn gn(s: Source) -> f64 { return s.num(); }\n" };
    const std::string capReq { "{\"source\":" + compiler::formatJsonStr(capSrc)
        + ",\"calls\":[{\"fn\":\"gp\",\"args\":[{\"t\":\"cap\",\"id\":\"s\",\"ops\":{\"get\":[{\"ok\":{\"t\":\"record\",\"fields\":[[\"a\",{\"t\":\"int\",\"v\":4}],[\"b\",{\"t\":\"int\",\"v\":5}]]}}],\"num\":[]}}]}"
          ",{\"fn\":\"gn\",\"args\":[{\"t\":\"cap\",\"id\":\"s\",\"ops\":{\"get\":[],\"num\":[{\"ok\":{\"t\":\"f64\",\"v\":\"NaN\"}}]}}]}]}" };
    const std::string capOut { compiler::runCliMode("run", "-", capReq) };
    const std::string ordSrc { "fn both(xs: [int], y: int) -> int { return y; }\nfn chk(xs: [int]) -> int { return List::len(xs); }\nfn bt(s: text) -> int { return Text::len(s); }\nfn bb(x: bytes) -> int { return Bytes::len(x); }\n" };
    const std::string ordReq { "{\"source\":" + compiler::formatJsonStr(ordSrc)
        + ",\"calls\":[{\"fn\":\"both\",\"args\":[{\"t\":\"bool\",\"v\":true},{\"t\":\"int\",\"v\":1.5}]}"
          ",{\"fn\":\"chk\",\"args\":[{\"t\":\"list\",\"v\":[{\"t\":\"int\",\"v\":1},{\"t\":\"int\",\"v\":2},{\"t\":\"int\",\"v\":1.5}]}]}"
          ",{\"fn\":\"both\",\"args\":[{\"t\":\"list\",\"v\":{}},{\"t\":\"int\"}]}"
          ",{\"fn\":\"bt\",\"args\":[{\"t\":\"text\",\"v\":5}]}"
          ",{\"fn\":\"bb\",\"args\":[{\"t\":\"bytes\",\"hex\":5}]}]}" };
    const std::string ordOut { compiler::runCliMode("run", "-", ordReq) };
    return capOut.contains("\"status\":\"ok\"") && capOut.contains("\"category\":\"range_error\"") && !capOut.contains("\"capability_trap\"")
        && ordOut.contains("\"category\":\"invalid_data\"") && ordOut.contains("\"category\":\"range_error\"") && ordOut.contains("\"budget_used\":3");
}

/// Check valid module preservation and every adverse verifier case.
/// @par Satisfies
/// REQ-WS-001-118 REQ-WS-001-119 REQ-WS-001-128
inline bool checkAdverseVerifier()
{
    const std::string source { "record R { x: int }\nfn f(a: int, b: int) -> int { let r = R { x: a }; return r.x + b; }\n" };
    const std::string bytes { Compiler { }.compileBytecode(source) };
    BcModule mod;
    std::string error;
    const bool valid { decodeBytecodeModule(bytes, mod, error) && verifyBytecodeModule(mod, error) };
    return valid && checkVerifierPop() && checkVerifierFlowRejections()
        && checkVerifierCompositeRejections() && checkVerifierScalarAdverse()
        && checkVerifierCompositeAdverse() && checkVerifierCallAdverse()
        && checkAuditRegressions();
}

/// Build one nested Outer record host value with the given integer fields.
/// @par Satisfies
/// REQ-WS-001-130
inline compiler::HostValue verifierOuter(std::int64_t a, std::int64_t x, std::int64_t y)
{
    const compiler::HostValue inner { compiler::VmStorage { 7, 0, 0.0, { }, { },
        { compiler::makeHostInt(static_cast<std::int32_t>(x)), compiler::makeHostInt(static_cast<std::int32_t>(y)) } } };
    return compiler::HostValue { compiler::VmStorage { 7, 0, 0.0, { }, { },
        { compiler::makeHostInt(static_cast<std::int32_t>(a)), inner } } };
}

/// Check one encoded record carries declared field names at every nesting level.
/// @par Satisfies
/// REQ-WS-001-130
inline bool verifierDeclaredNames(const std::string& encoded)
{
    return encoded.contains("[\"a\",") && encoded.contains("[\"b\",") && encoded.contains("[\"x\",")
        && encoded.contains("[\"y\",") && !encoded.contains("\"f0\"") && !encoded.contains("\"f1\"");
}

/// Decode one encoded `JSON` value under its declared type and compare every field.
/// @par Satisfies
/// REQ-WS-001-130
inline bool verifierRoundTrip(const BcModule& mod, const std::string& typeName, const compiler::HostValue& value, const JsonValue& jv)
{
    compiler::HostValue decoded;
    std::string err;
    std::int64_t budget { 65536 };
    return decodeHostJson(jv, mod, typeName, decoded, err) && vmEq(budget, value, decoded);
}

/// Check the encoder rejects a record value under an undeclared type name.
/// @par Satisfies
/// REQ-WS-001-130
inline bool verifierRejectsUntypedRecord(const BcModule& mod)
{
    bool threw { false };
    std::string encoded;
    try {
        encoded = encodeHostJson(mod, "int", verifierOuter(1, 2, 3));
    } catch (const std::runtime_error&) {
        threw = true;
    }
    return threw && encoded.empty();
}

/// Check capability transcript composites encode declared record names and round-trip.
/// @par Satisfies
/// REQ-WS-001-130 REQ-WS-001-131
inline bool checkVmTranscriptRecordCodec(const BcModule& mod, VmInstance& vm)
{
    compiler::HostCap cap;
    cap.meta = { "cs", true, { { "send", true, true } } };
    cap.cb = [](const std::string&, const std::vector<compiler::HostValue>&) -> compiler::HostValue {
        return verifierOuter(9, 10, 11);
    };
    const std::array<compiler::HostValue, 2> callArgs { compiler::HostValue { compiler::VmStorage { 10, 0, 0.0, u"cs", { }, { } } }, compiler::makeHostInt(5) };
    const StringMap<compiler::HostCap> capMap { { "cs", cap } };
    const VmOutcome relayed { vm.invoke("relay", callArgs, capMap) };
    if (!std::get<0>(relayed.result) || (relayed.transcript.size() != 1U)) {
        return false;
    }
    std::size_t fnIdx { 0U };
    while ((fnIdx < mod.funcs.size()) && (std::get<0>(mod.funcs[fnIdx]) != "relay")) {
        fnIdx += 1U;
    }
    const std::vector<compiler::HostValue> args { callArgs.begin(), callArgs.end() };
    const std::string outcomeJson { encodeOutcomeJson(mod, fnIdx, args, relayed) };
    JsonValue root;
    std::string error;
    if (!parseJson(outcomeJson, root, error)) {
        return false;
    }
    const JsonValue& entry { root.children.second.at("transcript").children.first[0U] };
    const std::tuple<std::string, std::string, std::vector<compiler::HostValue>, std::string, compiler::HostValue>& tr { relayed.transcript[0U] };
    return verifierDeclaredNames(outcomeJson)
        && verifierRoundTrip(mod, "Outer", std::get<2>(tr)[0U], entry.children.second.at("args").children.first[0U])
        && verifierRoundTrip(mod, "Outer", std::get<4>(tr), entry.children.second.at("value"))
        && verifierRoundTrip(mod, "Outer", std::get<2>(relayed.result), root.children.second.at("value"));
}

/// Check outcome encoding tolerates one transcript entry with an unresolvable capability target.
/// @par Satisfies
/// REQ-WS-001-131
inline bool checkVmTranscriptFallbackCodec(const BcModule& mod)
{
    const compiler::HostValue scalar { compiler::makeHostInt(7) };
    const VmOutcome fake { { false, "invalid_data", compiler::HostValue { }, 0 },
        { { "ghost", "missing", { scalar }, "ok", scalar } } };
    std::size_t fnIdx { 0U };
    while ((fnIdx < mod.funcs.size()) && (std::get<0>(mod.funcs[fnIdx]) != "nested")) {
        fnIdx += 1U;
    }
    const std::string outcomeJson { encodeOutcomeJson(mod, fnIdx, { }, fake) };
    JsonValue root;
    std::string error;
    if (!parseJson(outcomeJson, root, error)) {
        return false;
    }
    const JsonValue& entry { root.children.second.at("transcript").children.first[0U] };
    return verifierRoundTrip(mod, "int", scalar, entry.children.second.at("args").children.first[0U])
        && verifierRoundTrip(mod, "int", scalar, entry.children.second.at("value"));
}

/// Check canonical outcome `JSON` emits declared record field names and round-trips losslessly.
/// @par Satisfies
/// REQ-WS-001-130 REQ-WS-001-131
inline bool checkVmOutcomeRecordCodec()
{
    const std::string source { "record Inner { x: int, y: int }\n"
                               "record Outer { a: int, b: Inner }\n"
                               "capability Sink { fn send(o: Outer) -> Outer; }\n"
                               "fn nested(v: int) -> Outer { return Outer { a: v, b: Inner { x: v + 1, y: v + 2 } }; }\n"
                               "fn relay(s: Sink, v: int) -> Outer { return s.send(Outer { a: v, b: Inner { x: v + 1, y: v + 2 } }); }\n" };
    BcModule mod;
    std::string error;
    if (!decodeBytecodeModule(Compiler { }.compileBytecode(source), mod, error) || !verifyBytecodeModule(mod, error)) {
        return false;
    }
    VmInstance vm(mod);
    const std::array<compiler::HostValue, 1> nestArgs { compiler::makeHostInt(5) };
    const VmOutcome nested { vm.invoke("nested", nestArgs) };
    if (!std::get<0>(nested.result)) {
        return false;
    }
    const std::string encoded { encodeHostJson(mod, "Outer", std::get<2>(nested.result)) };
    JsonValue jv;
    return verifierDeclaredNames(encoded) && verifierRejectsUntypedRecord(mod) && parseJson(encoded, jv, error)
        && verifierRoundTrip(mod, "Outer", std::get<2>(nested.result), jv)
        && checkVmTranscriptRecordCodec(mod, vm)
        && checkVmTranscriptFallbackCodec(mod);
}

/// Check logarithmic map probes and independent mutation storage.
/// @par Satisfies
/// REQ-WS-001-101 REQ-WS-001-125
inline bool checkVmMapComplexity()
{
    std::vector<compiler::VmValue> children;
    children.reserve(2048U);
    for (std::size_t i { 0U }; i < 1024U; ++i) {
        children.emplace_back(compiler::VmStorage { 0, static_cast<std::int64_t>(i), 0.0, { }, { }, { } });
        children.emplace_back(compiler::VmStorage { 0, static_cast<std::int64_t>(i * 2U), 0.0, { }, { }, { } });
    }
    const compiler::VmValue map { compiler::VmStorage { 9, 0, 0.0, { }, { }, std::move(children) } };
    const compiler::VmValue key { compiler::makeHostInt(1023) };
    std::int64_t budget { 65536 };
    bool found { false };
    const std::size_t pos { compiler::vmMapFind(budget, map, key, found) };
    const std::int64_t probes { 65536 - budget };
    if (!found || (pos != 1023U) || (probes <= 0) || (probes > 11)) {
        return false;
    }
    const std::vector<compiler::VmValue> args { map, key, compiler::makeHostInt(9) };
    const compiler::VmValue updated { compiler::vmMapOp(budget, 44U, args) };
    return (std::get<5>(updated.storage()).data() != std::get<5>(map.storage()).data())
        && (std::get<1>(std::get<5>(updated.storage())[2047U].storage()) == 9);
}

/// Build one deeply nested list iteratively for the traversal regression.
/// @par Satisfies
/// REQ-WS-001-125
inline compiler::VmValue nestedList(std::size_t depth)
{
    compiler::VmValue current { };
    for (std::size_t i { 0U }; i < depth; ++i) {
        std::vector<compiler::VmValue> children;
        children.push_back(std::move(current));
        current = compiler::VmValue { compiler::VmStorage { 6, 0, 0.0, { }, { }, std::move(children) } };
    }
    return current;
}

/// Check iterative equality on two independently built deep list values.
/// @par Satisfies
/// REQ-WS-001-125
inline bool checkVmDeepEquality()
{
    constexpr std::size_t kDepth { 2000U };
    const compiler::VmValue left { nestedList(kDepth) };
    const compiler::VmValue right { nestedList(kDepth) };
    std::int64_t budget { 65536 };
    const bool equal { compiler::vmEq(budget, left, right) };
    return equal && (65536 - budget == static_cast<std::int64_t>(kDepth));
}

/// Check adverse call envelopes and batch shapes.
/// @par Satisfies
/// REQ-WS-001-131
inline bool checkJsonRunnerAdverse(const std::string& hex, std::string& out, std::string& err)
{
    return (compiler::runVmStdio("{}", false, true, out, err) == 1)
        && (compiler::runVmStdio("{\"bc_hex\":\"" + hex + "\",\"calls\":{}}", false, true, out, err) == 1)
        && (compiler::runVmStdio("{\"bc_hex\":\"" + hex + "\",\"calls\":[null]}", false, true, out, err) == 1);
}

/// Check request number, Unicode, control, and binary64 boundary cases.
/// @par Satisfies
/// REQ-WS-001-129 REQ-WS-001-130
inline bool checkVmJsonBoundaries()
{
    JsonValue jv;
    std::string err;
    for (const char* bad : { "1e", "1.2.3", "+", "-", ".5", "5.", "01", "[1-2]" }) {
        if (parseJson(bad, jv, err)) {
            return false;
        }
    }
    if (!parseJson("\"\\uD83D\\uDE00\"", jv, err)
        || (std::get<3>(jv.scalar) != std::string("\xF0\x9F\x98\x80", 4U))) {
        return false;
    }
    if (compiler::formatJsonStr(std::string("a\b\f\x01", 4U)) != "\"a\\b\\f\\u0001\"") {
        return false;
    }
    const BcModule mod;
    for (const double expected : { 1e-7, 3.141592653589793, 5e-324, -0.0 }) {
        const compiler::HostValue value { compiler::VmStorage { 2, 0, expected, { }, { }, { } } };
        if (!parseJson(encodeHostJson(mod, "f64", value), jv, err)) {
            return false;
        }
        const double actual { std::get<2>(jv.children.second.at("v").scalar) };
        const double canonical { (std::fpclassify(expected) == FP_ZERO) ? 0.0 : expected };
        if (std::bit_cast<std::uint64_t>(actual) != std::bit_cast<std::uint64_t>(canonical)) {
            return false;
        }
    }
    return true;
}

} // namespace host
