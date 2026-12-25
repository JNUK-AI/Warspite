#include <algorithm>
#include <bit>
#include <charconv>
#include <cstddef>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iterator>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

using std::string;

/// @par Satisfies
/// REQ-WS-001-010 REQ-WS-001-012 REQ-WS-001-013 REQ-WS-001-015
constexpr char runtime[] = R"JS(
// Warspite 0.1
function $int(x) {
  if (!Number.isInteger(x) || x < -2147483648 || x > 2147483647)
    throw new RangeError("int out of range");
  return x === 0 ? 0 : x;
}
function $Charge(b) {
  if (b.left === 0) throw new RangeError("budget exhausted");
  b.left -= 1;
}
function $Check(b, x, type) {
  if (type[0] === "[") {
    if (!Array.isArray(x)) throw new TypeError("expected " + type);
    const copy = [], n = x.length;
    for (let i = 0; i < n; i++) {
      $Charge(b);
      const d = Object.getOwnPropertyDescriptor(x, i);
      if (!d || !Object.hasOwn(d, "value")) throw new TypeError("expected data element");
      copy.push($Check(b, d.value, type.slice(1,-1)));
    }
    return Object.freeze(copy);
  }
  if (type === "int") return $int(x);
  if (typeof x !== (type === "text" ? "string" : "boolean"))
    throw new TypeError("expected " + type);
  return x;
}
)JS";

/// @par Satisfies
/// REQ-WS-001-001
bool invalidFirst(int lead, int next)
{
    if (lead == 224)
        return next < 160;
    if (lead == 237)
        return next >= 160;
    if (lead == 240)
        return next < 144;
    return (lead == 244) && (next >= 144);
}

/// @par Satisfies
/// REQ-WS-001-001
int octet(char byte)
{
    return std::to_integer<int>(std::bit_cast<std::byte>(byte));
}

/// @par Satisfies
/// REQ-WS-001-001
int continuationCount(int lead)
{
    return (lead < 224) ? 1 : ((lead < 240) ? 2 : 3);
}

/// @par Satisfies
/// REQ-WS-001-001
void validateUtf8(const string& s)
{
    for (size_t i = 0; i < s.size();) {
        const int lead = octet(s[i++]);
        if (lead < 128)
            continue;
        if ((lead < 194) || (lead > 244))
            throw std::runtime_error("invalid UTF-8");
        const int count = continuationCount(lead);
        for (int j = 0; j < count; ++j) {
            if (i == s.size())
                throw std::runtime_error("truncated UTF-8");
            const int next = octet(s[i++]);
            if ((next < 128) || (next > 191) || ((j == 0) && invalidFirst(lead, next)))
                throw std::runtime_error("invalid UTF-8");
        }
    }
}

/// @par Satisfies
/// REQ-WS-001-008
struct Expression {
    /// Type and JavaScript text of the expression.
    /// @par Satisfies
    /// REQ-WS-001-008
    string type;
    /// @par Satisfies
    /// REQ-WS-001-008
    string js;
};
/// @par Satisfies
/// REQ-WS-001-006
struct Local {
    /// Declared type of the local name.
    /// @par Satisfies
    /// REQ-WS-001-006
    string type;
    /// Permission to assign a new value to this local name.
    /// @par Satisfies
    /// REQ-WS-001-006 REQ-WS-001-018
    bool writable;
};
/// @par Satisfies
/// REQ-WS-001-011
struct Signature {
    /// Parameter types in declaration order.
    /// @par Satisfies
    /// REQ-WS-001-011
    std::vector<string> params;
    /// Declared result type of the function.
    /// @par Satisfies
    /// REQ-WS-001-011
    string result;
};

/// @par Satisfies
/// REQ-WS-001-002 REQ-WS-001-011
class Compiler final {
    /// State for one source module.
    /// @par Satisfies
    /// REQ-WS-001-005
    struct State final {
        /// Source text, token, function name, result type and JavaScript output.
        /// @par Satisfies
        /// REQ-WS-001-001
        string source;
        /// @par Satisfies
        /// REQ-WS-001-002
        string token;
        /// @par Satisfies
        /// REQ-WS-001-003
        string current;
        /// @par Satisfies
        /// REQ-WS-001-008
        string result;
        /// @par Satisfies
        /// REQ-WS-001-017
        string output = runtime;
        /// Next byte position, token start and output indentation.
        /// @par Satisfies
        /// REQ-WS-001-002
        size_t offset = 0;
        /// @par Satisfies
        /// REQ-WS-001-002
        size_t start = 0;
        /// @par Satisfies
        /// REQ-WS-001-016
        size_t indent = 0;
        /// Current depth of nested expressions.
        /// @par Satisfies
        /// REQ-WS-001-016
        unsigned nesting = 0;
        /// Local names and their types and permissions.
        /// @par Satisfies
        /// REQ-WS-001-006
        std::map<string, Local> locals;
        /// Function names and their signatures.
        /// @par Satisfies
        /// REQ-WS-001-011
        std::map<string, Signature> functions;
        /// Priority of each binary operator.
        /// @par Satisfies
        /// REQ-WS-001-008
        const std::map<string, int> precedence = { { "||", 1 }, { "&&", 2 }, { "==", 3 }, { "!=", 3 }, { "<", 4 }, { ">", 4 }, { "<=", 4 }, { ">=", 4 }, { "+", 5 }, { "-", 5 }, { "*", 6 } };
    };
    /// Parser for one compilation.
    /// @par Satisfies
    /// REQ-WS-001-005
    struct Parser final {
        /// @par Satisfies
        /// REQ-WS-001-005
        State& state;
        /// @par Satisfies
        /// REQ-WS-001-017
        [[noreturn]] void fail(const string& why) const
        {
            const std::string_view prefix = std::string_view(state.source).substr(0, state.start);
            const std::string_view::difference_type line = 1 + std::count(prefix.begin(), prefix.end(), '\n');
            // Columns count bytes from the previous line feed.
            const size_t col = state.start - ((state.start != 0) ? state.source.rfind('\n', state.start - 1) : string::npos);
            throw std::runtime_error(std::to_string(line) + ":" + std::to_string(col) + ": " + why);
        }

        /// @par Satisfies
        /// REQ-WS-001-003
        static bool digit(char c) { return (c >= '0') && (c <= '9'); }
        /// @par Satisfies
        /// REQ-WS-001-003
        static bool letter(char c) { return (c >= 'a') && (c <= 'z'); }
        /// @par Satisfies
        /// REQ-WS-001-004
        void readText() const
        {
            for (;;) {
                if ((state.offset == state.source.size()) || (octet(state.source[state.offset]) < 32))
                    fail("invalid text literal");
                const char next = state.source[state.offset++];
                if (next == '"')
                    return;
                if ((next == '\\') && ((state.offset == state.source.size()) || (string("\"\\nrt").find(state.source[state.offset++]) == string::npos)))
                    fail("invalid escape");
            }
        }
        /// @par Satisfies
        /// REQ-WS-001-003
        static bool identifierByte(char b)
        {
            return (b == '_') || letter(b) || digit(b);
        }
        /// @par Satisfies
        /// REQ-WS-001-002
        void readToken(char c) const
        {
            if (c == '"') {
                readText();
            } else if (digit(c)) {
                while ((state.offset < state.source.size()) && digit(state.source[state.offset]))
                    ++state.offset;
            } else if (letter(c)) {
                while (state.offset < state.source.size()) {
                    const char b = state.source[state.offset];
                    if (!identifierByte(b))
                        break;
                    ++state.offset;
                }
            } else {
                const string pair = state.source.substr(state.start, 2);
                if ((pair == "->") || ((pair.size() == 2) && state.precedence.contains(pair)))
                    ++state.offset;
            }
        }
        /// @par Satisfies
        /// REQ-WS-001-002
        void advance() const
        {
            while (true) {
                state.offset = state.source.find_first_not_of(" \t\n", state.offset);
                if (state.offset == string::npos) {
                    state.start = state.source.size();
                    state.token.clear();
                    return;
                }
                if (state.source.compare(state.offset, 2, "//") != 0)
                    break;
                state.offset = state.source.find('\n', state.offset);
            }
            state.start = state.offset;
            readToken(state.source[state.offset++]);
            state.token = state.source.substr(state.start, state.offset - state.start);
        }

        /// @par Satisfies
        /// REQ-WS-001-002 REQ-WS-001-005
        bool take(const string& text) const
        {
            if (state.token != text)
                return false;
            advance();
            return true;
        }
        /// @par Satisfies
        /// REQ-WS-001-002 REQ-WS-001-005
        void need(const string& text) const
        {
            if (!take(text))
                fail("expected " + text);
        }
        /// @par Satisfies
        /// REQ-WS-001-006
        string name(bool fresh = false) const
        {
            static const std::set<string> reserved = { "fn", "let", "var", "if", "else", "for", "in", "return", "true", "false", "int", "bool", "text" };
            const string id = state.token;
            if (id.empty() || !letter(id.front()) || reserved.contains(id))
                fail("expected a lowercase name");
            if (fresh && (state.locals.contains(id) || state.functions.contains(id) || (id == state.current)))
                fail("duplicate name " + id);
            advance();
            return id;
        }
        /// @par Satisfies
        /// REQ-WS-001-008
        string type() const
        {
            bool list = take("[");
            string t = state.token;
            if (!take("int") && !take("bool") && !take("text"))
                fail("expected int, bool or text");
            if (list) {
                need("]");
                return "[" + t + "]";
            }
            return t;
        }
        /// @par Satisfies
        /// REQ-WS-001-008
        void check(const string& actual, const string& wanted) const
        {
            if (actual != wanted)
                fail("expected " + wanted + ", got " + actual);
        }
        /// @par Satisfies
        /// REQ-WS-001-008
        string value(const string& wanted, int minimum = 1) const
        {
            const Expression e = expression(minimum);
            check(e.type, wanted);
            return e.js;
        }
        /// @par Satisfies
        /// REQ-WS-001-015 REQ-WS-001-012
        Expression call(const string& id) const
        {
            if (!state.functions.contains(id))
                fail("unknown or forward call " + id);
            const Signature& sig = state.functions.at(id);
            string args = "b";
            for (const string& t : sig.params) {
                if (args != "b")
                    need(",");
                args += ", " + value(t);
            }
            need(")");
            return { sig.result, "$" + id + "(" + args + ")" };
        }
        /// @par Satisfies
        /// REQ-WS-001-002 REQ-WS-001-009 REQ-WS-001-006
        Expression atom() const
        {
            const string s = state.token;
            if (take("(")) {
                const Expression e = expression();
                need(")");
                return e;
            }
            if (take("!"))
                return { "bool", "(!" + value("bool", 7) + ")" };
            if (take("-"))
                return { "int", "$int(-" + value("int", 7) + ")" };
            return literalOrName(s);
        }
        /// @par Satisfies
        /// REQ-WS-001-002 REQ-WS-001-006 REQ-WS-001-009
        Expression literalOrName(const string& s) const
        {
            if (!s.empty() && digit(s[0])) {
                std::int32_t v = 0;
                if (((s.size() > 1) && (s[0] == '0')) || (std::from_chars(s.data(), s.data() + s.size(), v).ec != std::errc { }))
                    fail("invalid int literal");
                advance();
                return { "int", s };
            }
            if (s.starts_with('"')) {
                advance();
                return { "text", s };
            }
            if (take("true") || take("false"))
                return { "bool", s };
            const string id = name();
            if (take("("))
                return call(id);
            if (!state.locals.contains(id))
                fail("unknown variable " + id);
            return { state.locals.at(id).type, "_" + id };
        }
        /// @par Satisfies
        /// REQ-WS-001-008 REQ-WS-001-009 REQ-WS-001-014 REQ-WS-001-016
        static bool arithmeticOperator(const string& op)
        {
            return (op == "+") || (op == "-") || (op == "*");
        }
        /// @par Satisfies
        /// REQ-WS-001-008 REQ-WS-001-009 REQ-WS-001-014 REQ-WS-001-016
        Expression expression(int minimum = 1) const
        {
            if (++state.nesting > 128)
                fail("compiler nesting limit");
            Expression left = atom();
            while (state.precedence.contains(state.token) && (state.precedence.at(state.token) >= minimum)) {
                string op = state.token;
                advance();
                const string right = value(left.type, state.precedence.at(op) + 1);
                if ((op == "==") || (op == "!=")) {
                    if (left.type.starts_with('['))
                        fail("cannot compare lists");
                    op += '=';
                } else
                    check(left.type, ((op == "&&") || (op == "||")) ? "bool" : "int");
                bool arithmetic = arithmeticOperator(op);
                left.js = string(arithmetic ? "$int(" : "(") + left.js + " " + op + " " + right + ")";
                if (!arithmetic)
                    left.type = "bool";
            }
            --state.nesting;
            return left;
        }
        /// @par Satisfies
        /// REQ-WS-001-011
        void emit(const string& line) const { state.output += string(state.indent * 2, ' ') + line + "\n"; }
        /// @par Satisfies
        /// REQ-WS-001-006 REQ-WS-001-007 REQ-WS-001-012 REQ-WS-001-005 REQ-WS-001-016 REQ-WS-001-018
        bool block(bool charge = false, const string& id = "", const string& t = "") const
        {
            need("{");
            if (++state.indent > 128)
                fail("compiler nesting limit");
            std::map<string, Local> saved = state.locals;
            if (!id.empty())
                state.locals.emplace(id, Local { t, false });
            if (charge)
                emit("$Charge(b);");
            bool done = false;
            while (!take("}")) {
                if (done)
                    fail("unreachable statement");
                done = statement();
            }
            --state.indent;
            state.locals = std::move(saved);
            emit("}");
            return done;
        }
        /// @par Satisfies
        /// REQ-WS-001-013 REQ-WS-001-012
        void loop() const
        {
            const string id = name(true);
            need("in");
            const Expression e = expression();
            if (!e.type.starts_with('['))
                fail("expected list");
            emit("for (const _" + id + " of " + e.js + ") {");
            block(true, id, e.type.substr(1, e.type.size() - 2));
        }
        /// @par Satisfies
        /// REQ-WS-001-007 REQ-WS-001-006 REQ-WS-001-014 REQ-WS-001-005 REQ-WS-001-018
        bool statement() const
        {
            if (take("if")) {
                emit("if (" + value("bool") + ") {");
                bool yes = block();
                if (!take("else"))
                    return false;
                emit("else {");
                bool no = block();
                return yes && no;
            }
            if (take("for")) {
                loop();
                return false;
            }
            const string head = state.token;
            if (take("return"))
                emit("return " + value(state.result) + ";");
            else if (take("let") || take("var")) {
                const string id = name(true);
                need("=");
                const Expression e = expression();
                state.locals.emplace(id, Local { e.type, head == "var" });
                emit(string(head == "var" ? "let _" : "const _") + id + " = " + e.js + ";");
            } else {
                const string id = name();
                if (!state.locals.contains(id) || !state.locals.at(id).writable)
                    fail(id + " is not a var");
                need("=");
                emit("_" + id + " = " + value(state.locals.at(id).type) + ";");
            }
            need(";");
            return head == "return";
        }
        /// @par Satisfies
        /// REQ-WS-001-011 REQ-WS-001-012 REQ-WS-001-015 REQ-WS-001-007 REQ-WS-001-005 REQ-WS-001-018
        void function() const
        {
            need("fn");
            state.locals.clear();
            state.current.clear();
            state.current = name(true);
            if (state.current == "then")
                fail("then is reserved for module loading");
            need("(");
            Signature sig;
            string args;
            string checks = "b";
            string params = "b";
            if (state.token != ")") {
                do {
                    const string id = name(true);
                    need(":");
                    const string t = type();
                    state.locals.emplace(id, Local { t, false });
                    sig.params.push_back(t);
                    if (!args.empty())
                        args += ", ";
                    args += "_" + id;
                    params += ", _" + id;
                    checks += ", $Check(b, _" + id + ", \"" + t + "\")";
                } while (take(","));
            }
            need(")");
            need("->");
            state.result = type();
            sig.result = state.result;
            emit("export { $$" + state.current + " as " + state.current + " };");
            emit("function $$" + state.current + "(" + args + ") {");
            emit("  if (arguments.length !== " + std::to_string(state.locals.size()) + ") throw new TypeError(\"arity\");");
            emit("  const b = {left: 65536};");
            emit("  return $" + state.current + "(" + checks + ");");
            emit("}");
            emit("function $" + state.current + "(" + params + ") {");
            if (!block(true))
                fail(state.current + " may finish without returning");
            state.functions.emplace(state.current, std::move(sig));
        }

        /// @par Satisfies
        /// REQ-WS-001-002 REQ-WS-001-011 REQ-WS-001-005 REQ-WS-001-017
        string translate(const string& input) const
        {
            validateUtf8(input);
            for (size_t i = 0; i < input.size(); ++i) {
                if (input[i] != '\r')
                    state.source += input[i];
                else {
                    state.source += '\n';
                    if ((i + 1 < input.size()) && (input[i + 1] == '\n'))
                        ++i;
                }
            }
            advance();
            if (state.token.empty())
                fail("empty module");
            while (!state.token.empty())
                function();
            return state.output;
        }
    };

public:
    /// @par Satisfies
    /// REQ-WS-001-002 REQ-WS-001-011
    string compile(const string& input) const
    {
        State state;
        return Parser { state }.translate(input);
    }
};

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
        if (string(argv[1]) != "-") {
            file.open(argv[1], std::ios::binary);
            if (!file)
                throw std::runtime_error("cannot open input");
        }
        std::istream& in = file.is_open() ? file : std::cin;
        string source(std::istreambuf_iterator<char>(in), { });
        std::cout << Compiler { }.compile(source);
        return std::cout ? 0 : 1;
    } catch (const std::exception& e) {
        std::cerr << argv[1] << ":" << e.what() << "\n";
        return 1;
    }
}
