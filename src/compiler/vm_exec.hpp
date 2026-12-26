#pragma once

#include "bc_verify.hpp"
#include "vm_ops.hpp"

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <functional>
#include <map>
#include <set>
#include <span>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace compiler {

/// Host value alias sharing immutable layout with virtual machine values.
/// @par Satisfies
/// REQ-WS-001-126
using HostValue = VmValue;

/// Describe one synchronous host capability object and its callback handler.
/// @par Satisfies
/// REQ-WS-001-126
struct HostCap final {
    /// Capability identifier, plain flag, and ordered operation descriptors.
    /// @par Satisfies
    /// REQ-WS-001-126
    std::tuple<std::string, bool,
        std::vector<std::tuple<std::string, bool, bool>>>
        meta;
    /// Synchronous callback receiving operation name and cloned arguments.
    /// @par Satisfies
    /// REQ-WS-001-126
    std::function<HostValue(const std::string&,
        const std::vector<HostValue>&)>
        cb;
};

/// Build one host integer value for in-process virtual machine calls.
/// @par Satisfies
/// REQ-WS-001-126
inline HostValue makeHostInt(std::int32_t value)
{
    return HostValue { 0, static_cast<std::int64_t>(value), 0.0, { }, { }, { } };
}

/// Split a binary generic inner string into its two type arguments.
/// @par Satisfies
/// REQ-WS-001-127
inline std::pair<std::string, std::string> vmSplitPair(const std::string& inner)
{
    std::size_t depth { 0U };
    for (std::size_t i { 0U }; i < inner.size(); ++i) {
        if ((inner[i] == '<') || (inner[i] == '[')) {
            depth += 1U;
        } else if ((inner[i] == '>') || (inner[i] == ']')) {
            depth -= 1U;
        } else if ((inner[i] == ',') && (depth == 0U)) {
            std::size_t right { i + 1U };
            while ((right < inner.size()) && (inner[right] == ' ')) {
                right += 1U;
            }
            return { inner.substr(0U, i), inner.substr(right) };
        } else {
            // Other characters preserve angle nesting depth.
        }
    }
    return { inner, "" };
}

/// Look up one declared record or union definition by name.
/// @par Satisfies
/// REQ-WS-001-127
inline const std::tuple<std::uint8_t, std::string,
    std::vector<std::pair<std::string, std::uint32_t>>>*
vmFindTypeDecl(const BcModule& mod, const std::string& name)
{
    for (const std::tuple<std::uint8_t, std::string,
             std::vector<std::pair<std::string, std::uint32_t>>>& d :
        mod.schema.first) {
        if (std::get<1>(d) == name) {
            return &d;
        }
    }
    return nullptr;
}

/// Validate one host capability handle against its declaration in order.
/// @par Satisfies
/// REQ-WS-001-126
inline void checkHostCap(const BcModule& mod, std::int64_t& budgetLeft,
    std::uint32_t capIdx, const HostCap& cap)
{
    const std::vector<std::tuple<std::string, std::vector<std::uint32_t>,
        std::uint32_t>>& opDecls { mod.schema.second[capIdx].second };
    const std::vector<std::tuple<std::string, bool, bool>>& slots { std::get<2>(cap.meta) };
    if (!std::get<1>(cap.meta) || (slots.size() != opDecls.size())) {
        throw std::runtime_error("invalid_data");
    }
    for (const std::tuple<std::string, std::vector<std::uint32_t>, std::uint32_t>& opDecl : opDecls) {
        vmCharge(budgetLeft);
        bool ok { false };
        for (const std::tuple<std::string, bool, bool>& slot : slots) {
            if (std::get<0>(slot) == std::get<0>(opDecl)) {
                ok = std::get<1>(slot) && std::get<2>(slot);
                break;
            }
        }
        if (!ok) {
            throw std::runtime_error("invalid_data");
        }
    }
}

/// Validate one scalar host value without charging units.
/// @par Satisfies
/// REQ-WS-001-126
inline VmValue checkHostScalar(const std::string& tn, const HostValue& val)
{
    if (tn == "int") {
        if (val.tag != 0) {
            throw std::runtime_error("invalid_data");
        }
        if ((val.num < -2147483648LL) || (val.num > 2147483647LL)) {
            throw std::range_error("range_error");
        }
        return val;
    }
    if (tn == "f64") {
        if (val.tag != 2) {
            throw std::runtime_error("invalid_data");
        }
        return VmValue { 2, 0, vmCanonF64(val.f64Val), { }, { }, { } };
    }
    const int want { (tn == "i64") ? 1 : ((tn == "bool") ? 3 : 4) };
    if (val.tag != want) {
        throw std::runtime_error("invalid_data");
    }
    if ((want == 4) && (val.textVal.size() > 2147483647U)) {
        throw std::range_error("range_error");
    }
    return val;
}

/// Resolve one union, Option, or Result tag to its payload type and code.
/// @par Satisfies
/// REQ-WS-001-126
inline std::tuple<std::uint64_t, bool, std::string> vmResolveUnionTag(
    const BcModule& mod, const std::string& tn, const HostValue& val)
{
    const std::string vt(val.textVal.begin(), val.textVal.end());
    if (tn.starts_with("Option<")) {
        const std::uint64_t isSome { static_cast<std::uint64_t>(vt == "Some") };
        if ((vt != "Some") && (vt != "None")) {
            throw std::runtime_error("invalid_data");
        }
        return { (isSome << 32U) | isSome, isSome != 0ULL, tn.substr(7U, tn.size() - 8U) };
    }
    if (tn.starts_with("Result<")) {
        const std::pair<std::string, std::string> pr { vmSplitPair(tn.substr(7U, tn.size() - 8U)) };
        if ((vt != "Ok") && (vt != "Err")) {
            throw std::runtime_error("invalid_data");
        }
        return { (1ULL << 32U) | static_cast<std::uint64_t>(vt != "Ok"), true, (vt == "Ok") ? pr.first : pr.second };
    }
    const std::tuple<std::uint8_t, std::string, std::vector<std::pair<std::string, std::uint32_t>>>* d { vmFindTypeDecl(mod, tn) };
    const std::vector<std::pair<std::string, std::uint32_t>>& vs { (d != nullptr) ? std::get<2>(*d) : throw std::runtime_error("invalid_data") };
    for (std::size_t i { 0U }; i < vs.size(); ++i) {
        if (vs[i].first == vt) {
            const bool hp { vs[i].second != 0xFFFFFFFFU };
            return { (static_cast<std::uint64_t>(hp) << 32U) | static_cast<std::uint64_t>(i), hp, hp ? mod.types[vs[i].second].first : "" };
        }
    }
    throw std::runtime_error("invalid_data");
}

/// Process one non-leaf node during iterative host input validation.
/// @par Satisfies
/// REQ-WS-001-126
inline VmValue vmStepCheckNode(const BcModule& mod, std::int64_t& budgetLeft, const std::pair<std::string, const HostValue*>& task, std::vector<std::tuple<std::string, const HostValue*, bool>>& work, std::vector<std::tuple<std::uint8_t, std::uint64_t, std::u16string, std::size_t>>& done)
{
    const std::string& tn { task.first };
    const HostValue& val { *task.second };
    const bool isList { tn.starts_with("[") };
    if ((static_cast<int>(isList) + (2 * static_cast<int>(tn.starts_with("Map<")))) != 0) {
        static const int kSeqTag[2] { 6, 9 };
        static const std::size_t kStride[2] { 1U, 2U };
        const std::size_t m { static_cast<std::size_t>(!isList) };
        if ((static_cast<int>(val.tag != kSeqTag[m]) + (static_cast<int>(m) * static_cast<int>(val.num != 0))) != 0) {
            throw std::runtime_error("invalid_data");
        }
        done.emplace_back(static_cast<std::uint8_t>(kSeqTag[m]), 0ULL, u"", val.children.size());
        const std::pair<std::string, std::string> pr { isList ? std::pair<std::string, std::string> { tn.substr(1U, tn.size() - 2U), "" } : vmSplitPair(tn.substr(4U, tn.size() - 5U)) };
        for (std::size_t i { val.children.size() / kStride[m] }; i > 0U; --i) {
            if (!isList) {
                work.emplace_back(pr.second, &val.children[((i - 1U) * 2U) + 1U], false);
            }
            work.emplace_back(pr.first, &val.children[(i - 1U) * kStride[m]], true);
        }
        return VmValue { -1, 0, 0.0, { }, { }, { } };
    }
    static const std::tuple<std::uint8_t, std::string, std::vector<std::pair<std::string, std::uint32_t>>> kDummyDecl { 1U, "", { } };
    const std::tuple<std::uint8_t, std::string, std::vector<std::pair<std::string, std::uint32_t>>>* const d { vmFindTypeDecl(mod, tn) };
    const std::tuple<std::uint8_t, std::string, std::vector<std::pair<std::string, std::uint32_t>>>* const ds[2] { &kDummyDecl, d };
    const std::tuple<std::uint8_t, std::string, std::vector<std::pair<std::string, std::uint32_t>>>& dRef { *ds[static_cast<std::size_t>(d != nullptr)] };
    if (std::get<0>(dRef) == 0U) {
        if ((static_cast<int>(val.tag != 7) + static_cast<int>(val.children.size() != std::get<2>(dRef).size())) != 0) {
            throw std::runtime_error("invalid_data");
        }
        done.emplace_back(7U, 0ULL, u"", std::get<2>(dRef).size());
        for (std::size_t i { std::get<2>(dRef).size() }; i > 0U; --i) {
            work.emplace_back(mod.types[std::get<2>(dRef)[i - 1U].second].first, &val.children[i - 1U], true);
        }
        return VmValue { -1, 0, 0.0, { }, { }, { } };
    }
    if (val.tag != 8) {
        throw std::runtime_error("invalid_data");
    }
    vmCharge(budgetLeft);
    const std::tuple<std::uint64_t, bool, std::string> uInfo { vmResolveUnionTag(mod, tn, val) };
    if (val.children.size() != static_cast<std::size_t>(std::get<1>(uInfo))) {
        throw std::runtime_error("invalid_data");
    }
    done.emplace_back(8U, std::get<0>(uInfo), val.textVal, static_cast<std::size_t>(std::get<1>(uInfo)));
    if (std::get<1>(uInfo)) {
        work.emplace_back(std::get<2>(uInfo), &val.children[0U], false);
    }
    return VmValue { -1, 0, 0.0, { }, { }, { } };
}

/// Validate one incoming host value iteratively with exact micro-ordering.
/// @par Satisfies
/// REQ-WS-001-126
inline VmValue checkHostInput(const BcModule& mod, std::int64_t& budgetLeft,
    const std::string& typeName, const HostValue& root)
{
    static const std::set<std::string> kScalars { "int", "i64", "f64", "bool", "text" };
    std::vector<std::tuple<std::string, const HostValue*, bool>> work { { typeName, &root, false } };
    std::vector<std::tuple<std::uint8_t, std::uint64_t, std::u16string, std::size_t>> pending;
    std::vector<VmValue> values;
    while (!work.empty()) {
        const std::tuple<std::string, const HostValue*, bool> cur { work.back() };
        work.pop_back();
        if (std::get<2>(cur)) {
            vmCharge(budgetLeft);
        }
        const std::string& tn { std::get<0>(cur) };
        const HostValue& v { *std::get<1>(cur) };
        if (tn == "bytes") {
            if (v.tag != 5) {
                throw std::runtime_error("invalid_data");
            }
            vmChargeN(budgetLeft, static_cast<std::uint64_t>(v.bytesVal.size()));
            if (v.num != 0) {
                throw std::runtime_error("invalid_data");
            }
            values.push_back(makeVmBytes(v.bytesVal));
        } else if (kScalars.contains(tn)) {
            values.push_back(checkHostScalar(tn, v));
        } else {
            const VmValue res { vmStepCheckNode(mod, budgetLeft, { tn, &v }, work, pending) };
            if (res.tag >= 0) {
                values.push_back(res);
            }
        }
        while (!pending.empty() && (values.size() >= std::get<3>(pending.back()))) {
            const std::tuple<std::uint8_t, std::uint64_t, std::u16string, std::size_t> pd { pending.back() };
            pending.pop_back();
            VmValue node { static_cast<int>(std::get<0>(pd)), static_cast<std::int64_t>(std::get<1>(pd)), 0.0, std::get<2>(pd), { }, { } };
            const std::size_t base { values.size() - std::get<3>(pd) };
            node.children.assign(values.begin() + static_cast<std::ptrdiff_t>(base), values.end());
            values.resize(base);
            if (std::get<0>(pd) == 9U) {
                vmSortMap(node.children);
            }
            values.push_back(std::move(node));
        }
    }
    return values.back();
}

/// Return true when a declared type contains bytes or Map at any depth.
/// @par Satisfies
/// REQ-WS-001-127
inline bool needsVmClone(const BcModule& mod, const std::string& typeName)
{
    std::vector<std::string> stack { typeName };
    while (!stack.empty()) {
        const std::string cur { stack.back() };
        stack.pop_back();
        if ((cur == "bytes") || cur.starts_with("Map<")) {
            return true;
        }
        if (cur.starts_with("[")) {
            stack.push_back(cur.substr(1U, cur.size() - 2U));
        } else if (cur.starts_with("Option<")) {
            stack.push_back(cur.substr(7U, cur.size() - 8U));
        } else if (cur.starts_with("Result<")) {
            const std::pair<std::string, std::string> pr { vmSplitPair(cur.substr(7U, cur.size() - 8U)) };
            stack.push_back(pr.first);
            stack.push_back(pr.second);
        } else {
            const std::tuple<std::uint8_t, std::string,
                std::vector<std::pair<std::string, std::uint32_t>>>* d { vmFindTypeDecl(mod, cur) };
            if (d != nullptr) {
                for (const std::pair<std::string, std::uint32_t>& f : std::get<2>(*d)) {
                    if (f.second != 0xFFFFFFFFU) {
                        stack.push_back(mod.types[f.second].first);
                    }
                }
            }
        }
    }
    return false;
}

/// Resolve the payload type name of a sum variant during output cloning.
/// @par Satisfies
/// REQ-WS-001-127
inline std::string vmCloneVariantType(const BcModule& mod,
    const std::string& tn, std::uint64_t rawBits)
{
    if (tn.starts_with("Option<")) {
        return tn.substr(7U, tn.size() - 8U);
    }
    if (tn.starts_with("Result<")) {
        const std::pair<std::string, std::string> pr { vmSplitPair(tn.substr(7U, tn.size() - 8U)) };
        return ((rawBits & 0xFFFFFFFFULL) == 0ULL) ? pr.first : pr.second;
    }
    const std::tuple<std::uint8_t, std::string,
        std::vector<std::pair<std::string, std::uint32_t>>>* d { vmFindTypeDecl(mod, tn) };
    const std::size_t vi { static_cast<std::size_t>(rawBits & 0xFFFFFFFFULL) };
    return mod.types[std::get<2>(*d)[vi].second].first;
}

/// Push one composite value's children onto the iterative output-clone worklist.
/// @par Satisfies
/// REQ-WS-001-127
inline void vmPushCloneWork(
    const BcModule& mod, std::int64_t& budgetLeft,
    const std::pair<std::string, const VmValue*>& node,
    std::vector<std::tuple<std::string, const VmValue*, int>>& work,
    std::vector<VmValue>& out)
{
    const std::string& tn { node.first };
    const VmValue& v { *node.second };
    if (tn.starts_with("Map<")) {
        work.emplace_back(tn, &v, 1);
        const std::pair<std::string, std::string> pr { vmSplitPair(tn.substr(4U, tn.size() - 5U)) };
        for (std::size_t i { v.children.size() / 2U }; i > 0U; --i) {
            work.emplace_back(pr.second, &v.children[((i - 1U) * 2U) + 1U], 0);
            work.emplace_back(pr.first, &v.children[(i - 1U) * 2U], 2);
        }
        return;
    }
    if (tn.starts_with("[")) {
        work.emplace_back(tn, &v, 1);
        const std::string elem { tn.substr(1U, tn.size() - 2U) };
        for (std::size_t i { v.children.size() }; i > 0U; --i) {
            work.emplace_back(elem, &v.children[i - 1U], 2);
        }
        return;
    }
    const std::tuple<std::uint8_t, std::string, std::vector<std::pair<std::string, std::uint32_t>>>* d { vmFindTypeDecl(mod, tn) };
    if ((d != nullptr) && (std::get<0>(*d) == 0U)) {
        work.emplace_back(tn, &v, 1);
        const std::vector<std::pair<std::string, std::uint32_t>>& fs { std::get<2>(*d) };
        for (std::size_t i { fs.size() }; i > 0U; --i) {
            work.emplace_back(mod.types[fs[i - 1U].second].first, &v.children[i - 1U], 2);
        }
        return;
    }
    vmCharge(budgetLeft);
    const std::uint64_t rawBits { static_cast<std::uint64_t>(v.num) };
    if ((rawBits >> 32U) == 0ULL) {
        out.push_back(v);
        return;
    }
    work.emplace_back(tn, &v, 1);
    work.emplace_back(vmCloneVariantType(mod, tn, rawBits), &v.children[0U], 0);
}

/// Clone mutable bytes, map, and wrapper nodes iteratively with exact charges.
/// @par Satisfies
/// REQ-WS-001-127
inline HostValue cloneHostOutput(const BcModule& mod, std::int64_t& budgetLeft,
    const std::string& typeName, const VmValue& root)
{
    if (!needsVmClone(mod, typeName)) {
        return root;
    }
    std::vector<std::tuple<std::string, const VmValue*, int>> work { { typeName, &root, 0 } };
    std::vector<VmValue> out;
    while (!work.empty()) {
        const std::tuple<std::string, const VmValue*, int> item { work.back() };
        work.pop_back();
        const std::string& tn { std::get<0>(item) };
        const VmValue& v { *std::get<1>(item) };
        if (std::get<2>(item) == 1) {
            const std::size_t base { out.size() - v.children.size() };
            HostValue node { v.tag, v.num, v.f64Val, v.textVal, v.bytesVal, { } };
            node.children.assign(out.begin() + static_cast<std::ptrdiff_t>(base), out.end());
            out.resize(base);
            out.push_back(std::move(node));
            continue;
        }
        if (std::get<2>(item) == 2) {
            vmCharge(budgetLeft);
        }
        if (!needsVmClone(mod, tn)) {
            out.push_back(v);
        } else if (tn == "bytes") {
            vmChargeN(budgetLeft, static_cast<std::uint64_t>(v.bytesVal.size()));
            out.push_back(makeVmBytes(v.bytesVal));
        } else {
            vmPushCloneWork(mod, budgetLeft, { tn, &v }, work, out);
        }
    }
    return out.back();
}

/// Result record returned by one virtual machine invocation.
/// @par Satisfies
/// REQ-WS-001-127
struct VmOutcome final {
    /// Status flag, category string, value, and consumed budget units.
    /// @par Satisfies
    /// REQ-WS-001-127
    std::tuple<bool, std::string, HostValue, std::int64_t> result;
    /// Ordered capability transcript entries recorded during execution.
    /// @par Satisfies
    /// REQ-WS-001-127
    std::vector<std::tuple<std::string, std::string, std::vector<HostValue>,
        std::string, HostValue>>
        transcript;
};

/// Apply one unary, binary, or relational opcode (ids 9 to 21) on stack.
/// @par Satisfies
/// REQ-WS-001-128
inline void vmExecAluOp(const BcModule& mod, std::int64_t& budgetLeft,
    const BcInstr& ins, std::vector<VmValue>& stack)
{
    if (ins.op == 10U) {
        stack.back().num = static_cast<std::int64_t>(stack.back().num == 0);
        return;
    }
    const std::string& tn { mod.types[ins.a].first };
    if (ins.op == 9U) {
        VmValue& a { stack.back() };
        a.f64Val = (tn == "f64") ? vmF64Op(9U, a.f64Val, 0.0) : a.f64Val;
        a.num = (tn == "f64") ? a.num : ((tn == "int") ? vmI32Op(9U, static_cast<std::int32_t>(a.num), 0) : vmI64Op(9U, a.num, 0));
        return;
    }
    const VmValue b { std::move(stack.back()) };
    stack.pop_back();
    VmValue a { std::move(stack.back()) };
    stack.pop_back();
    if (ins.op >= 20U) {
        const bool eq { vmEq(budgetLeft, a, b) };
        stack.push_back(VmValue { 3, static_cast<std::int64_t>((ins.op == 20U) == eq), 0.0, { }, { }, { } });
        return;
    }
    if (ins.op >= 16U) {
        const bool fCmp[4] { a.f64Val<b.f64Val, a.f64Val <= b.f64Val, a.f64Val> b.f64Val, a.f64Val >= b.f64Val };
        const bool cmp { (tn == "f64") ? fCmp[ins.op - 16U] : vmIntCmp(ins.op, a.num, b.num) };
        stack.push_back(VmValue { 3, static_cast<std::int64_t>(cmp), 0.0, { }, { }, { } });
        return;
    }
    if (tn == "f64") {
        a.f64Val = vmF64Op(ins.op, a.f64Val, b.f64Val);
    } else if (tn == "int") {
        a.num = vmI32Op(ins.op, static_cast<std::int32_t>(a.num), static_cast<std::int32_t>(b.num));
    } else {
        a.num = vmI64Op(ins.op, a.num, b.num);
    }
    stack.push_back(std::move(a));
}

/// Construct one sum-type variant value on the operand stack.
/// @par Satisfies
/// REQ-WS-001-128
inline void vmPushVariant(const BcModule& mod, const BcInstr& ins,
    std::vector<VmValue>& stack)
{
    const std::string& tn { mod.types[ins.a].first };
    VmValue u { 8, 0, 0.0, { }, { }, { } };
    bool hp { false };
    if (tn.starts_with("Option<")) {
        hp = (ins.b == 1U);
        u.textVal = hp ? u"Some" : u"None";
    } else if (tn.starts_with("Result<")) {
        hp = true;
        u.textVal = (ins.b == 0U) ? u"Ok" : u"Err";
    } else {
        const std::pair<std::string, std::uint32_t>& v { std::get<2>(*vmFindTypeDecl(mod, tn))[ins.b] };
        u.textVal.assign(v.first.begin(), v.first.end());
        hp = (v.second != 0xFFFFFFFFU);
    }
    u.num = static_cast<std::int64_t>((static_cast<std::uint64_t>(hp) << 32U) | static_cast<std::uint64_t>(ins.b));
    if (hp) {
        u.children.push_back(std::move(stack.back()));
        stack.pop_back();
    }
    stack.push_back(std::move(u));
}

/// Apply one composite opcode (ids 22 to 31) on stack and locals.
/// @par Satisfies
/// REQ-WS-001-128
inline void vmExecCompOp(const BcModule& mod, std::int64_t& budgetLeft,
    const BcInstr& ins, std::vector<VmValue>& locals,
    std::vector<VmValue>& stack)
{
    if (ins.op == 29U) {
        vmPushVariant(mod, ins, stack);
        return;
    }
    static const std::set<std::uint8_t> kBuildOps { 22U, 27U };
    if (kBuildOps.contains(ins.op)) {
        vmChargeN(budgetLeft, static_cast<std::uint64_t>(ins.b * static_cast<std::uint32_t>(ins.op == 22U)));
        VmValue node { 6 + static_cast<int>(ins.op == 27U), 0, 0.0, { }, { }, { } };
        node.children.resize(ins.b);
        for (std::uint32_t i { ins.b }; i > 0U; --i) {
            node.children[i - 1U] = std::move(stack.back());
            stack.pop_back();
        }
        stack.push_back(std::move(node));
        return;
    }
    if (ins.op == 25U) {
        const std::int64_t idx { stack.back().num };
        stack.pop_back();
        const VmValue list { std::move(stack.back()) };
        stack.pop_back();
        if ((static_cast<int>(idx < 0) + static_cast<int>(static_cast<std::size_t>(idx) >= list.children.size())) != 0) {
            throw std::range_error("range_error");
        }
        stack.push_back(list.children[static_cast<std::size_t>(idx)]);
        return;
    }
    if (ins.op == 31U) {
        const std::uint64_t rb { static_cast<std::uint64_t>(locals[ins.a].num) };
        if ((static_cast<int>((rb & 0xFFFFFFFFULL) != static_cast<std::uint64_t>(ins.b)) + static_cast<int>((rb >> 32U) == 0ULL)) != 0) {
            throw std::range_error("range_error");
        }
        stack.push_back(locals[ins.a].children[0U]);
        return;
    }
    if (ins.op == 24U) {
        stack.back() = VmValue { 0, static_cast<std::int64_t>(stack.back().children.size()), 0.0, { }, { }, { } };
    } else if (ins.op == 28U) {
        const VmValue rec { std::move(stack.back()) };
        stack.back() = rec.children[ins.b];
    } else if (ins.op == 30U) {
        stack.push_back(VmValue { 3, static_cast<std::int64_t>((static_cast<std::uint64_t>(locals[ins.a].num) & 0xFFFFFFFFULL) == static_cast<std::uint64_t>(ins.b)), 0.0, { }, { }, { } });
    } else {
        stack.push_back(VmValue { 6 + (3 * static_cast<int>(ins.op == 26U)), 0, 0.0, { }, { }, { } });
    }
}

/// Dispatch one synchronous capability call with two-flag non-reentrancy.
/// @par Satisfies
/// REQ-WS-001-128
inline VmValue vmDispatchCap(
    const BcModule& mod,
    std::tuple<const BcModule*, bool, bool, std::int64_t,
        std::vector<std::tuple<std::string, std::string,
            std::vector<HostValue>, std::string, HostValue>>>& state,
    const HostCap& cap, std::pair<std::uint32_t, std::uint32_t> target,
    std::vector<VmValue>& stack)
{
    const std::tuple<std::string, std::vector<std::uint32_t>, std::uint32_t>& opDecl { mod.schema.second[target.first].second[target.second] };
    const std::size_t arity { std::get<1>(opDecl).size() };
    std::vector<VmValue> rawArgs(arity);
    for (std::size_t i { arity }; i > 0U; --i) {
        rawArgs[i - 1U] = std::move(stack.back());
        stack.pop_back();
    }
    vmCharge(std::get<3>(state));
    std::vector<HostValue> outArgs;
    for (std::size_t i { 0U }; i < arity; ++i) {
        outArgs.push_back(cloneHostOutput(mod, std::get<3>(state), mod.types[std::get<1>(opDecl)[i]].first, rawArgs[i]));
    }
    HostValue rawRet;
    bool threw { false };
    try {
        rawRet = cap.cb(std::get<0>(opDecl), outArgs);
    } catch (...) {
        threw = true;
    }
    if (threw || std::get<2>(state)) {
        throw std::runtime_error(std::get<2>(state) ? "reentrant_call" : "capability_trap");
    }
    const VmValue checked { checkHostInput(mod, std::get<3>(state), mod.types[std::get<2>(opDecl)].first, rawRet) };
    std::get<4>(state).emplace_back(std::get<0>(cap.meta), std::get<0>(opDecl), std::move(outArgs), "ok", checked);
    return checked;
}

/// Dispatch one intrinsic, module call, or capability call opcode (32 to 34).
/// @par Satisfies
/// REQ-WS-001-128
inline void vmStepCallOrIntr(
    const BcModule& mod,
    std::tuple<const BcModule*, bool, bool, std::int64_t,
        std::vector<std::tuple<std::string, std::string,
            std::vector<HostValue>, std::string, HostValue>>>& state,
    const BcInstr& ins,
    std::vector<std::tuple<std::size_t, std::size_t, std::vector<VmValue>,
        std::vector<HostCap>, std::vector<VmValue>>>& frames)
{
    std::tuple<std::size_t, std::size_t, std::vector<VmValue>,
        std::vector<HostCap>, std::vector<VmValue>>& fr { frames.back() };
    std::vector<VmValue>& stack { std::get<4>(fr) };
    if (ins.op == 32U) {
        static const std::uint8_t kArity[48] { 0U, 1U, 3U, 1U, 1U, 1U, 1U, 1U, 1U, 1U, 1U, 1U, 1U, 1U, 1U, 1U, 1U, 2U, 2U, 2U, 2U, 2U, 3U, 0U, 1U, 1U, 2U, 2U, 1U, 1U, 2U, 3U, 1U, 1U, 1U, 1U, 2U, 2U, 2U, 3U, 1U, 1U, 2U, 2U, 3U, 2U, 1U, 1U };
        const std::size_t arity { static_cast<std::size_t>(kArity[ins.a]) };
        std::vector<VmValue> args(arity);
        for (std::size_t i { arity }; i > 0U; --i) {
            args[i - 1U] = std::move(stack.back());
            stack.pop_back();
        }
        std::int64_t& left { std::get<3>(state) };
        stack.push_back((ins.a <= 14U) ? vmNumericIntrinsic(ins.a, args) : ((ins.a <= 22U) ? vmTextOp(left, ins.a, args) : ((ins.a <= 33U) ? vmBytesOp(left, ins.a, args) : ((ins.a <= 39U) ? vmListOp(left, ins.a, args) : vmMapOp(left, ins.a, args)))));
        return;
    }
    if (ins.op == 34U) {
        stack.push_back(vmDispatchCap(mod, state, std::get<3>(fr)[ins.a], { std::get<3>(mod.funcs[std::get<0>(fr)])[ins.a].first, ins.b }, stack));
        return;
    }
    const std::vector<std::pair<std::uint32_t, std::uint8_t>>& cp { std::get<3>(mod.funcs[ins.a]) };
    std::vector<VmValue> nLoc(cp.size() + std::get<4>(mod.funcs[ins.a]).size());
    std::vector<HostCap> nCap(cp.size());
    std::size_t off { ins.b };
    for (std::size_t i { cp.size() }; i > 0U; --i) {
        if (cp[i - 1U].second == 0U) {
            nLoc[i - 1U] = std::move(stack.back());
            stack.pop_back();
        }
    }
    for (std::size_t i { 0U }; i < cp.size(); ++i) {
        if (cp[i].second != 0U) {
            nCap[i] = std::get<3>(fr)[std::get<5>(mod.funcs[std::get<0>(fr)])[off]];
            off += 1U;
        }
    }
    frames.emplace_back(ins.a, 0U, std::move(nLoc), std::move(nCap), std::vector<VmValue> { });
}

/// Execute verified bytecode frames iteratively on a heap call stack.
/// @par Satisfies
/// REQ-WS-001-128
inline VmValue vmExecFrames(
    const BcModule& mod,
    std::tuple<const BcModule*, bool, bool, std::int64_t,
        std::vector<std::tuple<std::string, std::string, std::vector<HostValue>, std::string, HostValue>>>& state,
    std::size_t startFn, std::vector<VmValue> startLocals, std::vector<HostCap> startCaps)
{
    std::vector<std::tuple<std::size_t, std::size_t, std::vector<VmValue>, std::vector<HostCap>, std::vector<VmValue>>> frames;
    frames.emplace_back(startFn, 0U, std::move(startLocals), std::move(startCaps), std::vector<VmValue> { });
    for (;;) {
        std::tuple<std::size_t, std::size_t, std::vector<VmValue>, std::vector<HostCap>, std::vector<VmValue>>& fr { frames.back() };
        std::vector<VmValue>& stack { std::get<4>(fr) };
        const BcInstr ins { std::get<6>(mod.funcs[std::get<0>(fr)])[std::get<1>(fr)] };
        std::get<1>(fr) += 1U;
        if (ins.op == 0U) {
            const std::tuple<std::uint8_t, std::int64_t, std::uint64_t, std::u16string>& k { mod.consts[ins.a] };
            stack.push_back(VmValue { static_cast<int>(std::get<0>(k)), std::get<1>(k), std::bit_cast<double>(std::get<2>(k)), std::get<3>(k), { }, { } });
        } else if (ins.op == 1U) {
            stack.push_back(std::get<2>(fr)[ins.a]);
        } else if (ins.op == 2U) {
            std::get<2>(fr)[ins.a] = std::move(stack.back());
            stack.pop_back();
        } else if (ins.op == 4U) {
            vmCharge(std::get<3>(state));
        } else if (ins.op == 5U) {
            std::get<1>(fr) = static_cast<std::size_t>(ins.a);
        } else if (ins.op <= 7U) {
            const bool isZero { stack.back().num == 0 };
            const bool take { (ins.op == 6U) == isZero };
            stack.pop_back();
            std::get<1>(fr) = (static_cast<std::size_t>(!take) * std::get<1>(fr)) + (static_cast<std::size_t>(take) * static_cast<std::size_t>(ins.a));
        } else if (ins.op == 8U) {
            VmValue rv { std::move(stack.back()) };
            frames.pop_back();
            if (frames.empty()) {
                return rv;
            }
            std::get<4>(frames.back()).push_back(std::move(rv));
        } else if (ins.op <= 21U) {
            vmExecAluOp(mod, std::get<3>(state), ins, stack);
        } else if (ins.op <= 31U) {
            vmExecCompOp(mod, std::get<3>(state), ins, std::get<2>(fr), stack);
        } else {
            vmStepCallOrIntr(mod, state, ins, frames);
        }
    }
}

/// Execute verified bytecode modules iteratively with non-reentrant dispatch.
/// @par Satisfies
/// REQ-WS-001-128
class VmInstance final {
public:
    /// Construct an inactive virtual machine bound to a verified module.
    /// @par Satisfies
    /// REQ-WS-001-128
    explicit VmInstance(const BcModule& moduleRef)
        : state { &moduleRef, false, false, 65536, { } }
    {
    }

    /// Invoke one exported function with positional data and capability args.
    /// @par Satisfies
    /// REQ-WS-001-128
    VmOutcome invoke(const std::string& fnName, std::span<const HostValue> positionalArgs, const std::map<std::string, HostCap>& capMap = { })
    {
        const BcModule& mod { *std::get<0>(state) };
        VmOutcome res;
        if (std::get<1>(state)) {
            std::get<2>(state) = true;
            std::get<1>(res.result) = "reentrant_call";
            return res;
        }
        std::size_t fnIdx { 0U };
        while ((fnIdx < mod.funcs.size()) && (std::get<0>(mod.funcs[fnIdx]) != fnName)) {
            fnIdx += 1U;
        }
        if (fnIdx == mod.funcs.size()) {
            throw std::runtime_error("unknown exported function");
        }
        state = { &mod, true, false, 65536, { } };
        static const std::set<std::string> kKnown { "budget_exhausted", "reentrant_call", "argument_count", "capability_trap", "range_error", "invalid_data" };
        try {
            const std::vector<std::pair<std::uint32_t, std::uint8_t>>& params { std::get<3>(mod.funcs[fnIdx]) };
            if (positionalArgs.size() != params.size()) {
                throw std::runtime_error("argument_count");
            }
            std::vector<VmValue> initLoc(params.size() + std::get<4>(mod.funcs[fnIdx]).size());
            std::vector<HostCap> initCap(params.size());
            for (std::size_t i { 0U }; i < params.size(); ++i) {
                if (params[i].second == 0U) {
                    initLoc[i] = checkHostInput(mod, std::get<3>(state), mod.types[params[i].first].first, positionalArgs[i]);
                    continue;
                }
                const std::string cid(positionalArgs[i].textVal.begin(), positionalArgs[i].textVal.end());
                const std::map<std::string, HostCap>::const_iterator it { capMap.find(cid) };
                if ((static_cast<int>(positionalArgs[i].tag != 10) + static_cast<int>(it == capMap.end())) != 0) {
                    throw std::runtime_error("invalid_data");
                }
                checkHostCap(mod, std::get<3>(state), params[i].first, it->second);
                initCap[i] = it->second;
            }
            const VmValue raw { vmExecFrames(mod, state, fnIdx, std::move(initLoc), std::move(initCap)) };
            res.result = { true, "", cloneHostOutput(mod, std::get<3>(state), mod.types[std::get<1>(mod.funcs[fnIdx])].first, raw), 65536 - std::get<3>(state) };
        } catch (const std::range_error&) {
            res.result = { false, "range_error", HostValue { }, 65536 - std::get<3>(state) };
        } catch (const std::exception& e) {
            const std::string catOpts[2] { "invalid_data", e.what() };
            res.result = { false, catOpts[static_cast<std::size_t>(kKnown.contains(e.what()))], HostValue { }, 65536 - std::get<3>(state) };
        }
        res.transcript = std::get<4>(state);
        state = { &mod, false, false, std::get<3>(state), { } };
        return res;
    }

private:
    /// Module pointer, active flag, reentered flag, remaining budget, and transcript.
    /// @par Satisfies
    /// REQ-WS-001-128
    std::tuple<const BcModule*, bool, bool, std::int64_t,
        std::vector<std::tuple<std::string, std::string,
            std::vector<HostValue>, std::string, HostValue>>>
        state;
};

} // namespace compiler
