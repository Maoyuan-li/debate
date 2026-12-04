"""Integrated runner (GPT audit 4721bf5 task A2). Explicitly REPLACES run_cal.py's call path.

The real entry calls the SHARED pieces directly:
  - request construction: llm_wrapper_dekeyed.build_request  (same canonical hash as the manifest)
  - budget: budget_ledger_lib.BudgetGuard  (reserve before each attempt AND each retry)
  - scoring: cal_score_lib  (implied_label / citation_ok / parse_passages)
Network is a dependency-injected Transport. DRY-RUN is the default and never touches the network; a real run must
be switched on explicitly (real=True) AND given a non-fake transport. This module performs NO network call itself
and makes none this round.

Recorded per attempt (de-keyed): prepared payload sha256, requested_model, returned_model, effective params,
usage, final label. NEVER the key, auth header, or a keyed URL.
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
from llm_wrapper_dekeyed import build_request                      # shared request builder
from budget_ledger_lib import BudgetGuard, BudgetExceeded          # fixed budget
from cal_score_lib import parse_passages, implied_label, citation_ok, LABELS  # shared scoring

class FakeTransport:
    """Offline transport: captures each request, returns scripted responses. NEVER hits the network."""
    def __init__(self, script=None): self.requests = []; self.script = list(script or []); self.network_calls = 0
    def send(self, url_env, key_env, body):
        # record ONLY de-keyed facts about the request; never the key/url value.
        self.requests.append({"url_env": url_env, "key_env": key_env, "model": body["model"],
                              "temperature": body["temperature"], "max_tokens": body["max_tokens"],
                              "n_messages": len(body["messages"])})
        if self.script: return self.script.pop(0)
        return {"ok": True, "returned_model": body["model"], "content": '{"label":"insufficient","criteria":[],"citations":[]}',
                "usage_total": 4000}

class HttpTransport:
    """Real transport STUB (not used this round). Shape only; reads key from env by name, never logs it."""
    def send(self, url_env, key_env, body):  # pragma: no cover
        raise RuntimeError("real transport disabled this round (no paid call authorized)")

def score_one(cell_manifest, parsed):
    passages, header = parse_passages(cell_manifest["user"])
    cites = []
    for c in (parsed.get("citations") or []):
        if not isinstance(c, dict): continue
        ok, fl = citation_ok(c.get("quote"), c.get("source_id") or c.get("passage_id"), passages, header, cell_manifest["system"])
        cites.append({"ok": ok, **fl})
    statuses = [c.get("status") for c in (parsed.get("criteria") or []) if isinstance(c, dict)]
    return {"label": parsed.get("label") if parsed.get("label") in LABELS else None,
            "label_valid": parsed.get("label") in LABELS,
            "self_report_implied": implied_label(statuses),
            "n_cites": len(cites), "n_cites_ok": sum(c["ok"] for c in cites)}

def run(cells, guard, transport, max_tries=3, real=False, record=None):
    """Execute cells. dry/real gating: a real run requires real=True AND a non-fake transport."""
    if real and isinstance(transport, FakeTransport):
        raise RuntimeError("real=True but transport is FakeTransport; refusing to mislabel a mock as a real run")
    if not real and not isinstance(transport, FakeTransport):
        raise RuntimeError("dry-run must use FakeTransport (no network)")
    out = []
    for c in cells:
        rh, rep = c["full_request_sha256"], c["replicate"]
        if guard.already_done(rh, rep):
            out.append({"cell": c["cell"], "replicate": rep, "skipped_resumable": True}); continue
        body, meta = build_request(c["system"], c["user"], model=c["model"], endpoint="read", params=c["params"])
        assert meta["full_request_sha256"] == rh, "builder hash != manifest hash"
        tries = 0; final = None
        while tries < max_tries:
            aid = f"{rh}:{rep}:try{tries}"
            guard.reserve(aid)                                  # reserve before EACH try (incl retries)
            resp = transport.send(meta["url_env_var"], meta["key_env_var"], body)
            tries += 1
            if resp.get("ok") and resp.get("usage_total") is not None:
                parsed = json.loads(resp["content"]) if resp.get("content") else {}
                guard.settle_success(aid, rh, rep, resp["usage_total"])
                final = {"ok": True, "returned_model": resp.get("returned_model"), "usage_total": resp["usage_total"],
                         "requested_model": meta["requested_model"], "full_request_sha256": rh,
                         "outbound_max_tokens": body["max_tokens"], "outbound_temperature": body["temperature"],
                         "score": score_one(c, parsed)}
                break
            if resp.get("usage_total") is not None:
                guard.charge_failed_known(aid, resp["usage_total"])  # failed but known usage -> still billed
            else:
                guard.hold_unknown(aid)                              # unknown -> conservative hold, not zero
        rec = {"cell": c["cell"], "replicate": rep, "tries": tries,
               "requested_model": meta["requested_model"], "returned_model": (final or {}).get("returned_model", "unavailable"),
               "outbound_max_tokens": body["max_tokens"], "outbound_temperature": body["temperature"],
               "full_request_sha256": rh, "result": final or {"ok": False}}
        out.append(rec)
        if record is not None: record.append(rec)
    return out

if __name__ == "__main__":
    print("run_cal_v3 is a library + entry; no network call is made on import or here. Use accept_runner.py for the offline acceptance.")
