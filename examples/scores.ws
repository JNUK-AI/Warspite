// REQ-WS-002-010. Each group contains attempts in ascending order.
record Attempt { outcome: text, compile_ok: bool, public_ok: bool, lexer_tokens: int }
record Scores { tasks: int, first: int, last: int, silent: int, gated: int, repairs: int }

fn score(groups: [[Attempt]]) -> Scores {
  var first = 0;
  var last = 0;
  var silent = 0;
  var gated = 0;
  var repairs = 0;
  for group in groups {
    var passed = false;
    var valid = false;
    var wrong = false;
    var tokens = 0;
    var initial = true;
    for row in group {
      passed = row.outcome == "PASS_ALL";
      valid = row.compile_ok && row.public_ok;
      wrong = row.outcome == "SILENT_WRONG_ANSWER";
      if initial {
        if passed { first = first + 1; }
        initial = false;
      } else { tokens = tokens + row.lexer_tokens; }
    }
    if passed {
      last = last + 1;
      repairs = repairs + tokens;
    }
    if valid {
      gated = gated + 1;
      if wrong { silent = silent + 1; }
    }
  }
  return Scores { tasks: List::len(groups), first: first, last: last, silent: silent, gated: gated, repairs: repairs };
}
