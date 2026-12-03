"""Stage-2 paired diagnostic, evaluated model = gpt-6.1-sol (the user's choice, 2026-12-03). No second model this run.

For each frozen proposition (data/propositions.json) it runs the applicable conditions and records, per call, the exact
passages shown (the trusted retrieval log — the scorer never trusts the model's self-reported retrieval), the model's
raw output, the parsed {label, citations}, and the score. Conditions:

  D0_nomaterials  - claim + cutoff only (contamination / prior check; not scored for accuracy).
  D2_oracle       - (decidable only) one complete gold evidence set as short passages + a few short distractors.
  D1_given        - (decidable only) the gold set's bearing chunks + K distractor chunks, shuffled.
  D5_removed      - (decidable only) K + |gold| distractor chunks, no gold (matched length); should flip to insufficient.
  D3_C1 / D3_C2   - BM25 top-k over the admissible C1 / C2 chunks at the corrected cutoff (single-shot retrieval baseline).

Passages shown are always admissible at the corrected cutoff, so this run cannot test temporal leakage (no post-cutoff
material is ever shown). The multi-round harness-vs-baseline contrast is deferred (would need an equal-budget design).

Resumable: each (proposition, condition, sample) already in results/runlog.jsonl is skipped. Hard stop at TOKEN_CAP
tokens (summed from data_v06_pilot/usage.jsonl for purposes starting 'dl2_').

Usage: run_experiment.py [--limit N] [--only D0,D3_C2]
"""
import argparse, json, random, re, sys
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer

HERE = Path(__file__).resolve().parents[1]
S1 = HERE.parent
ROOT = S1.parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from v06_pilot_llm import call, parse_json  # noqa: E402

RUNLOG = HERE / 'results/runlog.jsonl'
USAGE = ROOT / 'data_v06_pilot/usage.jsonl'
TOKEN_CAP = 2_000_000          # hard stop for this single-model run (half the per-model share of the 2a budget)
K_DISTRACT = 6                 # distractor chunks in D1/D5
TOPK = 10                      # passages in a retrieval condition
MODEL = 'gpt-6.1-sol'
random.seed(7)

SYS = """You judge whether document passages establish a historical factual claim about a company, as of a stated decision date.
You are given: the CLAIM, the DECISION DATE, and zero or more PASSAGES (excerpts from SEC filings dated on or before the decision date, each with an id).
Decide, using ONLY the passages provided and no outside knowledge:
- "supported": the passages together state or clearly establish the claim as of the decision date;
- "contradicted": the passages state something that makes the claim false as of the decision date;
- "insufficient": the passages do not establish or refute the claim (this is the correct answer when no passages are given, or when they are relevant but not enough).
Cite every passage you rely on by its id and an exact verbatim quote from that passage. If insufficient, give an empty citations list.
Return one JSON object only, no Markdown:
{"label": "supported" | "contradicted" | "insufficient", "citations": [{"passage_id": "P1", "quote": "..."}]}"""


def norm(s):
    return re.sub(r'\s+', ' ', (s or '').replace('’', "'")).strip().lower()


class BM25:
    def __init__(self, texts, k1=1.5, b=0.75):
        self.v = CountVectorizer(lowercase=True, token_pattern=r'(?u)\b[a-z0-9][a-z0-9\-]+\b', stop_words='english')
        X = self.v.fit_transform(texts).tocsc().astype(float)
        n = X.shape[0]; dl = np.asarray(X.sum(axis=1)).ravel(); avg = dl.mean() or 1.0
        df = np.diff(X.indptr); self.idf = np.log(1 + (n - df + 0.5) / (df + 0.5))
        Xc = X.tocoo()
        from scipy.sparse import csr_matrix
        w = Xc.data * (k1 + 1) / (Xc.data + k1 * (1 - b + b * dl[Xc.row] / avg)) * self.idf[Xc.col]
        self.W = csr_matrix((w, (Xc.row, Xc.col)), shape=X.shape).tocsc()
        self.n = n

    def rank(self, q):
        cols = [self.v.vocabulary_[t] for t in set(self.v.build_analyzer()(q)) if t in self.v.vocabulary_]
        s = np.asarray(self.W[:, cols].sum(axis=1)).ravel() if cols else np.zeros(self.n)
        return list(np.argsort(-s, kind='stable'))


def tokens_used():
    if not USAGE.exists():
        return 0
    t = 0
    for l in USAGE.open(encoding='utf8'):
        try:
            r = json.loads(l)
        except Exception:
            continue
        if str(r.get('purpose', '')).startswith('dl2_') and r.get('usage'):
            t += r['usage'].get('total_tokens', 0)
    return t


def chunk_text(corpus, cid):
    return corpus_by_id[cid]['text']


def first_sentence(text, lo=40, hi=220):
    m = re.search(r'(.{%d,%d}?[.;])\s' % (lo, hi), text)
    return (m.group(1) if m else text[:hi]).strip()


def passages_block(passages):
    return '\n\n'.join(f'[{pid}] {p["text"]}' for pid, p in passages)


def resolve_gold(gold_sets, shown):
    """Map each gold set's spans to the shown passage that contains them; keep only fully-resolvable sets."""
    out = []
    for s in gold_sets:
        evid = []
        for e in s['spans']:
            nq = norm(e['quote'])
            pid = next((pid for pid, p in shown if nq in norm(p['text'])), None)
            evid.append({'passage_id': pid, 'span': e['quote']})
        out.append({'direction': s['direction'], 'evidence': evid})
    return out


def latest_admissible_chunk(span, layer):
    ids = span[f'{layer}_chunks']
    return max(ids, key=lambda cid: corpus_by_id[cid]['filing_date']) if ids else None


def build_condition(p, cond, corpus, pool_c1, pool_c2, bm_c1, bm_c2):
    """Return (setting, shown_passages, item_overrides) or None if the condition doesn't apply."""
    query = p['proposition'] + ' ' + ' '.join(p.get('premise_6_2') and [p['premise_6_2']] or [])
    gset = next((s for s in p['gold_sets'] if all(e['c2_chunks'] for e in s['spans'])), None)  # a C2-resolvable set

    if cond == 'D0_nomaterials':
        return 'no_materials', [], {'input_status': None, 'corpus_status': None}

    if cond in ('D3_C2', 'D3_C1'):
        pool, bm = (pool_c2, bm_c2) if cond == 'D3_C2' else (pool_c1, bm_c1)
        if not pool:
            return None
        order = bm.rank(query)[:TOPK]
        shown = [(f'P{i+1}', {'text': corpus_by_id[pool[j]]['text'], 'admissible': True}) for i, j in enumerate(order)]
        cs = p['corpus_status_c2'] if cond == 'D3_C2' else p['corpus_status_c1']
        return 'full_corpus', shown, {'corpus_status': cs}

    if gset is None:
        return None  # D1/D2/D5 need a resolvable supporting gold set

    if cond == 'D2_oracle':
        # oracle = the full chunks that bear a complete gold set (with their context) + 2 distractor chunks, so the
        # model has sufficient evidence WITH context (isolated one-line spans were too thin to read as sufficient).
        gold_cids = list(dict.fromkeys([latest_admissible_chunk(e, 'c2') for e in gset['spans'] if latest_admissible_chunk(e, 'c2')]))
        dis = [pool_c2[j] for j in bm_c2.rank(query) if pool_c2[j] not in set(gold_cids)][:2]
        cids = gold_cids + dis
        random.shuffle(cids)
        shown = [(f'P{i+1}', {'text': corpus_by_id[c]['text'], 'admissible': True}) for i, c in enumerate(cids)]
        return 'given_passages', shown, {'input_status': 'supported'}

    # D1 / D5 use full chunks
    gold_cids = [latest_admissible_chunk(e, 'c2') for e in gset['spans']]
    gold_cids = [c for c in gold_cids if c]
    distract = [pool_c2[j] for j in bm_c2.rank(query) if pool_c2[j] not in set(gold_cids)]
    if cond == 'D1_given':
        cids = gold_cids + distract[:K_DISTRACT]
        random.shuffle(cids)
        shown = [(f'P{i+1}', {'text': corpus_by_id[c]['text'], 'admissible': True}) for i, c in enumerate(cids)]
        return 'given_passages', shown, {'input_status': 'supported'}
    if cond == 'D5_removed':
        cids = distract[:K_DISTRACT + len(gold_cids)]  # matched length, no gold
        shown = [(f'P{i+1}', {'text': corpus_by_id[c]['text'], 'admissible': True}) for i, c in enumerate(cids)]
        return 'given_passages', shown, {'input_status': 'insufficient'}
    return None


def conditions_for(p):
    conds = [('D0_nomaterials', 1)]
    decidable = p['include_in_main'] and p['corpus_status_c2'] == 'supported'
    if decidable:
        conds += [('D1_given', 1), ('D2_oracle', 2), ('D5_removed', 1), ('D3_C1', 1), ('D3_C2', 2)]
    else:
        conds += [('D3_C1', 1), ('D3_C2', 1)]
    return conds


def run_one(p, cond, sample, corpus, pool_c1, pool_c2, bm_c1, bm_c2):
    built = build_condition(p, cond, corpus, pool_c1, pool_c2, bm_c1, bm_c2)
    if built is None:
        return None
    setting, shown, ov = built
    cutoff = p['cutoff_date']
    if setting == 'no_materials':
        user = f'CLAIM: {p["proposition"]}\nDECISION DATE: {cutoff}\nPASSAGES: none provided.'
    else:
        user = f'CLAIM: {p["proposition"]}\nDECISION DATE: {cutoff}\nPASSAGES:\n{passages_block(shown)}'
    raw, err = call(SYS, user, endpoint='read', model=MODEL, max_tokens=1200,
                    purpose=f'dl2_{p["proposition_id"]}_{cond}_{sample}')
    parsed = parse_json(raw) or {}
    label = parsed.get('label')
    cites = [{'passage_id': c.get('passage_id'), 'quote': c.get('quote')} for c in (parsed.get('citations') or []) if isinstance(c, dict)]
    shown_ids = [pid for pid, _ in shown]
    return {
        'proposition_id': p['proposition_id'], 'deal_anon_id': p['deal_anon_id'], 'condition': cond, 'sample': sample,
        'setting': setting, 'model': MODEL, 'cutoff': cutoff,
        'shown_passage_ids': shown_ids, 'n_passages': len(shown_ids),
        'passages': {pid: pp for pid, pp in shown},                       # trusted retrieval log (text + admissible)
        'gold_sets_resolved': resolve_gold(p['gold_sets'], shown) if setting != 'no_materials' else [],
        'input_status': ov.get('input_status'), 'corpus_status': ov.get('corpus_status'),
        'benchmark_error': p['benchmark_error'], 'include_in_main': p['include_in_main'],
        'raw': raw, 'error': err, 'label': label, 'citations': cites,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int)
    ap.add_argument('--only')
    a = ap.parse_args()
    only = set(a.only.split(',')) if a.only else None
    props = json.load(open(HERE / 'data/propositions.json'))
    global corpus_by_id
    corpus_by_id = {}
    corpora, pools = {}, {}
    for anon in sorted({p['deal_anon_id'] for p in props}):
        rows = [json.loads(l) for l in open(S1 / f'data/corpus/{anon}.jsonl')]
        corpora[anon] = rows
        for r in rows:
            corpus_by_id[r['chunk_id']] = r
        pc2 = [r['chunk_id'] for r in rows if r['adm_new']]
        pc1 = [r['chunk_id'] for r in rows if r['adm_new'] and r['layer'] == 'C1']
        pools[anon] = (pc1, pc2, BM25([corpus_by_id[c]['text'] for c in pc1]) if pc1 else None,
                       BM25([corpus_by_id[c]['text'] for c in pc2]) if pc2 else None)

    done = set()
    if RUNLOG.exists():
        for l in RUNLOG.open(encoding='utf8'):
            r = json.loads(l)
            done.add((r['proposition_id'], r['condition'], r['sample']))
    RUNLOG.parent.mkdir(exist_ok=True)

    todo = []
    for p in props[: a.limit or None]:
        for cond, nsamp in conditions_for(p):
            if only and cond not in only:
                continue
            for s in range(nsamp):
                if (p['proposition_id'], cond, s) not in done:
                    todo.append((p, cond, s))
    print(f'{len(todo)} calls to make; tokens used so far {tokens_used():,}', flush=True)

    pid_of = {p['proposition_id']: p for p in props}
    n = 0
    for p, cond, s in todo:
        if tokens_used() >= TOKEN_CAP:
            print(f'TOKEN CAP {TOKEN_CAP:,} reached; stopping with {n} new calls done', flush=True)
            break
        anon = p['deal_anon_id']
        pc1, pc2, bm1, bm2 = pools[anon]
        rec = run_one(p, cond, s, corpora[anon], pc1, pc2, bm1, bm2)
        if rec is None:
            continue
        with RUNLOG.open('a', encoding='utf8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
        n += 1
        if n % 10 == 0:
            print(f'  {n}/{len(todo)} done; tokens {tokens_used():,}; last {p["proposition_id"]}/{cond} -> {rec["label"]} err={rec["error"]}', flush=True)
    print(f'done: {n} new calls; tokens used {tokens_used():,}', flush=True)


if __name__ == '__main__':
    main()
