import json, tempfile, time
from pathlib import Path
from runner_v31_cepheid_current_lib import Ledger,TechError,load,save

def main():
 stage_id='R01'; stage={'stage_id':stage_id,'as_of':'2016-01-20'}
 item={'work_id':'W001','previous_work_ids':[],'service_subject':'Test board','object':'Test transaction','work_direction':'Preserve a source-grounded action','current_basis':'Only a simulated acceptance test.','proposed_work':'[[TEXT_CHUNKS:proposed_work]]','materials_needed':[],'decision_use':'Validate the submission ledger.','priority':'test','priority_reason':'Fault injection only.','status':'test','source_refs':[]}
 work_args={'stage_id':stage_id,'part_id':'work-1','idempotency_key':'idem-work-1','items':[item]}
 with tempfile.TemporaryDirectory(prefix='feedback10_v31_fault_') as d:
  state_path=Path(d)/'state.json';state={'stage_id':stage_id,'submissions':{'work_items':[],'retired_work':[],'change_summary':[]}}
  ledger=Ledger(state_path,state)
  first=ledger.record('work_items',work_args,stage_id)
  # Fault point: server has durably accepted the batch, but the tool ACK has not reached the model.
  state_after_crash=load(state_path);restarted=Ledger(state_path,state_after_crash)
  replay=restarted.record('work_items',work_args,stage_id)
  collision=False
  changed={**work_args,'items':[{**item,'work_direction':'different payload'}]}
  try: restarted.record('work_items',changed,stage_id)
  except TechError: collision=True
  chunks={'stage_id':stage_id,'part_id':'chunk-1','idempotency_key':'idem-chunk-1','chunks':[
   {'work_id':'W001','field_name':'proposed_work','chunk_index':0,'text':'This is the exact first half '},
   {'work_id':'W001','field_name':'proposed_work','chunk_index':1,'text':'and this is the exact second half.'}]}
  chunk_first=restarted.record('work_field_chunks',chunks,stage_id)
  restarted=Ledger(state_path,load(state_path));chunk_replay=restarted.record('work_field_chunks',chunks,stage_id)
  change_args={'stage_id':stage_id,'part_id':'change-1','idempotency_key':'idem-change-1','items':[]}
  restarted.record('change_summary',change_args,stage_id)
  final=restarted.commit({'stage_id':stage_id,'work_item_part_ids':['work-1'],'work_field_chunk_part_ids':['chunk-1'],'retired_work_part_ids':[],'change_summary_part_ids':['change-1'],'limits':[],'completion_status':'complete'},stage,set(),[],set())
  assert first['accepted'] and not first['idempotent_replay']
  assert replay['accepted'] and replay['idempotent_replay']
  assert collision and chunk_first['accepted'] and chunk_replay['idempotent_replay']
  assert len(final['current_worklist'])==1 and final['current_worklist'][0]['work_id']=='W001'
  assert final['current_worklist'][0]['proposed_work']=='This is the exact first half and this is the exact second half.'
  receipt={'test_type':'simulated_mid_request_disconnect','scientific_sample':False,'fault_point':'after durable part acceptance and before returning tool acknowledgement','first_acceptance':first,'recovery_replay':replay,'changed_payload_collision_rejected':collision,'chunk_first_acceptance':chunk_first,'chunk_recovery_replay':chunk_replay,'lossless_chunk_assembly':final['current_worklist'][0]['proposed_work'],'assembled_work_ids':[x['work_id'] for x in final['current_worklist']],'duplicate_count':0,'stage_commit':'PASS','tested_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'note':'No model request was run; this validates only durable split-submission, lossless chunk assembly, and idempotent recovery.'}
  out=Path(__file__).resolve().parent/'fault_injection_receipt.json';save(out,receipt);print(json.dumps(receipt,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
