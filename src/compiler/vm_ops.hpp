#pragma once

#include "vm_values.hpp"

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace compiler {

/// Subtract one unit from the shared budget or trap with budget_exhausted.
/// @par Satisfies
/// REQ-WS-001-123
inline void vmCharge(std::int64_t& budgetLeft)
{
    if (budgetLeft <= 0) {
        throw std::runtime_error("budget_exhausted");
    }
    --budgetLeft;
}

/// Subtract count units from the shared budget without underflow.
/// @par Satisfies
/// REQ-WS-001-123
inline void vmChargeN(std::int64_t& budgetLeft, std::uint64_t count)
{
    if (count > static_cast<std::uint64_t>(budgetLeft)) {
        throw std::runtime_error("budget_exhausted");
    }
    budgetLeft = budgetLeft - static_cast<std::int64_t>(count);
}

/// Build an Option value with tag 0 for None or tag 1 for Some.
/// @par Satisfies
/// REQ-WS-001-123
inline VmValue vmMakeOption(bool hasVal, const VmValue& payload)
{
    const std::uint64_t enc { hasVal ? ((1ULL << 32U) | 1ULL) : 0ULL };
    return VmValue { 8, static_cast<std::int64_t>(enc), 0.0,
        hasVal ? u"Some" : u"None", { },
        hasVal ? std::vector<VmValue> { payload } : std::vector<VmValue> { } };
}

/// Execute one pure `UTF-16` text slice or code-unit lookup operation.
/// @par Satisfies
/// REQ-WS-001-123
inline VmValue vmTextSlice(std::int64_t& budgetLeft, const VmValue& s,
    std::int64_t start, std::int64_t end)
{
    const std::int64_t len { static_cast<std::int64_t>(s.textVal.size()) };
    if ((start < 0) || (end < start) || (end > len)) {
        return vmMakeOption(false, VmValue { });
    }
    const std::uint64_t span { static_cast<std::uint64_t>(end - start) };
    if (span == 0ULL) {
        return vmMakeOption(true, makeVmText(u""));
    }
    vmChargeN(budgetLeft, span);
    return vmMakeOption(true,
        makeVmText(s.textVal.substr(static_cast<std::size_t>(start),
            static_cast<std::size_t>(span))));
}

/// Execute one `UTF-16` text contains, starts_with, or ends_with query.
/// @par Satisfies
/// REQ-WS-001-123
inline VmValue vmTextMatch(std::int64_t& budgetLeft, std::uint32_t id,
    const VmValue& s, const VmValue& pat)
{
    const std::size_t sl { s.textVal.size() };
    const std::size_t pl { pat.textVal.size() };
    if ((pl == 0U) || (pl > sl)) {
        return VmValue { 3, (pl == 0U) ? 1 : 0, 0.0, { }, { }, { } };
    }
    if (id == 18U) {
        vmChargeN(budgetLeft, static_cast<std::uint64_t>(sl));
        const bool hit { s.textVal.find(pat.textVal) != std::u16string::npos };
        return VmValue { 3, hit ? 1 : 0, 0.0, { }, { }, { } };
    }
    vmChargeN(budgetLeft, static_cast<std::uint64_t>(pl));
    const std::size_t off { (id == 19U) ? 0U : (sl - pl) };
    const bool hit { s.textVal.compare(off, pl, pat.textVal) == 0 };
    return VmValue { 3, hit ? 1 : 0, 0.0, { }, { }, { } };
}

/// Execute List::concat or List::slice intrinsic operations.
/// @par Satisfies
/// REQ-WS-001-123
inline VmValue vmListConcatOrSlice(std::int64_t& budgetLeft, std::uint32_t id,
    const std::vector<VmValue>& args)
{
    const VmValue& xs { args[0U] };
    const std::size_t len { xs.children.size() };
    if (id == 38U) {
        const std::uint64_t total { static_cast<std::uint64_t>(len) + static_cast<std::uint64_t>(args[1U].children.size()) };
        if (total == 0ULL) {
            return xs;
        }
        vmChargeN(budgetLeft, total);
        VmValue r { 6, 0, 0.0, { }, { }, xs.children };
        r.children.insert(r.children.end(), args[1U].children.begin(), args[1U].children.end());
        return r;
    }
    const std::int64_t s { args[1U].num };
    const std::int64_t e { args[2U].num };
    if ((s < 0) || (e < s) || (static_cast<std::size_t>(e) > len)) {
        return vmMakeOption(false, VmValue { });
    }
    VmValue r { 6, 0, 0.0, { }, { }, { } };
    if (e > s) {
        vmChargeN(budgetLeft, static_cast<std::uint64_t>(e - s));
        r.children.assign(xs.children.begin() + s, xs.children.begin() + e);
    }
    return vmMakeOption(true, r);
}

/// Execute one pure List intrinsic (ids 34 to 39) with exact budget charging.
/// @par Satisfies
/// REQ-WS-001-123
inline VmValue vmListOp(std::int64_t& budgetLeft, std::uint32_t id,
    const std::vector<VmValue>& args)
{
    const VmValue& xs { args[0U] };
    const std::size_t len { xs.children.size() };
    if (id <= 35U) {
        const std::int64_t n { (id == 34U) ? static_cast<std::int64_t>(len) : ((len == 0U) ? 1 : 0) };
        return VmValue { (id == 34U) ? 0 : 3, n, 0.0, { }, { }, { } };
    }
    if (id == 36U) {
        const std::int64_t idx { args[1U].num };
        const bool oob { (idx < 0) || (static_cast<std::size_t>(idx) >= len) };
        return oob ? vmMakeOption(false, VmValue { }) : vmMakeOption(true, xs.children[static_cast<std::size_t>(idx)]);
    }
    if (id == 37U) {
        vmChargeN(budgetLeft, static_cast<std::uint64_t>(len + 1U));
        VmValue r { 6, 0, 0.0, { }, { }, xs.children };
        r.children.push_back(args[1U]);
        return r;
    }
    return vmListConcatOrSlice(budgetLeft, id, args);
}

/// Convert a list of integers into bytes with pre-scan budget charging.
/// @par Satisfies
/// REQ-WS-001-124
inline VmValue vmBytesFromList(std::int64_t& budgetLeft, const VmValue& xs)
{
    const std::size_t n { xs.children.size() };
    if (n == 0U) {
        return vmMakeOption(true, makeVmBytes({ }));
    }
    vmChargeN(budgetLeft, static_cast<std::uint64_t>(n));
    std::vector<std::uint8_t> raw;
    raw.reserve(n);
    for (const VmValue& item : xs.children) {
        if ((item.num < 0) || (item.num > 255)) {
            return vmMakeOption(false, VmValue { });
        }
        raw.push_back(static_cast<std::uint8_t>(item.num));
    }
    return vmMakeOption(true, makeVmBytes(raw));
}

/// Convert bytes into a list of integers in range 0 to 255.
/// @par Satisfies
/// REQ-WS-001-124
inline VmValue vmBytesToList(std::int64_t& budgetLeft, const VmValue& bs)
{
    const std::size_t n { bs.bytesVal.size() };
    VmValue out { 6, 0, 0.0, { }, { }, { } };
    if (n == 0U) {
        return out;
    }
    vmChargeN(budgetLeft, static_cast<std::uint64_t>(n));
    out.children.reserve(n);
    for (const std::uint8_t byte : bs.bytesVal) {
        out.children.push_back(VmValue { 0, static_cast<std::int64_t>(byte), 0.0, { }, { }, { } });
    }
    return out;
}

/// Append one validated Unicode scalar code point as `UTF-8` bytes.
/// @par Satisfies
/// REQ-WS-001-124
inline void vmPushUtf8Cp(std::vector<std::uint8_t>& out, std::uint32_t cp)
{
    if (cp <= 0x7FU) {
        out.push_back(static_cast<std::uint8_t>(cp));
    } else if (cp <= 0x7FFU) {
        out.push_back(static_cast<std::uint8_t>(0xC0U | (cp >> 6U)));
        out.push_back(static_cast<std::uint8_t>(0x80U | (cp & 0x3FU)));
    } else if (cp <= 0xFFFFU) {
        out.push_back(static_cast<std::uint8_t>(0xE0U | (cp >> 12U)));
        out.push_back(static_cast<std::uint8_t>(0x80U | ((cp >> 6U) & 0x3FU)));
        out.push_back(static_cast<std::uint8_t>(0x80U | (cp & 0x3FU)));
    } else {
        out.push_back(static_cast<std::uint8_t>(0xF0U | (cp >> 18U)));
        out.push_back(static_cast<std::uint8_t>(0x80U | ((cp >> 12U) & 0x3FU)));
        out.push_back(static_cast<std::uint8_t>(0x80U | ((cp >> 6U) & 0x3FU)));
        out.push_back(static_cast<std::uint8_t>(0x80U | (cp & 0x3FU)));
    }
}

/// Encode `UTF-16` text into strict `RFC 3629` `UTF-8` bytes.
/// @par Satisfies
/// REQ-WS-001-124
inline VmValue vmBytesFromUtf8(std::int64_t& budgetLeft, const VmValue& s)
{
    const std::size_t n { s.textVal.size() };
    if (n == 0U) {
        return vmMakeOption(true, makeVmBytes({ }));
    }
    if (static_cast<std::uint64_t>(n) > static_cast<std::uint64_t>(budgetLeft)) {
        throw std::runtime_error("budget_exhausted");
    }
    std::vector<std::uint8_t> out;
    for (std::size_t i { 0U }; i < n; ++i) {
        const std::uint32_t u { static_cast<std::uint16_t>(s.textVal[i]) };
        if ((u >= 0xDC00U) && (u <= 0xDFFFU)) {
            vmChargeN(budgetLeft, static_cast<std::uint64_t>(n));
            return vmMakeOption(false, VmValue { });
        }
        if ((u >= 0xD800U) && (u <= 0xDBFFU)) {
            const bool badTrail { ((i + 1U) >= n)
                || (static_cast<std::uint16_t>(s.textVal[i + 1U]) < 0xDC00U)
                || (static_cast<std::uint16_t>(s.textVal[i + 1U]) > 0xDFFFU) };
            if (badTrail) {
                vmChargeN(budgetLeft, static_cast<std::uint64_t>(n));
                return vmMakeOption(false, VmValue { });
            }
            const std::uint32_t u2 { static_cast<std::uint16_t>(s.textVal[i + 1U]) };
            vmPushUtf8Cp(out, 0x10000U + (((u - 0xD800U) << 10U) | (u2 - 0xDC00U)));
            i += 1U;
        } else {
            vmPushUtf8Cp(out, u);
        }
    }
    vmChargeN(budgetLeft, static_cast<std::uint64_t>(out.size()));
    return vmMakeOption(true, makeVmBytes(out));
}

/// Decode one strict `RFC 3629` `UTF-8` sequence at index pos.
/// @par Satisfies
/// REQ-WS-001-124
inline bool vmDecodeOneUtf8(const std::vector<std::uint8_t>& raw,
    std::size_t& pos, std::uint32_t& cp)
{
    const std::uint32_t b0 { static_cast<std::uint32_t>(raw[pos]) };
    if (b0 <= 0x7FU) {
        cp = b0;
        pos += 1U;
        return true;
    }
    if ((b0 < 0xC2U) || (b0 > 0xF4U)) {
        return false;
    }
    const std::size_t len { 2U + static_cast<std::size_t>(b0 >= 0xE0U) + static_cast<std::size_t>(b0 >= 0xF0U) };
    if ((raw.size() - pos) < len) {
        return false;
    }
    static constexpr std::uint32_t kMasks[5] { 0U, 0U, 0x1FU, 0x0FU, 0x07U };
    static constexpr std::uint32_t kMinCp[5] { 0U, 0U, 0x80U, 0x800U, 0x10000U };
    std::uint32_t acc { b0 & kMasks[len] };
    for (std::size_t k { 1U }; k < len; ++k) {
        const std::uint32_t bx { static_cast<std::uint32_t>(raw[pos + k]) };
        if ((bx & 0xC0U) != 0x80U) {
            return false;
        }
        acc = (acc << 6U) | (bx & 0x3FU);
    }
    const bool badSurrogate { (acc >= 0xD800U) && (acc <= 0xDFFFU) };
    if ((acc < kMinCp[len]) || (acc > 0x10FFFFU) || badSurrogate) {
        return false;
    }
    cp = acc;
    pos += len;
    return true;
}

/// Decode strict `RFC 3629` `UTF-8` bytes into `UTF-16` text code units.
/// @par Satisfies
/// REQ-WS-001-124
inline VmValue vmBytesToUtf8(std::int64_t& budgetLeft, const VmValue& bs)
{
    const std::size_t n { bs.bytesVal.size() };
    if (n == 0U) {
        return vmMakeOption(true, makeVmText(u""));
    }
    vmChargeN(budgetLeft, static_cast<std::uint64_t>(n));
    std::u16string out;
    std::size_t i { 0U };
    while (i < n) {
        std::uint32_t cp { 0U };
        if (!vmDecodeOneUtf8(bs.bytesVal, i, cp)) {
            return vmMakeOption(false, VmValue { });
        }
        if (cp <= 0xFFFFU) {
            out.push_back(static_cast<char16_t>(cp));
        } else {
            const std::uint32_t adj { cp - 0x10000U };
            out.push_back(static_cast<char16_t>(0xD800U | (adj >> 10U)));
            out.push_back(static_cast<char16_t>(0xDC00U | (adj & 0x3FFU)));
        }
    }
    return vmMakeOption(true, makeVmText(out));
}

/// Slice one byte sequence after bounds checking.
/// @par Satisfies
/// REQ-WS-001-124
inline VmValue vmBytesSlice(std::int64_t& budgetLeft, const VmValue& bs,
    std::int64_t s, std::int64_t e)
{
    const std::int64_t len { static_cast<std::int64_t>(bs.bytesVal.size()) };
    if ((s < 0) || (e < s) || (e > len)) {
        return vmMakeOption(false, VmValue { });
    }
    if (e == s) {
        return vmMakeOption(true, makeVmBytes({ }));
    }
    vmChargeN(budgetLeft, static_cast<std::uint64_t>(e - s));
    return vmMakeOption(true, makeVmBytes(std::vector<std::uint8_t>(bs.bytesVal.begin() + s, bs.bytesVal.begin() + e)));
}

/// Execute direct byte inspection and mutation intrinsics (ids 23 to 27, 30).
/// @par Satisfies
/// REQ-WS-001-124
inline VmValue vmBytesSimpleOp(std::int64_t& budgetLeft, std::uint32_t id,
    const std::vector<VmValue>& args)
{
    if (id == 23U) {
        return makeVmBytes({ });
    }
    const VmValue& bs { args[0U] };
    const std::size_t n { bs.bytesVal.size() };
    if (id == 24U) {
        return VmValue { 0, static_cast<std::int64_t>(n), 0.0, { }, { }, { } };
    }
    if (id == 25U) {
        return VmValue { 3, static_cast<std::int64_t>(n == 0U), 0.0, { }, { }, { } };
    }
    if (id == 26U) {
        const std::int64_t idx { args[1U].num };
        if ((idx < 0) || (static_cast<std::size_t>(idx) >= n)) {
            return vmMakeOption(false, VmValue { });
        }
        return vmMakeOption(true, VmValue { 0, static_cast<std::int64_t>(bs.bytesVal[static_cast<std::size_t>(idx)]), 0.0, { }, { }, { } });
    }
    if (id == 27U) {
        if ((args[1U].num < 0) || (args[1U].num > 255)) {
            return vmMakeOption(false, VmValue { });
        }
        vmChargeN(budgetLeft, static_cast<std::uint64_t>(n + 1U));
        std::vector<std::uint8_t> out { bs.bytesVal };
        out.push_back(static_cast<std::uint8_t>(args[1U].num));
        return vmMakeOption(true, makeVmBytes(out));
    }
    const std::uint64_t total { static_cast<std::uint64_t>(n) + static_cast<std::uint64_t>(args[1U].bytesVal.size()) };
    if (total == 0ULL) {
        return bs;
    }
    vmChargeN(budgetLeft, total);
    std::vector<std::uint8_t> out { bs.bytesVal };
    out.insert(out.end(), args[1U].bytesVal.begin(), args[1U].bytesVal.end());
    return makeVmBytes(out);
}

/// Execute one pure Bytes intrinsic (ids 23 to 33).
/// @par Satisfies
/// REQ-WS-001-124
inline VmValue vmBytesOp(std::int64_t& budgetLeft, std::uint32_t id,
    const std::vector<VmValue>& args)
{
    if ((id <= 27U) || (id == 30U)) {
        return vmBytesSimpleOp(budgetLeft, id, args);
    }
    const VmValue& bs { args[0U] };
    switch (id) {
    case 28U:
        return vmBytesFromList(budgetLeft, bs);
    case 29U:
        return vmBytesToList(budgetLeft, bs);
    case 31U:
        return vmBytesSlice(budgetLeft, bs, args[1U].num, args[2U].num);
    case 32U:
        return vmBytesFromUtf8(budgetLeft, bs);
    default:
        return vmBytesToUtf8(budgetLeft, bs);
    }
}

/// Compare two scalar map keys without charging budget units.
/// @par Satisfies
/// REQ-WS-001-125
inline int vmCmpKeyRaw(const VmValue& a, const VmValue& c)
{
    if (a.tag == 4) {
        return (a.textVal < c.textVal) ? -1 : static_cast<int>(a.textVal > c.textVal);
    }
    if (a.tag != 5) {
        return (a.num < c.num) ? -1 : static_cast<int>(a.num > c.num);
    }
    if (a.bytesVal == c.bytesVal) {
        return 0;
    }
    return (a.bytesVal < c.bytesVal) ? -1 : 1;
}

/// Compare two scalar map keys while charging byte comparisons for bytes keys.
/// @par Satisfies
/// REQ-WS-001-125
inline int vmCmpKey(std::int64_t& budgetLeft, const VmValue& a, const VmValue& c)
{
    if (a.tag != 5) {
        return vmCmpKeyRaw(a, c);
    }
    const std::size_t minLen { (a.bytesVal.size() < c.bytesVal.size()) ? a.bytesVal.size() : c.bytesVal.size() };
    for (std::size_t i { 0U }; i < minLen; ++i) {
        vmCharge(budgetLeft);
        if (a.bytesVal[i] != c.bytesVal[i]) {
            return (a.bytesVal[i] < c.bytesVal[i]) ? -1 : 1;
        }
    }
    return (a.bytesVal.size() < c.bytesVal.size()) ? -1 : ((a.bytesVal.size() > c.bytesVal.size()) ? 1 : 0);
}

/// Sort flattened map key-value pairs canonically and reject duplicate keys.
/// @par Satisfies
/// REQ-WS-001-125
inline void vmSortMap(std::vector<VmValue>& flatPairs)
{
    std::vector<std::pair<VmValue, VmValue>> pairs;
    const std::size_t count { flatPairs.size() / 2U };
    pairs.reserve(count);
    for (std::size_t i { 0U }; i < count; ++i) {
        pairs.emplace_back(std::move(flatPairs[i * 2U]),
            std::move(flatPairs[(i * 2U) + 1U]));
    }
    std::sort(pairs.begin(), pairs.end(),
        [](const std::pair<VmValue, VmValue>& x,
            const std::pair<VmValue, VmValue>& y) {
            return vmCmpKeyRaw(x.first, y.first) < 0;
        });
    for (std::size_t i { 1U }; i < pairs.size(); ++i) {
        if (vmCmpKeyRaw(pairs[i - 1U].first, pairs[i].first) == 0) {
            throw std::runtime_error("invalid_data");
        }
    }
    flatPairs.clear();
    for (std::pair<VmValue, VmValue>& kv : pairs) {
        flatPairs.push_back(std::move(kv.first));
        flatPairs.push_back(std::move(kv.second));
    }
}

/// Binary-search a canonical map for key with unsigned midpoint shifts.
/// @par Satisfies
/// REQ-WS-001-125
inline std::size_t vmMapFind(std::int64_t& budgetLeft, const VmValue& mapVal,
    const VmValue& key, bool& found)
{
    std::size_t lo { 0U };
    std::size_t hi { mapVal.children.size() / 2U };
    found = false;
    while (lo < hi) {
        const std::size_t mid { lo + ((hi - lo) >> 1U) };
        vmCharge(budgetLeft);
        const int cmp { vmCmpKey(budgetLeft, mapVal.children[mid * 2U], key) };
        if (cmp == 0) {
            found = true;
            return mid;
        }
        if (cmp < 0) {
            lo = mid + 1U;
        } else {
            hi = mid;
        }
    }
    return lo;
}

/// Apply Map::set or Map::remove after binary search position lookup.
/// @par Satisfies
/// REQ-WS-001-125
inline VmValue vmMapMutate(std::int64_t& budgetLeft, std::uint32_t id,
    const std::vector<VmValue>& args, std::size_t pos, bool found)
{
    const VmValue& m { args[0U] };
    const std::size_t len { m.children.size() / 2U };
    VmValue out { 9, 0, 0.0, { }, { }, { } };
    if (id == 45U) {
        if (!found) {
            return m;
        }
        if (len > 1U) {
            vmChargeN(budgetLeft, static_cast<std::uint64_t>(len - 1U));
        }
        for (std::size_t i { 0U }; i < len; ++i) {
            if (i != pos) {
                out.children.push_back(m.children[i * 2U]);
                out.children.push_back(m.children[(i * 2U) + 1U]);
            }
        }
        return out;
    }
    vmChargeN(budgetLeft, static_cast<std::uint64_t>(found ? len : (len + 1U)));
    if (found) {
        out.children = m.children;
        out.children[(pos * 2U) + 1U] = args[2U];
        return out;
    }
    for (std::size_t i { 0U }; i < pos; ++i) {
        out.children.push_back(m.children[i * 2U]);
        out.children.push_back(m.children[(i * 2U) + 1U]);
    }
    out.children.push_back(args[1U]);
    out.children.push_back(args[2U]);
    for (std::size_t i { pos }; i < len; ++i) {
        out.children.push_back(m.children[i * 2U]);
        out.children.push_back(m.children[(i * 2U) + 1U]);
    }
    return out;
}

/// Execute one pure Map intrinsic (ids 40 to 47) preserving canonical order.
/// @par Satisfies
/// REQ-WS-001-125
inline VmValue vmMapOp(std::int64_t& budgetLeft, std::uint32_t id,
    const std::vector<VmValue>& args)
{
    const VmValue& m { args[0U] };
    const std::size_t len { m.children.size() / 2U };
    if (id == 40U) {
        return VmValue { 0, static_cast<std::int64_t>(len), 0.0, { }, { }, { } };
    }
    if (id == 41U) {
        return VmValue { 3, (len == 0U) ? 1 : 0, 0.0, { }, { }, { } };
    }
    if (id >= 46U) {
        VmValue out { 6, 0, 0.0, { }, { }, { } };
        if (len > 0U) {
            vmChargeN(budgetLeft, static_cast<std::uint64_t>(len));
            for (std::size_t i { 0U }; i < len; ++i) {
                out.children.push_back(m.children[(i * 2U) + (id - 46U)]);
            }
        }
        return out;
    }
    bool found { false };
    const std::size_t pos { (len == 0U) ? 0U : vmMapFind(budgetLeft, m, args[1U], found) };
    if (id == 42U) {
        return VmValue { 3, found ? 1 : 0, 0.0, { }, { }, { } };
    }
    if (id == 43U) {
        return vmMakeOption(found, found ? m.children[(pos * 2U) + 1U] : VmValue { });
    }
    return vmMapMutate(budgetLeft, id, args, pos, found);
}

/// Compare two byte sequences iteratively charging one unit per byte.
/// @par Satisfies
/// REQ-WS-001-125
inline bool vmEqBytes(std::int64_t& budgetLeft, const VmValue& a,
    const VmValue& c)
{
    if (a.bytesVal.size() != c.bytesVal.size()) {
        return false;
    }
    for (std::size_t i { 0U }; i < a.bytesVal.size(); ++i) {
        vmCharge(budgetLeft);
        if (a.bytesVal[i] != c.bytesVal[i]) {
            return false;
        }
    }
    return true;
}

/// Compare one pair of equal-tag values and push child comparisons onto stack.
/// @par Satisfies
/// REQ-WS-001-125
inline bool vmEqStep(std::int64_t& budgetLeft, const VmValue& a,
    const VmValue& c, std::vector<std::pair<const VmValue*, const VmValue*>>& stack)
{
    if (a.tag != c.tag) {
        return false;
    }
    if (a.tag <= 3) {
        return a.num == c.num;
    }
    if (a.tag == 4) {
        return a.textVal == c.textVal;
    }
    if (a.tag == 5) {
        return vmEqBytes(budgetLeft, a, c);
    }
    if (a.tag == 8) {
        if (a.num != c.num) {
            return false;
        }
        if ((static_cast<std::uint64_t>(a.num) >> 32U) != 0ULL) {
            vmCharge(budgetLeft);
            stack.emplace_back(&a.children[0U], &c.children[0U]);
        }
        return true;
    }
    if (a.children.size() != c.children.size()) {
        return false;
    }
    for (std::size_t i { 0U }; i < a.children.size(); ++i) {
        vmCharge(budgetLeft);
        stack.emplace_back(&a.children[i], &c.children[i]);
    }
    return true;
}

/// Compare two equatable values iteratively without pointer identity shortcuts.
/// @par Satisfies
/// REQ-WS-001-125
inline bool vmEq(std::int64_t& budgetLeft, const VmValue& left,
    const VmValue& right)
{
    std::vector<std::pair<const VmValue*, const VmValue*>> stack { { &left, &right } };
    while (!stack.empty()) {
        const std::pair<const VmValue*, const VmValue*> cur { stack.back() };
        stack.pop_back();
        if (!vmEqStep(budgetLeft, *cur.first, *cur.second, stack)) {
            return false;
        }
    }
    return true;
}

/// Dispatch one `UTF-16` text intrinsic call (ids 15 to 22).
/// @par Satisfies
/// REQ-WS-001-123
inline VmValue vmTextOp(std::int64_t& budgetLeft, std::uint32_t id,
    const std::vector<VmValue>& args)
{
    const std::u16string& s { args[0U].textVal };
    if (id <= 16U) {
        return VmValue { (id == 15U) ? 0 : 3, (id == 15U) ? static_cast<std::int64_t>(s.size()) : (s.empty() ? 1 : 0), 0.0, { }, { }, { } };
    }
    if (id == 17U) {
        const std::uint64_t total { static_cast<std::uint64_t>(s.size()) + static_cast<std::uint64_t>(args[1U].textVal.size()) };
        if (total > 2147483647ULL) {
            throw std::range_error("range_error");
        }
        if (total == 0ULL) {
            return args[0U];
        }
        vmChargeN(budgetLeft, total);
        return makeVmText(s + args[1U].textVal);
    }
    if (id <= 20U) {
        return vmTextMatch(budgetLeft, id, args[0U], args[1U]);
    }
    if (id == 21U) {
        const std::int64_t idx { args[1U].num };
        return ((idx < 0) || (static_cast<std::size_t>(idx) >= s.size()))
            ? vmMakeOption(false, VmValue { })
            : vmMakeOption(true, VmValue { 0, static_cast<std::int64_t>(static_cast<std::uint16_t>(s[static_cast<std::size_t>(idx)])), 0.0, { }, { }, { } });
    }
    return vmTextSlice(budgetLeft, args[0U], args[1U].num, args[2U].num);
}

} // namespace compiler
