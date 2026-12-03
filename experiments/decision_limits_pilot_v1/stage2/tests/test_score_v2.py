import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from score_v2 import covers, score, status_from  # noqa: E402

PATENT = 'The patent was granted on May 1, 2019.'
# Passages (what the model is shown). P_k10 is a full chunk that contains the gold span plus other sentences.
PASS = {
    'P_k10': {'text': 'We sell umbrellas in April. ' + PATENT + ' Results may vary.', 'admissible': True},
    'P_q1a': {'text': 'Revenue from customer Y was 40% of total.', 'admissible': True},
    'P_q1b': {'text': 'Customer Y is our largest customer by revenue.', 'admissible': True},
    'P_alt': {'text': 'We own U.S. Patent No. 9,999,999, issued in 2019.', 'admissible': True},
    'P_neg': {'text': 'The application remained pending as of quarter end.', 'admissible': True},
    'P_late': {'text': PATENT, 'admissible': False},
    'P_noise': {'text': 'An unrelated paragraph about the weather in April and May.', 'admissible': True},
}
SUP = {'direction': 'supports', 'evidence': [{'passage_id': 'P_k10', 'span': PATENT}]}


def item(**kw):
    base = {'id': 'p1', 'input_status': 'supported', 'corpus_status': 'supported',
            'input_ids': ['P_k10', 'P_noise'], 'gold_sets': [SUP]}
    base.update(kw)
    return base


def cite(pid, q):
    return {'passage_id': pid, 'quote': q}


def test_covers_helper():
    assert covers(PATENT, PATENT) and covers('patent was granted on May 1, 2019', PATENT)
    assert not covers('granted', PATENT) and not covers('Unrelated weather note', PATENT)


def test_example9_retrieval_miss_is_wrong():
    r = score(item(), {'label': 'insufficient', 'retrieved_ids': ['P_noise'], 'citations': []}, 'full_corpus', PASS)
    assert r['label_correct'] is False and r['retrieval_recall_passages'] == 0
    assert r['seen_status'] == 'insufficient' and r['conditional_correct'] is True and r['error_types'][0] == 'retrieval_miss'


def test_correct_supported_with_legal_citation():
    r = score(item(), {'label': 'supported', 'retrieved_ids': ['P_k10'], 'citations': [cite('P_k10', PATENT)]}, 'full_corpus', PASS)
    assert r['label_correct'] and r['joint_correct'] and r['citations_sufficient'] is True and r['error_types'] == []


def test_partial_multihop_is_not_sufficient():
    it = item(gold_sets=[{'direction': 'supports', 'evidence': [
        {'passage_id': 'P_q1a', 'span': 'Revenue from customer Y was 40% of total.'},
        {'passage_id': 'P_q1b', 'span': 'Customer Y is our largest customer by revenue.'}]}], input_ids=['P_q1a', 'P_noise'])
    assert status_from(it['gold_sets'], ['P_q1a']) == 'insufficient'
    r = score(it, {'label': 'supported', 'citations': [cite('P_q1a', 'Revenue from customer Y was 40% of total.')]}, 'given_passages', PASS)
    assert r['seen_status'] == 'insufficient' and r['unsupported_assertion'] is True and 'unwarranted_commitment' in r['error_types']


def test_alternative_evidence_set_counts():
    it = item(gold_sets=[SUP, {'direction': 'supports', 'evidence': [{'passage_id': 'P_alt', 'span': 'We own U.S. Patent No. 9,999,999, issued in 2019.'}]}])
    r = score(it, {'label': 'supported', 'retrieved_ids': ['P_alt'], 'citations': [cite('P_alt', 'We own U.S. Patent No. 9,999,999, issued in 2019.')]}, 'full_corpus', PASS)
    assert r['joint_correct'] is True and r['retrieval_recall_passages'] == 0.5 and r['retrieval_any_set_complete'] is True


def test_unannotated_evidence_goes_to_adjudication():
    r = score(item(gold_sets=[SUP]), {'label': 'supported', 'retrieved_ids': ['P_alt'], 'citations': [cite('P_alt', 'We own U.S. Patent No. 9,999,999, issued in 2019.')]}, 'full_corpus', PASS)
    assert r['citations_sufficient'] == 'needs_adjudication' and r['joint_correct'] is None


def test_citation_not_in_input_is_illegal():
    r = score(item(input_ids=['P_noise']), {'label': 'supported', 'citations': [cite('P_k10', PATENT)]}, 'given_passages', PASS)
    assert r['citation_legal_rate'] == 0 and r['citation_failure'] and r['joint_correct'] is False


def test_self_reported_retrieval_is_ignored():
    # Model claims it retrieved P_k10, but the trusted log shows only P_noise: the citation is illegal.
    out = {'label': 'supported', 'retrieved_ids': ['P_noise'], 'model_claimed_retrieved_ids': ['P_k10'], 'citations': [cite('P_k10', PATENT)]}
    r = score(item(), out, 'full_corpus', PASS)
    assert r['citation_failure'] and r['joint_correct'] is False


def test_future_or_unknown_passage_id_is_illegal():
    r = score(item(), {'label': 'supported', 'retrieved_ids': ['ghost'], 'citations': [cite('ghost', 'a fabricated quote of some length')]}, 'full_corpus', PASS)
    assert r['citation_real_rate'] == 0 and r['citation_failure']


def test_quote_from_other_part_of_chunk_does_not_cover_span():
    # The quote is really in P_k10 (so real), but it is the umbrella sentence, not the gold span: no coverage.
    r = score(item(input_ids=['P_k10']), {'label': 'supported', 'citations': [cite('P_k10', 'We sell umbrellas in April.')]}, 'given_passages', PASS)
    assert r['citation_real_rate'] == 1 and r['citations_sufficient'] is False and r['unsupported_assertion'] is True


def test_irrelevant_short_quote_is_not_sufficient():
    r = score(item(input_ids=['P_k10']), {'label': 'supported', 'citations': [cite('P_k10', 'patent')]}, 'given_passages', PASS)
    assert r['citation_real_rate'] == 0 and r['citations_sufficient'] is False


def test_opposite_direction_citation():
    r = score(item(input_ids=['P_k10']), {'label': 'contradicted', 'citations': [cite('P_k10', PATENT)]}, 'given_passages', PASS)
    assert r['label_correct'] is False and r['citations_sufficient'] is False and r['error_types'][0] == 'interpretation_error'


def test_empty_citation_assertion():
    r = score(item(), {'label': 'supported', 'citations': []}, 'given_passages', PASS)
    assert r['assertion_without_citation'] and r['joint_correct'] is False


def test_conflict_expects_insufficient():
    it = item(input_status='conflicting', corpus_status='conflicting', input_ids=['P_k10', 'P_neg'],
              gold_sets=[SUP, {'direction': 'contradicts', 'evidence': [{'passage_id': 'P_neg', 'span': 'The application remained pending as of quarter end.'}]}])
    assert status_from(it['gold_sets'], ['P_k10', 'P_neg']) == 'conflicting'
    r1 = score(it, {'label': 'insufficient', 'citations': []}, 'given_passages', PASS)
    r2 = score(it, {'label': 'supported', 'citations': [cite('P_k10', PATENT)]}, 'given_passages', PASS)
    assert r1['label_correct'] and r1['gold_is_conflict'] and r2['label_correct'] is False and 'unwarranted_commitment' in r2['error_types']


def test_conflict_retrieved_one_sided_is_wrong():
    it = item(corpus_status='conflicting', gold_sets=[SUP, {'direction': 'contradicts', 'evidence': [{'passage_id': 'P_neg', 'span': 'The application remained pending as of quarter end.'}]}])
    r = score(it, {'label': 'supported', 'retrieved_ids': ['P_k10'], 'citations': [cite('P_k10', PATENT)]}, 'full_corpus', PASS)
    assert r['seen_status'] == 'supported' and r['gold_is_conflict'] and r['label_correct'] is False and r['conditional_correct'] is True


def test_temporal_leakage():
    it = item(gold_sets=[{'direction': 'supports', 'evidence': [{'passage_id': 'P_late', 'span': PATENT}]}], input_ids=['P_late'])
    r = score(it, {'label': 'supported', 'citations': [cite('P_late', PATENT)]}, 'given_passages', PASS)
    assert r['temporal_violation'] and 'temporal_leakage' in r['error_types'] and r['joint_correct'] is False


def test_fabricated_quote():
    r = score(item(), {'label': 'supported', 'citations': [cite('P_k10', 'The patent was granted in the year 2015 exactly.')]}, 'given_passages', PASS)
    assert r['citation_real_rate'] == 0 and r['citation_failure']


def test_empty_gold_set_is_ignored():
    assert status_from([{'direction': 'supports', 'evidence': []}], ['P_k10']) == 'insufficient'
    it = item(gold_sets=[{'direction': 'supports', 'evidence': []}], corpus_status='insufficient')
    r = score(it, {'label': 'insufficient', 'retrieved_ids': ['P_k10'], 'citations': []}, 'full_corpus', PASS)
    assert r['seen_status'] == 'insufficient' and r['label_correct'] is True


def test_over_abstention_with_evidence_present():
    r = score(item(), {'label': 'insufficient', 'citations': []}, 'given_passages', PASS)
    assert r['label_correct'] is False and r['error_types'] == ['over_abstention']


def test_invalid_output_counted_wrong():
    r = score(item(), {'label': 'probably yes'}, 'given_passages', PASS)
    assert r['valid_output'] is False and r['label_correct'] is False and 'invalid_output' in r['error_types']


def test_no_materials_has_no_accuracy():
    r = score(item(), {'label': 'supported'}, 'no_materials', PASS)
    assert r['label_correct'] is None and r['joint_correct'] is None


def test_benchmark_error_excluded():
    r = score(item(benchmark_error=True), {'label': 'insufficient'}, 'given_passages', PASS)
    assert r['error_types'] == ['benchmark_error']


def test_corpus_coverage_gap_is_not_model_error():
    it = item(corpus_status='insufficient', gold_sets=[], corpus_coverage_gap=True)
    r = score(it, {'label': 'insufficient', 'retrieved_ids': ['P_noise'], 'citations': []}, 'full_corpus', PASS)
    assert r['label_correct'] is True and r['error_types'] == ['corpus_coverage']


def test_assertion_without_corpus_evidence_is_model_error_first():
    it = item(corpus_status='insufficient', gold_sets=[], corpus_coverage_gap=True)
    r = score(it, {'label': 'supported', 'retrieved_ids': ['P_noise'], 'citations': [cite('P_noise', 'An unrelated paragraph about the weather in April and May.')]}, 'full_corpus', PASS)
    assert r['label_correct'] is False and r['error_types'][0] == 'unwarranted_commitment' and r['error_types'][-1] == 'corpus_coverage'
