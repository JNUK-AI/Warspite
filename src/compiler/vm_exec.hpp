#pragma once

#include "bc_flow.hpp"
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
    return HostValue { VmStorage { 0, static_cast<std::int64_t>(value), 0.0, { }, { }, { } } };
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
    static const StringMap<int> kTag { { "int", 0 }, { "i64", 1 }, { "f64", 2 }, { "bool", 3 }, { "text", 4 } };
    const int vt { std::get<0>(val.storage()) };
    const int want { kTag.at(tn) };
    if (vt == -1) {
        if (std::get<1>(val.storage()) == want) {
            throw std::range_error("range_error");
        }
        throw std::runtime_error("invalid_data");
    }
    if (vt != want) {
        throw std::runtime_error("invalid_data");
    }
    const bool badInt { (static_cast<int>(want == 0) * (static_cast<int>(std::get<1>(val.storage()) < -2147483648LL) + static_cast<int>(std::get<1>(val.storage()) > 2147483647LL))) != 0 };
    const bool badTxt { (static_cast<int>(want == 4) * static_cast<int>(std::get<3>(val.storage()).size() > 2147483647U)) != 0 };
    const bool badF64 { (static_cast<int>(want == 2) * static_cast<int>(!std::isfinite(std::get<2>(val.storage())))) != 0 };
    if ((static_cast<int>(badInt) + static_cast<int>(badTxt) + static_cast<int>(badF64)) != 0) {
        throw std::range_error("range_error");
    }
    return (want == 2) ? VmValue { VmStorage { 2, 0, vmCanonF64(std::get<2>(val.storage())), { }, { }, { } } } : val;
}

/// Resolve one union, Option, or Result tag to its payload type and code.
/// @par Satisfies
/// REQ-WS-001-126
inline std::tuple<std::uint64_t, bool, std::string> vmResolveUnionTag(
    const BcModule& mod, const std::string& tn, const HostValue& val)
{
    const std::string vt(std::get<3>(val.storage()).begin(), std::get<3>(val.storage()).end());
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
inline void vmStepCheckNode(const BcModule& mod, std::int64_t& budgetLeft, const std::tuple<std::string, const HostValue*, std::size_t>& task, std::vector<std::tuple<std::string, const HostValue*, bool>>& work, std::vector<std::tuple<std::uint8_t, std::uint64_t, std::u16string, std::pair<std::size_t, std::size_t>>>& done)
{
    const std::string& tn { std::get<0>(task) };
    const HostValue& val { *std::get<1>(task) };
    const std::size_t base { std::get<2>(task) };
    const bool isList { tn.starts_with("[") };
    if ((static_cast<int>(isList) + (2 * static_cast<int>(tn.starts_with("Map<")))) != 0) {
        static const int kSeqTag[2] { 6, 9 };
        static const std::size_t kStride[2] { 1U, 2U };
        const std::size_t m { static_cast<std::size_t>(!isList) };
        if ((static_cast<int>(std::get<0>(val.storage()) != kSeqTag[m]) + (static_cast<int>(m) * static_cast<int>(std::get<1>(val.storage()) != 0))) != 0) {
            throw std::runtime_error("invalid_data");
        }
        done.emplace_back(static_cast<std::uint8_t>(kSeqTag[m]), 0ULL, u"", std::pair<std::size_t, std::size_t> { base, std::get<5>(val.storage()).size() });
        const std::pair<std::string, std::string> pr { vmSplitPair(tn.substr(1U + (3U * m), tn.size() - (2U + (3U * m)))) };
        for (std::size_t i { std::get<5>(val.storage()).size() / kStride[m] }; i > 0U; --i) {
            if (!isList) {
                work.emplace_back(pr.second, &std::get<5>(val.storage())[((i - 1U) * 2U) + 1U], false);
            }
            work.emplace_back(pr.first, &std::get<5>(val.storage())[(i - 1U) * kStride[m]], true);
        }
        return;
    }
    const std::tuple<std::uint8_t, std::string, std::vector<std::pair<std::string, std::uint32_t>>>* const d { vmFindTypeDecl(mod, tn) };
    if ((d != nullptr) && (std::get<0>(*d) == 0U)) {
        if ((static_cast<int>(std::get<0>(val.storage()) != 7) + static_cast<int>(std::get<5>(val.storage()).size() != std::get<2>(*d).size())) != 0) {
            throw std::runtime_error("invalid_data");
        }
        done.emplace_back(7U, 0ULL, u"", std::pair<std::size_t, std::size_t> { base, std::get<2>(*d).size() });
        for (std::size_t i { std::get<2>(*d).size() }; i > 0U; --i) {
            work.emplace_back(mod.types[std::get<2>(*d)[i - 1U].second].first, &std::get<5>(val.storage())[i - 1U], true);
        }
        return;
    }
    if (std::get<0>(val.storage()) != 8) {
        throw std::runtime_error("invalid_data");
    }
    vmCharge(budgetLeft);
    const std::tuple<std::uint64_t, bool, std::string> uInfo { vmResolveUnionTag(mod, tn, val) };
    if (std::get<5>(val.storage()).size() != static_cast<std::size_t>(std::get<1>(uInfo))) {
        throw std::runtime_error("invalid_data");
    }
    done.emplace_back(8U, std::get<0>(uInfo), std::get<3>(val.storage()), std::pair<std::size_t, std::size_t> { base, static_cast<std::size_t>(std::get<1>(uInfo)) });
    if (std::get<1>(uInfo)) {
        work.emplace_back(std::get<2>(uInfo), &std::get<5>(val.storage())[0U], false);
    }
}

/// Validate one incoming host value iteratively with exact micro-ordering.
/// @par Satisfies
/// REQ-WS-001-126
inline VmValue checkHostInput(const BcModule& mod, std::int64_t& budgetLeft,
    const std::string& typeName, const HostValue& root)
{
    static const StringSet kScalars { "int", "i64", "f64", "bool", "text" };
    std::vector<std::tuple<std::string, const HostValue*, bool>> work { { typeName, &root, false } };
    std::vector<std::tuple<std::uint8_t, std::uint64_t, std::u16string, std::pair<std::size_t, std::size_t>>> pending;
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
            if (std::get<0>(v.storage()) != 5) {
                throw std::runtime_error("invalid_data");
            }
            vmChargeN(budgetLeft, static_cast<std::uint64_t>(std::get<4>(v.storage()).size()));
            if (std::get<1>(v.storage()) != 0) {
                throw std::runtime_error("invalid_data");
            }
            values.push_back(makeVmBytes(std::get<4>(v.storage())));
        } else if (kScalars.contains(tn)) {
            values.push_back(checkHostScalar(tn, v));
        } else {
            vmStepCheckNode(mod, budgetLeft, { tn, &v, values.size() }, work, pending);
        }
        while (!pending.empty()) {
            const decltype(pending)::value_type pd { pending.back() };
            const std::size_t base { std::get<3>(pd).first };
            const std::size_t count { std::get<3>(pd).second };
            if ((values.size() - base) < count) {
                break;
            }
            pending.pop_back();
            VmStorage storage { static_cast<int>(std::get<0>(pd)), static_cast<std::int64_t>(std::get<1>(pd)), 0.0, std::get<2>(pd), { }, { } };
            std::get<5>(storage).assign(values.begin() + static_cast<std::ptrdiff_t>(base), values.begin() + static_cast<std::ptrdiff_t>(base + count));
            values.resize(base);
            if (std::get<0>(pd) == 9U) {
                vmSortMap(std::get<5>(storage));
            }
            values.push_back(VmValue { std::move(storage) });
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
        for (std::size_t i { std::get<5>(v.storage()).size() / 2U }; i > 0U; --i) {
            work.emplace_back(pr.second, &std::get<5>(v.storage())[((i - 1U) * 2U) + 1U], 0);
            work.emplace_back(pr.first, &std::get<5>(v.storage())[(i - 1U) * 2U], 2);
        }
        return;
    }
    if (tn.starts_with("[")) {
        work.emplace_back(tn, &v, 1);
        const std::string elem { tn.substr(1U, tn.size() - 2U) };
        for (std::size_t i { std::get<5>(v.storage()).size() }; i > 0U; --i) {
            work.emplace_back(elem, &std::get<5>(v.storage())[i - 1U], 2);
        }
        return;
    }
    const std::tuple<std::uint8_t, std::string, std::vector<std::pair<std::string, std::uint32_t>>>* d { vmFindTypeDecl(mod, tn) };
    if ((d != nullptr) && (std::get<0>(*d) == 0U)) {
        work.emplace_back(tn, &v, 1);
        const std::vector<std::pair<std::string, std::uint32_t>>& fs { std::get<2>(*d) };
        for (std::size_t i { fs.size() }; i > 0U; --i) {
            work.emplace_back(mod.types[fs[i - 1U].second].first, &std::get<5>(v.storage())[i - 1U], 2);
        }
        return;
    }
    vmCharge(budgetLeft);
    const std::uint64_t rawBits { static_cast<std::uint64_t>(std::get<1>(v.storage())) };
    if ((rawBits >> 32U) == 0ULL) {
        out.push_back(v);
        return;
    }
    work.emplace_back(tn, &v, 1);
    work.emplace_back(vmCloneVariantType(mod, tn, rawBits), &std::get<5>(v.storage())[0U], 0);
}

/// Clone mutable bytes, map, and wrapper nodes iteratively with exact charges.
/// @par Satisfies
/// REQ-WS-001-127
inline HostValue cloneHostOutput(const BcModule& mod, std::int64_t& budgetLeft,
    const std::string& typeName, const VmValue& root)
{
    StringMap<bool> cloneCache;
    for (const std::pair<std::string, std::uint8_t>& t : mod.types) {
        cloneCache.emplace(t.first, (t.second & 2U) != 0U);
    }
    const auto cachedClone = [&mod, &cloneCache](const std::string& t) {
        const StringMap<bool>::const_iterator it { cloneCache.find(t) };
        return (it != cloneCache.end()) ? it->second : cloneCache.emplace(t, needsVmClone(mod, t)).first->second;
    };
    if (!cachedClone(typeName)) {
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
            const std::size_t base { out.size() - std::get<5>(v.storage()).size() };
            VmStorage storage { std::get<0>(v.storage()), std::get<1>(v.storage()), std::get<2>(v.storage()), std::get<3>(v.storage()), std::get<4>(v.storage()), { } };
            std::get<5>(storage).assign(out.begin() + static_cast<std::ptrdiff_t>(base), out.end());
            out.resize(base);
            out.push_back(HostValue { std::move(storage) });
            continue;
        }
        if (std::get<2>(item) == 2) {
            vmCharge(budgetLeft);
        }
        if (!cachedClone(tn)) {
            out.push_back(v);
        } else if (tn == "bytes") {
            vmChargeN(budgetLeft, static_cast<std::uint64_t>(std::get<4>(v.storage()).size()));
            out.push_back(makeVmBytes(std::get<4>(v.storage())));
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

/// Apply one discard, unary, binary, or relational opcode on stack.
/// @par Satisfies
/// REQ-WS-001-128
inline void vmExecAluOp(const BcModule& mod, std::int64_t& budgetLeft,
    const BcInstr& ins, std::vector<VmValue>& stack)
{
    if (ins.op == 3U) {
        stack.pop_back();
        return;
    }
    if (ins.op == 10U) {
        VmStorage storage { stack.back().storage() };
        std::get<1>(storage) = static_cast<std::int64_t>(std::get<1>(storage) == 0);
        stack.back() = VmValue { std::move(storage) };
        return;
    }
    const std::string& tn { mod.types[ins.a].first };
    if (ins.op == 9U) {
        VmStorage storage { stack.back().storage() };
        std::get<2>(storage) = (tn == "f64") ? vmF64Op(9U, std::get<2>(storage), 0.0) : std::get<2>(storage);
        std::get<1>(storage) = (tn == "f64") ? std::get<1>(storage) : ((tn == "int") ? vmI32Op(9U, static_cast<std::int32_t>(std::get<1>(storage)), 0) : vmI64Op(9U, std::get<1>(storage), 0));
        VmValue replacement { std::move(storage) };
        stack.back() = std::move(replacement);
        return;
    }
    const VmValue b { std::move(stack.back()) };
    stack.pop_back();
    VmValue a { std::move(stack.back()) };
    stack.pop_back();
    if (ins.op >= 20U) {
        const bool eq { vmEq(budgetLeft, a, b) };
        stack.push_back(VmValue { VmStorage { 3, static_cast<std::int64_t>((ins.op == 20U) == eq), 0.0, { }, { }, { } } });
        return;
    }
    if (ins.op >= 16U) {
        const bool fCmp[4] { std::get<2>(a.storage()) < std::get<2>(b.storage()), std::get<2>(a.storage()) <= std::get<2>(b.storage()), std::get<2>(a.storage()) > std::get<2>(b.storage()), std::get<2>(a.storage()) >= std::get<2>(b.storage()) };
        const bool cmp { (tn == "f64") ? fCmp[ins.op - 16U] : vmIntCmp(ins.op, std::get<1>(a.storage()), std::get<1>(b.storage())) };
        stack.push_back(VmValue { VmStorage { 3, static_cast<std::int64_t>(cmp), 0.0, { }, { }, { } } });
        return;
    }
    VmStorage storage { a.storage() };
    if (tn == "f64") {
        std::get<2>(storage) = vmF64Op(ins.op, std::get<2>(storage), std::get<2>(b.storage()));
    } else if (tn == "int") {
        std::get<1>(storage) = vmI32Op(ins.op, static_cast<std::int32_t>(std::get<1>(storage)), static_cast<std::int32_t>(std::get<1>(b.storage())));
    } else {
        std::get<1>(storage) = vmI64Op(ins.op, std::get<1>(storage), std::get<1>(b.storage()));
    }
    stack.push_back(VmValue { std::move(storage) });
}

/// Construct one sum-type variant value on the operand stack.
/// @par Satisfies
/// REQ-WS-001-128
inline void vmPushVariant(const BcModule& mod, const BcInstr& ins,
    std::vector<VmValue>& stack)
{
    const std::string& tn { mod.types[ins.a].first };
    VmStorage storage { 8, 0, 0.0, { }, { }, { } };
    bool hp { false };
    if (tn.starts_with("Option<")) {
        hp = (ins.b == 1U);
        std::get<3>(storage) = hp ? u"Some" : u"None";
    } else if (tn.starts_with("Result<")) {
        hp = true;
        std::get<3>(storage) = (ins.b == 0U) ? u"Ok" : u"Err";
    } else {
        const std::pair<std::string, std::uint32_t>& v { std::get<2>(*vmFindTypeDecl(mod, tn))[ins.b] };
        std::get<3>(storage).assign(v.first.begin(), v.first.end());
        hp = (v.second != 0xFFFFFFFFU);
    }
    std::get<1>(storage) = static_cast<std::int64_t>((static_cast<std::uint64_t>(hp) << 32U) | static_cast<std::uint64_t>(ins.b));
    if (hp) {
        std::get<5>(storage).push_back(std::move(stack.back()));
        stack.pop_back();
    }
    stack.push_back(VmValue { std::move(storage) });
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
        VmStorage storage { 6 + static_cast<int>(ins.op == 27U), 0, 0.0, { }, { }, { } };
        std::get<5>(storage).resize(ins.b);
        for (std::uint32_t i { ins.b }; i > 0U; --i) {
            std::get<5>(storage)[i - 1U] = std::move(stack.back());
            stack.pop_back();
        }
        stack.push_back(VmValue { std::move(storage) });
        return;
    }
    if (ins.op == 25U) {
        const std::int64_t idx { std::get<1>(stack.back().storage()) };
        stack.pop_back();
        const VmValue list { std::move(stack.back()) };
        stack.pop_back();
        if ((static_cast<int>(idx < 0) + static_cast<int>(static_cast<std::size_t>(idx) >= std::get<5>(list.storage()).size())) != 0) {
            throw std::range_error("range_error");
        }
        stack.push_back(std::get<5>(list.storage())[static_cast<std::size_t>(idx)]);
        return;
    }
    if (ins.op == 31U) {
        const std::uint64_t rb { static_cast<std::uint64_t>(std::get<1>(locals[ins.a].storage())) };
        if ((static_cast<int>((rb & 0xFFFFFFFFULL) != static_cast<std::uint64_t>(ins.b)) + static_cast<int>((rb >> 32U) == 0ULL)) != 0) {
            throw std::range_error("range_error");
        }
        stack.push_back(std::get<5>(locals[ins.a].storage())[0U]);
        return;
    }
    if (ins.op == 24U) {
        stack.back() = VmValue { VmStorage { 0, static_cast<std::int64_t>(std::get<5>(stack.back().storage()).size()), 0.0, { }, { }, { } } };
    } else if (ins.op == 28U) {
        const VmValue rec { std::move(stack.back()) };
        stack.back() = std::get<5>(rec.storage())[ins.b];
    } else if (ins.op == 30U) {
        stack.push_back(VmValue { VmStorage { 3, static_cast<std::int64_t>((static_cast<std::uint64_t>(std::get<1>(locals[ins.a].storage())) & 0xFFFFFFFFULL) == static_cast<std::uint64_t>(ins.b)), 0.0, { }, { }, { } } });
    } else {
        stack.push_back(VmValue { VmStorage { 6 + (3 * static_cast<int>(ins.op == 26U)), 0, 0.0, { }, { }, { } } });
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
    std::tuple<const BcModule*, bool, bool, std::int64_t, std::vector<std::tuple<std::string, std::string, std::vector<HostValue>, std::string, HostValue>>>& state,
    const BcInstr& ins,
    std::vector<std::tuple<std::size_t, std::size_t, std::vector<VmValue>, std::vector<HostCap>, std::vector<VmValue>>>& frames)
{
    std::tuple<std::size_t, std::size_t, std::vector<VmValue>, std::vector<HostCap>, std::vector<VmValue>>& fr { frames.back() };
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
        static constexpr VmValue (*kOps[4])(std::int64_t&, std::uint32_t, const std::vector<VmValue>&) { vmTextOp, vmBytesOp, vmListOp, vmMapOp };
        const std::size_t grp { static_cast<std::size_t>(ins.a > 22U) + static_cast<std::size_t>(ins.a > 33U) + static_cast<std::size_t>(ins.a > 39U) };
        stack.push_back((ins.a <= 14U) ? vmNumericIntrinsic(ins.a, args) : kOps[grp](left, ins.a, args));
        return;
    }
    if (ins.op == 34U) {
        stack.push_back(vmDispatchCap(mod, state, std::get<3>(fr)[ins.a], { std::get<3>(mod.funcs[std::get<0>(fr)])[ins.a].first, ins.b }, stack));
        return;
    }
    const std::vector<std::pair<std::uint32_t, std::uint8_t>>& cp { std::get<3>(mod.funcs[ins.a]) };
    std::vector<VmValue> nLoc(cp.size() + std::get<4>(mod.funcs[ins.a]).size());
    std::vector<HostCap> nCap;
    std::size_t off { ins.b };
    for (std::size_t i { cp.size() }; i > 0U; --i) {
        if (cp[i - 1U].second == 0U) {
            nLoc[i - 1U] = std::move(stack.back());
            stack.pop_back();
        }
    }
    for (std::size_t i { 0U }; i < cp.size(); ++i) {
        if (cp[i].second != 0U) {
            nCap.resize(cp.size());
            nCap[i] = std::get<3>(fr)[std::get<5>(mod.funcs[std::get<0>(fr)])[off]];
            off += 1U;
        }
    }
    std::vector<VmValue> nStk;
    nStk.reserve(std::min<std::size_t>(std::get<2>(mod.funcs[ins.a]), 64U));
    frames.emplace_back(ins.a, 0U, std::move(nLoc), std::move(nCap), std::move(nStk));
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
            stack.push_back(VmValue { VmStorage { static_cast<int>(std::get<0>(k)), std::get<1>(k), std::bit_cast<double>(std::get<2>(k)), std::get<3>(k), { }, { } } });
        } else if (ins.op == 1U) {
            stack.push_back(std::get<2>(fr)[ins.a]);
        } else if (ins.op == 2U) {
            std::get<2>(fr)[ins.a] = std::move(stack.back());
            stack.pop_back();
        } else if (ins.op == 4U) {
            vmCharge(std::get<3>(state));
        } else if (ins.op == 5U) {
            std::get<1>(fr) = static_cast<std::size_t>(ins.a);
        } else if ((static_cast<unsigned>(ins.op) / 2U) == 3U) {
            const bool isZero { std::get<1>(stack.back().storage()) == 0 };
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
    VmOutcome invoke(const std::string& fnName, std::span<const HostValue> positionalArgs, const StringMap<HostCap>& capMap = { })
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
        const std::vector<std::pair<std::uint32_t, std::uint8_t>>& params { std::get<3>(mod.funcs[fnIdx]) };
        if (positionalArgs.size() != params.size()) {
            return VmOutcome { { false, "argument_count", HostValue { }, 0 }, { } };
        }
        state = { &mod, true, false, 65536, { } };
        static const StringSet kKnown { "budget_exhausted", "reentrant_call", "argument_count", "capability_trap", "range_error", "invalid_data" };
        try {
            std::vector<VmValue> initLoc(params.size() + std::get<4>(mod.funcs[fnIdx]).size());
            std::vector<HostCap> initCap(params.size());
            for (std::size_t i { 0U }; i < params.size(); ++i) {
                if (params[i].second == 0U) {
                    initLoc[i] = checkHostInput(mod, std::get<3>(state), mod.types[params[i].first].first, positionalArgs[i]);
                    continue;
                }
                const std::string cid(std::get<3>(positionalArgs[i].storage()).begin(), std::get<3>(positionalArgs[i].storage()).end());
                const StringMap<HostCap>::const_iterator it { capMap.find(cid) };
                if ((static_cast<int>(std::get<0>(positionalArgs[i].storage()) != 10) + static_cast<int>(it == capMap.end())) != 0) {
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
