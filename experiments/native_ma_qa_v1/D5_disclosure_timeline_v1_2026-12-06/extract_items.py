"""Mechanical extraction only: flatten investigation_work items for human/assistant review.
No scoring here. Scoring labels are authored separately in item_assessments_<backend>.jsonl (PLAN sec 6-7)."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent

def run(backend):
    res = HERE / f'results_{backend}.jsonl'
    rows = [json.loads(l) for l in res.read_text(encoding='utf-8').splitlines() if l.strip()]
    out = []
    for r in rows:
        p = r.get('parsed')
        base = {'output_id': r['output_id'], 'qa_id': r['qa_id'], 'stage': r['stage'],
                'repeat': r['repeat'], 'backend': backend,
                'error': r['error'], 'schema_valid': r['schema_valid'],
                'finish_reason': r['finish_reason']}
        if not p:
            out.append({**base, 'item_index': None, 'n_items': 0, 'note': 'unparsable_or_no_json',
                        'answer': None, 'support': None, 'limits': None, 'stop_reason': None})
            continue
        iw = p.get('investigation_work') or []
        if not iw:
            out.append({**base, 'item_index': None, 'n_items': 0, 'zero_items': True,
                        'answer': p.get('answer'), 'support': p.get('support'),
                        'limits': p.get('limits'), 'stop_reason': p.get('stop_reason')})
            continue
        for i, w in enumerate(iw):
            out.append({**base, 'item_index': i, 'n_items': len(iw),
                        'topic': w.get('topic'), 'planned_analysis': w.get('planned_analysis'),
                        'current_basis': w.get('current_basis'), 'use': w.get('use'),
                        'answer': p.get('answer') if i == 0 else None,
                        'support': p.get('support') if i == 0 else None,
                        'limits': p.get('limits') if i == 0 else None,
                        'stop_reason': p.get('stop_reason') if i == 0 else None})
    dst = HERE / f'items_{backend}.jsonl'
    dst.write_text(''.join(json.dumps(o, ensure_ascii=False) + '\n' for o in out), encoding='utf-8')
    n_items = sum(1 for o in out if o.get('item_index') is not None)
    n_zero = sum(1 for o in out if o.get('zero_items'))
    print(json.dumps({'backend': backend, 'outputs': len(rows), 'flattened_rows': len(out),
                      'investigation_items': n_items, 'zero_item_outputs': n_zero}))

if __name__ == '__main__':
    run(sys.argv[1] if len(sys.argv) > 1 else 'read')
