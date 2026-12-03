#!/usr/bin/env python3
"""Recompute the 'repeat group' label stability from runlog, and whether the two
samples of a group were shown byte-identical material (same ids, same order) or not.
Offline; no API calls."""
import json, collections
from pathlib import Path

S2 = Path("/Users/lmy/Documents/Codex/2026-10-31/m-a-disclosurebench-agents-md-codex/experiments/decision_limits_pilot_v1/stage2")
run = [json.loads(l) for l in (S2/"results/runlog.jsonl").open(encoding="utf8") if l.strip()]

# group by (prop, cond) where there are >=2 samples
g = collections.defaultdict(list)
for r in run:
    g[(r["proposition_id"], r["condition"])].append(r)
multi = {k:v for k,v in g.items() if len(v)>1}

print(f"groups with >=2 samples (repeat groups): {len(multi)}")
by_cond = collections.Counter(k[1] for k in multi)
print("  by condition:", dict(by_cond))

label_change = []
id_order_same = 0
id_set_same_order_diff = 0
id_set_diff = 0
for (pid,cond), recs in multi.items():
    recs = sorted(recs, key=lambda r: r["sample"])
    labels = [r["label"] for r in recs]
    changed = len(set(labels))>1
    if changed:
        label_change.append((pid, cond, labels))
    # compare shown passages across the two samples
    ids = [tuple(r["shown_passage_ids"]) for r in recs]
    texts = [tuple(sorted((r.get("passages") or {}).items())) for r in recs]  # id->text content
    # content sets by text
    contents = [frozenset((r.get("passages") or {}).get(pid2,{}).get("text","") for pid2 in r["shown_passage_ids"]) for r in recs]
    if ids[0]==ids[1] and contents[0]==contents[1]:
        id_order_same += 1
    elif contents[0]==contents[1]:
        id_set_same_order_diff += 1
    else:
        id_set_diff += 1

print(f"\nrepeat groups whose 2 samples had IDENTICAL ids+order+content: {id_order_same}")
print(f"repeat groups with SAME content but different order/id-mapping: {id_set_same_order_diff}")
print(f"repeat groups with DIFFERENT content shown: {id_set_diff}")
print(f"\nlabel-change groups (the 'instability'): {len(label_change)}")
for pid,cond,labels in sorted(label_change):
    print(f"    {pid:10s} {cond:12s} {labels}")

# per-condition label change
cc = collections.Counter(c for _,c,_ in label_change)
print("\nlabel changes by condition:", dict(cc))
