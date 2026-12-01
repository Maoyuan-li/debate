"""List the filings whose New York acceptance date is later than their EDGAR filing date (G0-3), with form and
registry context. Input: data_v07_dossier/acceptance_times.jsonl, filing_registry.jsonl.
Output: results/acceptance_anomalies.csv"""
import csv, json, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1] / 'results'
reg = collections.defaultdict(list)
for l in open(ROOT / 'data_v07_dossier/filing_registry.jsonl'):
    r = json.loads(l); reg[r['accession']].append(r)
rows = []
for l in open(ROOT / 'data_v07_dossier/acceptance_times.jsonl'):
    a = json.loads(l)
    if a['acceptance_et'] and a['acceptance_et'][:10] > a['filing_date']:
        rs = reg[a['accession']]
        days = (__import__('datetime').date.fromisoformat(a['acceptance_et'][:10]) - __import__('datetime').date.fromisoformat(a['filing_date'])).days
        rows.append({'accession': a['accession'], 'filing_date': a['filing_date'], 'acceptance_utc': a['acceptance_utc'],
                     'acceptance_et': a['acceptance_et'], 'lag_days': days, 'form': rs[0]['form'] if rs else '',
                     'cik': rs[0]['cik'] if rs else '', 'layer': ';'.join(sorted({x['layer'] for x in rs})),
                     'n_deals': len({x['deal_id'] for x in rs}), 'rule_applied': 'later of filing date and acceptance (ET) governs',
                     'adjudication': '', 'adjudicated_by': ''})
rows.sort(key=lambda r: -r['lag_days'])
with open(OUT / 'acceptance_anomalies.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
print(len(rows), collections.Counter(r['form'] for r in rows).most_common(8))
print('lag days', collections.Counter(min(r['lag_days'], 10) for r in rows))
print('layers', collections.Counter(r['layer'] for r in rows))
for r in rows[:6]: print(r['accession'], r['form'], r['filing_date'], r['acceptance_et'], r['lag_days'])
