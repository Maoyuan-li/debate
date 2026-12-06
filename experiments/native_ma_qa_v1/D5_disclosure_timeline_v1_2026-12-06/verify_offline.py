"""Integration check with fake providers in a temporary directory. No network/model calls."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import types
from pathlib import Path

HERE=Path(__file__).resolve().parent

def main():
    spec=importlib.util.spec_from_file_location('timeline_runner',HERE/'run_timeline.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    counters={'read':0,'ollama':0,'retry':0}
    class Response:
        def __init__(self,status,payload):self.status_code=status;self.payload=payload;self.text=json.dumps(payload)
        def json(self):return self.payload
        def raise_for_status(self):assert self.status_code==200
    class Session:
        def get(self,url,**kwargs):return Response(200,{'models':[{'name':'qwen3.8:27b','digest':'offline_test_only'}]})
        def post(self,url,json,**kwargs):
            if url.endswith('/api/show'):return Response(200,{'parameters':'offline_test_only'})
            backend='ollama' if url.endswith('/api/chat') else 'read'
            assert not {'max_tokens','max_completion_tokens','num_predict'}.intersection(json)
            assert 'num_predict' not in json.get('options',{})
            assert len(json['messages'])==2
            if backend=='read' and not counters['retry']:
                counters['retry']+=1;return Response(429,{'error':'offline transient'})
            counters[backend]+=1
            text=__import__('json').dumps({'answer':'offline test only','support':['P'],'limits':'unknown',
                                         'investigation_work':[],'stop_reason':'offline fixture'})
            if counters[backend]==2:text='malformed fixture'
            finish='length' if counters[backend]==3 else 'stop'
            if backend=='read':return Response(200,{'model':'gpt-6.1-sol','choices':[{'message':{'content':text},'finish_reason':finish}],'usage':{'prompt_tokens':1}})
            return Response(200,{'model':'qwen3.8:27b','message':{'content':text},'done':True,'done_reason':finish,'prompt_eval_count':1,'eval_count':1})
    fake_env=types.ModuleType('v04_run_models');fake_env.env=lambda:{'READ_API_URL':'https://offline.invalid/v1/chat/completions','READ_API_KEY':'offline_fixture_not_a_secret'}
    sys.modules['v04_run_models']=fake_env
    mod.requests.Session=Session;mod.time.sleep=lambda seconds:None
    with tempfile.TemporaryDirectory(prefix='timeline_offline_') as tmp:
        td=Path(tmp)
        for name in ['config.json','frozen_inputs.jsonl','build_audit.json','call_order.json','stage_goal_key.jsonl']:
            shutil.copyfile(HERE/name,td/name)
        mod.HERE=td
        with contextlib.redirect_stdout(io.StringIO()):
            for backend in ['read','ollama']:
                mod.run(backend,'smoke');mod.run(backend,'all');mod.run(backend,'all')
        for backend in ['read','ollama']:
            results=mod.read_rows(td/f'results_{backend}.jsonl')
            assert len(results)==60 and len({r['output_id'] for r in results})==60
            assert sum(not r['schema_valid'] for r in results)==1
            assert sum(r['finish_reason']=='length' for r in results)==1
        assert counters=={'read':60,'ollama':60,'retry':1}
        # Reference quotes must be tied to their actual material, not merely anywhere in the prompt.
        key=mod.read_rows(td/'stage_goal_key.jsonl');candidate=next(r for r in key if r['stage']=='T3' and r['goal_id']=='G8')
        candidate['evidence'][0]['material_id']='S4_DATA'
        mod.append(td/'wrong_key_preview.jsonl',candidate)
        (td/'stage_goal_key.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in key),encoding='utf-8')
        rejected=False
        try:mod.run('read','all')
        except AssertionError:rejected=True
        assert rejected and counters=={'read':60,'ollama':60,'retry':1}
    report={'network_calls':0,'model_calls':0,'fake_slots_checked':120,'retry_checked':True,
            'smoke_resume_and_no_duplicate_run_checked':True,'format_failure_not_resampled':True,
            'length_termination_retained':True,'input_and_key_integrity_checked':True,
            'wrong_material_attribution_rejected':True,
            'request_output_caps_omitted':True,'synthetic_results_kept_outside_deliverables':True}
    (HERE/'offline_verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report))

if __name__=='__main__':main()
