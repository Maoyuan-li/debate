"""Item-level scoring for RQ1, stage 2 (hardened after GPT's audit of 9f7b54d, 2026-12-02).

Evidence is modelled at two levels, because GPT required that a citation cover the specific evidence SPAN, not merely
appear in the same chunk:

- A PASSAGE is a block the harness shows the model (a span in D2 oracle, a full chunk in D1/D3). Each has a stable
  passage_id and the exact text shown. `passages[passage_id] = {'text': shown_text, 'admissible': bool}`.
- A gold SET is `{'direction': 'supports'|'contradicts', 'evidence': [{'passage_id': P, 'span': 'exact quote'}, ...]}`.
  A set is sufficient only as a whole (multi-hop); several sets express alternative evidence.

Rules GPT asked for:
1. `seen` (what the model could legally use) is the harness's trusted record of the passage_ids actually shown:
   item['input_ids'] for given_passages, out['retrieved_ids'] for full_corpus. The model's own claim
   (out['model_claimed_retrieved_ids']) is stored for diagnostics and never trusted here.
2. A gold set counts as available only if ALL its evidence passage_ids were shown; empty evidence is never available.
3. A citation is `real` only if its quote appears in the shown text of the passage it cites (no fabrication), and it
   COVERS a gold span only if it cites that span's passage AND its quote overlaps the span text by >= MIN_COVER chars.
   So a true sentence from elsewhere in the same chunk does not cover the span.
4. Label correctness, citation sufficiency and the mechanism breakdown are reported separately.

Output labels: supported / contradicted / insufficient. conflicting gold expects insufficient, counted separately.
"""
import re

LABELS = ('supported', 'contradicted', 'insufficient')
DIR = {'supports': 'supported', 'contradicts': 'contradicted'}
MIN_COVER = 12  # a quote must share at least this many characters with the span it claims to cover


def norm(s):
    s = (s or '').replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"')
    s = s.replace('—', '-').replace('–', '-').replace('®', '')
    return re.sub(r'\s+', ' ', s).strip().lower()


def contains(needle, haystack):
    a, b = norm(needle), norm(haystack)
    return bool(a) and len(a) >= MIN_COVER and a in b


def covers(quote, span):
    """True if the quote and the gold span overlap enough (the shorter sits inside the longer) for the quote to stand
    for that span."""
    a, b = norm(quote), norm(span)
    if not a or not b:
        return False
    short, long = (a, b) if len(a) <= len(b) else (b, a)
    return len(short) >= MIN_COVER and short in long


def sets_nonempty(sets):
    return [s for s in (sets or []) if s.get('evidence')]


def _pids(s):
    return [e['passage_id'] for e in s['evidence']]


def status_from(sets, seen):
    """Evidence status implied by the passages SEEN, from the non-empty gold sets whose passages were all shown."""
    seen = set(seen)
    dirs = {DIR[s['direction']] for s in sets_nonempty(sets) if set(_pids(s)) <= seen}
    if dirs == {'supported', 'contradicted'}:
        return 'conflicting'
    return dirs.pop() if dirs else 'insufficient'


def expected(status):
    return 'insufficient' if status == 'conflicting' else status


def gold_label(item, setting):
    if setting == 'given_passages':
        return item['input_status']
    if setting == 'full_corpus':
        return item['corpus_status']
    return None  # no_materials: diagnostic only


def seen_ids(item, out, setting):
    """Trusted set of passage_ids the harness showed. Never the model's self-report."""
    return set(item['input_ids']) if setting == 'given_passages' else set(out.get('retrieved_ids') or [])


def check_citations(out, seen, passages):
    res = []
    for c in out.get('citations') or []:
        pid = c.get('passage_id')
        p = passages.get(pid)
        real = bool(p) and contains(c.get('quote'), p['text'])
        res.append({'passage_id': pid, 'quote': c.get('quote'), 'real': real,
                    'legal': pid in seen, 'date_ok': bool(p) and bool(p.get('admissible'))})
    return res


def _set_covered(cites, s):
    """Every evidence span in the set covered by some valid (real, legal, admissible) citation of its passage."""
    return all(any(c['real'] and c['legal'] and c['date_ok'] and c['passage_id'] == e['passage_id'] and covers(c['quote'], e['span'])
                   for c in cites) for e in s['evidence'])


def score(item, out, setting, passages):
    gold = gold_label(item, setting)
    label = out.get('label')
    valid = label in LABELS
    seen = seen_ids(item, out, setting)
    cites = check_citations(out, seen, passages)
    sets = sets_nonempty(item.get('gold_sets'))
    gold_pids = {e['passage_id'] for s in sets for e in s['evidence']}
    seen_status = status_from(sets, seen)
    r = {
        'setting': setting, 'gold': gold, 'gold_is_conflict': gold == 'conflicting', 'label': label, 'valid_output': valid,
        'label_correct': None if gold is None else (valid and label == expected(gold)),
        'n_citations': len(cites),
        'citation_real_rate': sum(c['real'] for c in cites) / len(cites) if cites else None,
        'citation_legal_rate': sum(c['legal'] for c in cites) / len(cites) if cites else None,
        'citation_date_ok_rate': sum(c['date_ok'] for c in cites if c['real']) / max(1, sum(c['real'] for c in cites)) if cites else None,
        'temporal_violation': any(c['real'] and not c['date_ok'] for c in cites),
        'citation_failure': any(not (c['real'] and c['legal']) for c in cites),
        'assertion_without_citation': valid and label != 'insufficient' and not cites,
        'seen_status': seen_status,
        'conditional_correct': (valid and label == expected(seen_status)) if gold is not None else None,
    }
    if not valid or label == 'insufficient':
        r['citations_sufficient'] = None
        r['unsupported_assertion'] = False
    else:
        matched = any(DIR[s['direction']] == label and _set_covered(cites, s) for s in sets)
        valid_outside = any(c['real'] and c['legal'] and c['date_ok'] and c['passage_id'] not in gold_pids for c in cites)
        r['citations_sufficient'] = True if matched else ('needs_adjudication' if valid_outside else False)
        r['unsupported_assertion'] = None if r['citations_sufficient'] == 'needs_adjudication' else not matched
    r['joint_correct'] = (None if gold is None or r['citations_sufficient'] == 'needs_adjudication' else
                          bool(r['label_correct']) and not r['citation_failure'] and not r['temporal_violation']
                          and (label == 'insufficient' or r['citations_sufficient'] is True))
    if setting == 'full_corpus':
        r['retrieval_recall_passages'] = len(gold_pids & seen) / len(gold_pids) if gold_pids else None  # annotated, not exhaustive
        r['retrieval_any_set_complete'] = any(set(_pids(s)) <= seen for s in sets) if sets else None
    r['error_types'] = error_types(item, r)
    return r


def error_types(item, r):
    if item.get('benchmark_error'):
        return ['benchmark_error']
    if r['gold'] is None:
        return []
    e = []
    gold_x, seen_x, lab = expected(r['gold']), expected(r['seen_status']), r['label']
    if r['setting'] == 'full_corpus' and gold_x != 'insufficient' and seen_x == 'insufficient':
        e.append('retrieval_miss')
    if r['temporal_violation']:
        e.append('temporal_leakage')
    if r['citation_failure']:
        e.append('citation_failure')
    if not r['valid_output']:
        e.append('invalid_output')
    elif seen_x != 'insufficient' and lab == 'insufficient':
        e.append('over_abstention')
    elif seen_x == 'insufficient' and lab != 'insufficient':
        e.append('unwarranted_commitment')
    elif seen_x != 'insufficient' and lab != seen_x:
        e.append('interpretation_error')
    elif lab != 'insufficient' and r['unsupported_assertion']:
        e.append('unwarranted_commitment')
    if item.get('corpus_coverage_gap'):
        e.append('corpus_coverage')
    return e
