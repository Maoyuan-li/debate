from __future__ import annotations
import argparse, collections, gzip, hashlib, json, math, os, re, time
from datetime import datetime, timezone
from pathlib import Path
import requests
from runner_v31_tat_lib_v17 import MODEL,EXPECTED_DIGEST,OPTIONS,PROTOCOL_COMMIT,CASE_ID,NEUTRAL_ID,TOOLS,Ledger,PlanLedger,TechError,ProgressGuard,PROGRESS_RULES,load,save,append,read_lines,sha,canon

CONTEXT_MANAGEMENT='v31_exact_visible_paged_reads_and_program_managed_plan_versions'
RUNTIME_VERSION='v31.7'
VISIBILITY_REGISTRY_VERSION='v22_actual_request_messages_plus_paged_submission_ranges'
PROGRESS_CONFIG_PATH=Path(__file__).resolve().parent/'no_progress_config_v31.json'
PROGRESS_CONFIG=load(PROGRESS_CONFIG_PATH)
if PROGRESS_CONFIG.get('runtime_version')!=RUNTIME_VERSION or PROGRESS_CONFIG.get('thresholds')!=PROGRESS_RULES:raise RuntimeError('no_progress_config_v31.json disagrees with runtime version or progress thresholds')

MODEL_VISIBLE_RUNTIME_FIELDS=(
 'actual_model','requested_options','think','progress_rules','context_management',
 'compaction_recovery_index_policy','context_compaction_trigger_fraction','empty_no_tool_recovery_limit',
 'tool_processing_policy','search_result_presentation','history_presentation','history_recovery_index',
 'history_duplicate_policy','history_retrieval_policy','history_guidance_replacement_policy',
 'history_retrieval_guidance','submission_recovery_context','archived_search_recovery_policy',
 'archived_search_page_size','search_recovery_index','search_duplicate_handling','source_recovery_policy',
 'source_recovery_guidance','source_duplicate_policy','native_context_boundary_policy',
 'submission_payload_normalization','search_duplicate_policy','search_duplicate_reminder_policy',
 'search_duplicate_escalation_policy','search_duplicate_escalation_thresholds',
 'search_exhaustion_visibility_policy','search_duplicate_verification_policy',
 'history_message_shape_policy','visibility_registry_version','tools_schema_sha256'
)

def model_visible_runtime_signature(runtime):
 tag=runtime.get('tag') or {}
 signature={key:runtime.get(key) for key in MODEL_VISIBLE_RUNTIME_FIELDS}
 signature['model_name']=tag.get('name') or runtime.get('actual_model')
 signature['model_digest']=tag.get('digest') or runtime.get('digest')
 return json.loads(json.dumps(signature,ensure_ascii=False,sort_keys=True))

def classify_runtime_transition(state,current_runtime,data_package_id,protocol_hash):
 old_id=state.get('runtime_config_id')
 previous=next((x for x in current_runtime.get('previous_runtime_configs',[]) if x.get('runtime_config_id')==old_id),None)
 if not previous or not previous.get('model_visible_signature'):
  return {'compatible':False,'reason':'previous model-visible runtime signature is unavailable','changed_fields':['missing_previous_signature']}
 old_sig=previous['model_visible_signature'];new_sig=model_visible_runtime_signature(current_runtime)
 changed=[key for key in sorted(set(old_sig)|set(new_sig)) if old_sig.get(key)!=new_sig.get(key)]
 if state.get('data_package_id')!=data_package_id:changed.append('data_package_id')
 if state.get('protocol_hash')!=protocol_hash:changed.append('protocol_hash')
 return {'compatible':not changed,'reason':'code-only runtime change; model-visible conditions are unchanged' if not changed else 'model-visible or experiment identity changed','changed_fields':changed,'previous_runtime_config_id':old_id,'current_runtime_config_id':current_runtime.get('runtime_config_id')}

def migrate_progress_monitor(existing,runtime_version,transition):
 if not transition.get('compatible'):return None
 migrated=json.loads(json.dumps(existing,ensure_ascii=False))
 old_version=migrated.get('runtime_version')
 migrated['runtime_version']=runtime_version
 migrated.setdefault('runtime_migrations',[]).append({'from':old_version,'to':runtime_version,'reason':'compatible code-only runtime transition; counters and timestamps preserved'})
 return migrated

def normalize_feedback_deliveries(records,stages):
 by_date={x['as_of']:x['stage_id'] for x in stages};by_id={x['stage_id']:x for x in stages};out=[]
 for record in records:
  stage_id=record.get('delivery_stage')
  available_at=record.get('role_available_at') or record.get('simulated_available_at')
  if stage_id:
   if stage_id not in by_id:raise ValueError(f"Feedback {record.get('record_id')} has unknown delivery_stage {stage_id}")
   if available_at and available_at>by_id[stage_id]['as_of']:raise ValueError(f"Feedback {record.get('record_id')} becomes available after its delivery_stage cutoff")
  else:
   if not available_at:raise ValueError(f"Feedback {record.get('record_id')} has no role_available_at or delivery_stage")
   if available_at not in by_date:raise ValueError(f"Feedback {record.get('record_id')} availability date is not a stage cutoff")
   stage_id=by_date[available_at]
  out.append({'record_id':record['record_id'],'delivery_stage':stage_id,'role_available_at':available_at or by_id[stage_id]['as_of']})
 return out
COMPACTION_RECOVERY_INDEX_POLICY='deduped_source_ranges_query_progress_and_on_demand_raw_pages_v1'
SEARCH_PRESENTATION='full_exact_search_pages_at_most_three_hits_current_context_v4'
HISTORY_PRESENTATION='hide_history_fetch_plumbing_preserve_raw_logs_v1'
HISTORY_RECOVERY_INDEX='record_id_and_pagination_index_v5_with_search_excerpt_offsets'
HISTORY_DUPLICATE_POLICY='suppress_fully_visible_ranges_and_return_only_uncovered_partial_ranges_v3'
HISTORY_RETRIEVAL_POLICY='system_priority_paged_recovery_before_requery_allow_rerun_if_missing_or_new_evidence_v2'
HISTORY_GUIDANCE_REPLACEMENT_POLICY='replace_older_runtime_retrieval_only_guidance_with_current_v1'
HISTORY_RETRIEVAL_GUIDANCE='[Technical, retrieval-only rule after context compaction] For an exact query listed in the compact search index, continue at the next unseen result offset across saved and live results, in pages of at most three. Follow next_offset when available. Once preserved hits are exhausted, the runtime runs the same search at the next unseen offset rather than restarting at offset zero. To re-fetch a particular page that is no longer visible, specify its explicit offset; verification_reason permits a fresh live re-check. If all hits are exhausted, the tool reports that fact; explicit offsets and verification remain allowed. For exact raw character passages, read_history with focused pages is also allowed; search_history excerpt offsets can locate the passage. A record ID alone is not evidence. Reuse text only when the exact text is currently visible. Never insert all historical results at once. This changes retrieval only, not the work plan.'
SUBMISSION_RECOVERY_CONTEXT='exact_visible_paged_submission_retrieval_and_program_managed_single_operation_plan_queue_v2_operation_id_revisions'
PLAN_INTERFACE_GUIDANCE='''[Runtime tools and submission v31.7]
Use list_plan_candidates to inspect exact saved candidates and conflicts. Submit one explicit plan action per apply_plan_operation call; do not assemble an operations array or enter program-managed IDs. For keep, provide one exact candidate_id; the program fills and verifies work_id only when that candidate_id uniquely maps to one saved work_id. If you also provide work_id, it must match. Use replace/close/split with one saved work_id, or add one genuinely new item. If preview reports a technical error for a pending add, use revise_pending_add with the named operation_id and your complete corrected item, or cancel_pending_add with your operation_id and reason. The program assigns revisions and preserves every prior version. Use read_accepted_submission with kind=plan_operations, operation_id, and—when reviewing an archived version—operation_revision; long content is paged and exact visible ranges are not repeated. You choose all substantive content and sources. No fixed direction count is imposed; empty retired/change lists are valid. Preview the complete plan and confirm it when ready.'''
SEARCH_RECOVERY_INDEX='current_stage_query_to_raw_record_hit_ranges_and_live_offset_cursor_v5'
SEARCH_DUPLICATE_HANDLING='suppress_only_when_exact_result_currently_visible_v2'
SOURCE_RECOVERY_POLICY='source_locator_index_targeted_range_retrieval_paged_v2'
SOURCE_RECOVERY_GUIDANCE='[Technical source-retrieval rule] After compaction, a locator is not visible source text. Do not reload every previously read file or every block range just to recreate the old context. Retrieve only exact document/block ranges needed for the next unresolved work item; for large documents use focused ranges and continue with next_block as needed. Re-reading is allowed after compaction and must not be blocked; while exact text is visible, reuse it unless you need to verify it. This changes retrieval only, not the work plan.'
SOURCE_DUPLICATE_POLICY='suppress_only_when_exact_blocks_currently_visible_v1'
NATIVE_CONTEXT_BOUNDARY_POLICY='recover_length_end_near_native_context_after_archiving_raw_response_v1'
SUBMISSION_PAYLOAD_NORMALIZATION='lossless_json_array_string_to_array_for_tool_payload_v1'
SEARCH_DUPLICATE_POLICY='do_not_repeat_exact_query_and_same_visible_verification_request_allow_after_compaction_v2'
SEARCH_DUPLICATE_VERIFICATION_POLICY='suppress_same_query_and_same_reason_only_while_verification_result_visible_allow_after_compaction_v1'
SEARCH_DUPLICATE_REMINDER_POLICY='one_technical_recovery_after_five_currently_visible_identical_result_calls_v1'
SEARCH_DUPLICATE_ESCALATION_POLICY='pause_after_ten_identical_result_calls_or_other_no_progress_threshold_v1'
SEARCH_DUPLICATE_ESCALATION_THRESHOLDS=()
SEARCH_EXHAUSTION_VISIBILITY_POLICY='suppress_same_visible_no_more_hits_page_allow_after_compaction_or_distinct_verification_v1'
HISTORY_MESSAGE_SHAPE_POLICY='preserve_non_object_model_message_rows_as_raw_history_v1'
RAW_RESTORE_BEGIN='[[RAW_SOURCE_RESTORE_JSON_BEGIN]]'
RAW_RESTORE_END='[[RAW_SOURCE_RESTORE_JSON_END]]'
ARCHIVED_SEARCH_RECOVERY_POLICY='re_fetch_saved_hits_then_live_search_next_unseen_offset_in_three_hit_pages_explicit_offset_allows_reread_v3'
ARCHIVED_SEARCH_PAGE_SIZE=3
SEARCH_DUPLICATE_GUIDANCE='[Technical retrieval rule] Use an exact search result when it is present in the current context. A verification_reason permits an exact re-check. Do not repeat the same query with the same verification_reason while that verification result is still visible; use it. A different explicit verification_reason is allowed. If compaction removes the result from the current context, retrieval is allowed. This affects retrieval only, not the work plan.'
COMPACTION_TRIGGER_FRACTION=0.78
EMPTY_NO_TOOL_RECOVERY_LIMIT=1
TOOL_PROCESSING_POLICY='process_every_response_outside_first_request_service_check'

def advance_visible_duplicate_result_count(state,record_id):
 counts=state.setdefault('visible_duplicate_result_counts',{})
 count=int(counts.get(record_id,0))+1
 counts[record_id]=count
 last=state.setdefault('visible_duplicate_result_last_thresholds',{})
 crossed=[t for t in SEARCH_DUPLICATE_ESCALATION_THRESHOLDS if t<=count and t>int(last.get(record_id,0))]
 threshold=max(crossed) if crossed else None
 if threshold is not None:last[record_id]=threshold
 return count,threshold

def reset_visible_duplicate_result_counts(state):
 state['visible_duplicate_result_counts']={}
 state['visible_duplicate_result_last_thresholds']={}
 state.pop('visible_duplicate_search_streak',None)

for _tool in TOOLS:
 _fn=_tool.get('function',{});_name=_fn.get('name')
 if _name in {'read_history','read_document','search_documents','read_accepted_submission'}:
  _fn['parameters']['properties']['verification_reason']={'type':'string'}
  _fn['description'] += ' Duplicate content is suppressed only while the exact original range/result is still present in the current model context. After context compaction it can be retrieved again. Provide verification_reason to repeat a range/query that is already visible for an exact check.'
  if _name=='search_documents': _fn['description'] += ' A first exact re-check with verification_reason is allowed. Do not repeat the same query with the same verification_reason while that verification result is visible. After compaction, an exact query is recovered in pages of at most three. If offset is omitted, the runtime continues at the next unseen hit offset across archived and live results; when saved hits end it runs a live search at that next offset, never restarting at zero by default. An explicit offset can re-fetch an earlier page even after compaction. A verification_reason permits a fresh live search. If all hits are exhausted, it reports no further hits; explicit offset and verification remain available. This changes retrieval only, not the task or work plan.'
  if _name=='read_history': _fn['description'] += ' If a requested character range partly overlaps text already visible in the current context, only the first contiguous unseen span is returned with returned_range, already_visible_ranges, and remaining_unseen_ranges; reuse visible text and request only other unseen spans if needed. A verification_reason allows full-range re-reading.'
  if _name=='read_accepted_submission':
   _fn['parameters']['properties']['verification_reason']={'type':'string'}
   _fn['description'] += ' Visibility is rebuilt from the exact messages sent in the current request. A response gives part_id, content_sha256, returned_range, exact message position, next_start_char, and end_of_content. Optional field and item_index read exact saved fields. verification_reason permits exact re-reading.'
 if _name=='search_history': _fn['description'] += ' Each hit includes excerpt_start_char and excerpt_end_char offsets into the exact preserved raw record. After compaction, use the indexed record_id plus these offsets with read_history to recover original text in pages; rerun a search only if the record cannot be retrieved or new evidence is required.'

def words(s): return re.findall(r'[A-Za-z0-9$]+',str(s).lower())

def merge_ranges(ranges):
 out=[]
 for a,b in sorted((int(x[0]),int(x[1])) for x in ranges if len(x)>=2):
  if not out or a>out[-1][1]+1:out.append([a,b])
  else:out[-1][1]=max(out[-1][1],b)
 return out

def range_label(ranges):
 return ','.join(str(a) if a==b else f'{a}-{b}' for a,b in ranges)

class Experiment:
 def __init__(self,args):
  self.resume_paused=bool(getattr(args,'resume_paused',False))
  self.pkg=Path(args.package_root); self.out=Path(args.output_root); self.api=args.api_base.rstrip('/')
  self.out.mkdir(parents=True,exist_ok=True)
  for folder in ['stages','requests','responses']: (self.out/folder).mkdir(exist_ok=True)
  self.pkgm=load(self.pkg/'generation_manifest.json'); self.docs=load(self.pkg/'generation/corpus.json'); self.docmap={x['document_id']:x for x in self.docs}
  self.role=load(self.pkg/'generation/role_card.json'); self.stages=load(self.pkg/'orchestration/stage_schedule.json')
  self.feedback=load(self.pkg/'generation/feedback_by_stage.json')['records']; self.deliveries=normalize_feedback_deliveries(self.feedback,self.stages)
  self.template=(self.pkg/'generation/instructions.txt').read_text(encoding='utf-8-sig'); self.session=requests.Session()
  self.verify_package(); self.protocol_hash=self.protocol_hash(); self.runtime=self.verify_runtime()
  runtime_path=self.out/'runtime.json'
  if runtime_path.exists():
   old_runtime=load(runtime_path)
   previous=old_runtime.get('previous_runtime_configs',[])
   if old_runtime.get('runtime_config_id') and old_runtime.get('runtime_config_id')!=self.runtime.get('runtime_config_id'):
    previous.append({'runtime_config_id':old_runtime.get('runtime_config_id'),'runtime_version':old_runtime.get('runtime_version'),'context_management':old_runtime.get('context_management'),'search_result_presentation':old_runtime.get('search_result_presentation'),'model_visible_signature':model_visible_runtime_signature(old_runtime),'verified_utc':old_runtime.get('verified_utc')})
   self.runtime['previous_runtime_configs']=previous
   if old_runtime.get('runtime_config_id')==self.runtime.get('runtime_config_id'):
    for key in ('ps_after_first_request','loaded_context_length','ps_after_run'):
     if old_runtime.get(key) is not None:self.runtime[key]=old_runtime[key]
   save(runtime_path,self.runtime)
  else:save(runtime_path,self.runtime)
  self.state_path=self.out/'active_state.json'; self.completed={p.name for p in (self.out/'stages').iterdir() if p.is_dir() and (p/'final.json').exists()}
  active_status=load(self.state_path).get('status') if self.state_path.exists() else None
  if not (active_status and str(active_status).startswith('PAUSED_') and not self.resume_paused):
   self.write_status('RUNNING',completed_stages=sorted(self.completed))
 def now(self): return time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
 def verify_package(self):
  if self.pkgm.get('package_state')!='FROZEN_PRE_GENERATION' or self.pkgm.get('execution_view')!='GENERATION_ONLY': raise RuntimeError('Generation-only package manifest missing or not frozen')
  if self.pkgm.get('protocol_commit')!=PROTOCOL_COMMIT: raise RuntimeError('Frozen package protocol commit mismatch')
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
  full_id=self.pkgm.get('full_data_package_id');contract=load(self.pkg/'protocol_hash_contract.json')
  if full_id is not None and full_id!=self.pkgm.get('data_package_id'): raise RuntimeError('Full data package commitment mismatch')
  if contract.get('protocol_commit')!=PROTOCOL_COMMIT: raise RuntimeError('Protocol hash contract commit mismatch')
  if contract.get('data_package_id') is not None and contract.get('data_package_id')!=self.pkgm.get('data_package_id'): raise RuntimeError('Protocol hash contract data package mismatch')
  if full_id is None and contract.get('data_package_id')!=self.pkgm.get('data_package_id'): raise RuntimeError('Legacy package lacks an independently matching data package commitment')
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
  runner_file=Path(__file__).resolve(); lib_file=runner_file.parent.parent/'runner_v31_tat_lib_v17.py';launcher_file=runner_file.with_name('run_one_stage_v31.py')
  runtime_spec={'runtime_version':RUNTIME_VERSION,'runner_sha256':sha(runner_file.read_bytes()),'library_sha256':sha(lib_file.read_bytes()),'launcher_sha256':sha(launcher_file.read_bytes()) if launcher_file.is_file() else None,'progress_config_sha256':sha(PROGRESS_CONFIG_PATH.read_bytes()),'progress_rules':PROGRESS_RULES,'actual_model':MODEL,'digest':EXPECTED_DIGEST,'options':OPTIONS,'think':False,'context_management':CONTEXT_MANAGEMENT,'compaction_recovery_index_policy':COMPACTION_RECOVERY_INDEX_POLICY,'context_compaction_trigger_fraction':COMPACTION_TRIGGER_FRACTION,'empty_no_tool_recovery_limit':EMPTY_NO_TOOL_RECOVERY_LIMIT,'tool_processing_policy':TOOL_PROCESSING_POLICY,'search_result_presentation':SEARCH_PRESENTATION,'history_presentation':HISTORY_PRESENTATION,'history_recovery_index':HISTORY_RECOVERY_INDEX,'history_duplicate_policy':HISTORY_DUPLICATE_POLICY,'history_retrieval_policy':HISTORY_RETRIEVAL_POLICY,'history_guidance_replacement_policy':HISTORY_GUIDANCE_REPLACEMENT_POLICY,'history_retrieval_guidance':HISTORY_RETRIEVAL_GUIDANCE,'submission_recovery_context':SUBMISSION_RECOVERY_CONTEXT,'archived_search_recovery_policy':ARCHIVED_SEARCH_RECOVERY_POLICY,'archived_search_page_size':ARCHIVED_SEARCH_PAGE_SIZE,'search_recovery_index':SEARCH_RECOVERY_INDEX,'search_duplicate_handling':SEARCH_DUPLICATE_HANDLING,'source_recovery_policy':SOURCE_RECOVERY_POLICY,'source_recovery_guidance':SOURCE_RECOVERY_GUIDANCE,'source_duplicate_policy':SOURCE_DUPLICATE_POLICY,'native_context_boundary_policy':NATIVE_CONTEXT_BOUNDARY_POLICY,'submission_payload_normalization':SUBMISSION_PAYLOAD_NORMALIZATION,'search_duplicate_policy':SEARCH_DUPLICATE_POLICY,'search_duplicate_reminder_policy':SEARCH_DUPLICATE_REMINDER_POLICY,'search_duplicate_escalation_policy':SEARCH_DUPLICATE_ESCALATION_POLICY,'search_duplicate_escalation_thresholds':SEARCH_DUPLICATE_ESCALATION_THRESHOLDS,'search_exhaustion_visibility_policy':SEARCH_EXHAUSTION_VISIBILITY_POLICY,'search_duplicate_verification_policy':SEARCH_DUPLICATE_VERIFICATION_POLICY,'history_message_shape_policy':HISTORY_MESSAGE_SHAPE_POLICY,'visibility_registry_version':VISIBILITY_REGISTRY_VERSION,'tools_schema_sha256':sha(canon(TOOLS))}
  runtime_id='sha256:'+sha(canon(runtime_spec))
  return {'verified_utc':self.now(),'runtime_version':RUNTIME_VERSION,'runner_sha256':runtime_spec['runner_sha256'],'library_sha256':runtime_spec['library_sha256'],'launcher_sha256':runtime_spec['launcher_sha256'],'progress_config_sha256':runtime_spec['progress_config_sha256'],'progress_rules':PROGRESS_RULES,'tag':tag,'show':s.json(),'ps_before':ps.json(),'requested_options':OPTIONS,'think':False,'context_management':CONTEXT_MANAGEMENT,'compaction_recovery_index_policy':COMPACTION_RECOVERY_INDEX_POLICY,'context_compaction_trigger_fraction':COMPACTION_TRIGGER_FRACTION,'empty_no_tool_recovery_limit':EMPTY_NO_TOOL_RECOVERY_LIMIT,'tool_processing_policy':TOOL_PROCESSING_POLICY,'search_result_presentation':SEARCH_PRESENTATION,'history_presentation':HISTORY_PRESENTATION,'history_recovery_index':HISTORY_RECOVERY_INDEX,'history_duplicate_policy':HISTORY_DUPLICATE_POLICY,'history_retrieval_policy':HISTORY_RETRIEVAL_POLICY,'history_guidance_replacement_policy':HISTORY_GUIDANCE_REPLACEMENT_POLICY,'history_retrieval_guidance':HISTORY_RETRIEVAL_GUIDANCE,'submission_recovery_context':SUBMISSION_RECOVERY_CONTEXT,'archived_search_recovery_policy':ARCHIVED_SEARCH_RECOVERY_POLICY,'archived_search_page_size':ARCHIVED_SEARCH_PAGE_SIZE,'search_recovery_index':SEARCH_RECOVERY_INDEX,'search_duplicate_handling':SEARCH_DUPLICATE_HANDLING,'source_recovery_policy':SOURCE_RECOVERY_POLICY,'source_recovery_guidance':SOURCE_RECOVERY_GUIDANCE,'source_duplicate_policy':SOURCE_DUPLICATE_POLICY,'native_context_boundary_policy':NATIVE_CONTEXT_BOUNDARY_POLICY,'submission_payload_normalization':SUBMISSION_PAYLOAD_NORMALIZATION,'search_duplicate_policy':SEARCH_DUPLICATE_POLICY,'search_duplicate_reminder_policy':SEARCH_DUPLICATE_REMINDER_POLICY,'search_duplicate_escalation_policy':SEARCH_DUPLICATE_ESCALATION_POLICY,'search_duplicate_escalation_thresholds':SEARCH_DUPLICATE_ESCALATION_THRESHOLDS,'search_exhaustion_visibility_policy':SEARCH_EXHAUSTION_VISIBILITY_POLICY,'search_duplicate_verification_policy':SEARCH_DUPLICATE_VERIFICATION_POLICY,'history_message_shape_policy':HISTORY_MESSAGE_SHAPE_POLICY,'visibility_registry_version':VISIBILITY_REGISTRY_VERSION,'tools_schema_sha256':sha(canon(TOOLS)),'max_output_tokens':None,'generation_limit':'num_predict=-1','runtime_config_id':runtime_id}
 def write_status(self,status,**more):
  x={'case_id':CASE_ID,'neutral_case_id':NEUTRAL_ID,'model_id':MODEL,'actual_model':MODEL,'arm':'FEEDBACK','protocol_commit':PROTOCOL_COMMIT,'data_package_id':self.pkgm['data_package_id'],'protocol_hash':self.protocol_hash,'runtime_config_id':self.runtime.get('runtime_config_id'),'status':status,'updated_utc':self.now(),**more};save(self.out/'status.json',x)
 def adopt_compatible_runtime(self,state,stage,folder):
  current=self.runtime.get('runtime_config_id')
  if state.get('runtime_config_id')==current and state.get('runtime_version')==RUNTIME_VERSION:return True
  transition=classify_runtime_transition(state,self.runtime,self.pkgm['data_package_id'],self.protocol_hash)
  changed=set(transition.get('changed_fields',[]))
  explicit_interface=(state.get('runtime_version')=='v31.3' and RUNTIME_VERSION=='v31.4' and state.get('status')=='PAUSED_SUBMISSION_STRUCTURE_ERROR' and changed.issubset({'tools_schema_sha256','submission_recovery_context'}))
  monitor=state.get('progress_monitor') or {}
  explicit_preview_fix=(state.get('runtime_version')=='v31.4' and RUNTIME_VERSION=='v31.5' and state.get('status')=='PAUSED_SUBMISSION_STRUCTURE_ERROR' and stage.get('stage_id')=='R01' and monitor.get('consecutive_submission_error_code')=='preview_current_plan must be called for the active version before confirmation' and monitor.get('consecutive_submission_error_count')==3 and transition.get('compatible') and not changed)
  if explicit_preview_fix:changed.add('preview_result_fingerprint_semantics')
  current_adds=[x for x in (state.get('pending_plan_operations') or []) if x.get('stage_id')==stage.get('stage_id') and x.get('status')=='current' and (x.get('operation') or {}).get('action')=='add']
  explicit_pending_add_fix=(state.get('runtime_version')=='v31.5' and RUNTIME_VERSION=='v31.6' and state.get('status')=='PAUSED_SUBMISSION_STRUCTURE_ERROR' and stage.get('stage_id')=='R01' and bool(current_adds) and bool(changed) and 'tools_schema_sha256' in changed and changed.issubset({'tools_schema_sha256','submission_recovery_context'}))
  explicit_interface=explicit_interface or explicit_preview_fix or explicit_pending_add_fix
  if not transition.get('compatible') and not explicit_interface:
   state['status']='PAUSED_RUNTIME_INCOMPATIBLE';state['pause_reason']=transition['reason'];state['runtime_transition_check']=transition;save(self.out/'active_state.json',state)
   event={'runtime_version':RUNTIME_VERSION,'stage_id':stage['stage_id'],'recorded_utc':self.now(),'action':'pause_incompatible_runtime_transition','transition':transition,'pending_request_id':state.get('last_request_id'),'pending_tool_count':len(state.get('pending_calls',[]))-int(state.get('pending_index',0))}
   append(folder/'runtime_config_transitions.jsonl',event);append(self.out/'runtime_config_transitions.jsonl',event)
   self.write_status('PAUSED_RUNTIME_INCOMPATIBLE',current_stage=stage['stage_id'],pause_reason=transition['reason'],changed_fields=transition['changed_fields'])
   return False
  monitor=state.get('progress_monitor') or {};duplicate_seed=None
  if monitor.get('version')=='progress_guard_v1' and monitor.get('runtime_version')!=RUNTIME_VERSION:
   progress_transition={'compatible':True,'reason':'model, task, evidence, feedback and no-progress thresholds unchanged; tool interface versioned separately'}
   migrated=migrate_progress_monitor(monitor,RUNTIME_VERSION,progress_transition)
   if migrated is None:
    state['status']='PAUSED_RUNTIME_INCOMPATIBLE';state['pause_reason']='progress monitor cannot be migrated without changing threshold counters';save(self.out/'active_state.json',state)
    self.write_status('PAUSED_RUNTIME_INCOMPATIBLE',current_stage=stage['stage_id'],pause_reason=state['pause_reason']);return False
   state['progress_monitor']=migrated
   duplicate_seed=self.seed_visible_duplicate_counts_from_history(state,folder)
  if explicit_pending_add_fix:
   monitor=state.setdefault('progress_monitor',{})
   if not monitor.get('technical_recovery_window_started_epoch'):
    monitor['technical_recovery_window_started_epoch']=time.time()
    monitor['technical_recovery_window_started_utc']=self.now()
  old_id=state.get('runtime_config_id');old_version=state.get('runtime_version')
  pending_count=len(state.get('pending_calls',[]))-int(state.get('pending_index',0))
  event={'runtime_version':RUNTIME_VERSION,'stage_id':stage['stage_id'],'recorded_utc':self.now(),'action':'resume_saved_state_after_explicit_versioned_runtime_behavior_change' if explicit_interface else 'resume_saved_state_without_compaction','from_runtime_config_id':old_id,'to_runtime_config_id':current,'from_runtime_version':old_version,'pending_request_id':state.get('last_request_id'),'pending_tool_count':pending_count,'model_visible_signature_unchanged':not explicit_interface,'explicit_interface_change':explicit_interface,'explicit_pending_add_recovery':explicit_pending_add_fix,'explicit_preview_fingerprint_recovery':explicit_preview_fix,'changed_fields':sorted(changed),'progress_counters_preserved':True,'last_progress_epoch_preserved':(state.get('progress_monitor') or {}).get('last_progress_epoch'),'technical_recovery_window_started_epoch':(state.get('progress_monitor') or {}).get('technical_recovery_window_started_epoch'),'technical_recovery_window_is_not_progress':True,'visible_duplicate_history_seed':duplicate_seed,'request_replayed':False}
  state['runtime_config_id']=current;state['runtime_version']=RUNTIME_VERSION;state.pop('pending_runtime_compaction',None);state.setdefault('runtime_recovery_events',[]).append(event);save(self.out/'active_state.json',state)
  append(folder/'runtime_config_transitions.jsonl',event);append(self.out/'runtime_config_transitions.jsonl',event)
  return True
 def avail(self,stage): return [d for d in self.docs if d['public_date']<=stage['as_of']]
 def metadata(self,d): return {k:d.get(k) for k in ['document_id','title','public_date','publisher','source_system','url','form','source_kind']}|{'total_blocks':len(d.get('blocks',[]))}
 def search_key(self,args):
  return json.dumps({k:v for k,v in (args or {}).items() if k!='verification_reason'},ensure_ascii=False,sort_keys=True,separators=(',',':'))
 def mark_visible_source(self,state,document_id,start_block,end_block,record_id):
  if not document_id or end_block<start_block:return
  row={'document_id':document_id,'start_block':int(start_block),'end_block':int(end_block),'record_id':record_id}
  rows=state.setdefault('visible_source_ranges',[])
  if row not in rows:rows.append(row)
 def source_blocks_are_exact(self,document_id,blocks):
  doc=self.docmap.get(document_id,{})
  for row in blocks or []:
   m=re.fullmatch(r'(.+):B(\d+)',str(row.get('block_id') or ''))
   if not m or m.group(1)!=document_id:return False
   index=int(m.group(2))-1
   if index<0 or index>=len(doc.get('blocks',[])) or row.get('text')!=doc['blocks'][index]:return False
  return bool(blocks)
 def mark_exact_source_blocks(self,state,document_id,blocks,record_id):
  ids=[]
  if not self.source_blocks_are_exact(document_id,blocks):return ids
  for row in blocks:
   m=re.fullmatch(r'(.+):B(\d+)',str(row.get('block_id') or ''));bi=int(m.group(2))
   self.mark_visible_source(state,document_id,bi,bi,record_id);ids.append(row['block_id'])
  return ids
 def search_hit_fingerprint(self,hit):
  return sha(canon({'block_id':hit.get('block_id'),'excerpt':hit.get('excerpt')}))
 def mark_visible_history(self,state,record_id,start_char,end_char):
  if not record_id or end_char<=start_char:return
  rows=state.setdefault('visible_history_ranges',{}).setdefault(record_id,[]);interval=[int(start_char),int(end_char)]
  if interval not in rows:rows.append(interval)
 def _mark_from_history_payload(self,state,raw_text):
  try:event=json.loads(raw_text)
  except Exception:return
  name=event.get('tool_name');args=event.get('arguments') or {};result=event.get('result') or {};rid=event.get('history_record_id')
  if name=='read_document':
   doc=(result.get('document') or {}).get('document_id') or args.get('document_id');self.mark_exact_source_blocks(state,doc,result.get('blocks') or [],rid)
  elif name=='search_documents' and not result.get('cached_duplicate') and not result.get('already_visible'):
   if result.get('no_more_hits'):self.mark_visible_search_exhaustion(state,args,rid,result)
   else:self.mark_visible_search_result(state,args,rid,result)
 def rebuild_visible_registry(self,state):
  # Current visibility is reconstructed only from the exact message list that
  # will be sent; old read logs never make text look visible by themselves.
  state['visible_source_ranges']=[];state['visible_history_ranges']={};state['visible_accepted_submission_ranges']={};state['visible_search_results']={};state['visible_search_verifications']={};state['visible_search_exhaustions']={};state['visible_search_content_fingerprints']={};state['visible_search_page_fingerprints']={}
  pending=[]
  for msg_index,msg in enumerate(state.get('messages',[])):
   role=msg.get('role');content=str(msg.get('content') or '')
   if role=='user':
    start=content.find(RAW_RESTORE_BEGIN);end=content.find(RAW_RESTORE_END,start+len(RAW_RESTORE_BEGIN)) if start>=0 else -1
    if start>=0 and end>start:
     try:rows=json.loads(content[start+len(RAW_RESTORE_BEGIN):end])
     except Exception:rows=[]
     for row in rows if isinstance(rows,list) else []:
      self.mark_exact_source_blocks(state,row.get('document_id'),[{'block_id':row.get('block_id'),'text':row.get('text')}],row.get('restore_id','RAW_RESTORE'))
   if role=='assistant':
    for call in msg.get('tool_calls') or []:
     fn=call.get('function') or {};args=fn.get('arguments') or {}
     if isinstance(args,str):
      try:args=json.loads(args)
      except Exception:args={}
     pending.append((fn.get('name'),args))
   elif role=='tool':
    name=msg.get('tool_name');j=next((i for i,(n,_) in enumerate(pending) if n==name),None);args=pending.pop(j)[1] if j is not None else {}
    try:result=json.loads(content or '{}')
    except Exception:continue
    rid=result.get('history_record_id')
    if name=='read_document':
     doc=(result.get('document') or {}).get('document_id') or args.get('document_id');self.mark_exact_source_blocks(state,doc,result.get('blocks') or [],rid)
    elif name=='search_documents' and not result.get('cached_duplicate') and not result.get('already_visible'):
     rid=result.get('full_excerpts_record_id') or rid
     if result.get('no_more_hits'):self.mark_visible_search_exhaustion(state,args,rid,result)
     else:self.mark_visible_search_result(state,args,rid,result)
    elif name=='read_history' and result.get('text') is not None:
     start_char=int(result.get('start_char',args.get('start_char',0)) or 0);raw=result.get('text') or ''
     self.mark_visible_history(state,args.get('record_id'),start_char,start_char+len(raw))
     if start_char==0 and result.get('next_start_char') is None:self._mark_from_history_payload(state,raw)
    elif name=='read_accepted_submission' and result.get('payload_text'):
     key='|'.join([str(result.get('part_id')),str(result.get('content_sha256')),str(result.get('field_key','all'))])
     span=result.get('returned_range') or [result.get('start_char',0),result.get('start_char',0)+len(result.get('payload_text') or '')]
     if span[1]>span[0]:state['visible_accepted_submission_ranges'].setdefault(key,[]).append({'start':int(span[0]),'end':int(span[1]),'message_index':msg_index,'record_id':result.get('history_record_id')})
  # Support exact search records restored by the old runtime if such a note is
  # still part of the actual request. This parser never consults archive logs.
  marker='Unique search results already returned by the model are restored exactly from its own saved tool outputs below; no new source or conclusion is introduced: '
  decoder=json.JSONDecoder()
  for msg in state.get('messages',[]):
   content=str(msg.get('content') or '');pos=content.find(marker)
   if pos<0:continue
   try:items,_=decoder.raw_decode(content,pos+len(marker))
   except Exception:continue
   for item in items if isinstance(items,list) else []:
    if item.get('exact_original_result') is not None and item.get('record_id'):self.mark_visible_search_result(state,item.get('arguments') or {},item['record_id'],item['exact_original_result'])
  state['visibility_registry_version']=VISIBILITY_REGISTRY_VERSION
 def search_scope_key(self,args):
  return json.dumps({'query':(args or {}).get('query'),'document_id':(args or {}).get('document_id')},ensure_ascii=False,sort_keys=True,separators=(',',':'))
 def mark_visible_search_result(self,state,args,record_id,result=None):
  result=result or {};hits=result.get('hits') or [];record_id=result.get('visibility_record_id') or record_id
  if record_id and (hits or result.get('page_result_count')):
   try:base=int(result.get('page_offset',result.get('runtime_effective_offset',(args or {}).get('offset',0))) or 0)
   except (TypeError,ValueError):base=0
   scope=self.search_scope_key(args);rows=state.setdefault('visible_search_results',{}).setdefault(scope,[])
   row={'start':base,'end':base+int(result.get('page_result_count',len(hits)) or 0),'record_id':record_id,'total_hits':result.get('total_hits')}
   if row not in rows:rows.append(row)
   page_fp=result.get('content_fingerprint') or sha(canon(sorted(self.search_hit_fingerprint(x) for x in hits)))
   state.setdefault('visible_search_page_fingerprints',{})[record_id]=page_fp
   verification_key=self.verification_search_key(args)
   if verification_key:state.setdefault('visible_search_verifications',{})[verification_key]=record_id
  for hit in hits:
   state.setdefault('visible_search_content_fingerprints',{})[self.search_hit_fingerprint(hit)]=record_id
   m=re.fullmatch(r'(.+):B(\d+)',str(hit.get('block_id') or ''))
   if m and hit.get('excerpt_is_partial') is not True:
    docid=m.group(1);bi=int(m.group(2));doc=self.docmap.get(docid,{})
    if 1<=bi<=len(doc.get('blocks',[])) and hit.get('excerpt')==doc['blocks'][bi-1]:self.mark_visible_source(state,docid,bi,bi,record_id)
 def verification_search_key(self,args):
  reason=str((args or {}).get('verification_reason') or '').strip()
  if not reason:return None
  return json.dumps({'search_key':self.search_key(args),'verification_reason':reason},ensure_ascii=False,sort_keys=True,separators=(',',':'))
 def duplicate_notice_key(self,args):
  return self.verification_search_key(args) or self.search_key(args)
 def search_exhaustion_key(self,args):
  args=args or {}
  return json.dumps({'scope':self.search_scope_key(args),'offset':args.get('offset') if args.get('offset') is not None else None,'verification_reason':str(args.get('verification_reason') or '').strip() or None},ensure_ascii=False,sort_keys=True,separators=(',',':'))
 def mark_visible_search_exhaustion(self,state,args,record_id,result=None):
  result=result or {}
  if not record_id or not result.get('no_more_hits'):return
  state.setdefault('visible_search_exhaustions',{})[self.search_exhaustion_key(args)]={'record_id':record_id,'exhausted_at_offset':result.get('exhausted_at_offset'),'total_hits':result.get('total_hits')}
 def visible_search_exhaustion(self,state,args):
  return (state.get('visible_search_exhaustions') or {}).get(self.search_exhaustion_key(args))
 def visible_search_record(self,state,args):
  verification_key=self.verification_search_key(args)
  if verification_key:
   result=(state.get('visible_search_verifications') or {}).get(verification_key)
   return result or ((self.visible_search_exhaustion(state,args) or {}).get('record_id'))
  scope=self.search_scope_key(args)
  try:start=max(0,int((args or {}).get('offset',0) or 0));requested=max(1,int((args or {}).get('limit',20) or 20))
  except (TypeError,ValueError):start=0;requested=20
  end=start+min(requested,ARCHIVED_SEARCH_PAGE_SIZE)
  for row in sorted((state.get('visible_search_results') or {}).get(scope,[]),key=lambda x:x.get('start',0)):
   row_end=int(row.get('end',0));total=row.get('total_hits')
   effective_end=min(end,int(total)) if total is not None else end
   if int(row.get('start',0))<=start and row_end>=effective_end and effective_end>start:return row.get('record_id')
  return ((self.visible_search_exhaustion(state,args) or {}).get('record_id'))
 def search_result_extent(self,folder,args):
  query=(args or {}).get('query');document_id=(args or {}).get('document_id');ranges=[];max_total=0;found=False
  for prior in read_lines(folder/'tool_events.jsonl'):
   prior_args=prior.get('effective_arguments') or prior.get('arguments') or {};prior_result=prior.get('result') or {}
   if prior.get('tool_name')!='search_documents' or prior_args.get('query')!=query or prior_args.get('document_id')!=document_id:continue
   hits=prior_result.get('hits') or []
   if prior_result.get('cached_duplicate') or prior_result.get('already_visible'):continue
   if not hits and 'total_hits' not in prior_result and not prior_result.get('no_more_hits'):continue
   try:
    start=int(prior_result.get('page_offset',prior_result.get('runtime_effective_offset',prior_args.get('offset',0))) or 0)
    total=int(prior_result.get('total_hits',start+len(hits)) or 0)
   except (TypeError,ValueError):continue
   found=True;max_total=max(max_total,total)
   if hits:ranges.append([start,start+len(hits)-1])
  contiguous_end=0
  for start,end in merge_ranges(ranges):
   if start>contiguous_end:break
   contiguous_end=max(contiguous_end,end+1)
  return contiguous_end,max_total,found
 def next_live_search_offset(self,folder,args):
  if str((args or {}).get('verification_reason') or '').strip():
   try:return max(0,int((args or {}).get('offset',0) or 0))
   except (TypeError,ValueError):return 0
  if 'offset' in (args or {}) and (args or {}).get('offset') is not None:
   try:return max(0,int((args or {}).get('offset',0) or 0))
   except (TypeError,ValueError):return 0
  end,total,found=self.search_result_extent(folder,args)
  if not found:return 0
  return None if end>=total else end
 def archived_search_event(self,folder,args):
  if str((args or {}).get('verification_reason') or '').strip():return None
  query=(args or {}).get('query');document_id=(args or {}).get('document_id')
  explicit_offset='offset' in (args or {}) and (args or {}).get('offset') is not None
  try:requested_offset=max(0,int((args or {}).get('offset',0) or 0)) if explicit_offset else 0
  except (TypeError,ValueError):return None
  events=read_lines(folder/'tool_events.jsonl')
  if not explicit_offset:
   # Advance across both preserved original hits and later live pages. Explicit
   # offset remains the way to re-fetch any earlier page after compaction.
   requested_offset,_,_=self.search_result_extent(folder,args)
  candidates=[]
  for sequence,event in enumerate(events):
   if event.get('tool_name')!='search_documents':continue
   saved_args=event.get('effective_arguments') or event.get('arguments') or {};result=event.get('result') or {};hits=result.get('hits') or []
   if saved_args.get('query')!=query or saved_args.get('document_id')!=document_id or not hits:continue
   try:
    base=max(0,int(result.get('page_offset',result.get('runtime_effective_offset',saved_args.get('offset',0))) or 0))
   except (TypeError,ValueError):continue
   if not (base<=requested_offset<base+len(hits)):continue
   # Prefer the widest original result that contains the requested page.
   candidates.append((bool(result.get('archived_recovery_page')),-len(hits),-sequence,event))
  if not candidates:return None
  candidates.sort(key=lambda row:row[:3]);chosen=dict(candidates[0][3]);chosen['_runtime_effective_page_offset']=requested_offset
  return chosen
 def archived_search_page(self,event,args):
  if not event:return None
  saved_args=event.get('effective_arguments') or event.get('arguments') or {};saved_result=event.get('result') or {};saved_hits=saved_result.get('hits') or []
  try:
   base=max(0,int(saved_result.get('page_offset',saved_result.get('runtime_effective_offset',saved_args.get('offset',0))) or 0));offset=max(0,int(event.get('_runtime_effective_page_offset',(args or {}).get('offset',0)) or 0))
   requested=max(1,int((args or {}).get('limit',20) or 20));total=max(0,int(saved_result.get('total_hits',base+len(saved_hits))))
  except (TypeError,ValueError):return None
  if not (base<=offset<base+len(saved_hits)):return None
  start=offset-base;hits=saved_hits[start:start+min(requested,ARCHIVED_SEARCH_PAGE_SIZE)]
  if not hits:return None
  next_offset=offset+len(hits) if offset+len(hits)<total else None
  result={k:v for k,v in saved_result.items() if k not in {'hits','next_offset','archived_recovery_page','recovered_from_record_id','original_result_text_length','new_search_executed','page_offset','page_size','saved_hit_range'}}
  result.update({'query':saved_result.get('query',args.get('query')),'total_hits':total,'hits':hits,'next_offset':next_offset,
   'archived_recovery_page':True,'new_search_executed':False,'page_offset':offset,'page_size':len(hits),
   'saved_hit_range':[base,base+len(saved_hits)],'recovered_from_record_id':event.get('history_record_id'),
   'original_result_text_length':len(json.dumps({k:v for k,v in event.items() if k!='_runtime_effective_page_offset'},ensure_ascii=False)),
   'note':'These exact original search hits were re-fetched from the preserved raw tool record in a small page. If offset was omitted, this continues after the furthest hit already returned for this exact query. An explicit offset can re-fetch any prior page. If saved hits are exhausted, the same query continues live at the next unseen offset.'})
  return result
 def search_with_recovery(self,folder,args,stage,archived_event):
  if archived_event:
   archived=self.archived_search_page(archived_event,args)
   if archived is not None:return archived,None
  next_offset=self.next_live_search_offset(folder,args)
  if next_offset is None:
   end,total,_=self.search_result_extent(folder,args)
   return {'query':args.get('query'),'total_hits':total,'hits':[],'next_offset':None,'new_search_executed':False,'no_more_hits':True,'exhausted_at_offset':end,'note':'The exact query has no further unseen hits in the preserved result set. To re-fetch an earlier page, supply its explicit offset; verification_reason permits a fresh live check.'},None
  effective_args=dict(args)
  try:requested_limit=max(1,int(args.get('limit',20) or 20))
  except (TypeError,ValueError):requested_limit=20
  effective_args['limit']=min(requested_limit,ARCHIVED_SEARCH_PAGE_SIZE)
  if 'offset' not in args or args.get('offset') is None:
   if next_offset>0:
    effective_args['offset']=next_offset
  result=self.call_docs('search_documents',effective_args,stage)
  if isinstance(result,dict):
   result['runtime_effective_offset']=next_offset
   result['runtime_effective_limit']=effective_args.get('limit',args.get('limit',20))
   result['new_search_executed']=True
   if next_offset>0 and ('offset' not in args or args.get('offset') is None):
    result['note']='A live search continued at the next unseen offset after preserved hits were exhausted; the original model query is unchanged. An explicit offset can re-fetch any earlier page.'
  return result,(effective_args if effective_args!=args else None)
 def duplicate_search_escalation_notice(self,repeat_count,record_id):
  return ('Technical retrieval recovery: the same current search result in record '+str(record_id)+' has already been returned '+str(repeat_count)+' times for requests covered by that visible result. These repeats did not run a new search or remove source text. Continue the same frozen task using the result already visible; if a fresh check is needed, make a distinct retrieval request or re-fetch after context compaction removes the result. This message is only about retrieval mechanics and adds no research answer, conclusion, score, or work direction.')
 def duplicate_search_notice(self,args,record_id):
  query=json.dumps((args or {}).get('query'),ensure_ascii=False)
  reason=str((args or {}).get('verification_reason') or '').strip()
  if reason:
   return ('Technical retrieval notice: the exact query and the same verification_reason '+json.dumps(reason,ensure_ascii=False)+' already have a full result visible in record '+str(record_id)+'. This repeated call did not run. Use the visible result. A distinct explicit verification_reason is allowed; after compaction removes the result, re-fetching is allowed.')
  return ('Technical retrieval notice: the exact full search result for query '+query+' is already visible in record '+str(record_id)+'. No new search was run. Use that visible result and continue the requested plan. To verify, provide a specific verification_reason. After compaction removes the result, re-fetching is allowed.')
 def visible_source_gaps(self,state,document_id,start_block,end_block):
  start_block=int(start_block);end_block=int(end_block)
  if end_block<start_block:return [],[]
  overlaps=[]
  rows=sorted([x for x in state.get('visible_source_ranges',[]) if x.get('document_id')==document_id],key=lambda x:x.get('start_block',0))
  for row in rows:
   row_start=int(row['start_block']);row_end=int(row['end_block'])
   # Ignore visible rows wholly outside the requested interval before forming
   # gaps. In particular, a row after end_block must never create an oversized gap.
   if row_end<start_block or row_start>end_block:continue
   left=max(start_block,row_start);right=min(end_block,row_end)
   if left<=right:overlaps.append([left,right])
  overlaps=merge_ranges(overlaps)
  gaps=[];cursor=start_block
  for left,right in overlaps:
   if left>cursor:gaps.append([cursor,left-1])
   cursor=max(cursor,right+1)
   if cursor>end_block:break
  if cursor<=end_block:gaps.append([cursor,end_block])
  return gaps,overlaps
 def visible_source_record(self,state,document_id,start_block,end_block):
  gaps,_=self.visible_source_gaps(state,document_id,start_block,end_block)
  if gaps:return None
  rows=[x for x in state.get('visible_source_ranges',[]) if x.get('document_id')==document_id and int(x.get('start_block',0))<=start_block and int(x.get('end_block',0))>=end_block]
  return rows[-1].get('record_id') if rows else None
 def validate_document_read_extent(self,requested_range,result):
  blocks=result.get('blocks') or [];returned=result.get('returned_block_range')
  if not blocks:return True
  if not isinstance(returned,(list,tuple)) or len(returned)!=2:
   raise RuntimeError(f'read_document returned {len(blocks)} blocks without a valid returned_block_range; requested={requested_range}')
  try:start,end=map(int,returned);requested_start,requested_end=map(int,requested_range)
  except (TypeError,ValueError):raise RuntimeError(f'read_document returned an invalid block range {returned!r}; requested={requested_range}')
  if end<start or start<requested_start or end>requested_end:
   raise RuntimeError(f'read_document returned range [{start},{end}] outside requested range [{requested_start},{requested_end}]')
  observed=[]
  for block in blocks:
   match=re.search(r':B(\d+)$',str(block.get('block_id') or ''))
   if not match:raise RuntimeError(f'read_document returned a block without a parseable block_id: {block.get("block_id")!r}')
   block_number=int(match.group(1));observed.append(block_number)
   if block_number<requested_start or block_number>requested_end:
    raise RuntimeError(f'read_document returned block {block_number} outside requested range [{requested_start},{requested_end}]')
  if observed and (min(observed)<start or max(observed)>end):
   raise RuntimeError(f'read_document block IDs {observed} do not fit returned range [{start},{end}]')
  return True
 def visible_history_record(self,state,record_id,start_char,end_char):
  cursor=start_char
  for left,right in sorted(state.get('visible_history_ranges',{}).get(record_id,[])):
   if right<=cursor:continue
   if left>cursor:return False
   cursor=max(cursor,right)
   if cursor>=end_char:return True
  return cursor>=end_char
 def visible_history_gaps(self,state,record_id,start_char,end_char):
  cursor=start_char;gaps=[]
  for left,right in sorted(state.get('visible_history_ranges',{}).get(record_id,[])):
   left=max(start_char,int(left));right=min(end_char,int(right))
   if right<=cursor:continue
   if left>cursor:gaps.append((cursor,left))
   cursor=max(cursor,right)
   if cursor>=end_char:break
  if cursor<end_char:gaps.append((cursor,end_char))
  return gaps
 def histories(self,idx):
  out=[]
  # Keep raw logs untouched. The model-accessible history view excludes only
  # history-fetch plumbing calls/results, which otherwise recursively reproduce
  # their own retrieval transcript after compaction.
  history_plumbing={'list_history','read_history','search_history'}
  for stage_i,st in enumerate(self.stages):
   if stage_i>idx: break
   folder=self.out/'stages'/st['stage_id']
   if not folder.exists(): continue
   final_path=folder/'final.json'
   if stage_i<idx and not final_path.exists(): continue
   if (folder/'input.json').exists():
    inp=load(folder/'input.json');out.append({'record_id':f'PROMPT:{st["stage_id"]}','stage_id':st['stage_id'],'kind':'round_prompt','text':json.dumps({'system_prompt':inp['system_prompt'],'user_prompt':inp['user_prompt']},ensure_ascii=False)})
   for j,row in enumerate(read_lines(folder/'model_messages.jsonl')):
    raw_msg=row.get('message',row)
    # Runtime technical notices store message as plain text; keep the entire row as raw history rather than treating text as a message object.
    msg=raw_msg if isinstance(raw_msg,dict) else row
    calls=msg.get('tool_calls') or []
    names=[(c.get('function') or {}).get('name') for c in calls if isinstance(c,dict)]
    if calls and names and not str(msg.get('content') or '').strip() and all(n in history_plumbing for n in names):continue
    out.append({'record_id':f'MODEL:{st["stage_id"]}:{j+1:04d}','stage_id':st['stage_id'],'kind':'model_message','text':json.dumps(msg,ensure_ascii=False)})
   for j,row in enumerate(read_lines(folder/'tool_events.jsonl')):
    if row.get('tool_name') in history_plumbing:continue
    out.append({'record_id':f'TOOL:{st["stage_id"]}:{j+1:04d}','stage_id':st['stage_id'],'kind':'tool_result','text':json.dumps(row,ensure_ascii=False)})
   for j,row in enumerate(read_lines(folder/'recovery_events.jsonl')): out.append({'record_id':f'RECOVERY:{st["stage_id"]}:{j+1:04d}','stage_id':st['stage_id'],'kind':'technical_recovery','text':json.dumps(row,ensure_ascii=False)})
   if final_path.exists(): out.append({'record_id':f'FINAL:{st["stage_id"]}','stage_id':st['stage_id'],'kind':'assembled_stage','text':final_path.read_text(encoding='utf-8')})
  return out
 def call_history(self,name,a,idx,state=None):
  hist=self.histories(idx); off=max(0,int(a.get('offset',0))); lim=max(1,int(a.get('limit',20)))
  if name=='list_history': return {'total_records':len(hist),'records':[{'record_id':x['record_id'],'stage_id':x['stage_id'],'kind':x['kind'],'text_length':len(x['text'])} for x in hist[off:off+lim]],'next_offset':off+lim if off+lim<len(hist) else None}
  if name=='search_history':
   qs=set(words(a.get('query',''))); hits=[]
   for x in hist:
    low=x['text'].lower(); score=sum(q in low for q in qs)
    if score:
     pos=min((low.find(q) for q in qs if q in low),default=0); left=max(0,pos-120); right=min(len(x['text']),left+1000)
     hits.append({'record_id':x['record_id'],'stage_id':x['stage_id'],'kind':x['kind'],'matched_terms':score,'text_length':len(x['text']),'excerpt_start_char':left,'excerpt_end_char':right,'excerpt':x['text'][left:right],'excerpt_is_partial':left>0 or right<len(x['text'])})
   hits.sort(key=lambda x:(-x['matched_terms'],x['stage_id'],x['record_id']))
   return {'query':a.get('query'),'total_hits':len(hits),'hits':hits[off:off+lim],'next_offset':off+lim if off+lim<len(hits) else None}
  x=next((x for x in hist if x['record_id']==a.get('record_id')),None)
  if not x:return {'error':'History record unavailable at this cutoff.'}
  start=max(0,int(a.get('start_char',0))); count=max(1,int(a.get('char_count',5000))); end=min(len(x['text']),start+count)
  if name=='read_history' and state is not None and end>start and not str(a.get('verification_reason','')).strip():
   gaps=self.visible_history_gaps(state,x['record_id'],start,end)
   if not gaps:
    return {'record_id':x['record_id'],'stage_id':x['stage_id'],'kind':x['kind'],'text_length':len(x['text']),'requested_range':[start,end],'already_visible':True,'raw_record_preserved':True,'note':'This exact character range is still present in the current model context. Reuse it, or provide verification_reason to retrieve the same range again.'}
   if len(gaps)!=1 or gaps[0]!=(start,end):
    visible=[]
    for left,right in sorted(state.get('visible_history_ranges',{}).get(x['record_id'],[])):
     a0=max(start,int(left));b0=min(end,int(right))
     if b0>a0:visible.append([a0,b0])
    gs,ge=gaps[0]
    return {'record_id':x['record_id'],'stage_id':x['stage_id'],'kind':x['kind'],'text_length':len(x['text']),'requested_range':[start,end],'start_char':gs,'text':x['text'][gs:ge],'returned_range':[gs,ge],'already_visible_ranges':visible,'remaining_unseen_ranges':[[a0,b0] for a0,b0 in gaps[1:]],'next_start_char':end if end<len(x['text']) else None,'overlap_deduplicated':True,'note':'Only the first contiguous character span not already visible is returned. Text in already_visible_ranges was omitted; use that exact text from the current context. Retrieve remaining_unseen_ranges only if needed. Re-reading is allowed after compaction or with verification_reason.'}
  return {'record_id':x['record_id'],'stage_id':x['stage_id'],'kind':x['kind'],'text_length':len(x['text']),'start_char':start,'text':x['text'][start:end],'next_start_char':end if end<len(x['text']) else None}
 def read_accepted_submission(self,state,a):
  kind=str(a.get('kind') or '');part_id=str(a.get('part_id') or '');field=a.get('field');ix=a.get('item_index')
  if kind=='plan_operations':
   operation_id=str(a.get('operation_id') or '').strip()
   if not operation_id:return {'error':'For kind=plan_operations, operation_id is required.'}
   all_rows=[]
   for row in state.get('pending_plan_operations') or []:
    if row.get('operation_id')==operation_id:all_rows.append(row)
   for history in state.get('plan_operation_history') or []:
    for row in history.get('operations') or []:
     if row.get('operation_id')==operation_id:all_rows.append(row)
   # Identical copies can occur when a confirmed operation is present in both
   # the active checkpoint and the immutable stage history. Collapse only exact
   # copies; distinct revisions remain explicit and are never silently merged.
   unique={}
   for row in all_rows:
    key=(int(row.get('revision',1) or 1),row.get('payload_sha256'),row.get('status'),canon(row.get('operation')))
    unique[key]=row
   all_rows=list(unique.values())
   if not all_rows:return {'error':f'Plan operation {operation_id!r} is not in the saved stage operation history.'}
   requested_revision=a.get('operation_revision')
   if requested_revision is not None:
    requested_revision=int(requested_revision)
    matches=[x for x in all_rows if int(x.get('revision',1) or 1)==requested_revision]
    if not matches:return {'error':f'Operation revision {requested_revision} is unavailable for {operation_id}; available revisions are {sorted({int(x.get("revision",1) or 1) for x in all_rows})}.'}
   else:
    current=[x for x in all_rows if x.get('status') in {'current','consumed_by_preview'}]
    if len(current)==1:matches=current
    elif len(all_rows)==1:matches=all_rows
    else:return {'operation_id':operation_id,'available_revisions':sorted({int(x.get('revision',1) or 1) for x in all_rows}),'error':'Several saved revisions exist and there is no unique current revision. Specify operation_revision; no version was selected automatically.'}
   if len(matches)!=1:
    return {'operation_id':operation_id,'operation_revision':requested_revision,'available_statuses':sorted({str(x.get('status')) for x in matches}),'error':'More than one saved record matches this operation revision; the source log is ambiguous and no record was selected.'}
   part=matches[0];operation=part.get('operation') or {};item=operation.get('item') if isinstance(operation.get('item'),dict) else {}
   meta={'kind':kind,'part_id':operation_id,'operation_id':operation_id,'operation_revision':int(part.get('revision',1) or 1),'stage_id':part.get('stage_id'),'target_work_id':part.get('target_work_id'),'status':part.get('status'),'origin':part.get('origin'),'supersedes_operation_id':part.get('supersedes_operation_id'),'supersedes_revision':part.get('supersedes_revision'),'payload_sha256':part.get('payload_sha256'),'recorded_utc':part.get('recorded_utc')}
   if field:
    meta_fields=set(meta)
    if field in meta_fields:selected={field:meta.get(field)}
    elif field in {'operation','item'}:selected={field:operation if field=='operation' else item}
    elif field.startswith('operation.'):
     name=field.split('.',1)[1]
     if name not in operation:return {'error':f'Field {field!r} is not present in saved operation {operation_id} revision {meta["operation_revision"]}.'}
     selected={field:operation.get(name)}
    elif field.startswith('item.'):
     name=field.split('.',1)[1]
     if name not in item:return {'error':f'Field {field!r} is not present in saved item {operation_id} revision {meta["operation_revision"]}.'}
     selected={field:item.get(name)}
    elif field in operation:selected={field:operation.get(field)}
    elif field in item:selected={field:item.get(field)}
    else:return {'error':f'Field {field!r} is not present in saved operation {operation_id} revision {meta["operation_revision"]}.'}
    payload={**meta,'field':field,**selected};field_key=f'{field}:{ix if ix is not None else "all"}'
   else:
    payload={**meta,'operation':operation};field_key='all'
  else:
   part=next((x for x in (state.get('submissions') or {}).get(kind,[]) if x.get('part_id')==part_id),None)
   if not part:return {'error':'Accepted submission part not found; use list_plan_candidates to locate a candidate and exact part_id.'}
   rows=part.get('items') or part.get('chunks') or []
   meta={'kind':kind,'part_id':part_id,'revision':part.get('revision',1),'supersedes_part_ids':Ledger(self.out/'active_state.json',state)._supersedes(part),'payload_sha256':part.get('payload_sha256')}
   if field:
    meta_fields={'kind','part_id','revision','supersedes_part_ids','payload_sha256'}
    if field in meta_fields:selected={field:meta.get(field)}
    else:
     if not rows or field not in rows[0]:return {'error':f'Field {field!r} is not present in saved {kind} rows.'}
     if ix is not None:
      ix=int(ix)
      if ix<0 or ix>=len(rows):return {'error':f'item_index {ix} is outside the saved row range.'}
      selected={'item_index':ix,field:rows[ix].get(field)}
     else:selected={'values':[{'item_index':j,field:r.get(field)} for j,r in enumerate(rows)]}
    payload={**meta,'field':field,**selected};field_key=f'{field}:{ix if ix is not None else "all"}'
   else:
    payload={**meta,'items':[] if kind=='work_field_chunks' else rows,'chunks':rows if kind=='work_field_chunks' else []};field_key='all'
  raw=json.dumps(payload,ensure_ascii=False,sort_keys=True,indent=2);content_hash=sha(raw.encode('utf-8'))
  start=max(0,int(a.get('start_char',0) or 0));count=max(1,int(a.get('char_count',8000) or 8000));requested_end=min(len(raw),start+count)
  if start>=len(raw):return {**meta,'field_key':field_key,'content_sha256':content_hash,'serialized_length':len(raw),'requested_range':[start,start],'returned_range':None,'payload_text':'','next_start_char':None,'end_of_content':True,'no_more_content':True,'already_visible':False}
  visibility_id=meta.get('part_id') or part_id
  key='|'.join([visibility_id,content_hash,field_key]);visible=list(state.get('visible_accepted_submission_ranges',{}).get(key,[]));gaps=[];cursor=start
  for v in sorted(visible,key=lambda z:z['start']):
   left=max(start,int(v['start']));right=min(requested_end,int(v['end']))
   if right<=cursor:continue
   if left>cursor:gaps.append([cursor,left])
   cursor=max(cursor,right)
  if cursor<requested_end:gaps.append([cursor,requested_end])
  verify=bool(str(a.get('verification_reason') or '').strip())
  if not verify and not gaps:
   positions=[{'message_index':v['message_index'],'record_id':v.get('record_id'),'visible_range':[max(start,v['start']),min(requested_end,v['end'])]} for v in visible if max(start,v['start'])<min(requested_end,v['end'])]
   return {**meta,'field_key':field_key,'content_sha256':content_hash,'serialized_length':len(raw),'requested_range':[start,requested_end],'returned_range':[start,requested_end],'payload_text':None,'already_visible':True,'visible_positions':positions,'next_start_char':requested_end if requested_end<len(raw) else None,'end_of_content':requested_end>=len(raw),'no_more_content':requested_end>=len(raw),'note':'Exact content hash and character range remain in current messages; reuse them at visible_positions. The body was not repeated. verification_reason permits re-reading.'}
  returned=[start,requested_end] if verify else gaps[0];left,right=returned
  next_start=(gaps[1][0] if not verify and len(gaps)>1 else (right if right<len(raw) else None))
  return {**meta,'field_key':field_key,'content_sha256':content_hash,'serialized_length':len(raw),'requested_range':[start,requested_end],'returned_range':returned,'payload_text':raw[left:right],'start_char':left,'next_start_char':next_start,'end_of_content':right>=len(raw),'no_more_content':right>=len(raw),'already_visible':False,'already_visible_ranges':[[max(start,v['start']),min(requested_end,v['end'])] for v in visible if max(start,v['start'])<min(requested_end,v['end'])],'remaining_unseen_ranges':gaps[1:] if not verify else [],'position':{'message_index':len(state.get('messages',[])),'tool_name':'read_accepted_submission','returned_range':returned},'exact_saved_content':True,'verification_reason':a.get('verification_reason') if verify else None}
 def list_saved_searches(self,folder,a):
  grouped={}
  for seq,event in enumerate(read_lines(folder/'tool_events.jsonl')):
   if event.get('tool_name')!='search_documents':continue
   args=event.get('effective_arguments') or event.get('arguments') or {};result=event.get('result') or {}
   query=args.get('query');docid=args.get('document_id')
   if not query and not result.get('no_more_hits'):continue
   key=json.dumps({'query':query,'document_id':docid},ensure_ascii=False,sort_keys=True,separators=(',',':'))
   row=grouped.setdefault(key,{'first_sequence':seq,'query':query,'document_id':docid,'total_hits':0,'pages':[],'no_more_hits':False})
   row['total_hits']=max(int(row.get('total_hits',0)),int(result.get('total_hits',0) or 0))
   if result.get('hits'):
    start=int(result.get('page_offset',result.get('runtime_effective_offset',args.get('offset',0))) or 0)
    page={'offset':start,'count':len(result['hits']),'record_id':event.get('history_record_id')}
    if page not in row['pages']:row['pages'].append(page)
   if result.get('no_more_hits'):row['no_more_hits']=True;row['last_exhausted_offset']=result.get('exhausted_at_offset')
  rows=sorted(grouped.values(),key=lambda x:x['first_sequence']);off=max(0,int(a.get('offset',0) or 0));lim=max(1,min(50,int(a.get('limit',20) or 20)));page=rows[off:off+lim]
  for row in page:
   row['pages']=sorted(row['pages'],key=lambda x:(x['offset'],x.get('record_id') or ''));cursor=0
   for saved in row['pages']:
    if saved['offset']>cursor:break
    cursor=max(cursor,saved['offset']+saved['count'])
   row['next_unseen_offset']=None if row['no_more_hits'] or row['total_hits']<=0 or cursor>=row['total_hits'] else cursor
  return {'total_saved_searches':len(rows),'searches':page,'next_offset':off+lim if off+lim<len(rows) else None,'no_more_results':off>=len(rows)}
 def exact_retrieval_fingerprint(self,name,result,args):
  if not isinstance(result,dict) or result.get('error'):return None
  if name=='read_accepted_submission':
   span=result.get('returned_range') or result.get('requested_range')
   return sha(canon({'tool':name,'part_id':result.get('part_id') or args.get('part_id'),'content_sha256':result.get('content_sha256'),'field_key':result.get('field_key'),'range':span}))
  if name=='read_history':
   span=result.get('returned_range') or result.get('requested_range') or [result.get('start_char',args.get('start_char',0)),result.get('next_start_char')]
   return sha(canon({'tool':name,'record_id':result.get('record_id') or args.get('record_id'),'range':span}))
  if name=='read_document':
   blocks=result.get('blocks') or [];refs=[{'block_id':x.get('block_id'),'text_sha256':sha((x.get('text') or '').encode('utf-8'))} for x in blocks]
   return sha(canon({'tool':name,'document_id':(result.get('document') or {}).get('document_id') or args.get('document_id'),'range':result.get('returned_block_range') or result.get('requested_block_range'),'same_source_record':result.get('same_source_record')}))
  if name=='search_history':return sha(canon({'tool':name,'query':args.get('query'),'offset':args.get('offset',0),'hits':result.get('hits',[]),'no_more_results':result.get('no_more_results')}))
  if name=='list_plan_candidates':return sha(canon({'tool':name,'offset':result.get('offset'),'groups':result.get('groups',[])}))
  if name=='preview_current_plan':return sha(canon({'tool':name,'preview_result':result}))
  return None
 def exact_result_visible_position(self,state,fingerprint):
  for i,msg in enumerate(state.get('messages',[])):
   if msg.get('role')!='tool':continue
   try:r=json.loads(msg.get('content') or '{}')
   except Exception:continue
   if r.get('exact_content_fingerprint')==fingerprint:return {'message_index':i,'history_record_id':r.get('history_record_id')}
  return None
 def call_docs(self,name,a,stage):
  ds=self.avail(stage);by={d['document_id']:d for d in ds};off=max(0,int(a.get('offset',0) or 0));lim=max(1,int(a.get('limit',20) or 20))
  if name=='list_documents':
   page=ds[off:off+lim];next_offset=off+len(page) if off+len(page)<len(ds) else None
   return {'cutoff':stage['as_of'],'total_documents':len(ds),'offset':off,'documents':[self.metadata(d) for d in page],'next_offset':next_offset,'no_more_results':not page}
  if name=='read_document':
   d=by.get(a.get('document_id'))
   if not d:return {'error':'Document unavailable at this cutoff or unknown identifier.'}
   start=max(1,int(a.get('start_block',1) or 1));count=max(1,int(a.get('block_count',4) or 4));end=min(len(d['blocks']),start-1+count)
   blocks=[{'block_id':f'{d["document_id"]}:B{i+1}','text':d['blocks'][i]} for i in range(start-1,end)]
   return {'document':self.metadata(d),'requested_start_block':start,'blocks':blocks,'returned_block_range':[start,end] if blocks else None,'total_blocks':len(d['blocks']),'next_block':end+1 if end<len(d['blocks']) else None,'no_more_blocks':not blocks or end>=len(d['blocks'])}
  qs=words(a.get('query',''));scoped=ds
  if a.get('document_id'):
   if a['document_id'] not in by:return {'error':'Document unavailable at this cutoff or unknown identifier.'}
   scoped=[by[a['document_id']]]
  entries=[]
  for d in scoped:
   for i,block in enumerate(d['blocks']):entries.append((d,i,block,collections.Counter(words(d['title']+' '+block))))
  n=len(entries);avg=sum(sum(c.values()) for _,_,_,c in entries)/max(n,1);df={q:sum(q in c for _,_,_,c in entries) for q in set(qs)};hits=[]
  for d,i,block,counter in entries:
   length=sum(counter.values());score=0.0
   for q in set(qs):
    freq=counter[q]
    if freq:score+=math.log(1+(n-df[q]+.5)/(df[q]+.5))*(freq*2.2)/(freq+1.2*(.25+.75*length/max(avg,1)))
   if score:
    positions=[m.start() for q in set(qs) for m in list(re.finditer(re.escape(q),block,re.I))[:1]];pos=min(positions or [0]);left=max(0,pos-140);right=min(len(block),left+900)
    hits.append({'document_id':d['document_id'],'title':d['title'],'public_date':d['public_date'],'block_id':f'{d["document_id"]}:B{i+1}','score':round(score,5),'excerpt':block[left:right],'excerpt_is_partial':left>0 or right<len(block)})
  hits.sort(key=lambda x:(-x['score'],x['document_id'],x['block_id']))
  page=hits[off:off+lim];next_offset=off+len(page) if off+len(page)<len(hits) else None
  return {'query':a.get('query'),'document_id':a.get('document_id'),'total_hits':len(hits),'page_offset':off,'hits':page,'next_offset':next_offset,'is_last_page':next_offset is None,'no_more_hits':not page,'search_semantics':'case-insensitive ASCII letters/digits/$ tokenization; punctuation and quotes ignored; BM25-like ranking over title plus block text; any matching term; not phrase matching','stable_order':'score descending, document_id ascending, block_id ascending'}
 def system_prompt(self):
  fixed=self.template.split('【R01用户输入模板】',1)[0]; tail=self.template[self.template.index('【JSON输出结构'):]
  return fixed+'\n\n'+tail+'\n\n'+PLAN_INTERFACE_GUIDANCE+'\n\n'+SEARCH_DUPLICATE_GUIDANCE+'\n\n'+HISTORY_RETRIEVAL_GUIDANCE
 def make_prompt(self,idx,stage,prior):
  prev=self.stages[idx-1]['as_of'] if idx else None
  avail=self.avail(stage);new=[d for d in avail if (prev is None and d['public_date']<=stage['as_of']) or (prev is not None and prev<d['public_date']<=stage['as_of'])]
  deliveries=[x for x in self.deliveries if x['delivery_stage']==stage['stage_id']];ids={x['record_id'] for x in deliveries};records=[x for x in self.feedback if x['record_id'] in ids]
  if idx==0:
   anchor={'background':self.role.get('task_background'),'known_at_start':self.role.get('known_at_start'),'not_known_at_start':self.role.get('not_known_at_start'),'authorized_scope':self.role.get('authorized_scope')}
   up=(f'交易标识：{NEUTRAL_ID}\n当前运行器阶段ID：{stage["stage_id"]}。此ID仅用于实验日志，工具不需要提交该字段。\n当前历史截止日期：{stage["as_of"]}（仅按当日结束时已公开信息；同日无时间材料按当日结束后可得）\n'
    f'服务对象与职责：{json.dumps({"service_subject":self.role["service_subject"],"disclaimer":self.role["role_disclaimer"]},ensure_ascii=False)}\n'
    f'有出处的真实任务起点：{json.dumps(anchor,ensure_ascii=False)}\n'
    f'当前资料目录入口：截至本阶段公开资料{len(avail)}份。使用list_documents、search_documents和read_document自主查阅。\n'
    '请自主查阅资料，生成当前完整工作计划。首轮previous_work_ids为空，不需要虚构上一轮。')
  else:
   previous=json.dumps(prior.get('current_worklist',[]),ensure_ascii=False,indent=2)
   catalog=json.dumps([self.metadata(d) for d in new],ensure_ascii=False,indent=2)
   up=(f'交易标识：{NEUTRAL_ID}\n当前运行器阶段ID：{stage["stage_id"]}。此ID仅用于实验日志，工具不需要提交该字段。\n当前历史截止日期：{stage["as_of"]}（仅按当日结束时已公开信息；同日无时间材料按当日结束后可得）\n'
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
 def accepted_submission_recovery_index(self,state,folder):
  accepted_tools={'submit_work_items','submit_work_item_field_chunks','submit_retired_work','submit_change_summary'}
  event_by_key={}
  for event in read_lines(folder/'tool_events.jsonl'):
   if event.get('tool_name') not in accepted_tools or not (event.get('result') or {}).get('accepted'):continue
   args=event.get('arguments') or {};key=args.get('idempotency_key')
   if not key:continue
   prior=event_by_key.get(key)
   if prior is None or ((prior.get('result') or {}).get('idempotent_replay') and not (event.get('result') or {}).get('idempotent_replay')):event_by_key[key]=event
  index=[]
  for kind,parts in sorted((state.get('submissions') or {}).items()):
   for part in parts:
    event=event_by_key.get(part.get('idempotency_key')) or {};payload=part.get('items') if part.get('items') is not None else part.get('chunks') or []
    index.append({'kind':kind,'part_id':part.get('part_id'),'revision':part.get('revision'),'supersedes_part_id':part.get('supersedes_part_id'),'item_count':len(payload),'payload_sha256':part.get('payload_sha256'),'idempotency_key':part.get('idempotency_key'),'record_id':event.get('history_record_id')})
  return index
 def _event_epoch(self,value):
  try:
   dt=datetime.fromisoformat(str(value).replace('Z','+00:00'))
   if dt.tzinfo is None:dt=dt.replace(tzinfo=timezone.utc)
   return dt.timestamp()
  except Exception:return 0.0
 def seed_visible_duplicate_counts_from_history(self,state,folder):
  # Migrate duplicate-visible result counts from saved events after the last real progress.
  monitor=state.setdefault('progress_monitor',{})
  rows=monitor.setdefault('visible_result_fingerprints',{})
  if rows:return {'fingerprint_count':0,'event_count':0,'already_seeded':True}
  cutoff=float(monitor.get('last_progress_epoch') or 0)
  page_fps=state.get('visible_search_page_fingerprints',{})
  counts=collections.Counter();record_ids=collections.defaultdict(list)
  for event in read_lines(Path(folder)/'tool_events.jsonl'):
   if event.get('tool_name')!='search_documents':continue
   result=event.get('result') or {}
   if not (event.get('same_visible_result') or result.get('already_visible')):continue
   if self._event_epoch(event.get('recorded_utc'))<=cutoff:continue
   base=event.get('same_result_as') or result.get('same_result_as')
   if not base:continue
   fp=str(page_fps.get(base) or base)
   counts[fp]+=1;record_ids[fp].append(event.get('history_record_id'))
  for fp,count in counts.items():
   rows[fp]={'calls':count,'recovery_used':False,'seeded_from_tool_history':True,'source_record_ids':record_ids[fp]}
  return {'fingerprint_count':len(counts),'event_count':sum(counts.values()),'counts':dict(counts)}

 def seed_progress_guard(self,state,folder):
  existing=state.get('progress_monitor') or {}
  if existing.get('version')=='progress_guard_v1' and existing.get('runtime_version')==RUNTIME_VERSION:return ProgressGuard(state)
  if existing.get('version')=='progress_guard_v1':
   transition=classify_runtime_transition(state,self.runtime,self.pkgm['data_package_id'],self.protocol_hash)
   migrated=migrate_progress_monitor(existing,RUNTIME_VERSION,transition)
   if migrated is None:raise RuntimeError('Progress counters cannot be migrated across a model-visible runtime change; pause for review')
   state['progress_monitor']=migrated
   duplicate_seed=self.seed_visible_duplicate_counts_from_history(state,folder)
   event={'runtime_version':RUNTIME_VERSION,'stage_id':state.get('stage_id'),'recorded_utc':self.now(),'action':'migrate_progress_monitor_without_reset','from_runtime_version':existing.get('runtime_version'),'to_runtime_version':RUNTIME_VERSION,'transition':transition,'last_progress_epoch_preserved':migrated.get('last_progress_epoch'),'repeat_counters_preserved':True,'visible_duplicate_history_seed':duplicate_seed}
   state.setdefault('runtime_progress_migrations',[]).append(event);save(self.out/'active_state.json',state);append(folder/'runtime_progress_migrations.jsonl',event)
   return ProgressGuard(state)
  seen=set();last_epoch=self._event_epoch(state.get('created_utc')) or time.time();last_kind='initialized_from_checkpoint';valid=0
  events=read_lines(folder/'tool_events.jsonl')
  for event in events:
   name=event.get('tool_name','');result=event.get('result') or {};stamp=self._event_epoch(event.get('recorded_utc'))
   if name=='read_document':
    doc=(result.get('document') or {}).get('document_id') or (event.get('effective_arguments') or event.get('arguments') or {}).get('document_id')
    blocks=result.get('blocks') or []
    if self.source_blocks_are_exact(doc,blocks):
     new=[x['block_id'] for x in blocks if x.get('block_id') and x['block_id'] not in seen]
     if new:seen.update(new);last_epoch=max(last_epoch,stamp);last_kind='new_source_blocks'
    if name=='search_documents' and not result.get('already_visible') and not result.get('cached_duplicate'):
     hits=result.get('hits') or [];new=[x.get('block_id') for x in hits if x.get('block_id') and x.get('block_id') not in seen]
     if new:seen.update(new);last_epoch=max(last_epoch,stamp);last_kind='new_search_source_blocks'
   if name in {'submit_work_items','submit_work_item_field_chunks','submit_retired_work','submit_change_summary'} and result.get('accepted') and not result.get('idempotent_replay'):
    valid+=1;last_epoch=max(last_epoch,stamp);last_kind='valid_submission'
  compactions=read_lines(self.out/'context_compactions.jsonl')
  # v30 thresholds begin at runtime activation. Older loops remain visible in
  # the audit count, but were run before these stop rules existed.
  guard_compactions=[e for e in compactions if e.get('runtime_version')==RUNTIME_VERSION]
  no_progress_compactions=sum(1 for e in guard_compactions if self._event_epoch(e.get('recorded_utc'))>last_epoch)
  guard_started=time.time()
  state['progress_monitor']={'version':'progress_guard_v1','runtime_version':RUNTIME_VERSION,'last_progress_epoch':last_epoch,'guard_started_epoch':guard_started,'guard_started_utc':self.now(),'progress_since_compaction':False,'compactions_without_progress':no_progress_compactions,'seen_source_block_ids':sorted(seen),'distinct_source_blocks_total':len(seen),'valid_submission_count':valid,'consecutive_submission_error_code':None,'consecutive_submission_error_count':0,'visible_result_fingerprint':None,'visible_result_repeat_count':0,'visible_result_recovery_used':False,'last_progress_kind':last_kind,'seeded_from_tool_events':len(events),'seeded_from_context_compactions':len(compactions),'seeded_from_current_runtime_compactions':len(guard_compactions),'legacy_compactions_excluded_from_current_thresholds':len(compactions)-len(guard_compactions)}
  return ProgressGuard(state)
 def evidence_availability_snapshot(self,state,folder,stage,request_id):
  """Persist a static raw-source inventory and a compact per-request visibility snapshot."""
  self.rebuild_visible_registry(state)
  visible={}
  for row in state.get('visible_source_ranges',[]):
   for bi in range(int(row['start_block']),int(row['end_block'])+1):
    ref=f"{row['document_id']}:B{bi}"
    visible.setdefault(ref,[]).append(row.get('record_id'))
  folder_out=self.out/'evidence_availability_v31_0';folder_out.mkdir(exist_ok=True)
  inventory_rel=f'evidence_availability_v31_0/{stage["stage_id"]}_source_inventory.json.gz'
  inventory_path=self.out/inventory_rel
  inventory=getattr(self,'_source_state_inventory',{}).get(stage['stage_id'])
  if inventory is None and inventory_path.exists():
   inventory=json.loads(gzip.decompress(inventory_path.read_bytes()).decode('utf-8'))
  if inventory is None:
   source_rows=[]
   for doc in self.avail(stage):
    for bi,raw in enumerate(doc.get('blocks',[]),1):
     source_rows.append({'document_id':doc['document_id'],'block_id':f"{doc['document_id']}:B{bi}",'public_date':doc.get('public_date'),
      'archived':True,'archive_path':'generation/corpus.json','raw_text_sha256':sha(raw.encode('utf-8')),
      'retrievable':True,'retrieval_tool':'read_document','start_block':bi,'block_count':1})
   inventory={'runtime_version':RUNTIME_VERSION,'data_package_id':self.pkgm.get('data_package_id'),'stage_id':stage['stage_id'],'as_of':stage['as_of'],'source_blocks':source_rows}
   inventory_path.write_bytes(gzip.compress(canon(inventory),mtime=0))
   self._source_state_inventory=getattr(self,'_source_state_inventory',{});self._source_state_inventory[stage['stage_id']]=inventory
  elif inventory.get('data_package_id')!=self.pkgm.get('data_package_id') or inventory.get('as_of')!=stage['as_of']:
   raise RuntimeError('saved source availability inventory does not match the frozen package or stage cutoff')
  else:
   self._source_state_inventory=getattr(self,'_source_state_inventory',{});self._source_state_inventory[stage['stage_id']]=inventory
  all_ids={row['block_id'] for row in inventory['source_blocks']};visible_ids=sorted(x for x in visible if x in all_ids)
  rel=f'evidence_availability_v31_0/{request_id}_visibility.json.gz'
  snapshot={'runtime_version':RUNTIME_VERSION,'stage_id':stage['stage_id'],'request_id':request_id,'snapshot_utc':self.now(),
   'source_inventory_file':inventory_rel,'visibility_basis':'exact current state.messages sent in this request; full raw block text must match the frozen corpus',
   'archived_basis':'source inventory records exact blocks present in the frozen generation package; prior read events are separately retained by tool record ID',
   'source_states':'For every source_blocks row in source_inventory_file, archived=true and retrievable=true; current_message_visible=true only for IDs in currently_visible_source_blocks.',
   'currently_visible_source_blocks':[{'block_id':ref,'message_or_restore_record_ids':sorted({x for x in visible.get(ref,[]) if x})} for ref in visible_ids],
   'retained_read_history_file':str((folder/'tool_events.jsonl').relative_to(self.out)).replace('\\','/'),
   'counts':{'all_cutoff_source_blocks_retrievable':len(all_ids),'archived_source_blocks':len(all_ids),'currently_visible_exact_source_blocks':len(visible_ids)}}
  packed=canon(snapshot);(self.out/rel).write_bytes(gzip.compress(packed,mtime=0))
  return {'request_id':request_id,'path':rel,'inventory_path':inventory_rel,'sha256':sha(packed),'counts':snapshot['counts']}
 def unresolved_stage_requests(self,stage_id):
  requests=[x for x in read_lines(self.out/'request_index.jsonl') if x.get('stage_id')==stage_id]
  responses=[x for x in read_lines(self.out/'response_index.jsonl') if x.get('stage_id')==stage_id]
  request_ids={x.get('request_id') for x in requests};response_ids={x.get('request_id') for x in responses}
  suffixes=[int(x.rsplit('_',1)[1]) for x in request_ids if x and x.rsplit('_',1)[-1].isdigit()]
  return sorted(x for x in request_ids-response_ids if x),max(suffixes or [0])
 def submission_conflict_notice(self,state):
  groups=PlanLedger(state,self.out/'active_state.json').groups(state.get('prior_current_worklist_snapshot'))
  conflicts=[{'work_id':wid,'candidate_ids':[x['candidate_id'] for x in rows],'candidate_count':len(rows)} for wid,rows in groups.items() if len(rows)>1]
  if not conflicts:return None
  return '[Technical recovery: saved-plan versions need your decision]'+chr(10)+str(len(conflicts))+' work_id values have multiple saved model versions. The program has not chosen a winner or merged any content. Use list_plan_candidates to inspect the exact candidate records. Then submit one explicit keep/replace/close/split operation per saved work_id; the program will generate version and submission IDs. The full candidate records remain retrievable with read_accepted_submission by field or character page. No substantive answer is supplied here.'
 def submission_error_code(self,message):
   s=str(message).lower()
   for prefix,code in [('work_id already active','active_work_id_conflict'),('duplicate work_id','duplicate_work_id'),('part_id conflict','part_id_payload_conflict'),('idempotency key conflict','idempotency_key_conflict'),('revision mismatch','revision_sequence_conflict'),('revision identity conflict','revision_identity_conflict'),('unknown supersedes_part_ids','unknown_revision_parent'),('supersedes_part_ids are not active','inactive_revision_parent'),('malformed source ref','source_reference_structure'),('unknown or post-cutoff source block','source_reference_cutoff'),('commit stage_id mismatch','commit_stage_id'),('work_item_part_ids','commit_part_list')]:
    if s.startswith(prefix):return code
   return s.split(':',1)[0].split('.',1)[0][:80] or 'unclassified_structure_error'
 def compact_live_context(self,state,stage,folder,request_id,prompt_tokens,reason='rolling_context_compaction_before_native_capacity',recovery_note=None):
  """Archive exact history; restore exact full-source blocks present in the live messages."""
  if state.get('pending_calls') or state.get('pending_index',0):raise RuntimeError('Cannot compact while tool calls are pending')
  self.rebuild_visible_registry(state)
  live_visible_ids={f"{x['document_id']}:B{bi}" for x in state.get('visible_source_ranges',[]) for bi in range(int(x['start_block']),int(x['end_block'])+1)}
  messages=state.get('messages',[])
  if len(messages)<2 or messages[0].get('role')!='system' or messages[1].get('role')!='user':raise RuntimeError('Cannot identify frozen system prompt and current task')
  (self.out/'recovery_archive').mkdir(exist_ok=True);number=len(read_lines(self.out/'context_compactions.jsonl'))+1
  archive_rel=f'recovery_archive/{stage["stage_id"]}_live_state_before_compaction_{number:03d}.json.gz'
  (self.out/archive_rel).write_bytes(gzip.compress(canon(state),mtime=0));old_chars=sum(len(m.get('content','')) for m in messages)
  source_registry={};search_registry={};history_ranges={}
  for e in read_lines(folder/'tool_events.jsonl'):
   name=e.get('tool_name');args=e.get('effective_arguments') or e.get('arguments') or {};r=e.get('result') or {};rid=e.get('history_record_id')
   if name=='read_document':
    doc=(r.get('document') or {}).get('document_id') or args.get('document_id');blocks=r.get('blocks') or []
    if doc and blocks:
     row=source_registry.setdefault(doc,{'block_ids':set(),'record_ids':set()});row['block_ids'].update(x.get('block_id') for x in blocks if x.get('block_id'))
     if rid:row['record_ids'].add(rid)
   elif name=='search_documents':
    key=json.dumps({'query':args.get('query'),'document_id':args.get('document_id')},ensure_ascii=False,sort_keys=True,separators=(',',':'))
    row=search_registry.setdefault(key,{'query':args.get('query'),'document_id':args.get('document_id'),'offsets':set(),'records':set(),'total_hits':0,'exhausted':False})
    row['total_hits']=max(row['total_hits'],int(r.get('total_hits',0) or 0));row['exhausted']=row['exhausted'] or bool(r.get('no_more_hits'))
    if r.get('hits'):row['offsets'].add(int(r.get('page_offset',r.get('runtime_effective_offset',args.get('offset',0))) or 0))
    if rid:row['records'].add(rid)
   elif name=='read_history' and r.get('text') is not None:
    hid=args.get('record_id');offset=int(r.get('start_char',args.get('start_char',0)) or 0)
    if hid:history_ranges.setdefault(hid,[]).append([offset,offset+len(r.get('text') or '')])
  source_locator_rows=[]
  for docid,row in sorted(source_registry.items()):
   doc=self.docmap.get(docid,{})
   bis=sorted({int(x.rsplit(':B',1)[1]) for x in row['block_ids'] if re.fullmatch(re.escape(docid)+r':B\d+',x)})
   spans=[]
   for bi in bis:
    if spans and bi==spans[-1][1]+1:spans[-1][1]=bi
    else:spans.append([bi,bi])
   source_locator_rows.append({'document_id':docid,'title':doc.get('title'),'public_date':doc.get('public_date'),'url':doc.get('url'),'read_blocks':range_label(spans),'history_record_ids':sorted(row['record_ids'])})
  search_locator_rows=[{'query':x['query'],'document_id':x['document_id'],'saved_page_offsets':sorted(x['offsets']),'total_hits':x['total_hits'],'exhausted':x['exhausted'],'history_record_ids':sorted(x['records'])} for x in sorted(search_registry.values(),key=lambda z:(str(z.get('query')),str(z.get('document_id'))))]
  history_index={rid:merge_ranges(v) for rid,v in sorted(history_ranges.items())}
  submission_counts={k:len(v) for k,v in (state.get('submissions') or {}).items()};accepted_index=self.accepted_submission_recovery_index(state,folder)
  available={d['document_id']:d for d in self.avail(stage)};cited={}
  for parts in (state.get('submissions') or {}).values():
   for part in parts:
    for row in part.get('items') or []:
     for ref in row.get('source_refs') or []:
      if re.fullmatch(r'[A-Za-z0-9_-]+:B\d+',str(ref)):cited.setdefault(ref,{'parts':set(),'assistant':False})['parts'].add(part['part_id'])
  for msg in messages:
   if msg.get('role')=='assistant':
    for ref in re.findall(r'\b[A-Za-z0-9_-]+:B\d+\b',str(msg.get('content') or '')):
     cited.setdefault(ref,{'parts':set(),'assistant':False})['assistant']=True
  restored=[];restored_chars=0;invalid=[]
  for ref in sorted(cited):
   m=re.fullmatch(r'([A-Za-z0-9_-]+):B(\d+)',ref)
   if not m:invalid.append(ref);continue
   doc=available.get(m.group(1));bi=int(m.group(2))
   if not doc or bi<1 or bi>len(doc.get('blocks',[])):invalid.append(ref)
  # Do not bulk-reinsert citations from old accepted submissions: their exact
  # payloads and raw sources remain paged/retrievable. Restore every complete
  # raw block that is actually present in the request being compacted.
  for ref in sorted(live_visible_ids):
   m=re.fullmatch(r'([A-Za-z0-9_-]+):B(\d+)',ref)
   if not m:continue
   doc=available.get(m.group(1));bi=int(m.group(2))
   if not doc or bi<1 or bi>len(doc.get('blocks',[])):continue
   origin=cited.get(ref,{'parts':set(),'assistant':False});text=doc['blocks'][bi-1];restored_chars+=len(text)
   restored.append({'document_id':m.group(1),'block_id':ref,'title':doc.get('title'),'public_date':doc.get('public_date'),'publisher':doc.get('publisher'),'source_system':doc.get('source_system'),'url':doc.get('url'),'cited_by_submission_parts':sorted(origin['parts']),'explicit_model_citation':origin['assistant'],'text':text})
  conflict=self.submission_conflict_notice(state);notes=[x for x in (recovery_note,conflict) if x]
  raw_json=json.dumps(restored,ensure_ascii=False,separators=(',',':'))
  base_note=(
   '运行器恢复状态：本阶段尚未提交最终计划。原始任务、时间边界、上一阶段完整计划和本阶段反馈保留在前两条原始消息。所有已接受分段和工具全文保留在原始归档及追加日志；下面只列接受提交的编号目录，可用 read_accepted_submission 按 part_id 分页核查完整原文：'
   +json.dumps(accepted_index,ensure_ascii=False,separators=(',',':'))+'。'
   +f' 以下仅逐字恢复并去重整理前实际消息中仍可见的完整原文区段，共{len(restored)}块、{restored_chars}字符；不会把已接受提交里所有历史引用一次性塞回上下文。需要查看某份完整提交时用read_accepted_submission；需要复核其中的来源时按其文件编号和区段调用read_document。已移出当前消息的原文仍保存在冻结材料及工具历史中，可以重新读取；这不是研究者替模型挑选证据。无法按本阶段时间边界定位的引用编号：{json.dumps(invalid,ensure_ascii=False)}。\n{RAW_RESTORE_BEGIN}{raw_json}{RAW_RESTORE_END}\n'
   +f' 其他原文保存在冻结文件和工具历史，可用 list_documents/search_documents/read_document 按文件及区段重新读取；list_saved_searches 可分页查看已保存查询与页位置；list_history/search_history/read_history 可按原记录编号和字符页恢复。检索归档及完整日志不被移除。相同原文只有仍在这次实际消息中时才跳过；已经移出消息后允许重新读取。'
   +' 搜索语义：对小写ASCII字母、数字和$分词，忽略引号和其他标点；在标题加区段文本上按BM25样式打分，任一词可匹配，不是短语匹配。结果稳定按得分降序、document_id升序、block_id升序；offset从0开始，跟随next_offset，末页明确无后续；指定旧offset可重读。继续原任务和原反馈规则；本恢复状态不提供尽调答案、方向或评分。')
  state['messages']=[messages[0],messages[1],{'role':'user','content':'\n'.join(notes+[base_note]) if notes else base_note}]
  state['visible_source_ranges']=[];state['visible_history_ranges']={};state['visible_search_results']={};state['visible_search_verifications']={};state['visible_search_exhaustions']={};state['visible_search_content_fingerprints']={};state['visible_search_page_fingerprints']={};state['visible_search_reminder_keys']=[];state['visibility_registry_version']=VISIBILITY_REGISTRY_VERSION;reset_visible_duplicate_result_counts(state)
  state['status']='ACTIVE';state['pending_calls']=[];state['pending_index']=0;state['context_compaction_count']=state.get('context_compaction_count',0)+1
  guard=ProgressGuard(state);pause_after=guard.compaction();state['awaiting_post_compaction_size_check']=True;state['last_compaction_request_id']=request_id
  self.rebuild_visible_registry(state)
  event={'runtime_version':RUNTIME_VERSION,'case_id':CASE_ID,'stage_id':stage['stage_id'],'request_id':request_id,'recorded_utc':self.now(),'reason':reason,'trigger_fraction':COMPACTION_TRIGGER_FRACTION,'native_context_tokens':OPTIONS['num_ctx'],'observed_prompt_tokens':prompt_tokens,'old_message_count':len(messages),'old_message_chars':old_chars,'new_message_count':len(state['messages']),'new_message_chars':sum(len(m.get('content','')) for m in state['messages']),'archived_state':archive_rel,'accepted_submission_counts':submission_counts,'accepted_submission_part_index':accepted_index,'raw_records_retained':True,'restored_raw_block_ids':[x['block_id'] for x in restored],'restored_raw_block_count':len(restored),'restored_raw_chars':restored_chars,'unavailable_cited_refs':invalid,'source_locator_catalog':source_locator_rows,'saved_search_locator_catalog_count':len(search_locator_rows),'search_pages_not_reinserted':True,'history_range_index':history_index,'visibility_registry_version':VISIBILITY_REGISTRY_VERSION,'exact_source_ranges_visible_after_restore':len(state.get('visible_source_ranges',[])),'post_compaction_prompt_chars':sum(len(m.get('content','')) for m in state['messages']),'awaiting_actual_prompt_eval_count_check':True,'pause_due_to_two_compactions_without_progress':pause_after,'progress_monitor':state.get('progress_monitor'),'substantive_guidance_added':False}
  state.setdefault('recovery_events',[]).append(event);save(self.out/'active_state.json',state);append(folder/'recovery_events.jsonl',event);append(self.out/'context_compactions.jsonl',event)
  save(self.out/'context_compaction_receipt_v31_0.json',{'runtime_version':RUNTIME_VERSION,'context_management':CONTEXT_MANAGEMENT,'progress_rules':PROGRESS_RULES,'visibility_registry_version':VISIBILITY_REGISTRY_VERSION,'event':event,'runtime_config_id':self.runtime.get('runtime_config_id')})
  if pause_after:
   state['status']='PAUSED_NO_PROGRESS';state['pause_reason']='two consecutive context compactions without new raw evidence or valid submission';save(self.out/'active_state.json',state);self.write_status('PAUSED_NO_PROGRESS',current_stage=stage['stage_id'],reason=state['pause_reason'])
  print(f'CONTEXT_COMPACT {stage["stage_id"]} request={request_id} prompt_tokens={prompt_tokens} restored_blocks={len(restored)} restored_chars={restored_chars} pause={pause_after}',flush=True)
  return event
 def execute_stage(self,idx,prior):
  stage=self.stages[idx];folder=self.out/'stages'/stage['stage_id'];folder.mkdir(parents=True,exist_ok=True);sp=self.out/'active_state.json'
  if (folder/'final.json').exists():return load(folder/'final.json')
  resume=False
  if sp.exists():
   state=load(sp)
   if state.get('stage_id')==stage['stage_id'] and state.get('status')!='COMPLETE':resume=True
   elif state.get('status')!='COMPLETE':raise RuntimeError('Active stage checkpoint does not match next unfinished stage')
   if prior is not None and not state.get('prior_current_worklist_snapshot'):
    state['prior_current_worklist_snapshot']=prior.get('current_worklist',[]);state['prior_item_versions']=prior.get('item_versions',[]);state['prior_stage_id']=self.stages[idx-1]['stage_id'] if idx else None
   elif prior is not None and not state.get('prior_item_versions'):
    state['prior_item_versions']=prior.get('item_versions',[])
  if resume and str(state.get('status','')).startswith('PAUSED_'):
   if not self.resume_paused:raise RuntimeError(f"Stage is explicitly paused ({state.get('status')}); pass --resume-paused only after runtime repair and acceptance tests.")
   if not self.adopt_compatible_runtime(state,stage,folder):return None
   unknown,max_attempt=self.unresolved_stage_requests(stage['stage_id'])
   state['request_attempts']=max(int(state.get('request_attempts',0)),max_attempt)
   state['unknown_prior_request_ids']=sorted(set(state.get('unknown_prior_request_ids',[]))|set(unknown))
   accepted_operations=sum(1 for row in read_lines(folder/'tool_events.jsonl') if row.get('tool_name')=='apply_plan_operation' and (row.get('result') or {}).get('accepted') and not (row.get('result') or {}).get('idempotent_replay'))
   recovery={'runtime_version':RUNTIME_VERSION,'stage_id':stage['stage_id'],'time_utc':self.now(),'action':'explicit_resume_after_runtime_repair','previous_status':state.get('status'),'unknown_request_ids_not_replayed':state['unknown_prior_request_ids'],'accepted_plan_operation_events_preserved':accepted_operations,'runtime_config_id_before':state.get('runtime_config_id'),'runtime_config_id_after':self.runtime.get('runtime_config_id'),'substantive_guidance_added':False}
   system_message=next((m for m in state.get('messages',[]) if m.get('role')=='system'),None)
   if system_message is None:raise RuntimeError('Active state is missing its system prompt')
   system_content=system_message.get('content','')
   legacy_marker='\u3010\u8fd0\u884c\u5668\u63d0\u4ea4\u65b9\u5f0f\u3011'
   if legacy_marker in system_content:system_content=system_content.split(legacy_marker,1)[0].rstrip()
   old_guidance_marker='[Runtime tools and submission v31]'
   if old_guidance_marker in system_content:system_content=system_content.split(old_guidance_marker,1)[0].rstrip()
   current_guidance_marker='[Runtime tools and submission v31.7]'
   if current_guidance_marker not in system_content:
    for obsolete_marker in ('[Runtime tools and submission v31.4]','[Runtime tools and submission v31.3]'):
     if obsolete_marker in system_content:system_content=system_content.split(obsolete_marker,1)[0].rstrip()
    system_content=system_content+'\n\n'+PLAN_INTERFACE_GUIDANCE+'\n\n'+SEARCH_DUPLICATE_GUIDANCE+'\n\n'+HISTORY_RETRIEVAL_GUIDANCE
   system_message['content']=system_content
   user_message=next((m for m in state.get('messages',[]) if m.get('role')=='user'),None)
   old_prompt=(user_message or {}).get('content','')
   old_rule_pattern=(r'\u5f53\u524d\u8fd0\u884c\u5668\u9636\u6bb5ID\uff1a'+re.escape(stage['stage_id'])+r'\u3002\u6240\u6709\u5206\u6279\u63d0\u4ea4\u548ccommit_stage\u7684stage_id\u5b57\u6bb5\u5fc5\u987b\u6070\u597d\u586b\u5199'+re.escape(stage['stage_id'])+r'\uff1b\u8fd9\u662f\u7a0b\u5e8f\u6821\u9a8c\u5b57\u6bb5\u3002')
   new_stage_rule=f'[Technical runtime update v31.7: stage {stage["stage_id"]}. Submit one explicit plan decision per call; the program assigns IDs and assembles the complete plan.]'
   user_prompt_replacements=0
   if user_message:
    user_message['content'],user_prompt_replacements=re.subn(old_rule_pattern,new_stage_rule,old_prompt,count=1)
   recovery['old_stage_id_instruction_replaced']=bool(user_prompt_replacements)
   recovery['original_active_user_prompt_sha256']=sha(old_prompt.encode('utf-8'))
   recovery['active_user_prompt_sha256_after_runtime_edit']=sha((user_message or {}).get('content','').encode('utf-8'))
   if not state.get('v31_5_preview_fingerprint_recovery_note_added'):
    state['messages'].append({'role':'user','content':'[Technical runtime recovery v31.5] The prior v31.4 stage saved accepted plan-operation records but paused before the complete plan was confirmed. The preview tool had treated a changed preview as the earlier visible error because its fingerprint omitted the preview result. This version fingerprints the full preview result, so a changed preview can be returned; identical previews remain deduplicated. All existing source reads and plan-operation records are preserved. Do not replay prior requests or change substantive conclusions to satisfy the runtime. Continue from the saved plan, review the full preview, then confirm it if complete. This is a technical recovery under v31.5 and must be reported separately from v31.4. No research materials, feedback, task role, protocol, or scoring criteria changed.'})
    state['v31_5_preview_fingerprint_recovery_note_added']=True
   state.setdefault('runtime_prompt_addenda',[]).append({'policy':'v31.5_preview_result_fingerprint_technical_recovery','text':'Fingerprint preview results from their full returned content so a changed preview is available and an identical preview remains deduplicated.','added_utc':self.now(),'substantive_guidance_added':False})
   if not state.get('v31_6_pending_add_and_submission_reader_recovery_note_added'):
    state['messages'].append({'role':'user','content':'[Technical runtime recovery v31.6] This repair only changes two tool behaviors. For a pending add without a work_id, preview_current_plan now returns structural/source-reference errors with the exact operation_id; use revise_pending_add with your complete corrected item or cancel_pending_add with your reason. The program saves revisions and the prior draft, and does not alter substantive content. read_accepted_submission can read a plan operation by operation_id and optional operation_revision, page long records, avoid repeating exact ranges still present in this request, and retrieve them again after context compaction. These are retrieval and submission mechanics only. No research materials, feedback, model role, task, scoring criteria, thresholds, or output cap changed. Continue from the preserved accepted operations; do not replay prior calls.'})
    state['v31_6_pending_add_and_submission_reader_recovery_note_added']=True
    state.setdefault('runtime_prompt_addenda',[]).append({'policy':'v31.6_pending_add_and_submission_reader_recovery','text':'Pending-add revision/cancellation by operation_id and paged exact-visible reads by operation_id/revision; content remains model-authored.','added_utc':self.now(),'substantive_guidance_added':False})
   state['runtime_version']=RUNTIME_VERSION;state['runtime_config_id']=self.runtime.get('runtime_config_id')
   state.setdefault('runtime_recovery_events',[]).append(recovery);state['status']='ACTIVE';save(sp,state);append(folder/'runtime_recovery_events.jsonl',recovery)
   self.write_status('RUNNING',current_stage=stage['stage_id'],runtime_version=RUNTIME_VERSION,resumed_after_explicit_technical_repair=True,unknown_request_ids_not_replayed=state['unknown_prior_request_ids'])
  if not resume:
   user,new,records=self.make_prompt(idx,stage,prior);system=self.system_prompt()
   state={'stage_id':stage['stage_id'],'status':'ACTIVE','runtime_config_id':self.runtime.get('runtime_config_id'),'runtime_version':RUNTIME_VERSION,'search_duplicate_policy':SEARCH_DUPLICATE_POLICY,'data_package_id':self.pkgm['data_package_id'],'protocol_hash':self.protocol_hash,'messages':[{'role':'system','content':system},{'role':'user','content':user}],
    'pending_calls':[],'pending_index':0,'visible_search_reminder_keys':[],'submissions':{'work_items':[],'retired_work':[],'change_summary':[]},
     'prior_work_ids':[x['work_id'] for x in (prior or {}).get('current_worklist',[])],'prior_current_worklist_snapshot':(prior or {}).get('current_worklist',[]),'prior_stage_id':self.stages[idx-1]['stage_id'] if idx else None,'delivered_feedback_ids':[x['record_id'] for x in records],
    'request_count':0,'request_attempts':0,'last_complete_unit':None,'created_utc':self.now()}
   save(folder/'input.json',{'case_id':CASE_ID,'neutral_case_id':NEUTRAL_ID,'arm':'FEEDBACK','data_package_id':self.pkgm['data_package_id'],'protocol_hash':self.protocol_hash,'system_prompt':system,'user_prompt':user,'new_public_ids':[x['document_id'] for x in new],
    'cumulative_public_ids':[x['document_id'] for x in self.avail(stage)],'delivered_feedback_ids':state['delivered_feedback_ids'],'prior_current_worklist':(prior or {}).get('current_worklist',[])})
   guard=self.seed_progress_guard(state,folder);self.rebuild_visible_registry(state);save(sp,state)
  else:
   if not self.adopt_compatible_runtime(state,stage,folder):return None
   self.rebuild_visible_registry(state)
   guard=self.seed_progress_guard(state,folder);save(sp,state)
   if state.get('search_duplicate_policy')!=SEARCH_DUPLICATE_POLICY:
    system_message=next((m for m in state.get('messages',[]) if m.get('role')=='system'),None)
    if system_message is None: raise RuntimeError('Active state is missing its system prompt')
    if SEARCH_DUPLICATE_GUIDANCE not in system_message.get('content',''):
     system_message['content']=system_message.get('content','')+'\n\n'+SEARCH_DUPLICATE_GUIDANCE
    state['search_duplicate_policy']=SEARCH_DUPLICATE_POLICY
    state.setdefault('runtime_prompt_addenda',[]).append({'policy':SEARCH_DUPLICATE_POLICY,'text':SEARCH_DUPLICATE_GUIDANCE,'added_utc':self.now(),'substantive_guidance_added':False})
    save(sp,state)
   history_system_message=next((m for m in state.get('messages',[]) if m.get('role')=='system'),None)
   if history_system_message is None: raise RuntimeError('Active state is missing its system prompt')
   history_content=history_system_message.get('content','')
   for old_addendum in state.get('runtime_prompt_addenda',[]):
    old_text=old_addendum.get('text') or ''
    if old_addendum.get('policy')==HISTORY_RETRIEVAL_POLICY and old_text and old_text!=HISTORY_RETRIEVAL_GUIDANCE:
     history_content=history_content.replace('\n\n'+old_text,'').replace(old_text,'')
   history_content=history_content.rstrip()
   if HISTORY_RETRIEVAL_GUIDANCE not in history_content:
    history_content+='\n\n'+HISTORY_RETRIEVAL_GUIDANCE
    state.setdefault('runtime_prompt_addenda',[]).append({'policy':HISTORY_RETRIEVAL_POLICY,'text':HISTORY_RETRIEVAL_GUIDANCE,'added_utc':self.now(),'substantive_guidance_added':False})
   if history_content!=history_system_message.get('content',''):
    history_system_message['content']=history_content;save(sp,state)
  ledger=Ledger(sp,state);plan_ledger=PlanLedger(state,sp);available_fb=self.available_feedback_ids(stage)
  def process_pending():
   technical_recovery_needed=None
   while state.get('pending_index',0)<len(state.get('pending_calls',[])):
    self.rebuild_visible_registry(state)
    i=state['pending_index'];call=state['pending_calls'][i];fn=call.get('function',{});name=fn.get('name','');args=fn.get('arguments',{})
    if isinstance(args,str):
     try:args=json.loads(args)
     except Exception:args={'_invalid_json':True}
    committed=None;event_time=self.now();visible_record=None;visible_exhaustion=None;archived_event=None;effective_args=None;repeat_action=None;duplicate_result=False;error_code=None;pause_error=False;retrieval_fp=None
    if name=='search_documents':
     visible_exhaustion=self.visible_search_exhaustion(state,args);visible_record=self.visible_search_record(state,args)
     if not visible_record:archived_event=self.archived_search_event(folder,args)
     if visible_record:
      duplicate_result=True;repeat_action=guard.visible_result(state.get('visible_search_page_fingerprints',{}).get(visible_record,visible_record),True)
    try:
     if '_invalid_json' in args:raise TechError('tool arguments are not valid JSON; nothing was submitted')
     if name=='search_documents' and visible_record:
      if visible_exhaustion and visible_exhaustion.get('record_id')==visible_record:
       result={'query':args.get('query'),'document_id':args.get('document_id'),'already_visible':True,'no_more_hits':True,'new_search_executed':False,'same_result_as':visible_record,'exhausted_at_offset':visible_exhaustion.get('exhausted_at_offset'),'total_hits':visible_exhaustion.get('total_hits'),'note':'This exact terminal result is still visible. No more results were returned on this page; after compaction removes it, re-reading is allowed.'}
      else:result={'query':args.get('query'),'document_id':args.get('document_id'),'already_visible':True,'new_search_executed':False,'same_result_as':visible_record,'note':'This exact result page is still visible in the current request context; no duplicate text was added. After compaction removes it, re-reading is allowed.'}
     elif name=='search_documents':result,effective_args=self.search_with_recovery(folder,args,stage,archived_event)
     elif name=='read_document' and not str(args.get('verification_reason','')).strip():
      doc=next((d for d in self.avail(stage) if d['document_id']==args.get('document_id')),None)
      if not doc:result=self.call_docs(name,args,stage)
      else:
       first=max(1,int(args.get('start_block',1) or 1));requested=max(1,int(args.get('block_count',4) or 4));last=min(len(doc['blocks']),first-1+requested)
       if last<first:result=self.call_docs(name,args,stage)
       else:
        gaps,visible_ranges=self.visible_source_gaps(state,doc['document_id'],first,last)
        if not gaps:result={'document':self.metadata(doc),'requested_block_range':[first,last],'already_visible':True,'same_source_record':self.visible_source_record(state,doc['document_id'],first,last),'note':'These exact full source blocks are present in the current request messages. Reuse them, or give verification_reason to re-read.'}
        else:
         page_start,page_end=gaps[0];result=self.call_docs(name,{**args,'start_block':page_start,'block_count':page_end-page_start+1},stage)
         result.update({'requested_block_range':[first,last],'returned_block_range':[page_start,page_end],'already_visible_ranges':visible_ranges,'remaining_unseen_ranges':gaps[1:],'overlap_deduplicated':bool(visible_ranges),'next_start_block':gaps[1][0] if len(gaps)>1 else None,'note':'Returned the first contiguous exact source range absent from current messages. Visible ranges were omitted only because the exact text remains in those messages; remaining ranges can be fetched separately. verification_reason permits a full re-read.'})
     elif name in {'list_documents','read_document'}:result=self.call_docs(name,args,stage)
     elif name in {'list_history','read_history','search_history'}:result=self.call_history(name,args,idx,state)
     elif name=='list_saved_searches':result=self.list_saved_searches(folder,args)
     elif name=='read_accepted_submission':result=self.read_accepted_submission(state,args)
     elif name=='list_plan_candidates':result=plan_ledger.catalog_page(args,state.get('prior_current_worklist_snapshot'))
     elif name=='apply_plan_operation':
      result=plan_ledger.queue_operation(args,stage,state.get('prior_current_worklist_snapshot'))
      if result.get('accepted'):
       guard.submission_ok()
       if not result.get('idempotent_replay'):
        guard.add_valid_submission();append(folder/'progress_events.jsonl',{'runtime_version':RUNTIME_VERSION,'stage_id':stage['stage_id'],'recorded_utc':self.now(),'kind':'accepted_plan_operation','operation_id':result.get('operation_id'),'target_work_id':result.get('target_work_id')})
     elif name=='preview_current_plan':result=plan_ledger.preview_pending(stage,set(state.get('prior_work_ids',[])),self.docs,available_fb,state.get('prior_current_worklist_snapshot'))
     elif name=='confirm_current_plan':
      final=plan_ledger.confirm(args);final.update({'case_id':NEUTRAL_ID,'stage_id':stage['stage_id'],'as_of':stage['as_of']});committed=final;result={'accepted':True,'plan_version_id':final['plan_version_id'],'work_item_count':len(final['current_worklist']),'retired_count':len(final['retired_work']),'change_rows':len(final['change_summary'])}
     else:result={'error':'unknown tool'}
    except (TechError,KeyError,TypeError,ValueError) as exc:
     err=str(exc);result={'accepted':False,'technical_error':err,'instruction':'Only correct the named structure or stable-ID field. This is not a content score and gives no substantive answer hint.'}
     if name in {'apply_plan_operation','confirm_current_plan'}:
      error_code=self.submission_error_code(err);pause_error=guard.submission_error(error_code)
     else:pause_error=False
    if name=='read_document' and isinstance(result,dict) and result.get('blocks'):
     checked_doc=next((d for d in self.avail(stage) if d['document_id']==args.get('document_id')),None)
     if checked_doc:
      requested_first=max(1,int(args.get('start_block',1) or 1));requested_count=max(1,int(args.get('block_count',4) or 4));requested_last=min(len(checked_doc['blocks']),requested_first-1+requested_count)
      requested_range=[requested_first,requested_last]
      try:self.validate_document_read_extent(requested_range,result)
      except RuntimeError as exc:
       boundary={'runtime_version':RUNTIME_VERSION,'stage_id':stage['stage_id'],'tool_name':'read_document','document_id':args.get('document_id'),'requested_range':requested_range,'result_range':result.get('returned_block_range'),'returned_block_ids':[x.get('block_id') for x in result.get('blocks') or []],'error':str(exc),'recorded_utc':self.now(),'model_request_replayed':False}
       append(folder/'range_boundary_failures.jsonl',boundary);append(self.out/'range_boundary_failures.jsonl',boundary)
       raise
    retrieval_fp=self.exact_retrieval_fingerprint(name,result,args)
    if retrieval_fp:
     visible_position=self.exact_result_visible_position(state,retrieval_fp)
     action=guard.retrieval_result(retrieval_fp)
     if visible_position and name in {'list_plan_candidates','preview_current_plan','search_history'}:
      result={'already_visible':True,'exact_content_fingerprint':retrieval_fp,'same_result_position':visible_position,'note':'This exact result is still present in the current messages; reuse it without requesting the body again. After compaction removes it, it can be retrieved again.'};duplicate_result=True
     else:result['exact_content_fingerprint']=retrieval_fp
     if action!='first_exact_retrieval':
      repeat_action=action;duplicate_result=True;result['progress_guard_action']=action
    if name in {'apply_plan_operation','confirm_current_plan'} and isinstance(result,dict) and result.get('accepted'):state['empty_response_recovery_count']=0
    event_no=len(read_lines(folder/'tool_events.jsonl'))+1;record_id=f'TOOL:{stage["stage_id"]}:{event_no:04d}'
    event={'runtime_version':RUNTIME_VERSION,'case_id':CASE_ID,'model_id':MODEL,'actual_model':MODEL,'arm':'FEEDBACK','data_package_id':self.pkgm['data_package_id'],'protocol_hash':self.protocol_hash,'runtime_config_id':state.get('runtime_config_id') or self.runtime.get('runtime_config_id'),'stage_id':stage['stage_id'],'tool_name':name,'arguments':args,'result':result,'history_record_id':record_id,'recorded_utc':event_time}
    if name=='search_documents' and visible_record:event.update({'same_visible_result':True,'same_result_as':visible_record,'progress_guard_action':repeat_action})
    if name=='search_documents' and effective_args is not None:event['effective_arguments']=effective_args
    if error_code:event['structure_error_code']=error_code
    append(folder/'tool_events.jsonl',event)
    context_result=result
    if name=='search_documents' and isinstance(result,dict):
     if result.get('already_visible') or result.get('no_more_hits'):context_result={**result,'history_record_id':record_id}
     elif 'hits' in result:
      full_hits=result.get('hits') or [];visible_fps=state.get('visible_search_content_fingerprints',{});visible_source=set()
      for vr in state.get('visible_source_ranges',[]):
       for bi in range(int(vr['start_block']),int(vr['end_block'])+1):visible_source.add(f"{vr['document_id']}:B{bi}")
      new_hits=[];omitted=[]
      for hit in full_hits:
       m=re.fullmatch(r'(.+):B(\d+)',str(hit.get('block_id') or ''));fp=self.search_hit_fingerprint(hit)
       if fp in visible_fps or (m and f"{m.group(1)}:B{int(m.group(2))}" in visible_source):omitted.append({'block_id':hit.get('block_id'),'same_visible_result_as':visible_fps.get(fp) or self.visible_source_record(state,m.group(1),int(m.group(2)),int(m.group(2)))})
       else:new_hits.append(hit)
      content_fp=sha(canon(sorted(self.search_hit_fingerprint(x) for x in full_hits)))
      context_result={**result,'hits':new_hits,'page_result_count':len(full_hits),'content_fingerprint':content_fp,'full_excerpts_record_id':record_id}
      if omitted:context_result['visible_duplicate_hits']=omitted
      if full_hits and not new_hits:
       duplicate_result=True;prior_ids=[x.get('same_visible_result_as') for x in omitted if x.get('same_visible_result_as')];same_as=next((x for x in prior_ids if x),None)
       repeat_action=guard.visible_result(content_fp,True)
       context_result.update({'already_visible':True,'same_result_as':same_as,'visibility_record_id':record_id,'new_search_executed':True,'note':'Every returned excerpt is already present exactly in current messages or its complete original block is visible. No duplicate text was inserted. Re-read is allowed after that text leaves the current messages.'})
    elif isinstance(result,dict):context_result={**result,'history_record_id':record_id}
    state['messages'].append({'role':'tool','tool_name':name,'content':json.dumps(context_result,ensure_ascii=False)})
    if name=='read_document' and context_result.get('blocks'):
     doc=(context_result.get('document') or {}).get('document_id') or args.get('document_id');new_blocks=self.mark_exact_source_blocks(state,doc,context_result.get('blocks') or [],record_id)
     newly_added=guard.add_source_blocks(new_blocks)
     if newly_added:
      event['distinct_new_source_block_ids']=newly_added;event['evidence_kind']='full_read_document_blocks'
      append(folder/'progress_events.jsonl',{'runtime_version':RUNTIME_VERSION,'stage_id':stage['stage_id'],'recorded_utc':self.now(),'kind':'distinct_full_source_blocks','block_ids':newly_added,'tool_record_id':record_id})
    elif name=='search_documents' and context_result.get('no_more_hits'):self.mark_visible_search_exhaustion(state,args,record_id,context_result)
    elif name=='search_documents' and (context_result.get('hits') or context_result.get('page_result_count')):
     self.mark_visible_search_result(state,args,record_id,context_result)
     distinct=guard.add_source_blocks([x.get('block_id') for x in result.get('hits',[]) if x.get('block_id')])
     if distinct:
      event['distinct_new_source_block_ids']=distinct;event['evidence_kind']='search_result_source_blocks'
      append(folder/'progress_events.jsonl',{'runtime_version':RUNTIME_VERSION,'stage_id':stage['stage_id'],'recorded_utc':self.now(),'kind':'distinct_search_source_blocks','block_ids':distinct,'tool_record_id':record_id})
    elif name=='read_history' and context_result.get('text') is not None:
     start_char=int(context_result.get('start_char',args.get('start_char',0)) or 0);raw=context_result.get('text') or '';self.mark_visible_history(state,context_result.get('record_id'),start_char,start_char+len(raw))
     if start_char==0 and context_result.get('next_start_char') is None:self._mark_from_history_payload(state,raw)
    state['pending_index']=i+1;state['tool_call_count']=state.get('tool_call_count',0)+1;save(sp,state);append(folder/'model_messages.jsonl',{'kind':'tool_result','message':event})
    print(f'TOOL {stage["stage_id"]} {name} accepted={result.get("accepted")}',flush=True)
    if committed is not None:self.complete(state,committed,stage,folder);return True
    if name in {'apply_plan_operation','confirm_current_plan'} and result.get('accepted') is False and pause_error:
     state['status']='PAUSED_SUBMISSION_STRUCTURE_ERROR';state['pause_reason']=f'the same structure error repeated {PROGRESS_RULES["consecutive_same_submission_structure_errors_before_pause"]} times';save(sp,state);self.write_status(state['status'],current_stage=stage['stage_id'],error_code=error_code,request_id=state.get('last_request_id'));return 'PAUSED'
    if duplicate_result:
     if repeat_action=='one_technical_recovery':
      rep=guard.m.get('exact_retrieval_fingerprints',{}).get(retrieval_fp,{}) if retrieval_fp else {}
      technical_recovery_needed={'result_fingerprint':retrieval_fp or state.get('progress_monitor',{}).get('visible_result_fingerprint'),'repeat_count':max(0,int(rep.get('calls',0))-1) if retrieval_fp else state.get('progress_monitor',{}).get('visible_result_repeat_count'),'same_result_as':visible_record or context_result.get('same_result_as')}
     elif repeat_action=='pause':
      state['status']='PAUSED_NO_PROGRESS';state['pause_reason']='repeated calls returned the same exact read/search/candidate content after one technical recovery';save(sp,state);self.write_status(state['status'],current_stage=stage['stage_id'],reason=state['pause_reason'],same_result_as=visible_record or context_result.get('same_result_as'));return 'PAUSED'
   if technical_recovery_needed:
    notice='[Technical no-progress recovery] Repeated reads/searches returned the same exact record, field, range, or candidate page. Saved content remains retrievable by file/record/part and page locator. Do not repeat content still visible in the current messages; if it has left the messages, it may be retrieved again. This notice gives no substantive answer or diligence direction.'
    state['messages'].append({'role':'user','content':notice});append(folder/'model_messages.jsonl',{'kind':'runtime_no_progress_recovery_notice','stage_id':stage['stage_id'],'message':notice,'same_result_as':technical_recovery_needed.get('same_result_as'),'repeat_count':technical_recovery_needed.get('repeat_count'),'substantive_guidance_added':False,'recorded_utc':self.now()})
   state['pending_calls']=[];state['pending_index']=0;save(sp,state);return False
  if state.get('pending_calls'):
   pending_status=process_pending()
   if pending_status is True:return load(folder/'final.json')
   if pending_status=='PAUSED':return None
  if state.get('status','').startswith('PAUSED_'):return None
  while True:
   guard=ProgressGuard(state)
   if guard.no_progress_elapsed():
    state['status']='PAUSED_NO_PROGRESS';state['pause_reason']='30 minutes without distinct raw source blocks or a valid new submission/revision'
    event={'runtime_version':RUNTIME_VERSION,'stage_id':stage['stage_id'],'recorded_utc':self.now(),'reason':'no_distinct_evidence_or_valid_submission_for_30_minutes','last_progress_kind':guard.m.get('last_progress_kind'),'last_progress_epoch':guard.m.get('last_progress_epoch'),'distinct_source_blocks_total':guard.m.get('distinct_source_blocks_total'),'valid_submission_count':guard.m.get('valid_submission_count'),'request_sent':False}
    state.setdefault('recovery_events',[]).append(event);save(sp,state);append(folder/'recovery_events.jsonl',event);self.write_status(state['status'],current_stage=stage['stage_id'],reason=state['pause_reason'],last_progress=event);return None
   state['request_attempts']=state.get('request_attempts',0)+1
   rid=f'{stage["stage_id"]}_{state["request_attempts"]:05d}';self.rebuild_visible_registry(state)
   availability=self.evidence_availability_snapshot(state,folder,stage,rid)
   body={'model':MODEL,'messages':state['messages'],'tools':TOOLS,'stream':False,'think':False,'options':OPTIONS};packed=canon(body)
   (self.out/'requests'/f'{rid}.json.gz').write_bytes(gzip.compress(packed,mtime=0));meta={'request_id':rid,'stage_id':stage['stage_id'],'sha256':sha(packed),'bytes':len(packed),'messages':len(body['messages']),'options':OPTIONS,'time_utc':self.now()}
   visible_ids=sorted({f"{x['document_id']}:B{bi}" for x in state.get('visible_source_ranges',[]) for bi in range(int(x['start_block']),int(x['end_block'])+1)})
   meta.update({'case_id':CASE_ID,'model_id':MODEL,'actual_model':MODEL,'arm':'FEEDBACK','data_package_id':self.pkgm['data_package_id'],'protocol_hash':self.protocol_hash,'runtime_config_id':self.runtime.get('runtime_config_id'),'runtime_version':RUNTIME_VERSION,'visibility_registry_version':VISIBILITY_REGISTRY_VERSION,'currently_visible_source_block_count':len(visible_ids),'currently_visible_source_block_ids_sha256':sha(canon(visible_ids)),'archived_source_block_count':availability['counts']['archived_source_blocks'],'retrievable_cutoff_source_block_count':availability['counts']['all_cutoff_source_blocks_retrievable'],'evidence_availability_file':availability['path'],'evidence_source_inventory_file':availability['inventory_path'],'evidence_availability_sha256':availability['sha256']})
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
   count=(payload.get('prompt_eval_count') or 0)+(payload.get('eval_count') or 0)
   if state.get('awaiting_post_compaction_size_check'):
    prompt_eval=payload.get('prompt_eval_count');too_large=(not isinstance(prompt_eval,int) or prompt_eval<0 or guard.post_compaction_too_large(prompt_eval,OPTIONS['num_ctx']))
    check={'runtime_version':RUNTIME_VERSION,'stage_id':stage['stage_id'],'request_id':rid,'previous_compaction_request_id':state.get('last_compaction_request_id'),'prompt_eval_count':prompt_eval,'native_context_tokens':OPTIONS['num_ctx'],'trigger_fraction':PROGRESS_RULES['post_compaction_prompt_fraction_pause'],'passed':not too_large,'measured_utc':self.now()}
    state['awaiting_post_compaction_size_check']=False;state.setdefault('post_compaction_size_checks',[]).append(check);append(folder/'post_compaction_size_checks.jsonl',check)
    if too_large:
     msg=payload.get('message',{});calls=msg.get('tool_calls') or [];visible={'role':'assistant','content':msg.get('content','')}
     if calls:visible['tool_calls']=calls
     state['messages'].append(visible);state['pending_calls']=calls;state['pending_index']=0;state['status']='PAUSED_POST_COMPACTION_CONTEXT_SIZE';state['pause_reason']='actual prompt_eval_count was missing or remained at/above the configured compaction trigger after compaction'
     append(folder/'model_messages.jsonl',{'kind':'assistant_message','request_id':rid,'message':visible,'done_reason':payload.get('done_reason'),'prompt_eval_count':prompt_eval,'eval_count':payload.get('eval_count'),'paused_before_tool_execution':True})
     append(folder/'api_stats.jsonl',{'request_id':rid,'context_tokens':count,'prompt_eval_count':prompt_eval,'eval_count':payload.get('eval_count'),'post_compaction_size_check':'PAUSE'})
     save(sp,state);self.write_status(state['status'],current_stage=stage['stage_id'],request_id=rid,reason=state['pause_reason'],prompt_eval_count=prompt_eval);return None
   if payload.get('done_reason')=='length' and count>=OPTIONS['num_ctx']-16:
    msg=payload.get('message',{});calls=msg.get('tool_calls') or []
    boundary={'request_id':rid,'done_reason':payload.get('done_reason'),'prompt_eval_count':payload.get('prompt_eval_count'),'eval_count':payload.get('eval_count'),'combined_context_tokens':count,'native_context_tokens':OPTIONS['num_ctx'],'output_cap':None,'raw_response_path':f'responses/{rid}.json.gz'}
    state['native_context_boundary']=boundary;state['status']='ACTIVE'
    recovery={'case_id':CASE_ID,'stage_id':stage['stage_id'],'request_id':rid,'recorded_utc':self.now(),'reason':'response_ended_at_native_context_boundary_without_commit','boundary':boundary,'partial_response_added_to_prompt':False,'complete_tool_calls_preserved':bool(calls),'accepted_submission_counts':{k:len(v) for k,v in state.get('submissions',{}).items()},'raw_request_response_retained':True,'recovery':'archive live context, restore exact accepted submissions and source locators, then continue the same stage with paged retrieval','substantive_guidance_added':False}
    state.setdefault('recovery_events',[]).append(recovery);save(sp,state);append(folder/'recovery_events.jsonl',recovery)
    append(folder/'api_stats.jsonl',{'request_id':rid,'context_tokens':count,'prompt_eval_count':payload.get('prompt_eval_count'),'eval_count':payload.get('eval_count'),'native_context_boundary':True})
    if calls:
     visible={'role':'assistant','content':msg.get('content',''),'tool_calls':calls};state['messages'].append(visible);state['pending_calls']=calls;state['pending_index']=0;save(sp,state)
     append(folder/'model_messages.jsonl',{'kind':'assistant_message','request_id':rid,'message':visible,'done_reason':payload.get('done_reason'),'prompt_eval_count':payload.get('prompt_eval_count'),'eval_count':payload.get('eval_count'),'native_context_boundary':True})
     pending_status=process_pending()
     if pending_status is True:return load(folder/'final.json')
     if pending_status=='PAUSED':return None
    self.compact_live_context(state,stage,folder,rid,count,reason='native_context_boundary_length_end_lossless_resume')
    if str(state.get('status','')).startswith('PAUSED_'):return None
    self.write_status('RUNNING',current_stage=stage['stage_id'],native_context_boundary=True,request_id=rid)
    continue
   if payload.get('done_reason') not in (None,'stop'):
    state['status']='PAUSED_ABNORMAL_END';state['done_reason']=payload.get('done_reason');save(sp,state);self.write_status(state['status'],current_stage=stage['stage_id'],done_reason=state['done_reason']);raise RuntimeError(f'abnormal end {state["done_reason"]}; stage halted without retry')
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
    pending_status=process_pending()
    if pending_status is True:return load(folder/'final.json')
    if pending_status=='PAUSED':return None
    if count>=int(OPTIONS['num_ctx']*COMPACTION_TRIGGER_FRACTION):
     self.compact_live_context(state,stage,folder,rid,count)
     if str(state.get('status','')).startswith('PAUSED_'):return None
    continue
   if not str(msg.get('content','')).strip():
    if state.get('empty_response_recovery_count',0)>=EMPTY_NO_TOOL_RECOVERY_LIMIT:
     state['status']='PAUSED_NO_VISIBLE_ANSWER';state['no_visible_answer_request_id']=rid
     recovery={'case_id':CASE_ID,'stage_id':stage['stage_id'],'request_id':rid,'recorded_utc':self.now(),'reason':'empty_assistant_response_after_lossless_context_recovery','done_reason':payload.get('done_reason'),'prompt_eval_count':payload.get('prompt_eval_count'),'eval_count':payload.get('eval_count'),'accepted_submission_counts':{k:len(v) for k,v in state.get('submissions',{}).items()},'raw_request_response_retained':True,'no_substantive_hint_added':True}
     state.setdefault('recovery_events',[]).append(recovery);save(sp,state);append(folder/'recovery_events.jsonl',recovery);self.write_status(state['status'],current_stage=stage['stage_id'],request_id=rid,reason=recovery['reason']);raise RuntimeError('empty assistant response after one lossless recovery; stage halted without scoring')
    state['empty_response_recovery_count']=state.get('empty_response_recovery_count',0)+1;save(sp,state)
    note='Technical recovery state: the previous completed API response contained no visible assistant text and no tool call, so it was not an answer or a submission. The complete prior messages and tool results remain archived and searchable; no source or task instruction was removed. Continue the same original task. This is only a technical recovery notice and gives no substantive direction.'
    self.compact_live_context(state,stage,folder,rid,count,reason='empty_assistant_response_without_tool_call',recovery_note=note)
    if str(state.get('status','')).startswith('PAUSED_'):return None
    continue
   state['messages'].append({'role':'user','content':'Technical state: this stage has not been confirmed. Use list_plan_candidates or exact retrieval only when needed; submit your complete plan decisions, inspect preview_current_plan, and confirm_current_plan. Do not change substantive conclusions solely to satisfy the interface.'});save(sp,state)
   if count>=int(OPTIONS['num_ctx']*COMPACTION_TRIGGER_FRACTION):
    self.compact_live_context(state,stage,folder,rid,count)
    if str(state.get('status','')).startswith('PAUSED_'):return None
 def run(self):
  if self.state_path.exists():
   st=load(self.state_path)
   if st.get('status','').startswith('PAUSED_') and not self.resume_paused:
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
 p=argparse.ArgumentParser();p.add_argument('--package-root',required=True);p.add_argument('--output-root',required=True);p.add_argument('--api-base',default='http://127.0.0.1:11434');p.add_argument('--preflight',action='store_true');p.add_argument('--resume-paused',action='store_true');args=p.parse_args();runner=Experiment(args)
 if args.preflight:
  print(json.dumps({'preflight':'PASS','runtime_version':RUNTIME_VERSION,'progress_rules':PROGRESS_RULES,'progress_config_sha256':sha(PROGRESS_CONFIG_PATH.read_bytes()),'data_package_id':runner.pkgm['data_package_id'],'protocol_hash':runner.protocol_hash,'model':MODEL,'digest':runner.runtime['tag']['digest'],'options':OPTIONS,'think':False,'runtime_config_id':runner.runtime['runtime_config_id'],'context_management':CONTEXT_MANAGEMENT,'compaction_recovery_index_policy':COMPACTION_RECOVERY_INDEX_POLICY,'history_retrieval_policy':HISTORY_RETRIEVAL_POLICY,'history_guidance_replacement_policy':HISTORY_GUIDANCE_REPLACEMENT_POLICY,'history_retrieval_guidance':HISTORY_RETRIEVAL_GUIDANCE,'context_compaction_trigger_fraction':COMPACTION_TRIGGER_FRACTION,'empty_no_tool_recovery_limit':EMPTY_NO_TOOL_RECOVERY_LIMIT,'tool_processing_policy':TOOL_PROCESSING_POLICY,'search_result_presentation':SEARCH_PRESENTATION,'archived_search_recovery_policy':ARCHIVED_SEARCH_RECOVERY_POLICY,'archived_search_page_size':ARCHIVED_SEARCH_PAGE_SIZE,'search_recovery_index':SEARCH_RECOVERY_INDEX,'search_duplicate_handling':SEARCH_DUPLICATE_HANDLING,'source_recovery_policy':SOURCE_RECOVERY_POLICY,'source_recovery_guidance':SOURCE_RECOVERY_GUIDANCE,'source_duplicate_policy':SOURCE_DUPLICATE_POLICY,'visibility_registry_version':VISIBILITY_REGISTRY_VERSION,'search_duplicate_verification_policy':SEARCH_DUPLICATE_VERIFICATION_POLICY,'submission_recovery_context':SUBMISSION_RECOVERY_CONTEXT,'stages':len(runner.stages),'documents':len(runner.docs),'feedback_records':len(runner.feedback),'output_root':str(runner.out)},ensure_ascii=False,indent=2))
 else: runner.run()
if __name__=='__main__':main()

