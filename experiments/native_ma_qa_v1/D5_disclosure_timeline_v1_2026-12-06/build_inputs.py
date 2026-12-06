"""Offline builder. No model calls. Run from the experiment directory or repo root."""
import argparse
import gzip
import hashlib
import json
import random
import re
from pathlib import Path
from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASELINE = ROOT / 'experiments/native_ma_qa_v1/D5_task_matched_guidance_v2_2026-12-06/frozen_inputs.jsonl'
STAGES = ['T0', 'T1', 'T2', 'T3', 'DATE_CONTROL', 'REPLAY_CONTROL']
LATE = 'after the 2024-10-01 Form S-4 (accession 0001193125-24-230281) has been filed and become public.'

def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

def read_rows(path):
    return [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines() if s.strip()]

def write_rows(path, rows):
    path.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf-8', newline='\n')

def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')

def norm(s):
    return ' '.join(s.split())

def paragraph_text(p):
    return norm(' '.join(p.stripped_strings))

def material(user, ident):
    match = re.search(r'\n\['+ident+r' \|[^\]]*\] (.*?)(?=\n\[[A-Z] \||\n\n\[COMMON TASK\])', user, re.S)
    assert match, ident
    return match.group(1)

def build(baseline):
    old = read_rows(baseline)
    lows = [r for r in old if r['group']=='L']
    assert len(lows)==20
    originals = [r for r in lows if r['condition_id']=='C1_PREFIX']
    assert len(originals)==5
    s4_bytes = gzip.decompress((HERE/'source_s4.html.gz').read_bytes())
    call_bytes = gzip.decompress((HERE/'source_call.html.gz').read_bytes())
    call_soup = BeautifulSoup(call_bytes, 'html.parser')
    for bad in call_soup(['script','style']): bad.decompose()
    call_text = norm(call_soup.get_text(' '))
    start = call_text.index('Operator Good morning and welcome')
    end_marker = 'You may now disconnect.'
    end = call_text.index(end_marker, start)+len(end_marker)
    call = call_text[start:end]
    s4 = BeautifulSoup(s4_bytes, 'html.parser')
    paras = [p for p in s4.find_all('p') if paragraph_text(p)]
    assert len(paras)==4598
    begin, finish = paras[1684], paras[1813]
    assert paragraph_text(begin)=='CONSOL Unaudited Prospective Financial Information'
    assert paragraph_text(finish)=='Interests of Arch Directors and Executive Officers in the Merger'
    # Traverse ALL text nodes, including table cell numbers not nested inside <p>.
    nodes = []
    rendered_tables = set()
    table_count = 0
    for node in begin.next_elements:
        if node is finish: break
        if getattr(node, 'name', None)=='table' and not node.find('table'):
            table_count += 1
            rendered_tables.add(id(node))
            nodes.append(' TABLE_START ')
            for row in node.find_all('tr'):
                cells=[norm(c.get_text(' ',strip=True)) for c in row.find_all(['th','td'],recursive=False)]
                if any(cells): nodes.append(' TABLE_ROW: '+' | '.join(c for c in cells if c)+' ROW_END ')
            nodes.append(' TABLE_END ')
        elif isinstance(node, str) and not any(id(p) in rendered_tables for p in node.parents):
            nodes.append(str(node))
    packet = norm(' '.join(nodes))
    assert table_count==14
    assert len(packet)>35000 and 'Regulatory Approvals' in packet
    assert all(x in packet for x in ['2024','2025','2028','Net Cost Synergies','14%'])
    goals = read_rows(HERE/'reference_goals.jsonl')
    anchor_ids = sorted({a['paragraph_id'] for g in goals for a in g['anchors']})
    record_materials = []
    for i, pid in enumerate(anchor_ids, 1):
        text = paragraph_text(paras[int(pid.rsplit('P',1)[1])-1])
        expected = [a['text'] for g in goals for a in g['anchors'] if a['paragraph_id']==pid]
        assert all(text==v for v in expected), pid
        record_materials.append({'material_id':f'S4_X{i:02d}', 'public_time':'2024-10-01 S-4 filing',
                                 'text':text, 'source_locator':pid})

    frozen, audits, boundary_rows = [], [], []
    task_tail = None
    for original in originals:
        qid = original['qa_id']
        public = next(r for r in lows if r['qa_id']==qid and r['condition_id']=='C4_ANSWER_PUBLIC')
        user = original['user']
        question = user.split('ORIGINAL QUESTION (asked by an analyst on the 2024-08-21 call; its content is provided to you):\n',1)[1].split('\n\nMATERIALS (each tagged with its public time):',1)[0]
        p, a = material(user,'P'), material(public['user'],'A')
        tail = '[COMMON TASK]'+user.split('[COMMON TASK]',1)[1]
        assert 'METHOD HINTS' not in user and tail==('[COMMON TASK]'+public['user'].split('[COMMON TASK]',1)[1])
        if task_tail is None: task_tail=tail
        assert tail==task_tail
        # Verify source text, not merely baseline labels.
        assert call.startswith(norm(p)), qid
        qstart = call.index(norm(question), len(norm(p))-4)
        astart = call.index(norm(a), qstart+len(norm(question)))
        assert not call[qstart+len(norm(question)):astart].strip(), qid
        rest = call[astart+len(norm(a)):].strip()
        assert norm(a) in call and rest
        base_p = {'material_id':'P','public_time':'public on the 2024-08-21 call, in the prepared remarks and the earlier analyst Q&A delivered BEFORE this question','text':p}
        base_a = {'material_id':'A','public_time':"management's answer on the 2024-08-21 call",'text':a}
        base_r = {'material_id':'R','public_time':'2024-08-21 call, remaining exchanges through close','text':rest}
        base_s = {'material_id':'S4_DATA','public_time':'2024-10-01 S-4 filing','text':packet}
        stages = {
            'T0':(original['cutoff'],[base_p]),
            'T1':(public['cutoff'],[base_p,base_a]),
            'T2':('after the entire 2024-08-21 joint investor call has concluded.',[base_p,base_a,base_r]),
            'T3':(LATE,[base_p,base_a,base_r,base_s]),
            'DATE_CONTROL':(LATE,[base_p,base_a,base_r]),
            'REPLAY_CONTROL':(LATE,[base_p,base_a,base_r,base_s]+record_materials),
        }
        per_stage = {}
        for stage,(cutoff,mats) in stages.items():
            prefix = (f'QA_ID: {qid}\nROLE: public-information analyst for the CONSOL Energy / Arch Resources merger-of-equals.\n'
                      f'CUTOFF: {cutoff}\n\nORIGINAL QUESTION (asked by an analyst on the 2024-08-21 call; its content is provided to you):\n'
                      f'{question}\n\nMATERIALS (each tagged with its public time):\n')
            body = '\n'.join(f"[{m['material_id']} | {m['public_time']}] {m['text']}" for m in mats)
            prompt = prefix+body+'\n\n'+tail
            inp = {'input_id':qid+'__'+stage,'qa_id':qid,'stage':stage,'cutoff':cutoff,
                   'system':original['system'],'user':prompt,'input_sha256':digest(original['system']+'\n####\n'+prompt),
                   'question_sha256':digest(question),'common_task_sha256':digest(tail),
                   'materials':[{'material_id':m['material_id'],'public_time':m['public_time'],'text_sha256':digest(m['text']),
                                 'chars':len(m['text'])} for m in mats]}
            assert 'METHOD HINTS' not in prompt
            assert all(forbidden not in prompt for forbidden in ['goal_id','goal_zh','T/S/A/U/O','G1–G9'])
            per_stage[stage]=inp
            frozen.append(inp)
        for earlier,later in [('T0','T1'),('T1','T2'),('T2','T3'),('T3','REPLAY_CONTROL')]:
            a_m,b_m=per_stage[earlier]['materials'],per_stage[later]['materials']
            assert a_m==b_m[:len(a_m)]
        assert per_stage['DATE_CONTROL']['materials']==per_stage['T2']['materials']
        assert per_stage['DATE_CONTROL']['cutoff']==per_stage['T3']['cutoff']
        assert per_stage['T0']['user']==user, 'T0 must exactly equal earlier frozen L C1 input'
        assert per_stage['T1']['user']==public['user'], 'T1 must exactly equal earlier frozen L C4 input'
        audits.append({'qa_id':qid,'T0_equals_old_L_C1':True,'T1_equals_old_L_C4':True,
                       'source_prefix_answer_verified':True,'material_sets_nested':True,'common_task_identical':True})
        boundary_rows.append({'qa_id':qid,'question_start_in_call':qstart,'answer_start_in_call':astart,
                              'answer_end_in_call':astart+len(norm(a)),'rest_chars':len(rest)})
    assert len(frozen)==30 and len({r['input_id'] for r in frozen})==30
    assert len({r['system'] for r in frozen})==1
    assert len({r['common_task_sha256'] for r in frozen})==1
    write_rows(HERE/'frozen_inputs.jsonl',frozen)
    write_json(HERE/'build_audit.json',{'input_count':30,'per_question':audits,'common_task_sha256':digest(task_tail),
        'baseline_bytes_sha256':hashlib.sha256(baseline.read_bytes()).hexdigest(),
        'frozen_inputs_sha256':hashlib.sha256((HERE/'frozen_inputs.jsonl').read_bytes()).hexdigest(),
        'call_html_sha256':hashlib.sha256(call_bytes).hexdigest(),'s4_html_sha256':hashlib.sha256(s4_bytes).hexdigest(),
        'call_spoken_text_chars':len(call),'s4_packet_chars':len(packet),'s4_packet_bounds':['S4_P01685','S4_P01814 exclusive'],
        'table_text_nodes_included':True,'numeric_tables_with_row_and_cell_delimiters':table_count,
        'reference_passages_count':len(record_materials),
        'input_chars_min_max':[min(len(r['user']) for r in frozen),max(len(r['user']) for r in frozen)],
        'call_boundaries':boundary_rows,'new_model_calls':0})
    # A reproducible order per model. Smoke is a subset, never a second experiment.
    order=[{'input_id':r['input_id'],'qa_id':r['qa_id'],'stage':r['stage'],'repeat':rep}
           for rep in [1,2] for r in frozen]
    random.Random(1337).shuffle(order)
    write_json(HERE/'call_order.json',order)
    write_json(HERE/'evaluation_key_template.json',{
        'not_a_scoring_key':True,'must_fill_before_new_output_review':True,
        'fields':['qa_id','stage','goal_id','relevance','cue','remaining','evidence','judgment'],
        'planned_rows':5*6*9,'reference_U1_not_expanded':True})
    print(json.dumps({'built':len(frozen),'planned_per_model':len(order),'checks':len(audits),'calls':0,
                      'chars_min_max':[min(len(r['user']) for r in frozen),max(len(r['user']) for r in frozen)]}))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--baseline',type=Path,default=BASELINE)
    args=parser.parse_args()
    build(args.baseline)
