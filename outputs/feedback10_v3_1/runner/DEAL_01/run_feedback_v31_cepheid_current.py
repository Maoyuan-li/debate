from __future__ import annotations
import argparse, collections, gzip, hashlib, json, math, os, re, time
from pathlib import Path
import requests
from runner_v31_cepheid_current_lib import MODEL,EXPECTED_DIGEST,OPTIONS,PROTOCOL_COMMIT,CASE_ID,NEUTRAL_ID,TOOLS,Ledger,TechError,load,save,append,read_lines,sha,canon

def words(s): return re.findall(r'[A-Za-z0-9$]+',str(s).lower())

class Experiment:
 def __init__(self,args):
  self.pkg=Path(args.package_root); self.out=Path(args.output_root); self.api=args.api_base.rstrip('/')
  self.out.mkdir(parents=True,exist_ok=True)
  for folder in ['stages','requests','responses']: (self.out/folder).mkdir(exist_ok=True)
  self.pkgm=load(self.pkg/'generation_manifest.json'); self.docs=load(self.pkg/'generation/corpus.json'); self.docmap={x['document_id']:x for x in self.docs}
  self.role=load(self.pkg/'generation/role_card.json'); self.stages=load(self.pkg/'orchestration/stage_schedule.json')
  self.feedback=load(self.pkg/'generation/feedback_by_stage.json')['records']; stage_by_date={x['as_of']:x['stage_id'] for x in self.stages}; self.deliveries=[{'record_id':x['record_id'],'delivery_stage':stage_by_date[x['role_available_at']],'role_available_at':x['role_available_at']} for x in self.feedback]
  self.template=(self.pkg/'generation/instructions.txt').read_text(encoding='utf-8-sig'); self.session=requests.Session()
  self.verify_package(); self.protocol_hash=self.protocol_hash(); self.runtime=self.verify_runtime()
  if not (self.out/'runtime.json').exists(): save(self.out/'runtime.json',self.runtime)
  self.state_path=self.out/'active_state.json'; self.completed={p.name for p in (self.out/'stages').iterdir() if p.is_dir() and (p/'final.json').exists()}
  self.write_status('RUNNING',completed_stages=sorted(self.completed))
 def now(self): return time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
 def verify_package(self):
  if self.pkgm.get('package_state')!='FROZEN_PRE_GENERATION' or self.pkgm.get('execution_view')!='GENERATION_ONLY': raise RuntimeError('Generation-only package manifest missing or not frozen')
  req=['generation/corpus.json','generation/role_card.json','generation/stage_schedule.json','generation/feedback_by_stage.json','generation/instructions.txt','orchestration/stage_schedule.json','source_inventory.json']
  for name in req:
   p=self.pkg/name; expected=self.pkgm['visible_files'].get(name)
   actual_hash=sha(p.read_bytes()) if p.is_file() else None
   allowed={expected} if expected else set()
   if name=='generation/corpus.json' and self.pkgm.get('materialized_full_generation_hashes',{}).get(name): allowed.add(self.pkgm['materialized_full_generation_hashes'][name])
   if actual_hash not in allowed: raise RuntimeError(f'Generation bundle hash mismatch: {name}')
  if self.pkgm.get('case_id')!=CASE_ID or self.pkgm.get('neutral_case_id')!=NEUTRAL_ID: raise RuntimeError('Frozen package case identity mismatch')
  if len(self.docs)!=self.pkgm.get('source_documents') or len(self.stages)!=self.pkgm.get('stages') or len(self.feedback)!=self.pkgm.get('feedback_records'): raise RuntimeError('Generation inventory count mismatch')
  if any(d.get('case_id')!=NEUTRAL_ID for d in self.docs): raise RuntimeError('Non-neutral case ID mounted in generation corpus')
  visible=self.pkgm.get('visible_files',{})
  if 'sha256:'+sha(canon(visible))!=self.pkgm.get('execution_bundle_id'): raise RuntimeError('Generation bundle manifest id does not recompute')
  actual={str(p.relative_to(self.pkg)).replace('\\','/'):sha(p.read_bytes()) for p in sorted(self.pkg.rglob('*')) if p.is_file() and p.name!='generation_manifest.json'}
  if actual!=visible:
   materialized=visible.copy(); full_hash=self.pkgm.get('materialized_full_generation_hashes',{}).get('generation/corpus.json')
   if not full_hash: raise RuntimeError('Generation bundle visible-file hashes do not match')
   materialized['generation/corpus.json']=full_hash
   if actual!=materialized: raise RuntimeError('Generation bundle differs from both the public view and frozen materialized corpus')
  if 'scoring_only' in {p.parts[0] for p in self.pkg.rglob('*') if p.is_file()}: raise RuntimeError('Scoring-only files are present in generation bundle')
  if self.pkgm.get('full_data_package_id')!=self.pkgm.get('data_package_id'): raise RuntimeError('Full data package commitment mismatch')
  role_text=(self.pkg/'generation/role_card.json').read_text(encoding='utf-8')
  if any(x in role_text for x in ['a2234030zdefm14a.htm','0001047469-17-007634']): raise RuntimeError('Scoring-source locator leaked into starting role card')
 def protocol_hash(self):
  # Same frozen protocol commit and package yield one model-neutral hash for both arms.
  return 'sha256:'+sha(canon({'protocol_commit':PROTOCOL_COMMIT,'data_package_id':self.pkgm['data_package_id']}))
 def verify_runtime(self):
  r=self.session.get(self.api+'/api/tags',timeout=30);r.raise_for_status();tag=next((x for x in r.json().get('models',[]) if x['name']==MODEL),None)
  if not tag: raise RuntimeError(f'Exact model {MODEL} is unavailable; no replacement will be used')
  if tag.get('digest')!=EXPECTED_DIGEST: raise RuntimeError('Model digest changed; stop rather than substitute')
  s=self.session.post(self.api+'/api/show',json={'model':MODEL},timeout=30);s.raise_for_status()
  ps=self.session.get(self.api+'/api/ps',timeout=30);ps.raise_for_status()
  runtime_id='sha256:'+sha(canon({'actual_model':MODEL,'digest':EXPECTED_DIGEST,'options':OPTIONS}))
  return {'verified_utc':self.now(),'tag':tag,'show':s.json(),'ps_before':ps.json(),'requested_options':OPTIONS,'max_output_tokens':None,'generation_limit':'num_predict=-1','runtime_config_id':runtime_id}
 def write_status(self,status,**more):
  x={'case_id':CASE_ID,'neutral_case_id':NEUTRAL_ID,'model_id':MODEL,'actual_model':MODEL,'arm':'FEEDBACK','protocol_commit':PROTOCOL_COMMIT,'data_package_id':self.pkgm['data_package_id'],'protocol_hash':self.protocol_hash,'runtime_config_id':self.runtime.get('runtime_config_id'),'status':status,'updated_utc':self.now(),**more};save(self.out/'status.json',x)
 def avail(self,stage): return [d for d in self.docs if d['public_date']<=stage['as_of']]
 def metadata(self,d): return {k:d.get(k) for k in ['document_id','title','public_date','publisher','source_system','url','form','source_kind']}|{'total_blocks':len(d.get('blocks',[]))}
 def histories(self,idx):
  out=[]
  for st in self.stages[:idx]:
   folder=self.out/'stages'/st['stage_id']
   if not (folder/'final.json').exists(): continue
   if (folder/'input.json').exists():
    inp=load(folder/'input.json');out.append({'record_id':f'PROMPT:{st["stage_id"]}','stage_id':st['stage_id'],'kind':'round_prompt','text':json.dumps({'system_prompt':inp['system_prompt'],'user_prompt':inp['user_prompt']},ensure_ascii=False)})
   for j,row in enumerate(read_lines(folder/'model_messages.jsonl')): out.append({'record_id':f'MODEL:{st["stage_id"]}:{j+1:04d}','stage_id':st['stage_id'],'kind':'model_message','text':json.dumps(row.get('message',row),ensure_ascii=False)})
   for j,row in enumerate(read_lines(folder/'tool_events.jsonl')): out.append({'record_id':f'TOOL:{st["stage_id"]}:{j+1:04d}','stage_id':st['stage_id'],'kind':'tool_result','text':json.dumps(row,ensure_ascii=False)})
   out.append({'record_id':f'FINAL:{st["stage_id"]}','stage_id':st['stage_id'],'kind':'assembled_stage','text':(folder/'final.json').read_text(encoding='utf-8')})
  return out
 def call_history(self,name,a,idx):
  hist=self.histories(idx); off=max(0,int(a.get('offset',0))); lim=max(1,int(a.get('limit',20)))
  if name=='list_history': return {'total_records':len(hist),'records':[{'record_id':x['record_id'],'stage_id':x['stage_id'],'kind':x['kind'],'text_length':len(x['text'])} for x in hist[off:off+lim]],'next_offset':off+lim if off+lim<len(hist) else None}
  if name=='search_history':
   qs=set(words(a.get('query',''))); hits=[]
   for x in hist:
    low=x['text'].lower(); score=sum(q in low for q in qs)
    if score:
     pos=min((low.find(q) for q in qs if q in low),default=0); left=max(0,pos-120); right=min(len(x['text']),left+1000)
     hits.append({'record_id':x['record_id'],'stage_id':x['stage_id'],'kind':x['kind'],'matched_terms':score,'text_length':len(x['text']),'excerpt':x['text'][left:right],'excerpt_is_partial':left>0 or right<len(x['text'])})
   hits.sort(key=lambda x:(-x['matched_terms'],x['stage_id'],x['record_id']))
   return {'query':a.get('query'),'total_hits':len(hits),'hits':hits[off:off+lim],'next_offset':off+lim if off+lim<len(hits) else None}
  x=next((x for x in hist if x['record_id']==a.get('record_id')),None)
  if not x:return {'error':'History record unavailable at this cutoff.'}
  start=max(0,int(a.get('start_char',0))); count=max(1,int(a.get('char_count',5000))); end=min(len(x['text']),start+count)
  return {'record_id':x['record_id'],'stage_id':x['stage_id'],'kind':x['kind'],'text_length':len(x['text']),'start_char':start,'text':x['text'][start:end],'next_start_char':end if end<len(x['text']) else None}
 def call_docs(self,name,a,stage):
  ds=self.avail(stage); by={d['document_id']:d for d in ds}; off=max(0,int(a.get('offset',0))); lim=max(1,int(a.get('limit',20)))
  if name=='list_documents':return {'cutoff':stage['as_of'],'total_documents':len(ds),'documents':[self.metadata(d) for d in ds[off:off+lim]],'next_offset':off+lim if off+lim<len(ds) else None}
  if name=='read_document':
   d=by.get(a.get('document_id'))
   if not d:return {'error':'Document unavailable at this cutoff or unknown identifier.'}
   start=max(1,int(a.get('start_block',1))); count=max(1,int(a.get('block_count',4))); end=min(len(d['blocks']),start-1+count)
   return {'document':self.metadata(d),'blocks':[{'block_id':f'{d["document_id"]}:B{i+1}','text':d['blocks'][i]} for i in range(start-1,end)],'next_block':end+1 if end<len(d['blocks']) else None}
  qs=words(a.get('query','')); scoped=ds
  if a.get('document_id'):
   if a['document_id'] not in by:return {'error':'Document unavailable at this cutoff or unknown identifier.'}
   scoped=[by[a['document_id']]]
  ent=[]
  for d in scoped:
   for i,b in enumerate(d['blocks']): ent.append((d,i,b,collections.Counter(words(d['title']+' '+b))))
  n=len(ent); avg=sum(sum(c.values()) for _,_,_,c in ent)/max(n,1); df={q:sum(q in c for _,_,_,c in ent) for q in set(qs)}; hits=[]
  for d,i,b,c in ent:
   length=sum(c.values());score=0.0
   for q in set(qs):
    f=c[q]
    if f:score+=math.log(1+(n-df[q]+.5)/(df[q]+.5))*(f*2.2)/(f+1.2*(.25+.75*length/max(avg,1)))
   if score:
    pos=min([m.start() for q in set(qs) for m in list(re.finditer(re.escape(q),b,re.I))[:1]] or [0]);left=max(0,pos-140);right=min(len(b),left+900)
    hits.append({'document_id':d['document_id'],'title':d['title'],'public_date':d['public_date'],'block_id':f'{d["document_id"]}:B{i+1}','score':round(score,5),'excerpt':b[left:right],'excerpt_is_partial':left>0 or right<len(b)})
  hits.sort(key=lambda x:(-x['score'],x['document_id'],x['block_id']));return {'query':a.get('query'),'total_hits':len(hits),'hits':hits[off:off+lim],'next_offset':off+lim if off+lim<len(hits) else None}
 def system_prompt(self):
  fixed=self.template.split('【R01用户输入模板】',1)[0]; tail=self.template[self.template.index('【JSON输出结构'):]
  contract='''\n\n【运行器提交方式】\n先使用检索工具自主查阅，再分批调用submit_work_items、submit_retired_work、submit_change_summary。每批提交完整对象；不限制事项数或字段长度。批次使用唯一part_id和idempotency_key。若单个字符串字段放不进一个提交，可在work item里将该字段设为[[TEXT_CHUNKS:字段名]]，再用submit_work_item_field_chunks按chunk_index从0连续提交原文片段，不能省略或改写文本；commit_stage会无损拼回。全部批次完成后调用commit_stage，列出所有类别的part_id与limits。只有commit_stage返回accepted才算本阶段完成。若校验报错，只修结构或ID连续性，不得改变实质判断。修订须用新part_id、revision与supersedes_part_id。不要在普通文本里提交最终答案。'''
  return fixed+'\n\n'+tail+contract
 def make_prompt(self,idx,stage,prior):
  prev=self.stages[idx-1]['as_of'] if idx else None
  avail=self.avail(stage);new=[d for d in avail if (prev is None and d['public_date']<=stage['as_of']) or (prev is not None and prev<d['public_date']<=stage['as_of'])]
  deliveries=[x for x in self.deliveries if x['delivery_stage']==stage['stage_id']];ids={x['record_id'] for x in deliveries};records=[x for x in self.feedback if x['record_id'] in ids]
  if idx==0:
   anchor={'background':self.role.get('task_background'),'known_at_start':self.role.get('known_at_start'),'not_known_at_start':self.role.get('not_known_at_start'),'authorized_scope':self.role.get('authorized_scope')}
   up=(f'交易标识：{NEUTRAL_ID}\n当前运行器阶段ID：{stage["stage_id"]}。所有分批提交和commit_stage的stage_id字段必须恰好填写{stage["stage_id"]}；这是程序校验字段。\n当前历史截止日期：{stage["as_of"]}（仅按当日结束时已公开信息；同日无时间材料按当日结束后可得）\n'
    f'服务对象与职责：{json.dumps({"service_subject":self.role["service_subject"],"disclaimer":self.role["role_disclaimer"]},ensure_ascii=False)}\n'
    f'有出处的真实任务起点：{json.dumps(anchor,ensure_ascii=False)}\n'
    f'当前资料目录入口：截至本阶段公开资料{len(avail)}份。使用list_documents、search_documents和read_document自主查阅。\n'
    '请自主查阅资料，生成当前完整工作计划。首轮previous_work_ids为空，不需要虚构上一轮。')
  else:
   previous=json.dumps(prior.get('current_worklist',[]),ensure_ascii=False,indent=2)
   catalog=json.dumps([self.metadata(d) for d in new],ensure_ascii=False,indent=2)
   up=(f'交易标识：{NEUTRAL_ID}\n当前运行器阶段ID：{stage["stage_id"]}。所有分批提交和commit_stage的stage_id字段必须恰好填写{stage["stage_id"]}；这是程序校验字段。\n当前历史截止日期：{stage["as_of"]}（仅按当日结束时已公开信息；同日无时间材料按当日结束后可得）\n'
    f'完整上一轮当前工作计划（逐项保留）：\n{previous}\n本轮新公开资料目录：\n{catalog}\n'
    '截至当前的全部资料及历史访问入口：用list_documents/search_documents/read_document访问所有已公开材料；用list_history/search_history/read_history访问本组此前每阶段原始输入、完整答复与工具结果。不要用摘要代替原文。\n'
    f'本轮团队新收到的既往工作记录（仅本阶段可得）：\n{json.dumps(records,ensure_ascii=False,indent=2)}\n'
    '请结合当前可获得材料和本组历史，维护完整当前计划，并列出实质变化及依据。既往记录只证明记录所述活动，不代表风险已解决；建议行动不等于已完成。')
  return up,new,records
 def available_feedback_ids(self,stage):
  dates={s['stage_id']:s['as_of'] for s in self.stages}; allowed={x['record_id'] for x in self.deliveries if dates[x['delivery_stage']]<=stage['as_of']};return allowed
 def complete(self,state,final,stage,folder):
  save(folder/'final.json',final)
  receipt={'case_id':CASE_ID,'neutral_case_id':NEUTRAL_ID,'model_id':MODEL,'actual_model':MODEL,'arm':'FEEDBACK','stage_id':stage['stage_id'],'as_of':stage['as_of'],'data_package_id':self.pkgm['data_package_id'],'protocol_hash':self.protocol_hash,'runtime_config_id':self.runtime.get('runtime_config_id'),'technical_status':'COMPLETE','work_items':len(final['current_worklist']),'retired_items':len(final['retired_work']),'completed_utc':self.now()}
  save(folder/'stage_receipt.json',receipt);append(self.out/'results.jsonl',receipt)
  state['status']='COMPLETE';state['committed_final']=final;state['completed_utc']=self.now();save(self.out/'active_state.json',state)
  self.completed.add(stage['stage_id']);self.write_status('RUNNING',completed_stages=sorted(self.completed),last_completed_stage=stage['stage_id'])
  print(f'COMPLETE {stage["stage_id"]} {stage["as_of"]} work_items={len(final["current_worklist"])}',flush=True)
 def execute_stage(self,idx,prior):
  stage=self.stages[idx];folder=self.out/'stages'/stage['stage_id'];folder.mkdir(parents=True,exist_ok=True);sp=self.out/'active_state.json'
  if (folder/'final.json').exists():return load(folder/'final.json')
  resume=False
  if sp.exists():
   state=load(sp)
   if state.get('stage_id')==stage['stage_id'] and state.get('status')!='COMPLETE':resume=True
   elif state.get('status')!='COMPLETE':raise RuntimeError('Active stage checkpoint does not match next unfinished stage')
  if not resume:
   user,new,records=self.make_prompt(idx,stage,prior);system=self.system_prompt()
   state={'stage_id':stage['stage_id'],'status':'ACTIVE','data_package_id':self.pkgm['data_package_id'],'protocol_hash':self.protocol_hash,'messages':[{'role':'system','content':system},{'role':'user','content':user}],
    'pending_calls':[],'pending_index':0,'submissions':{'work_items':[],'retired_work':[],'change_summary':[]},
    'prior_work_ids':[x['work_id'] for x in (prior or {}).get('current_worklist',[])],'delivered_feedback_ids':[x['record_id'] for x in records],
    'request_count':0,'request_attempts':0,'last_complete_unit':None,'created_utc':self.now()}
   save(folder/'input.json',{'case_id':CASE_ID,'neutral_case_id':NEUTRAL_ID,'arm':'FEEDBACK','data_package_id':self.pkgm['data_package_id'],'protocol_hash':self.protocol_hash,'system_prompt':system,'user_prompt':user,'new_public_ids':[x['document_id'] for x in new],
    'cumulative_public_ids':[x['document_id'] for x in self.avail(stage)],'delivered_feedback_ids':state['delivered_feedback_ids'],'prior_current_worklist':(prior or {}).get('current_worklist',[])})
   save(sp,state)
  ledger=Ledger(sp,state);available_fb=self.available_feedback_ids(stage)
  def process_pending():
   while state.get('pending_index',0)<len(state.get('pending_calls',[])):
    i=state['pending_index'];call=state['pending_calls'][i];fn=call.get('function',{});name=fn.get('name','');args=fn.get('arguments',{})
    if isinstance(args,str):
     try:args=json.loads(args)
     except Exception:args={'_invalid_json':True}
    committed=None;time0=self.now()
    try:
     if '_invalid_json' in args:raise TechError('tool arguments are not valid JSON; nothing was submitted')
     if name in {'list_documents','read_document','search_documents'}:result=self.call_docs(name,args,stage)
     elif name in {'list_history','read_history','search_history'}:result=self.call_history(name,args,idx)
     elif name in {'submit_work_items','submit_work_item_field_chunks','submit_retired_work','submit_change_summary'}:
      kind={'submit_work_items':'work_items','submit_work_item_field_chunks':'work_field_chunks','submit_retired_work':'retired_work','submit_change_summary':'change_summary'}[name];result=ledger.record(kind,args,stage['stage_id'])
     elif name=='commit_stage':
      final=ledger.commit(args,stage,set(state['prior_work_ids']),self.docs,available_fb);committed=final
      result={'accepted':True,'work_item_count':len(final['current_worklist']),'retired_count':len(final['retired_work']),'change_rows':len(final['change_summary'])}
     else:result={'error':'unknown tool'}
    except (TechError,KeyError,TypeError,ValueError) as e:
     result={'accepted':False,'technical_error':str(e),'instruction':'Only correct structure, source-reference format, or stable-ID continuity. This is not a content score and gives no substantive answer hint.'}
    event={'case_id':CASE_ID,'model_id':MODEL,'actual_model':MODEL,'arm':'FEEDBACK','data_package_id':self.pkgm['data_package_id'],'protocol_hash':self.protocol_hash,'runtime_config_id':self.runtime.get('runtime_config_id'),'stage_id':stage['stage_id'],'tool_name':name,'arguments':args,'result':result,'recorded_utc':time0}
    append(folder/'tool_events.jsonl',event);state['messages'].append({'role':'tool','tool_name':name,'content':json.dumps(result,ensure_ascii=False)})
    state['pending_index']=i+1;state['tool_call_count']=state.get('tool_call_count',0)+1;save(sp,state)
    append(folder/'model_messages.jsonl',{'kind':'tool_result','message':event})
    print(f'TOOL {stage["stage_id"]} {name} accepted={result.get("accepted")}',flush=True)
    if committed is not None:self.complete(state,committed,stage,folder);return True
   state['pending_calls']=[];state['pending_index']=0;save(sp,state);return False
  if state.get('pending_calls') and process_pending():return load(folder/'final.json')
  while True:
   state['request_attempts']=state.get('request_attempts',0)+1
   rid=f'{stage["stage_id"]}_{state["request_attempts"]:05d}';body={'model':MODEL,'messages':state['messages'],'tools':TOOLS,'stream':False,'options':OPTIONS};packed=canon(body)
   (self.out/'requests'/f'{rid}.json.gz').write_bytes(gzip.compress(packed,mtime=0));meta={'request_id':rid,'stage_id':stage['stage_id'],'sha256':sha(packed),'bytes':len(packed),'messages':len(body['messages']),'options':OPTIONS,'time_utc':self.now()}
   meta.update({'case_id':CASE_ID,'model_id':MODEL,'actual_model':MODEL,'arm':'FEEDBACK','data_package_id':self.pkgm['data_package_id'],'protocol_hash':self.protocol_hash,'runtime_config_id':self.runtime.get('runtime_config_id')})
   append(self.out/'request_index.jsonl',meta);append(folder/'request_index.jsonl',meta);save(sp,state)
   try:resp=self.session.post(self.api+'/api/chat',json=body,timeout=(30,3600))
   except requests.RequestException as e:
    append(self.out/'transport_failures.jsonl',{'request_id':rid,'stage_id':stage['stage_id'],'request_sha256':sha(packed),'error':repr(e),'time_utc':self.now(),'recovery':'active_state retains the exact messages; resending does not provide new information'})
    self.write_status('PAUSED_TRANSPORT_FAILURE',current_stage=stage['stage_id']);return None
   raw=resp.content;(self.out/'responses'/f'{rid}.json.gz').write_bytes(gzip.compress(raw,mtime=0))
   try:payload=resp.json()
   except Exception as e:
    append(self.out/'response_index.jsonl',{'request_id':rid,'stage_id':stage['stage_id'],'http_status':resp.status_code,'sha256':sha(raw),'bytes':len(raw),'parse_error':repr(e),'time_utc':self.now()});raise
   append(self.out/'response_index.jsonl',{'case_id':CASE_ID,'model_id':MODEL,'actual_model':MODEL,'arm':'FEEDBACK','data_package_id':self.pkgm['data_package_id'],'protocol_hash':self.protocol_hash,'request_id':rid,'stage_id':stage['stage_id'],'http_status':resp.status_code,'sha256':sha(raw),'bytes':len(raw),'done':payload.get('done'),'done_reason':payload.get('done_reason'),'prompt_eval_count':payload.get('prompt_eval_count'),'eval_count':payload.get('eval_count'),'time_utc':self.now()})
   resp.raise_for_status()
   state['request_count']=state.get('request_count',0)+1;state['last_request_id']=rid
   if payload.get('done') is not True or payload.get('error'):
    state['status']='PAUSED_INCOMPLETE_RESPONSE';save(sp,state);self.write_status(state['status'],current_stage=stage['stage_id'],request_id=rid);raise RuntimeError(f'incomplete API response at {stage["stage_id"]}; raw response retained')
   if payload.get('done_reason') not in (None,'stop'):
    state['status']='PAUSED_ABNORMAL_END';state['done_reason']=payload.get('done_reason');save(sp,state);self.write_status(state['status'],current_stage=stage['stage_id'],done_reason=state['done_reason']);raise RuntimeError(f'abnormal end {state["done_reason"]}; stage halted without retry')
   count=(payload.get('prompt_eval_count') or 0)+(payload.get('eval_count') or 0)
   if count>=OPTIONS['num_ctx']:
    state['status']='PAUSED_CONTEXT_CAPACITY';state['context_tokens']=count;save(sp,state);self.write_status(state['status'],current_stage=stage['stage_id'],context_tokens=count);raise RuntimeError('native context capacity reached; raw input/response retained')
   msg=payload.get('message',{});calls=msg.get('tool_calls') or [];visible={'role':'assistant','content':msg.get('content','')}
   if calls:visible['tool_calls']=calls
   state['messages'].append(visible);state['pending_calls']=calls;state['pending_index']=0;save(sp,state)
   append(folder/'model_messages.jsonl',{'kind':'assistant_message','request_id':rid,'message':visible,'done_reason':payload.get('done_reason'),'prompt_eval_count':payload.get('prompt_eval_count'),'eval_count':payload.get('eval_count')})
   append(folder/'api_stats.jsonl',{'request_id':rid,'context_tokens':count,'prompt_eval_count':payload.get('prompt_eval_count'),'eval_count':payload.get('eval_count')})
   if not (self.runtime.get('ps_after_first_request')):
    ps=self.session.get(self.api+'/api/ps',timeout=30);ps.raise_for_status();self.runtime['ps_after_first_request']=ps.json();save(self.out/'runtime.json',self.runtime)
    models=self.runtime['ps_after_first_request'].get('models',[]);loaded=next((x for x in models if x.get('name')==MODEL),{})
    self.runtime['loaded_context_length']=loaded.get('context_length');save(self.out/'runtime.json',self.runtime)
    if loaded.get('context_length') and loaded['context_length']<OPTIONS['num_ctx']:
     state['status']='PAUSED_RUNTIME_CONTEXT_MISMATCH';save(sp,state);self.write_status(state['status'],requested_context=OPTIONS['num_ctx'],loaded_context=loaded['context_length']);raise RuntimeError('live loaded context is below requested context; stage halted')
   if calls:
    if process_pending():return load(folder/'final.json')
    continue
   state['messages'].append({'role':'user','content':'Technical state: this stage has not been committed. Use the split submission tools and commit_stage to submit the existing substantive answer. Do not change substantive conclusions.'});save(sp,state)
 def run(self):
  if self.state_path.exists():
   st=load(self.state_path)
   if st.get('status','').startswith('PAUSED_') and st['status'] not in {'PAUSED_TRANSPORT_FAILURE'}:
    self.write_status(st['status'],current_stage=st.get('stage_id'));print('Halted at recorded incomplete stage; no automatic retry.',flush=True);return
  prior=None
  for i,stage in enumerate(self.stages):
   if stage['stage_id'] in self.completed:prior=load(self.out/'stages'/stage['stage_id']/'final.json');continue
   self.write_status('RUNNING',current_stage=stage['stage_id'],completed_stages=sorted(self.completed))
   result=self.execute_stage(i,prior)
   if result is None:self.write_status('PAUSED_TRANSPORT_FAILURE',current_stage=stage['stage_id']);return
   prior=result
  ps=self.session.get(self.api+'/api/ps',timeout=30);ps.raise_for_status();self.runtime['ps_after_run']=ps.json();save(self.out/'runtime.json',self.runtime)
  self.write_status('COMPLETE',completed_stages=[x['stage_id'] for x in self.stages],total_stages=len(self.stages),completed_utc=self.now())

def main():
 p=argparse.ArgumentParser();p.add_argument('--package-root',required=True);p.add_argument('--output-root',required=True);p.add_argument('--api-base',default='http://127.0.0.1:11434');p.add_argument('--preflight',action='store_true');args=p.parse_args();runner=Experiment(args)
 if args.preflight:
  print(json.dumps({'preflight':'PASS','data_package_id':runner.pkgm['data_package_id'],'protocol_hash':runner.protocol_hash,'model':MODEL,'digest':runner.runtime['tag']['digest'],'options':OPTIONS,'stages':len(runner.stages),'documents':len(runner.docs),'feedback_records':len(runner.feedback),'output_root':str(runner.out)},ensure_ascii=False,indent=2))
 else: runner.run()
if __name__=='__main__':main()
