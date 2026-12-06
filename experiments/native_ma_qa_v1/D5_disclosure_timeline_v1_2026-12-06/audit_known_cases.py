"""Expand manually source-verified examples to exact duplicate contents only."""
import collections,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent;DIR=ROOT/'qwen_review'
read=lambda p:[json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
items=read(DIR/'items.jsonl');byid={x['review_id']:x for x in items}
inputs={x['input_id']:x for x in read(ROOT/'frozen_inputs.jsonl')}
def block(inp,mid):
    pat=r'\n\['+re.escape(mid)+r' \|[^\]]*\] (.*?)(?=\n\[(?:P|A|R|S4_DATA|S4_X\d+) \||\n\n\[COMMON TASK\])'
    m=re.search(pat,inp['user'],re.S);return m.group(1).lower() if m else ''
verified=[]
for seed in read(DIR/'verified_case_seeds.jsonl'):
    orig=byid[seed['review_id']]
    assert seed['model_excerpt'] in ' '.join(str(orig[k]) for k in ['topic','planned_analysis','current_basis','use'])
    for row in items:
        if row['content_sha256']!=orig['content_sha256']:continue
        if seed['kind']=='source_attribution':
            inp=inputs[row['qa_id']+'__'+row['stage']]
            assert seed['needle'] not in block(inp,seed['claimed_material'])
            assert seed['needle'] in block(inp,seed['actual_material'])
        verified.append({**seed,'original_review_id':seed['review_id'],'review_id':row['review_id'],
                         'item_id':row['item_id'],'output_id':row['output_id'],'stage':row['stage']})
(DIR/'verified_cases.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in verified),encoding='utf-8',newline='\n')
summary={'verified_examples':len(verified),'confirmed_factual_output_lower_bound':len({r['output_id'] for r in verified if r['kind'].startswith('factual')}),
         'confirmed_source_attribution_output_lower_bound':len({r['output_id'] for r in verified if r['kind']=='source_attribution'}),
         'not_a_full_error_rate':True,'by_stage':{s:{'factual_output_lower_bound':len({r['output_id'] for r in verified if r['stage']==s and r['kind'].startswith('factual')}),
                                                     'source_attribution_output_lower_bound':len({r['output_id'] for r in verified if r['stage']==s and r['kind']=='source_attribution'})}
                                                   for s in sorted({r['stage'] for r in items})}}
(DIR/'verified_case_summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
print(json.dumps(summary))
