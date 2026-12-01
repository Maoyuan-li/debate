"""Item-level results and aggregates for the no-new-API stage (decision_limits_pilot_v1, stage 1).

Units: the 45 facts of the user's table 1 (factors that at least one v0.6 labeler classed 'not found') x 2 labelers.
This set was SELECTED on model failure, so nothing here estimates accuracy on a natural distribution.

A. Re-scoring of the existing v0.6 run (gpt-6.1-sol and gpt-6.2-sol as labelers, old T, C0 packs, TF-IDF top 10),
   with score_v2.score in the full-corpus setting where the allowed corpus is that run's C0. Gold: the user's judgment,
   located in the corpus with the provisional gold sets. Model label: public -> supported; not_found/private ->
   insufficient. Retrieved ids: the gold quotes present in the 10 chunks the labeler was shown.
B. Corpus status of each fact in C0 (old T), C1 and C2 at the old T and at the corrected cutoff.
C. BM25 retrieval (no model): is a complete gold set within the top 10 / top 50 admissible chunks of C2.
Outputs: results/per_item_results.csv, results/per_item_results.jsonl, results/aggregate_metrics.csv
"""
import csv, json, collections, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / 'scripts'))
from score_v2 import score  # noqa: E402

GOLD = json.loads((HERE / 'data/gold_sets_provisional.json').read_text())
OVR = json.loads((HERE / 'data/adjudication_overrides.json').read_text())
CUT = {d['anon_id']: d for d in json.loads((HERE / 'data/cutoffs.json').read_text())}
PILOT = ROOT / 'data_v06_pilot'


def norm(s):
    import re
    return re.sub(r'\s+', ' ', (s or '').replace('’', "'")).strip().lower()


def status(sets, present):
    return 'supported' if any(all(present[i] for i in s) for s in sets) else 'insufficient'


def topk_complete(sets, ranks, k):
    return any(all(ranks[i] is not None and ranks[i] <= k for i in s) for s in sets)


def main():
    rows = [json.loads(l) for l in open(HERE / 'results/gold_location.jsonl')]
    src = {}
    for f in (PILOT / 'rq1_v5').glob('*.json'):
        d = json.loads(f.read_text())
        for rid, x in d['factors'].items():
            src[(d['deal_id'], rid)] = (x.get('source'), x.get('polarity'))
    out = []
    for r in rows:
        fid, lab, hj = r['fact_id'], r['labeler'], r['human_judgment']
        key = f'{fid}|{lab}'
        sets = GOLD.get(fid, {}).get('sets', [])
        q = r['quotes']
        pres = {
            'C0_old': [x['in_c0'] for x in q],
            **{f'{L}_{w}': [any(d[f'adm_{w}'] and (L == 'C2' or d['layer'] == 'C1') for d in x['docs']) for x in q]
               for L in ('C1', 'C2') for w in ('old', 'new')},
        }
        rec = {'proposition_id': fid, 'labeler': lab, 'deal_anon_id': r['anon_id'], 'deal_id': r['deal_id'],
               'cutoff_old': CUT[r['anon_id']]['old_T'], 'cutoff_corrected': CUT[r['anon_id']]['cutoff_date'],
               'cutoff_status': CUT[r['anon_id']]['status'],
               'reason_source': (src.get((r['deal_id'], r['rid'])) or (None, None))[0],
               'reason_polarity': (src.get((r['deal_id'], r['rid'])) or (None, None))[1],
               'reason_text': r['factor'], 'premise': r['premise'], 'labeler_type': r['type'], 'labeler_class': r['class'],
               'human_gold': {'公开': 'public', '未公开': 'not_public', '前提有问题': 'premise_problem'}[hj],
               'gold_version': 'user_table1_2026-11-29 + claude_provisional_sets_2026-12-02 (not double-annotated)',
               'time_attribute_old_T': 'P' if r['type'] in ('state', 'internal') else {'later': 'F', 'judgment': 'J'}.get(r['type'], 'U'),
               'n_gold_quotes': len(q), 'gold_sets': json.dumps(sets)}
        for k, v in pres.items():
            rec[f'corpus_status_{k}'] = status(sets, v) if hj == '公开' else ('insufficient' if hj == '未公开' else 'NA:premise_problem')
        rec['outside_sec_only'] = hj == '公开' and rec['corpus_status_C2_old'] == 'insufficient'
        # B/C: BM25 (labeler premise as query; only where the labeler produced a checkable premise)
        for w in ('old', 'new'):
            ranks = r.get(f'bm25_{w}_C2_quote_rank')
            ok = hj == '公开' and ranks is not None and rec[f'corpus_status_C2_{w}'] == 'supported'
            rec[f'bm25_C2_{w}_top10'] = topk_complete(sets, ranks, 10) if ok else None
            rec[f'bm25_C2_{w}_top50'] = topk_complete(sets, ranks, 50) if ok else None
        # A: re-score the existing run
        staged = r.get('in_shown_top10') is not None
        rec['condition'] = 'v0.6 run: full corpus = C0 packs at old T, TF-IDF top 10, one call per 5 premises'
        rec['evaluated'] = staged
        if not staged:
            rec['not_evaluated_reason'] = f"labeler typed the reason as '{r['type']}', so no evidence check was run"
            out.append(rec)
            continue
        shown = [f'q{i}' for i, s in enumerate(r['in_shown_top10']) if s]
        corpus = {f'q{i}': {'text': x['quote'], 'admissible': True} for i, x in enumerate(q)}
        label = 'supported' if r['class'] == 'public' else 'insufficient'
        cites = []
        if label == 'supported':
            lq = norm(r['labeler_quote'])
            hit = [f'q{i}' for i, x in enumerate(q) if norm(x['quote']) in lq or lq in norm(x['quote'])]
            cid = hit[0] if hit else 'model_quote'
            corpus.setdefault(cid, {'text': r['labeler_quote'], 'admissible': True})
            cites = [{'id': cid, 'quote': r['labeler_quote'] if cid == 'model_quote' else q[int(cid[1:])]['quote']}]
            shown = shown + ([cid] if cid not in shown else [])  # the quote was verified inside a shown chunk
        gsets = [{'direction': 'supports', 'ids': [f'q{i}' for i in s]} for s in sets] if hj == '公开' else []
        item = {'id': fid, 'input_status': None, 'input_ids': [], 'gold_sets': gsets,
                'corpus_status': rec['corpus_status_C0_old'] if hj != '前提有问题' else 'insufficient',
                'benchmark_error': hj == '前提有问题' or key in OVR['premise_defect'],
                'corpus_coverage_gap': hj == '公开' and rec['corpus_status_C0_old'] == 'insufficient'}
        s = score(item, {'label': label, 'retrieved_ids': shown, 'citations': cites}, 'full_corpus', corpus)
        if s.get('citations_sufficient') == 'needs_adjudication' and key in OVR['citation']:
            ok = OVR['citation'][key]['sufficient']
            s['citations_sufficient'] = ok
            s['unsupported_assertion'] = not ok
            s['joint_correct'] = bool(s['label_correct']) and ok
            s['adjudication_note'] = OVR['citation'][key]['why']
            if not ok and 'unwarranted_commitment' not in s['error_types']:
                s['error_types'].append('unwarranted_commitment')
        rec.update({'model': lab, 'run_id': 'data_v06_pilot/rq1_v5 (2026-11-29)', 'model_label': label,
                    'model_citation': r['labeler_quote'], 'shown_gold_quote_ids': ' '.join(shown),
                    'tokens_or_cost': 'NA: premises were batched five per call; per-item tokens not separable',
                    'label_vs_human_public': (label == 'supported') == (hj == '公开') if hj != '前提有问题' else None,
                    'adjudication_status': 'provisional (Claude); needs independent double annotation'})
        rec.update({f'score_{k}': (json.dumps(v) if isinstance(v, list) else v) for k, v in s.items()})
        if key in OVR['premise_defect']:
            rec['premise_defect_note'] = OVR['premise_defect'][key]
        out.append(rec)
    keys = []
    for r in out:
        keys += [k for k in r if k not in keys]
    with open(HERE / 'results/per_item_results.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator='\n'); w.writeheader(); w.writerows(out)
    with open(HERE / 'results/per_item_results.jsonl', 'w') as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    aggregate(out)


def aggregate(out):
    agg = []
    def add(table, row, n, d, note=''):
        agg.append({'table': table, 'row': row, 'count': n, 'denominator': d, 'share': round(n / d, 3) if d else None, 'note': note})
    facts = {r['proposition_id']: r for r in out}
    pub = [r for r in facts.values() if r['human_gold'] == 'public']
    add('facts', 'user judged public', len(pub), len(facts))
    add('facts', 'user judged premise problem', sum(r['human_gold'] == 'premise_problem' for r in facts.values()), len(facts))
    add('facts', 'user judged not public', sum(r['human_gold'] == 'not_public' for r in facts.values()), len(facts))
    for k in ('C0_old', 'C1_old', 'C2_old', 'C1_new', 'C2_new'):
        add('B corpus status of public facts', f'supported in {k}', sum(r[f'corpus_status_{k}'] == 'supported' for r in pub), len(pub),
            'complete provisional gold set located verbatim in admissible documents of the layer')
    add('B corpus status of public facts', 'not located in any SEC layer (old T)', sum(r['outside_sec_only'] for r in pub), len(pub))
    for w in ('old', 'new'):
        el = [r for r in out if r[f'bm25_C2_{w}_top10'] is not None]
        for k in (10, 50):
            add(f'C BM25 on C2 ({w} cutoff)', f'complete gold set in top {k}', sum(bool(r[f'bm25_C2_{w}_top{k}']) for r in el), len(el),
                'fact x labeler-premise query; only facts supported in C2 at that cutoff')
    ev = [r for r in out if r.get('evaluated')]
    add('A existing run', 'fact x labeler pairs with an evidence check', len(ev), len(out))
    pc = collections.Counter()
    for r in ev:
        et = json.loads(r.get('score_error_types') or '[]')
        pc[et[0] if et else 'none'] += 1
    for k, v in sorted(pc.items(), key=lambda x: -x[1]):
        add('A existing run: primary cause', k, v, len(ev))
    allt = collections.Counter(t for r in ev for t in json.loads(r.get('score_error_types') or '[]'))
    for k, v in sorted(allt.items(), key=lambda x: -x[1]):
        add('A existing run: any cause (multi-label)', k, v, len(ev))
    scored = [r for r in ev if json.loads(r.get('score_error_types') or '[]')[:1] != ['benchmark_error']]
    add('A existing run', 'label correct vs frozen C0 corpus status (v2 rule)', sum(bool(r['score_label_correct']) for r in scored), len(scored),
        'excludes premise problems and premise defects')
    add('A existing run', 'label agrees with user public/not-public (old v0.6 view)', sum(bool(r['label_vs_human_public']) for r in scored), len(scored))
    sup = [r for r in scored if r['model_label'] == 'supported']
    add('A existing run', 'supported answers with sufficient own citation', sum(r['score_citations_sufficient'] is True for r in sup), len(sup))
    with open(HERE / 'results/aggregate_metrics.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(agg[0]), lineterminator='\n'); w.writeheader(); w.writerows(agg)
    for a in agg:
        print(f"{a['table'][:42]:42} | {a['row'][:60]:60} | {a['count']}/{a['denominator']}")


if __name__ == '__main__':
    main()
