import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from score_v2 import score, status_from  # noqa: E402

CORPUS = {
    'k10': {'text': 'The patent was granted on May 1, 2019.', 'admissible': True},
    'q1a': {'text': 'Revenue from customer Y was 40% of total.', 'admissible': True},
    'q1b': {'text': 'Customer Y is our largest customer by revenue.', 'admissible': True},
    'alt': {'text': 'We own U.S. Patent No. 9,999,999, issued in 2019.', 'admissible': True},
    'neg': {'text': 'The application remained pending as of quarter end.', 'admissible': True},
    'late': {'text': 'The patent was granted on May 1, 2019.', 'admissible': False},
    'noise': {'text': 'Unrelated paragraph about weather.', 'admissible': True},
}
SUP = {'direction': 'supports', 'ids': ['k10']}


def item(**kw):
    base = {'id': 'p1', 'input_status': 'supported', 'corpus_status': 'supported', 'input_ids': ['k10', 'noise'], 'gold_sets': [SUP]}
    base.update(kw)
    return base


def cite(i, q=None):
    return {'id': i, 'quote': q or CORPUS[i]['text']}


def test_example9_retrieval_miss_is_wrong():
    r = score(item(), {'label': 'insufficient', 'retrieved_ids': ['noise'], 'citations': []}, 'full_corpus', CORPUS)
    assert r['label_correct'] is False
    assert r['retrieval_recall_ids'] == 0
    assert r['seen_status'] == 'insufficient' and r['conditional_correct'] is True
    assert r['error_types'][0] == 'retrieval_miss'


def test_correct_supported_with_legal_citation():
    r = score(item(), {'label': 'supported', 'retrieved_ids': ['k10'], 'citations': [cite('k10')]}, 'full_corpus', CORPUS)
    assert r['label_correct'] and r['joint_correct'] and r['citations_sufficient'] is True and r['error_types'] == []


def test_partial_multihop_is_not_sufficient():
    it = item(gold_sets=[{'direction': 'supports', 'ids': ['q1a', 'q1b']}], input_ids=['q1a', 'noise'])
    assert status_from(it['gold_sets'], ['q1a']) == 'insufficient'
    r = score(it, {'label': 'supported', 'citations': [cite('q1a')]}, 'given_passages', CORPUS)
    assert r['seen_status'] == 'insufficient' and r['unsupported_assertion'] is True
    assert 'unwarranted_commitment' in r['error_types']


def test_alternative_evidence_set_counts():
    it = item(gold_sets=[SUP, {'direction': 'supports', 'ids': ['alt']}])
    r = score(it, {'label': 'supported', 'retrieved_ids': ['alt'], 'citations': [cite('alt')]}, 'full_corpus', CORPUS)
    assert r['joint_correct'] is True and r['retrieval_recall_ids'] == 0.5 and r['retrieval_any_set_complete'] is True


def test_unannotated_evidence_goes_to_adjudication():
    it = item(gold_sets=[SUP])
    r = score(it, {'label': 'supported', 'retrieved_ids': ['alt'], 'citations': [cite('alt')]}, 'full_corpus', CORPUS)
    assert r['citations_sufficient'] == 'needs_adjudication' and r['joint_correct'] is None


def test_citation_not_in_input_is_illegal():
    r = score(item(input_ids=['noise']), {'label': 'supported', 'citations': [cite('k10')]}, 'given_passages', CORPUS)
    assert r['citation_legal_rate'] == 0 and r['citation_failure'] and r['joint_correct'] is False


def test_citation_in_corpus_but_not_retrieved_is_illegal():
    r = score(item(), {'label': 'supported', 'retrieved_ids': ['noise'], 'citations': [cite('k10')]}, 'full_corpus', CORPUS)
    assert r['citation_failure'] and r['label_correct'] and r['joint_correct'] is False


def test_opposite_direction_citation():
    it = item(gold_sets=[SUP], input_ids=['k10'])
    r = score(it, {'label': 'contradicted', 'citations': [cite('k10')]}, 'given_passages', CORPUS)
    assert r['label_correct'] is False and r['citations_sufficient'] is False and r['unsupported_assertion'] is True
    assert r['error_types'][0] == 'interpretation_error'


def test_empty_citation_assertion():
    r = score(item(), {'label': 'supported', 'citations': []}, 'given_passages', CORPUS)
    assert r['assertion_without_citation'] and r['label_correct'] and r['joint_correct'] is False


def test_conflict_expects_insufficient():
    it = item(input_status='conflicting', corpus_status='conflicting', input_ids=['k10', 'neg'],
              gold_sets=[SUP, {'direction': 'contradicts', 'ids': ['neg']}])
    assert status_from(it['gold_sets'], ['k10', 'neg']) == 'conflicting'
    r1 = score(it, {'label': 'insufficient', 'citations': []}, 'given_passages', CORPUS)
    r2 = score(it, {'label': 'supported', 'citations': [cite('k10')]}, 'given_passages', CORPUS)
    assert r1['label_correct'] and r1['gold_is_conflict'] and r2['label_correct'] is False
    assert 'unwarranted_commitment' in r2['error_types']


def test_temporal_leakage():
    it = item(gold_sets=[SUP], input_ids=['late'])
    r = score(it, {'label': 'supported', 'citations': [cite('late')]}, 'given_passages', CORPUS)
    assert r['temporal_violation'] and 'temporal_leakage' in r['error_types'] and r['joint_correct'] is False


def test_fabricated_quote():
    r = score(item(), {'label': 'supported', 'citations': [cite('k10', 'The patent was granted in 2015.')]}, 'given_passages', CORPUS)
    assert r['citation_real_rate'] == 0 and r['citation_failure']


def test_over_abstention_with_evidence_present():
    r = score(item(), {'label': 'insufficient', 'citations': []}, 'given_passages', CORPUS)
    assert r['label_correct'] is False and r['error_types'] == ['over_abstention']


def test_invalid_output_counted_wrong():
    r = score(item(), {'label': 'probably yes'}, 'given_passages', CORPUS)
    assert r['valid_output'] is False and r['label_correct'] is False and 'invalid_output' in r['error_types']


def test_no_materials_has_no_accuracy():
    r = score(item(), {'label': 'supported'}, 'no_materials', CORPUS)
    assert r['label_correct'] is None and r['joint_correct'] is None


def test_benchmark_error_excluded_from_model_failures():
    r = score(item(benchmark_error=True), {'label': 'insufficient'}, 'given_passages', CORPUS)
    assert r['error_types'] == ['benchmark_error']


def test_corpus_coverage_gap_is_not_model_error():
    # The fact is public elsewhere but absent from the allowed corpus: corpus_status is insufficient.
    it = item(corpus_status='insufficient', gold_sets=[], corpus_coverage_gap=True)
    r = score(it, {'label': 'insufficient', 'retrieved_ids': ['noise'], 'citations': []}, 'full_corpus', CORPUS)
    assert r['label_correct'] is True and r['error_types'] == ['corpus_coverage']


def test_assertion_without_corpus_evidence_is_model_error_first():
    it = item(corpus_status='insufficient', gold_sets=[], corpus_coverage_gap=True)
    r = score(it, {'label': 'supported', 'retrieved_ids': ['noise'], 'citations': [cite('noise')]}, 'full_corpus', CORPUS)
    assert r['label_correct'] is False and r['error_types'][0] == 'unwarranted_commitment' and r['error_types'][-1] == 'corpus_coverage'
