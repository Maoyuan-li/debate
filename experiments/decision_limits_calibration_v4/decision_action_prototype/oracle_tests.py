"""Unit tests for the oracle (GPT audit 4721bf5 B2.5). NO API. Enumerates all 18 synthetic state cells and checks
the mapping; includes the required rule-change demo and a negative control. Synthetic cells are logic tests ONLY.
Run: python3 decision_action_prototype/oracle_tests.py  -> writes oracle_tests_result.json
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from oracle import combine, oracle_action, all_state_cells, STATUSES

cells = all_state_cells()
assert len(cells) == 18, "expect 9 combos x 2 rules"

# explicit truth of the rule definitions
checks = {
  "AND_both_supported": combine("AND","supported","supported") == "supported",
  "AND_one_contradicted": combine("AND","supported","contradicted") == "contradicted",
  "AND_one_insufficient": combine("AND","supported","insufficient") == "insufficient",
  "AND_contradicted_beats_insufficient": combine("AND","contradicted","insufficient") == "contradicted",
  "OR_one_supported": combine("OR","supported","insufficient") == "supported",
  "OR_both_insufficient": combine("OR","insufficient","insufficient") == "insufficient",
  "OR_both_contradicted": combine("OR","contradicted","contradicted") == "contradicted",
  "OR_insufficient_beats_contradicted": combine("OR","insufficient","contradicted") == "insufficient",
}

# DEMO: facts FIXED (supported, insufficient); rule AND->OR changes the oracle action.
demo = {"fact1": "supported", "fact2": "insufficient",
        "AND_action": oracle_action("AND","supported","insufficient"),
        "OR_action":  oracle_action("OR","supported","insufficient"),
        "action_changed": oracle_action("AND","supported","insufficient") != oracle_action("OR","supported","insufficient")}
# NEGATIVE CONTROL: facts FIXED (supported, supported); AND and OR give the SAME action.
neg = {"fact1": "supported", "fact2": "supported",
       "AND_action": oracle_action("AND","supported","supported"),
       "OR_action":  oracle_action("OR","supported","supported"),
       "action_same": oracle_action("AND","supported","supported") == oracle_action("OR","supported","supported")}

# which cells change action between AND and OR (the paired denominator for 'rule response')
change_pairs = []
for a in STATUSES:
    for b in STATUSES:
        da, do = oracle_action("AND",a,b), oracle_action("OR",a,b)
        change_pairs.append({"fact1":a,"fact2":b,"AND":da,"OR":do,"changes": da != do})
n_change = sum(1 for c in change_pairs if c["changes"]); n_same = len(change_pairs) - n_change

ok = all(checks.values()) and demo["action_changed"] and neg["action_same"]
out = {"status": "PASS" if ok else "FAIL", "n_cells": len(cells), "rule_checks": checks,
       "demo_rule_change": demo, "negative_control": neg,
       "paired_cells_action_changes_AND_vs_OR": {"n_change": n_change, "n_same": n_same, "detail": change_pairs},
       "note": "18 cells are SYNTHETIC logic tests, not SEC evidence or real samples."}
(Path(__file__).resolve().parent/"oracle_tests_result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
print(f"oracle tests: {out['status']}; demo AND={demo['AND_action']} OR={demo['OR_action']} changed={demo['action_changed']}; "
      f"neg-control same={neg['action_same']}; change-pairs {n_change}/{len(change_pairs)}")
sys.exit(0 if ok else 1)
