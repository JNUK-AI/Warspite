#pragma once

#include "vm_exec.hpp"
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

/// Represent one parsed `JSON` value inside the iterative request parser.
/// @par Satisfies
/// REQ-WS-001-129
struct JsonValue final {
    /// Kind code, signed 64-bit payload, floating-point value, and string text.
    /// @par Satisfies
    /// REQ-WS-001-129
    std::tuple<int, std::int64_t, double, std::string> scalar { 0, 0, 0.0, "" };
    /// Array elements and object key-value entries.
    /// @par Satisfies
    /// REQ-WS-001-129
    std::pair<std::vector<JsonValue>, std::map<std::string, JsonValue>> children;
};

/// Convert one hexadecimal character into a nibble value 0 to 15.
/// @par Satisfies
/// REQ-WS-001-131
inline bool jsonHexNib(char ch, std::uint32_t& out)
{
    static const std::string kHex { "0123456789abcdefABCDEF" };
    const std::size_t p { kHex.find(ch) };
    if (p == std::string::npos) {
        return false;
    }
    out = static_cast<std::uint32_t>((p >= 16U) ? (p - 6U) : p);
    return true;
}

/// Skip ASCII `JSON` whitespace characters starting at pos.
/// @par Satisfies
/// REQ-WS-001-129
inline void skipJsonWs(const std::string& src, std::size_t& pos)
{
    static const std::string kWs { " \n\r\t" };
    while ((pos < src.size()) && (kWs.find(src[pos]) != std::string::npos)) {
        pos += 1U;
    }
}

/// Append one decoded `JSON` escape sequence starting after backslash.
/// @par Satisfies
/// REQ-WS-001-129
inline bool jsonDecodeEsc(const std::string& src, std::size_t& pos, std::string& out, std::string& err)
{
    static const std::map<char, char> kEsc { { '"', '"' }, { '\\', '\\' }, { '/', '/' }, { 'n', '\n' }, { 'r', '\r' }, { 't', '\t' }, { 'b', '\b' }, { 'f', '\f' } };
    if (pos >= src.size()) {
        err = "truncated escape";
        return false;
    }
    const char esc { src[pos++] };
    if (kEsc.contains(esc)) {
        out.push_back(kEsc.at(esc));
        return true;
    }
    if ((esc != 'u') || ((src.size() - pos) < 4U)) {
        err = "invalid escape sequence";
        return false;
    }
    std::uint32_t cp { 0U };
    for (std::size_t k { 0U }; k < 4U; ++k) {
        std::uint32_t d { 0U };
        if (!jsonHexNib(src[pos + k], d)) {
            err = "invalid unicode escape";
            return false;
        }
        cp = (cp << 4U) | d;
    }
    pos += 4U;
    std::vector<std::uint8_t> utf8;
    vmPushUtf8Cp(utf8, cp);
    out.append(utf8.begin(), utf8.end());
    return true;
}

/// Parse one `JSON` string literal starting at pos into out.
/// @par Satisfies
/// REQ-WS-001-129
inline bool parseJsonString(const std::string& src, std::size_t& pos, std::string& out, std::string& err)
{
    if ((pos >= src.size()) || (src[pos] != '"')) {
        err = "expected string";
        return false;
    }
    pos += 1U;
    out.clear();
    while (pos < src.size()) {
        const unsigned char c { static_cast<unsigned char>(src[pos++]) };
        if (c == '"') {
            return true;
        }
        if (c < 0x20U) {
            err = "unescaped control character";
            return false;
        }
        if (c == '\\') {
            if (!jsonDecodeEsc(src, pos, out, err)) {
                return false;
            }
            continue;
        }
        out.push_back(static_cast<char>(c));
    }
    err = "unterminated string";
    return false;
}

/// Parse one scalar `JSON` number, string, boolean, or null token.
/// @par Satisfies
/// REQ-WS-001-129
inline bool parseJsonScalar(const std::string& src, std::size_t& pos, JsonValue& val, std::string& err)
{
    const char c { src[pos] };
    if (c == '"') {
        std::get<0>(val.scalar) = 4;
        return parseJsonString(src, pos, std::get<3>(val.scalar), err);
    }
    if ((src.compare(pos, 4U, "true") == 0) || (src.compare(pos, 5U, "false") == 0) || (src.compare(pos, 4U, "null") == 0)) {
        pos += (c == 'f') ? 5U : 4U;
        val.scalar = { static_cast<int>(c != 'n'), static_cast<std::int64_t>(c == 't'), 0.0, "" };
        return true;
    }
    const std::size_t start { pos };
    while ((pos < src.size()) && (std::string("0123456789+-.eE").find(src[pos]) != std::string::npos)) {
        pos += 1U;
    }
    if (pos == start) {
        err = "invalid JSON token";
        return false;
    }
    std::string tok { src.substr(start, pos - start) };
    char* endPtr { nullptr };
    const double dv { std::strtod(tok.c_str(), &endPtr) };
    std::int64_t iv { 0 };
    int kind { 3 };
    if (tok.find_first_of(".eE") == std::string::npos) {
        try {
            iv = std::stoll(tok);
            kind = 2;
        } catch (...) {
            kind = 3;
        }
    }
    val.scalar = { kind, iv, dv, std::move(tok) };
    return true;
}

/// Read one `JSON` object key followed by a colon delimiter.
/// @par Satisfies
/// REQ-WS-001-129
inline bool readJsonKey(const std::string& src, std::size_t& pos, std::string& key, std::string& err)
{
    skipJsonWs(src, pos);
    if (!parseJsonString(src, pos, key, err)) {
        return false;
    }
    skipJsonWs(src, pos);
    if ((pos >= src.size()) || (src[pos] != ':')) {
        err = "expected colon";
        return false;
    }
    pos += 1U;
    return true;
}

/// Open one `JSON` container or scalar value for the iterative parser.
/// @par Satisfies
/// REQ-WS-001-129
inline bool stepJsonValue(std::pair<const std::string&, std::size_t&> cur, std::vector<std::tuple<JsonValue, bool, std::string>>& stack, const std::pair<JsonValue&, bool&>& out, std::string& err)
{
    if (cur.second >= cur.first.size()) {
        err = "unexpected end of JSON";
        return false;
    }
    const char c { cur.first[cur.second] };
    if ((c != '{') && (c != '[')) {
        out.second = false;
        out.first = JsonValue { };
        return parseJsonScalar(cur.first, cur.second, out.first, err);
    }
    cur.second += 1U;
    const bool isObj { c == '{' };
    JsonValue box { { isObj ? 6 : 5, 0, 0.0, "" }, { } };
    skipJsonWs(cur.first, cur.second);
    if (stack.size() >= 256U) {
        err = "JSON nesting depth limit exceeded";
        return false;
    }
    if ((cur.second < cur.first.size()) && (cur.first[cur.second] == (isObj ? '}' : ']'))) {
        cur.second += 1U;
        out.first = std::move(box);
        out.second = false;
        return true;
    }
    std::string key;
    if (isObj && !readJsonKey(cur.first, cur.second, key, err)) {
        return false;
    }
    stack.emplace_back(std::move(box), isObj, std::move(key));
    return true;
}

/// Parse one complete `JSON` document iteratively with maximum depth 256.
/// @par Satisfies
/// REQ-WS-001-129
inline bool parseJson(const std::string& src, JsonValue& root, std::string& err)
{
    std::size_t pos { 0U };
    std::vector<std::tuple<JsonValue, bool, std::string>> stack;
    bool needVal { true };
    for (;;) {
        skipJsonWs(src, pos);
        if (needVal) {
            if (!stepJsonValue({ src, pos }, stack, { root, needVal }, err)) {
                return false;
            }
            continue;
        }
        if (stack.empty()) {
            err = "trailing JSON tokens";
            return pos == src.size();
        }
        std::tuple<JsonValue, bool, std::string>& top { stack.back() };
        const bool isObj { std::get<1>(top) };
        static const char kClose[2] { ']', '}' };
        const char closeCh { kClose[static_cast<std::size_t>(isObj)] };
        if (isObj) {
            if (!std::get<0>(top).children.second.emplace(std::move(std::get<2>(top)), std::move(root)).second) {
                err = "duplicate JSON object key";
                return false;
            }
        } else {
            std::get<0>(top).children.first.push_back(std::move(root));
        }
        const char ch { src.c_str()[pos] };
        pos += static_cast<std::size_t>(ch == ',') + static_cast<std::size_t>(ch == closeCh);
        if (ch == ',') {
            needVal = true;
            if (isObj && !readJsonKey(src, pos, std::get<2>(top), err)) {
                return false;
            }
        } else if (ch == closeCh) {
            root = std::move(std::get<0>(top));
            stack.pop_back();
        } else {
            err = "expected comma or closing delimiter";
            return false;
        }
    }
}

/// Decode one even-length hexadecimal string into raw bytes.
/// @par Satisfies
/// REQ-WS-001-131
inline bool decodeHex(const std::string& hex, std::vector<std::uint8_t>& out)
{
    if ((hex.size() % 2U) != 0U) {
        return false;
    }
    out.clear();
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

/// Escape one `UTF-8` string as a canonical `JSON` string literal.
/// @par Satisfies
/// REQ-WS-001-130
inline std::string formatJsonStr(const std::string& s)
{
    static const std::map<char, const char*> kEsc { { '"', "\\\"" }, { '\\', "\\\\" }, { '\n', "\\n" }, { '\r', "\\r" }, { '\t', "\\t" } };
    std::string out { "\"" };
    for (const char ch : s) {
        if (kEsc.contains(ch)) {
            out += kEsc.at(ch);
        } else {
            out.push_back(ch);
        }
    }
    return out + "\"";
}

/// Decode one `JSON` text object into exact `UTF-16` code units.
/// @par Satisfies
/// REQ-WS-001-130
inline bool decodeJsonTextVal(const JsonValue& j, HostValue& out, std::string& protoErr)
{
    out.tag = 4;
    const std::map<std::string, JsonValue>& fs { j.children.second };
    if (fs.contains("u16")) {
        const JsonValue& arr { fs.at("u16") };
        if (std::get<0>(arr.scalar) != 5) {
            protoErr = "u16 must be an array";
            return false;
        }
        for (const JsonValue& u : arr.children.first) {
            if ((std::get<0>(u.scalar) != 2) || (std::get<1>(u.scalar) < 0) || (std::get<1>(u.scalar) > 65535)) {
                protoErr = "u16 code unit out of range";
                return false;
            }
            out.textVal.push_back(static_cast<char16_t>(std::get<1>(u.scalar)));
        }
        return true;
    }
    if (!fs.contains("v") || (std::get<0>(fs.at("v").scalar) != 4)) {
        throw std::runtime_error("invalid_data");
    }
    const std::string& utf8 { std::get<3>(fs.at("v").scalar) };
    std::int64_t dummy { 65536 };
    const VmValue dec { vmBytesToUtf8(dummy, makeVmBytes(std::vector<std::uint8_t>(utf8.begin(), utf8.end()))) };
    if ((static_cast<std::uint64_t>(dec.num) >> 32U) == 0ULL) {
        protoErr = "invalid UTF-8 in JSON text";
        return false;
    }
    out = dec.children[0U];
    return true;
}

/// Decode one tagged `JSON` numeric or boolean value into a HostValue.
/// @par Satisfies
/// REQ-WS-001-130
inline HostValue decodeJsonNumTag(const std::string& tag, const JsonValue& j)
{
    const JsonValue& v { j.children.second.at("v") };
    const int k { std::get<0>(v.scalar) };
    static const std::map<std::string, int> kTagCode { { "bool", 0 }, { "int", 1 }, { "i64", 2 }, { "f64", 3 } };
    static const std::set<std::string> kNonFin { "NaN", "Infinity", "-Infinity" };
    static const std::set<int> kF64Kinds { 2, 3 };
    const int code { kTagCode.at(tag) };
    if (code <= 1) {
        if ((static_cast<int>(code == 1) * static_cast<int>(k == 3)) != 0) {
            throw std::range_error("range_error");
        }
        const int expK[2] { 1, 2 };
        const int outT[2] { 3, 0 };
        return (k == expK[code]) ? HostValue { outT[code], std::get<1>(v.scalar), 0.0, { }, { }, { } } : throw std::runtime_error("invalid_data");
    }
    const std::string& s { std::get<3>(v.scalar) };
    if (code == 2) {
        const std::size_t off { static_cast<std::size_t>(s.c_str()[0U] == '-') };
        if ((static_cast<int>(k != 4) + static_cast<int>(off >= s.size()) + static_cast<int>(s.find_first_not_of("0123456789", off) != std::string::npos)) != 0) {
            throw std::runtime_error("invalid_data");
        }
        try {
            return HostValue { 1, std::stoll(s), 0.0, { }, { }, { } };
        } catch (...) {
            throw std::range_error("range_error");
        }
    }
    if (k == 4) {
        char* endP { nullptr };
        const double dv { kNonFin.contains(s) ? throw std::range_error("range_error") : std::strtod(s.c_str(), &endP) };
        if ((static_cast<int>(s.empty()) + static_cast<int>(*endP != '\0')) != 0) {
            throw std::runtime_error("invalid_data");
        }
        return HostValue { 2, 0, vmCanonF64(dv), { }, { }, { } };
    }
    return kF64Kinds.contains(k) ? HostValue { 2, 0, vmCanonF64(std::get<2>(v.scalar)), { }, { }, { } } : throw std::runtime_error("invalid_data");
}

/// Push one list or map `JSON` object onto the iterative decoder worklist.
/// @par Satisfies
/// REQ-WS-001-130
inline void pushJsonSeqOrMap(const std::string& tag, const std::string& exp, const std::map<std::string, JsonValue>& fs, std::vector<std::tuple<const JsonValue*, std::string, bool, int, std::size_t, std::u16string>>& work)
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
    const std::map<std::string, JsonValue>& fs { node.first->children.second };
    std::map<std::string, const JsonValue*> written;
    for (const JsonValue& f : (fs.contains("fields") ? fs.at("fields").children.first : throw std::runtime_error("invalid_data"))) {
        if ((std::get<0>(f.scalar) != 5) || (f.children.first.size() != 2U)) {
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
    const std::map<std::string, JsonValue>& fs { node.first->children.second };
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
        vals.push_back(HostValue { 10, 0, 0.0, std::u16string(id.begin(), id.end()), { }, { } });
        return true;
    }
    const std::string& vt { ((tag == "union") && fs.contains("tag")) ? std::get<3>(fs.at("tag").scalar) : throw std::runtime_error("invalid_data") };
    const std::u16string vtu(vt.begin(), vt.end());
    if (!fs.contains("value")) {
        vals.push_back(HostValue { 8, 0, 0.0, vtu, { }, { } });
        return true;
    }
    const std::string& exp { node.second };
    std::string pT;
    if (!exp.empty()) {
        try {
            pT = std::get<2>(vmResolveUnionTag(mod, exp, HostValue { 8, 0, 0.0, vtu, { }, { } }));
        } catch (...) {
            pT.clear();
        }
    }
    work.emplace_back(nullptr, "", true, 8, 1U, vtu);
    work.emplace_back(&fs.at("value"), pT, false, 0, 0U, u"");
    return true;
}

/// Push one composite HostValue onto the iterative `JSON` encoder worklist.
/// @par Satisfies
/// REQ-WS-001-130
inline void encodeHostComposite(const HostValue& v, std::string& out, std::vector<std::tuple<const HostValue*, int, std::size_t>>& work)
{
    static const char* const kHead[4] { "{\"t\":\"list\",\"v\":[", "{\"t\":\"record\",\"fields\":[", "", "{\"t\":\"map\",\"entries\":[" };
    out += kHead[v.tag - 6];
    work.emplace_back(nullptr, 2, 0U);
    const std::size_t n { (v.tag == 9) ? (v.children.size() / 2U) : v.children.size() };
    for (std::size_t i { n }; i > 0U; --i) {
        const std::size_t idx { i - 1U };
        if (v.tag == 6) {
            work.emplace_back(&v.children[idx], 0, 0U);
        } else {
            work.emplace_back(nullptr, 4, 0U);
            work.emplace_back(&v.children[(v.tag == 9) ? ((idx * 2U) + 1U) : idx], 0, 0U);
            if (v.tag == 9) {
                work.emplace_back(nullptr, 1, 0U);
                work.emplace_back(&v.children[idx * 2U], 0, 0U);
            }
            work.emplace_back(nullptr, (v.tag == 7) ? 6 : 3, idx);
        }
        if (i > 1U) {
            work.emplace_back(nullptr, 1, 0U);
        }
    }
}

/// Decode one tagged `JSON` value iteratively into a HostValue.
/// @par Satisfies
/// REQ-WS-001-130
inline bool decodeHostJson(const JsonValue& root, const BcModule& mod, const std::string& expectedType, HostValue& out, std::string& protoErr)
{
    static const std::set<std::string> kNumTags { "int", "i64", "f64", "bool" };
    static const std::set<std::string> kSeqTags { "list", "map" };
    std::vector<std::tuple<const JsonValue*, std::string, bool, int, std::size_t, std::u16string>> work { { &root, expectedType, false, 0, 0U, u"" } };
    std::vector<HostValue> vals;
    while (!work.empty()) {
        const std::tuple<const JsonValue*, std::string, bool, int, std::size_t, std::u16string> item { work.back() };
        work.pop_back();
        if (std::get<2>(item)) {
            const std::size_t base { vals.size() - std::get<4>(item) };
            const std::int64_t flag { static_cast<std::int64_t>(static_cast<std::uint64_t>((std::get<3>(item) == 8) && (std::get<4>(item) != 0U)) << 32U) };
            HostValue node { std::get<3>(item), flag, 0.0, std::get<5>(item), { }, { } };
            node.children.assign(vals.begin() + static_cast<std::ptrdiff_t>(base), vals.end());
            vals.resize(base);
            vals.push_back(std::move(node));
            continue;
        }
        const JsonValue& j { (std::get<0>(std::get<0>(item)->scalar) == 6) ? *std::get<0>(item) : throw std::runtime_error("invalid_data") };
        const std::string& tag { std::get<3>(j.children.second.at("t").scalar) };
        if (kNumTags.contains(tag)) {
            vals.push_back(decodeJsonNumTag(tag, j));
        } else if (tag == "text") {
            HostValue tv;
            if (!decodeJsonTextVal(j, tv, protoErr)) {
                return false;
            }
            vals.push_back(std::move(tv));
        } else if (tag == "bytes") {
            HostValue bv { 5, static_cast<std::int64_t>(j.children.second.contains("extra_keys")), 0.0, { }, { }, { } };
            if (!decodeHex(std::get<3>(j.children.second.at("hex").scalar), bv.bytesVal)) {
                protoErr = "invalid hex bytes";
                return false;
            }
            vals.push_back(std::move(bv));
        } else if (kSeqTags.contains(tag)) {
            pushJsonSeqOrMap(tag, std::get<1>(item), j.children.second, work);
        } else if (!pushJsonRecordOrUnion(mod, { &j, std::get<1>(item) }, work, vals, protoErr)) {
            return false;
        } else {
            // Composite children pushed onto worklist.
        }
    }
    out = std::move(vals.back());
    return true;
}

/// Encode one HostValue iteratively as a canonical tagged `JSON` string.
/// @par Satisfies
/// REQ-WS-001-130
inline std::string encodeHostJson(const HostValue& root)
{
    static const char* const kModeTok[6] { "", ",", "]}", "[", "]", "}" };
    static const char kHexDigits[] { "0123456789abcdef" };
    static const char* const kBool[2] { "false", "true" };
    static const char* const kSep[2] { "", "," };
    static const char* const kUSuf[2] { "}", ",\"value\":" };
    std::string out;
    std::vector<std::tuple<const HostValue*, int, std::size_t>> work { { &root, 0, 0U } };
    while (!work.empty()) {
        const std::tuple<const HostValue*, int, std::size_t> cur { work.back() };
        work.pop_back();
        if (std::get<1>(cur) != 0) {
            out += (std::get<1>(cur) == 6) ? ("[\"f" + std::to_string(std::get<2>(cur)) + "\",") : kModeTok[std::get<1>(cur)];
            continue;
        }
        const HostValue& v { *std::get<0>(cur) };
        if (v.tag <= 3) {
            static const char* const kPre[4] { "{\"t\":\"int\",\"v\":", "{\"t\":\"i64\",\"v\":\"", "{\"t\":\"f64\",\"v\":", "{\"t\":\"bool\",\"v\":" };
            static const char* const kSuf[4] { "}", "\"}", "}", "}" };
            const std::string body[4] { std::to_string(v.num), std::to_string(v.num), std::to_string(v.f64Val), kBool[static_cast<std::size_t>(v.num != 0)] };
            out += kPre[v.tag] + body[v.tag] + kSuf[v.tag];
        } else if (v.tag == 4) {
            out += "{\"t\":\"text\",\"u16\":[";
            for (std::size_t i { 0U }; i < v.textVal.size(); ++i) {
                out += kSep[static_cast<std::size_t>(i != 0U)] + std::to_string(static_cast<std::uint16_t>(v.textVal[i]));
            }
            out += "]}";
        } else if (v.tag == 5) {
            out += "{\"t\":\"bytes\",\"hex\":\"";
            for (const std::uint8_t byte : v.bytesVal) {
                out.push_back(kHexDigits[(static_cast<std::uint32_t>(byte) >> 4U) & 0x0FU]);
                out.push_back(kHexDigits[static_cast<std::uint32_t>(byte) & 0x0FU]);
            }
            out += "\"}";
        } else if (v.tag == 8) {
            const bool hp { (static_cast<std::uint64_t>(v.num) >> 32U) != 0ULL };
            out += "{\"t\":\"union\",\"tag\":" + formatJsonStr(std::string(v.textVal.begin(), v.textVal.end())) + kUSuf[static_cast<std::size_t>(hp)];
            if (hp) {
                work.emplace_back(nullptr, 5, 0U);
                work.emplace_back(&v.children[0U], 0, 0U);
            }
        } else {
            encodeHostComposite(v, out, work);
        }
    }
    return out;
}

/// Encode one VmOutcome record into canonical `JSON` output.
/// @par Satisfies
/// REQ-WS-001-130
inline std::string encodeOutcomeJson(const VmOutcome& out)
{
    std::string s { std::get<0>(out.result) ? ("{\"status\":\"ok\",\"value\":" + encodeHostJson(std::get<2>(out.result)))
                                            : ("{\"status\":\"error\",\"category\":" + formatJsonStr(std::get<1>(out.result))) };
    s += ",\"budget_used\":" + std::to_string(std::get<3>(out.result)) + ",\"transcript\":[";
    for (std::size_t i { 0U }; i < out.transcript.size(); ++i) {
        const std::tuple<std::string, std::string, std::vector<HostValue>, std::string, HostValue>& tr { out.transcript[i] };
        s += ((i != 0U) ? "," : "") + std::string("{\"cap\":") + formatJsonStr(std::get<0>(tr)) + ",\"op\":" + formatJsonStr(std::get<1>(tr)) + ",\"args\":[";
        for (std::size_t j { 0U }; j < std::get<2>(tr).size(); ++j) {
            s += ((j != 0U) ? "," : "") + encodeHostJson(std::get<2>(tr)[j]);
        }
        s += "],\"outcome\":" + formatJsonStr(std::get<3>(tr)) + ",\"value\":" + encodeHostJson(std::get<4>(tr)) + "}";
    }
    return s + "]}";
}

/// Construct one scripted host capability handler from its `JSON` object.
/// @par Satisfies
/// REQ-WS-001-131
inline bool buildScriptedCap(const JsonValue& ja, const BcModule& mod, const std::pair<VmInstance*, bool*>& vmState, HostCap& capOut, std::string& err)
{
    std::vector<std::tuple<std::string, bool, bool>> ops;
    std::map<std::string, std::deque<JsonValue>> queues;
    for (const std::pair<const std::string, JsonValue>& ent : ja.children.second.at("ops").children.second) {
        if (std::get<0>(ent.second.scalar) != 5) {
            err = "scripted op queue must be an array";
            return false;
        }
        ops.emplace_back(ent.first, true, true);
        queues[ent.first].assign(ent.second.children.first.begin(), ent.second.children.first.end());
    }
    std::shared_ptr<std::map<std::string, std::deque<JsonValue>>> sharedQ { std::make_shared<std::map<std::string, std::deque<JsonValue>>>(std::move(queues)) };
    capOut.meta = { std::get<3>(ja.children.second.at("id").scalar), true, std::move(ops) };
    capOut.cb = [sharedQ, vmState, &mod](const std::string& opName, const std::vector<HostValue>&) -> HostValue {
        std::deque<JsonValue>& q { (*sharedQ)[opName] };
        if (q.empty()) {
            *vmState.second = true;
            throw std::runtime_error("queue_exhausted");
        }
        const JsonValue step { q.front() };
        q.pop_front();
        if (step.children.second.contains("trap")) {
            throw std::runtime_error("trap");
        }
        HostValue res;
        std::string pe;
        if (step.children.second.contains("reenter")) {
            const std::map<std::string, JsonValue>& rfs { step.children.second.at("reenter").children.second };
            (void)vmState.first->invoke(std::get<3>(rfs.at("fn").scalar), { });
            const bool sw { rfs.contains("swallow") && (std::get<1>(rfs.at("swallow").scalar) != 0) };
            if (!sw || !decodeHostJson(rfs.at("fallback"), mod, "", res, pe)) {
                throw std::runtime_error("reenter");
            }
            return res;
        }
        if (!step.children.second.contains("ok") || !decodeHostJson(step.children.second.at("ok"), mod, "", res, pe)) {
            throw std::runtime_error("bad_script");
        }
        return res;
    };
    return true;
}

/// Decode positional call arguments and build any scripted capability maps.
/// @par Satisfies
/// REQ-WS-001-131
inline bool decodeJsonCallArgs(const BcModule& mod, std::pair<std::size_t, const std::vector<JsonValue>&> callArgs, const std::pair<VmInstance*, bool*>& vmState, std::pair<std::vector<HostValue>, std::map<std::string, HostCap>>& out, std::string& err)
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
        const std::map<std::string, JsonValue>& afs { rawArgs[a].children.second };
        if ((hv.tag == 10) && afs.contains("ops") && (std::get<0>(afs.at("ops").scalar) == 6)) {
            HostCap hc;
            if (!buildScriptedCap(rawArgs[a], mod, vmState, hc, err)) {
                return false;
            }
            out.second[std::get<0>(hc.meta)] = std::move(hc);
        }
        out.first.push_back(std::move(hv));
    }
    return true;
}

/// Execute one single `JSON` call record against a virtual machine instance.
/// @par Satisfies
/// REQ-WS-001-131
inline int execJsonCall(const BcModule& mod, VmInstance& vm, const JsonValue& call, std::string& outEntry, std::string& err)
{
    const std::map<std::string, JsonValue>& cfs { call.children.second };
    if ((std::get<0>(call.scalar) != 6) || !cfs.contains("fn") || !cfs.contains("args")) {
        err = "malformed call envelope";
        return 1;
    }
    const std::string& fnName { std::get<3>(cfs.at("fn").scalar) };
    std::size_t fnIdx { 0U };
    while ((fnIdx < mod.funcs.size()) && (std::get<0>(mod.funcs[fnIdx]) != fnName)) {
        fnIdx += 1U;
    }
    if ((fnIdx == mod.funcs.size()) || (std::get<0>(cfs.at("args").scalar) != 5)) {
        err = "unknown export name";
        return 1;
    }
    std::pair<std::vector<HostValue>, std::map<std::string, HostCap>> parsed;
    bool exh { false };
    try {
        if (!decodeJsonCallArgs(mod, { fnIdx, cfs.at("args").children.first }, { &vm, &exh }, parsed, err)) {
            return 1;
        }
    } catch (const std::range_error&) {
        outEntry = encodeOutcomeJson(VmOutcome { { false, "range_error", HostValue { }, 0 }, { } });
        return 0;
    } catch (const std::exception&) {
        outEntry = encodeOutcomeJson(VmOutcome { { false, "invalid_data", HostValue { }, 0 }, { } });
        return 0;
    }
    const VmOutcome res { vm.invoke(fnName, parsed.first, parsed.second) };
    if (exh) {
        err = "exhausted scripted capability queue";
        return 1;
    }
    outEntry = encodeOutcomeJson(res);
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
    const std::map<std::string, JsonValue>& rfs { root.children.second };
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
