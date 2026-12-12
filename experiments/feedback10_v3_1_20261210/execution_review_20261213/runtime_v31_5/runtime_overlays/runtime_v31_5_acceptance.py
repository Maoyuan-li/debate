from __future__ import annotations
import importlib.util
import json
import pathlib
import re
import sys
import tempfile
import unittest
from types import SimpleNamespace
from datetime import datetime, timezone

ROOT = pathlib.Path.cwd()
RUNROOT = ROOT / 'outputs/feedback10_v3_1_run_20261210'
DEAL_RUNROOT = RUNROOT / 'deal_runners' / 'DEAL_03_v31_5'
sys.path.insert(0, str(RUNROOT))
sys.path.insert(0, str(DEAL_RUNROOT))
sys.path.insert(0, str(DEAL_RUNROOT / 'runtime_overlays'))
import runner_v31_tat_lib_v17 as lib

runner_path = DEAL_RUNROOT / 'runtime_overlays/run_feedback_v31_tat_fullgpu_nothink_compact_v31.py'
spec = importlib.util.spec_from_file_location('runner_v31_acceptance_fixed', runner_path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
launcher_path = DEAL_RUNROOT / 'runtime_overlays/run_one_stage_v31.py'
launcher_spec = importlib.util.spec_from_file_location('launcher_v31_acceptance', launcher_path)
launcher = importlib.util.module_from_spec(launcher_spec)
launcher_spec.loader.exec_module(launcher)


def work_row(work_id='W1', source_refs=None, text='basis'):
    return {
        'work_id': work_id,
        'previous_work_ids': [],
        'service_subject': 'target board',
        'object': 'asset or company',
        'work_direction': 'review transaction materials',
        'current_basis': text,
        'proposed_work': 'review exact records and reconcile facts',
        'materials_needed': ['dated public filing'],
        'decision_use': 'inform the board evaluation',
        'priority': 'normal',
        'priority_reason': 'material to the evaluation',
        'status': 'active',
        'source_refs': source_refs or ['TASK_ANCHOR'],
    }


def item_fields(text='new basis'):
    row = work_row('TEMP', text=text)
    row.pop('work_id')
    return row


def fake_experiment(tmp, docs=None):
    e = runner.Experiment.__new__(runner.Experiment)
    e.out = pathlib.Path(tmp)
    e.out.mkdir(parents=True, exist_ok=True)
    e.docs = docs or []
    e.docmap = {x['document_id']: x for x in e.docs}
    e.runtime = {'runtime_config_id': 'sha256:test-runtime'}
    e.pkgm = {'data_package_id': 'sha256:test-package'}
    e.protocol_hash = 'sha256:test-protocol'
    e.stages = [{'stage_id': 'R15', 'as_of': '2026-12-12'}]
    e.feedback = []
    e.deliveries = []
    e.completed = set()
    e.now = lambda: datetime.now(timezone.utc).isoformat()
    e.write_status = lambda status, **more: None
    return e


def save_tool_result(e, state, tool_name, result, index):
    enriched = dict(result)
    enriched['history_record_id'] = f'TOOL:R15:{index:04d}'
    state['messages'].append({'role': 'tool', 'tool_name': tool_name, 'content': json.dumps(enriched, ensure_ascii=False)})
    e.rebuild_visible_registry(state)
    return enriched


class Acceptance(unittest.TestCase):
    def test_1_compaction_restores_exact_current_raw_source_once(self):
        with tempfile.TemporaryDirectory() as td:
            doc = {
                'document_id': 'S1', 'title': 'Source One', 'public_date': '2026-12-01',
                'publisher': 'SEC', 'source_system': 'SEC EDGAR', 'url': 'https://example.test/s1',
                'form': '8-K', 'source_kind': 'filing', 'case_id': 'DEAL_05',
                'blocks': ['Exact original source text\nSecond line.'],
            }
            e = fake_experiment(td, [doc])
            folder = e.out / 'stages' / 'R15'
            folder.mkdir(parents=True)
            original = {'document': e.metadata(doc), 'blocks': [{'block_id': 'S1:B1', 'text': doc['blocks'][0]}], 'returned_block_range': [1, 1]}
            lib.append(folder / 'tool_events.jsonl', {'tool_name': 'read_document', 'arguments': {'document_id': 'S1', 'start_block': 1}, 'result': original, 'history_record_id': 'TOOL:R15:0001', 'recorded_utc': '2026-12-12T11:00:00Z'})
            row1 = work_row('W1', ['S1:B1'])
            state = {
                'stage_id': 'R15', 'status': 'ACTIVE',
                'messages': [
                    {'role': 'system', 'content': 'fixed system task'},
                    {'role': 'user', 'content': 'original time boundary, prior plan, and current feedback'},
                    {'role': 'tool', 'tool_name': 'read_document', 'content': json.dumps({**original, 'history_record_id': 'TOOL:R15:0001'}, ensure_ascii=False)},
                ],
                'pending_calls': [], 'pending_index': 0,
                'submissions': {'work_items': [{'part_id': 'P1', 'idempotency_key': 'K1', 'revision': 1, 'items': [row1]}], 'retired_work': [], 'change_summary': []},
                'progress_monitor': {'version': 'progress_guard_v1', 'runtime_version': 'v31.0', 'progress_since_compaction': True, 'compactions_without_progress': 0},
            }
            event = e.compact_live_context(state, e.stages[0], folder, 'R15_ACCEPTANCE_1', 1000, reason='offline_acceptance')
            message = state['messages'][-1]['content']
            raw = message.split(runner.RAW_RESTORE_BEGIN, 1)[1].split(runner.RAW_RESTORE_END, 1)[0]
            restored = json.loads(raw)
            self.assertEqual(len(restored), 1)
            self.assertEqual(restored[0]['text'], doc['blocks'][0])
            self.assertEqual(restored[0]['block_id'], 'S1:B1')
            self.assertEqual(event['restored_raw_block_count'], 1)
            self.assertEqual(e.visible_source_gaps(state, 'S1', 1, 1)[0], [])

    def test_2_exact_accepted_range_is_not_reinserted_when_visible(self):
        with tempfile.TemporaryDirectory() as td:
            e = fake_experiment(td)
            item = work_row('W1')
            state = {
                'messages': [{'role': 'system', 'content': 's'}, {'role': 'user', 'content': 'u'}],
                'submissions': {'work_items': [{'part_id': 'P1', 'revision': 1, 'items': [item], 'payload_sha256': 'h'}]},
            }
            args = {'kind': 'work_items', 'part_id': 'P1', 'start_char': 0, 'char_count': 5000}
            first = e.read_accepted_submission(state, args)
            self.assertTrue(first['payload_text'])
            saved_tool_result = save_tool_result(e, state, 'read_accepted_submission', first, 1)
            again = e.read_accepted_submission(state, args)
            self.assertIsNone(again['payload_text'])
            self.assertTrue(again['already_visible'])
            self.assertEqual(again['visible_positions'][0]['message_index'], 2)
            self.assertEqual(saved_tool_result['payload_text'], first['payload_text'])

    def test_3_pagination_field_reads_and_explicit_old_page_reread(self):
        with tempfile.TemporaryDirectory() as td:
            e = fake_experiment(td)
            item = work_row('W1', text='A deliberately long current basis used to exercise exact paging.' * 4)
            state = {
                'messages': [{'role': 'system', 'content': 's'}, {'role': 'user', 'content': 'u'}],
                'submissions': {'work_items': [{'part_id': 'P1', 'revision': 1, 'items': [item], 'payload_sha256': 'h'}]},
            }
            first = e.read_accepted_submission(state, {'kind': 'work_items', 'part_id': 'P1', 'start_char': 0, 'char_count': 75})
            self.assertEqual(first['returned_range'], [0, 75])
            first_text = first['payload_text']
            save_tool_result(e, state, 'read_accepted_submission', first, 1)
            chunks = [first_text]
            cursor = first['next_start_char']
            call_index = 2
            final_page = first
            while cursor is not None:
                page = e.read_accepted_submission(state, {'kind': 'work_items', 'part_id': 'P1', 'start_char': cursor, 'char_count': 75})
                self.assertEqual(page['returned_range'][0], cursor)
                self.assertTrue(page['payload_text'])
                chunks.append(page['payload_text'])
                save_tool_result(e, state, 'read_accepted_submission', page, call_index)
                call_index += 1
                final_page = page
                cursor = page['next_start_char']
            expected_state = {'messages': [{'role': 'system', 'content': 's'}, {'role': 'user', 'content': 'u'}], 'submissions': state['submissions']}
            expected = e.read_accepted_submission(expected_state, {'kind': 'work_items', 'part_id': 'P1', 'start_char': 0, 'char_count': 100000})
            self.assertEqual(''.join(chunks), expected['payload_text'])
            self.assertTrue(final_page['end_of_content'])
            self.assertTrue(final_page['no_more_content'])
            reread_visible = e.read_accepted_submission(state, {'kind': 'work_items', 'part_id': 'P1', 'start_char': 0, 'char_count': 75})
            self.assertTrue(reread_visible['already_visible'])
            field = e.read_accepted_submission(state, {'kind': 'work_items', 'part_id': 'P1', 'field': 'work_direction', 'item_index': 0})
            self.assertIn('review transaction materials', field['payload_text'])
            state['messages'] = state['messages'][:2]
            e.rebuild_visible_registry(state)
            restored = e.read_accepted_submission(state, {'kind': 'work_items', 'part_id': 'P1', 'start_char': 0, 'char_count': 75})
            self.assertFalse(restored['already_visible'])
            self.assertEqual(restored['payload_text'], first_text)
            forced = e.read_accepted_submission(state, {'kind': 'work_items', 'part_id': 'P1', 'start_char': 0, 'char_count': 75, 'verification_reason': 'verify exact source'} )
            self.assertEqual(forced['payload_text'], first_text)

    def test_4_plan_conflicts_require_model_choice_but_ids_are_program_managed(self):
        with tempfile.TemporaryDirectory() as td:
            state = {
                '_path': str(pathlib.Path(td) / 'active_state.json'),
                'prior_stage_id': 'R14',
                'prior_current_worklist_snapshot': [work_row('W1', text='prior version')],
                'prior_work_ids': ['W1', 'W2'],
                'submissions': {'work_items': [
                    {'part_id': 'P1', 'revision': 1, 'payload_sha256': 'h1', 'items': [work_row('W1', text='accepted version')]},
                    {'part_id': 'P2', 'revision': 1, 'payload_sha256': 'h2', 'items': [work_row('W2')]},
                ]},
                'plan_drafts': [],
            }
            ledger = lib.PlanLedger(state, state['_path'])
            catalog = ledger.catalog_page({'offset': 0, 'limit': 20})
            self.assertIn('W1', catalog['conflict_work_ids'])
            self.assertEqual(len(catalog['groups'][0]['candidates']), 2)
            w2_id = next(x['candidate_id'] for x in ledger.groups()['W2'])
            operations = [
                {'action': 'replace', 'work_id': 'W1', 'item': item_fields('replacement'), 'reason': 'model explicitly replaces the conflicting drafts'},
                {'action': 'keep', 'work_id': 'W2', 'candidate_id': w2_id},
            ]
            stage = {'stage_id': 'R15', 'as_of': '2026-12-12'}
            first = ledger.apply({'operations': operations}, stage, {'W1', 'W2'}, [], [])
            self.assertTrue(first['accepted'])
            draft1 = state['plan_drafts'][-1]
            self.assertEqual(len(draft1['current_worklist']), 2)
            w1_version = next(x for x in draft1['item_versions'] if x['work_id'] == 'W1')
            self.assertEqual(w1_version['revision'], 2)
            self.assertEqual(len(w1_version['supersedes_version_ids']), 2)
            self.assertEqual(len(ledger.groups()), 2)
            self.assertEqual(len(ledger.groups()['W1']), 1)
            w2_id = next(x['candidate_id'] for x in ledger.groups()['W2'])
            second_ops = [
                {'action': 'replace', 'work_id': 'W1', 'item': item_fields('second revision'), 'reason': 'model explicitly updates the accepted draft'},
                {'action': 'keep', 'work_id': 'W2', 'candidate_id': w2_id},
            ]
            second = ledger.apply({'operations': second_ops}, stage, {'W1', 'W2'}, [], [])
            draft2 = state['plan_drafts'][-1]
            self.assertEqual(draft2['supersedes_plan_version_id'], first['plan_version_id'])
            self.assertEqual(next(x for x in draft2['item_versions'] if x['work_id'] == 'W1')['revision'], 3)
            ledger.preview()
            final = ledger.confirm({'confirmed': True, 'limits': []})
            self.assertEqual(len({x['work_id'] for x in final['current_worklist']}), 2)
            self.assertEqual(len({x['item_version_id'] for x in final['item_versions']}), 2)
            self.assertEqual(final['limits'], [])

    def test_5_close_and_split_are_explicit_and_empty_lists_are_valid(self):
        with tempfile.TemporaryDirectory() as td:
            stage = {'stage_id': 'R15', 'as_of': '2026-12-12'}
            close_state = {'prior_current_worklist_snapshot': [work_row('W1')], 'submissions': {}, 'plan_drafts': []}
            close_ledger = lib.PlanLedger(close_state, pathlib.Path(td) / 'close.json')
            close_result = close_ledger.apply({'operations': [{'action': 'close', 'work_id': 'W1', 'reason': 'model decides this work is no longer active', 'source_refs': ['TASK_ANCHOR']}]}, stage, {'W1'}, [], [])
            close_ledger.preview()
            closed = close_ledger.confirm({'confirmed': True, 'limits': []})
            self.assertTrue(close_result['accepted'])
            self.assertEqual(closed['current_worklist'], [])
            self.assertEqual(len(closed['retired_work']), 1)
            self.assertEqual(closed['limits'], [])

            split_state = {'prior_current_worklist_snapshot': [work_row('W1')], 'submissions': {}, 'plan_drafts': []}
            split_ledger = lib.PlanLedger(split_state, pathlib.Path(td) / 'split.json')
            children = [item_fields('child one'), item_fields('child two')]
            split_ledger.apply({'operations': [{'action': 'split', 'work_id': 'W1', 'items': children, 'reason': 'model explicitly splits one work item into two'}]}, stage, {'W1'}, [], [])
            draft = split_state['plan_drafts'][-1]
            self.assertEqual(len(draft['current_worklist']), 2)
            self.assertEqual(draft['retired_work'][0]['replaced_by'], [x['work_id'] for x in draft['current_worklist']])

    def test_6_pagination_order_and_terminal_offsets_are_stable(self):
        with tempfile.TemporaryDirectory() as td:
            e = fake_experiment(td, [
                {'document_id': 'D1', 'title': 'alpha one', 'public_date': '2026-01-01', 'blocks': ['alpha filing one', 'alpha filing two']},
                {'document_id': 'D2', 'title': 'alpha two', 'public_date': '2026-01-01', 'blocks': ['alpha filing three']},
            ])
            e.avail = lambda stage: e.docs
            stage = {'stage_id': 'R15', 'as_of': '2026-12-12'}
            page0 = e.call_docs('search_documents', {'query': 'alpha', 'offset': 0, 'limit': 2}, stage)
            page1 = e.call_docs('search_documents', {'query': 'alpha', 'offset': 2, 'limit': 2}, stage)
            end = e.call_docs('search_documents', {'query': 'alpha', 'offset': 3, 'limit': 2}, stage)
            again0 = e.call_docs('search_documents', {'query': 'alpha', 'offset': 0, 'limit': 2}, stage)
            self.assertEqual([x['block_id'] for x in page0['hits']], [x['block_id'] for x in again0['hits']])
            self.assertEqual(page0['next_offset'], 2)
            self.assertEqual(page1['page_offset'], 2)
            self.assertTrue(end['no_more_hits'])
            self.assertEqual(page0['hits'] + page1['hits'], e.call_docs('search_documents', {'query': 'alpha', 'offset': 0, 'limit': 4}, stage)['hits'])

    def test_7_no_progress_thresholds_pause_instead_of_looping(self):
        state = {}
        guard = lib.ProgressGuard(state, now=1000)
        fp = 'same-page'
        self.assertEqual(guard.retrieval_result(fp), 'first_exact_retrieval')
        actions = [guard.retrieval_result(fp) for _ in range(5)]
        self.assertEqual(actions[-1], 'one_technical_recovery')
        actions = [guard.retrieval_result(fp) for _ in range(10)]
        self.assertEqual(actions[-1], 'pause')
        state2 = {'progress_since_compaction': False}
        compaction_guard = lib.ProgressGuard(state2, now=1000)
        self.assertFalse(compaction_guard.compaction())
        self.assertTrue(compaction_guard.compaction())
        state3 = {}
        error_guard = lib.ProgressGuard(state3, now=1000)
        self.assertFalse(error_guard.submission_error('same_error'))
        self.assertFalse(error_guard.submission_error('same_error'))
        self.assertTrue(error_guard.submission_error('same_error'))

    def test_8_final_confirmation_returns_without_processing_more_tools(self):
        source = runner_path.read_text(encoding='utf-8')
        branch = "if committed is not None:self.complete(state,committed,stage,folder);return True"
        self.assertIn(branch, source)
        self.assertIn("if pending_status is True:return load(folder/'final.json')", source)
        self.assertIn("if state.get('status','').startswith('PAUSED_'):return None", source)

    def test_9_actual_r15_conflicts_and_legacy_stage_instruction_are_auditable(self):
        output = RUNROOT / 'results/feedback10_v3_1/qwen/SEC-0001564590-20-038406'
        state_path = output / 'pause_checkpoint_20261213T0103_v31_pre_resume/active_state.json'
        state = json.loads(state_path.read_text(encoding='utf-8'))
        prior = json.loads((output / 'stages/R14/final.json').read_text(encoding='utf-8'))
        state['prior_current_worklist_snapshot'] = prior.get('current_worklist', [])
        state['prior_item_versions'] = prior.get('item_versions', [])
        state['prior_stage_id'] = 'R14'
        groups = lib.PlanLedger(state, output / 'active_state.json').groups()
        self.assertEqual(sum(map(len, groups.values())), 21)
        self.assertEqual(len(groups), 12)
        self.assertEqual(sum(1 for rows in groups.values() if len(rows) > 1), 3)
        prompt = state['messages'][1]['content']
        pattern = (r'\u5f53\u524d\u8fd0\u884c\u5668\u9636\u6bb5ID\uff1a' + re.escape('R15') +
                   r'\u3002\u6240\u6709\u5206\u6279\u63d0\u4ea4\u548ccommit_stage\u7684stage_id\u5b57\u6bb5\u5fc5\u987b\u6070\u597d\u586b\u5199' +
                   re.escape('R15') + r'\uff1b\u8fd9\u662f\u7a0b\u5e8f\u6821\u9a8c\u5b57\u6bb5\u3002')
        replaced, count = re.subn(pattern, '[Technical replacement: program-managed plan operation IDs.]', prompt, count=1)
        self.assertEqual(count, 1)
        self.assertNotIn('所有分批提交和commit_stage', replaced)

    def test_10_pending_saved_tool_calls_have_runtime_ledgers_initialized(self):
        source = runner_path.read_text(encoding='utf-8')
        execute = source[source.index(' def execute_stage('):]
        initializer = 'ledger=Ledger(sp,state);plan_ledger=PlanLedger(state,sp);available_fb=self.available_feedback_ids(stage)'
        self.assertLess(execute.index(initializer), execute.index(' def process_pending():'))
        self.assertIn("if name=='list_plan_candidates':result=plan_ledger.catalog_page", execute)

    def test_11_code_only_runtime_transition_preserves_pending_call_without_compaction(self):
        old = {
            'runtime_version': 'v31.0', 'runtime_config_id': 'old-config',
            'tag': {'name': 'qwen3.8:27b', 'digest': 'same-digest'},
            'actual_model': 'qwen3.8:27b', 'requested_options': {'num_ctx': 262144, 'num_predict': -1},
            'think': False, 'progress_rules': {'same_visible_result_calls_before_one_recovery': 5},
            'context_management': 'same', 'tools_schema_sha256': 'same-schema',
            'search_duplicate_escalation_thresholds': [],
        }
        new = dict(old)
        new.update({'runtime_version': 'v31.4', 'runtime_config_id': 'new-config', 'runner_sha256': 'changed-code'})
        new['search_duplicate_escalation_thresholds'] = ()
        new['previous_runtime_configs'] = [{
            'runtime_config_id': 'old-config',
            'runtime_version': 'v31.0',
            'model_visible_signature': runner.model_visible_runtime_signature(old),
        }]
        state = {'runtime_config_id': 'old-config', 'data_package_id': 'pkg', 'protocol_hash': 'protocol',
                 'pending_calls': [{'function': {'name': 'list_plan_candidates', 'arguments': {}}}], 'pending_index': 0}
        result = runner.classify_runtime_transition(state, new, 'pkg', 'protocol')
        self.assertTrue(result['compatible'])
        self.assertEqual(result['changed_fields'], [])
        changed = dict(new)
        changed['tools_schema_sha256'] = 'different-schema'
        result = runner.classify_runtime_transition(state, changed, 'pkg', 'protocol')
        self.assertFalse(result['compatible'])
        self.assertIn('tools_schema_sha256', result['changed_fields'])
        source = runner_path.read_text(encoding='utf-8')
        self.assertIn("'request_replayed':False", source)
        self.assertNotIn("state.get('pending_runtime_compaction')", source)

    def test_12_progress_counters_survive_compatible_code_only_transition(self):
        before = {
            'version': 'progress_guard_v1', 'runtime_version': 'v31.0',
            'last_progress_epoch': 1797081359.0, 'guard_started_epoch': 1797095103.9664621,
            'visible_result_repeat_count': 4, 'compactions_without_progress': 1,
            'valid_submission_count': 13,
        }
        transition = {'compatible': True}
        after = runner.migrate_progress_monitor(before, 'v31.2', transition)
        self.assertEqual(after['last_progress_epoch'], before['last_progress_epoch'])
        self.assertEqual(after['guard_started_epoch'], before['guard_started_epoch'])
        self.assertEqual(after['visible_result_repeat_count'], before['visible_result_repeat_count'])
        self.assertEqual(after['compactions_without_progress'], before['compactions_without_progress'])
        self.assertEqual(after['valid_submission_count'], before['valid_submission_count'])
        self.assertEqual(after['runtime_version'], 'v31.2')
        self.assertIsNone(runner.migrate_progress_monitor(before, 'v31.2', {'compatible': False}))

    def test_13_transition_is_adopted_before_guard_seeding(self):
        source = runner_path.read_text(encoding='utf-8')
        execute = source[source.index(' def execute_stage('):]
        self.assertLess(execute.index('if not self.adopt_compatible_runtime(state,stage,folder):return None'),
                        execute.index('guard=self.seed_progress_guard(state,folder);save(sp,state)', execute.index('else:')))
        self.assertIn("'progress_counters_preserved':True", source)
        self.assertIn("'request_replayed':False", source)

    def test_14_launcher_exceptions_are_saved_and_pause_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            (out / 'active_state.json').write_text(json.dumps({'stage_id': 'R15', 'status': 'ACTIVE'}), encoding='utf-8')
            (out / 'status.json').write_text(json.dumps({'status': 'RUNNING'}), encoding='utf-8')
            launcher.record_launcher_failure(out, 'R15', RuntimeError('offline injected runner fault'))
            state = json.loads((out / 'active_state.json').read_text(encoding='utf-8'))
            status = json.loads((out / 'status.json').read_text(encoding='utf-8'))
            event = json.loads((out / 'runtime_launcher_failures.jsonl').read_text(encoding='utf-8').splitlines()[0])
            self.assertEqual(state['status'], 'PAUSED_RUNNER_EXCEPTION')
            self.assertEqual(status['status'], 'PAUSED_RUNNER_EXCEPTION')
            self.assertFalse(event['model_request_replayed'])

    def test_15_feedback_delivery_fields_work_for_all_six_prepared_packages(self):
        execution = RUNROOT / 'execution'
        checked = 0
        for deal in sorted(execution.iterdir()):
            package = deal / 'generation_only'
            manifest_path = package / 'generation_manifest.json'
            if not manifest_path.exists():
                continue
            feedback = json.loads((package / 'generation/feedback_by_stage.json').read_text(encoding='utf-8'))['records']
            stages = json.loads((package / 'orchestration/stage_schedule.json').read_text(encoding='utf-8'))
            deliveries = runner.normalize_feedback_deliveries(feedback, stages)
            self.assertEqual(len(deliveries), len(feedback), deal.name)
            self.assertEqual({x['record_id'] for x in deliveries}, {x['record_id'] for x in feedback}, deal.name)
            self.assertTrue(all(x['delivery_stage'] in {s['stage_id'] for s in stages} for x in deliveries), deal.name)
            checked += 1
        self.assertEqual(checked, 6)

    def test_16_all_six_generation_packages_pass_offline_runner_validation(self):
        class Response:
            def __init__(self, payload):
                self.payload = payload
            def raise_for_status(self):
                return None
            def json(self):
                return self.payload

        class Session:
            def get(self, url, timeout=None):
                if url.endswith('/api/tags'):
                    return Response({'models': [{'name': lib.MODEL, 'digest': lib.EXPECTED_DIGEST}]})
                if url.endswith('/api/ps'):
                    return Response({'models': []})
                raise AssertionError(url)
            def post(self, url, json=None, timeout=None):
                if url.endswith('/api/show'):
                    return Response({'model': lib.MODEL})
                raise AssertionError(url)

        original_session = runner.requests.Session
        original_case, original_neutral = runner.CASE_ID, runner.NEUTRAL_ID
        runner.requests.Session = Session
        checked = 0
        try:
            for deal in sorted((RUNROOT / 'execution').iterdir()):
                package = deal / 'generation_only'
                manifest_path = package / 'generation_manifest.json'
                if not manifest_path.exists():
                    continue
                manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
                runner.CASE_ID = manifest['case_id']
                runner.NEUTRAL_ID = manifest['neutral_case_id']
                with tempfile.TemporaryDirectory() as tmp:
                    args = SimpleNamespace(package_root=str(package), output_root=str(pathlib.Path(tmp) / 'out'),
                                           api_base='http://offline.invalid', resume_paused=False)
                    instance = runner.Experiment(args)
                    self.assertEqual(instance.pkgm['data_package_id'], manifest['data_package_id'], deal.name)
                    self.assertTrue((pathlib.Path(args.output_root) / 'runtime.json').is_file(), deal.name)
                checked += 1
        finally:
            runner.requests.Session = original_session
            runner.CASE_ID, runner.NEUTRAL_ID = original_case, original_neutral
        self.assertEqual(checked, 6)


    def test_17_alternating_visible_results_keep_independent_no_progress_counts(self):
        state = {'progress_monitor': {'version': 'progress_guard_v1', 'runtime_version': 'v31.5'}}
        guard = lib.ProgressGuard(state, now=100)
        self.assertEqual(guard.visible_result('A', True), 'different_result')
        self.assertEqual(guard.visible_result('B', True), 'different_result')
        for _ in range(3):
            self.assertEqual(guard.visible_result('A', True), 'repeat')
            self.assertEqual(guard.visible_result('B', True), 'repeat')
        self.assertEqual(guard.visible_result('A', True), 'one_technical_recovery')
        self.assertEqual(guard.visible_result('B', True), 'one_technical_recovery')
        for _ in range(4):
            self.assertEqual(guard.visible_result('A', True), 'repeat')
            self.assertEqual(guard.visible_result('B', True), 'repeat')
        self.assertEqual(guard.visible_result('A', True), 'pause')
        self.assertEqual(guard.visible_result('B', True), 'pause')

    def test_18_duplicate_counts_migrate_from_saved_events_after_last_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp)
            events = [
                {'tool_name': 'search_documents', 'same_visible_result': True, 'same_result_as': 'TOOL:R01:A', 'history_record_id': 'TOOL:R01:OLD', 'recorded_utc': '1970-01-01T00:01:39Z'},
                {'tool_name': 'search_documents', 'same_visible_result': True, 'same_result_as': 'TOOL:R01:A', 'history_record_id': 'TOOL:R01:NEW1', 'recorded_utc': '1970-01-01T00:01:41Z'},
                {'tool_name': 'search_documents', 'result': {'already_visible': True, 'same_result_as': 'TOOL:R01:B'}, 'history_record_id': 'TOOL:R01:NEW2', 'recorded_utc': '1970-01-01T00:01:42Z'},
            ]
            (folder / 'tool_events.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in events), encoding='utf-8')
            instance = runner.Experiment.__new__(runner.Experiment)
            state = {'progress_monitor': {'last_progress_epoch': 100},
                     'visible_search_page_fingerprints': {'TOOL:R01:A': 'fp-A', 'TOOL:R01:B': 'fp-B'}}
            receipt = instance.seed_visible_duplicate_counts_from_history(state, folder)
            self.assertEqual(receipt['event_count'], 2)
            self.assertEqual(state['progress_monitor']['visible_result_fingerprints']['fp-A']['calls'], 1)
            self.assertEqual(state['progress_monitor']['visible_result_fingerprints']['fp-B']['calls'], 1)
            self.assertFalse(state['progress_monitor']['visible_result_fingerprints']['fp-A']['recovery_used'])



    def test_19_single_operation_queue_builds_and_revises_complete_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = {'submissions': {}}
            ledger = lib.PlanLedger(state, pathlib.Path(tmp) / 'active_state.json')
            stage = {'stage_id': 'R01', 'as_of': '2021-05-24'}
            prior = [work_row('OLD', ['TASK_ANCHOR'], text='previous work item')]
            candidate = ledger.candidates(prior)[0]['candidate_id']
            add = ledger.queue_operation({'action': 'add', 'item': item_fields('new direction')}, stage, prior)
            self.assertTrue(add['accepted'])
            self.assertTrue(add['operation_id'].startswith('OP-R01-'))
            missing_preview = ledger.preview_pending(stage, set(), [], [], prior)
            self.assertFalse(missing_preview['ready'])
            self.assertEqual(missing_preview['missing_work_ids'], ['OLD'])
            keep = ledger.queue_operation({'action': 'keep', 'work_id': 'OLD', 'candidate_id': candidate}, stage, prior)
            self.assertTrue(keep['accepted'])
            first_preview = ledger.preview_pending(stage, set(), [], [], prior)
            self.assertTrue(first_preview['ready'])
            self.assertEqual(len(first_preview['current_worklist']), 2)
            version = first_preview['plan_version_id']
            repeated_preview = ledger.preview_pending(stage, set(), [], [], prior)
            self.assertEqual(repeated_preview['plan_version_id'], version)
            new_id = next(x['work_id'] for x in first_preview['current_worklist'] if 'AUTO-' in x['work_id'])
            replace = ledger.queue_operation({'action': 'replace', 'work_id': new_id, 'item': item_fields('revised direction')}, stage, prior)
            self.assertTrue(replace['accepted'])
            revised = ledger.preview_pending(stage, set(), [], [], prior)
            self.assertTrue(revised['ready'])
            new_item = next(x for x in revised['current_worklist'] if x['work_id'] == new_id)
            self.assertEqual(new_item['current_basis'], 'revised direction')
            final = ledger.confirm({'confirmed': True, 'limits': []})
            self.assertEqual(final['confirmation']['plan_version_id'], revised['plan_version_id'])
            self.assertTrue(final['plan_operation_history'])
            self.assertEqual(state['pending_plan_operations'], [])

    def test_20_versioned_tool_transition_seeds_repeat_counts_and_preserves_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp) / 'stages' / 'R01'; folder.mkdir(parents=True)
            out = pathlib.Path(tmp) / 'out'; out.mkdir()
            event = {'tool_name':'search_documents','same_visible_result':True,'same_result_as':'TOOL:R01:SOURCE',
                     'history_record_id':'TOOL:R01:REPEAT','recorded_utc':'1970-01-01T00:01:41Z','result':{'already_visible':True}}
            (folder / 'tool_events.jsonl').write_text(json.dumps(event)+'\n',encoding='utf-8')
            instance = runner.Experiment.__new__(runner.Experiment)
            current = {'runtime_config_id':'runtime-new','tag':{'name':'qwen3.8:27b','digest':'digest'}}
            new_sig = runner.model_visible_runtime_signature(current)
            old_sig = dict(new_sig)
            current['previous_runtime_configs']=[{'runtime_config_id':'runtime-old','model_visible_signature':old_sig}]
            instance.runtime=current;instance.pkgm={'data_package_id':'pkg'};instance.protocol_hash='protocol';instance.out=out
            instance.now=lambda:'2026-12-13T00:00:00Z';instance.write_status=lambda *a,**k:None
            state={'runtime_config_id':'runtime-old','runtime_version':'v31.4','status':'PAUSED_SUBMISSION_STRUCTURE_ERROR',
                   'case_id':'CASE','data_package_id':'pkg','protocol_hash':'protocol','stage_id':'R01',
                   'progress_monitor':{'version':'progress_guard_v1','runtime_version':'v31.4','last_progress_epoch':100,
                                       'consecutive_submission_error_code':'preview_current_plan must be called for the active version before confirmation',
                                       'consecutive_submission_error_count':3},
                   'visible_search_page_fingerprints':{'TOOL:R01:SOURCE':'fp-source'},'pending_calls':[],'pending_index':0}
            self.assertTrue(instance.adopt_compatible_runtime(state,{'stage_id':'R01'},folder))
            self.assertEqual(state['runtime_version'],'v31.5')
            self.assertTrue(state['progress_monitor']['visible_result_fingerprints']['fp-source']['calls']==1)
            transition = json.loads((folder/'runtime_config_transitions.jsonl').read_text(encoding='utf-8').splitlines()[-1])
            self.assertTrue(transition['explicit_interface_change'])
            self.assertTrue(transition['explicit_preview_fingerprint_recovery'])
            self.assertEqual(transition['changed_fields'],['preview_result_fingerprint_semantics'])
            self.assertTrue(transition['progress_counters_preserved'])

    def test_21_preview_fingerprint_tracks_full_result_and_changed_state(self):
        instance = runner.Experiment.__new__(runner.Experiment)
        stale_error = {
            'accepted': False,
            'technical_error': 'preview_current_plan must be called for the active version before confirmation',
            'instruction': 'Only correct the named structure.',
        }
        changed_preview = {
            'ready': False,
            'missing_work_ids': ['W-R01-0001'],
            'pending_operation_count': 18,
            'pending_operations': [{'operation_id': 'OP-R01-0001', 'revision': 1}],
        }
        ready_preview = {
            'ready': True,
            'plan_version_id': 'pv-R01-0001',
            'payload_sha256': 'a' * 64,
            'current_worklist': [work_row('W-R01-0001')],
            'retired_work': [],
            'change_summary': [],
        }
        fp_error = instance.exact_retrieval_fingerprint('preview_current_plan', stale_error, {})
        fp_changed = instance.exact_retrieval_fingerprint('preview_current_plan', changed_preview, {})
        fp_ready = instance.exact_retrieval_fingerprint('preview_current_plan', ready_preview, {})
        self.assertEqual(fp_changed, instance.exact_retrieval_fingerprint('preview_current_plan', changed_preview, {}))
        self.assertNotEqual(fp_error, fp_changed)
        self.assertNotEqual(fp_changed, fp_ready)
        state = {'messages': [{'role': 'tool', 'content': json.dumps({'exact_content_fingerprint': fp_error})}]}
        self.assertIsNotNone(instance.exact_result_visible_position(state, fp_error))
        self.assertIsNone(instance.exact_result_visible_position(state, fp_changed))


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Acceptance)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    receipt = {
        'runtime_version': 'v31.5',
        'offline_only': True,
        'model_calls': 0,
        'tests_run': result.testsRun,
        'failures': len(result.failures),
        'errors': len(result.errors),
        'successful': result.wasSuccessful(),
        'test_names': [name for name in dir(Acceptance) if name.startswith('test_')],
    }
    receipt_path = DEAL_RUNROOT / 'runtime_overlays' / 'runtime_v31_5_acceptance_receipt.json'
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if not result.wasSuccessful():
        raise SystemExit(1)

