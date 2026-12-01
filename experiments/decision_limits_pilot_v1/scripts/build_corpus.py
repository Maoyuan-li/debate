"""Build the frozen allowed corpus (layers C1 and C2) for the five pilot deals, at the corrected cutoff and at the old
pilot T, so the same gold facts can be located under both.

For each deal and each party (target, acquirer): every 10-K, 10-K405, 10-KT, 10-Q and 8-K (originals, not /A) from
the SEC submissions API whose filing date lies in [earliest window start, latest cutoff]. Main documents form C1;
EX-99.* exhibits of those 8-Ks are added in C2. All requests go through v04_sec.fetch (cache first, under 10/s).
Text: HTML stripped, whitespace collapsed. Chunks: 1,500 characters, step 1,200 (as in the v0.6 pilot).
Each chunk records accession, document URL, character offset, layer, filing date, acceptance time and, for each of the
two cutoffs, whether it is admissible under cutoff_rule.admissible.

Output: data/corpus/<anon_id>.jsonl (one row per chunk), data/corpus_manifest.csv (one row per document)
"""
import csv, html, json, re, sys, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'scripts')); sys.path.insert(0, str(HERE / 'scripts'))
from v04_sec import fetch, submissions_url  # noqa: E402
from v04_deals import filing_documents  # noqa: E402
from cutoff_rule import admissible, window_start  # noqa: E402

FORMS = {'10-K', '10-K405', '10-KT', '10-Q', '8-K'}
SIZE, STEP = 1500, 1200


def text_of(b):
    s = b.decode('utf-8', 'replace')
    if s.lstrip()[:5] == '%PDF-':
        return None
    s = re.sub(r'(?is)<(script|style|head)[^>]*>.*?</\1>', ' ', s)
    s = re.sub(r'(?is)<ix:header>.*?</ix:header>', ' ', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s).replace('\xa0', ' ')
    return re.sub(r'\s+', ' ', s).strip()


def filings(cik):
    p = json.loads(fetch(submissions_url(cik)))
    blocks = [p['filings']['recent']] + [json.loads(fetch('https://data.sec.gov/submissions/' + f['name'])) for f in p['filings'].get('files', [])]
    out = []
    for b in blocks:
        for form, fd, acc, doc, at in zip(b['form'], b['filingDate'], b['accessionNumber'], b['primaryDocument'], b['acceptanceDateTime']):
            out.append({'form': form, 'filing_date': fd, 'accession': acc, 'primary_document': doc, 'acceptance_utc': at})
    return p.get('name'), out


def main():
    cut = json.loads((HERE / 'data/cutoffs.json').read_text())
    (HERE / 'data/corpus').mkdir(parents=True, exist_ok=True)
    man = []
    for d in cut:
        cuts = {'new': dt.date.fromisoformat(d['cutoff_date']), 'old': dt.date.fromisoformat(d['old_T'])}
        lo, hi = min(window_start(c) for c in cuts.values()), max(cuts.values())
        docs = []
        for role, cik in (('target', d['target_cik']), ('acquirer', d['acquirer_cik'])):
            name, fl = filings(cik)
            for f in fl:
                if f['form'] in FORMS and lo.isoformat() <= f['filing_date'] <= hi.isoformat():
                    folder = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{f['accession'].replace('-', '')}/"
                    docs.append({**f, 'role': role, 'cik': cik, 'company': name, 'doc_type': 'main', 'layer': 'C1',
                                 'url': folder + f['primary_document']})
        eights = [x for x in docs if x['form'] == '8-K']

        def ex99(x):
            try:
                ds = filing_documents(x['cik'], x['accession'])
            except Exception as e:
                return [{'error': f'index:{type(e).__name__}', **x}]
            return [{**x, 'doc_type': t['type'].upper(), 'layer': 'C2',
                     'url': 'https://www.sec.gov' + t['href'] if t['href'].startswith('/') else t['href']}
                    for t in ds if re.match(r'EX-99(\.|$)', t['type'].upper())]
        with ThreadPoolExecutor(4) as ex:
            for got in ex.map(ex99, eights):
                docs += [g for g in got if 'error' not in g]
                man += [{'anon_id': d['anon_id'], 'url': g['url'], 'status': g['error']} for g in got if 'error' in g]

        def load(x):
            try:
                t = text_of(fetch(x['url']))
                return x, t, 'ok' if t else 'pdf_or_binary'
            except Exception as e:
                return x, None, f'error:{type(e).__name__}'
        n = 0
        with open(HERE / f"data/corpus/{d['anon_id']}.jsonl", 'w') as out, ThreadPoolExecutor(4) as ex:
            for x, t, st in ex.map(load, docs):
                adm = {k: admissible(x['filing_date'], x['acceptance_utc'], c) for k, c in cuts.items()}
                man.append({'anon_id': d['anon_id'], 'role': x['role'], 'cik': x['cik'], 'form': x['form'], 'doc_type': x['doc_type'],
                            'layer': x['layer'], 'accession': x['accession'], 'filing_date': x['filing_date'],
                            'acceptance_utc': x['acceptance_utc'], 'url': x['url'], 'status': st, 'chars': len(t or ''),
                            'admissible_new': adm['new'][0], 'reason_new': adm['new'][1],
                            'admissible_old': adm['old'][0], 'reason_old': adm['old'][1]})
                if not t:
                    continue
                for i in range(0, max(1, len(t) - SIZE + STEP), STEP):
                    out.write(json.dumps({'chunk_id': f"{x['accession']}|{x['url'].rsplit('/', 1)[-1]}|{i}", 'accession': x['accession'],
                                          'url': x['url'], 'offset': i, 'role': x['role'], 'company': x['company'], 'form': x['form'],
                                          'doc_type': x['doc_type'], 'layer': x['layer'], 'filing_date': x['filing_date'],
                                          'adm_new': adm['new'][0], 'adm_old': adm['old'][0], 'text': t[i:i + SIZE]}) + '\n')
                    n += 1
        print(d['anon_id'], d['target'], 'docs', len(docs), 'chunks', n, flush=True)
    with open(HERE / 'data/corpus_manifest.csv', 'w', newline='') as f:
        keys = ['anon_id', 'role', 'cik', 'form', 'doc_type', 'layer', 'accession', 'filing_date', 'acceptance_utc', 'url', 'status',
                'chars', 'admissible_new', 'reason_new', 'admissible_old', 'reason_old']
        w = csv.DictWriter(f, fieldnames=keys, extrasaction='ignore', lineterminator='\n'); w.writeheader(); w.writerows(man)


if __name__ == '__main__':
    main()
