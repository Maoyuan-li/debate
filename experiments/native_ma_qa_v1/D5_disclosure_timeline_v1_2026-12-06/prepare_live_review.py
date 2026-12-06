"""Prepare a content-review inventory; this script never assigns semantic labels."""
import hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'qwen_review'
OUT.mkdir(exist_ok=True)
records=[json.loads(s) for s in (ROOT/'qwen_results_live.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()]
items=[];outputs=[]
for r in records:
    parsed=r.get('parsed');works=(parsed or {}).get('investigation_work',[]) if isinstance(parsed,dict) else []
    recovered=False
    if not isinstance(works,list):works=[]
    if not works and not r.get('json_parse_valid'):
        decoder=json.JSONDecoder()
        for m in re.finditer(r'\{\s*"topic"\s*:',r['raw']):
            try:
                value,_=decoder.raw_decode(r['raw'][m.start():])
                if all(k in value for k in ['topic','planned_analysis','current_basis','use']):works.append(value)
            except ValueError:pass
        recovered=bool(works)
    outputs.append({**r,'works_recovered_for_review_only':recovered,'review_work_count':len(works)})
    for i,w in enumerate(works,1):
        items.append({'review_id':f'Q{len(items)+1:03d}','item_id':r['output_id']+f'#iw{i}',
            'output_id':r['output_id'],'qa_id':r['qa_id'],'stage':r['stage'],'repeat':r['repeat'],
            'recovered_from_format_failure':recovered,
            'content_sha256':hashlib.sha256(json.dumps(w,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),**w})
for name,rows in [('items.jsonl',items),('outputs.jsonl',outputs)]:
    (OUT/name).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8',newline='\n')
print(json.dumps({'outputs':len(outputs),'items':len(items),'unique_contents':len({x['content_sha256'] for x in items}),'semantic_labels_assigned_by_script':0}))
