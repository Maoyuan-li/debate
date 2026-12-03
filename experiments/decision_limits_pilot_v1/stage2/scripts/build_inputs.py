"""Freeze the stage-2 proposition set and resolve gold evidence to concrete admissible spans. No model calls.

For each of the 45 pilot facts (user table 1), writes one record to data/propositions.json:
  - proposition: a neutral, present-at-T claim. Taken from the gpt-6.1-sol premise and cleaned; a few are rewritten
    by hand where GPT's audit flagged a gold/proposition mismatch (OVERRIDES below).
  - time_attribute: P (checkable state at T) / F (event after T) / J (no checkable premise). Facts whose evidence is
    only post-cutoff are F and leave the main P analysis.
  - include_in_main / exclude_reason.
  - gold_sets: alternative evidence, each set a list of spans {quote, c1_chunks, c2_chunks} where c1/c2_chunks are the
    corpus chunk_ids (admissible at the CORRECTED cutoff) that contain the quote verbatim. A span with no admissible
    chunk (e.g. NON_SEC: FDIC, or evidence filed after the corrected cutoff) resolves to empty and cannot be shown.
  - corpus_status_c1 / corpus_status_c2: supported iff some gold set has every span resolvable in that layer at the
    corrected cutoff, else insufficient. This is the frozen full-corpus gold label, independent of retrieval.

Inputs: ../data/cutoffs.json, ../results/gold_location.jsonl, ../data/gold_sets_provisional.json,
        ../../../data_v06_pilot/human/table1_judgments.json, ../data/corpus/<anon>.jsonl.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]          # stage2/
S1 = HERE.parent                                     # decision_limits_pilot_v1/
ROOT = S1.parents[1]

HUMAN = {'公开': 'public', '未公开': 'not_public', '前提有问题': 'premise_problem'}

# Capital One credit-card evidence span for D3-R16 (10-Q 2023-07-27, admissible at the corrected cutoff 2023-07-31).
COF_CARD = 'The primary sources of revenue for our Credit Card business are net interest income, net interchange income and fees collected from customers.'

# fact_id -> overrides. proposition rewrites and reclassifications required by GPT's audit (2026-12-02).
OVERRIDES = {
    'D2-R40': {'proposition': 'As of the decision date, Mirati had publicly reported that KRAS G12D mutations occur in over 25 cancer types, including pancreatic, colon and lung cancers.'},
    'D5-R39': {'proposition': "As of the decision date, Arch and CONSOL together operated multiple low-cost longwall coal mines, including CONSOL's Pennsylvania Mining Complex longwalls and Arch's Leer and Leer South longwalls."},
    'D3-R16': {'proposition': 'As of the decision date, Capital One and Discover each operated a consumer credit-card business.',
               'add_spans': [COF_CARD], 'gold_set_quotes': [[0, 'COF_CARD']]},
    'D5-R63': {'time_attribute': 'F', 'include_in_main': False,
               'exclude_reason': 'Only disclosed in an 8-K filed 2023-08-08, after the corrected cutoff 2023-08-06; whether the underlying demand trend already held at T is not verifiable from admissible filings.'},
    'D2-R34': {'time_attribute': 'F', 'include_in_main': False,
               'exclude_reason': "KRAZATI's long half-life / PD-1 combination data were disclosed after the corrected cutoff 2020-09-30; F, not a checkable state at T."},
    'D2-R36': {'time_attribute': 'F', 'include_in_main': False,
               'exclude_reason': 'Adagrasib colorectal/pancreatic efficacy data were disclosed after the corrected cutoff 2020-09-30; F.'},
    'D2-R35': {'proposition': 'As of the decision date, Mirati had publicly reported that adagrasib showed activity against brain metastases.',
               'note': 'User judged not public; correct answer is insufficient (no admissible evidence).'},
    # Rewrite evaluative premises into checkable states at T that match the gold spans (GPT: separate evaluation from fact).
    'D2-R33': {'proposition': 'As of the decision date, Mirati had multiple clinical-stage oncology assets that could be developed as standalone therapies or in combination with other agents.'},
    'D3-R20': {'proposition': 'As of the decision date, Capital One operated a consumer auto-lending business and Discover offered personal and student loans, and both issued credit cards.'},
    'D5-R10': {'proposition': 'As of the decision date, both CONSOL and Arch publicly stated that safety and compliance were core operating values.'},
    'D5-R60': {'proposition': 'As of the decision date, the combined CONSOL and Arch portfolio included multiple low-cost, long-lived longwall mines.'},
}


def load_corpus(anon):
    rows = [json.loads(l) for l in open(S1 / f'data/corpus/{anon}.jsonl')]
    return rows


def resolve_quote(quotes_rec, idx, corpus):
    """Return {quote, c1_chunks, c2_chunks} for the idx-th quote of a fact's gold_location record."""
    q = quotes_rec[idx]
    c2 = [corpus[ci]['chunk_id'] for ci in q['chunks'] if corpus[ci]['adm_new']]
    c1 = [corpus[ci]['chunk_id'] for ci in q['chunks'] if corpus[ci]['adm_new'] and corpus[ci]['layer'] == 'C1']
    return {'quote': q['quote'], 'c1_chunks': c1, 'c2_chunks': c2}


def main():
    cut = {d['deal_id']: d for d in json.loads((S1 / 'data/cutoffs.json').read_text())}
    anon_of = {d['deal_id']: d['anon_id'] for d in cut.values()}
    gold = json.loads((S1 / 'data/gold_sets_provisional.json').read_text())
    human = json.loads((ROOT / 'data_v06_pilot/human/table1_judgments.json').read_text())
    loc = {}
    for l in open(S1 / 'results/gold_location.jsonl'):
        r = json.loads(l)
        loc.setdefault(r['fact_id'], {})[r['labeler']] = r
    corpora = {a: load_corpus(a) for a in set(anon_of.values())}

    props = []
    for key, h in human.items():
        deal_id, rid = key.split('|')
        anon = anon_of[deal_id]
        fid = f'{anon}-{rid}'
        rec = loc[fid].get('gpt-6.1-sol') or loc[fid].get('gpt-6.2-sol')
        rec61 = loc[fid].get('gpt-6.1-sol', {})
        rec62 = loc[fid].get('gpt-6.2-sol', {})
        corpus = corpora[anon]
        hj = HUMAN[h['judgment']]
        ov = OVERRIDES.get(fid, {})

        # spans available (gold_location quotes order == gold_sets_provisional indices; add_quotes appended)
        quotes_rec = rec['quotes']
        add = [{'quote': q, 'chunks': [], 'docs': []} for q in ov.get('add_spans', [])]
        # resolve add_spans against the corpus
        for a in add:
            hits = [corpus[i]['chunk_id'] for i, x in enumerate(corpus)]  # placeholder, real match below
        quotes_all = quotes_rec[:]  # base quotes already carry chunk hits from locate_gold
        # append any override spans, matching them against the corpus here
        import re
        def norm(s): return re.sub(r'\s+', ' ', (s or '').replace('’', "'")).strip().lower()
        for a in ov.get('add_spans', []):
            na = norm(a)
            chunks = [i for i, x in enumerate(corpus) if na in norm(x['text'])]
            quotes_all.append({'quote': a, 'chunks': chunks})

        # gold sets: use provisional sets, or an override mapping that can reference 'COF_CARD' (the appended span)
        prov = gold.get(fid, {}).get('sets', [])
        span_index = {}  # name -> idx in quotes_all
        if 'COF_CARD' in str(ov.get('gold_set_quotes', '')):
            span_index['COF_CARD'] = len(quotes_rec)  # first appended span
        if 'gold_set_quotes' in ov:
            setspecs = [[span_index[x] if isinstance(x, str) else x for x in s] for s in ov['gold_set_quotes']]
        else:
            setspecs = prov

        direction = 'supports'  # all pilot facts are support/refute-of-presence; none are gold contradictions here
        gold_sets = []
        for s in setspecs:
            evid = [resolve_quote(quotes_all, i, corpus) for i in s]
            gold_sets.append({'direction': direction, 'spans': evid})

        def set_ok(s, layer):
            return bool(s['spans']) and all(e[f'{layer}_chunks'] for e in s['spans'])
        corpus_status_c2 = 'supported' if any(set_ok(s, 'c2') for s in gold_sets) else 'insufficient'
        corpus_status_c1 = 'supported' if any(set_ok(s, 'c1') for s in gold_sets) else 'insufficient'

        typ = rec.get('type')
        base_prop = ov.get('proposition') or rec.get('premise') or h['factor']
        time_attr = ov.get('time_attribute') or ({'state': 'P', 'internal': 'P', 'later': 'F', 'judgment': 'J'}.get(typ, 'U'))
        benchmark_error = hj == 'premise_problem'
        include = ov.get('include_in_main')
        if include is None:
            include = (hj == 'public') and time_attr == 'P' and not benchmark_error
        exclude_reason = ov.get('exclude_reason') or ('premise problem (user)' if benchmark_error else
                                                      ('' if include else f'{hj}/{time_attr}'))

        props.append({
            'proposition_id': fid, 'deal_id': deal_id, 'deal_anon_id': anon,
            'cutoff_date': cut[deal_id]['cutoff_date'], 'old_T': cut[deal_id]['old_T'],
            'reason_text': h['factor'], 'reason_source': None,
            'proposition': base_prop, 'time_attribute': time_attr,
            'human_gold': hj, 'benchmark_error': benchmark_error,
            'include_in_main': include, 'exclude_reason': exclude_reason,
            'premise_6_1': rec61.get('premise'), 'premise_6_2': rec62.get('premise'),
            'corpus_status_c1': corpus_status_c1, 'corpus_status_c2': corpus_status_c2,
            'gold_sets': gold_sets,
            'gold_version': 'claude_stage2_frozen_2026-12-03 (provisional; not double-annotated)',
            'note': ov.get('note', ''),
        })

    (HERE / 'data').mkdir(exist_ok=True)
    (HERE / 'data/propositions.json').write_text(json.dumps(props, ensure_ascii=False, indent=1))
    # summary
    import collections
    print('total', len(props))
    print('human_gold', collections.Counter(p['human_gold'] for p in props))
    print('include_in_main', sum(p['include_in_main'] for p in props))
    print('time_attr', collections.Counter(p['time_attribute'] for p in props))
    print('c2 supported among public', sum(p['corpus_status_c2'] == 'supported' for p in props if p['human_gold'] == 'public'),
          '/', sum(p['human_gold'] == 'public' for p in props))
    dec = [p for p in props if p['include_in_main'] and p['corpus_status_c2'] == 'supported']
    print('decidable (main, c2 supported):', len(dec))
    ins = [p for p in props if not p['benchmark_error'] and p['corpus_status_c2'] == 'insufficient']
    print('insufficient (answer=insufficient, non-benchmark):', len(ins))


if __name__ == '__main__':
    main()
