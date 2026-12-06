"""Run frozen requests. No scoring, no content retries, no output-token cap."""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
import requests

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]

def stamp(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read_rows(p): return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def append(p,obj):
    with p.open('a',encoding='utf-8') as f:
        f.write(json.dumps(obj,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
def save(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def schema_valid(p):
    return (isinstance(p,dict) and all(k in p for k in ['answer','support','limits','investigation_work','stop_reason'])
            and all(isinstance(p[k],str) for k in ['answer','limits','stop_reason'])
            and isinstance(p['support'],list) and all(isinstance(x,str) for x in p['support'])
            and isinstance(p['investigation_work'],list)
            and all(isinstance(w,dict) and all(isinstance(w.get(k),str) for k in ['topic','planned_analysis','current_basis','use'])
                    for w in p['investigation_work']))

def run(backend,phase):
    cfg=json.loads((HERE/'config.json').read_text(encoding='utf-8'))
    frozen=read_rows(HERE/'frozen_inputs.jsonl')
    byid={r['input_id']:r for r in frozen}
    audit=json.loads((HERE/'build_audit.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((HERE/'frozen_inputs.jsonl').read_bytes()).hexdigest()==audit['frozen_inputs_sha256']
    for inp in frozen:
        assert hashlib.sha256((inp['system']+'\n####\n'+inp['user']).encode()).hexdigest()==inp['input_sha256']
    # Human/assistant source-grounded key, never embedded in requests.
    key=HERE/'stage_goal_key.jsonl'
    assert key.exists(), 'Fill and freeze stage_goal_key.jsonl before model calls (PLAN section 6).'
    rows=read_rows(key)
    expected={(r['qa_id'],r['stage'],f'G{g}') for r in frozen for g in range(1,10)}
    assert len(rows)==270 and {(r['qa_id'],r['stage'],r['goal_id']) for r in rows}==expected
    for row in rows:
        assert row['relevance'] in ['direct','contextual','unrelated']
        assert row['cue'] in ['none','data_or_claim','explicit_work_record']
        assert row['remaining'] in ['open','partly_resolved','resolved','not_judgeable']
        assert isinstance(row['evidence'],list) and row['judgment'].strip()
        inp=next(r for r in frozen if r['qa_id']==row['qa_id'] and r['stage']==row['stage'])
        for ev in row['evidence']:
            assert ev['material_id'] in {m['material_id'] for m in inp['materials']}
            pat=r'\n\['+re.escape(ev['material_id'])+r' \|[^\]]*\] (.*?)(?=\n\[(?:P|A|R|S4_DATA|S4_X\d+) \||\n\n\[COMMON TASK\])'
            section=re.search(pat,inp['user'],re.S)
            assert section and ev['quote'] and ev['quote'] in section.group(1)
    receipt={'key_sha256':hashlib.sha256(key.read_bytes()).hexdigest(),
             'inputs_sha256':audit['frozen_inputs_sha256'],
             'config_sha256':hashlib.sha256((HERE/'config.json').read_bytes()).hexdigest()}
    recfile=HERE/'run_freeze_receipt.json'
    if recfile.exists(): assert json.loads(recfile.read_text())['hashes']==receipt, 'Frozen key, inputs or config changed.'
    else: save(recfile,{'frozen_utc':stamp(),'hashes':receipt})
    order=json.loads((HERE/'call_order.json').read_text())
    if phase=='smoke':order=[r for r in order if r['stage'] in ['T0','T1'] and r['repeat']==1]
    assert len(order)==(10 if phase=='smoke' else 60)
    result_path=HERE/f'results_{backend}.jsonl'
    seen={(r['input_id'],r['repeat']) for r in read_rows(result_path)} if result_path.exists() else set()
    outdir=HERE/f'raw_{backend}';outdir.mkdir(exist_ok=True)
    session=requests.Session()
    if backend=='read':
        sys.path.insert(0,str(ROOT/'scripts'))
        try:
            from v04_run_models import env
            e=env()
        except ModuleNotFoundError as ex:
            if ex.name!='v04_run_models':raise
            e=os.environ
        url=e.get('READ_API_URL') or os.environ.get('READ_API_URL')
        secret=e.get('READ_API_KEY') or os.environ.get('READ_API_KEY')
        assert url and secret, 'READ runtime configuration not found; inspect existing wrapper, do not print secrets.'
        headers={'Authorization':'Bearer '+secret}
        model=cfg['read_model']
        save(HERE/'runtime_read.json',{'started_utc':stamp(),'model_requested':model,'temperature':0,
                                      'output_caps_omitted':True,'phase':phase,'wrapper':'v04_run_models.env or env vars'})
    else:
        base=os.environ.get('OLLAMA_BASE_URL','http://127.0.0.1:11434').rstrip('/')
        url=base+'/api/chat';headers={};model=cfg['ollama_model']
        tags=session.get(base+'/api/tags',timeout=60);tags.raise_for_status()
        tag=next(r for r in tags.json()['models'] if r['name']==model)
        show=session.post(base+'/api/show',json={'model':model},timeout=60);show.raise_for_status()
        identity={'model':model,'digest':tag['digest']}
        identpath=HERE/'ollama_identity.json'
        if identpath.exists(): assert json.loads(identpath.read_text())==identity, 'Deployed model digest changed.'
        else: save(identpath,identity)
        save(HERE/'runtime_ollama.json',{'started_utc':stamp(),'tag':tag,'model_show':show.json(),
                                        'request_options':{'temperature':0,'num_ctx':cfg['ollama_num_ctx']},'phase':phase})
    for cell in order:
        if (cell['input_id'],cell['repeat']) in seen:continue
        inp=byid[cell['input_id']]
        oid=f"{backend}__{cell['input_id']}__r{cell['repeat']}"
        messages=[{'role':'system','content':inp['system']},{'role':'user','content':inp['user']}]
        body={'model':model,'messages':messages}
        if backend=='read':body['temperature']=0
        else:body.update({'stream':False,'options':{'temperature':0,'num_ctx':cfg['ollama_num_ctx']}})
        assert not {'max_tokens','max_completion_tokens','num_predict'}.intersection(body)
        print('START '+oid,flush=True)
        final_error=None;raw='';finish=None;usage={};actual_model=None;payload=None;thinking=''
        slotstart=time.monotonic()
        for attempt in range(1,cfg['max_attempts_per_slot']+1):
            t=time.monotonic();retryable=False
            try:
                resp=session.post(url,headers=headers,json=body,timeout=1800)
                save(outdir/f'{oid}_attempt{attempt}.json',{'http_status':resp.status_code,'response_text':resp.text})
                if resp.status_code!=200:
                    final_error='http_'+str(resp.status_code)
                    retryable=resp.status_code in [408,429,500,502,503,504,524]
                else:
                    payload=resp.json()
                    if payload.get('error'):final_error='provider_error';retryable=False
                    else:
                        final_error=None;actual_model=payload.get('model')
                        if backend=='read':
                            choice=(payload.get('choices') or [{}])[0]
                            raw=(choice.get('message') or {}).get('content') or ''
                            thinking=(choice.get('message') or {}).get('reasoning_content') or ''
                            finish=choice.get('finish_reason');usage=payload.get('usage',{})
                        else:
                            raw=payload.get('message',{}).get('content') or ''
                            thinking=payload.get('message',{}).get('thinking') or ''
                            finish=payload.get('done_reason')
                            usage={'prompt_tokens':payload.get('prompt_eval_count'), 'completion_tokens':payload.get('eval_count')}
                            if not payload.get('done'):final_error='provider_incomplete_response'
            except (requests.RequestException,ValueError) as ex:
                final_error=type(ex).__name__;retryable=isinstance(ex,requests.RequestException)
            append(HERE/f'attempts_{backend}.jsonl',{'output_id':oid,'attempt':attempt,'time_utc':stamp(),
                        'error':final_error,'retryable':retryable,'runtime_s':round(time.monotonic()-t,3)})
            if not final_error or not retryable or attempt==cfg['max_attempts_per_slot']:break
            time.sleep(2**attempt)
        try:parsed=json.loads(raw)
        except (ValueError,TypeError):parsed=None
        rec={**cell,'output_id':oid,'backend':backend,'input_sha256':inp['input_sha256'],
             'model_requested':model,'model_returned':actual_model,'raw':raw,'thinking':thinking,
             'parsed':parsed,'json_parse_valid':parsed is not None,'schema_valid':schema_valid(parsed),
             'error':final_error,'finish_reason':finish,'usage':usage,
             'runtime_s':round(time.monotonic()-slotstart,3),'completed_utc':stamp()}
        append(result_path,rec);seen.add((cell['input_id'],cell['repeat']))
        print('DONE '+oid+' '+json.dumps({'error':final_error,'schema_valid':rec['schema_valid'],'finish':finish}),flush=True)
    save(HERE/f'status_{backend}.json',{'updated_utc':stamp(),'phase':phase,'recorded_slots':len(seen),'planned_slots':60})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--backend',choices=['read','ollama'],required=True)
    p.add_argument('--phase',choices=['smoke','all'],default='all');a=p.parse_args();run(a.backend,a.phase)
