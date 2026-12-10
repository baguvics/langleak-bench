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


USER_AGENT = None   # set by user_agent(); every request of the package sends it


def user_agent(version):
    """Send "User-Agent: langleak-bench/<version>" with every request of this process, also those of
    eval/run_any.py (through the default opener of urllib). Some proxies (Cloudflare in front of a rented pod)
    refuse the default "Python-urllib/3.x" with HTTP 403 and "error code: 1010"."""
    global USER_AGENT
    USER_AGENT = f"langleak-bench/{version}"
    opener = urllib.request.build_opener()
    opener.addheaders = [("User-Agent", USER_AGENT)]
    urllib.request.install_opener(opener)


def http_error_text(code, body):
    """The text of a failed request, with what a known refusal most likely means."""
    text = f"HTTP {code} {body[:240]}"
    if code == 403 and re.search(r"\b1010\b", body):
        text += (" (Cloudflare error 1010: a proxy in front of the server refused the request by its client "
                 "signature, not the server itself; check the URL and the key, and whether the proxy allows API "
                 "clients)")
    return text


TOOLS_HINT = ("the server refused tool calls; the tool controls are not applicable (neither passed nor failed). "
              "Turn tool calls on in the server (vLLM: --enable-auto-tool-choice and the --tool-call-parser for "
              "your model, for example hermes) and run "
              "the same command again to ask only them, or run with --no-tools if the model has no tool calls")


TOOLS_UNPARSED_HINT = ("the server could not parse the model's tool calls (HTTP 5xx, the model's output does not match "
                       "the tool-call format the server expects); these tool controls are n/a, not a model failure. "
                       "Another chat template, parser or server build may take them")


TOOL_REFUSALS = ("tool choice requires", "does not support tools")   # vLLM, Ollama


def tools_refused(code, body):
    """A request with tools was answered with a client error that is about tools: the server, not the model,
    cannot take tool calls (vLLM without --enable-auto-tool-choice: HTTP 400 '"auto" tool choice requires ...')."""
    text = str(body).lower()
    about_tools = any(m in text for m in TOOL_REFUSALS) or bool(re.search(r"\btools\b", text))
    return code in (400, 404, 422, 501) and about_tools


TOOL_PARSE = re.compile(r"does not match the expected [\w-]* ?format|failed to parse (?:the )?tool[- ]?calls?|"
                        r"tool[- ]?call (?:parse|parsing) (?:error|failed)|error parsing tool[- ]?calls?")


def tools_unparsed(code, body):
    """A request with tools was answered with a server error (5xx) that says the model's output is not in the tool-call
    format the server expects (llama.cpp: HTTP 500 'The model produced output that does not match the expected
    peg-native format'). The server could not take this model's tool calls: n/a, like a refusal. Other 5xx are failures."""
    return isinstance(code, int) and 500 <= code < 600 and bool(TOOL_PARSE.search(str(body).lower()))


# hosts of rented GPU servers: the address names the rented machine, so it is not published
RENTED_PROXIES = (".proxy.runpod.net", ".trycloudflare.com", ".ngrok.io", ".ngrok-free.app", ".ngrok-free.dev",
                  ".ngrok.app", ".ngrok.dev", ".loca.lt", ".lhr.life", ".serveo.net")
RENTED_HOST = "rented server (address removed)"


def is_rented_proxy(host):
    h = str(host or "").lower().rstrip(".")
    return h.endswith(RENTED_PROXIES) or bool(re.search(r"(^|\.)ngrok[\w-]*\.(app|io|dev)$", h))


LAST_ERRORS = {}   # path -> why the probe got no answer there; printed when no server kind was found


def get_json(url, key=None, timeout=5):
    headers = {"Authorization": "Bearer " + key} if key else {}
    if USER_AGENT:
        headers["User-Agent"] = USER_AGENT
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
            return json.loads(r.read().decode("utf8"))
    except urllib.error.HTTPError as e:
        LAST_ERRORS[url] = http_error_text(e.code, e.read().decode("utf8", "replace"))
        return None
    except (urllib.error.URLError, OSError, ValueError) as e:
        LAST_ERRORS[url] = f"{type(e).__name__} {e}"[:200]
        return None


def probe(base, key=None):
    """{"kind", "how", "version", "models"}: kind is llama.cpp, vllm, ollama, lm-studio or unknown; how says what
    identified it; models are the ids of /v1/models (an empty list when the server has no such list)."""
    out = dict(kind="unknown", how="no match", version=None, models=[])
    listed = get_json(base + "/v1/models", key)
    if listed is None and LAST_ERRORS.get(base + "/v1/models", "").startswith("HTTP 403"):
        out["how"] = "/v1/models refused: " + LAST_ERRORS[base + "/v1/models"]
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
    if is_rented_proxy(h):
        return RENTED_HOST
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
