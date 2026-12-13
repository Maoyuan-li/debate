from __future__ import annotations
import collections, gzip, hashlib, json, math, os, re, time
from pathlib import Path
import requests

MODEL='qwen3.8:27b'
EXPECTED_DIGEST='aaee06c39dcf2437cde036998d960e1fc1494b8191be7cc9657d01e509097813'
OPTIONS={'temperature':0,'num_ctx':262144,'num_predict':-1}
PROTOCOL_COMMIT='18713e1c1476663bf459d1b725a315bf3f7344d8'
CASE_ID='SEC-0001193125-18-330914'
NEUTRAL_ID='DEAL_03'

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
PART_PROPS={'stage_id':{'type':'string'},'part_id':{'type':'string'},'idempotency_key':{'type':'string'},'revision':{'type':'integer'},'supersedes_part_id':{'type':'string'},'supersedes_part_ids':{'type':'array','items':{'type':'string'}}}
TOOLS=[
 fn_tool('list_documents','List public documents available by this cutoff; paginate with offset.',{'offset':{'type':'integer'},'limit':{'type':'integer'}},[]),
  fn_tool('search_documents','Search tokenizes case-insensitive ASCII letters, digits, and $; punctuation and quotation marks are ignored, so this is not phrase matching. It ranks blocks with a BM25-like score over title plus block text; any query term can match. Stable order is score descending, then document_id and block_id. Use zero-based offset pages and follow next_offset. Results include excerpts and stable block IDs; use read_document for full text.',{'query':{'type':'string'},'document_id':{'type':'string'},'offset':{'type':'integer'},'limit':{'type':'integer'}},['query']),
  fn_tool('read_document','Read exact original extracted source blocks. start_block is one-based; block_count requests a page, and next_block identifies the next page when present. A locator is not the source text.',{'document_id':{'type':'string'},'start_block':{'type':'integer'},'block_count':{'type':'integer'}},['document_id']),
 fn_tool('list_history','List exact previous-stage prompts, replies, and tool records from this model trajectory only.',{'offset':{'type':'integer'},'limit':{'type':'integer'}},[]),
  fn_tool('search_history','Search serialized prior-stage records case-insensitively. Query text is tokenized into ASCII letters, digits, and $; punctuation and quotes are ignored. A record matches when any query token appears as a substring; ranking is by number of matched distinct tokens descending, then stage_id and record_id ascending. Results are zero-based pages with exact excerpt character offsets; use read_history for raw text.',{'query':{'type':'string'},'offset':{'type':'integer'},'limit':{'type':'integer'}},['query']),
 fn_tool('read_history','Read archived text from a prior stage; use start_char and char_count for long records.',{'record_id':{'type':'string'},'start_char':{'type':'integer'},'char_count':{'type':'integer'}},['record_id']),
 fn_tool('read_accepted_submission','Read exact saved content by legacy part_id or, for plan_operations, by operation_id and optional operation_revision. For plan_operations, operation_id is required. Long content is paged with returned_range, next_start_char, and end_of_content. An exact range still visible in current messages is not repeated; it can be fetched again after compaction or with verification_reason. If an operation has multiple revisions, specify operation_revision to read an archived version. Optional field reads can return operation metadata, the full item, or one item field such as proposed_work, current_basis, or source_refs.',{'kind':{'type':'string','enum':['work_items','retired_work','change_summary','work_field_chunks','plan_operations']},'part_id':{'type':'string'},'operation_id':{'type':'string'},'operation_revision':{'type':'integer'},'field':{'type':'string'},'item_index':{'type':'integer'},'start_char':{'type':'integer'},'char_count':{'type':'integer'},'verification_reason':{'type':'string'}},['kind']),
 fn_tool('list_saved_searches','List saved search query and page locators in stable order without excerpts; use search_documents with the exact query and offset to retrieve a page.',{'offset':{'type':'integer'},'limit':{'type':'integer'}},[]),
 fn_tool('submit_work_items','Submit a complete batch of current work items. A part_id is immutable: same ID plus same payload replays its prior success; same ID plus different payload is rejected. Each current work_id must occur once. To revise existing work, use a new part_id and idempotency_key, revision=prior revision+1, and supersedes_part_ids listing every active accepted part being replaced; include each replaced work_id exactly once. This is technical versioning only; choose the work content yourself.',PART_PROPS|{'items':{'type':'array','items':WORK}},['stage_id','part_id','idempotency_key','items']),
 fn_tool('submit_work_item_field_chunks','If one long string field cannot fit in a work item submission, submit its exact text in ordered chunks. Use marker [[TEXT_CHUNKS:field_name]] for that field in submit_work_items; commit concatenates chunks losslessly.',PART_PROPS|{'chunks':{'type':'array','items':CHUNK}},['stage_id','part_id','idempotency_key','chunks']),
 fn_tool('submit_retired_work','Submit a batch of closed, retired, merged, or replaced items.',PART_PROPS|{'items':{'type':'array','items':RETIRED}},['stage_id','part_id','idempotency_key','items']),
 fn_tool('submit_change_summary','Submit a batch of substantive changes or justified holds.',PART_PROPS|{'items':{'type':'array','items':CHANGE}},['stage_id','part_id','idempotency_key','items']),
  fn_tool('commit_stage','Commit the complete stage by listing every submitted part. This checks structure and stable IDs only.',{'stage_id':{'type':'string'},'work_item_part_ids':{'type':'array','items':{'type':'string'}},'work_field_chunk_part_ids':{'type':'array','items':{'type':'string'}},'retired_work_part_ids':{'type':'array','items':{'type':'string'}},'change_summary_part_ids':{'type':'array','items':{'type':'string'}},'limits':{'type':'array','items':{'type':'string'}},'completion_status':{'type':'string','enum':['complete']}},['stage_id','work_item_part_ids','work_field_chunk_part_ids','retired_work_part_ids','change_summary_part_ids','limits','completion_status'])]

# v31 replaces the model-managed part/idempotency/revision interface with a
# plan-operation interface. The program owns operation, version, and plan IDs;
# it never chooses a conflicting candidate automatically.
_legacy_submission_tools={'submit_work_items','submit_work_item_field_chunks','submit_retired_work','submit_change_summary','commit_stage'}
TOOLS=[x for x in TOOLS if x.get('function',{}).get('name') not in _legacy_submission_tools]
_ITEM_FIELDS={k:v for k,v in WORK['properties'].items() if k!='work_id'}
_ITEM_REQUIRED=[x for x in WORK['required'] if x!='work_id']
_ITEM_SCHEMA={'type':'object','properties':_ITEM_FIELDS,'required':_ITEM_REQUIRED,'additionalProperties':False}
_OP_SCHEMA={'type':'object','properties':{
 'action':{'type':'string','enum':['keep','replace','close','split','add','revise_pending_add','cancel_pending_add']},
  'work_id':{'type':'string'},'candidate_id':{'type':'string'},
  'operation_id':{'type':'string'},
  'item':_ITEM_SCHEMA,'items':{'type':'array','items':_ITEM_SCHEMA},
 'reason':{'type':'string'},'source_refs':{'type':'array','items':{'type':'string'}}},
 'required':['action'],'additionalProperties':False}
TOOLS.extend([
 fn_tool('list_plan_candidates','Return exact saved current-plan candidates and an objective conflict list. Each candidate is an exact previously accepted model item, identified by a stable program-generated candidate_id. This tool never chooses or merges versions.',{'offset':{'type':'integer'},'limit':{'type':'integer'}},[]),
 fn_tool('apply_plan_operation','Record one explicit plan action. For keep, provide one exact candidate_id; the program fills and verifies its work_id only when that candidate_id uniquely identifies one saved work_id. If you provide work_id too, it must match. Use replace/close/split with one saved work_id, or add one new direction. To correct a pending add that has no work_id yet, use revise_pending_add with its operation_id and a complete item, or cancel_pending_add with its operation_id and your reason. The program stores every revision and keeps prior versions. No array of operations or program-generated IDs is required.',_OP_SCHEMA['properties'],['action']),
 fn_tool('preview_current_plan','Show the pending individual decisions and exact missing work_ids, or the complete reconstructed plan when ready for review.',{},[]),
 fn_tool('confirm_current_plan','Confirm that the complete reconstructed plan is your intended final plan. Empty limits are allowed. The stage ends immediately after an accepted confirmation.',{'confirmed':{'type':'boolean'},'limits':{'type':'array','items':{'type':'string'}}},['confirmed','limits'])
])

class TechError(Exception): pass
def canon(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def sha(b): return hashlib.sha256(b).hexdigest()
def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):
 p=Path(p); p.parent.mkdir(parents=True,exist_ok=True); q=p.with_suffix(p.suffix+'.tmp'); q.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 for attempt in range(12):
  try:
   os.replace(q,p)
   return
  except PermissionError:
   if attempt==11: raise
   time.sleep(min(0.25*(attempt+1),1.5))
def append(p,x):
 p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('a',encoding='utf-8',newline='\n') as f: f.write(json.dumps(x,ensure_ascii=False)+'\n'); f.flush(); os.fsync(f.fileno())
def read_lines(p):
 p=Path(p); return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()] if p.exists() else []

PROGRESS_RULES={
 'same_visible_result_calls_before_one_recovery':5,
 'same_visible_result_calls_after_recovery_before_pause':10,
 'compactions_without_new_evidence_or_valid_submission_before_pause':2,
 'consecutive_same_submission_structure_errors_before_pause':3,
 'no_distinct_evidence_or_valid_submission_seconds_before_pause':1800,
 'post_compaction_prompt_fraction_pause':0.78,
}

class ProgressGuard:
 """Durable, deterministic progress checks. Requests and compactions alone never count as progress."""
 def __init__(self,state,now=None):
  self.state=state
  now=float(now if now is not None else time.time())
  self.m=state.setdefault('progress_monitor',{})
  self.m.setdefault('version','progress_guard_v1')
  self.m.setdefault('runtime_version','unversioned')
  self.m.setdefault('last_progress_epoch',now)
  self.m.setdefault('guard_started_epoch',now)
  self.m.setdefault('progress_since_compaction',False)
  self.m.setdefault('compactions_without_progress',0)
  self.m.setdefault('seen_source_block_ids',[])
  self.m.setdefault('distinct_source_blocks_total',0)
  self.m.setdefault('valid_submission_count',0)
  self.m.setdefault('consecutive_submission_error_code',None)
  self.m.setdefault('consecutive_submission_error_count',0)
  self.m.setdefault('visible_result_fingerprint',None)
  self.m.setdefault('visible_result_fingerprints',{})
  self.m.setdefault('visible_result_repeat_count',0)
  self.m.setdefault('visible_result_recovery_used',False)
  self.m.setdefault('last_progress_kind','initialized')
 def mark_progress(self,kind,now=None,count=1):
  now=float(now if now is not None else time.time())
  self.m['last_progress_epoch']=now;self.m['progress_since_compaction']=True;self.m['last_progress_kind']=kind
  # A genuinely new source block or accepted submission starts a fresh
  # no-progress window. Re-reading an old block never calls this method.
  self.m['visible_result_fingerprint']=None
  self.m['visible_result_fingerprints']={}
  self.m['visible_result_repeat_count']=0
  self.m['visible_result_recovery_used']=False
  if kind=='valid_submission':self.m['valid_submission_count']=int(self.m.get('valid_submission_count',0))+1
  return count
 def add_source_blocks(self,block_ids,now=None):
  seen=set(self.m.get('seen_source_block_ids',[]));new=[]
  for x in block_ids:
   if x and x not in seen:seen.add(x);new.append(x)
  self.m['seen_source_block_ids']=sorted(seen)
  if new:
   self.m['distinct_source_blocks_total']=int(self.m.get('distinct_source_blocks_total',0))+len(new)
   self.mark_progress('new_source_blocks',now,count=len(new))
  return new
 def add_valid_submission(self,now=None):
  self.m['consecutive_submission_error_code']=None;self.m['consecutive_submission_error_count']=0
  return self.mark_progress('valid_submission',now)
 def submission_ok(self):
  self.m['consecutive_submission_error_code']=None;self.m['consecutive_submission_error_count']=0
 def submission_error(self,error_code):
  prior=self.m.get('consecutive_submission_error_code')
  count=int(self.m.get('consecutive_submission_error_count',0))+1 if prior==error_code else 1
  self.m['consecutive_submission_error_code']=error_code;self.m['consecutive_submission_error_count']=count
  return count>=PROGRESS_RULES['consecutive_same_submission_structure_errors_before_pause']
 def visible_result(self,fingerprint,is_currently_visible):
  key=str(fingerprint)
  rows=self.m.setdefault('visible_result_fingerprints',{})
  if not is_currently_visible:
   rows.pop(key,None)
   self.m['visible_result_fingerprint']=fingerprint;self.m['visible_result_repeat_count']=0;self.m['visible_result_recovery_used']=False
   return 'new_visible_result'
  row=rows.setdefault(key,{'calls':0,'recovery_used':False})
  was_seen=int(row.get('calls',0))>0
  row['calls']=int(row.get('calls',0))+1
  self.m['visible_result_fingerprint']=fingerprint
  self.m['visible_result_repeat_count']=row['calls']
  self.m['visible_result_recovery_used']=bool(row.get('recovery_used',False))
  # Track each visible result independently; alternating result A/B cannot reset either count.
  if not was_seen:return 'different_result'
  if row['calls']>=PROGRESS_RULES['same_visible_result_calls_after_recovery_before_pause'] and row.get('recovery_used'):return 'pause'
  if row['calls']>=PROGRESS_RULES['same_visible_result_calls_before_one_recovery'] and not row.get('recovery_used'):
   row['recovery_used']=True;self.m['visible_result_recovery_used']=True;return 'one_technical_recovery'
  return 'repeat'
 def retrieval_result(self,fingerprint):
  """Count exact rereads across compactions without making the text unretrievable."""
  rows=self.m.setdefault('exact_retrieval_fingerprints',{})
  row=rows.setdefault(str(fingerprint),{'calls':0,'recovery_used':False})
  repeated=row['calls']>0;row['calls']=int(row['calls'])+1
  if not repeated:return 'first_exact_retrieval'
  count=row['calls']-1
  if count>=PROGRESS_RULES['same_visible_result_calls_after_recovery_before_pause'] and row['recovery_used']:return 'pause'
  if count>=PROGRESS_RULES['same_visible_result_calls_before_one_recovery'] and not row['recovery_used']:
   row['recovery_used']=True;return 'one_technical_recovery'
  return 'repeat_exact_content'
 def compaction(self):
  if self.m.get('progress_since_compaction'):
   self.m['compactions_without_progress']=0
  else:
   self.m['compactions_without_progress']=int(self.m.get('compactions_without_progress',0))+1
  self.m['progress_since_compaction']=False
  return int(self.m['compactions_without_progress'])>=PROGRESS_RULES['compactions_without_new_evidence_or_valid_submission_before_pause']
 def no_progress_elapsed(self,now=None):
  now=float(now if now is not None else time.time())
  # A one-time, explicitly logged post-repair window prevents an already
  # expired pre-repair clock from blocking the first resumed request. It is
  # separate from progress and never clears any count or threshold state.
  effective=max(float(self.m.get('last_progress_epoch',now)),float(self.m.get('guard_started_epoch',now)),float(self.m.get('technical_recovery_window_started_epoch',0) or 0))
  return now-effective>=PROGRESS_RULES['no_distinct_evidence_or_valid_submission_seconds_before_pause']
 def post_compaction_too_large(self,prompt_eval_count,native_context):
  return int(prompt_eval_count or 0)>=int(int(native_context)*PROGRESS_RULES['post_compaction_prompt_fraction_pause'])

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
 def _supersedes(self,part):
  many=part.get('supersedes_part_ids')
  if isinstance(many,list):return [x for x in many if x]
  one=part.get('supersedes_part_id')
  return [one] if one else []
 def record(self,kind,args,stage_id):
  if args.get('stage_id')!=stage_id: raise TechError(f'stage_id mismatch: received {args.get("stage_id")!r}; required {stage_id!r}. Technical field only.')
  part=args.get('part_id',''); key=args.get('idempotency_key',''); payload_field='chunks' if kind=='work_field_chunks' else 'items'; rows=args.get(payload_field)
  if not part or not key: raise TechError('part_id and idempotency_key are required')
  normalized_from_json_array_string=False; normalized_missing_array_close=False
  if isinstance(rows,str):
   try: decoded=json.loads(rows)
   except json.JSONDecodeError as e:
    candidate=rows.rstrip()+']'
    if e.pos==len(rows) and e.msg in {"Expecting ',' delimiter",'Expecting value'}:
     try: decoded=json.loads(candidate)
     except Exception: raise TechError(f'{payload_field} is malformed; resubmit complete items as a native JSON array. No partial content was accepted.')
     if isinstance(decoded,list): normalized_missing_array_close=True
     else: raise TechError(f'{payload_field} must decode to an array')
    else: raise TechError(f'{payload_field} is malformed; resubmit complete items as a native JSON array. No partial content was accepted.')
   if not isinstance(decoded,list): raise TechError(f'{payload_field} must decode to an array')
   rows=decoded; normalized_from_json_array_string=True
  if not isinstance(rows,list): raise TechError(f'{payload_field} must be a JSON array')
  for row in rows: validate_row(kind,row)
  revision=int(args.get('revision',1)); one=args.get('supersedes_part_id'); many=args.get('supersedes_part_ids')
  if many is not None and (not isinstance(many,list) or any(not isinstance(x,str) for x in many)): raise TechError('supersedes_part_ids must be a string array')
  supersedes=list(dict.fromkeys([x for x in (many or []) if x] + ([one] if one else [])))
  if one and many and one not in many: raise TechError('supersedes_part_id conflicts with supersedes_part_ids; send one consistent revision declaration')
  parts=self.state['submissions'].setdefault(kind,[])
  existing_by_part=next((x for x in parts if x['part_id']==part),None)
  existing_by_key=next((x for vv in self.state['submissions'].values() for x in vv if x['idempotency_key']==key),None)
  def same_payload(old):
   old_rows=old.get('items') if old.get('items') is not None else old.get('chunks') or []
   return old.get('part_id')==part and old.get('revision',1)==revision and self._supersedes(old)==supersedes and old_rows==rows
  if existing_by_key:
   if same_payload(existing_by_key):
    return {'accepted':True,'idempotent_replay':True,'part_id':part,'revision':existing_by_key.get('revision',1),'item_count':len(rows)}
   raise TechError(f'idempotency key conflict: key={key!r} is already bound to part_id={existing_by_key.get("part_id")!r}, revision={existing_by_key.get("revision",1)}, payload_sha256={existing_by_key.get("payload_sha256")}; use a fresh key and a new part_id. If revising, increment revision and explicitly supersede the active prior part(s).')
  if existing_by_part:
   if same_payload(existing_by_part):
    return {'accepted':True,'idempotent_replay':True,'part_id':part,'revision':existing_by_part.get('revision',1),'item_count':len(rows),'prior_idempotency_key':existing_by_part.get('idempotency_key')}
   raise TechError(f'part_id conflict: part_id={part!r} already exists as revision={existing_by_part.get("revision",1)}, supersedes={self._supersedes(existing_by_part)}, payload_sha256={existing_by_part.get("payload_sha256")}; changed content requires a new part_id, revision={existing_by_part.get("revision",1)+1}, and supersedes_part_ids naming the active prior part(s).')
  if revision<1: raise TechError('revision must be >= 1')
  if revision==1 and supersedes: raise TechError('revision 1 cannot supersede a prior part; use a new part_id, revision 2, and explicit supersedes_part_ids')
  if revision>1:
   if not supersedes: raise TechError('revision > 1 requires supersedes_part_ids naming the accepted prior version(s)')
   old_parts=[next((x for x in parts if x['part_id']==pid),None) for pid in supersedes]
   missing=[pid for pid,x in zip(supersedes,old_parts) if x is None]
   if missing: raise TechError(f'unknown supersedes_part_ids={missing}; list exact accepted part IDs')
   active_ids={x['part_id'] for x in self.active(kind)}
   inactive=[x['part_id'] for x in old_parts if x['part_id'] not in active_ids]
   if inactive: raise TechError(f'supersedes_part_ids are not active versions: {inactive}; cite the current active part IDs')
   old_revisions={int(x.get('revision',1)) for x in old_parts}
   if len(old_revisions)!=1 or revision!=next(iter(old_revisions))+1:
    raise TechError(f'revision mismatch: superseded parts have revisions={sorted(old_revisions)}; use the next revision number and exact active part IDs')
   if kind in {'work_items','retired_work'}:
    old_ids=[row.get('work_id') for old in old_parts for row in (old.get('items') or [])]
    new_ids=[row.get('work_id') for row in rows]
    if len(new_ids)!=len(set(new_ids)): raise TechError('revision batch contains duplicate work_id values; include each active work_id exactly once')
    if set(new_ids)!=set(old_ids):
     raise TechError(f'revision identity conflict: superseded parts {supersedes} contain work_ids={sorted(set(old_ids))}; revision batch must preserve those IDs exactly once. To add new work, use a separate revision-1 part with a new work_id.')
  elif kind in {'work_items','retired_work'}:
   new_ids=[row.get('work_id') for row in rows]
   if len(new_ids)!=len(set(new_ids)):
    duplicate=sorted({wid for wid in new_ids if new_ids.count(wid)>1})
    raise TechError(f'duplicate work_id within part_id={part}: {duplicate}; each current project identity may appear once')
   active_by_id={}
   for old in self.active(kind):
    for row in old.get('items') or []: active_by_id.setdefault(row.get('work_id'),[]).append(old)
   conflicts={wid:sorted({p['part_id'] for p in active_by_id.get(wid,[])}) for wid in set(new_ids) if active_by_id.get(wid)}
   if conflicts:
    detail='; '.join(f'{wid}: active_parts={pids}, revisions={[next(x.get("revision",1) for x in parts if x["part_id"]==pid) for pid in pids]}' for wid,pids in sorted(conflicts.items()))
    raise TechError(f'work_id already active without an explicit revision: {detail}. Use a new part_id and idempotency_key, revision=prior_revision+1, supersedes_part_ids=[all active conflicting part IDs], and submit each work_id exactly once. This is a structure error, not content feedback.')
  payload={k:args[k] for k in ('stage_id','part_id','revision','supersedes_part_id','supersedes_part_ids') if k in args}; payload[payload_field]=rows; ph=sha(canon(payload))
  primary=supersedes[0] if len(supersedes)==1 else None
  parts.append({'part_id':part,'idempotency_key':key,'payload_sha256':ph,'revision':revision,'supersedes_part_id':primary,'supersedes_part_ids':supersedes,'items':rows})
  self.state['last_complete_unit']={'kind':kind,'part_id':part,'item_count':len(rows),'idempotency_key':key,'payload_sha256':ph,'revision':revision,'supersedes_part_ids':supersedes}
  self.persist(); return {'accepted':True,'idempotent_replay':False,'part_id':part,'revision':revision,'supersedes_part_ids':supersedes,'item_count':len(rows),'normalized_from_json_array_string':normalized_from_json_array_string,'normalized_missing_array_close':normalized_missing_array_close}
 def active(self,kind):
  p=self.state['submissions'].get(kind,[]); replaced={pid for x in p for pid in self._supersedes(x)}; return [x for x in p if x['part_id'] not in replaced]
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


class PlanLedger:
 """Simple model-facing operations; IDs, revisions and archival stay in code."""
 def __init__(self,state,path=None): self.state=state;self.path=Path(path or 'active_state.json')
 def persist(self): save(self.path,self.state)
 def _candidate_id(self,source,row_index,row):
  return ('C'+sha(canon({'source':source,'row_index':row_index,'row':row}))[:16]).upper()
 def candidates(self,prior_worklist=None):
  out=[]
  active=self.state.get('active_plan_version_id')
  drafts=self.state.get('plan_drafts') or []
  latest=next((x for x in drafts if x.get('plan_version_id')==active),None)
  if latest:
   versions={x.get('work_id'):x for x in latest.get('item_versions',[]) if x.get('disposition')=='current'}
   for i,row in enumerate(latest.get('current_worklist') or []):
    v=versions.get(row.get('work_id'),{});revision=int(v.get('revision',1) or 1)
    out.append({'candidate_id':self._candidate_id('draft:'+str(active),i,row),'work_id':row['work_id'],'source':'latest_complete_plan_draft','revision':revision,'item_version_id':v.get('item_version_id') or f"{row['work_id']}-V{revision}",'plan_version_id':active,'item':row})
   return sorted(out,key=lambda x:(x['work_id'],x['candidate_id']))
  prior_versions={x.get('work_id'):x for x in self.state.get('prior_item_versions',[]) if isinstance(x,dict)}
  for i,row in enumerate(prior_worklist or self.state.get('prior_current_worklist_snapshot') or []):
   v=prior_versions.get(row['work_id'],{});revision=int(v.get('revision',1) or 1)
   out.append({'candidate_id':self._candidate_id('prior:'+str(self.state.get('prior_stage_id','previous')),i,row),'work_id':row['work_id'],'source':'previous_stage_complete_plan','revision':revision,'item_version_id':v.get('item_version_id') or f"{row['work_id']}-V{revision}",'item':row})
  parts=Ledger(self.state.get('_path','active_state.json'),self.state).active('work_items')
  for part in parts:
   for i,row in enumerate(part.get('items') or []):
    revision=int(part.get('revision',1) or 1);candidate=self._candidate_id('accepted:'+part['part_id'],i,row)
    out.append({'candidate_id':candidate,'work_id':row['work_id'],'source':'accepted_model_submission','part_id':part['part_id'],'revision':revision,'item_version_id':f"LEGACY-{part['part_id']}-{i+1:03d}-V{revision}",'payload_sha256':part.get('payload_sha256'),'item':row})
  return sorted(out,key=lambda x:(x['work_id'],x['source'],x.get('part_id',''),x['candidate_id']))
 def groups(self,prior_worklist=None):
  g=collections.defaultdict(list)
  for row in self.candidates(prior_worklist):g[row['work_id']].append(row)
  return dict(sorted(g.items()))
 def catalog_page(self,args,prior_worklist=None):
  groups=self.groups(prior_worklist);off=max(0,int(args.get('offset',0) or 0));lim=max(1,min(20,int(args.get('limit',10) or 10)));ids=list(groups);page=ids[off:off+lim]
  return {'total_work_ids':len(ids),'total_candidates':sum(len(groups[x]) for x in ids),'conflict_work_ids':[x for x in ids if len(groups[x])>1],'offset':off,'groups':[{'work_id':wid,'conflict':len(groups[wid])>1,'candidate_count':len(groups[wid]),'candidates':groups[wid]} for wid in page],'next_offset':off+len(page) if off+len(page)<len(ids) else None,'end_of_list':off+len(page)>=len(ids)}
 def _new_id(self,stage_id,used):
  n=int(self.state.get('next_generated_work_sequence',1))
  while f'{NEUTRAL_ID}-{stage_id}-AUTO-{n:03d}' in used:n+=1
  self.state['next_generated_work_sequence']=n+1
  return f'{NEUTRAL_ID.replace("_", "")}-{stage_id}-AUTO-{n:03d}'
 def apply(self,args,stage,prior_ids,docs,feedback_ids,prior_worklist=None):
  ops=args.get('operations')
  if isinstance(ops,str):
   try:ops=json.loads(ops)
   except Exception as e:raise TechError('operations must be a complete JSON array') from e
  if not isinstance(ops,list):raise TechError('operations must be a JSON array')
  payload_hash=sha(canon({'operations':ops}))
  prior_drafts=self.state.setdefault('plan_drafts',[])
  same=next((x for x in prior_drafts if x.get('payload_sha256')==payload_hash),None)
  if same:return {'accepted':True,'idempotent_replay':True,'plan_version_id':same['plan_version_id'],'payload_sha256':payload_hash,'operation_count':len(ops)}
  groups=self.groups(prior_worklist);seen={};current=[];retired=[];changes=[];item_versions=[];used={wid for wid in groups}|set(prior_ids)
  active_version=self.state.get('active_plan_version_id')
  active_draft=next((x for x in prior_drafts if x.get('plan_version_id')==active_version),None)
  if active_draft:
   retired=[dict(x) for x in active_draft.get('retired_work',[])]
   changes=[dict(x) for x in active_draft.get('change_summary',[])]
   item_versions=[dict(x) for x in active_draft.get('item_versions',[]) if x.get('disposition')!='current']
  for op_index,op in enumerate(ops):
   if not isinstance(op,dict):raise TechError(f'operations[{op_index}] must be an object')
   action=op.get('action');wid=op.get('work_id')
   if action=='add':
    if any(k in op for k in ('work_id','candidate_id','candidate_ids')):raise TechError(f'operations[{op_index}] add cannot target an existing work_id or candidate')
    item=op.get('item')
    if not isinstance(item,dict):raise TechError(f'operations[{op_index}] add requires item')
    new_id=self._new_id(stage['stage_id'],used);used.add(new_id);row={**item,'work_id':new_id};validate_row('work_items',row);current.append(row)
    item_versions.append({'work_id':new_id,'item_version_id':f'{new_id}-V1','revision':1,'action':'add','candidate_ids':[],'supersedes_version_ids':[],'disposition':'current'})
    changes.append({'work_ids':[new_id],'change':str(op.get('reason') or 'Added by explicit model operation'),'source_refs':row.get('source_refs',[])})
    continue
   if action not in {'keep','replace','close','split'}:raise TechError(f'operations[{op_index}] action must be keep, replace, close, split, or add')
   if not isinstance(wid,str) or wid not in groups:raise TechError(f'operations[{op_index}] must name a saved work_id')
   if wid in seen:raise TechError(f'work_id {wid} has more than one operation; use one complete operation for the project')
   seen[wid]=action;cands=groups[wid];all_ids={x['candidate_id'] for x in cands};prior_revision=max(int(x.get('revision',1) or 1) for x in cands);all_version_ids=sorted({x.get('item_version_id') or f"{wid}-V{int(x.get('revision',1) or 1)}" for x in cands})
   if action=='keep':
    chosen_one=op.get('candidate_id')
    if chosen_one not in all_ids:raise TechError(f'work_id {wid} keep must select one exact candidate_id from the objective conflict list')
    selected=next(x for x in cands if x['candidate_id']==chosen_one);current.append(dict(selected['item']))
    item_versions.append({'work_id':wid,'item_version_id':selected.get('item_version_id') or f'{wid}-V{selected.get("revision",1)}','revision':int(selected.get('revision',1) or 1),'action':'keep','candidate_ids':[chosen_one],'supersedes_version_ids':[],'disposition':'current'})
   elif action=='replace':
    item=op.get('item')
    if not isinstance(item,dict):raise TechError(f'work_id {wid} replace requires a complete item')
    row={**item,'work_id':wid};validate_row('work_items',row);current.append(row)
    item_versions.append({'work_id':wid,'item_version_id':f'{wid}-V{prior_revision+1}','revision':prior_revision+1,'action':'replace','candidate_ids':sorted(all_ids),'supersedes_version_ids':all_version_ids,'disposition':'current'})
    changes.append({'work_ids':[wid],'change':str(op.get('reason') or 'Replaced by explicit model operation'),'source_refs':row.get('source_refs',[])})
   elif action=='close':
    reason=str(op.get('reason') or '').strip()
    if not reason:raise TechError(f'work_id {wid} close requires the model-authored reason')
    refs=op.get('source_refs') or []
    if not isinstance(refs,list) or any(not isinstance(x,str) for x in refs):raise TechError(f'work_id {wid} close source_refs must be a string array')
    retired.append({'work_id':wid,'reason':reason,'replaced_by':[],'source_refs':refs});item_versions.append({'work_id':wid,'item_version_id':f'{wid}-V{prior_revision+1}','revision':prior_revision+1,'action':'close','candidate_ids':sorted(all_ids),'supersedes_version_ids':all_version_ids,'disposition':'closed'});changes.append({'work_ids':[wid],'change':reason,'source_refs':refs})
   else:
    rows=op.get('items')
    reason=str(op.get('reason') or '').strip()
    if not isinstance(rows,list) or not rows:raise TechError(f'work_id {wid} split requires one or more complete child items')
    if not reason:raise TechError(f'work_id {wid} split requires the model-authored reason')
    child_ids=[]
    for child in rows:
     if not isinstance(child,dict):raise TechError(f'work_id {wid} split child must be an object')
     child_id=self._new_id(stage['stage_id'],used);used.add(child_id);child_ids.append(child_id)
     pids=list(child.get('previous_work_ids') or [])
     if wid not in pids:pids.append(wid)
     row={**child,'work_id':child_id,'previous_work_ids':pids};validate_row('work_items',row);current.append(row)
     item_versions.append({'work_id':child_id,'item_version_id':f'{child_id}-V1','revision':1,'action':'split_child','candidate_ids':[],'supersedes_version_ids':all_version_ids,'disposition':'current'})
    refs=op.get('source_refs') or []
    if not isinstance(refs,list) or any(not isinstance(x,str) for x in refs):raise TechError(f'work_id {wid} split source_refs must be a string array')
    retired.append({'work_id':wid,'reason':reason,'replaced_by':child_ids,'source_refs':refs});item_versions.append({'work_id':wid,'item_version_id':f'{wid}-V{prior_revision+1}','revision':prior_revision+1,'action':'split_parent','candidate_ids':sorted(all_ids),'supersedes_version_ids':all_version_ids,'disposition':'split'});changes.append({'work_ids':[wid,*child_ids],'change':reason,'source_refs':refs})
  missing_ops=sorted(set(groups)-set(seen))
  if missing_ops:raise TechError(f'complete plan operations are missing saved work_id decisions: {missing_ops}')
  ids=[x['work_id'] for x in current];retired_ids=[x['work_id'] for x in retired]
  if len(ids)!=len(set(ids)):raise TechError(f'current plan contains duplicate work_id values: {sorted(x for x in set(ids) if ids.count(x)>1)}')
  if len(retired_ids)!=len(set(retired_ids)) or set(ids)&set(retired_ids):raise TechError('current and retired work_id values must be unique and nonoverlapping')
  current_versions=[x for x in item_versions if x.get('disposition')=='current']
  version_work_ids=[x.get('work_id') for x in current_versions]
  version_ids=[x.get('item_version_id') for x in current_versions]
  if len(version_work_ids)!=len(set(version_work_ids)) or set(version_work_ids)!=set(ids):raise TechError('each current work_id must have exactly one current item version')
  if len(version_ids)!=len(set(version_ids)) or any(not x for x in version_ids):raise TechError('current item version IDs must be unique and nonempty')
  missing_prior=set(prior_ids)-set(ids)-set(retired_ids)
  if missing_prior:raise TechError(f'prior work IDs must remain current or be explicitly closed/split: {sorted(missing_prior)}')
  known={d['document_id']:d for d in docs if d['public_date']<=stage['as_of']}
  for row in current+retired+changes:
   for ref in row.get('source_refs',[]):
    if ref=='TASK_ANCHOR' or ref in feedback_ids:continue
    m=re.fullmatch(r'([A-Za-z0-9_-]+):B(\d+)',ref)
    if not m:raise TechError(f'malformed source ref {ref!r}; expected doc_id:B# or available feedback ID')
    did,bi=m.group(1),int(m.group(2))
    if did not in known or bi<1 or bi>len(known[did].get('blocks',[])):raise TechError(f'unknown or post-cutoff source block {ref}')
  version_id=f'PLAN-{stage["stage_id"]}-{len(prior_drafts)+1:04d}'
  draft={'plan_version_id':version_id,'payload_sha256':payload_hash,'operations':ops,'current_worklist':current,'retired_work':retired,'change_summary':changes,'item_versions':item_versions,'limits':[],'supersedes_plan_version_id':self.state.get('active_plan_version_id'),'recorded_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
  prior_drafts.append(draft);self.state['active_plan_version_id']=version_id;self.state['last_complete_unit']={'kind':'complete_plan_draft','plan_version_id':version_id,'payload_sha256':payload_hash,'operation_count':len(ops)}
  save(self.path,self.state)
  return {'accepted':True,'idempotent_replay':False,'plan_version_id':version_id,'supersedes_plan_version_id':draft['supersedes_plan_version_id'],'payload_sha256':payload_hash,'operation_count':len(ops),'current_work_count':len(current),'retired_count':len(retired),'conflicts_resolved':sum(1 for wid in groups if len(groups[wid])>1)}
 def _invalidate_pending_preview(self,stage_id):
  self.state.pop('pending_plan_preview_signature',None)
  self.state['previewed_plan_version_id']=None
  self.state['pending_plan_operation_stage_id']=stage_id
 def revise_pending_add(self,args,stage):
  operation_id=str(args.get('operation_id') or '').strip()
  if not operation_id:raise TechError('revise_pending_add requires the accepted operation_id')
  item=args.get('item')
  if not isinstance(item,dict):raise TechError(f'{operation_id} revision requires one complete item without work_id')
  if 'work_id' in item:raise TechError(f'{operation_id} item must omit work_id; IDs are program-managed')
  validate_row('work_items',{**item,'work_id':'PENDING-AUTO-ID'})
  stage_id=stage['stage_id'];old_stage=self.state.get('pending_plan_operation_stage_id')
  if old_stage and old_stage!=stage_id:raise TechError('unresolved plan operations from another stage remain; resume or archive that stage first')
  log=self.state.setdefault('pending_plan_operations',[])
  rows=[x for x in log if x.get('operation_id')==operation_id and x.get('stage_id')==stage_id]
  if not rows:raise TechError(f'unknown pending add operation_id {operation_id}')
  current=next((x for x in reversed(rows) if x.get('status')=='current'),None)
  latest=rows[-1]
  if current and (current.get('operation') or {}).get('action')!='add':raise TechError(f'{operation_id} is not a pending add and cannot be revised with revise_pending_add')
  if not current and (latest.get('status')!='cancelled' or (latest.get('operation') or {}).get('action')!='cancel_pending_add'):
   raise TechError(f'{operation_id} has no current or explicitly cancelled pending add to revise')
  op={'action':'add','item':item};payload=sha(canon(op))
  if current and current.get('payload_sha256')==payload:
   return {'accepted':True,'idempotent_replay':True,'operation_id':operation_id,'operation_revision':current.get('revision'),'operation_count':sum(x.get('stage_id')==stage_id and x.get('status')=='current' for x in log),'target_work_id':None}
  prior_revision=max(int(x.get('revision',1)) for x in rows)
  if current:current['status']='superseded';current['superseded_by_revision']=prior_revision+1
  revision=prior_revision+1
  row={'operation_id':operation_id,'revision':revision,'stage_id':stage_id,'target_work_id':None,'payload_sha256':payload,'operation':op,'status':'current','origin':'model_revision','supersedes_operation_id':operation_id,'supersedes_revision':prior_revision,'recorded_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
  log.append(row);self._invalidate_pending_preview(stage_id);self.persist()
  return {'accepted':True,'idempotent_replay':False,'operation_id':operation_id,'operation_revision':revision,'supersedes_operation_id':operation_id,'operation_count':sum(x.get('stage_id')==stage_id and x.get('status')=='current' for x in log),'target_work_id':None,'substantive_content_modified_by_program':False}
 def cancel_pending_add(self,args,stage):
  operation_id=str(args.get('operation_id') or '').strip();reason=str(args.get('reason') or '').strip()
  if not operation_id:raise TechError('cancel_pending_add requires the accepted operation_id')
  if not reason:raise TechError(f'{operation_id} cancellation requires the model-authored reason')
  stage_id=stage['stage_id'];old_stage=self.state.get('pending_plan_operation_stage_id')
  if old_stage and old_stage!=stage_id:raise TechError('unresolved plan operations from another stage remain; resume or archive that stage first')
  log=self.state.setdefault('pending_plan_operations',[]);rows=[x for x in log if x.get('operation_id')==operation_id and x.get('stage_id')==stage_id]
  if not rows:raise TechError(f'unknown pending add operation_id {operation_id}')
  current=next((x for x in reversed(rows) if x.get('status')=='current'),None);latest=rows[-1]
  if not current:
   if latest.get('status')=='cancelled' and (latest.get('operation') or {}).get('reason')==reason:
    return {'accepted':True,'idempotent_replay':True,'operation_id':operation_id,'operation_revision':latest.get('revision'),'operation_count':sum(x.get('stage_id')==stage_id and x.get('status')=='current' for x in log),'target_work_id':None}
   raise TechError(f'{operation_id} has no current pending add to cancel')
  if (current.get('operation') or {}).get('action')!='add':raise TechError(f'{operation_id} is not a pending add and cannot be cancelled with cancel_pending_add')
  revision=max(int(x.get('revision',1)) for x in rows)+1;current['status']='superseded';current['superseded_by_revision']=revision
  cancel_op={'action':'cancel_pending_add','reason':reason};row={'operation_id':operation_id,'revision':revision,'stage_id':stage_id,'target_work_id':None,'payload_sha256':sha(canon(cancel_op)),'operation':cancel_op,'status':'cancelled','origin':'model_cancellation','supersedes_operation_id':operation_id,'supersedes_revision':revision-1,'recorded_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
  log.append(row);self._invalidate_pending_preview(stage_id);self.persist()
  return {'accepted':True,'idempotent_replay':False,'operation_id':operation_id,'operation_revision':revision,'operation_count':sum(x.get('stage_id')==stage_id and x.get('status')=='current' for x in log),'target_work_id':None,'cancelled':True}
 def queue_operation(self,args,stage,prior_worklist=None):
  action=args.get('action')
  if action=='revise_pending_add':return self.revise_pending_add(args,stage)
  if action=='cancel_pending_add':return self.cancel_pending_add(args,stage)
  if action not in {'keep','replace','close','split','add'}:raise TechError('action must be keep, replace, close, split, or add')
  op={'action':action}
  for key in ('work_id','candidate_id','item','items','reason','source_refs'):
   if key in args:op[key]=args[key]
  groups=self.groups(prior_worklist)
  program_filled_keep_work_id=False
  if action=='add':
   if any(k in op for k in ('work_id','candidate_id')):raise TechError('add does not take work_id or candidate_id; the program assigns the new work_id')
   item=op.get('item')
   if not isinstance(item,dict):raise TechError('add requires one complete item')
   if 'work_id' in item:raise TechError('item must omit work_id; the program assigns it')
   validate_row('work_items',{**item,'work_id':'PENDING-AUTO-ID'})
  else:
   if action=='keep':
    candidate_id=op.get('candidate_id')
    if not isinstance(candidate_id,str) or not candidate_id:raise TechError('keep requires one exact candidate_id')
    matches=[group_wid for group_wid,candidates in groups.items() if any(x.get('candidate_id')==candidate_id for x in candidates)]
    if len(matches)!=1:raise TechError(f'keep candidate_id {candidate_id!r} must uniquely identify one saved work_id; matches={matches}')
    resolved_wid=matches[0]
    supplied_wid=op.get('work_id')
    if supplied_wid is not None and supplied_wid!=resolved_wid:raise TechError(f'keep work_id {supplied_wid!r} conflicts with candidate_id {candidate_id!r}, which uniquely maps to work_id {resolved_wid!r}')
    if supplied_wid is None:
     op['work_id']=resolved_wid
     program_filled_keep_work_id=True
   wid=op.get('work_id')
   if not isinstance(wid,str) or wid not in groups:raise TechError('one valid saved work_id is required for '+action)
   if action=='keep':
    if op.get('candidate_id') not in {x['candidate_id'] for x in groups[wid]}:raise TechError('keep requires one exact candidate_id for this work_id')
   elif action=='replace':
    item=op.get('item')
    if not isinstance(item,dict):raise TechError('replace requires one complete item')
    if 'work_id' in item:raise TechError('replacement item must omit work_id; the program preserves it')
    validate_row('work_items',{**item,'work_id':wid})
   elif action=='close':
    if not str(op.get('reason') or '').strip():raise TechError('close requires the model-authored reason')
    refs=op.get('source_refs',[])
    if not isinstance(refs,list) or any(not isinstance(x,str) for x in refs):raise TechError('close source_refs must be a string array')
   else:
    rows=op.get('items');reason=str(op.get('reason') or '').strip()
    if not isinstance(rows,list) or not rows:raise TechError('split requires one or more complete child items')
    if not reason:raise TechError('split requires the model-authored reason')
    for child in rows:
     if not isinstance(child,dict) or 'work_id' in child:raise TechError('each split child must be a complete item without work_id')
     validate_row('work_items',{**child,'work_id':'PENDING-AUTO-ID'})
  stage_id=stage['stage_id'];old_stage=self.state.get('pending_plan_operation_stage_id')
  if old_stage and old_stage!=stage_id:raise TechError('unresolved plan operations from another stage remain; resume or archive that stage first')
  log=self.state.setdefault('pending_plan_operations',[]);target=op.get('work_id')
  payload=sha(canon(op));same=next((x for x in reversed(log) if x.get('stage_id')==stage_id and x.get('status')=='current' and x.get('payload_sha256')==payload),None)
  if same:return {'accepted':True,'idempotent_replay':True,'operation_id':same['operation_id'],'operation_revision':same['revision'],'operation_count':sum(x.get('stage_id')==stage_id and x.get('status')=='current' for x in log),'target_work_id':target,'program_filled_keep_work_id':program_filled_keep_work_id}
  prior=next((x for x in reversed(log) if target and x.get('stage_id')==stage_id and x.get('status')=='current' and x.get('target_work_id')==target),None)
  if prior:prior['status']='superseded';prior['superseded_by_pending_revision']=True
  seq=int(self.state.get('next_plan_operation_sequence',1));self.state['next_plan_operation_sequence']=seq+1
  revision=int(prior.get('revision',1))+1 if prior else 1
  row={'operation_id':f'OP-{stage_id}-{seq:04d}','revision':revision,'stage_id':stage_id,'target_work_id':target,'payload_sha256':payload,'operation':op,'status':'current','origin':'model','supersedes_operation_id':prior.get('operation_id') if prior else None,'recorded_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
  if program_filled_keep_work_id:row['program_resolution']={'field':'work_id','method':'unique_candidate_id','candidate_id':op['candidate_id'],'resolved_work_id':target}
  log.append(row);self.state['pending_plan_operation_stage_id']=stage_id;self.state.pop('pending_plan_preview_signature',None);self.state['previewed_plan_version_id']=None
  save(self.path,self.state)
  return {'accepted':True,'idempotent_replay':False,'operation_id':row['operation_id'],'operation_revision':revision,'supersedes_operation_id':row['supersedes_operation_id'],'operation_count':sum(x.get('stage_id')==stage_id and x.get('status')=='current' for x in log),'target_work_id':target,'assigned_work_id':'assigned only when the complete preview is assembled' if action=='add' else None,'program_filled_keep_work_id':program_filled_keep_work_id}
 def current_operations(self,stage_id):
  return [dict(x['operation']) for x in self.state.get('pending_plan_operations',[]) if x.get('stage_id')==stage_id and x.get('status')=='current']
 def pending_add_source_errors(self,current_rows,stage,docs,feedback_ids):
  known={d['document_id']:d for d in docs if d['public_date']<=stage['as_of']};errors=[]
  for row in current_rows:
   op=row.get('operation') or {}
   if op.get('action')!='add':continue
   seen=set()
   for ref in (op.get('item') or {}).get('source_refs') or []:
    if ref in seen:continue
    seen.add(ref)
    if ref=='TASK_ANCHOR' or ref in feedback_ids:continue
    m=re.fullmatch(r'([A-Za-z0-9_-]+):B(\d+)',str(ref))
    if not m:
     message=f'malformed source ref {ref!r}; expected doc_id:B# or an available feedback ID';code='malformed_source_ref'
    else:
     did,bi=m.group(1),int(m.group(2));doc=known.get(did)
     if doc is None or bi<1 or bi>len(doc.get('blocks',[])):
      message=f'unknown or post-cutoff source block {ref}';code='unknown_or_post_cutoff_source_ref'
     else:continue
    errors.append({'operation_id':row.get('operation_id'),'revision':row.get('revision'),'error_code':code,'source_ref':ref,'technical_error':message,'repair':'Use revise_pending_add with this operation_id and your complete corrected item, or cancel_pending_add if you choose to withdraw it. The program will not alter the item content.'})
  return errors
 def preview_pending(self,stage,prior_ids,docs,feedback_ids,prior_worklist=None):
  stage_id=stage['stage_id'];ops=self.current_operations(stage_id);groups=self.groups(prior_worklist)
  targets={x.get('work_id') for x in ops if x.get('action')!='add'}
  missing=sorted(set(groups)-targets)
  current_rows=[x for x in self.state.get('pending_plan_operations',[]) if x.get('stage_id')==stage_id and x.get('status')=='current']
  signature=sha(canon(ops))
  if self.state.get('pending_plan_preview_signature')==signature and self.state.get('active_plan_version_id'):
   plan=self.preview();return {'ready':True,'operation_count':len(ops),'pending_operation_ids':[x['operation_id'] for x in current_rows],**plan}
  if missing:
   return {'ready':False,'missing_work_ids':missing,'pending_operation_count':len(ops),'pending_operation_ids':[x['operation_id'] for x in current_rows],'pending_operations':[{'operation_id':x['operation_id'],'revision':x['revision'],'operation':x['operation']} for x in current_rows],'instruction':'Submit one explicit apply_plan_operation for each listed work_id, then preview again. No candidate has been chosen for a missing work_id.'}
  source_errors=self.pending_add_source_errors(current_rows,stage,docs,feedback_ids)
  if source_errors:
   return {'ready':False,'pending_operation_count':len(ops),'pending_operation_ids':[x['operation_id'] for x in current_rows],'technical_errors':source_errors,'instruction':'Correct or withdraw each named pending add by operation_id, then preview again. The model chooses the content and sources; the program only stores revisions and checks structure.'}
  result=self.apply({'operations':ops},stage,prior_ids,docs,feedback_ids,prior_worklist)
  plan=self.preview()
  # After a preview, carry forward only the unique candidate in each current
  # work_id group. This is continuation of the model's own draft, not conflict resolution.
  for row in current_rows:row['status']='consumed_by_preview'
  new_groups=self.groups(prior_worklist);record_list=self.state.setdefault('pending_plan_operations',[])
  for wid,candidates in new_groups.items():
   if len(candidates)!=1:raise TechError(f'preview contains an unresolved candidate conflict for work_id {wid}')
   cand=candidates[0];seq=int(self.state.get('next_plan_operation_sequence',1));self.state['next_plan_operation_sequence']=seq+1
   op={'action':'keep','work_id':wid,'candidate_id':cand['candidate_id']};payload=sha(canon(op))
   record_list.append({'operation_id':f'OP-{stage_id}-{seq:04d}','revision':1,'stage_id':stage_id,'target_work_id':wid,'payload_sha256':payload,'operation':op,'status':'current','origin':'program_carry_forward_unique_preview_candidate','supersedes_operation_id':None,'recorded_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())})
  baseline=self.current_operations(stage_id);self.state['pending_plan_preview_signature']=sha(canon(baseline));self.state['previewed_plan_version_id']=plan['plan_version_id'];save(self.path,self.state)
  plan.update({'ready':True,'operation_count':len(ops),'pending_operation_ids':[x['operation_id'] for x in self.state.get('pending_plan_operations',[]) if x.get('stage_id')==stage_id and x.get('status')=='current'],'plan_apply_receipt':result})
  return plan
 def preview(self):
  version=self.state.get('active_plan_version_id');draft=next((x for x in self.state.get('plan_drafts',[]) if x['plan_version_id']==version),None)
  if not draft:raise TechError('no complete plan draft is available; submit explicit model decisions first')
  self.state['previewed_plan_version_id']=version;save(self.path,self.state)
  return {'plan_version_id':version,'payload_sha256':draft['payload_sha256'],'current_worklist':draft['current_worklist'],'retired_work':draft['retired_work'],'change_summary':draft['change_summary'],'item_versions':draft.get('item_versions',[]),'limits':draft.get('limits',[])}
 def confirm(self,args):
  if args.get('confirmed') is not True:raise TechError('confirmed must be true after reviewing preview_current_plan')
  version=self.state.get('active_plan_version_id')
  if not version or self.state.get('previewed_plan_version_id')!=version:raise TechError('preview_current_plan must be called for the active version before confirmation')
  plan=self.preview();limits=args.get('limits')
  if not isinstance(limits,list) or any(not isinstance(x,str) for x in limits):raise TechError('limits must be a string array; an empty array is allowed')
  plan['limits']=limits;plan['confirmation']={'confirmed':True,'plan_version_id':plan['plan_version_id'],'payload_sha256':plan['payload_sha256']}
  operation_log=[dict(x) for x in self.state.get('pending_plan_operations',[]) if x.get('stage_id')==self.state.get('pending_plan_operation_stage_id')]
  plan['plan_operation_history']=operation_log
  self.state.setdefault('plan_operation_history',[]).append({'stage_id':self.state.get('pending_plan_operation_stage_id'),'plan_version_id':version,'operations':operation_log})
  self.state['confirmed_plan']=plan;self.state['pending_plan_operations']=[];self.state['pending_plan_operation_stage_id']=None;self.state.pop('pending_plan_preview_signature',None);save(self.path,self.state)
  return plan

