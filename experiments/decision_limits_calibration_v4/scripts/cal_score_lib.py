"""Shared scoring/decision functions (GPT audit section 3.C.4). NO API.

ONE copy of the decision logic, imported by the scorer AND the negative tests, so the tests exercise the real
function instead of a duplicated self-test.
"""
import re

LABELS = {"supported", "contradicted", "insufficient"}

def norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("’", "'")).strip().lower()

def parse_passages(user):
    """Return ({Pid: body}, header). Body is the passage text ONLY (header with CLAIM/DATE is excluded),
    so a quote that appears only in the CLAIM is NOT counted as a passage hit."""
    out = {}
    parts = re.split(r"\n\n\[P(\d+)\] \(source:[^\n]*\)\n", user)
    for i in range(1, len(parts), 2):
        out[f"P{parts[i]}"] = parts[i+1]
    return out, parts[0]

def implied_label(statuses):
    """Three-value conjunction with precedence: contradicted > (not_met|unclear) > all met."""
    st = [s for s in statuses if s]
    if not st: return None
    if any(s == "contradicted" for s in st): return "contradicted"
    if all(s == "met" for s in st): return "supported"
    return "insufficient"

def citation_ok(quote, source_id, passages, header=None, system=None):
    """A citation is OK iff: quote non-empty & >=8 chars (normalized), source_id is a real P-id, and the quote
    appears in THAT passage's body. Returns (ok, flags)."""
    q = norm(quote)
    body = passages.get(source_id)
    ok = bool(q) and len(q) >= 8 and body is not None and q in norm(body)
    flags = {"empty_or_short": not (bool(q) and len(q) >= 8),
             "invalid_pid": body is None,
             "wrong_passage": (not ok) and any(q and len(q) >= 8 and q in norm(b)
                                               for pid, b in passages.items() if pid != source_id),
             "only_in_claim_or_system": (not ok) and bool(q) and len(q) >= 8
                                        and ((header is not None and q in norm(header)) or
                                             (system is not None and q in norm(system)))}
    return ok, flags
