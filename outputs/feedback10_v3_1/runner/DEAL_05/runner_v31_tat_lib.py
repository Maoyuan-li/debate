from __future__ import annotations
import collections, gzip, hashlib, json, math, os, re, time
from pathlib import Path
import requests

MODEL='qwen3.8:27b'
EXPECTED_DIGEST='aaee06c39dcf2437cde036998d960e1fc1494b8191be7cc9657d01e509097813'
OPTIONS={'temperature':0,'num_ctx':262144,'num_predict':-1}
PROTOCOL_COMMIT='18713e1c1476663bf459d1b725a315bf3f7344d8'
CASE_ID='SEC-0001564590-20-038406'
NEUTRAL_ID='DEAL_05'

WORK={
 'type':'object','properties':{
  'work_id':{'type':'string'},'previous_work_ids':{'type':'array','items':{'type':'string'}},
  'service_subject':{'type':'string'},'object':{'type':'string'},'work_direction':{'type':'string'},
  'current_basis':{'type':'string'},'proposed_work':{'type':'string'},
  'materials_needed':{'type':'array','items':{'type':'string'}},'decision_use':{'type':'string'},
  'priority':{'type':'string'},'priority_reason':{'type':'string'},'status':{'type':'string'},
  'source_refs':{'type':'array','items':{'type':'string'}}},
 'required':['work_id','previous_work_ids','service_subject','object','work_direction','current_basis','proposed_work','materials_needed','decision_use','priority','priority_reason','status','source_refs'],'additionalProperties':False}
RETIRED={'type':'object','properties':{'work_id':{'type':'string'},'reason':{'type':'string'},'replaced_by':{'type':'array','items':{'type':'string'}},'source_refs':{'type':'array','items':{'type':'string'}}},'required':['work_id','reason','replaced_by','source_refs'],'additionalProperties':False}
CHANGE={'type':'object','properties':{'work_ids':{'type':'array','items':{'type':'string'}},'change':{'type':'string'},'source_refs':{'type':'array','items':{'type':'string'}}},'required':['work_ids','change','source_refs'],'additionalProperties':False}
CHUNK={'type':'object','properties':{'work_id':{'type':'string'},'field_name':{'type':'string'},'chunk_index':{'type':'integer'},'text':{'type':'string'}},'required':['work_id','field_name','chunk_index','text'],'additionalProperties':False}

def fn_tool(name,desc,props,req):
 return {'type':'function','function':{'name':name,'description':desc,'parameters':{'type':'object','properties':props,'required':req,'additionalProperties':False}}}
def schema(kind): return {'work_items':WORK,'retired_work':RETIRED,'change_summary':CHANGE,'work_field_chunks':CHUNK}[kind]
PART_PROPS={'stage_id':{'type':'string'},'part_id':{'type':'string'},'idempotency_key':{'type':'string'},'revision':{'type':'integer'},'supersedes_part_id':{'type':'string'}}
TOOLS=[
 fn_tool('list_documents','List public documents available by this cutoff; paginate with offset.',{'offset':{'type':'integer'},'limit':{'type':'integer'}},[]),
 fn_tool('search_documents','Search full text of all documents available by this cutoff. Results include excerpts and stable source block IDs; use read_document for complete text.',{'query':{'type':'string'},'document_id':{'type':'string'},'offset':{'type':'integer'},'limit':{'type':'integer'}},['query']),
 fn_tool('read_document','Read original extracted source blocks; continue with next_block.',{'document_id':{'type':'string'},'start_block':{'type':'integer'},'block_count':{'type':'integer'}},['document_id']),
 fn_tool('list_history','List exact previous-stage prompts, replies, and tool records from this model trajectory only.',{'offset':{'type':'integer'},'limit':{'type':'integer'}},[]),
 fn_tool('search_history','Search exact previous-stage prompts, replies, and tool records. Use read_history for full text.',{'query':{'type':'string'},'offset':{'type':'integer'},'limit':{'type':'integer'}},['query']),
 fn_tool('read_history','Read archived text from a prior stage; use start_char and char_count for long records.',{'record_id':{'type':'string'},'start_char':{'type':'integer'},'char_count':{'type':'integer'}},['record_id']),
 fn_tool('submit_work_items','Submit one complete batch of current work items. Use unique part IDs and idempotency keys. Revisions must name supersedes_part_id.',PART_PROPS|{'items':{'type':'array','items':WORK}},['stage_id','part_id','idempotency_key','items']),
 fn_tool('submit_work_item_field_chunks','If one long string field cannot fit in a work item submission, submit its exact text in ordered chunks. Use marker [[TEXT_CHUNKS:field_name]] for that field in submit_work_items; commit concatenates chunks losslessly.',PART_PROPS|{'chunks':{'type':'array','items':CHUNK}},['stage_id','part_id','idempotency_key','chunks']),
 fn_tool('submit_retired_work','Submit a batch of closed, retired, merged, or replaced items.',PART_PROPS|{'items':{'type':'array','items':RETIRED}},['stage_id','part_id','idempotency_key','items']),
 fn_tool('submit_change_summary','Submit a batch of substantive changes or justified holds.',PART_PROPS|{'items':{'type':'array','items':CHANGE}},['stage_id','part_id','idempotency_key','items']),
 fn_tool('commit_stage','Commit the complete stage by listing every submitted part. This checks structure and stable IDs only.',{'stage_id':{'type':'string'},'work_item_part_ids':{'type':'array','items':{'type':'string'}},'work_field_chunk_part_ids':{'type':'array','items':{'type':'string'}},'retired_work_part_ids':{'type':'array','items':{'type':'string'}},'change_summary_part_ids':{'type':'array','items':{'type':'string'}},'limits':{'type':'array','items':{'type':'string'}},'completion_status':{'type':'string','enum':['complete']}},['stage_id','work_item_part_ids','work_field_chunk_part_ids','retired_work_part_ids','change_summary_part_ids','limits','completion_status'])]

class TechError(Exception): pass
def canon(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def sha(b): return hashlib.sha256(b).hexdigest()
def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):
 p=Path(p); p.parent.mkdir(parents=True,exist_ok=True); q=p.with_suffix(p.suffix+'.tmp'); q.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); os.replace(q,p)
def append(p,x):
 p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('a',encoding='utf-8',newline='\n') as f: f.write(json.dumps(x,ensure_ascii=False)+'\n'); f.flush(); os.fsync(f.fileno())
def read_lines(p):
 p=Path(p); return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()] if p.exists() else []

def validate_row(kind,row):
 required=schema(kind)['required']
 if not isinstance(row,dict) or set(row)!=set(required): raise TechError(f'{kind}: required fields are {sorted(required)}')
 for k,v in row.items():
  if k in {'previous_work_ids','materials_needed','source_refs','replaced_by','work_ids'}:
   if not isinstance(v,list) or any(not isinstance(z,str) for z in v): raise TechError(f'{kind}.{k} must be a string array')
  elif kind=='work_field_chunks' and k=='chunk_index':
   if not isinstance(v,int): raise TechError('work_field_chunks.chunk_index must be an integer')
  elif not isinstance(v,str): raise TechError(f'{kind}.{k} must be text')
 if kind!='change_summary' and not row['work_id'].strip(): raise TechError(f'{kind}.work_id is empty')
 if kind=='work_field_chunks':
  if row['field_name'] not in {'service_subject','object','work_direction','current_basis','proposed_work','decision_use','priority','priority_reason','status'}: raise TechError('work_field_chunks.field_name is not a text field')
  if row['chunk_index']<0: raise TechError('work_field_chunks.chunk_index must be >= 0')

class Ledger:
 """Durable, idempotent part submissions shared by production and fault test."""
 def __init__(self,path,state): self.path=Path(path); self.state=state
 def persist(self): save(self.path,self.state)
 def record(self,kind,args,stage_id):
  if args.get('stage_id')!=stage_id: raise TechError(f'stage_id mismatch: received {args.get("stage_id")!r}; required {stage_id!r}. Technical field only.')
  part=args.get('part_id',''); key=args.get('idempotency_key',''); payload_field='chunks' if kind=='work_field_chunks' else 'items'; rows=args.get(payload_field)
  if not part or not key or not isinstance(rows,list): raise TechError('part_id, idempotency_key, and items array are required')
  for row in rows: validate_row(kind,row)
  payload={k:args[k] for k in ('stage_id','part_id','revision','supersedes_part_id',payload_field) if k in args}; ph=sha(canon(payload))
  prior=next((x for vv in self.state['submissions'].values() for x in vv if x['idempotency_key']==key),None)
  if prior:
   if prior['payload_sha256']!=ph: raise TechError('idempotency key reused with a different payload')
   return {'accepted':True,'idempotent_replay':True,'part_id':part,'item_count':len(rows)}
  parts=self.state['submissions'].setdefault(kind,[])
  if any(x['part_id']==part for x in parts): raise TechError('part_id already exists; use a new part_id plus explicit revision/supersedes')
  rev=int(args.get('revision',1)); sup=args.get('supersedes_part_id')
  if rev<1 or (rev==1 and sup): raise TechError('invalid revision/supersedes combination')
  if rev>1:
   old=next((x for x in parts if x['part_id']==sup),None)
   if not old or rev!=old['revision']+1 or any(x.get('supersedes_part_id')==sup for x in parts): raise TechError('revision must supersede the prior part and increment by one')
  parts.append({'part_id':part,'idempotency_key':key,'payload_sha256':ph,'revision':rev,'supersedes_part_id':sup,'items':rows})
  self.state['last_complete_unit']={'kind':kind,'part_id':part,'item_count':len(rows),'idempotency_key':key,'payload_sha256':ph}
  self.persist(); return {'accepted':True,'idempotent_replay':False,'part_id':part,'revision':rev,'item_count':len(rows)}
 def active(self,kind):
  p=self.state['submissions'].get(kind,[]); replaced={x.get('supersedes_part_id') for x in p if x.get('supersedes_part_id')}; return [x for x in p if x['part_id'] not in replaced]
 def commit(self,args,stage,prior_ids,docs,feedback_ids):
  if args.get('stage_id')!=stage['stage_id']: raise TechError(f'commit stage_id mismatch: received {args.get("stage_id")!r}; required {stage["stage_id"]!r}. Technical field only.')
  if args.get('completion_status')!='complete': raise TechError('completion_status must be complete')
  names={'work_items':'work_item_part_ids','work_field_chunks':'work_field_chunk_part_ids','retired_work':'retired_work_part_ids','change_summary':'change_summary_part_ids'}
  for kind,key in names.items():
   given=args.get(key,[]); actual=[x['part_id'] for x in self.state['submissions'].get(kind,[])]
   if len(given)!=len(set(given)) or set(given)!=set(actual): raise TechError(f'{key} must list every submitted part exactly once; submitted IDs={sorted(actual)}')
  def collect(k): return [dict(y) for p in self.active(k) for y in p['items']]
  current,retired,changes=collect('work_items'),collect('retired_work'),collect('change_summary')
  chunks=collect('work_field_chunks'); groups=collections.defaultdict(list)
  for row in chunks: groups[(row['work_id'],row['field_name'])].append(row)
  workmap={x['work_id']:x for x in current}
  for (wid,field),parts in groups.items():
   if wid not in workmap: raise TechError(f'chunk text references unknown work_id {wid}')
   if workmap[wid].get(field)!=f'[[TEXT_CHUNKS:{field}]]': raise TechError(f'work item {wid}.{field} must use the exact chunk marker')
   parts.sort(key=lambda x:x['chunk_index'])
   indexes=[x['chunk_index'] for x in parts]
   if indexes!=list(range(len(indexes))): raise TechError(f'chunk indexes for {wid}.{field} must be contiguous from zero')
   workmap[wid][field]=''.join(x['text'] for x in parts)
  for item in current:
   if any(isinstance(item.get(k),str) and item[k].startswith('[[TEXT_CHUNKS:') for k in item): raise TechError(f'unresolved chunk marker in work item {item["work_id"]}')
  ids=[x['work_id'] for x in current]; retired_ids=[x['work_id'] for x in retired]
  if len(ids)!=len(set(ids)): raise TechError('duplicate work_id in assembled current plan')
  if len(retired_ids)!=len(set(retired_ids)) or set(ids)&set(retired_ids): raise TechError('duplicate or overlapping current/retired work IDs')
  missing=set(prior_ids)-set(ids)-set(retired_ids)
  if missing: raise TechError(f'prior IDs must remain current or be explicitly retired: {sorted(missing)}')
  for item in retired:
   if item['work_id'] in prior_ids and item['replaced_by'] and not set(item['replaced_by']).issubset(ids): raise TechError('retired replacement IDs must be present in the current plan')
  known={d['document_id']:d for d in docs if d['public_date']<=stage['as_of']}
  for row in current+retired+changes:
   for ref in row.get('source_refs',[]):
    if ref=='TASK_ANCHOR' or ref in feedback_ids: continue
    m=re.fullmatch(r'([A-Za-z0-9_-]+):B(\d+)',ref)
    if not m: raise TechError(f'malformed source ref {ref!r}; expected doc_id:B# or available feedback ID')
    did,bi=m.group(1),int(m.group(2))
    if did not in known or bi<1 or bi>len(known[did].get('blocks',[])): raise TechError(f'unknown or post-cutoff source block {ref}')
  limits=args.get('limits')
  if not isinstance(limits,list) or any(not isinstance(x,str) for x in limits): raise TechError('limits must be a string array')
  return {'case_id':NEUTRAL_ID,'stage_id':stage['stage_id'],'as_of':stage['as_of'],'current_worklist':current,'retired_work':retired,'change_summary':changes,'limits':limits}
