"""Family-claim-passage-deal association + shared-evidence connectivity clusters (GPT audit section 3.D). NO API.

Builds the association table and unions families that share any gold passage (chunk_id) OR any gold-passage
SOURCE COMPANY (same company's key evidence). Reports connected components. Corrects the wrong dev/eval split
(F04/F05/F11 dev vs other 9 'independent' eval): families share Arch/CONSOL/Capital One evidence and only 3 deals
exist, so there is no independent held-out eval; the whole 12 are a development/calibration set.
Writes repair/evidence_clusters.json + repair/dev_eval_split.md.
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
fams = [json.loads(l) for l in open(HERE/"repair/cal_families_v2.jsonl")]

# association: family -> deal, subject, gold chunk_ids, source companies
assoc = {}
for f in fams:
    comps = sorted({cid.split("|")[1].split("-")[0] if "|" in cid else cid for cid in f["gold_chunk_ids"]})
    assoc[f["family_id"]] = {"deal": f["deal"], "type": f["type"], "subject": f["subject"],
                             "gold_chunk_ids": f["gold_chunk_ids"], "gold_files": comps}

# union-find over shared chunk_id OR shared gold-file(company doc) OR shared deal-company evidence
ids = [f["family_id"] for f in fams]
parent = {i: i for i in ids}
def find(x):
    while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
    return x
def union(a, b): parent[find(a)] = find(b)

# share a chunk_id?
chunk_owners = {}
for f in fams:
    for cid in f["gold_chunk_ids"]:
        chunk_owners.setdefault(cid, []).append(f["family_id"])
shared_chunk_pairs = []
for cid, owners in chunk_owners.items():
    for i in range(len(owners)):
        for j in range(i+1, len(owners)):
            union(owners[i], owners[j]); shared_chunk_pairs.append({"chunk_id": cid, "families": owners})

# share the same source gold FILE (same company's filing) -> same key evidence
file_owners = {}
for f in fams:
    for cf in assoc[f["family_id"]]["gold_files"]:
        file_owners.setdefault(cf, []).append(f["family_id"])
shared_file = {cf: o for cf, o in file_owners.items() if len(set(o)) > 1}
for cf, o in shared_file.items():
    for i in range(len(o)):
        for j in range(i+1, len(o)): union(o[i], o[j])

# connected components (shared chunk OR shared gold file)
comp = {}
for i in ids: comp.setdefault(find(i), []).append(i)
clusters = sorted([sorted(v) for v in comp.values()], key=lambda x: x[0])

# deal-level grouping
deals = {}
for f in fams: deals.setdefault(f["deal"], []).append(f["family_id"])

out = {
  "association_table": assoc,
  "shared_chunk_pairs": shared_chunk_pairs,
  "shared_gold_file_across_families": shared_file,
  "evidence_connectivity_clusters": clusters,
  "n_clusters": len(clusters),
  "deal_groups": deals, "n_deals": len(deals),
  "verdict": {
    "wrong_old_split": "F04/F05/F11 as dev + other 9 as INDEPENDENT eval is INVALID.",
    "why": "families share gold evidence (e.g. Arch arch-20221231x10k chunk 12000 is the gold of F05/F06/F11; "
           "Discover dfs-20221231 chunk 9600 is the gold of F01/F08/F12; Capital One cof chunk 52800 is the gold "
           "of F04/F08); and only 3 deals (D3/D4/D5) exist. 'not used in old root' != independent evaluation.",
    "usable_independent_clusters": len(clusters),
    "recommendation": "Treat ALL 12 families as a DEVELOPMENT / CALIBRATION set. Do NOT claim an independent "
                      "held-out eval set. Full-12 results may be DESCRIBED, never counted as independent evaluation. "
                      "Main analysis aggregates at family level and reports evidence-cluster and deal-level correlation; "
                      "3 deals do not support reliable cross-deal/general inference; repeats are not independent samples."},
}
(HERE/"repair/evidence_clusters.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))

lines = ["# Evidence connectivity & dev/eval split (corrected, GPT audit 3.D)", "",
         f"Families: 12. Deals: {len(deals)} ({', '.join(f'{d}:{len(v)}' for d,v in sorted(deals.items()))}). "
         f"Evidence-connectivity clusters (shared gold chunk OR shared gold filing): **{len(clusters)}**.", "",
         "## Shared-evidence clusters", ""]
for c in clusters:
    lines.append(f"- {{{', '.join(c)}}}")
lines += ["", "## Shared gold files across families (same company's filing)", ""]
for cf, o in sorted(shared_file.items()):
    lines.append(f"- `{cf}` → {', '.join(sorted(set(o)))}")
lines += ["", "## Verdict",
          "- The old split (F04/F05/F11 dev vs remaining 9 'independent' eval) is **invalid**: families share "
          "Arch / Discover / Capital One gold evidence, and only 3 deals exist.",
          f"- Usable independent clusters: **{len(clusters)}** (not 12).",
          "- **Recommendation:** treat all 12 families as a development/calibration set; describe full-12 results "
          "but never count them as an independent held-out evaluation. Aggregate at family level; report cluster- "
          "and deal-level correlation. 3 deals do not support reliable cross-deal inference; repeats are not "
          "independent samples."]
(HERE/"repair/dev_eval_split.md").write_text("\n".join(lines)+"\n")
print(f"clusters={len(clusters)} deals={len(deals)}: {clusters}")
print(f"shared gold files across families: {list(shared_file.keys())}")
