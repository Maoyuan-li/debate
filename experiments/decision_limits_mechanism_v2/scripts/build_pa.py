"""Offline builder for mechanism experiments P (evidence applicability) and A (sufficiency/add-remove).

NO API calls. Deterministic (seed 20261203). Reads the frozen stage2 propositions + the v1 corpora, and writes:
  items.jsonl            - selected root propositions, subject company, wrong-object company, provisional annotation
  evidence_groups.jsonl  - per root: correct-evidence group, wrong-object distractor group, neutral filler group
  input_manifest.jsonl   - per (root, condition): the exact ordered passages shown + sha256 input hash
  samples/*.txt          - two full rendered inputs each for P and A, for human inspection

Design (per GPT v2 plan, 2026-12-03):
  P0 = correct-evidence slot (gold) + distractor slot (neutral filler)
  P1 = correct-evidence slot (gold, SAME as P0) + distractor slot (similar WRONG-OBJECT material)   [only distractor slot changes vs P0]
  P2 = correct-evidence slot (neutral filler) + distractor slot (wrong-object, SAME as P1)           [only correct-evidence slot changes vs P1]
  A0 = full gold + fixed filler
  A1 = gold removed (decisive), length-matched filler kept
  A2 = irrelevant removed/replaced by equal-length irrelevant; gold untouched
  A3 = A0 content, one frozen permutation (reorder only)
  A4 = A1 + gold added back, replacing equal-length filler  (if hash==A0 -> flagged as extra replicate, not a separate cause)

All passages carry REAL source metadata (company, form, date). No answer hints. Length matched within +/-5% by char budget.
"""
import json, re, hashlib, random
from pathlib import Path

SEED = 20261203
HERE = Path(__file__).resolve().parents[1]           # .../decision_limits_mechanism_v2
PROJ = HERE.parents[1]                                # project root
S1 = PROJ / "experiments/decision_limits_pilot_v1"
PROPS = S1 / "stage2/data/propositions.json"
OUT = HERE
(OUT / "samples").mkdir(parents=True, exist_ok=True)

# ---- rough token estimate (chars/4); char budget is the real control ----
def toklen(s): return max(1, round(len(s) / 4))

def norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("’", "'")).strip().lower()

# ---- compact BM25 (same idea as run_experiment.py) ----
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from scipy.sparse import csr_matrix
class BM25:
    def __init__(self, texts, k1=1.5, b=0.75):
        self.v = CountVectorizer(lowercase=True, token_pattern=r"(?u)\b[a-z0-9][a-z0-9\-]+\b", stop_words="english")
        X = self.v.fit_transform(texts).tocsc().astype(float)
        n = X.shape[0]; dl = np.asarray(X.sum(1)).ravel(); avg = dl.mean() or 1.0
        df = np.diff(X.indptr); self.idf = np.log(1 + (n - df + 0.5) / (df + 0.5))
        Xc = X.tocoo()
        w = Xc.data * (k1 + 1) / (Xc.data + k1 * (1 - b + b * dl[Xc.row] / avg)) * self.idf[Xc.col]
        self.W = csr_matrix((w, (Xc.row, Xc.col)), shape=X.shape).tocsc(); self.n = n
    def scores(self, q):
        cols = [self.v.vocabulary_[t] for t in set(self.v.build_analyzer()(q)) if t in self.v.vocabulary_]
        return np.asarray(self.W[:, cols].sum(1)).ravel() if cols else np.zeros(self.n)

# ---- subject / wrong-object map for single-subject roots (provisional, needs human adjudication) ----
# company strings as they appear in the corpus 'company' field
SUBJECT = {
    "D2-R33": ("Mirati Therapeutics, Inc.", "BRISTOL MYERS SQUIBB CO"),
    "D2-R40": ("Mirati Therapeutics, Inc.", "BRISTOL MYERS SQUIBB CO"),
    "D3-R17": ("CAPITAL ONE FINANCIAL CORP", "Discover Financial Services"),
    "D3-R20": ("CAPITAL ONE FINANCIAL CORP", "Discover Financial Services"),  # claim names both; subject=Capital One (auto-lending span)
    "D3-R35": ("Discover Financial Services", "CAPITAL ONE FINANCIAL CORP"),
    "D3-R46": ("Discover Financial Services", "CAPITAL ONE FINANCIAL CORP"),
    "D5-R6":  ("ARCH RESOURCES, INC.", "Core Natural Resources, Inc."),
}
ROOTS = list(SUBJECT.keys())  # 7 clean single-subject decidable roots (report real n)

def latest_adm(ids, corp):
    ids = [c for c in ids if c in corp and corp[c]["adm_new"]]
    return max(ids, key=lambda c: corp[c]["filing_date"]) if ids else None

def gold_chunks(p, corp):
    gset = next((s for s in p["gold_sets"] if all(e["c2_chunks"] for e in s["spans"])), None)
    if not gset: return None, [], []
    cids, spans = [], []
    for e in gset["spans"]:
        c = latest_adm(e["c2_chunks"], corp)
        if c and c not in cids:
            cids.append(c); spans.append(e["quote"])
    return gset["direction"], cids, spans

def trim(text, budget_chars):
    """Trim to <= budget_chars at a sentence-ish boundary, keeping a readable passage."""
    if len(text) <= budget_chars: return text.strip()
    cut = text[:budget_chars]
    m = list(re.finditer(r"[.;]\s", cut))
    if m and m[-1].end() > budget_chars * 0.6:
        cut = cut[:m[-1].end()]
    return cut.strip()

def passage(corp, cid, budget=None):
    r = corp[cid]
    txt = trim(r["text"], budget) if budget else r["text"].strip()
    return {"chunk_id": cid, "company": r["company"], "form": r["form"], "date": r["filing_date"], "text": txt}

def render(claim, cutoff, passages):
    """Render user prompt. Real metadata, no answer hints, positional ids P1..Pn."""
    lines = [f"CLAIM: {claim}", f"DECISION DATE: {cutoff}", "PASSAGES:"]
    for i, ps in enumerate(passages, 1):
        lines.append(f"[P{i}] (source: {ps['company']}, {ps['form']}, filed {ps['date']})\n{ps['text']}")
    return "\n\n".join(lines)

def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()

def main():
    props = {p["proposition_id"]: p for p in json.load(open(PROPS))}
    corp = {}
    for d in sorted({props[r]["deal_anon_id"] for r in ROOTS}):
        corp[d] = {r["chunk_id"]: r for r in (json.loads(l) for l in open(S1 / f"data/corpus/{d}.jsonl"))}

    items, egroups, manifest = [], [], []
    for pid in ROOTS:
        p = props[pid]; d = p["deal_anon_id"]; C = corp[d]
        subj, other = SUBJECT[pid]
        claim, cutoff = p["proposition"], p["cutoff_date"]
        direction, gcids, gquotes = gold_chunks(p, C)
        gold = [passage(C, c) for c in gcids]                 # correct-evidence slot, NEVER truncated
        G_len = sum(len(g["text"]) for g in gold)             # target char budget per slot
        TOL = 0.05

        adm = [c for c, r in C.items() if r["adm_new"]]
        texts = [C[c]["text"] for c in adm]
        bm = BM25(texts)
        s = bm.scores(claim + " " + (p.get("premise_6_2") or ""))
        order = list(np.argsort(-s, kind="stable"))          # high BM25 first
        gset_ids = set(gcids)

        def accumulate(cand_cids, target, used):
            """Build a slot ~target chars by adding real admissible chunks (trimmed only to avoid overshoot)."""
            out, tot = [], 0
            for c in cand_cids:
                if c in used or c in gset_ids: continue
                if len(C[c]["text"]) < 150: continue
                room = int(target * (1 + TOL)) - tot
                if room < 150: break
                budget = min(len(C[c]["text"]), room)
                out.append(passage(C, c, budget=budget)); used.add(c); tot += len(out[-1]["text"])
                if tot >= target * (1 - TOL): break
            return out, tot

        used = set()
        wrong_cands = [adm[j] for j in order if C[adm[j]]["company"] == other]           # similar wrong-object, high BM25
        filler_cands = [adm[j] for j in reversed(order)]                                  # irrelevant, low BM25
        wrong_slot, wl = accumulate(wrong_cands, G_len, used)
        fill_slot, fl = accumulate(filler_cands, G_len, used)        # distractor-slot filler (P0)
        fillC_slot, fcl = accumulate(filler_cands, G_len, used)      # correct-slot filler for P2 (gold removed)
        fillA_slot, fal = accumulate(filler_cands, G_len, used)      # extra irrelevant for A2 swap / A1 removal

        rnd = random.Random(SEED + int(hashlib.sha256(pid.encode()).hexdigest(), 16) % 10_000)
        def froze(ps):
            ps = list(ps); rnd.shuffle(ps); return ps
        # P conditions
        P0 = froze(gold + fill_slot)            # correct slot=gold, distractor slot=filler
        P1 = froze(gold + wrong_slot)           # vs P0: only distractor slot changes (filler->wrong-object)
        P2 = froze(fillC_slot + wrong_slot)     # vs P1: only correct slot changes (gold->filler)
        # A conditions (shared gold; A_fill fixed irrelevant = fill_slot)
        A0 = list(P0)                           # IDENTICAL to P0 (same frozen order) -> reuse P0's calls
        A1 = froze(fillA_slot + fill_slot)      # decisive removal: gold slot -> equal-length irrelevant
        A2 = froze(gold + fillA_slot)           # irrelevant swapped (fill_slot -> fillA_slot), gold untouched
        A3 = list(reversed(A0))                 # reorder only (one frozen permutation)
        A4 = list(A0)                            # add gold back == A0 content -> extra replicate of A0, not a separate cause

        conds = {"P0": P0, "P1": P1, "P2": P2, "A0": A0, "A1": A1, "A2": A2, "A3": A3, "A4": A4}
        def has_gold(ps):
            body = norm(" ".join(x["text"] for x in ps))
            return any(norm(q)[:40] in body for q in gquotes)
        lens = {k: sum(len(x["text"]) for x in v) for k, v in conds.items()}
        def spread(keys):
            vals = [lens[k] for k in keys]; base = max(vals) or 1
            return round(100 * (max(vals) - min(vals)) / base, 1)
        checks = {
            "P2_no_gold": not has_gold(P2), "A1_no_gold": not has_gold(A1), "P0_has_gold": has_gold(P0),
            "wrong_is_other_company": all(x["company"] == other for x in wrong_slot) and len(wrong_slot) > 0,
            "n_gold": len(gold), "n_wrong": len(wrong_slot), "n_fill": len(fill_slot),
            "P_len_spread_pct": spread(["P0", "P1", "P2"]),
            "A_len_spread_pct": spread(["A0", "A1", "A2"]),
            "len_ok": spread(["P0", "P1", "P2"]) <= 10.0,   # flag if >10% (mark for sensitivity analysis)
        }
        items.append({"root_id": pid, "deal": d, "subject": subj, "wrong_object": other,
                       "claim": claim, "cutoff": cutoff, "direction": direction,
                       "gold_chunk_ids": gcids, "gold_quotes": gquotes,
                       "time_attribute": p["time_attribute"], "human_gold": p["human_gold"],
                       "provisional": True, "needs_human_adjudication": True, "checks": checks})
        egroups.append({"root_id": pid, "correct_evidence": gold, "wrong_object": wrong_slot,
                        "neutral_filler": fill_slot, "correct_slot_filler": fillC_slot, "extra_filler": fillA_slot})
        for cond, ps in conds.items():
            user = render(claim, cutoff, ps)
            manifest.append({"root_id": pid, "condition": cond, "claim": claim, "cutoff": cutoff,
                             "passage_order": [x["chunk_id"] for x in ps],
                             "input_sha256": sha(user), "n_passages": len(ps),
                             "char_len": sum(len(x["text"]) for x in ps), "user": user})

    (OUT / "items.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in items) + "\n")
    (OUT / "evidence_groups.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in egroups) + "\n")
    (OUT / "input_manifest.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in manifest) + "\n")

    # samples: 2 for P (first root P1, P2) and 2 for A (first root A0, A1)
    p0 = props[ROOTS[0]]; C0 = corp[p0["deal_anon_id"]]
    for cond in ("P1", "P2", "A0", "A1"):
        rec = next(m for m in manifest if m["root_id"] == ROOTS[0] and m["condition"] == cond)
        # re-render for the sample file
        eg = egroups[0]
        # rebuild the same order from passage_order
        allp = {x["chunk_id"]: x for x in (eg["correct_evidence"] + eg["wrong_object"] + eg["neutral_filler"] + eg["correct_slot_filler"] + eg["extra_filler"])}
        ps = [allp[c] for c in rec["passage_order"] if c in allp]
        (OUT / f"samples/{ROOTS[0]}_{cond}.txt").write_text(render(items[0]["claim"], items[0]["cutoff"], ps))

    # print summary + checks
    print(f"roots selected (single-subject decidable, provisional): {len(items)}")
    for it in items:
        c = it["checks"]
        print(f"  {it['root_id']:8s} {it['deal']} subj={it['subject'][:20]:20s} wrong={it['wrong_object'][:16]:16s} "
              f"g={c['n_gold']} w={c['n_wrong']} f={c['n_fill']} "
              f"P2nogold={c['P2_no_gold']} P0gold={c['P0_has_gold']} wrongOK={c['wrong_is_other_company']} "
              f"Pspr={c['P_len_spread_pct']}% Aspr={c['A_len_spread_pct']}% ok={c['len_ok']}")
    print(f"\nwrote items.jsonl ({len(items)}), evidence_groups.jsonl, input_manifest.jsonl ({len(manifest)} rows)")
    print("samples in samples/:", [f"{ROOTS[0]}_{c}.txt" for c in ('P1','P2','A0','A1')])

if __name__ == "__main__":
    main()
