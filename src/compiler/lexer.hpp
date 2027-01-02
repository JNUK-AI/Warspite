#pragma once

#include <algorithm>
#include <array>
#include <bit>
#include <cerrno>
#include <charconv>
#include <clocale>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <string_view>

namespace compiler {

/// Compare two strings by byte sequence and length without unsigned subtraction.
/// @par Satisfies
/// REQ-WS-001-090
struct StringLess final {
    /// Return whether one string precedes another in canonical byte order.
    /// @par Satisfies
    /// REQ-WS-001-090
    bool operator()(const std::string& left, const std::string& right) const
    {
        const std::size_t common { std::min(left.size(), right.size()) };
        const int compared { std::char_traits<char>::compare(left.data(), right.data(), common) };
        return (compared != 0) ? (compared < 0) : (left.size() < right.size());
    }
};

/// Store values in canonical string key order.
/// @par Satisfies
/// REQ-WS-001-090
template <typename Value>
using StringMap = std::map<std::string, Value, StringLess>;

/// Store unique strings in canonical byte order.
/// @par Satisfies
/// REQ-WS-001-090
using StringSet = std::set<std::string, StringLess>;

/// Convert one byte character to an unsigned integer value.
/// @par Satisfies
/// REQ-WS-001-019
inline int octet(char byte)
{
    return std::to_integer<int>(std::bit_cast<std::byte>(byte));
}

/// Check the first continuation byte against valid UTF-8 boundaries.
/// @par Satisfies
/// REQ-WS-001-019
inline bool invalidFirst(int lead, int next)
{
    if (lead == 224) {
        return next < 160;
    }
    if (lead == 237) {
        return next >= 160;
    }
    if (lead == 240) {
        return next < 144;
    }
    return (lead == 244) && (next >= 144);
}

/// Return the number of continuation bytes for a UTF-8 lead byte.
/// @par Satisfies
/// REQ-WS-001-019
inline int continuationCount(int lead)
{
    return (lead < 224) ? 1 : ((lead < 240) ? 2 : 3);
}

/// Validate that input bytes contain only well-formed UTF-8 scalar values
/// without a byte order mark.
/// @par Satisfies
/// REQ-WS-001-019
inline void validateUtf8(const std::string& input)
{
    if (input.starts_with("\xef\xbb\xbf")) {
        throw std::runtime_error("UTF-8 BOM not permitted");
    }
    for (std::size_t i = 0; i < input.size();) {
        const int lead = octet(input[i]);
        ++i;
        if (lead < 128) {
            continue;
        }
        if ((lead < 194) || (lead > 244)) {
            throw std::runtime_error("invalid UTF-8");
        }
        const int count = continuationCount(lead);
        for (int j = 0; j < count; ++j) {
            if (i == input.size()) {
                throw std::runtime_error("truncated UTF-8");
            }
            const int next = octet(input[i]);
            ++i;
            if ((next < 128) || (next > 191) || ((j == 0) && invalidFirst(lead, next))) {
                throw std::runtime_error("invalid UTF-8");
            }
        }
    }
}

/// Normalise carriage return sequences to single line feeds after UTF-8
/// validation.
/// @par Satisfies
/// REQ-WS-001-035
inline std::string normaliseSource(const std::string& input)
{
    validateUtf8(input);
    std::string out;
    out.reserve(input.size());
    for (std::size_t i = 0; i < input.size(); ++i) {
        if (input[i] != '\r') {
            out += input[i];
        } else {
            out += '\n';
            if ((i + 1 < input.size()) && (input[i + 1] == '\n')) {
                ++i;
            }
        }
    }
    return out;
}

/// Test whether a character is an ASCII decimal digit.
/// @par Satisfies
/// REQ-WS-001-090
inline bool isDigit(char ch) { return (ch >= '0') && (ch <= '9'); }

/// Test whether a character is a lowercase ASCII letter.
/// @par Satisfies
/// REQ-WS-001-090
inline bool isLower(char ch) { return (ch >= 'a') && (ch <= 'z'); }

/// Test whether a character is an uppercase ASCII letter.
/// @par Satisfies
/// REQ-WS-001-090
inline bool isUpper(char ch) { return (ch >= 'A') && (ch <= 'Z'); }

/// Test whether a character can continue a word or numeric candidate token.
/// @par Satisfies
/// REQ-WS-001-090
inline bool isWordByte(char ch)
{
    return (ch == '_') || isLower(ch) || isUpper(ch) || isDigit(ch);
}

/// Return true when a token is a valid non-keyword lowercase value name.
/// @par Satisfies
/// REQ-WS-001-090
inline bool isLowerName(const std::string& tok)
{
    static const StringSet reserved = {
        "fn", "let", "var", "if", "else", "for", "in",
        "return", "true", "false", "int", "i64", "f64", "bool",
        "text", "bytes", "record", "union", "match", "capability"
    };
    if (tok.empty() || !isLower(tok.front()) || reserved.contains(tok)) {
        return false;
    }
    for (std::size_t i = 1; i < tok.size(); ++i) {
        const char ch = tok[i];
        if ((ch != '_') && !isLower(ch) && !isDigit(ch)) {
            return false;
        }
    }
    return true;
}

/// Return true when a token satisfies UpperCamelCase type name rules.
/// @par Satisfies
/// REQ-WS-001-090
inline bool isTypeName(const std::string& tok)
{
    if (tok.empty() || !isUpper(tok.front())) {
        return false;
    }
    for (std::size_t i = 1; i < tok.size(); ++i) {
        const char ch = tok[i];
        if (!isUpper(ch) && !isLower(ch) && !isDigit(ch)) {
            return false;
        }
    }
    return true;
}

/// Return true when a type name is reserved for built-in types or intrinsics.
/// @par Satisfies
/// REQ-WS-001-090
inline bool isReservedTypeName(const std::string& tok)
{
    static const StringSet reserved = { "Option", "Result", "Int",
        "I64", "F64", "List", "Text", "Bytes", "Map" };
    return reserved.contains(tok);
}

/// Return true when a floating-point literal string overflows binary64 range.
/// @par Satisfies
/// REQ-WS-001-036
inline bool isFloatOverflow(const std::string& digits, std::size_t dotPos,
    std::size_t expPos)
{
    int mantissaPower = 0;
    const std::string_view intPart(digits.data(), dotPos);
    if (intPart != "0") {
        mantissaPower = static_cast<int>(intPart.size()) - 1;
    } else {
        std::size_t idx = dotPos + 1;
        while ((idx < expPos) && (digits[idx] == '0')) {
            ++idx;
        }
        if (idx == expPos) {
            return false;
        }
        mantissaPower = -static_cast<int>(idx - dotPos);
    }
    int expValue = 0;
    if (expPos < digits.size()) {
        std::size_t p = expPos + 1;
        const bool neg = (p < digits.size()) && (digits[p] == '-');
        if ((p < digits.size()) && ((digits[p] == '+') || (digits[p] == '-'))) {
            ++p;
        }
        std::int64_t parsed = 0;
        const std::from_chars_result r = std::from_chars(
            digits.data() + p, digits.data() + digits.size(), parsed);
        if (r.ec != std::errc { }) {
            return !neg;
        }
        const std::int64_t capped = std::min<std::int64_t>(parsed, 10000);
        expValue = neg ? -static_cast<int>(capped) : static_cast<int>(capped);
    }
    return (mantissaPower + expValue) >= 0;
}

/// Validate the optional exponent suffix of a floating-point literal.
/// @par Satisfies
/// REQ-WS-001-036
inline bool validFloatExponent(const std::string& tok, std::size_t expPos)
{
    if (expPos >= tok.size()) {
        return true;
    }
    std::size_t idx = expPos + 1;
    if ((idx < tok.size()) && ((tok[idx] == '+') || (tok[idx] == '-'))) {
        ++idx;
    }
    if (idx == tok.size()) {
        return false;
    }
    for (; idx < tok.size(); ++idx) {
        if (!isDigit(tok[idx])) {
            return false;
        }
    }
    return true;
}

/// Check that every byte in a half-open range is an ASCII decimal digit.
/// @par Satisfies
/// REQ-WS-001-036
inline bool allDigits(const std::string& tok, std::size_t begin,
    std::size_t end)
{
    for (std::size_t idx = begin; idx < end; ++idx) {
        if (!isDigit(tok[idx])) {
            return false;
        }
    }
    return true;
}

/// Check that a float string parses to a finite binary64 value without
/// overflow.
/// @par Satisfies
/// REQ-WS-001-036
inline bool fitsBinary64(const std::string& tok, std::size_t dot,
    std::size_t expPos)
{
#if defined(__cpp_lib_to_chars) && (__cpp_lib_to_chars >= 201611L)
    double val = 0.0;
    const std::from_chars_result res = std::from_chars(tok.data(), tok.data() + tok.size(), val);
    if (res.ptr != tok.data() + tok.size()) {
        return false;
    }
    if (res.ec == std::errc::result_out_of_range) {
        return !isFloatOverflow(tok, dot, expPos);
    }
    return (res.ec == std::errc { }) && std::isfinite(val);
#else
    std::string loc { tok };
    std::replace(loc.begin(), loc.end(), '.', std::localeconv()->decimal_point[0U]);
    errno = 0;
    char* endP { nullptr };
    const double val { std::strtod(loc.c_str(), &endP) };
    if (endP != (loc.c_str() + loc.size())) {
        return false;
    }
    if (errno == ERANGE) {
        return !isFloatOverflow(tok, dot, expPos);
    }
    return std::isfinite(val);
#endif
}

/// Validate a floating-point literal matching the exact syntax and binary64
/// range.
/// @par Satisfies
/// REQ-WS-001-036
inline bool validFloatLiteral(const std::string& tok)
{
    const std::size_t dot = tok.find('.');
    if ((dot == std::string::npos) || (dot == 0) || ((dot > 1) && (tok[0] == '0'))) {
        return false;
    }
    const std::size_t expFound = tok.find_first_of("eE", dot + 1);
    const std::size_t expPos = (expFound == std::string::npos) ? tok.size() : expFound;
    if ((expPos == dot + 1) || !allDigits(tok, 0, dot) || !allDigits(tok, dot + 1, expPos) || !validFloatExponent(tok, expPos)) {
        return false;
    }
    return fitsBinary64(tok, dot, expPos);
}

/// Validate a signed 64-bit integer literal with explicit `i64` suffix.
/// @par Satisfies
/// REQ-WS-001-036
inline bool parseI64Literal(const std::string& tok, std::string& outType,
    std::string& outJs)
{
    const std::string digits = tok.substr(0, tok.size() - 3);
    if (digits.empty() || ((digits.size() > 1) && (digits[0] == '0'))) {
        return false;
    }
    std::int64_t val = 0;
    const std::from_chars_result res = std::from_chars(digits.data(), digits.data() + digits.size(), val);
    if ((res.ec != std::errc { }) || (res.ptr != digits.data() + digits.size())) {
        return false;
    }
    outType = "i64";
    outJs = digits + "n";
    return true;
}

/// Validate a numeric token and convert it to its type and JavaScript literal
/// text.
/// @par Satisfies
/// REQ-WS-001-036
inline bool parseNumericLiteral(const std::string& tok, std::string& outType,
    std::string& outJs)
{
    if (tok.ends_with("i64")) {
        return parseI64Literal(tok, outType, outJs);
    }
    if (tok.find('.') != std::string::npos) {
        if (!validFloatLiteral(tok)) {
            return false;
        }
        outType = "f64";
        outJs = "$f64(" + tok + ")";
        return true;
    }
    if (tok.empty() || ((tok.size() > 1) && (tok[0] == '0'))) {
        return false;
    }
    std::int32_t val = 0;
    const std::from_chars_result res = std::from_chars(tok.data(), tok.data() + tok.size(), val);
    if ((res.ec != std::errc { }) || (res.ptr != tok.data() + tok.size())) {
        return false;
    }
    outType = "int";
    outJs = tok;
    return true;
}

/// Return true when a two-character sequence forms one Warspite token.
/// @par Satisfies
/// REQ-WS-001-020
inline bool isTwoCharToken(std::string_view pair)
{
    static const std::array<std::string_view, 8> ops = { "::", "->", "||", "&&",
        "==", "!=", "<=", ">=" };
    return std::find(ops.begin(), ops.end(), pair) != ops.end();
}

/// Maximal-munch lexer for Warspite 0.5 source modules.
/// @par Satisfies
/// REQ-WS-001-020
struct Lexer final {
    /// Normalised UTF-8 source text.
    /// @par Satisfies
    /// REQ-WS-001-035
    std::string source;
    /// Current token text.
    /// @par Satisfies
    /// REQ-WS-001-020
    std::string token;
    /// Next byte index to scan.
    /// @par Satisfies
    /// REQ-WS-001-020
    std::size_t offset = 0;
    /// Byte index where the current token starts.
    /// @par Satisfies
    /// REQ-WS-001-020
    std::size_t start = 0;

    /// Report a static error with source line and column.
    /// @par Satisfies
    /// REQ-WS-001-020
    [[noreturn]] void fail(const std::string& why) const
    {
        std::size_t prevNewline { std::string::npos };
        for (std::size_t index { std::min(start, source.size()) }; index > 0U; --index) {
            const std::size_t candidate { index - 1U };
            if (source[candidate] == '\n') {
                prevNewline = candidate;
                break;
            }
        }
        const std::size_t column { (prevNewline == std::string::npos) ? (start + 1U) : (start - prevNewline) };
        const std::string_view prefix = std::string_view(source).substr(0, start);
        throw std::runtime_error(
            std::to_string(1 + std::count(prefix.begin(), prefix.end(), '\n')) + ":" + std::to_string(column) + ": " + why);
    }

    /// Scan one double-quoted text literal with allowed escape sequences.
    /// @par Satisfies
    /// REQ-WS-001-004
    void readText()
    {
        for (;;) {
            if ((offset == source.size()) || (octet(source[offset]) < 32)) {
                fail("invalid text literal");
            }
            const char next = source[offset];
            ++offset;
            if (next == '"') {
                return;
            }
            if (next == '\\') {
                if (offset == source.size()) {
                    fail("invalid escape");
                }
                const char esc = source[offset];
                ++offset;
                if (std::string_view("\"\\nrt").find(esc) == std::string_view::npos) {
                    fail("invalid escape");
                }
            }
        }
    }

    /// Consume contiguous ASCII decimal digits from the current offset.
    /// @par Satisfies
    /// REQ-WS-001-036
    void skipDigits()
    {
        while ((offset < source.size()) && isDigit(source[offset])) {
            ++offset;
        }
    }

    /// Scan one maximal-munch numeric token starting from a decimal digit.
    /// @par Satisfies
    /// REQ-WS-001-036
    void readNumber()
    {
        skipDigits();
        if ((offset + 1 < source.size()) && (source[offset] == '.') && isDigit(source[offset + 1])) {
            ++offset;
            skipDigits();
        }
        if ((offset < source.size()) && ((source[offset] == 'e') || (source[offset] == 'E'))) {
            ++offset;
            if ((offset < source.size()) && ((source[offset] == '+') || (source[offset] == '-'))) {
                ++offset;
            }
            skipDigits();
        }
        while ((offset < source.size()) && isWordByte(source[offset])) {
            ++offset;
        }
    }

    /// Advance the offset past one token starting with character first.
    /// @par Satisfies
    /// REQ-WS-001-020
    void readToken(char first)
    {
        if (first == '"') {
            readText();
        } else if (isDigit(first)) {
            readNumber();
        } else if (isWordByte(first)) {
            while ((offset < source.size()) && isWordByte(source[offset])) {
                ++offset;
            }
        } else {
            if (isTwoCharToken(std::string_view(source).substr(start, 2))) {
                ++offset;
            }
        }
    }

    /// Skip whitespace and line comments and load the next token.
    /// @par Satisfies
    /// REQ-WS-001-020
    void advance()
    {
        while (true) {
            offset = source.find_first_not_of(" \t\n", offset);
            if (offset == std::string::npos) {
                start = source.size();
                token.clear();
                return;
            }
            if (std::string_view(source).substr(offset, 2U) != "//") {
                break;
            }
            offset = source.find('\n', offset);
        }
        start = offset;
        const char first = source[offset];
        ++offset;
        readToken(first);
        token = source.substr(start, offset - start);
    }

    /// Consume the current token when it matches expected text.
    /// @par Satisfies
    /// REQ-WS-001-020
    bool take(const std::string& expected)
    {
        if (token != expected) {
            return false;
        }
        advance();
        return true;
    }

    /// Consume expected text or report a static error.
    /// @par Satisfies
    /// REQ-WS-001-020
    void need(const std::string& expected)
    {
        if (!take(expected)) {
            fail("expected " + expected);
        }
    }
};

} // namespace compiler
