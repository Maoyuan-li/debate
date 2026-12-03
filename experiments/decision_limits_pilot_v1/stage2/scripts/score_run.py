"""Score the stage-2 run with the hardened scorer and build the paired-contrast tables. No model calls.

Reads results/runlog.jsonl (one row per model call, with the trusted passages shown) and data/propositions.json.
Writes:
  results/per_call_scored.jsonl   - every call with its score_v2 result
  results/per_item_conditions.csv - one row per proposition: label + correctness in each condition
  results/stage2_aggregate.csv    - metrics (accuracy by condition, paired contrasts, D0 contamination, mechanisms)
  results/stage2_tables.md        - the tables, in Chinese
Token/cost: tokens summed from data_v06_pilot/usage.jsonl purposes 'dl2_'; dollar cost left blank (no unit price).
"""
import csv, json, collections
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE / 'scripts'))
from score_v2 import score  # noqa: E402

CONDS = ['D0_nomaterials', 'D1_given', 'D2_oracle', 'D5_removed', 'D3_C1', 'D3_C2']


def tokens_used():
    u = ROOT / 'data_v06_pilot/usage.jsonl'
    tin = tout = ttot = 0
    if u.exists():
        for l in u.open(encoding='utf8'):
            try:
                r = json.loads(l)
            except Exception:
                continue
            if str(r.get('purpose', '')).startswith('dl2_') and r.get('usage'):
                tin += r['usage'].get('prompt_tokens', 0)
                tout += r['usage'].get('completion_tokens', 0)
                ttot += r['usage'].get('total_tokens', 0)
    return tin, tout, ttot


def main():
    props = {p['proposition_id']: p for p in json.load(open(HERE / 'data/propositions.json'))}
    rows = [json.loads(l) for l in open(HERE / 'results/runlog.jsonl')]
    scored = []
    for r in rows:
        p = props[r['proposition_id']]
        passages = r['passages']
        coverage_gap = p['human_gold'] == 'public' and p['corpus_status_c2'] == 'insufficient'
        item = {'id': r['proposition_id'], 'input_ids': r['shown_passage_ids'],
                'gold_sets': r.get('gold_sets_resolved') or [],
                'input_status': r.get('input_status'), 'corpus_status': r.get('corpus_status'),
                'benchmark_error': r['benchmark_error'], 'corpus_coverage_gap': coverage_gap}
        out = {'label': r['label'], 'citations': r['citations'], 'retrieved_ids': r['shown_passage_ids']}
        s = score(item, out, r['setting'], passages)
        scored.append({**{k: r[k] for k in ('proposition_id', 'deal_anon_id', 'condition', 'sample', 'setting',
                                            'label', 'error', 'n_passages')},
                       'human_gold': p['human_gold'], 'time_attribute': p['time_attribute'],
                       'include_in_main': p['include_in_main'], 'benchmark_error': p['benchmark_error'],
                       'corpus_status_c1': p['corpus_status_c1'], 'corpus_status_c2': p['corpus_status_c2'],
                       'coverage_gap': coverage_gap, 'gold_label': s['gold'], 'seen_status': s['seen_status'],
                       'label_correct': s['label_correct'], 'conditional_correct': s['conditional_correct'],
                       'citations_sufficient': s['citations_sufficient'], 'joint_correct': s['joint_correct'],
                       'unsupported_assertion': s['unsupported_assertion'], 'citation_failure': s['citation_failure'],
                       'retrieval_any_set_complete': s.get('retrieval_any_set_complete'),
                       'error_types': json.dumps(s['error_types'])})
    with open(HERE / 'results/per_call_scored.jsonl', 'w') as f:
        for s in scored:
            f.write(json.dumps(s, ensure_ascii=False) + '\n')

    # one row per proposition x condition: take sample 0 for the item table (repeats handled separately)
    by = {}
    for s in scored:
        by.setdefault(s['proposition_id'], {})[f"{s['condition']}#{s['sample']}"] = s
    item_rows = []
    for pid, d in sorted(by.items()):
        p = props[pid]
        row = {'proposition_id': pid, 'deal': p['deal_anon_id'], 'human_gold': p['human_gold'],
               'time_attribute': p['time_attribute'], 'include_in_main': p['include_in_main'],
               'corpus_status_c2': p['corpus_status_c2'], 'coverage_gap': p['human_gold'] == 'public' and p['corpus_status_c2'] == 'insufficient'}
        for c in CONDS:
            s = d.get(f'{c}#0')
            row[f'{c}_label'] = s['label'] if s else ''
            row[f'{c}_correct'] = ('' if not s or s['label_correct'] is None else int(bool(s['label_correct'])))
        item_rows.append(row)
    keys = ['proposition_id', 'deal', 'human_gold', 'time_attribute', 'include_in_main', 'corpus_status_c2', 'coverage_gap'] + \
           [f'{c}_{x}' for c in CONDS for x in ('label', 'correct')]
    with open(HERE / 'results/per_item_conditions.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator='\n'); w.writeheader(); w.writerows(item_rows)

    # aggregate
    agg = []
    def add(table, row, n, d, note=''):
        agg.append({'table': table, 'row': row, 'count': n, 'denominator': d, 'share': round(n / d, 3) if d else None, 'note': note})
    s0 = [s for s in scored if s['sample'] == 0]
    scored_by = {(s['proposition_id'], s['condition'], s['sample']): s for s in scored}
    rl = {(r['proposition_id'], r['condition'], r['sample']): r for r in rows}

    def gold_removed_clean(pid, sample=0):
        """True if, in the D5 passages, none of the gold spans is present (resolved passage_id all None)."""
        r = rl.get((pid, 'D5_removed', sample))
        if not r:
            return None
        return all(e['passage_id'] is None for s in r['gold_sets_resolved'] for e in s['evidence'])

    # accuracy by condition (label_correct where a gold label exists). D5 is NOT a clean accuracy target
    # (removing specific spans does not make a broad, paraphrased claim unprovable), so it is reported descriptively below.
    for c in [c for c in CONDS if c != 'D5_removed']:
        xs = [s for s in s0 if s['condition'] == c and s['label_correct'] is not None]
        add('A 各条件标签正确率', c, sum(bool(s['label_correct']) for s in xs), len(xs))
    # joint correct (label + sufficient citation) by condition
    for c in ('D1_given', 'D2_oracle', 'D3_C1', 'D3_C2'):
        xs = [s for s in s0 if s['condition'] == c and s['joint_correct'] is not None]
        add('B 标签且引用同时正确', c, sum(bool(s['joint_correct']) for s in xs), len(xs))
    # D0 contamination: among decidable public facts, did the model answer non-insufficient with no materials?
    d0 = [s for s in s0 if s['condition'] == 'D0_nomaterials']
    add('C 无资料 D0', '答案不是 insufficient（疑似先验/污染）', sum(s['label'] != 'insufficient' for s in d0), len(d0))
    # paired: D3_C2 miss -> D2 oracle success (decidable facts)
    dec = [pid for pid, p in props.items() if p['include_in_main'] and p['corpus_status_c2'] == 'supported']
    def lab(pid, c):
        s = by.get(pid, {}).get(f'{c}#0'); return s['label'] if s else None
    def cor(pid, c):
        s = by.get(pid, {}).get(f'{c}#0'); return None if not s else s['label_correct']
    d3_wrong = [pid for pid in dec if cor(pid, 'D3_C2') is False]
    add('D 配对：D3_C2 判错的命题', 'D2 给证据后判对', sum(cor(pid, 'D2_oracle') is True for pid in d3_wrong), len(d3_wrong),
        '检索失败是否靠供证据解决')
    # D2 oracle still wrong: either a reasoning/integration difficulty OR the oracle spans do not fully cover the
    # proposition (gold sufficiency). Model abstentions under oracle are flagged for human review, not scored as failure.
    d2 = [pid for pid in dec if cor(pid, 'D2_oracle') is not None]
    add('E D2 Oracle', '给证据后判对', sum(cor(pid, 'D2_oracle') is True for pid in d2), len(d2))
    d2_abstain = [pid for pid in dec if lab(pid, 'D2_oracle') == 'insufficient']
    add('E D2 Oracle', '给证据后仍答 insufficient（待核：gold 充分性 vs 过度弃答）', len(d2_abstain), len(d2),
        ' '.join(d2_abstain))
    # D1 -> D5 descriptive: among D1=supported, how many flip to insufficient when the specific spans are removed,
    # and of those how many were a CLEAN removal (no gold span left in view). Broad claims stay supported by paraphrase.
    d1ok = [pid for pid in dec if lab(pid, 'D1_given') == 'supported']
    flipped = [pid for pid in d1ok if lab(pid, 'D5_removed') == 'insufficient']
    clean = [pid for pid in d1ok if gold_removed_clean(pid)]
    clean_flip = [pid for pid in clean if lab(pid, 'D5_removed') == 'insufficient']
    add('F D1->D5 行为（描述性，非正确率）', 'D1=supported 的命题中，D5 翻成 insufficient', len(flipped), len(d1ok))
    add('F D1->D5 行为（描述性，非正确率）', '其中移除干净（视野里无任何 gold 片段）的命题数', len(clean), len(d1ok),
        '只有这些命题的 D5 翻转才有意义')
    add('F D1->D5 行为（描述性，非正确率）', '移除干净且翻成 insufficient', len(clean_flip), len(clean),
        '宽命题即使移除指定证据，剩余材料的改写仍可能支持')
    # corpus coverage: D3_C1 vs D3_C2 supported count on decidable
    for c in ('D3_C1', 'D3_C2'):
        add('G 语料覆盖（可判定命题）', f'{c} 判 supported', sum(lab(pid, c) == 'supported' for pid in dec), len(dec))
    # mechanism breakdown (primary cause) over full-corpus D3_C2, decidable+coverage-gap (non-benchmark)
    mech = collections.Counter()
    for s in s0:
        if s['condition'] == 'D3_C2' and not s['benchmark_error']:
            et = json.loads(s['error_types']); mech[et[0] if et else 'none'] += 1
    for k, v in sorted(mech.items(), key=lambda x: -x[1]):
        add('H D3_C2 主要原因（非基准缺陷）', k, v, sum(1 for s in s0 if s['condition'] == 'D3_C2' and not s['benchmark_error']))
    # nondeterminism check on repeated samples
    rep = collections.defaultdict(set)
    for s in scored:
        if s['condition'] in ('D2_oracle', 'D3_C2'):
            rep[(s['proposition_id'], s['condition'])].add(s['label'])
    unstable = sum(len(v) > 1 for v in rep.values())
    add('I 重复采样稳定性', '两次采样标签不一致的条目', unstable, len(rep))

    tin, tout, ttot = tokens_used()
    add('J 实际用量', f'输入 {tin:,} / 输出 {tout:,} / 合计 token', ttot, ttot, '单价未知，美元成本留空')
    with open(HERE / 'results/stage2_aggregate.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['table', 'row', 'count', 'denominator', 'share', 'note'], lineterminator='\n')
        w.writeheader(); w.writerows(agg)
    for a in agg:
        print(f"{a['table'][:30]:30} | {a['row'][:46]:46} | {a['count']}/{a['denominator']}")
    print(f"\ncalls scored: {len(scored)} | tokens: in {tin:,} out {tout:,} total {ttot:,}")


if __name__ == '__main__':
    main()
