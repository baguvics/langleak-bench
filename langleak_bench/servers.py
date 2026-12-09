"""What kind of server answers at the base URL, which model it serves, and how its host is written down.

The probe only reads: GET /v1/models, and GET /props (llama.cpp), /version (vLLM) and /api/version (Ollama) for a
version string. Every request is allowed to fail; nothing is guessed from a failure except "unknown".

Only llama.cpp and Strata change what is sent (see cli.py, --server): both take top_k, min_p and
chat_template_kwargs. Strata answers /props as well, so the owner of its model list is read first. For the other servers the kind is recorded and
printed; how each of them switches thinking off is not assumed here, so a reasoning model there is caught by the
warning when its answers come back with reasoning.
"""
import ipaddress
import json
import os
import re
import urllib.error
import urllib.request

# owned_by of /v1/models as each server spells it
OWNED_BY = {"llamacpp": "llama.cpp", "strata": "strata", "vllm": "vllm", "library": "ollama",
            "organization_owner": "lm-studio"}


def get_json(url, key=None, timeout=5):
    headers = {"Authorization": "Bearer " + key} if key else {}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
            return json.loads(r.read().decode("utf8"))
    except (urllib.error.URLError, OSError, ValueError):
        return None


def probe(base, key=None):
    """{"kind", "how", "version", "models"}: kind is llama.cpp, vllm, ollama, lm-studio or unknown; how says what
    identified it; models are the ids of /v1/models (an empty list when the server has no such list)."""
    out = dict(kind="unknown", how="no match", version=None, models=[])
    listed = get_json(base + "/v1/models", key)
    data = (listed or {}).get("data") if isinstance(listed, dict) else None
    if isinstance(data, list):
        # chat models only: not an alias of a listed model, not a model that writes images (Strata lists both)
        out["models"] = [str(m.get("id")) for m in data if isinstance(m, dict) and m.get("id") and not m.get("alias_of")
                         and "text" in ((m.get("architecture") or {}).get("output_modalities") or ["text"])]
        owners = {str(m.get("owned_by")) for m in data if isinstance(m, dict)}
        for o in sorted(owners):
            if o in OWNED_BY:
                out.update(kind=OWNED_BY[o], how=f"owned_by {o!r} in /v1/models")
                break
    props = get_json(base + "/props", key)
    if isinstance(props, dict) and ("default_generation_settings" in props or "build_info" in props):
        if out["kind"] == "unknown":
            out.update(kind="llama.cpp", how="/props answers like llama-server")
        out["version"] = props.get("build_info")
    if out["kind"] == "vllm":
        v = get_json(base + "/version", key)
        out["version"] = v.get("version") if isinstance(v, dict) else None
    if out["kind"] in ("ollama", "unknown"):
        v = get_json(base + "/api/version", key)
        if isinstance(v, dict) and v.get("version"):
            out.update(version=v["version"])
            if out["kind"] == "unknown":
                out.update(kind="ollama", how="/api/version answers like Ollama")
    return out


def short_model(s):
    """A model string as it may be written down: a local file path is cut to its file name (llama-server lists the
    path it was started with); a hub id like Qwen/Qwen3-4B is kept."""
    if s is None:
        return None
    s = str(s)
    if re.match(r"^[A-Za-z]:[\\/]", s) or s.startswith(("/", "~", "\\")) or "\\" in s:
        return re.split(r"[\\/]", s)[-1]
    return s


def name_of(model):
    """A file-safe label from a model string: its last path part, without .gguf, other characters as '-'."""
    s = re.split(r"[\\/]", str(model))[-1]
    s = re.sub(r"\.gguf$", "", s, flags=re.I)
    s = re.sub(r"[^A-Za-z0-9._-]+", "-", s).strip("-.")
    return s[:80] or None


def public_host(host):
    """The host of the base URL as it goes into a run file: "local" for a loopback, private or link-local address
    and for names that only resolve inside a network (localhost, no dot, .local, .lan, .internal, .home, a tailnet
    name under .ts.net). Any address that is not global (100.64.0.0/10 included) counts as private."""
    if not host:
        return host
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
        return host if ip.is_global else "local"   # private, loopback, link-local, shared (100.64/10, VPNs) ...
    except ValueError:
        pass
    h = host.lower().rstrip(".")
    private = (".local", ".localhost", ".lan", ".internal", ".home", ".home.arpa", ".ts.net")
    if h == "localhost" or "." not in h or h.endswith(private):
        return "local"
    return host


def split_base(url):
    """Base URL without a trailing /v1 (the runner adds the path), and whether one was removed."""
    u = url.rstrip("/")
    if u.endswith("/v1"):
        return u[:-3], True
    return u, False


if __name__ == "__main__":
    import sys
    print(json.dumps(probe(split_base(sys.argv[1])[0], os.environ.get(sys.argv[2]) if len(sys.argv) > 2 else None), indent=1))
