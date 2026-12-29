/// @file Convert one validated history document to a Warspite capability reply.
#include <json/Serializer.hpp>

#include <iostream>
#include <stdexcept>
#include <string>

namespace {
/// @brief Preserve the field kind. Send signed integers as decimal text across
/// the wire.
/// @par Satisfies
/// REQ-HIST-007
json::Value fieldValue(const json::Value& value)
{
    switch (value.kind()) {
    case json::ValueKind::Integer:
        return json::Value(json::Value::Object {
            { "tag", json::Value("Integer") },
            { "value", json::Value(std::to_string(value.asInt64())) } });
    case json::ValueKind::Number:
        return json::Value(
            json::Value::Object { { "tag", json::Value("Decimal") }, { "value", value } });
    case json::ValueKind::String:
        return json::Value(
            json::Value::Object { { "tag", json::Value("String") }, { "value", value } });
    case json::ValueKind::Boolean:
        return json::Value(
            json::Value::Object { { "tag", json::Value("Boolean") }, { "value", value } });
    case json::ValueKind::Array:
    case json::ValueKind::Object:
    case json::ValueKind::Null:
        return json::Value(json::Value::Object {
            { "tag", json::Value("Other") },
            { "value", json::Value(json::serialize(value).value()) } });
    }
    throw std::logic_error("Unknown field kind");
}

/// @brief Decode one complete document. Leave report policy to the caller.
/// @par Satisfies
/// REQ-HIST-007
json::Value decode(std::string_view text)
{
    const auto parsed = json::parse(text);
    if (!parsed) {
        const auto& error = parsed.error();
        const json::Value diagnostic(json::Value::Object {
            { "reason", json::Value(json::describeParseError(error.code)) },
            { "offset", json::Value(static_cast<std::int64_t>(error.offset)) } });
        return json::Value(json::Value::Object { { "tag", json::Value("Syntax") },
            { "value", diagnostic } });
    }
    if (!parsed->isObject()) {
        return json::Value(json::Value::Object { { "tag", json::Value("Skip") } });
    }
    json::Value::Array fields;
    for (const auto& [key, value] : parsed->asObject()) {
        fields.emplace_back(json::Value::Object { { "key", json::Value(key) },
            { "value", fieldValue(value) } });
    }
    return json::Value(
        json::Value::Object { { "tag", json::Value("Object") },
            { "value", json::Value(std::move(fields)) } });
}
} // namespace

/// @brief Accept up to one mebibyte on standard input. Report bridge failures
/// via the exit status.
/// @par Satisfies
/// REQ-HIST-007
int main()
{
    try {
        std::string input(1048577, '\0');
        std::cin.read(input.data(), static_cast<std::streamsize>(input.size()));
        if (!std::cin.eof() || std::cin.bad()) {
            return 1;
        }
        input.resize(static_cast<std::size_t>(std::cin.gcount()));
        std::cout << json::serialize(decode(input)).value() << std::flush;
        return std::cout ? 0 : 1;
    } catch (const std::exception&) {
        return 1;
    }
}
