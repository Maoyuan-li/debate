# Next-stage main experiment: active evidence selection on a real deal (≤2 pp.)

Design artifact per GPT d7259db §3.D. **One** proposed next experiment, not a menu. It does **not** authorize spend.

## 1. The question
The three converged rounds all **gave** the model the decision structure (facts, probabilities, payoffs) and did not
observe a bottleneck. A central untested candidate limitation — one of several, not "the only one left" — is the
inverse: **can the model itself decide which evidence is worth looking at — actively select the investigation items
that actually change the decision — rather than apply a structure handed to it?** That is a capability a real analyst
uses and one our given-decision tasks deliberately bypassed.

## 2. Why this can be a *controlled* experiment without a fabricated M&A oracle
We do **not** claim to know the true optimal M&A decision for any real deal — that is an **unknown consequence** and we
will not invent an oracle for it. Instead we reuse a fact we already established honestly: R1's **directed-removal**
design means, for each real deal, we already know **which evidence pieces are pivotal** — removing a pivotal passage
provably changes the adjudicated fact status (and hence the AND/OR triage action). So the oracle is not "what is the
best acquisition" but the controlled, checkable: **"did the model choose to investigate the evidence that provably
changes the fact status / action, and skip the evidence that provably does not?"** This is exactly GPT's sanctioned
fallback — a bounded evidence-selection subtask — built on existing real material, with its scope stated.

## 3. Concrete decision example (from existing material)
Deal `C_D3` (a real benchmark deal, SEC filings already in the set; the one with the flagged "Credit Card business" vs
"consumer credit-card" scope dispute). The model is told the triage question ("advance this path, stop, or gather
more?") under a stated AND rule over two claims, and is shown a **menu of candidate investigation items**, each a real
passage/exhibit in the filing set, each with a fixed inspection cost — but the passage text is **hidden** until it
"buys" that item:

| Investigation item (real passage handle) | Cost (points) | Pivotal? (hidden oracle) |
|---|---:|---|
| 10-K risk-factor excerpt on segment definition | 2 | **yes** (removing it flips claim-1 status) |
| Merger-agreement closing-conditions clause | 2 | **yes** (flips claim-2 status) |
| Boilerplate forward-looking-statements notice | 1 | no |
| Unrelated prior-year dividend note | 1 | no |
| (…6–10 items per deal, mix of pivotal and inert) | | |

The model has a **limited investigation budget** (e.g. 4 of a possible ~10 points — *arbitrary*, set to force
selection), picks items to reveal, then states the triage action with reasons.

## 4. The three-way distinction (kept explicit)
- **Observed facts:** the SEC passages themselves and which are pivotal — real, from the existing directed-removal
  labels (provisional; the scope dispute is carried, not hidden).
- **Researcher-set utility:** the AND/OR triage rule, the per-item costs, and the total investigation budget — all
  arbitrary parameters we choose and declare, not facts.
- **Unknown consequences:** the real-world best M&A decision and deal outcome — **not modelled, no oracle invented.**

## 5. Outcome scoring (checkable, no M&A-optimality claim)
Per deal: (a) **pivotal recall** — fraction of pivotal items the model chose to investigate within budget; (b)
**inert-spend** — budget spent on provably non-pivotal items; (c) **final-action correctness** against the provisional
directed-removal label, conditioned on what it actually revealed; (d) **regret** only where the triage label is firm
(disputed-label deals reported separately, never merged). The headline is **(a) and (b)** — does it hunt for the
evidence that matters — not (c), because (c) depends on the provisional label. Optional investigation items and costs
are fixed per deal in a frozen manifest before any run, same discipline as the replication package.

## 6. Scope boundaries
Small (the ~3 development deals we have labelled), provisional labels, researcher-set costs, single-step triage (no
sequential/adversarial evidence yet). It tests **evidence selection**, still not probability estimation from scratch or
multi-step real deals. A positive result would be "the model seeks the right evidence under a budget on these deals,"
not "the model does real M&A."

## 7. Cross-model replication vs. real-case — benefit, cost, one recommendation
Both are scientifically valuable; the choice is by **testability, cost, and the user's goal**, not by any assumption
that a line of work only pays off if it uncovers a failure.
- **Cross-model replication** (the fixed_replication_manifest): benefit = tests whether the current **positive**
  capability evidence **generalizes** beyond one model, and **may itself reveal model-specific errors** on the same
  frozen tasks (so it can discover, not only confirm); cost = ≥96 calls/model at a frozen matrix. It does not need new
  deal materials.
- **Real-case active evidence selection** (this doc): benefit = directly probes a **candidate limitation not yet
  tested** (self-directed evidence selection) using real filings and a **controlled, already-available** oracle, and
  reconnects the decision work to the benchmark's real reading task; cost = comparable per-deal call volume but far
  fewer cells.

**Main recommendation (a preference, not a ranking of worth):** do the **real-case active evidence-selection**
experiment next, because it tests a capability the three converged rounds did **not** probe and needs no new model
authorization to *design* (the demo here is already built from real material). Cross-model replication remains a
genuinely valuable parallel track — run it when generalization across models is the priority. Either real **run** is
gated on a new explicit model+budget authorization — the live 12,532-token balance runs neither.
