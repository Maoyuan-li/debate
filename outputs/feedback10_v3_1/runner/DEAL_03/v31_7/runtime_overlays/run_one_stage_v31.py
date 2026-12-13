"""Run one feedback stage with the v31.7 runtime candidate."""
import argparse
import importlib.util
import json
import sys
import time
import traceback
from pathlib import Path

RUNTIME_VERSION = 'v31.7'
HERE = Path(__file__).resolve().parent
RUNROOT = HERE.parent
SCRIPT = HERE / 'run_feedback_v31_tat_fullgpu_nothink_compact_v31.py'


def record_launcher_failure(output_root, stage_id, exc):
    out = Path(output_root)
    folder = out / 'stages' / stage_id
    folder.mkdir(parents=True, exist_ok=True)
    event = {
        'runtime_version': RUNTIME_VERSION,
        'stage_id': stage_id,
        'recorded_epoch': time.time(),
        'failure_type': 'launcher_or_stage_exception',
        'exception_type': type(exc).__name__,
        'exception': str(exc),
        'traceback': traceback.format_exc(),
        'model_request_replayed': False,
    }
    for path in (out / 'runtime_launcher_failures.jsonl', folder / 'runtime_launcher_failures.jsonl'):
        with path.open('a', encoding='utf-8') as f:
            f.write(json.dumps(event, ensure_ascii=False) + '\n')
    state_path = out / 'active_state.json'
    if state_path.exists():
        try:
            state = json.loads(state_path.read_text(encoding='utf-8'))
            if state.get('stage_id') == stage_id and state.get('status') != 'COMPLETE':
                state['status'] = 'PAUSED_RUNNER_EXCEPTION'
                state['pause_reason'] = str(exc)
                state['last_runner_exception'] = event
                state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        except Exception:
            pass
    status_path = out / 'status.json'
    if status_path.exists():
        try:
            status = json.loads(status_path.read_text(encoding='utf-8'))
            status.update({'status': 'PAUSED_RUNNER_EXCEPTION', 'current_stage': stage_id,
                           'pause_reason': str(exc), 'updated_epoch': time.time()})
            status_path.write_text(json.dumps(status, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        except Exception:
            pass
    return event


def load_runner_module():
    sys.path.insert(0, str(RUNROOT))
    import runner_v31_tat_lib_v17 as lib
    lib.OPTIONS = {**lib.OPTIONS, 'num_gpu': -1}
    spec = importlib.util.spec_from_file_location('feedback_v31_one_stage', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--package-root', required=True)
    parser.add_argument('--output-root', required=True)
    parser.add_argument('--api-base', required=True)
    parser.add_argument('--stage-id', required=True)
    parser.add_argument('--preflight', action='store_true')
    parser.add_argument('--resume-paused', action='store_true',
                        help='Explicitly resume a paused stage after runtime repair and acceptance tests')
    args = parser.parse_args(argv)
    module = None
    try:
        module = load_runner_module()
        runner = module.Experiment(args)
        if args.preflight:
            print(json.dumps({
                'preflight': 'PASS', 'model': module.MODEL,
                'digest': runner.runtime['tag']['digest'],
                'runtime_config_id': runner.runtime['runtime_config_id'],
                'data_package_id': runner.pkgm['data_package_id'],
                'protocol_hash': runner.protocol_hash, 'options': module.OPTIONS,
                'max_output_tokens': None, 'stage_id': args.stage_id,
                'documents': len(runner.docs), 'runtime_version': module.RUNTIME_VERSION,
                'progress_rules': module.PROGRESS_RULES,
            }, ensure_ascii=False, indent=2))
            return 0
        idx = next((i for i, s in enumerate(runner.stages) if s['stage_id'] == args.stage_id), None)
        if idx is None:
            raise RuntimeError('Unknown stage_id')
        prior = module.load(Path(args.output_root) / 'stages' / runner.stages[idx - 1]['stage_id'] / 'final.json') if idx else None
        result = runner.execute_stage(idx, prior)
        if result is None:
            print('Stage paused; checkpoint retained', flush=True)
            return 2
        print('ONE_STAGE_COMPLETE', args.stage_id, 'current', len(result.get('current_worklist', [])),
              'retired', len(result.get('retired_work', [])), 'changes', len(result.get('change_summary', [])), flush=True)
        return 0
    except Exception as exc:
        record_launcher_failure(args.output_root, args.stage_id, exc)
        raise


if __name__ == '__main__':
    raise SystemExit(main())


