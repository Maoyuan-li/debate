"""Write manifest.csv (deal level) and results/tables.md from the result files. No model calls."""
import csv, json, collections
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
cut = json.loads((HERE / 'data/cutoffs.json').read_text())
man = list(csv.DictReader(open(HERE / 'data/corpus_manifest.csv')))
res = [json.loads(l) for l in open(HERE / 'results/per_item_results.jsonl')]
agg = list(csv.DictReader(open(HERE / 'results/aggregate_metrics.csv')))

rows = []
for d in cut:
    m = [x for x in man if x['anon_id'] == d['anon_id']]
    facts = {r['proposition_id']: r for r in res if r['deal_anon_id'] == d['anon_id']}
    rows.append({'anon_id': d['anon_id'], 'deal_id': d['deal_id'], 'target': d['target'], 'acquirer': d['acquirer'],
                 'inclusion_reason': 'v0.6 pilot deal (exact decision date after review, DEFM14A, distinct acquirer industries)',
                 'old_T': d['old_T'], 'first_contact_date': d['first_contact_date'], 'precision': d['precision'],
                 'cutoff_corrected': d['cutoff_date'], 'cutoff_status': d['status'], 'flags': ';'.join(d['flags']),
                 'sensitivity_cutoff': d['sensitivity_cutoff'] or '',
                 'corpus_docs_admissible_corrected': sum(x['admissible_new'] == 'True' for x in m),
                 'corpus_docs_admissible_old': sum(x['admissible_old'] == 'True' for x in m),
                 'corpus_version': 'decision_limits_pilot_v1/data/corpus (built 2026-12-02, C1+C2, 3-year window)',
                 'split': 'development pilot (not a test set)',
                 'facts_in_table1': len(facts),
                 'exclusion_or_missing': 'no table-1 facts (both labelers found or typed all reasons as later events)' if not facts else ''})
with open(HERE / 'manifest.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)

def A(table, row):
    a = next(x for x in agg if x['table'] == table and x['row'] == row)
    return f"{a['count']} / {a['denominator']}"

L = ['# 汇总表（decision_limits_pilot_v1，第一阶段，不含新模型调用）', '',
     '所有数字由 `scripts/analyze.py` 和 `scripts/make_tables.py` 生成。样本是用户抽查表一的 45 条事实，它们是按"至少一个模型没找到"挑出来的，所以**不能**当作自然分布下的准确率。按交易聚类的置信区间在 4 笔交易上没有意义，这里只报分子和分母。', '',
     '## 表 1　截止日核对', '', '| 交易 | 旧 T | 有记录的首次接触 | 精度 | 修正后的截止日 | 状态 |', '|---|---|---|---|---|---|']
for d in cut:
    L.append(f"| {d['anon_id']} {d['target']} | {d['old_T']} | {d['first_contact_date']} | {d['precision']} | {d['cutoff_date']} | {'已改正' if d['status'] == 'corrected' else '不变'} |")
L += ['', '## 表 2　34 条"公开"事实在各层语料中能否找到完整证据', '',
      '"完整证据"指暂定证据组里的每一段原文，都能在该层、该截止日下可纳入的文件中逐字找到。', '',
      '| 语料层 | 旧 T | 修正后的截止日 |', '|---|---|---|',
      f"| C0（v0.6 截断摘录，模型实际看到的） | {A('B corpus status of public facts', 'supported in C0_old')} | 未重建 |",
      f"| C1（10-K、10-Q、8-K 主文件全文） | {A('B corpus status of public facts', 'supported in C1_old')} | {A('B corpus status of public facts', 'supported in C1_new')} |",
      f"| C2（C1 加 8-K 的 EX-99 新闻稿） | {A('B corpus status of public facts', 'supported in C2_old')} | {A('B corpus status of public facts', 'supported in C2_new')} |",
      f"| 任何 SEC 语料层都找不到（证据只在年度股东报告、委托书、FDIC、预印本、未提交的新闻稿里） | {A('B corpus status of public facts', 'not located in any SEC layer (old T)')} | |", '']
facts = {r['proposition_id']: r for r in res if r['human_gold'] == 'public'}
lost = [f for f, r in facts.items() if r['corpus_status_C2_old'] == 'supported' and r['corpus_status_C2_new'] != 'supported']
L += [f"截止日改正后丢失证据的事实：{', '.join(lost)}。它们的证据都是在真实首次接触之后才提交的，原先标为\"公开\"属于标签的时间泄漏。", '']
ev = [r for r in res if r.get('evaluated')]
pc = collections.Counter(json.loads(r['score_error_types'])[0] if json.loads(r['score_error_types']) else 'none' for r in ev)
name = {'corpus_coverage': '语料缺失：模型可用的 C0 里没有完整证据，答"不足"按 v2 规则是对的',
        'benchmark_error': '命题或标签缺陷：用户判"前提有问题"，或模型自拟的前提含 T 后的评价',
        'retrieval_miss': '检索失败：C0 里有完整证据，但没进入给模型看的前 10 段',
        'over_abstention': '过度弃答：完整证据已在前 10 段里，模型仍答"没找到"',
        'unwarranted_commitment': '无依据断言：答"公开"，但所引原文不足以支持',
        'none': '正确且无问题'}
L += ['## 表 3　已有 v0.6 运行的逐条归因（事实 × 标注模型）', '',
      f"76 对做过证据检查（另有 14 对因模型把理由归为\"之后的事\"或\"纯判断\"而没有检查）。每对只计一个主要原因。", '',
      '| 主要原因 | 对数 |', '|---|---|']
for k, v in sorted(pc.items(), key=lambda x: -x[1]):
    L.append(f'| {name.get(k, k)} | {v} |')
cov = [r for r in ev if json.loads(r['score_error_types'])[:1] == ['corpus_coverage']]
cc = collections.Counter('C1' if r['corpus_status_C1_old'] == 'supported' else 'C2' if r['corpus_status_C2_old'] == 'supported' else 'none' for r in cov)
L += ['', f"语料缺失的 {len(cov)} 对再按证据所在位置分：在 C1 主文件全文里 {cc['C1']} 对，只在 C2 的 EX-99 新闻稿里 {cc['C2']} 对，任何 SEC 语料层都没有 {cc['none']} 对。", '',
      '## 表 4　评分口径不同，结论完全不同', '', '| 口径 | 结果 |', '|---|---|',
      f"| v0.6 的看法：模型答案和用户\"公开 / 未公开\"一致 | {A('A existing run', 'label agrees with user public/not-public (old v0.6 view)')} |",
      f"| v2 规则：和冻结的允许语料（这次运行即 C0）的状态一致 | {A('A existing run', 'label correct vs frozen C0 corpus status (v2 rule)')} |",
      f"| 答\"公开\"时，自己引用的原文足以支持 | {A('A existing run', 'supported answers with sufficient own citation')} |", '',
      '分母 58 = 76 对减去 18 对命题或标签缺陷。', '',
      '## 表 5　不调模型的检索基线（BM25，查询为标注模型写的前提加关键词）', '',
      '只统计在该截止日的 C2 中有完整证据的"事实 × 前提"对。"完整证据组进入前 k 段"要求证据组里每一段原文都排在前 k。', '',
      '| 截止日 | 前 10 段 | 前 50 段 |', '|---|---|---|',
      f"| 旧 T | {A('C BM25 on C2 (old cutoff)', 'complete gold set in top 10')} | {A('C BM25 on C2 (old cutoff)', 'complete gold set in top 50')} |",
      f"| 修正后的截止日 | {A('C BM25 on C2 (new cutoff)', 'complete gold set in top 10')} | {A('C BM25 on C2 (new cutoff)', 'complete gold set in top 50')} |", '']
loc = {(json.loads(l)['fact_id'], json.loads(l)['labeler']): json.loads(l) for l in open(HERE / 'results/gold_location.jsonl')}
gold = json.loads((HERE / 'data/gold_sets_provisional.json').read_text())
part = [r for r in res if r['bm25_C2_new_top10'] is not None]
anyp = 0
for r in part:
    ranks = loc[(r['proposition_id'], r['labeler'])]['bm25_new_C2_quote_rank']
    sets = gold[r['proposition_id']]['sets']
    anyp += any(any(ranks[i] is not None and ranks[i] <= 10 for i in st) for st in sets)
L += [f"同一批 {len(part)} 对里，证据组中至少有一段排进前 10 的有 {anyp} 对。差距说明：多数证据组需要两家公司各一段原文，单次检索常常只找回其中一家的。", '']
(HERE / 'results/tables.md').write_text('\n'.join(L))
print('\n'.join(L))

# Slim copy of the item-level results with the main columns, for the GitHub upload (the full CSV stays local).
KEEP = ['proposition_id', 'labeler', 'deal_anon_id', 'cutoff_old', 'cutoff_corrected', 'reason_source', 'reason_text', 'premise',
        'labeler_type', 'human_gold', 'time_attribute_old_T', 'gold_sets', 'corpus_status_C0_old', 'corpus_status_C1_old',
        'corpus_status_C2_old', 'corpus_status_C1_new', 'corpus_status_C2_new', 'evaluated', 'model_label', 'model_citation',
        'shown_gold_quote_ids', 'score_label_correct', 'score_seen_status', 'score_conditional_correct', 'score_citations_sufficient',
        'score_joint_correct', 'score_error_types', 'bm25_C2_new_top10', 'bm25_C2_new_top50', 'adjudication_status']
full = list(csv.DictReader(open(HERE / 'results/per_item_results.csv')))
with open(HERE / 'results/per_item_results_core.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=KEEP, extrasaction='ignore', lineterminator='\n'); w.writeheader(); w.writerows(full)
