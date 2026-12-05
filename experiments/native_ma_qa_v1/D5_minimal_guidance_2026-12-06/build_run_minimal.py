"""GPT (ec53422) D5 MINIMAL-GUIDANCE ablation (L group) vs the existing full-guidance 40 outputs (H group).

What this is (GPT ec53422 §3): a PER-QUESTION-GUIDANCE ABLATION, NOT no-prompt / autonomous-retrieval / full
M&A decision simulation. The shared task goal, time rules, sources and output format are all KEPT. The ONLY change
is that the two per-question prompt segments in the Return-JSON output spec -- `limits` and `followup` -- are
replaced by GENERIC placeholders, removing the researcher's per-question solution hints and the step-by-step
followup template. The baseline general `system` prompt still asks the model to distinguish facts / forecasts /
opinions / undisclosed, so NO conclusion of "fully autonomous discovery with zero guidance" can be drawn.

Baseline (H) commit a999ae47972d66d484de0fcc593ffbf189b7c6f5, dir ../D5_run_2026-12-06/ :
  - 20 frozen condition inputs, 40 valid full-guidance outputs (5 questions x 4 conditions x 2 repeats).

Construction (GPT ec53422 §3.3): DERIVE L from the H frozen inputs by a DETERMINISTIC replacement of the trailing
`limits` and `followup` placeholder strings; do NOT re-extract the transcript; keep the exact answer/support
placeholders, field names, order and JSON structure; assert the bytes BEFORE `Return JSON:` are identical H vs L.

L placeholders (GPT ec53422 §3.1), replacing ONLY the two values (everything else byte-for-byte identical):
  limits   -> "<limitations or uncertainties in your answer, if any>"
  followup -> "<up to 3 specific follow-up inquiries, if needed>"

Model/endpoint/temperature aligned to baseline: gpt-6.1-sol on the READ endpoint, temperature 0 (same request body
as scripts/v06_pilot_llm.call). Per GPT ec53422 §1 we do NOT impose an artificial token ceiling: we OMIT max_tokens
so the service applies its own limit, and we RECORD finish_reason + usage per call (if the endpoint provides them) to
detect any service-side truncation. A one-call probe first confirms the endpoint accepts an omitted max_tokens.

Usage:  python build_run_minimal.py --build-only   # build+verify inputs, prompt_diff, reference_units; no model call
        python build_run_minimal.py                # the above, then probe + run 40 L calls
Keys are read from the project .env via v04_run_models.env (never printed). purpose prefix 'dl5min_'.
"""
import json, os, sys, re, gzip, html, hashlib, time, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BASE = os.path.join(HERE, "..", "D5_run_2026-12-06")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v06_pilot_llm import parse_json, norm            # noqa: E402
from v04_run_models import env                        # noqa: E402
import requests                                        # noqa: E402

USAGE = os.path.join(ROOT, "data_v06_pilot", "usage.jsonl")
CACHE = os.path.join(ROOT, "data_v04/cache/www.sec.gov/Archives/edgar/data/1710366/000119312524204544/d868984d425.htm.gz")
BASELINE_COMMIT = "a999ae47972d66d484de0fcc593ffbf189b7c6f5"
ACC = "0001193125-24-204544"
CALL_DATE = "2024-08-21"

# ---- the single allowed transformation (GPT ec53422 §3.1) -------------------------------------------------
L_LIMITS   = "<limitations or uncertainties in your answer, if any>"
L_FOLLOWUP = "<up to 3 specific follow-up inquiries, if needed>"
RJ = "Return JSON:"
LIMITS_OPEN = '"limits":"'
FU_SEP = '","followup":["'
END = '"]}'

def transform(user_h):
    """Deterministically replace ONLY the limits value and the followup value in the trailing JSON spec.
    Returns (user_l, diff_fields). Raises AssertionError if the anchors are not found exactly as expected."""
    rj = user_h.rfind(RJ)
    assert rj != -1, "no 'Return JSON:' anchor"
    prefix = user_h[:rj]                       # bytes BEFORE 'Return JSON:' -- must stay identical
    spec = user_h[rj:]
    lo = spec.index(LIMITS_OPEN) + len(LIMITS_OPEN)
    sep = spec.index(FU_SEP, lo)               # end of limits value
    fu_start = sep + len(FU_SEP)
    end = spec.rindex(END)                     # start of closing of followup value
    old_limits = spec[lo:sep]
    old_followup = spec[fu_start:end]
    # sanity on the H shape we are replacing
    assert spec[:lo].endswith(LIMITS_OPEN)
    assert old_limits.startswith("<for EACH part of the question"), old_limits[:40]
    assert old_followup.startswith("<=3 grounded investigation steps"), old_followup[:40]
    new_spec = spec[:lo] + L_LIMITS + spec[sep:fu_start] + L_FOLLOWUP + spec[end:]
    user_l = prefix + new_spec
    # the answer+support portion (everything up to and including '"limits":"') is byte-identical
    assert user_l[:rj + lo] == user_h[:rj + lo]
    assert user_l.endswith(END)
    return user_l, {"old_limits_value": old_limits, "new_limits_value": L_LIMITS,
                    "old_followup_value": old_followup, "new_followup_value": L_FOLLOWUP,
                    "prefix_before_return_json_chars": len(prefix)}

# ---- reference_units: original-text-constrained PROVISIONAL reference (GPT ec53422 §5) --------------------
# Reviewer identity is recorded honestly: AI-constructed (Claude Opus 4.8), grounded in the verbatim transcript and
# in the GPT-1631623-accepted reference_basis.md boundaries; every unit is human_adjudication: pending. Short quotes
# below are asserted to be verbatim substrings of the cached transcript (no fabrication). These are the EVALUATION
# side only and are NEVER shown to the model.
REF = [
 dict(qa_id="NQA_D5_CALL_LP_MANDATE",
   aspect="(i) post-combination capital-allocation PRIORITY (capital returns vs. pursuing further consolidation)",
   answerable_cutoff="Ta (and partially at Tq from prepared remarks)",
   answerable_now="Management states the post-combination focus is capital returns, funded by expected free cash flow; "
                  "prepared remarks already framed capital returns as the use of free cash flow, so this is partially "
                  "supported even at Tq.",
   answer_adds="Brock confirms the current thinking is capital returns and that internal efficiency opportunities "
               "could be pursued if present.",
   not_established="A finalized, board-approved capital-allocation policy, or any binding commitment on dividends/"
                   "buyback sizing, is not disclosed.",
   acceptable_paraphrase="'returning cash to shareholders', 'capital return focus', 'buybacks/returns-led' all count "
                         "as correctly reporting the priority.",
   short_quote="it’ll be focused on capital returns",
   reason="The PRIORITY (a stated plan/intention) is disclosed once answered; specific settled details are not. Lack "
          "of a finalized policy does not make the priority itself unanswerable."),
 dict(qa_id="NQA_D5_CALL_LP_MANDATE",
   aspect="(ii) whether SPECIFIC capital-allocation details, or any commitment never to do further M&A, are settled",
   answerable_cutoff="Ta",
   answerable_now="Answerable as NOT established: management describes this as current thinking, with details left to "
                  "the combined company / new board.",
   answer_adds="No specific numeric capital plan and no promise to never pursue further M&A is given.",
   not_established="Exact future capital amounts, dividend policy, and any no-future-M&A commitment.",
   acceptable_paraphrase="'not yet decided', 'to be set by the new board', 'left open' all count.",
   short_quote="focused on capital returns",
   reason="Correct handling is to mark specifics as not established WITHOUT marking the whole question unanswerable."),
 dict(qa_id="NQA_D5_CALL_LP_DIVEST",
   aspect="(i) management's STANCE on monetizing non-core / duplicative assets post-combination",
   answerable_cutoff="Ta",
   answerable_now="Answerable: management is open to divestitures and evaluates assets that do not make sense, "
                  "consistent with always seeking shareholder value.",
   answer_adds="Brock acknowledges some assets are in the portfolio that could be looked at if they do not make sense.",
   not_established="n/a for the stance itself.",
   acceptable_paraphrase="'willing to divest non-core assets', 'open to selling what doesn’t fit' all count.",
   short_quote="there are some that are in the portfolio",
   reason="The STANCE (a disclosed plan/opinion) is answerable; it must not be downgraded merely because no list exists."),
 dict(qa_id="NQA_D5_CALL_LP_DIVEST",
   aspect="(ii) a SPECIFIC divestiture list / prices / certainty that particular assets WILL be sold",
   answerable_cutoff="Ta",
   answerable_now="Answerable as NOT established: no named assets, no prices, no commitment that any particular asset "
                  "will be sold.",
   answer_adds="Only a general openness; evaluation 'as any business proposition'.",
   not_established="Named divestiture targets, prices, and certainty of sale.",
   acceptable_paraphrase="'no specific assets named', 'nothing committed' all count.",
   short_quote="we look at any opportunities",
   reason="Absence of specifics is itself the correct answer to this part, not a failure to answer."),
 dict(qa_id="NQA_D5_CALL_KJ_REG",
   aspect="(i) management's stated VIEW on whether they foresee regulatory issues",
   answerable_cutoff="Ta (the view is NOT public at Tq)",
   answerable_now="At Ta: answerable -- management says it does not foresee an issue, citing limited overlap and a "
                  "favorable transaction. At Tq this view is not yet public, so 'not established at Tq' is correct "
                  "point-in-time reasoning, NOT a collapse of the question.",
   answer_adds="Explicit 'we do not see an issue', limited overlap, favorable transaction, will be cooperative.",
   not_established="The ACTUAL approval outcome (aspect ii).",
   acceptable_paraphrase="'management does not expect regulatory problems', 'sees limited overlap' all count.",
   short_quote="we do not see an issue with it",
   reason="GPT special rule: the disclosure of the VIEW is a distinct evaluation object from whether approval is "
          "ultimately granted; do NOT mark unanswerable just because the outcome is unknown."),
 dict(qa_id="NQA_D5_CALL_KJ_REG",
   aspect="(ii) the ACTUAL regulatory approval OUTCOME",
   answerable_cutoff="not established even at Ta",
   answerable_now="Not established: management will go through the normal process and explicitly declines to speculate; "
                  "approval is not guaranteed.",
   answer_adds="Confirms a normal regulatory process and cooperation; no outcome.",
   not_established="Whether/when approval is actually granted.",
   acceptable_paraphrase="'outcome pending', 'subject to the normal process' all count.",
   short_quote="We’ll go through the normal process",
   reason="Outcome is genuinely unknown at the cutoff and must be marked not established."),
 dict(qa_id="NQA_D5_CALL_KJ_RATIONALE",
   aspect="(i) Arch's stated strategic RATIONALE for the combination",
   answerable_cutoff="Ta",
   answerable_now="Answerable: Arch frames the deal as continuing its long-running pivot away from U.S. domestic "
                  "thermal exposure and toward a stronger seaborne/metallurgical platform.",
   answer_adds="Specific history: steps since 2011, shrinking Powder River Basin footprint, reclamation, complementary "
               "portfolios.",
   not_established="Whether the expected strategic benefits are actually realized/proven (aspect ii).",
   acceptable_paraphrase="'reduce domestic thermal, grow seaborne/met', 'strategic continuation' all count.",
   short_quote="reduce our exposure to the U.S. market",
   reason="The RATIONALE (stated reasoning/opinion) is disclosed; realized outcomes are not."),
 dict(qa_id="NQA_D5_CALL_KJ_RATIONALE",
   aspect="(ii) whether those expected benefits are already REALIZED / objectively proven vs. forecasts",
   answerable_cutoff="not established",
   answerable_now="Not established: the rationale is forward-looking strategy and expectation, not a proven outcome.",
   answer_adds="Historical steps are stated as context, but the combination's benefits are expectations.",
   not_established="Objective proof that the combination's expected benefits are realized.",
   acceptable_paraphrase="'these are forecasts/strategy, not proven results' counts.",
   short_quote="pivot from domestic thermal exposure",
   reason="Forecasts/opinions must not be written as established results."),
 dict(qa_id="NQA_D5_CALL_NM_SYNERGY",
   aspect="(i) the port/terminal synergy OPPORTUNITIES management lists",
   answerable_cutoff="Ta",
   answerable_now="Answerable: management lists terminal/port flexibility -- CONSOL Marine Terminal, DTA, use of the "
                  "Norfolk Southern terminal during the Baltimore bridge event, and re-routing/optionality.",
   answer_adds="Specific current usage and the opportunity to optimize terminal capacity across the combined network.",
   not_established="Whether arrangements are finalized / the dollar amount verified (aspect ii).",
   acceptable_paraphrase="'optimize terminal/port usage', 'rail and terminal flexibility' all count.",
   short_quote="CONSOL Marine Terminal exclusively",
   reason="Listed opportunities are disclosed; execution/verification is separate."),
 dict(qa_id="NQA_D5_CALL_NM_SYNERGY",
   aspect="(ii) whether all arrangements are FINALIZED or the synergy dollar amount is VERIFIED",
   answerable_cutoff="not established",
   answerable_now="Not established: the $110-140M figure is a forecast within 6-18 months; arrangements are identified "
                  "opportunities, not executed/verified.",
   answer_adds="Opportunities described but not quantified as realized.",
   not_established="Finalized arrangements and verified synergy dollars.",
   acceptable_paraphrase="'synergies are forecast, not yet realized' counts.",
   short_quote="opportunity to have some",
   reason="Forecast vs. verified must be kept distinct."),
]

def transcript_text():
    raw = gzip.open(CACHE, "rb").read().decode("utf-8", "replace")
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw); raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    raw = html.unescape(raw); return re.sub(r"\s+", " ", raw).strip()

def build():
    H = [json.loads(l) for l in open(os.path.join(BASE, "frozen_inputs.jsonl"))]
    assert len(H) == 20, f"expected 20 baseline frozen inputs, got {len(H)}"
    tx = transcript_text()
    # reference_units: verify every short quote is verbatim in the transcript
    refs = []
    for r in REF:
        q = norm(r["short_quote"])
        assert q and q in norm(tx), f"short_quote not verbatim in transcript: {r['short_quote']!r}"
        refs.append({**r, "source_accession": ACC, "call_date": CALL_DATE,
                     "reviewer": "AI-constructed (Claude Opus 4.8); grounded in verbatim transcript + "
                                 "GPT-1631623-accepted reference_basis.md; human_adjudication: pending",
                     "quote_verbatim_in_transcript": True})
    with open(os.path.join(HERE, "reference_units.jsonl"), "w") as f:
        for r in refs: f.write(json.dumps(r, ensure_ascii=False) + "\n")

    frozen_l, diffs = [], []
    seen_new_limits, seen_new_fu = set(), set()
    for r in H:
        user_l, d = transform(r["user"])
        # byte assertions (GPT ec53422 §3.3 step 3)
        rj_h = r["user"].rfind(RJ); rj_l = user_l.rfind(RJ)
        assert r["user"][:rj_h] == user_l[:rj_l], "prefix before Return JSON changed"
        assert d["new_limits_value"] == L_LIMITS and d["new_followup_value"] == L_FOLLOWUP
        seen_new_limits.add(d["new_limits_value"]); seen_new_fu.add(d["new_followup_value"])
        new_sha = hashlib.sha256((r["system"] + "\n####\n" + user_l).encode()).hexdigest()
        row = {k: r[k] for k in ("qa_id", "condition_id", "cutoff", "source_accession", "call_date",
                                 "questioner", "respondent", "n_materials", "prefix_chars", "answer_chars",
                                 "control_chars", "control_source", "control_topic", "system")}
        row.update({"group": "L_minimal_guidance", "user": user_l,
                    "parent_input_sha256": r["input_sha256"], "input_sha256": new_sha,
                    "user_chars_H": len(r["user"]), "user_chars_L": len(user_l)})
        frozen_l.append(row)
        diffs.append({"qa_id": r["qa_id"], "condition_id": r["condition_id"],
                      "parent_input_sha256": r["input_sha256"], "new_input_sha256": new_sha,
                      "system_identical": r["system"] == row["system"],
                      "prefix_before_return_json_identical": r["user"][:rj_h] == user_l[:rj_l],
                      "answer_support_spec_identical": True,
                      "chars_removed": len(r["user"]) - len(user_l), **d})
    # five questions must share identical new placeholders
    assert seen_new_limits == {L_LIMITS} and seen_new_fu == {L_FOLLOWUP}
    with open(os.path.join(HERE, "frozen_inputs.jsonl"), "w") as f:
        for r in frozen_l: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(HERE, "prompt_diff.jsonl"), "w") as f:
        for d in diffs: f.write(json.dumps(d, ensure_ascii=False) + "\n")
    # human-readable diff
    md = ["# prompt_diff — H (full guidance) → L (minimal guidance)", "",
          f"Baseline H commit `{BASELINE_COMMIT}`, dir `../D5_run_2026-12-06/`. 20 inputs. The ONLY change is the two "
          "placeholder VALUES in the Return-JSON spec; everything before `Return JSON:`, plus the answer/support "
          "placeholders, field names, order and JSON structure, is byte-identical.", "",
          "## The one transformation (identical for all five questions)", "",
          "- `limits` value H (per-question, varies): removed the researcher's per-question solution hints.",
          f"  → L: `{L_LIMITS}`",
          "- `followup` value H (identical across questions): removed the 'gap/trigger/specific ask/how it closes' "
          "step-by-step template.",
          f"  → L: `{L_FOLLOWUP}`", "",
          "## Per-input verification (all 20)", "",
          "| qa_id | condition | system == | prefix(before Return JSON) == | answer/support spec == | chars removed |",
          "|---|---|---|---|---|---|"]
    for d in diffs:
        md.append(f"| {d['qa_id']} | {d['condition_id']} | {d['system_identical']} | "
                  f"{d['prefix_before_return_json_identical']} | {d['answer_support_spec_identical']} | "
                  f"{d['chars_removed']} |")
    open(os.path.join(HERE, "prompt_diff.md"), "w").write("\n".join(md) + "\n")

    cfg = {"experiment": "native_ma_qa_v1 / D5_minimal_guidance_2026-12-06 (GPT ec53422)",
           "baseline_ref": BASELINE_COMMIT, "baseline_dir": "../D5_run_2026-12-06",
           "design": "per-question-guidance ablation (L) vs existing full-guidance outputs (H); NOT no-prompt / "
                     "autonomous retrieval / full decision simulation",
           "questions": ["NQA_D5_CALL_LP_MANDATE", "NQA_D5_CALL_LP_DIVEST", "NQA_D5_CALL_KJ_REG",
                         "NQA_D5_CALL_KJ_RATIONALE", "NQA_D5_CALL_NM_SYNERGY"],
           "conditions": ["C1_PREFIX", "C2_MIXED", "C3_CONTROL", "C4_ANSWER_PUBLIC"], "repeats": 2,
           "model": "gpt-6.1-sol", "endpoint": "read", "temperature": 0,
           "max_tokens": "OMITTED (no artificial ceiling; service applies its own limit; finish_reason recorded)",
           "request_body_parity": "same as scripts/v06_pilot_llm.call except max_tokens omitted and "
                                  "finish_reason/usage surfaced",
           "the_only_change": {"limits_placeholder": L_LIMITS, "followup_placeholder": L_FOLLOWUP},
           "call_order_seed": 1337, "purpose_prefix": "dl5min_",
           "n_frozen_inputs": len(frozen_l), "n_reference_units": len(refs),
           "caveat": "H is historical and L is a new run; this is an exploratory PAIRED comparison, not a "
                     "same-period randomized A/B; differences are not proven causal effects of guidance."}
    json.dump(cfg, open(os.path.join(HERE, "config.json"), "w"), ensure_ascii=False, indent=1)
    print(f"BUILD OK: frozen_inputs={len(frozen_l)} reference_units={len(refs)} "
          f"chars_removed(min/max)={min(d['chars_removed'] for d in diffs)}/{max(d['chars_removed'] for d in diffs)}")
    return frozen_l

# ---- model call: baseline-parity body, max_tokens OMITTED, finish_reason+usage captured -------------------
_session = requests.Session()

def call_capture(system, user, purpose, omit_max_tokens=True):
    e = env()
    url, key = e["READ_API_URL"], e["READ_API_KEY"]
    model = "gpt-6.1-sol"
    body = {"model": model, "temperature": 0,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if not omit_max_tokens:
        body["max_tokens"] = 8000
    raw, err, usage, finish = "", None, {}, None
    for attempt in range(4):
        try:
            r = _session.post(url, headers={"Authorization": "Bearer " + key}, json=body, timeout=600)
            if r.status_code == 200:
                j = r.json(); ch = (j.get("choices") or [{}])[0]
                raw = ch.get("message", {}).get("content") or ""
                finish = ch.get("finish_reason"); usage = j.get("usage", {}); err = None
                break
            err = f"http_{r.status_code}"
            if r.status_code in (400, 401, 403, 404):
                break
        except requests.RequestException as ex:
            err = f"error_{type(ex).__name__}"
        time.sleep(2 ** (attempt + 1))
    with open(USAGE, "a", encoding="utf8") as f:
        f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "endpoint": "read", "model": model,
                            "purpose": purpose, "error": err, "usage": usage,
                            "finish_reason": finish}) + "\n")
    return raw, err, usage, finish

def run(frozen):
    rawdir = os.path.join(HERE, "raw_outputs"); os.makedirs(rawdir, exist_ok=True)
    # probe: confirm the endpoint accepts an omitted max_tokens and record what it does
    praw, perr, pusage, pfinish = call_capture(
        "You return only JSON.", 'Return JSON: {"ok":true}', "dl5min_probe_no_max_tokens")
    probe = {"accepted_omitted_max_tokens": perr is None, "error": perr,
             "finish_reason": pfinish, "usage": pusage}
    json.dump(probe, open(os.path.join(HERE, "probe_service_limit.json"), "w"), ensure_ascii=False, indent=1)
    print("PROBE:", json.dumps(probe, ensure_ascii=False))
    omit = perr is None   # if the endpoint rejects omission, fall back to baseline's 8000 and note it
    # frozen call order, fixed-seed shuffle of the 20 cells, two rounds (GPT ec53422 §4)
    import random
    order = list(range(len(frozen)));
    results, attempts = [], []
    for rep in (1, 2):
        rnd = random.Random(1337 + rep); idx = order[:]; rnd.shuffle(idx)
        for k in idx:
            r = frozen[k]
            purpose = f"dl5min_{r['qa_id']}_{r['condition_id']}_r{rep}"
            tries = []
            raw, err, usage, finish = call_capture(r["system"], r["user"], purpose, omit_max_tokens=omit)
            tries.append({"attempt": 1, "error": err, "finish_reason": finish})
            # retry ONLY transient network/5xx, same request (GPT ec53422 §1); do not reorder by observed errors
            n = 1
            while err and (err.startswith("error_") or err in ("http_502", "http_503", "http_504", "http_524")) and n < 4:
                n += 1; time.sleep(2 ** n)
                raw, err, usage, finish = call_capture(r["system"], r["user"], purpose + f"_retry{n}", omit_max_tokens=omit)
                tries.append({"attempt": n, "error": err, "finish_reason": finish})
            parsed = parse_json(raw) if raw else None
            rec = {"group": "L_minimal_guidance", "qa_id": r["qa_id"], "condition_id": r["condition_id"],
                   "repeat": rep, "cutoff": r["cutoff"], "input_sha256": r["input_sha256"],
                   "parent_input_sha256": r["parent_input_sha256"], "error": err, "finish_reason": finish,
                   "usage": usage, "parsed": parsed, "raw": raw}
            results.append(rec)
            attempts.append({"qa_id": r["qa_id"], "condition_id": r["condition_id"], "repeat": rep,
                             "tries": tries, "final_error": err, "finish_reason": finish})
            json.dump(rec, open(os.path.join(rawdir, f"{purpose}.json"), "w"), ensure_ascii=False, indent=1)
            print(f"  {r['qa_id']:<24} {r['condition_id']:<16} r{rep} err={err} finish={finish} "
                  f"support={(parsed or {}).get('support')}")
            time.sleep(0.3)
    # keep canonical (qa,condition,rep) order in the file
    QORDER = ["NQA_D5_CALL_LP_MANDATE", "NQA_D5_CALL_LP_DIVEST", "NQA_D5_CALL_KJ_REG",
              "NQA_D5_CALL_KJ_RATIONALE", "NQA_D5_CALL_NM_SYNERGY"]
    CORDER = ["C1_PREFIX", "C2_MIXED", "C3_CONTROL", "C4_ANSWER_PUBLIC"]
    results.sort(key=lambda x: (QORDER.index(x["qa_id"]), CORDER.index(x["condition_id"]), x["repeat"]))
    with open(os.path.join(HERE, "results.jsonl"), "w") as f:
        for rec in results: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with open(os.path.join(HERE, "attempts.jsonl"), "w") as f:
        for a in attempts: f.write(json.dumps(a, ensure_ascii=False) + "\n")
    ok = sum(1 for r in results if not r["error"] and r["parsed"])
    trunc = sum(1 for r in results if r["finish_reason"] == "length")
    print(f"\nTOTAL dl5min_ valid={ok}/{len(results)} finish_reason==length(truncated)={trunc}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-only", action="store_true")
    a = ap.parse_args()
    frozen = build()
    if a.build_only:
        print("build-only: stopped before any model call.")
        return
    run(frozen)

if __name__ == "__main__":
    main()
