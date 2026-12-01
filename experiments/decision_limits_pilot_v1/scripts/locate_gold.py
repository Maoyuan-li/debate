"""Locate the user's gold evidence for the 45 adjudicated pilot facts, without any model call.

Inputs: data_v06_pilot/human/table1_judgments.json (user adjudication), data_v06_pilot/rq1_v5/* (the two labelers'
premises, keywords and stage-B answers), data_v06_pilot/evidence/* (the C0 packs the labelers actually saw, at old T),
data/corpus/*.jsonl (C1/C2 at both cutoffs, from build_corpus.py).

For every English passage quoted in the user's source note (text inside double quotes, at least 20 characters; parts
around an ellipsis are searched separately and the longest is kept):
  * which corpus documents contain it (normalized: lower case, straight quotes, single spaces), with layer, form,
    filing date and admissibility at the corrected cutoff and at the old T;
  * whether it is in the C0 pack text, and in the 10 chunks the v0.6 TF-IDF retrieval showed each labeler (rebuilt
    deterministically with the pilot's own code).
BM25 (k1 = 1.5, b = 0.75; textbook defaults) over the admissible chunks of C1 and of C2, at each cutoff, with each
labeler's premise plus keywords as query: rank of the first chunk containing a located quote (top-10 and top-50 hits).
Per quote, the BM25 rank of the best admissible chunk containing it (all ranks kept, no top-k cut here).
Output: results/gold_location.jsonl (one row per fact x labeler)
"""
import json, re, sys
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from v06_pilot_common import PILOT, load_pack, retrieve  # noqa: E402
from v06_pilot_rq1 import doc_chunks  # noqa: E402

def norm(s):
    s = (s or '').replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"').replace('®', '')
    return re.sub(r'\s+', ' ', s).strip().lower()

def quotes(src):
    out = []
    for q in re.findall(r'"([^"]{20,})"', src.replace('“', '"').replace('”', '"')):
        parts = [p.strip(' .,;') for p in re.split(r'\.\.\.|…', q)]
        best = max(parts, key=len)
        if len(best) >= 20:
            out.append(best)
    return out

class BM25:
    def __init__(self, texts, k1=1.5, b=0.75):
        self.v = CountVectorizer(lowercase=True, token_pattern=r'(?u)\b[a-z0-9][a-z0-9\-]+\b', stop_words='english')
        X = self.v.fit_transform(texts).tocsc().astype(float)
        n = X.shape[0]; dl = np.asarray(X.sum(axis=1)).ravel(); avg = dl.mean()
        df = np.diff(X.indptr); self.idf = np.log(1 + (n - df + 0.5) / (df + 0.5))
        X = X.tocoo()
        denom = X.data + k1 * (1 - b + b * dl[X.row] / avg)
        from scipy.sparse import csr_matrix
        self.W = csr_matrix((X.data * (k1 + 1) / denom * self.idf[X.col], (X.row, X.col)), shape=X.shape).tocsc()
    def rank(self, q):
        cols = [self.v.vocabulary_[t] for t in set(self.v.build_analyzer()(q)) if t in self.v.vocabulary_]
        s = np.asarray(self.W[:, cols].sum(axis=1)).ravel() if cols else np.zeros(self.W.shape[0])
        return np.argsort(-s, kind='stable')

def main():
    cut = {d['deal_id']: d for d in json.loads((HERE / 'data/cutoffs.json').read_text())}
    pil = {d['deal_id']: d for d in json.loads((PILOT / 'pilot_deals.json').read_text())}
    human = json.loads((PILOT / 'human/table1_judgments.json').read_text())
    gold = json.loads((HERE / 'data/gold_sets_provisional.json').read_text())
    rows = []
    for deal_id in sorted({k.split('|')[0] for k in human}):
        c, d = cut[deal_id], pil[deal_id]
        corpus = [json.loads(l) for l in open(HERE / f"data/corpus/{c['anon_id']}.jsonl")]
        ntext = [norm(x['text']) for x in corpus]
        acq, tgt = load_pack(d['acquirer_cik'], d['T']), load_pack(d['target_cik'], d['T'])
        c0 = doc_chunks(acq, 'ACQUIRER') + doc_chunks(tgt, 'TARGET')
        c0_text = norm(' '.join(t for _, t in c0))
        idx = {}
        for when in ('new', 'old'):
            for layer in ('C1', 'C2'):
                ids = [i for i, x in enumerate(corpus) if x[f'adm_{when}'] and (layer == 'C2' or x['layer'] == 'C1')]
                idx[(when, layer)] = (ids, BM25([corpus[i]['text'] for i in ids]))
        labs = {lab: json.loads((PILOT / f'rq1_v5/{deal_id}__{lab}.json').read_text())['factors'] for lab in ('gpt-6.1-sol', 'gpt-6.2-sol')}
        for key, h in human.items():
            if not key.startswith(deal_id):
                continue
            rid = key.split('|')[1]
            qs = quotes(h['source']) + gold.get(f"{c['anon_id']}-{rid}", {}).get('add_quotes', [])
            loc = []
            for q in qs:
                nq = norm(q)
                hits = [] if q.startswith('NON_SEC:') else [i for i, t in enumerate(ntext) if nq in t]
                docs = {}
                for i in hits:
                    x = corpus[i]
                    docs[x['url']] = {'accession': x['accession'], 'form': x['form'], 'doc_type': x['doc_type'], 'layer': x['layer'],
                                      'filing_date': x['filing_date'], 'adm_new': x['adm_new'], 'adm_old': x['adm_old'],
                                      'company': x['company']}
                loc.append({'quote': q, 'docs': list(docs.values()), 'chunks': hits,
                            'in_c0': (not q.startswith('NON_SEC:')) and nq in c0_text})
            for lab, fac in labs.items():
                f = fac.get(rid, {})
                r = {'fact_id': f"{c['anon_id']}-{rid}", 'deal_id': deal_id, 'anon_id': c['anon_id'], 'rid': rid, 'labeler': lab,
                     'human_judgment': h['judgment'], 'human_source': h['source'], 'human_note': h['note'], 'factor': h['factor'],
                     'premise': f.get('premise'), 'type': f.get('type'), 'class': f.get('class'), 'labeler_quote': f.get('public_quote'),
                     'keywords': f.get('keywords'), 'quotes': loc}
                if f.get('premise') and f.get('type') in ('state', 'internal'):
                    q = f"{f['premise']} {' '.join(map(str, f.get('keywords') or []))}"
                    shown = retrieve(q, c0, 10)
                    st = norm(' '.join(t for _, t in shown))
                    r['in_shown_top10'] = [norm(x['quote']) in st for x in loc]
                    for (when, layer), (ids, bm) in idx.items():
                        order = [ids[o] for o in bm.rank(q)]
                        pos = {cid: k + 1 for k, cid in enumerate(order)}
                        # per quote: best rank of any admissible chunk of this layer containing it (None if not in this layer)
                        r[f'bm25_{when}_{layer}_quote_rank'] = [min((pos[j] for j in x['chunks'] if j in pos), default=None) for x in loc]
                rows.append(r)
        print(c['anon_id'], 'done', flush=True)
    with open(HERE / 'results/gold_location.jsonl', 'w') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(len(rows), 'rows')

if __name__ == '__main__':
    main()
