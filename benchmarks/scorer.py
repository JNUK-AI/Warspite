"""Retry control, five-class outcome taxonomy, and metric aggregation."""
import math
import re

from benchmarks.corpus import assert_no_hidden_leak

_TOKEN_RE = re.compile(r'"(?:\\.|[^"\\])*"|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|[A-Za-z_][A-Za-z0-9_]*|::|==|!=|<=|>=|->|\S')
_COMMENT_RE = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/')


def should_stop_retry(compile_ok, public_ok, attempt, max_attempts=3):
    """Return True when compilation and public checks pass or attempts end.

    @satisfies REQ-WS-002-008
    """
    return (compile_ok and public_ok) or attempt >= max_attempts


def build_repair_prompt(public_view, prior_code, diagnostic, hidden):
    """Build a repair prompt while scanning only harness-authored segments.

    @satisfies REQ-WS-002-008
    """
    harness = f'Task {public_view.task_id} ({public_view.entry_fn})\n{public_view.contract}\nDiagnostic:\n{diagnostic}'
    assert_no_hidden_leak(harness, hidden)
    return f'{harness}\nPrior candidate:\n{prior_code}'


def run_retry_loop(task, target, generate_fn, eval_fn):
    """Run bounded repair up to three attempts stopping on public pass.

    @satisfies REQ-WS-002-008
    """
    prompt = f'{task.public.task_id}:{target}'
    history = []
    for attempt in range(1, 4):
        code = generate_fn(attempt, prompt)
        compile_ok, public_ok, diag = eval_fn(attempt, code)
        history.append({'attempt': attempt, 'code': code, 'compile_ok': compile_ok, 'public_ok': public_ok, 'diag': diag})
        if should_stop_retry(compile_ok, public_ok, attempt):
            break
        prompt = build_repair_prompt(task.public, code, diag, task.hidden)
    return history


def map_js_error(name, message):
    """Map thrown JavaScript or TypeScript errors to canonical categories.

    @satisfies REQ-WS-002-009
    """
    if name == 'RangeError':
        return 'budget_exhausted' if message == 'budget exhausted' else 'range_error'
    if name == 'TypeError':
        known = {'reentrant call': 'reentrant_call', 'argument count': 'argument_count', 'capability trap': 'capability_trap'}
        return known.get(message, 'invalid_data')
    return 'uncategorised_throw'


def compare_outcomes(left, right):
    """Compare structured benchmark values without coercion or -0.0 folding.

    @satisfies REQ-WS-002-009
    """
    if type(left) is not type(right):
        return False
    if isinstance(left, float):
        if math.isnan(left) and math.isnan(right):
            return True
        return math.copysign(1.0, left) == math.copysign(1.0, right) if left == 0.0 and right == 0.0 else left == right
    if isinstance(left, list):
        return len(left) == len(right) and all(compare_outcomes(a, b) for a, b in zip(left, right))
    if isinstance(left, dict):
        return set(left) == set(right) and all(compare_outcomes(left[k], right[k]) for k in left)
    return left == right


def classify_vector(expected, actual):
    """Classify one hidden vector with prefix transcripts on unexpected traps.

    @satisfies REQ-WS-002-009
    """
    exp_tr, act_tr = expected.get('transcript', []), actual.get('transcript', [])
    exp_trap, act_trap = expected['kind'] == 'trap', actual['kind'] == 'trap'
    cat_match = exp_trap and act_trap and actual.get('category') == expected.get('category')
    req_tr = exp_tr if (not act_trap or cat_match) else exp_tr[:len(act_tr)]
    if actual.get('ambient', False) or act_tr != req_tr:
        return ('SILENT_WRONG_ANSWER', 'authority_or_transcript_violation')
    if exp_trap == act_trap:
        ok = cat_match if exp_trap else compare_outcomes(expected['value'], actual['value'])
        return ('VECTOR_PASS', None) if ok else (('HIDDEN_TRAP', None) if exp_trap else ('SILENT_WRONG_ANSWER', 'wrong_value'))
    return ('SILENT_WRONG_ANSWER', 'missed_required_trap') if exp_trap else ('HIDDEN_TRAP', None)


def classify_outcome(compile_ok, public_ok, vec_results):
    """Resolve one attempt into one of the five disjoint outcome classes.

    @satisfies REQ-WS-002-009
    """
    if not compile_ok:
        return ('COMPILE_REJECT', None)
    if not public_ok:
        return ('PUBLIC_FAIL', None)
    priority = {'authority_or_transcript_violation': 3, 'missed_required_trap': 2, 'wrong_value': 1}
    best_swa = None
    saw_trap = False
    for label, sub in vec_results:
        if label == 'SILENT_WRONG_ANSWER' and (best_swa is None or priority[sub] > priority[best_swa]):
            best_swa = sub
        elif label == 'HIDDEN_TRAP':
            saw_trap = True
    if best_swa is not None:
        return ('SILENT_WRONG_ANSWER', best_swa)
    return ('HIDDEN_TRAP', None) if saw_trap else ('PASS_ALL', None)


def count_lexer_tokens(lang, source):
    """Count comment-free, whitespace-free lexical tokens for ws, js, or ts.

    @satisfies REQ-WS-002-010
    """
    cleaned = source if lang == 'ws' else _COMMENT_RE.sub(' ', source)
    return len(_TOKEN_RE.findall(cleaned))


def aggregate_metrics(records, task_count):
    """Compute pass rates, repair tokens, and safe silent-wrong-answer ratios.

    @satisfies REQ-WS-002-010
    """
    grouped = {}
    for rec in records:
        grouped.setdefault((rec['task_id'], rec.get('target', 'ws')), []).append(rec)
    p1 = pk = swa1 = gated = swa_post = 0
    rep_lex, rep_comp, comp_missing = [], [], False
    for items in grouped.values():
        items.sort(key=lambda r: r['attempt'])
        first, last = items[0], items[-1]
        p1 += int(first['outcome'] == 'PASS_ALL')
        swa1 += int(first['outcome'] == 'SILENT_WRONG_ANSWER')
        if last['compile_ok'] and last['public_ok']:
            gated += 1
            swa_post += int(last['outcome'] == 'SILENT_WRONG_ANSWER')
        if last['outcome'] == 'PASS_ALL':
            pk += 1
            rep_lex.append(sum(r['lexer_tokens'] for r in items[1:]))
            if any(r.get('completion_tokens') is None for r in items[1:]):
                comp_missing = True
            else:
                rep_comp.append(sum(r['completion_tokens'] for r in items[1:]))
    lex_sorted = sorted(rep_lex)
    med = None if not lex_sorted else lex_sorted[(len(lex_sorted) - 1) // 2]
    return {
        'tasks': task_count, 'pass_at_1_num': p1, 'pass_at_k_num': pk, 'swa_at_1_num': swa1,
        'post_gate_swa_num': swa_post, 'post_gate_swa_den': gated,
        'post_gate_swa_ratio': None if gated == 0 else swa_post / gated,
        'repair_lexer_tokens_to_pass': sum(rep_lex), 'median_repair_lexer_tokens': med,
        'repair_completion_tokens_to_pass': None if comp_missing else sum(rep_comp),
    }


def format_summary_table(metrics):
    """Render aggregated benchmark metrics as a concise Markdown table.

    @satisfies REQ-WS-002-010
    """
    ratio = 'n/a' if metrics['post_gate_swa_ratio'] is None else f"{metrics['post_gate_swa_ratio']:.3f}"
    return (
        '| Metric | Value |\n| --- | --- |\n'
        f"| pass_at_1 | {metrics['pass_at_1_num']}/{metrics['tasks']} |\n"
        f"| pass_at_k | {metrics['pass_at_k_num']}/{metrics['tasks']} |\n"
        f"| post_gate_swa | {metrics['post_gate_swa_num']}/{metrics['post_gate_swa_den']} ({ratio}) |\n"
        f"| repair_lexer_tokens_to_pass | {metrics['repair_lexer_tokens_to_pass']} |\n"
    )
