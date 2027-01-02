#pragma once

#include "vm_exec.hpp"
#include "vm_json_parse.hpp"
#include "vm_out_json.hpp"
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <deque>
#include <map>
#include <memory>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace compiler {

/// Decode one even-length hexadecimal string into raw bytes.
/// @par Satisfies
/// REQ-WS-001-131
inline bool decodeHex(const std::string& hex, std::vector<std::uint8_t>& out)
{
    if ((hex.size() % 2U) != 0U) {
        return false;
    }
    out.clear();
    out.reserve(hex.size() / 2U);
    for (std::size_t i { 0U }; i < hex.size(); i += 2U) {
        std::uint32_t hi { 0U };
        std::uint32_t lo { 0U };
        if (!jsonHexNib(hex[i], hi) || !jsonHexNib(hex[i + 1U], lo)) {
            return false;
        }
        out.push_back(static_cast<std::uint8_t>((hi << 4U) | lo));
    }
    return true;
}

/// Decode one `JSON` text object into exact `UTF-16` code units.
/// @par Satisfies
/// REQ-WS-001-130
inline bool decodeJsonTextVal(const JsonValue& j, HostValue& out, std::string& protoErr)
{
    VmStorage storage { out.storage() };
    std::get<0>(storage) = 4;
    out = VmValue { storage };
    const StringMap<JsonValue>& fs { j.children.second };
    if (fs.contains("u16")) {
        const JsonValue& arr { fs.at("u16") };
        if (std::get<0>(arr.scalar) != 5) {
            protoErr = "u16 must be an array";
            return false;
        }
        for (const JsonValue& u : arr.children.first) {
            if ((std::get<0>(u.scalar) != 2) || (std::get<1>(u.scalar) < 0) || (std::get<1>(u.scalar) > 65535)) {
                protoErr = "u16 code unit out of range";
                out = VmValue { std::move(storage) };
                return false;
            }
            std::get<3>(storage).push_back(static_cast<char16_t>(std::get<1>(u.scalar)));
        }
        out = VmValue { std::move(storage) };
        return true;
    }
    if (!fs.contains("v") || (std::get<0>(fs.at("v").scalar) != 4)) {
        out = HostValue { VmStorage { -2, 0, 0.0, { }, { }, { } } };
        return true;
    }
    const std::string& utf8 { std::get<3>(fs.at("v").scalar) };
    std::int64_t dummy { 65536 };
    const VmValue dec { vmBytesToUtf8(dummy, makeVmBytes(std::vector<std::uint8_t>(utf8.begin(), utf8.end()))) };
    if ((static_cast<std::uint64_t>(std::get<1>(dec.storage())) >> 32U) == 0ULL) {
        protoErr = "invalid UTF-8 in JSON text";
        return false;
    }
    out = std::get<5>(dec.storage())[0U];
    return true;
}

/// Decode one tagged `JSON` numeric or boolean value into a HostValue.
/// @par Satisfies
/// REQ-WS-001-130
inline HostValue decodeJsonNumTag(const std::string& tag, const JsonValue& j)
{
    static const StringMap<int> kTagCode { { "bool", 0 }, { "int", 1 }, { "i64", 2 }, { "f64", 3 } };
    static const StringSet kNonFin { "NaN", "Infinity", "-Infinity" };
    const HostValue bad { VmStorage { -2, 0, 0.0, { }, { }, { } } };
    const JsonValue& v { j.children.second.contains("v") ? j.children.second.at("v") : j };
    const int k { std::get<0>(v.scalar) };
    const int code { kTagCode.at(tag) };
    if (code <= 1) {
        static const int kExpK[2] { 1, 2 };
        static const int kOutT[2] { 3, 0 };
        if ((static_cast<int>(code == 1) * static_cast<int>(k == 3)) != 0) {
            return HostValue { VmStorage { -1, 0, 0.0, { }, { }, { } } };
        }
        return (k == kExpK[code]) ? HostValue { VmStorage { kOutT[code], std::get<1>(v.scalar), 0.0, { }, { }, { } } } : bad;
    }
    if (code == 2) {
        const std::string s { (k == 4) ? std::get<3>(v.scalar) : "" };
        const std::size_t off { static_cast<std::size_t>(s.starts_with('-')) };
        try {
            const bool okI { (static_cast<int>(off < s.size()) * static_cast<int>(s.find_first_not_of("0123456789", off) == std::string::npos)) != 0 };
            return okI ? HostValue { VmStorage { 1, std::stoll(s), 0.0, { }, { }, { } } } : bad;
        } catch (...) {
            return HostValue { VmStorage { -1, 1, 0.0, { }, { }, { } } };
        }
    }
    if (k == 4) {
        const std::string& s { std::get<3>(v.scalar) };
        std::size_t pos { 0U };
        std::string numErr;
        const bool isGram { (static_cast<int>(!s.empty()) * static_cast<int>(scanJsonNumber(s, pos, numErr)) * static_cast<int>(pos == s.size())) != 0 };
        std::string locS { s };
        const char decPt { std::localeconv()->decimal_point[0U] };
        std::replace(locS.begin(), locS.end(), '.', decPt);
        char* endP { nullptr };
        const double dv { isGram ? std::strtod(locS.c_str(), &endP) : 0.0 };
        const int fin { static_cast<int>(isGram) * static_cast<int>(std::isfinite(dv)) };
        const double dPair[2] { 0.0, dv };
        const int sel { static_cast<int>(kNonFin.contains(s)) + (2 * static_cast<int>(isGram) * (1 + fin)) };
        const HostValue outTab[5] { bad, HostValue { VmStorage { -1, 2, 0.0, { }, { }, { } } }, HostValue { VmStorage { -1, 2, 0.0, { }, { }, { } } }, bad, HostValue { VmStorage { 2, 0, vmCanonF64(dPair[fin]), { }, { }, { } } } };
        return outTab[sel];
    }
    const int numFin { static_cast<int>(std::isfinite(std::get<2>(v.scalar))) };
    const double nPair[2] { 0.0, std::get<2>(v.scalar) };
    const int numIdx { (static_cast<int>(k == 2) + static_cast<int>(k == 3)) * (1 + numFin) };
    const HostValue numTab[3] { bad, HostValue { VmStorage { -1, 2, 0.0, { }, { }, { } } }, HostValue { VmStorage { 2, 0, vmCanonF64(nPair[numFin]), { }, { }, { } } } };
    return numTab[numIdx];
}

/// Push one list or map `JSON` object onto the iterative decoder worklist.
/// @par Satisfies
/// REQ-WS-001-130
inline void pushJsonSeqOrMap(const std::string& tag, const std::string& exp, const StringMap<JsonValue>& fs, std::vector<std::tuple<const JsonValue*, std::string, bool, int, std::size_t, std::u16string>>& work)
{
    if (tag == "list") {
        const JsonValue& arrV { (fs.contains("v") && (std::get<0>(fs.at("v").scalar) == 5)) ? fs.at("v") : throw std::runtime_error("invalid_data") };
        const std::string elem { exp.starts_with("[") ? exp.substr(1U, exp.size() - 2U) : "" };
        work.emplace_back(nullptr, "", true, 6, arrV.children.first.size(), u"");
        for (std::size_t i { arrV.children.first.size() }; i > 0U; --i) {
            work.emplace_back(&arrV.children.first[i - 1U], elem, false, 0, 0U, u"");
        }
        return;
    }
    const JsonValue& entV { (fs.contains("entries") && (std::get<0>(fs.at("entries").scalar) == 5)) ? fs.at("entries") : throw std::runtime_error("invalid_data") };
    const std::pair<std::string, std::string> pr { exp.starts_with("Map<") ? vmSplitPair(exp.substr(4U, exp.size() - 5U)) : std::pair<std::string, std::string> { "", "" } };
    work.emplace_back(nullptr, "", true, 9, entV.children.first.size() * 2U, u"");
    for (std::size_t i { entV.children.first.size() }; i > 0U; --i) {
        const JsonValue& e { entV.children.first[i - 1U] };
        if ((std::get<0>(e.scalar) != 5) || (e.children.first.size() != 2U)) {
            throw std::runtime_error("invalid_data");
        }
        work.emplace_back(&e.children.first[1U], pr.second, false, 0, 0U, u"");
        work.emplace_back(&e.children.first[0U], pr.first, false, 0, 0U, u"");
    }
}

/// Push one record `JSON` object onto the iterative decoder worklist.
/// @par Satisfies
/// REQ-WS-001-130
inline bool pushJsonRecord(const BcModule& mod, const std::pair<const JsonValue*, std::string>& node, std::vector<std::tuple<const JsonValue*, std::string, bool, int, std::size_t, std::u16string>>& work, std::string& protoErr)
{
    const StringMap<JsonValue>& fs { node.first->children.second };
    StringMap<const JsonValue*> written;
    for (const JsonValue& f : ((fs.contains("fields") && (std::get<0>(fs.at("fields").scalar) == 5)) ? fs.at("fields").children.first : throw std::runtime_error("invalid_data"))) {
        if ((std::get<0>(f.scalar) != 5) || (f.children.first.size() != 2U) || (std::get<0>(f.children.first[0U].scalar) != 4)) {
            protoErr = "malformed record field pair";
            return false;
        }
        if (!written.emplace(std::get<3>(f.children.first[0U].scalar), &f.children.first[1U]).second) {
            protoErr = "duplicate record field";
            return false;
        }
    }
    const std::tuple<std::uint8_t, std::string, std::vector<std::pair<std::string, std::uint32_t>>>* d { vmFindTypeDecl(mod, node.second) };
    if ((d == nullptr) || (written.size() != std::get<2>(*d).size())) {
        throw std::runtime_error("invalid_data");
    }
    work.emplace_back(nullptr, "", true, 7, std::get<2>(*d).size(), u"");
    for (std::size_t i { std::get<2>(*d).size() }; i > 0U; --i) {
        const std::pair<std::string, std::uint32_t>& fld { std::get<2>(*d)[i - 1U] };
        if (!written.contains(fld.first)) {
            throw std::runtime_error("invalid_data");
        }
        work.emplace_back(written.at(fld.first), mod.types[fld.second].first, false, 0, 0U, u"");
    }
    return true;
}

/// Push one record, union, or capability `JSON` object onto the worklist.
/// @par Satisfies
/// REQ-WS-001-130
inline bool pushJsonRecordOrUnion(const BcModule& mod, const std::pair<const JsonValue*, std::string>& node, std::vector<std::tuple<const JsonValue*, std::string, bool, int, std::size_t, std::u16string>>& work, std::vector<HostValue>& vals, std::string& protoErr)
{
    const StringMap<JsonValue>& fs { node.first->children.second };
    const std::string& tag { std::get<3>(fs.at("t").scalar) };
    if (tag == "record") {
        return pushJsonRecord(mod, node, work, protoErr);
    }
    if (tag == "cap") {
        if (!fs.contains("id") || (std::get<0>(fs.at("id").scalar) != 4)) {
            protoErr = "capability requires id";
            return false;
        }
        const std::string& id { std::get<3>(fs.at("id").scalar) };
        vals.push_back(HostValue { VmStorage { 10, 0, 0.0, std::u16string(id.begin(), id.end()), { }, { } } });
        return true;
    }
    const std::string& vt { ((tag == "union") && fs.contains("tag") && (std::get<0>(fs.at("tag").scalar) == 4)) ? std::get<3>(fs.at("tag").scalar) : throw std::runtime_error("invalid_data") };
    const std::u16string vtu(vt.begin(), vt.end());
    if (!fs.contains("value")) {
        vals.push_back(HostValue { VmStorage { 8, 0, 0.0, vtu, { }, { } } });
        return true;
    }
    const std::string& exp { node.second };
    std::string pT;
    if (!exp.empty()) {
        try {
            pT = std::get<2>(vmResolveUnionTag(mod, exp, HostValue { VmStorage { 8, 0, 0.0, vtu, { }, { } } }));
        } catch (...) {
            pT.clear();
        }
    }
    work.emplace_back(nullptr, "", true, 8, 1U, vtu);
    work.emplace_back(&fs.at("value"), pT, false, 0, 0U, u"");
    return true;
}

/// Decode one tagged byte sequence and its boundary flag.
/// @par Satisfies
/// REQ-WS-001-130
inline bool decodeJsonBytes(const JsonValue& j, HostValue& out, std::string& protoErr)
{
    if (!j.children.second.contains("hex") || (std::get<0>(j.children.second.at("hex").scalar) != 4)) {
        out = HostValue { VmStorage { -2, 0, 0.0, { }, { }, { } } };
        return true;
    }
    std::vector<std::uint8_t> bytes;
    if (!decodeHex(std::get<3>(j.children.second.at("hex").scalar), bytes)) {
        protoErr = "invalid hex bytes";
        return false;
    }
    const std::int64_t flags { static_cast<std::int64_t>(j.children.second.contains("extra_keys")) };
    out = HostValue { VmStorage { 5, flags, 0.0, { }, std::move(bytes), { } } };
    return true;
}

/// Decode one tagged `JSON` value iteratively into a HostValue.
/// @par Satisfies
/// REQ-WS-001-130
inline bool decodeHostJson(const JsonValue& root, const BcModule& mod, const std::string& expectedType, HostValue& out, std::string& protoErr)
{
    static const StringSet kNumTags { "int", "i64", "f64", "bool" };
    std::vector<std::tuple<const JsonValue*, std::string, bool, int, std::size_t, std::u16string>> work { { &root, expectedType, false, 0, 0U, u"" } };
    std::vector<HostValue> vals;
    while (!work.empty()) {
        const std::tuple<const JsonValue*, std::string, bool, int, std::size_t, std::u16string> item { work.back() };
        work.pop_back();
        if (std::get<2>(item)) {
            const std::size_t base { vals.size() - std::get<4>(item) };
            const std::int64_t flag { static_cast<std::int64_t>(static_cast<std::uint64_t>(static_cast<int>(std::get<3>(item) == 8) * static_cast<int>(std::get<4>(item) != 0U)) << 32U) };
            VmStorage st { std::get<3>(item), flag, 0.0, std::get<5>(item), { }, { } };
            std::get<5>(st).assign(vals.begin() + static_cast<std::ptrdiff_t>(base), vals.end());
            vals.resize(base);
            vals.push_back(HostValue { std::move(st) });
            continue;
        }
        const std::size_t mark { work.size() };
        try {
            const JsonValue& j { (std::get<0>(std::get<0>(item)->scalar) == 6) ? *std::get<0>(item) : throw std::runtime_error("invalid_data") };
            static const std::string kNoTag;
            const JsonValue& tObj { j.children.second.at("t") };
            const std::string* const tagP[2] { &kNoTag, &std::get<3>(tObj.scalar) };
            const std::string& tag { *tagP[static_cast<int>(std::get<0>(tObj.scalar) == 4)] };
            HostValue leaf;
            if (kNumTags.contains(tag)) {
                vals.push_back(decodeJsonNumTag(tag, j));
            } else if ((tag == "text") ? !decodeJsonTextVal(j, leaf, protoErr) : ((tag == "bytes") && !decodeJsonBytes(j, leaf, protoErr))) {
                return false;
            } else if ((static_cast<int>(tag == "text") + static_cast<int>(tag == "bytes")) != 0) {
                vals.push_back(std::move(leaf));
            } else if ((static_cast<int>(tag == "list") + static_cast<int>(tag == "map")) != 0) {
                pushJsonSeqOrMap(tag, std::get<1>(item), j.children.second, work);
            } else if (!pushJsonRecordOrUnion(mod, { &j, std::get<1>(item) }, work, vals, protoErr)) {
                return false;
            } else {
                // Composite children pushed onto worklist.
            }
        } catch (const std::exception&) {
            work.resize(mark);
            vals.push_back(HostValue { VmStorage { -2, 0, 0.0, { }, { }, { } } });
        }
    }
    out = std::move(vals.back());
    return true;
}

/// Map each call capability identifier to its declared interface type name.
/// @par Satisfies
/// REQ-WS-001-131
inline StringMap<std::string> vmCallCapTypes(const BcModule& mod, std::size_t fnIdx, const std::vector<HostValue>& args)
{
    StringMap<std::string> capTypes;
    const std::vector<std::pair<std::uint32_t, std::uint8_t>>& params { std::get<3>(mod.funcs[fnIdx]) };
    for (std::size_t a { 0U }; (a < params.size()) && (a < args.size()); ++a) {
        if ((params[a].second != 0U) && (std::get<0>(args[a].storage()) == 10) && (params[a].first < mod.schema.second.size())) {
            const std::u16string& raw { std::get<3>(args[a].storage()) };
            capTypes[std::string(raw.begin(), raw.end())] = mod.schema.second[params[a].first].first;
        }
    }
    return capTypes;
}

/// Find the declared operation behind one transcript capability identifier and operation name.
/// @par Satisfies
/// REQ-WS-001-131
inline const std::tuple<std::string, std::vector<std::uint32_t>, std::uint32_t>* vmTranscriptOp(const BcModule& mod, const StringMap<std::string>& capTypes, const std::string& capId, const std::string& opName)
{
    const StringMap<std::string>::const_iterator it { capTypes.find(capId) };
    if (it == capTypes.end()) {
        return nullptr;
    }
    for (const std::pair<std::string, std::vector<std::tuple<std::string, std::vector<std::uint32_t>, std::uint32_t>>>& cap : mod.schema.second) {
        if (cap.first != it->second) {
            continue;
        }
        for (const std::tuple<std::string, std::vector<std::uint32_t>, std::uint32_t>& op : cap.second) {
            if (std::get<0>(op) == opName) {
                return &op;
            }
        }
    }
    return nullptr;
}

/// Encode one VmOutcome record into canonical `JSON` output under declared types.
/// @par Satisfies
/// REQ-WS-001-130
inline std::string encodeOutcomeJson(const BcModule& mod, std::size_t fnIdx, const std::vector<HostValue>& args, const VmOutcome& out)
{
    const std::string resultType { mod.types[std::get<1>(mod.funcs[fnIdx])].first };
    const StringMap<std::string> capTypes { vmCallCapTypes(mod, fnIdx, args) };
    std::string s { std::get<0>(out.result) ? ("{\"status\":\"ok\",\"value\":" + encodeHostJson(mod, resultType, std::get<2>(out.result)))
                                            : ("{\"status\":\"error\",\"category\":" + formatJsonStr(std::get<1>(out.result))) };
    s += ",\"budget_used\":" + std::to_string(std::get<3>(out.result)) + ",\"transcript\":[";
    for (std::size_t i { 0U }; i < out.transcript.size(); ++i) {
        const std::tuple<std::string, std::string, std::vector<HostValue>, std::string, HostValue>& tr { out.transcript[i] };
        const std::tuple<std::string, std::vector<std::uint32_t>, std::uint32_t>* op { vmTranscriptOp(mod, capTypes, std::get<0>(tr), std::get<1>(tr)) };
        s += ((i != 0U) ? "," : "") + std::string("{\"cap\":") + formatJsonStr(std::get<0>(tr)) + ",\"op\":" + formatJsonStr(std::get<1>(tr)) + ",\"args\":[";
        for (std::size_t j { 0U }; j < std::get<2>(tr).size(); ++j) {
            const std::string aT { ((op != nullptr) && (j < std::get<1>(*op).size())) ? mod.types[std::get<1>(*op)[j]].first : "" };
            s += ((j != 0U) ? "," : "") + encodeHostJson(mod, aT, std::get<2>(tr)[j]);
        }
        const std::string rT { (op != nullptr) ? mod.types[std::get<2>(*op)].first : "" };
        s += "],\"outcome\":" + formatJsonStr(std::get<3>(tr)) + ",\"value\":" + encodeHostJson(mod, rT, std::get<4>(tr)) + "}";
    }
    return s + "]}";
}

/// Construct one scripted host capability handler from its `JSON` object.
/// @par Satisfies
/// REQ-WS-001-131
inline bool buildScriptedCap(const std::pair<const JsonValue&, std::uint32_t>& capSpec, const BcModule& mod, const std::pair<VmInstance*, bool*>& vmState, HostCap& capOut, std::string& err)
{
    std::vector<std::tuple<std::string, bool, bool>> ops;
    StringMap<std::deque<JsonValue>> queues;
    StringMap<std::string> retTypes;
    for (std::size_t i { 0U }; i < ((capSpec.second < mod.schema.second.size()) ? mod.schema.second[capSpec.second].second.size() : 0U); ++i)
        retTypes[std::get<0>(mod.schema.second[capSpec.second].second[i])] = mod.types[std::get<2>(mod.schema.second[capSpec.second].second[i])].first;
    for (const std::pair<const std::string, JsonValue>& ent : capSpec.first.children.second.at("ops").children.second) {
        if (std::get<0>(ent.second.scalar) != 5) {
            err = "scripted op queue must be an array";
            return false;
        }
        ops.emplace_back(ent.first, true, true);
        queues[ent.first].assign(ent.second.children.first.begin(), ent.second.children.first.end());
    }
    std::shared_ptr<std::pair<StringMap<std::deque<JsonValue>>, StringMap<std::string>>> shared { std::make_shared<std::pair<StringMap<std::deque<JsonValue>>, StringMap<std::string>>>(std::move(queues), std::move(retTypes)) };
    capOut.meta = { std::get<3>(capSpec.first.children.second.at("id").scalar), true, std::move(ops) };
    capOut.cb = [shared, vmState, &mod](const std::string& opName, const std::vector<HostValue>&) -> HostValue {
        *vmState.second = true;
        std::deque<JsonValue>& q { shared->first[opName] };
        if (q.empty())
            throw std::runtime_error("queue_exhausted");
        const JsonValue step { q.front() };
        q.pop_front();
        const StringMap<JsonValue>& sfs { step.children.second };
        const int isObj { static_cast<int>(std::get<0>(step.scalar) == 6) };
        if (sfs.contains("trap")) {
            const JsonValue& tv { sfs.at("trap") };
            *vmState.second = (isObj * ((static_cast<int>(std::get<0>(tv.scalar) == 1) * static_cast<int>(std::get<1>(tv.scalar) != 0)) + (static_cast<int>(std::get<0>(tv.scalar) == 4) * static_cast<int>(!std::get<3>(tv.scalar).empty())))) == 0;
            throw std::runtime_error("trap");
        }
        const JsonValue* src { sfs.contains("reenter") ? &sfs.at("reenter") : &step };
        if (src != &step) {
            const StringMap<JsonValue>& rfs { src->children.second };
            if ((static_cast<int>(isObj == 0) + static_cast<int>(std::get<0>(src->scalar) != 6) + static_cast<int>(std::get<0>(rfs.at("fn").scalar) != 4) + static_cast<int>(std::get<0>(rfs.at("swallow").scalar) != 1)) != 0)
                throw std::runtime_error("bad_script");
            *vmState.second = false;
            const VmOutcome reOut { vmState.first->invoke(std::get<3>(rfs.at("fn").scalar), { }) };
            if ((static_cast<int>(std::get<1>(rfs.at("swallow").scalar) == 0) + static_cast<int>(std::get<3>(reOut.result) < 0)) != 0)
                throw std::runtime_error("reenter");
        }
        *vmState.second = true;
        HostValue res;
        std::string pe;
        const char* const kKeys[2] { "ok", "fallback" };
        *vmState.second = (isObj * static_cast<int>(decodeHostJson(src->children.second.at(kKeys[src != &step]), mod, shared->second[opName], res, pe))) == 0;
        return *vmState.second ? throw std::runtime_error("bad_script") : res;
    };
    return true;
}

/// Decode positional call arguments and build any scripted capability maps.
/// @par Satisfies
/// REQ-WS-001-131
inline bool decodeJsonCallArgs(const BcModule& mod, std::pair<std::size_t, const std::vector<JsonValue>&> callArgs, const std::pair<VmInstance*, bool*>& vmState, std::pair<std::vector<HostValue>, StringMap<HostCap>>& out, std::string& err)
{
    const std::vector<std::pair<std::uint32_t, std::uint8_t>>& params { std::get<3>(mod.funcs[callArgs.first]) };
    const std::vector<JsonValue>& rawArgs { callArgs.second };
    for (std::size_t a { 0U }; a < rawArgs.size(); ++a) {
        const bool isCap { (a < params.size()) && (params[a].second != 0U) };
        const std::string exp { ((a < params.size()) && (!isCap)) ? mod.types[params[a].first].first : "" };
        HostValue hv;
        if (!decodeHostJson(rawArgs[a], mod, exp, hv, err)) {
            return false;
        }
        const StringMap<JsonValue>& afs { rawArgs[a].children.second };
        if ((std::get<0>(hv.storage()) == 10) && afs.contains("ops") && (std::get<0>(afs.at("ops").scalar) == 6)) {
            HostCap hc;
            const std::uint32_t capIdx { isCap ? params[a].first : 0xFFFFFFFFU };
            if (!buildScriptedCap({ rawArgs[a], capIdx }, mod, vmState, hc, err)) {
                return false;
            }
            out.second[std::get<0>(hc.meta)] = std::move(hc);
        }
        out.first.push_back(std::move(hv));
    }
    return true;
}

/// Find one declared export and validate its call argument container.
/// @par Satisfies
/// REQ-WS-001-131
inline const std::string* findJsonFunction(const BcModule& mod, const StringMap<JsonValue>& cfs, std::size_t& fnIdx, std::string& err)
{
    if (std::get<0>(cfs.at("fn").scalar) != 4) {
        err = "malformed call envelope";
        return nullptr;
    }
    const std::string& fnName { std::get<3>(cfs.at("fn").scalar) };
    fnIdx = 0U;
    while ((fnIdx < mod.funcs.size()) && (std::get<0>(mod.funcs[fnIdx]) != fnName)) {
        fnIdx += 1U;
    }
    if ((fnIdx == mod.funcs.size()) || (std::get<0>(cfs.at("args").scalar) != 5)) {
        err = "unknown export name";
        return nullptr;
    }
    return &std::get<0>(mod.funcs[fnIdx]);
}

/// Check argument count before decoding any argument payload.
/// @par Satisfies
/// REQ-WS-001-131
inline bool execJsonArity(const BcModule& mod, std::size_t fnIdx, const std::vector<JsonValue>& rawArgs, VmInstance& vm, std::string& outEntry)
{
    if (rawArgs.size() == std::get<3>(mod.funcs[fnIdx]).size()) {
        return false;
    }
    const std::vector<HostValue> args(rawArgs.size());
    const VmOutcome res { vm.invoke(std::get<0>(mod.funcs[fnIdx]), args) };
    outEntry = encodeOutcomeJson(mod, fnIdx, args, res);
    return true;
}

/// Execute one single `JSON` call record against a virtual machine instance.
/// @par Satisfies
/// REQ-WS-001-131
inline int execJsonCall(const BcModule& mod, VmInstance& vm, const JsonValue& call, std::string& outEntry, std::string& err)
{
    const StringMap<JsonValue>& cfs { call.children.second };
    if ((std::get<0>(call.scalar) != 6) || !cfs.contains("fn") || !cfs.contains("args")) {
        err = "malformed call envelope";
        return 1;
    }
    std::size_t fnIdx { 0U };
    const std::string* fnName { findJsonFunction(mod, cfs, fnIdx, err) };
    if (fnName == nullptr) {
        return 1;
    }
    const std::vector<JsonValue>& rawArgs { cfs.at("args").children.first };
    if (execJsonArity(mod, fnIdx, rawArgs, vm, outEntry)) {
        return 0;
    }
    std::pair<std::vector<HostValue>, StringMap<HostCap>> parsed;
    bool exh { false };
    try {
        if (!decodeJsonCallArgs(mod, { fnIdx, rawArgs }, { &vm, &exh }, parsed, err)) {
            return 1;
        }
    } catch (const std::range_error&) {
        outEntry = encodeOutcomeJson(mod, fnIdx, parsed.first, VmOutcome { { false, "range_error", HostValue { }, 0 }, { } });
        return 0;
    } catch (const std::exception&) {
        outEntry = encodeOutcomeJson(mod, fnIdx, parsed.first, VmOutcome { { false, "invalid_data", HostValue { }, 0 }, { } });
        return 0;
    }
    const VmOutcome res { vm.invoke(*fnName, parsed.first, parsed.second) };
    if (exh) {
        err = "exhausted scripted capability queue";
        return 1;
    }
    outEntry = encodeOutcomeJson(mod, fnIdx, parsed.first, res);
    return 0;
}

/// Execute one `JSON` call batch against a verified bytecode module.
/// @par Satisfies
/// REQ-WS-001-131
inline int runJsonBatch(const BcModule& mod, const JsonValue& callsVal, std::string& outJson, std::string& err)
{
    if (std::get<0>(callsVal.scalar) != 5) {
        err = "calls must be an array";
        return 1;
    }
    VmInstance vm(mod);
    std::string outcomes { "{\"outcomes\":[" };
    for (std::size_t i { 0U }; i < callsVal.children.first.size(); ++i) {
        std::string entry;
        if (execJsonCall(mod, vm, callsVal.children.first[i], entry, err) != 0) {
            return 1;
        }
        outcomes += ((i != 0U) ? "," : "") + entry;
    }
    outJson = outcomes + "]}\n";
    return 0;
}

/// Run a bytecode stream envelope directly through the verified runner.
/// @par Satisfies
/// REQ-WS-001-131
inline int runVmStdio(const std::string& inputJson, bool isSourceMode, bool isEnvelope, std::string& outJson, std::string& err)
{
    (void)isSourceMode;
    JsonValue root;
    if (!parseJson(inputJson, root, err)) {
        return 1;
    }
    const StringMap<JsonValue>& rfs { root.children.second };
    std::vector<std::uint8_t> raw;
    BcModule mod;
    if ((!isEnvelope) || (std::get<0>(root.scalar) != 6) || !rfs.contains("bc_hex") || !rfs.contains("calls") || (std::get<0>(rfs.at("bc_hex").scalar) != 4)) {
        err = "missing bc_hex or calls in envelope";
        return 1;
    }
    if (!decodeHex(std::get<3>(rfs.at("bc_hex").scalar), raw)) {
        err = "invalid bc_hex";
        return 1;
    }
    return (decodeBytecodeModule(std::string(raw.begin(), raw.end()), mod, err) && verifyBytecodeModule(mod, err)) ? runJsonBatch(mod, rfs.at("calls"), outJson, err) : 1;
}

} // namespace compiler
