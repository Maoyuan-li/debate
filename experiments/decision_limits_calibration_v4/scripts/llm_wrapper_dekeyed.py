"""DE-KEYED reference wrapper (GPT audit 12527f5/f87aab6 section 3.A.1). NO API, NO secrets.

This mirrors scripts/v06_pilot_llm.py:call() EXACTLY for the 'read' endpoint, but:
  - credentials come from env vars referenced BY NAME only (READ_API_URL / READ_API_KEY); this file never prints,
    logs or embeds a key, auth header value, or keyed URL.
  - build_request() is PURE (no network): it returns the exact outbound body + its canonical hash, so the actual
    outbound parameters (model, temperature, max_tokens, endpoint) can be verified offline against the manifest.
  - the SERVICE-RETURNED model field is logged SEPARATELY from the REQUESTED model/alias (requested_model vs
    returned_model), so an alias can never be silently taken as proof of the underlying model family.

Mapping note: the manifest records params as {"max_output_tokens":1200,...}; the OpenAI-style body key is
"max_tokens". build_request maps max_output_tokens -> body["max_tokens"] so the recorded 1200 IS the value sent.
"""
import hashlib, json, os

def canonical_hash(system, user, model, params):
    return hashlib.sha256(json.dumps(
        {"system": system, "user": user, "model": model, "params": params},
        ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()

def build_request(system, user, model="gpt-6.1-sol", endpoint="read",
                  params=None):
    """Pure. Returns (body, outbound_meta). No network, no secrets.
    params uses the MANIFEST schema: {"temperature":0,"max_output_tokens":1200,"endpoint":"read"}.
    """
    params = params or {"temperature": 0, "max_output_tokens": 1200, "endpoint": "read"}
    body = {"model": model,
            "temperature": params.get("temperature", 0),
            "max_tokens": params.get("max_output_tokens", 1200),   # manifest max_output_tokens -> body max_tokens
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}]}
    meta = {"endpoint": endpoint,
            "url_env_var": "READ_API_URL" if endpoint == "read" else "WP4_API_URL",
            "key_env_var": "READ_API_KEY" if endpoint == "read" else "WP4_API_KEY",
            "requested_model": model,
            "outbound_temperature": body["temperature"],
            "outbound_max_tokens": body["max_tokens"],
            "full_request_sha256": canonical_hash(system, user, model, params)}
    return body, meta

def would_call(system, user, model="gpt-6.1-sol", endpoint="read", params=None, _session=None):
    """Reference of the REAL outbound shape. Does NOT run here (no paid call this round). If ever invoked, it
    reads the key from env BY NAME, never returns or logs it, and records requested vs returned model separately.
    """
    body, meta = build_request(system, user, model, endpoint, params)
    url = os.environ.get(meta["url_env_var"]); key = os.environ.get(meta["key_env_var"])
    if not url or not key:
        return {"status": "no_request", "reason": "endpoint url/key not in env (by name only)", "meta": meta}
    # NOTE: intentionally not executed in the repair round. Shape only:
    #   r = _session.post(url, headers={"Authorization": "Bearer " + key}, json=body, timeout=600)
    #   j = r.json(); returned_model = j.get("model"); usage = j.get("usage", {})
    #   record = {"requested_model": meta["requested_model"], "returned_model": returned_model,
    #             "endpoint": endpoint, "outbound_max_tokens": body["max_tokens"],
    #             "outbound_temperature": body["temperature"], "usage": usage,
    #             "full_request_sha256": meta["full_request_sha256"]}   # NO url, NO key, NO auth header
    return {"status": "would_post", "meta": meta}
