# Active evidence-selection demo — grounded in real R1 passages (GPT d7259db §2)

A **concrete, real-material** instance of the next experiment proposed in
[`../decision_synthesis_v1/real_case_next_question.md`](../decision_synthesis_v1/real_case_next_question.md). Built
zero-API by [`build_demo.py`](build_demo.py); scored offline by [`replay_score.py`](replay_score.py). **No model was
called.** This replaces the earlier placeholder examples (which GPT §2 correctly flagged as not tied to real sources).

## What is real here (and what is not)
- **Real:** all four candidate fragments are the actual R1 D3 passages, copied **verbatim** from the frozen
  `paired_requests.jsonl` (commit `798cbaa`), with real `accession|filename|char_offset` anchors; all four underlying
  SEC filings are present in the local cache (`cache_present: true`). GOLD1 (Capital One 10-Q) contains
  "Credit Card Business … our Credit Card business generated net income …"; GOLD2 (Discover 10-K) contains
  "Credit Cards We currently offer and issue credit cards to consumers." Nothing is fabricated.
- **New task version, not a replication-fix:** proposition 1 is **narrowed** to "Capital One operated a credit-card
  business" so it matches GOLD1's wording exactly (GPT §2.2). R1's original *consumer*-credit-card results are **kept
  as-is**; this does not overwrite or "correct" them.
- **Researcher-set, declared:** the AND rule, the uniform reading cost (1), and the 2-reveal budget are **arbitrary
  design choices** (not facts), chosen so that selecting among 4 fragments is a real decision and the minimal
  sufficient set is unique: `{GOLD1, GOLD2}`.
- **Not modelled:** the true best M&A decision / deal outcome — no oracle is invented for it (unknown consequence).

## The episode ([`evidence_selection_demo.json`](evidence_selection_demo.json))
Start: the decision step, the AND rule, both propositions, the decision date, and a 4-item **catalog of descriptions
only** (all full texts hidden). Catalog descriptions are truthful structural labels (section / cover-page, issuer) and
deliberately **non-leaking**: none says whether a credit-card line is named, none uses "key"/"relevant"/"irrelevant".
Budget = 2 reveals. Revealing a fragment yields its exact text (stored in the demo file).

## The oracle ([`reachable_oracle_table.json`](reachable_oracle_table.json))
Enumerates every reveal-subset within budget (11 of them) → each fact's status → combined status → entailed action,
and flags the one subset ({GOLD1, GOLD2}) that reaches the full-information action `advance_to_next_review`. Status is
taken from R1's directed-removal checks (offset-0 cover pages = identification only → insufficient), **not** a new
solve. The full-text-known set is an **information-sufficiency upper bound**, not a claim that the model can tell from
the catalog alone which hidden fragment is valuable (GPT §5).

## What this measures (and what it must not claim) — GPT §5/§6
Measured: within-budget **acquisition rate** (|revealed ∩ minimal set| / 2), **judgeable coverage**, **post-reveal
consistency** (scored only on revealed evidence), and improvement over a **same-information baseline** (random budget-2
pick reveals both gold fragments with probability 1/C(4,2)=1/6≈0.167; plus a keyword-over-descriptions control).
**Not** reported: normative economic **regret / EVPI** — there is no explicit utility or prior information distribution.
Scoring separations enforced by the scorer:
- acquisition failure (didn't reveal a needed fragment) is recorded **separately** from post-sufficient misjudgment;
- revealing an insufficient set and then answering "insufficient"/`gather_more_information` is **correct
  judgment-on-revealed**, not an error;
- a final `advance_to_next_review` without acquiring both gold fragments is a **blind guess**, not rewarded.

## Scope / missing sources (stated, not filled with fabrication)
This demo is **D3 only**. D4 (Spirit `spr-20221231.htm`) and D5 (Arch `arch-20221231x10k.htm`) each have at least one
anchor filing **not present in this checkout's cache**, so a real-material demo for them is not built here; the missing
source files are named rather than substituted with invented entries (GPT §2). Extending the template to D4/D5 requires
re-fetching those filings. This is a reusable template + one real demo, not a full-corpus build.
