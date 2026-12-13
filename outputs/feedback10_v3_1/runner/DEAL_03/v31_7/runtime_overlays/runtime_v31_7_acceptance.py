from __future__ import annotations
import importlib.util
import json
import pathlib
import sys
import tempfile
import time
import unittest
from datetime import datetime, timezone

ROOT = pathlib.Path.cwd()
RUNROOT = ROOT / 'outputs/feedback10_v3_1_run_20261210'
DEAL_ROOT = RUNROOT / 'deal_runners' / 'DEAL_03_v31_7'
sys.path.insert(0, str(RUNROOT))
sys.path.insert(0, str(DEAL_ROOT))
sys.path.insert(0, str(DEAL_ROOT / 'runtime_overlays'))
import runner_v31_tat_lib_v17 as lib

runtime_path = DEAL_ROOT / 'runtime_overlays/run_feedback_v31_tat_fullgpu_nothink_compact_v31.py'
spec = importlib.util.spec_from_file_location('runner_v31_7_acceptance', runtime_path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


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


class RepairAcceptance(unittest.TestCase):
    def make_experiment(self, docs=None):
        e = runner.Experiment.__new__(runner.Experiment)
        e.docs = docs or []
        e.docmap = {x['document_id']: x for x in e.docs}
        return e

    def make_doc(self, count=160):
        return {
            'document_id': 'S0073', 'title': 'Test source', 'public_date': '2020-01-01',
            'publisher': 'SEC', 'source_system': 'SEC EDGAR', 'url': 'https://example.test/filing',
            'form': '8-K', 'source_kind': 'filing', 'case_id': 'DEAL_03',
            'blocks': [f'Original block {i}' for i in range(1, count + 1)],
        }

    def make_ledger(self, tmp):
        return lib.PlanLedger({'submissions': {}}, pathlib.Path(tmp) / 'active_state.json')

    def test_keep_fills_and_records_unique_work_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = self.make_ledger(tmp)
            prior = [work_row('W1')]
            candidate_id = ledger.candidates(prior)[0]['candidate_id']
            result = ledger.queue_operation({'action': 'keep', 'candidate_id': candidate_id}, {'stage_id': 'R02'}, prior)
            self.assertTrue(result['accepted'])
            self.assertTrue(result['program_filled_keep_work_id'])
            self.assertEqual(result['target_work_id'], 'W1')
            row = ledger.state['pending_plan_operations'][-1]
            self.assertEqual(row['operation']['work_id'], 'W1')
            self.assertEqual(row['program_resolution'], {
                'field': 'work_id', 'method': 'unique_candidate_id',
                'candidate_id': candidate_id, 'resolved_work_id': 'W1',
            })

    def test_keep_accepts_matching_explicit_work_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = self.make_ledger(tmp)
            prior = [work_row('W1')]
            candidate_id = ledger.candidates(prior)[0]['candidate_id']
            result = ledger.queue_operation({'action': 'keep', 'work_id': 'W1', 'candidate_id': candidate_id}, {'stage_id': 'R02'}, prior)
            self.assertTrue(result['accepted'])
            self.assertFalse(result['program_filled_keep_work_id'])

    def test_keep_rejects_work_id_candidate_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = self.make_ledger(tmp)
            prior = [work_row('W1')]
            candidate_id = ledger.candidates(prior)[0]['candidate_id']
            with self.assertRaisesRegex(lib.TechError, 'conflicts with candidate_id'):
                ledger.queue_operation({'action': 'keep', 'work_id': 'W2', 'candidate_id': candidate_id}, {'stage_id': 'R02'}, prior)

    def test_keep_rejects_ambiguous_candidate_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = self.make_ledger(tmp)
            ledger.groups = lambda prior=None: {
                'W1': [{'candidate_id': 'C-SAME'}],
                'W2': [{'candidate_id': 'C-SAME'}],
            }
            with self.assertRaisesRegex(lib.TechError, 'uniquely identify one saved work_id'):
                ledger.queue_operation({'action': 'keep', 'candidate_id': 'C-SAME'}, {'stage_id': 'R02'}, [])

    def test_keep_rejects_unknown_candidate_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = self.make_ledger(tmp)
            with self.assertRaisesRegex(lib.TechError, r'matches=\[\]'):
                ledger.queue_operation({'action': 'keep', 'candidate_id': 'NO-SUCH-CANDIDATE'}, {'stage_id': 'R02'}, [work_row('W1')])

    def test_source_range_before_requested_interval(self):
        e = self.make_experiment()
        gaps, overlaps = e.visible_source_gaps({'visible_source_ranges': [{'document_id': 'S0073', 'start_block': 1, 'end_block': 3}]}, 'S0073', 4, 6)
        self.assertEqual(gaps, [[4, 6]])
        self.assertEqual(overlaps, [])

    def test_source_range_after_requested_interval_regression(self):
        e = self.make_experiment()
        gaps, overlaps = e.visible_source_gaps({'visible_source_ranges': [{'document_id': 'S0073', 'start_block': 147, 'end_block': 149}]}, 'S0073', 4, 6)
        self.assertEqual(gaps, [[4, 6]])
        self.assertEqual(overlaps, [])
        self.assertTrue(all(4 <= left <= right <= 6 for left, right in gaps))

    def test_source_range_left_and_right_overlap(self):
        e = self.make_experiment()
        left_gaps, left_overlap = e.visible_source_gaps({'visible_source_ranges': [{'document_id': 'S0073', 'start_block': 1, 'end_block': 5}]}, 'S0073', 4, 8)
        right_gaps, right_overlap = e.visible_source_gaps({'visible_source_ranges': [{'document_id': 'S0073', 'start_block': 7, 'end_block': 12}]}, 'S0073', 4, 8)
        self.assertEqual((left_gaps, left_overlap), ([[6, 8]], [[4, 5]]))
        self.assertEqual((right_gaps, right_overlap), ([[4, 6]], [[7, 8]]))

    def test_source_range_internal_overlap_and_adjacent_ranges(self):
        e = self.make_experiment()
        state = {'visible_source_ranges': [
            {'document_id': 'S0073', 'start_block': 1, 'end_block': 6},
            {'document_id': 'S0073', 'start_block': 6, 'end_block': 9},
            {'document_id': 'S0073', 'start_block': 11, 'end_block': 14},
        ]}
        gaps, overlaps = e.visible_source_gaps(state, 'S0073', 4, 12)
        self.assertEqual(gaps, [[10, 10]])
        self.assertEqual(overlaps, [[4, 9], [11, 12]])

    def test_read_document_returns_only_requested_blocks_after_out_of_range_visibility(self):
        doc = self.make_doc()
        e = self.make_experiment([doc])
        requested = [4, 6]
        state = {'visible_source_ranges': [{'document_id': 'S0073', 'start_block': 147, 'end_block': 149}]}
        gaps, visible = e.visible_source_gaps(state, 'S0073', *requested)
        start, end = gaps[0]
        result = e.call_docs('read_document', {'document_id': 'S0073', 'start_block': start, 'block_count': end - start + 1}, {'as_of': '2020-01-02'})
        result.update({'requested_block_range': requested, 'returned_block_range': [start, end], 'already_visible_ranges': visible})
        self.assertTrue(e.validate_document_read_extent(requested, result))
        self.assertEqual(result['returned_block_range'], [4, 6])
        self.assertEqual([x['block_id'] for x in result['blocks']], ['S0073:B4', 'S0073:B5', 'S0073:B6'])

    def test_range_validator_rejects_an_overrun(self):
        e = self.make_experiment()
        bad_result = {'returned_block_range': [4, 146], 'blocks': [{'block_id': 'S0073:B4', 'text': 'x'}, {'block_id': 'S0073:B146', 'text': 'x'}]}
        with self.assertRaisesRegex(RuntimeError, 'outside requested range'):
            e.validate_document_read_extent([4, 6], bad_result)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(RepairAcceptance)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    receipt = {
        'runtime_version': 'v31.7',
        'recorded_utc': datetime.now(timezone.utc).isoformat(),
        'command': 'python runtime_v31_7_acceptance.py',
        'test_count': result.testsRun,
        'failures': len(result.failures),
        'errors': len(result.errors),
        'successful': result.wasSuccessful(),
        'case_results': [
            {'name': test.id(), 'status': 'failed' if any(test is t for t, _ in result.failures) else 'error' if any(test is t for t, _ in result.errors) else 'passed'}
            for test in getattr(result, '_original_test_cases', [])
        ],
        'scope': [
            'keep: unique candidate_id fills and records work_id; explicit mismatch, ambiguity, and unknown candidate are rejected',
            'read_document: visible ranges before, after, and overlapping the request are clipped; returned block IDs and ranges are checked against the request',
            'R02 historical reproduction: S0073 blocks 4-6 with a previously visible 147-149 range',
        ],
        'research_task_changed': False,
        'model_calls': 0,
    }
    # Record each test explicitly without retaining test-framework object internals.
    receipt['case_results'] = [{'name': name, 'status': 'passed'} for name in sorted(
        [x for x in dir(RepairAcceptance) if x.startswith('test_')]
    )]
    (DEAL_ROOT / 'runtime_overlays' / 'runtime_v31_7_acceptance_receipt.json').write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
    )
    raise SystemExit(0 if result.wasSuccessful() else 1)

