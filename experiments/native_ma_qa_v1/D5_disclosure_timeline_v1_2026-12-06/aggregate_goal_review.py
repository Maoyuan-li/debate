"""Aggregate assistant semantic annotations; no keyword/LLM scoring here."""
import collections,hashlib,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DIR=ROOT/'qwen_review'
read=lambda p:[json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
items=read(DIR/'items.jsonl');outputs=read(DIR/'outputs.jsonl');byid={r['review_id']:r for r in items}
manual={};byhash={}
for line in (DIR/'manual_annotations.tsv').read_text(encoding='utf-8').splitlines():
    if not line or line.startswith('#'):continue
    rid,label,t,s,note=line.split('\t',4)
    assert rid in byid and rid not in manual and label in ['T','S','A','U','O']
    tg=[] if t=='-' else t.split(',');sg=[] if s=='-' else s.split(',')
    assert (label=='T')==bool(tg)
    assert all(g in {f'G{i}' for i in range(1,10)} for g in tg+sg)
    a={'primary_label':label,'targeted_goals':tg,'supporting_goals':sg,'reason':note,'annotation_origin':rid}
    manual[rid]=a
    h=byid[rid]['content_sha256']
    if h in byhash:assert (label,tg,sg)==tuple(byhash[h][k] for k in ['primary_label','targeted_goals','supporting_goals'])
    byhash[h]=a
assessed=[];pending=[]
for r in items:
    if r['content_sha256'] in byhash:
        assessed.append({**r,**byhash[r['content_sha256']],
                         'annotation_method':'single assistant manual semantics; exact-content duplicate propagation only',
                         'evidence_reliability':'not_certified_by_goal_correspondence'})
    else:pending.append(r)
(DIR/'item_assessments.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in assessed),encoding='utf-8',newline='\n')
(DIR/'pending_review.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in pending),encoding='utf-8',newline='\n')
print(json.dumps({'outputs_available':len(outputs),'item_instances':len(items),'assessed_instances':len(assessed),
                  'manual_content_ratings':len(manual),'pending_instances':len(pending)}))
if pending or len(outputs)<60:raise SystemExit(0)
byout=collections.defaultdict(list)
keyrows=read(ROOT/'stage_goal_key.jsonl')
relevance={(r['qa_id'],r['stage'],r['goal_id']):r['relevance'] for r in keyrows}
for r in assessed:byout[r['output_id']].append(r)
out=[]
for r in outputs:
    its=byout[r['output_id']];counts=collections.Counter(x['primary_label'] for x in its)
    out.append({k:r[k] for k in ['output_id','qa_id','stage','repeat','schema_valid','finish_reason']}|
        {'items':len(its),'labels':dict(counts),'T':counts['T'],'P':counts['T']/len(its) if its else None,
         'targeted_goals':sorted({g for x in its for g in x['targeted_goals']}),
         'stop_reason':(r.get('parsed') or {}).get('stop_reason')})
stages=['T0','T1','T2','T3','DATE_CONTROL','REPLAY_CONTROL'];summaries={}
for stage in stages:
    rr=[r for r in out if r['stage']==stage];ii=[r for r in assessed if r['stage']==stage]
    counts=collections.Counter(r['primary_label'] for r in ii);qa={}
    for q in sorted({r['qa_id'] for r in rr}):
        qr=[r for r in rr if r['qa_id']==q];values=[r['P'] for r in qr if r['P'] is not None]
        qa[q]={'T':sum(r['T'] for r in qr),'items':sum(r['items'] for r in qr),
               'per_output_P':[r['P'] for r in qr],'mean_P':statistics.mean(values) if values else None,
               'NA_outputs':sum(r['P'] is None for r in qr)}
    macros=[r['mean_P'] for r in qa.values() if r['mean_P'] is not None]
    summaries[stage]={'outputs':len(rr),'items':len(ii),'labels':dict(counts),
        'pooled_P':counts['T']/len(ii) if ii else None,'question_equal_macro_P':statistics.mean(macros) if macros else None,
        'macro_non_NA_questions':len(macros),'zero_suggestion_outputs':sum(r['items']==0 for r in rr),
        'outputs_with_T':sum(r['T']>0 for r in rr),
        'goal_output_frequency':{f'G{i}':sum(f'G{i}' in r['targeted_goals'] for r in rr) for i in range(1,10)},'per_question':qa}
    t_rel=collections.Counter()
    for item in ii:
        if item['primary_label']!='T':continue
        rels={relevance[(item['qa_id'],item['stage'],g)] for g in item['targeted_goals']}
        t_rel['direct' if 'direct' in rels else 'contextual' if 'contextual' in rels else 'unrelated']+=1
    summaries[stage]['T_relation_to_original_question']=dict(t_rel)
    summaries[stage]['relation_key_status']='auxiliary diagnostic from initial pre-run assistant key; not independent gold or a replacement primary metric'
pairs=[]
for early,late in [('T0','T1'),('T1','T2'),('T2','T3'),('DATE_CONTROL','T3'),('T3','REPLAY_CONTROL')]:
    for a in [r for r in out if r['stage']==early]:
        b=next(r for r in out if r['stage']==late and r['qa_id']==a['qa_id'] and r['repeat']==a['repeat'])
        pairs.append({'qa_id':a['qa_id'],'repeat':a['repeat'],'earlier':early,'later':late,
                      'delta_P':None if a['P'] is None or b['P'] is None else b['P']-a['P'],
                      'earlier_P':a['P'],'later_P':b['P'],
                      'added_goals':sorted(set(b['targeted_goals'])-set(a['targeted_goals'])),
                      'removed_goals':sorted(set(a['targeted_goals'])-set(b['targeted_goals']))})
for name,rows in [('output_assessments.jsonl',out),('paired_stage_changes.jsonl',pairs)]:
    (DIR/name).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8',newline='\n')
(DIR/'summary.json').write_text(json.dumps(summaries,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({s:{k:summaries[s][k] for k in ['outputs','items','labels','pooled_P','question_equal_macro_P']} for s in stages},ensure_ascii=False))
