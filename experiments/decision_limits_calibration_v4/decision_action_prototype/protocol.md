# Evidence→Action Prototype — Frozen Protocol (round 4721bf5, Task B)

**Status: runnable draft, NOT executed.** No model call has been made. `gold_version = provisional`
(fact statuses are program-assigned from directed evidence removal, pending human adjudication). This file is the
spec the candidate set was generated from; it does not claim any result.

## 1. Question
Does an LLM, given only SEC passages, (a) read each required fact's status correctly, and (b) combine those
statuses into the correct triage **action** under an explicitly stated decision rule? We separate the two so an
error can be localised to extraction vs rule-application.

## 2. Objects (all fixed before generation)
- **Cases (3):** `C_D3_F08` (Capital One & Discover — both operate a consumer credit-card business),
  `C_D5_F05` (Arch Leer franchise lowest-cost & Core low-cost producer), `C_D4_F07` (Spirit D&S primarily USG
  defense & Boeing substantial USG revenue). Each reuses two already-built dev facts from `cal_families_v2`; the
  fact's object / time / scope wording is carried over verbatim, so no new claim is invented here.
- **Decision date** per deal: D3 2023-07-31, D4 2024-01-16, D5 2023-08-06. Only filings on/before it are eligible.
- **Facts:** exactly two necessary facts per case (fact1, fact2), each with a gold chunk that contains a verbatim
  anchor phrase, and a same-company neutral chunk that does not.

## 3. Evidence packs (4 per case) — directed removal
`both` = [gold1, gold2]; `first_only` = [gold1, neutral2]; `second_only` = [neutral1, gold2];
`both_removed` = [neutral1, neutral2]. Removing a fact means swapping its gold chunk for a neutral chunk from the
**same company** (so the only controlled change is the presence of that fact, not the company or form). Each pack is
checked (`directed_removal_checks`): the removed fact's anchor must be absent from the pack body and the kept fact's
anchor present. `removal_ok` is True for all 12 packs. We do **not** manufacture a `contradicted` pack: the real
filings do not contain text that refutes these facts, so fabricating one would mean inventing SEC content. The
`contradicted` branch of the rule is therefore exercised only by the synthetic `oracle_tests.py`, never presented as
a real sample.

## 4. Oracle (program-computed, not advice)
Two rules. **AND**: step passes only if both facts supported. **OR**: at least one supported.
Three-value combine with precedence — AND: contradicted > insufficient > supported; OR: supported > insufficient >
contradicted. Action map: supported→`advance_to_next_review`, contradicted→`do_not_advance_on_this_path`,
insufficient→`gather_more_information`. See `oracle.py`; all 18 synthetic state cells verified in
`oracle_tests.py` (PASS). These are experiment-given triage rules, not investment advice, and the oracle never uses
the real deal outcome as the answer.

## 5. Paired E / O requests (generate-only)
- **E path:** model is given passages + both fact texts + the rule; must report each fact's status, then the action,
  with citations. System/user frozen in `paired_requests.jsonl`.
- **O path:** model is given the two adjudicated statuses directly + the rule; must only apply the rule → action.
  Comparing E vs O isolates extraction error from rule-application error.
- **Matrix:** 3 cases × 4 packs × 2 rules (AND/OR) × 2 paths (E/O) × 2 byte-identical repeats = **96 candidate
  calls**. 48 distinct `full_request_sha256` (each repeated once; repeats are byte-identical by design and share the
  hash). Cap stated ≤96; this is **not** pre-authorised and is **not** stacked onto the old-C 36 rerun — running it
  needs explicit model+budget authorisation (see `../repair/human_review_handoff.md`).
- Model `gpt-6.1-sol`, temperature 0, max_output_tokens 1200, READ endpoint. `executed:false` on every row.

## 6. Metrics (`metrics.py`, 6, explicit denominators)
fact_extraction_error (per fact, E) · action_rule_inconsistency_selfstatus (action vs oracle on the model's own
reported statuses, E) · end_to_end_action_error_E (action vs oracle on adjudicated statuses, E) ·
o_path_action_error (O) · rule_response_should_change / shouldnt_change (paired AND↔OR on cells where the oracle
action does/doesn't change: 6 change / 3 same of the 9 state combos) · repeat_instability_mixed (repeats reported as
mixed, never majority-voted). This round there are no model outputs, so `compute()` is exercised only on a labelled
synthetic record.

## 7. Demo & negative control (required)
Facts fixed (supported, insufficient): AND→`gather_more_information`, OR→`advance_to_next_review` (action changes
with the rule). Negative control, facts fixed (supported, supported): AND and OR both →`advance_to_next_review` (no
change). Both verified in `oracle_tests_result.json`.

## 8. Scope / honesty guards
3 deals, all development material — no held-out set, no generalisation or power claim. `model_raw_outputs/` is empty
on purpose (`README.txt` says why). No v0.2–v0.6 / v2 / v3 data is touched. Nothing here is executed; all numbers
above are structural counts of the generated candidate set, not experimental results.
