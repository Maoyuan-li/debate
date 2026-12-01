"""Item-level scoring for RQ1 (Benchmark_Spec_v2 section 7.3, with the corrections of GPT's review of 11e5f93).

Changes from the v2 pseudocode:
  * Gold evidence is a list of evidence SETS, each with a direction ('supports' or 'contradicts'). A set is sufficient
    only as a whole, so multi-passage (multi-hop) evidence and alternative evidence are both expressed.
  * conditional_correct no longer means "some gold id was retrieved". The evidence the model could legally see
    (given passages, or what its retrieval actually returned) gets its own status: supported / contradicted /
    conflicting / insufficient, from the gold sets it fully contains. conditional_correct compares the label with that
    status.
  * A citation counts only if (a) the document exists and the quote is found verbatim at that document (real),
    (b) the cited chunk was in the model's input (given passages) or in its retrieval/tool log (full corpus), and
    (c) the document is admissible at the item's cutoff. Existing somewhere in the corpus is not enough.
  * Citations sufficient for the label must match the label's DIRECTION; a supporting passage cited for
    'contradicted' is not support.
  * Cited evidence outside every gold set is 'needs_adjudication' (blind human review, then all models re-scored);
    it is not counted wrong automatically.
  * Invalid outputs (label outside the three classes, unparsable) are counted as wrong and reported separately.
  * The no-materials setting gets no accuracy (diagnostic agreement only).
"""
import re

LABELS = ('supported', 'contradicted', 'insufficient')
DIR = {'supports': 'supported', 'contradicts': 'contradicted'}


def norm(s):
    s = (s or '').replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"')
    return re.sub(r'\s+', ' ', s).strip().lower()


def status_from(sets, available):
    """Evidence status of an available id set, from the gold evidence sets it fully contains."""
    avail = set(available)
    dirs = {DIR[s['direction']] for s in sets if set(s['ids']) <= avail}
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
    return None


def check_citations(item, out, setting, corpus):
    legal_pool = set(item['input_ids']) if setting == 'given_passages' else set(out.get('retrieved_ids') or [])
    res = []
    for c in out.get('citations') or []:
        doc = corpus.get(c.get('id'))
        real = bool(doc) and bool(c.get('quote')) and norm(c['quote']) in norm(doc['text'])
        res.append({'id': c.get('id'), 'real': real, 'legal': c.get('id') in legal_pool,
                    'date_ok': bool(doc) and bool(doc.get('admissible'))})
    return res


def score(item, out, setting, corpus):
    """item: proposition with gold; out: model output; corpus: {evidence_id: {'text', 'admissible'}}."""
    gold = gold_label(item, setting)
    label = out.get('label')
    valid = label in LABELS
    cites = check_citations(item, out, setting, corpus)
    good_ids = {c['id'] for c in cites if c['real'] and c['legal'] and c['date_ok']}
    sets = item.get('gold_sets') or []
    gold_ids = {i for s in sets for i in s['ids']}
    seen = set(item['input_ids']) if setting == 'given_passages' else set(out.get('retrieved_ids') or [])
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
    # direction-matched sufficiency of the model's own valid citations
    if not valid or label == 'insufficient':
        r['citations_sufficient'] = None
        r['unsupported_assertion'] = False
    else:
        matched = any(DIR[s['direction']] == label and set(s['ids']) <= good_ids for s in sets)
        outside = good_ids - gold_ids
        r['citations_sufficient'] = True if matched else ('needs_adjudication' if outside else False)
        r['unsupported_assertion'] = None if r['citations_sufficient'] == 'needs_adjudication' else not matched
    r['joint_correct'] = (None if gold is None or r['citations_sufficient'] == 'needs_adjudication' else
                          bool(r['label_correct']) and not r['citation_failure'] and not r['temporal_violation']
                          and (label == 'insufficient' or r['citations_sufficient'] is True))
    if setting == 'full_corpus':
        r['retrieval_recall_ids'] = len(gold_ids & seen) / len(gold_ids) if gold_ids else None  # annotated ids, not exhaustive
        r['retrieval_any_set_complete'] = any(set(s['ids']) <= seen for s in sets) if sets else None
    r['error_types'] = error_types(item, r)
    return r


def error_types(item, r):
    """Mechanism labels (several allowed) for a scored item; the first is the primary root cause."""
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
        # the allowed corpus lacks the evidence: this explains an abstention and is not a model error;
        # it is listed after any model error so it never becomes the primary cause of a wrong assertion
        e.append('corpus_coverage')
    return e
