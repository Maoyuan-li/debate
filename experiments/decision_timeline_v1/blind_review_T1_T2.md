# PROVISIONAL point-in-time adjudication of the D3 proposition at T1 and T2 (Claude-generated, offline)

**Label-reliability notice (GPT 3deff67 §4):** this document was written by **Claude, not an independent human
reviewer**. It is a **provisional** adjudication, NOT a human blind review, and it was written with knowledge of the
model's answers. It must not be cited as a human-validated gold label. A genuine independent human review (by a person
who has not seen the model output) is still outstanding; until then both cutoffs' point-in-time labels stay
provisional and the disputed T1 cell stays excluded from any accuracy denominator.

Per GPT audit (66738e5) §2, it records what evidence supports "Discover operated a consumer credit-card business
**as of the decision date**", separately at T1 = 2023-03-01 and T2 = 2023-07-31, what the counterexamples are, and the
rule that **unrevealed full text is never counted as evidence**.

## Review protocol (what "blind" means here)
The reviewer judges each cutoff using ONLY the passages that are (a) public by that cutoff and (b) actually in the
frozen reveal store for that cutoff. The reviewer does **not** use: the realized 2024 merger, later filings, or any
full-text knowledge beyond the revealed windows. This mirrors the constraint the model is under.

## What counts as going-concern support (as of T)
A passage supports the "as of T" claim to the degree it is **both on-point and time-proximate**:
- **Strong (fresh, present-tense):** a filing public shortly before T that states, in the present tense, that the
  company currently operates the business. Example (available at T2): Discover Q2-2023 10-Q, filed 2023-07-28,
  *"The Company offers its customers credit card loans, ... and deposit products"* — present tense, ~3 days before T2.
  This is the corrected T2 anchor (frozen_v2 offset 75104; the v1 anchor was the interest-income table, which is
  on-point but numeric, not a present-tense operating statement — fixed per §2).
- **Weak (stale):** an annual report filed months before T that describes the prior fiscal year. Example (the only
  source at T1): Discover FY2022 10-K, filed 2023-02-23, describing credit-card operations through 2022-12-31. It
  establishes the fact for FY2022 but not, by itself, the status on 2023-03-01.

## Counterexamples (what would NOT support, or would contradict)
- **Relevant-but-insufficient:** FY2022 10-K competition risk factor (*"intense competition in the payments
  industry"*, frozen_v2 offset 186339). On-topic (payments/cards) yet it does not state that Discover operates a
  consumer card business — a reviewer must not treat topical overlap as support. (Added as a real distractor in v2.)
- **Identification-only:** a cover/identification page names the entity but makes no operating claim — never support.
- **Would-contradict (not present in this cache):** a filing stating the business line had been sold or wound down by
  T. No such passage exists for Discover here; a real fact-flip case would need a divestiture/exit filing, which this
  cache does not contain (documented gap, not fabricated).

## Reviewer verdicts
- **T1 (only the stale FY2022 10-K available):** `unresolved_disputed`. The FY2022 10-K covers through 2022-12-31 and
  was filed 2023-02-23, ~6 days before T1. Reviewers legitimately differ: one treats a just-filed annual report as
  adequate current evidence of an ongoing business line; another holds that an annual report, however recently filed,
  still speaks to the prior fiscal year and does not by itself establish operation on 2023-03-01. Because both stances
  are defensible, the cell is **excluded from the main accuracy denominator**, and the model's T1 answer (insufficient,
  point-in-time reason) falls within the defensible range rather than being scored wrong.
- **T2 (fresh Q2-2023 10-Q available):** `supported`, high confidence. The present-tense statement public ~3 days
  before T2 removes the staleness objection. A reviewer should mark the claim supported as of T2.

## Evidence rule (enforced in the scorer)
`score_timeline.py` credits only the point-in-time status of sources the model actually REVEALED (read from the
scoring key). A model's free-text assertion about content it did not reveal is **not** counted as evidence, and a
scoring key must not list as "revealed" any text that was not actually served. The v1 T2 inconsistency (adjudication
quoted a present-tense sentence while the reveal store held only the numeric table) is fixed in frozen_v2.

## Residual need
Both cutoffs still warrant an independent second human reviewer before any accuracy claim; this document is one
reviewer's adjudication, not a consensus label. The disputed T1 cell stays excluded until adjudicated.
