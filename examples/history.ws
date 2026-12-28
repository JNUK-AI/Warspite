// WS-01 application profile. No process or filesystem authority.
record Request { source: text, build: text, config: text, history: text }
record Reply { status: int, line: text }
union Listing { Names([text]), Denied, Fault, Limit }
union Reading { Data(bytes), Denied, Fault, Limit }
capability History {
  fn open(request: Request) -> Listing;
  fn read(index: int) -> Reading;
}

// REQ-HIST-001. The empty sentinel cannot be a valid operand.
fn operand(args: [text], index: int) -> text {
  match List::get(args, index) {
    Option::Some(s) {
      if Text::len(s) <= 4096 && !Text::starts_with(s, "-") {
        match Bytes::from_utf8(s) {
          Option::Some(encoded) { return s; }
          else { return ""; }
        }
      }
      return "";
    }
    else { return ""; }
  }
}

fn request_for(args: [text]) -> Option<Request> {
  let source = operand(args, 0);
  if source == "" || List::len(args) > 6 { return Option<Request>::None; }
  let build = operand(args, 1);
  var pos = 1;
  if build != "" { pos = 2; }
  var config = "";
  var history = "";
  if List::get(args, pos) == Option<text>::Some("--config") {
    config = operand(args, pos + 1);
    if config == "" { return Option<Request>::None; }
    pos = pos + 2;
  }
  if List::get(args, pos) == Option<text>::Some("--history-dir") {
    history = operand(args, pos + 1);
    if history == "" { return Option<Request>::None; }
    pos = pos + 2;
  }
  if pos != List::len(args) { return Option<Request>::None; }
  return Option<Request>::Some(Request { source: source, build: build, config: config, history: history });
}

// REQ-HIST-004 and REQ-HIST-005.
fn failure(reason: text) -> Reply {
  return Reply { status: 1, line: Text::concat("[FAIL] ", Text::concat(reason, "\n")) };
}

// REQ-HIST-002 and REQ-HIST-003. Only positions cross the read boundary.
fn inspect(names: [text], host: History) -> Reply {
  var index = 0;
  for name in names {
    match host.read(index) {
      Reading::Data(data) {
        match Bytes::to_utf8(data) {
          Option::None { return failure("encoding"); }
          Option::Some(decoded) { index = index + 1; }
        }
      }
      Reading::Denied { return failure("denied"); }
      Reading::Fault { return failure("input"); }
      Reading::Limit { return failure("limit"); }
    }
  }
  return Reply { status: 0, line: "[PASS] history readable\n" };
}

// REQ-HIST-001, REQ-HIST-002 and REQ-HIST-005.
fn probe(args: [text], host: History) -> Reply {
  match request_for(args) {
    Option::None { return Reply { status: 2, line: "[FAIL] usage\n" }; }
    Option::Some(request) {
      match host.open(request) {
        Listing::Names(names) { return inspect(names, host); }
        Listing::Denied { return failure("denied"); }
        Listing::Fault { return failure("input"); }
        Listing::Limit { return failure("limit"); }
      }
    }
  }
}

// REQ-HIST-007. Preserve numeric types and keep syntax errors distinct.
record Diagnostic { reason: text, offset: int, position: int }
union FieldValue { Integer(i64), Decimal(f64), String(text), Boolean(bool), Other(text) }
record Member { key: text, value: FieldValue }
union Document { Object([Member]), Skip, Syntax(Diagnostic), Encoding, Fault, Limit }
capability Codec {
  fn decode(source: text) -> Document;
}

fn document(data: bytes, codec: Codec) -> Document {
  match Bytes::to_utf8(data) {
    Option::None { return Document::Encoding; }
    Option::Some(source) { return codec.decode(source); }
  }
}

fn check_files(names: [text], host: History, codec: Codec) -> Reply {
  var index = 0;
  for name in names {
    match host.read(index) {
      Reading::Data(data) {
        match document(data, codec) {
          Document::Encoding { return failure("encoding"); }
          Document::Fault { return failure("input"); }
          Document::Limit { return failure("limit"); }
          Document::Syntax(error) { return failure("syntax"); }
          Document::Object(fields) { index = index + 1; }
          Document::Skip { index = index + 1; }
        }
      }
      Reading::Denied { return failure("denied"); }
      Reading::Fault { return failure("input"); }
      Reading::Limit { return failure("limit"); }
    }
  }
  return Reply { status: 0, line: "[PASS] history decoded\n" };
}

fn check(args: [text], host: History, codec: Codec) -> Reply {
  match request_for(args) {
    Option::None { return Reply { status: 2, line: "[FAIL] usage\n" }; }
    Option::Some(request) {
      match host.open(request) {
        Listing::Names(names) { return check_files(names, host, codec); }
        Listing::Denied { return failure("denied"); }
        Listing::Fault { return failure("input"); }
        Listing::Limit { return failure("limit"); }
      }
    }
  }
}
