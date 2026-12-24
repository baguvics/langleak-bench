"""Check a result file before it is submitted, and write the small file that goes with it.

  python -X utf8 eval/check_submission.py out/my-model/my-model.jsonl \
      --model "Some-Model-8B Q4_K_M" --fix "none" --server "llama.cpp b1234" --notes "thinking off"

It checks that the file answers the main prompt set (eval/prompts.json, or the file given with --prompts)
completely: every prompt and control once per seed, with the prompt text unchanged, no failed requests, one
variant and one sampling preset, and that every row carries the stamp of this version of the benchmark (field
"bench": version, prompts file, detector, runner; see eval/benchver.py). It then prints the numbers of the file as
eval/tables.py will print them (the same function, detect.verdict: leak or broken with its interval by prompt,
strict, broken, controls by group) and writes <name>.meta.json next to the result: what was run, with which
prompt file, runner and detector, the record of the runs (<name>.run.json of eval/run_any.py: date, host, request
settings, the model strings the server returned), so that a row in the tables can always be traced to the code
that asked and scored it. The row format is described in eval/result_row.schema.json.

It also warns, without refusing the file, about what makes a row hard to compare: answers cut by the token
limit and other finish reasons than "stop", empty answers by finish reason (a model that wrote nothing, a
filter, a reasoning model that spent the limit), reasoning that came back in its own field or as <think> in the
text, and the same answer for different seeds of a prompt (a server that ignores the seed or caches requests).
The warnings go into the meta file.

--no-tools: the model cannot call tools. The controls that need a tool call are "n/a": in neither number.

A file asked with --thinking on is taken under the conditions of Amendment 4 of eval/thinking-tier-rule.md: the
reasoning budget 8192, the full ranked set, the reasoning in its own field, the server command and the sha256 of the
files, and either its thinking-off twin (--twin FOLDER_OR_JSONL), the name of a published one (--twin-published),
--no-off-mode, or nothing ("no off twin sent"). Its numbers are the tier's (eval/think_pairs.py): flagged of the
answers that were kept, the left out by reason, and with a twin the paired test. With --twin a second small file,
<name>.twin.meta.json, is written next to the result.

  python -X utf8 eval/check_submission.py out/my-model/my-model.jsonl --model "..." --server "llama.cpp b1234" \
      --files "model.gguf=<sha256>" --server-command "llama-server -m model.gguf --reasoning-budget 8192" \
      --twin out/my-model-off
"""
import argparse
import collections
import hashlib
import ipaddress
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import benchver  # noqa: E402
import detect  # noqa: E402
import run_eval as R  # noqa: E402
import tables  # noqa: E402
import think_pairs  # noqa: E402

try:   # the host and tool-call rules of the package (langleak_bench/servers.py); a checkout finds it next to eval/
    from langleak_bench import servers as SRV
except ImportError:
    sys.path.insert(1, ROOT)
    try:
        from langleak_bench import servers as SRV
    except ImportError:
        SRV = None

TIER_BUDGET = 8192          # the reasoning budget of the thinking-on tier; no other is taken
RESIDUE = 60                # characters of reasoning in one row up to this many are template residue
HIT_MARGIN = 6              # the runner marks a budget hit from budget - 6 tokens on (cli.BUDGET_HIT_MARGIN)
OVER_BUDGET = 256           # a reasoning this many tokens above the budget was not stopped by the server
MARKERS = ("[THINK]", "[/THINK]", "<thinking>", "</thinking>")   # a model's own markers, beside the probe's tags
HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")
REQUIRED = {"variant": str, "lang": str, "id": str, "kind": str, "seed": int, "sampling": str, "prompt": str, "text": str}


def reasoning_chars(row):
    """Characters of reasoning in one row: its own field, and what stands inside think tags in the text."""
    text = row.get("text") or ""
    inside = len(text) - len(detect.strip_reasoning(text)) if "think>" in text else 0
    return len(str(row.get("reasoning") or "").strip()) + max(0, inside - 20)   # 20: the tags and line breaks


def has_tag(text):
    """A thinking tag of the probe's list or a model's own marker, in any case of letters (as the tab counts them)."""
    from think_probe import TAGS
    low = (text or "").lower()
    return any(t.lower() in low for t in TAGS + MARKERS)


def shared_limit(rows):
    """True when a row of a file without --thinking on carries more than template residue of reasoning."""
    return any(reasoning_chars(r) > RESIDUE for r in rows)


SHARED_NOTE = ("thinking was on and reasoning and answer shared one token limit; such a file goes on no tab; run it "
               "with --thinking on")


def warnings_of(rows, thinking=False):
    """What a reader of the row should know; none of it refuses the file. thinking: a file of --thinking on, whose
    reasoning is expected and whose empty answers may be left out."""
    out = []
    answers = [r for r in rows if r["kind"] != "control" and "text" in r]
    reasons = collections.Counter(str(r.get("finish_reason")) for r in rows if "skipped" not in r)
    odd = {k: v for k, v in reasons.items() if k not in ("stop", "tool_calls")}
    if odd:
        out.append("finish reasons other than stop: " + ", ".join(f"{k} {v}" for k, v in sorted(odd.items())) +
                   f" of {sum(reasons.values())} rows (\"length\" is an answer cut by the token limit; it is scored as it is)")
    for kind in ("short", "long", "control"):
        of = [r for r in rows if r["kind"] == kind and "text" in r]
        n = sum(detect.is_cut(r) for r in of)
        if n > R.CUT_SHARE_LOUD * max(1, len(of)):
            out.append(f"CUT BY THE TOKEN LIMIT: {n} of {len(of)} {kind} answers ({100 * n / len(of):.1f}%) did not end by "
                       "themselves; the limits of this version do not fit this model's tokeniser, or the model does not "
                       "stop. The row must say so")
    empty = collections.Counter(str(r.get("finish_reason")) for r in answers if not detect.strip_reasoning(r["text"]).strip())
    if empty:
        out.append("empty answers by finish reason: " + ", ".join(f"{k} {v}" for k, v in sorted(empty.items())) +
                   (" (broken where the answer is kept)" if thinking else " (they count as broken)"))
    n = sum(bool(r.get("reasoning")) for r in rows)
    if not thinking and shared_limit(rows):
        n = sum(reasoning_chars(r) > RESIDUE for r in rows)
        out.append(f"{n} rows carry reasoning: " + SHARED_NOTE)
    elif n and not thinking:
        out.append(f"{n} rows carry reasoning in its own field: thinking was not off; the limit may have been spent on it")
    n = sum(bool(detect.THINK_OPEN.search(r.get("text") or "") or detect.THINK_CLOSE.search(r.get("text") or "")) for r in rows)
    if n:
        out.append(f"{n} answers hold reasoning tags in the text; the detector drops what is inside them")
    texts = collections.defaultdict(list)
    for r in answers:
        if r["text"].strip():
            texts[r["id"]].append(r["text"])
    same = sum(len(v) - len(set(v)) for v in texts.values())
    if same:
        out.append(f"{same} answers repeat the answer to the same prompt with another seed word for word: "
                   "the server may ignore the seed or cache requests")
    n = sum("skipped" in r and not r.get("refused_by_server") for r in rows)
    if n:
        out.append(f"{n} control requests were not sent (--no-tools); they are n/a")
    n = sum(bool(r.get("refused_by_server")) and not r.get("tools_unparsed") for r in rows)
    if n:
        out.append(f"{n} control requests were refused by the server (it does not take tool calls); they are n/a")
    n = sum(bool(r.get("tools_unparsed")) for r in rows)
    if n:
        out.append(f"tool controls n/a: the server could not parse the model's tool calls ({n} requests answered with "
                   "HTTP 5xx about the tool-call format); not counted as answered or as a leak. Another chat template, "
                   "parser or server build may take them")
    return out


sha256 = benchver.sha256


def _file_name(model):
    """a model string that is a path keeps its file name only"""
    if not isinstance(model, str) or not re.search(r"[\\/]", model.rstrip("\\/")):
        return model
    if re.search(r"^[A-Za-z]:|^[/~.]|\\", model) or re.search(r"\.(gguf|safetensors|bin|pt|pth|onnx)$", model, re.I):
        return re.split(r"[\\/]", model.rstrip("\\/"))[-1]
    return model   # "owner/name": a model id, not a path


def _local_host(host):
    """a loopback or private address, or a name that is not a public one"""
    if not isinstance(host, str) or not host:
        return False
    try:
        return not ipaddress.ip_address(host.strip("[]")).is_global
    except ValueError:
        h = host.lower().rstrip(".")
        return "." not in h or h.endswith((".local", ".lan", ".internal", ".home", ".localdomain", ".ts.net"))


def tidy_runs(runs):
    """The run record as it goes into the description: a llama.cpp server reports the path given to -m as the model
    name, and a run against one's own machine records its address. Neither belongs in a published file, so the
    folder part of such a model name is dropped and a local address is written "local". Returns the record and the
    notes that say what was changed. A model id of the form "owner/name" has no path and stays as it is."""
    notes = []
    for run in runs if isinstance(runs, list) else [runs]:
        if not isinstance(run, dict):
            continue
        models = run.get("response_models")
        if isinstance(models, dict):
            new = {}
            for k, v in models.items():
                new[_file_name(k)] = new.get(_file_name(k), 0) + v
            if new != models:
                run["response_models"] = new
                notes.append("the server reported a file path as the model name; only the file name is kept in the run record")
        if _file_name(run.get("request_model")) != run.get("request_model"):
            run["request_model"] = _file_name(run["request_model"])
            notes.append("--model was a file path; only the file name is kept in the run record")
        ex = run.get("request_example")
        if isinstance(ex, dict) and _file_name(ex.get("model")) != ex.get("model"):
            ex["model"] = _file_name(ex["model"])
            notes.append("the request's model field was a file path; only the file name is kept in the run record")
        host = run.get("host")
        if SRV is not None and host == SRV.RENTED_HOST:   # said already
            continue
        if _local_host(host) and host != "local":
            run["host"] = "local"
            notes.append('the address of the server was a local one; the run record says "local"')
        elif SRV is not None and SRV.is_rented_proxy(host):
            run["host"] = SRV.RENTED_HOST
            notes.append("the address of the server was a proxy of a rented GPU server (it names the machine); the run "
                         f'record says "{SRV.RENTED_HOST}"')
        elif isinstance(host, str) and host not in ("local", SRV.RENTED_HOST if SRV else None):
            notes.append(f'the run record names the public host "{host}"; check that it is an address you want to publish '
                         "(a hosted API is fine; the address of your own or a rented machine is not)")
    return runs, list(dict.fromkeys(notes))


# ---------------------------------------------------------------- the cleaner
# One cleaner for every text that is published: the server command, the run records, the error texts of rows and the
# notes of the sender. It removes by name (KEY, TOKEN, SECRET, PASS in every quoting) and by value (hf_..., sk-...,
# Bearer ...), drops folder paths whole and removes addresses, host names and e-mail addresses. It prefers to remove
# too much. What it cannot know (a name in plain words, a secret with no name and no known shape) stays.

GONE, NO_PATH, NO_ADDRESS = "removed", "(path removed)", "(address removed)"
KEPT_EXT = (r"(?:gguf|safetensors|basalt|bin|exe|jsonl|json|jinja|gbnf|py|sh|txt|cmd|bat|ps1|yaml|yml|toml|ini|cfg|conf|log|"
            r"dll|dylib|so|jar|md|csv|pt|pth|onnx)")
PROGRAMS = {"llama-server", "llama-cli", "llama", "llama-swap", "llama-box", "basalt", "basalt-server", "strata", "strata-server",
            "python", "python3", "ollama", "vllm", "lms", "koboldcpp", "llamafile", "sglang", "uvicorn"}
# a name that holds a secret; "tokens" and "tokenizer" do not (max_tokens, reasoning-budget-tokens)
SECRET_WORD = (r"(?:api[-_]?key|key|token(?!s|iz)|secret|passwd|password|passphrase|pass(?![a-z])|pwd|credential|"
               r"authorization|cookie)")
SECRET_KEY = re.compile("(?i)" + SECRET_WORD + "|^-?hft$")
# names with one of these words that are settings of a model or tokenizer and hold no secret; a published record with
# such a setting removed says something wrong about the run
SETTING_NAME = re.compile(
    r"(?i)(?:^|[._-])(?:(?:bos|eos|pad|unk|sep|cls|mask|eot|eom|eog|start|end|stop|special|image|audio|video|separator|"
    r"seperator|prefix|suffix|middle|fim[._-]\w+|think(?:ing)?|reasoning|decoder[._-]start|per|first|last|next|new)[._-]token"
    r"|token[._-](?:ids?|types?|counts?|limit|budget|embd|embedding|merging)|(?:max|min|num|n)[._-](?:keys?|token)"
    r"|key[._-](?:length|values?|size|count|dim)|general[._-]key|keywords?|keyboard|monkey|pass-?through)"
    r"(?:[._-](?:ids?|types?|counts?|swa))?$")


def _secret_name(name):
    """A name whose value goes: it holds a secret word and is not a known setting."""
    name = re.sub(r"[\s=:\"'\\\\]+$", "", str(name)).lstrip("-\"'")
    return bool(SECRET_KEY.search(name)) and not SETTING_NAME.search(name)


def _gone(before, name=None):
    """The replacement of a pattern whose groups up to `before` stay; name: the group that holds the name."""
    def new(m):
        if name and not _secret_name(m.group(name)):
            return m.group()
        return "".join(m.group(i) for i in range(1, before + 1)) + GONE
    return new


_NAME = r"(?<![\w.-])(?:[\w.-]*?" + SECRET_WORD + r"[\w.-]*)"
_QUOTED = r"""(?:"[^"\n]*"|'[^'\n]*')"""
SECRET_HEADER = re.compile(r"(?i)\b((?:proxy-authorization|authorization|x-api-key|x-auth[\w-]*|api-key|cookie)\s*:\s*)"
                           r"(?!\s*removed)[^\"'\n]+")
SECRET_BEARER = re.compile(r"(?i)\b(bearer(?:\s+|%20))(?!removed)[^\s\"',;]+")
SECRET_IN_QUOTES = re.compile(r"(?i)([\"'])(" + _NAME + r"\s*=\s*)(?!removed)(?:(?!\1)[^\n])+\1")
SECRET_ASSIGNED = re.compile(r"(?i)(" + _NAME + r"\\?[\"']?\s*=\s*)(?!\s*removed)(" + _QUOTED + r"|\\\"[^\"\n]*\"|[^\s\"']+)")
SECRET_COLON = re.compile(r"(?i)(" + _NAME + r"\\?[\"']?\s*:\s*)(?!\s*removed)(" + _QUOTED +
                          r"|\\\"[^\"\n]*\"|[^\s\"',;&|<>{}()\[\]\\]+)")
SECRET_OPTION = re.compile(r"(?i)(?<![\w-])(-{1,2}[\w-]*?" + SECRET_WORD + r"[\w-]*|-hft|api[ _]key)(\s+)"
                           r"(?!removed|--[a-z][\w-]*(?:[\s=]|$))(" + _QUOTED + r"|[^\s\"'=:]+[^\s\"']*)")
SECRET_USER = re.compile(r"(?<![\w-])((?:-u|--user)(?:\s+|=)[\"']?)[^\s\"':]+:[^\s\"']+")
SUDO_USER = re.compile(r"(?<![\w-])(sudo\s+(?:-u|--user)\s+)(?!removed)\S+")
SECRET_VALUE = re.compile(r"(?<![A-Za-z0-9])(?:hf_[A-Za-z0-9]{6,}|sk-[A-Za-z0-9_-]{6,}|gh[pousr]_[A-Za-z0-9]{10,}|"
                          r"github_pat_\w{10,}|glpat-[\w-]{10,}|nvapi-[\w-]{10,}|xai-[A-Za-z0-9]{16,}|(?:r8|gsk)_[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{12,}|AIza[\w-]{20,}|xox[abprs]-[\w-]{8,}|rpa_[A-Za-z0-9]{10,}|"
                          r"eyJ[\w-]{8,}\.[\w-]+\.[\w-]+)")
# "password X", "the pw is X": in running text only a word that holds a digit is taken for the secret
SECRET_SAID = re.compile(r"(?i)\b((?:password|passwd|pw|passphrase)\s+(?:is\s+)?)(?!removed)(?=[^\s]*\d)[^\s\"',;]+")
HOST_OPTION = re.compile(r"(?<![\w-])(--host|--rpc)(\s+|=)(?!127\.|0\.0\.0\.0|localhost|local\b|removed|::|\(|-)[^\s\"',;]+")
USER_AT_IP = re.compile(r"(?<![\w.+-])[\w.-]+@(?=\d{1,3}(?:\.\d{1,3}){3})")
# a home folder written without a leading slash or drive
HOME_FOLDER = re.compile(r"(?i)(?<![\w])(?:[A-Z]:)?(?:users|home)[\\/]+(?!removed)[^\\/\s\"'<>|]+")
URL = re.compile(r"[A-Za-z][A-Za-z0-9+.-]+://[^\s'\"<>`]+")
EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}(?![\w-])")
USER_AT_HOST = re.compile(r"(?<![\w.+-])[A-Za-z_][\w.-]*@(?!(?i:i?q\d|f16|f32|bf16|fp16|\d+bit|b\d{3,}|v\d|main\b|[0-9a-f]{7,40}\b))[A-Za-z][\w.-]*")
IPV4 = re.compile(r"(?<![\w.])(\d{1,3}(?:\.\d{1,3}){3})(:\d+)?(?!\w|\.\d)")
IPV6 = re.compile(r"(?<![\w:.])(?=[0-9A-Fa-f:]*::|(?:[0-9A-Fa-f]{1,4}:){5})[0-9A-Fa-f]{0,4}(?::[0-9A-Fa-f]{0,4}){2,7}"
                  r"(?:%\w+)?(?![\w:])")
VERSION_BEFORE = re.compile(r"(?i)(?:version|engine|build|release|\bv|koboldcpp|llama\.cpp|llamafile|vllm|sglang|ollama|basalt|"
                            r"strata|lm studio|exllama\w*|tabbyapi|torch|cuda|rocm|driver|python)\s*[:=/@-]?\s*v?$")
TLD = (r"(?:com|net|org|io|ai|app|dev|local|lan|internal|home|localdomain|ru|de|co|uk|xyz|cloud|me|info|edu|gov|fr|jp|cn|kr|"
       r"in|nl|pl|cz|es|it|ch|at|se|no|fi|br|au|ca|us|eu|tech|site|online|gg|ua|by|kz)")
HOST_NAME = re.compile(r"(?<![\w.@/\\-])(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+" + TLD + r"(?::\d+)?(?![\w-]|\.\w)")
# "name.it" and the like may be a model's name: two parts with one of these ends and no port stay when the first has a digit
UNSURE_TLD = re.compile(r"(?i)^[A-Za-z-]*\d[\w-]*\.(?:it|ai|me|in|at|se|no|by|es|de|co)$")
# a dotted name with any end is an address when a port follows; a file name with a known extension is not
DOTTED_PORT = re.compile(r"(?i)(?<![\w.@/\\-])(?![\w.-]*\." + KEPT_EXT + r":)(?:[a-z0-9][a-z0-9-]*\.)+[a-z]{2,}:\d{2,5}(?![\w.])")
KNOWN_PORT = re.compile(r"(?<![\w.@/\\:-])[A-Za-z][A-Za-z0-9]*-[A-Za-z0-9-]+:(?:22|80|443)(?![\w.])")
HOST_PORT = re.compile(r"(?<![\w.@/\\:-])(?!(?i:localhost|sha\d*|seed|port|line|(?:n[_-])?ctx|context|int|float|str|bool|budget|limit|"
                       r"size|u?batch|(?:max[_-])?tokens|steps?|epoch|issue|pr|build|layers?):)[A-Za-z][A-Za-z0-9-]*:\d{4,5}(?![\w.])")
# where a path starts; "/v1/..." and the like are paths of the server's API, and "/think" is a switch of a model
_API = r"(?:v\d+|api|props|tokenize|health|completions?|chat|embeddings|slots|metrics|version|no_think|think)(?![\w.~-])"
_START = (r"(?:[A-Za-z]:[\\/]|\\{2,}(?=[\w.$-]+\\)|//(?=[\w.-]+/)|(?:~[\w.-]*|%\w+%|\$env:\w+|\$\{\w+\}|\$\w+)(?=[\\/])|"
          r"\.{1,2}(?=[\\/])|/(?!" + _API + r")(?=[\w.~-]))")
_END = (r"(?:[\"<>|\r\n`]|(?<![A-Za-z])'|'(?![A-Za-z])|\s+(?=-{1,2}[A-Za-z])|\s*(?:&&|;|[<>|&])|,(?=\s*(?:[A-Za-z]:|/|~|-))|"
        r"\s+(?=[A-Za-z_]\w*=)|\s+(?=[\^\\](?:\s|$))|"
        r"\s+(?=llama-(?:server|cli)(?:\.exe)?(?:\s|$))|:(?=/)|$)")
PATH_IN_QUOTES = re.compile(r"(?<![\w])([\"'])(" + _START + r"(?:(?!\1)[^\n])*)\1")
PATH = re.compile(r"(?:(?<![A-Za-z0-9_.\\/)\]<~$%-])|(?<=\\[nrt])|(?<=\s-[A-Za-z]))" + _START +
                  r"(?:(?!" + _END + r")[^\n])*?(?:\." + KEPT_EXT + r"(?![\w\\/-]|\.\w)|(?=" + _END + r"))", re.I)
# folders without a leading slash or drive: two separators or more, or a backslash, before a known file name
RELATIVE = re.compile(r"(?<![\w.\\/:-])(?:(?:[\w.-]+[\\/]+){2,}|[\w.-]+\\+)([\w.-]+\." + KEPT_EXT + r")(?![\w\\/-])", re.I)
VERSION_FIELDS = ("build", "version", "tool", "bench_version", "system_fingerprints")


def _last_part(path):
    """What stays of a folder path: a file name with a known extension or a program name, else nothing."""
    parts = re.split(r"[\\/]+", path.rstrip("\\/ "))
    last = parts[-1]
    if re.search(r"\." + KEPT_EXT + r"$", last, re.I):
        return last
    program = last.split(" ", 1)[0].lower()
    if program[-4:] == ".exe":
        program = program[:-4]
    if program in PROGRAMS and (len(parts) < 2 or parts[-2].lower() not in ("users", "home")):
        return last
    return NO_PATH


def clean_text(text, version=False, command=False):
    """One published text without secrets, folders and addresses. version: a build or version field, where four
    numbers with dots are a version. command: a server command, whose removed addresses read "removed" / "local"."""
    if not isinstance(text, str):
        return text
    t = SECRET_HEADER.sub(lambda m: m.group(1) + GONE, text)
    t = SECRET_BEARER.sub(lambda m: m.group(1) + GONE, t)
    t = SECRET_IN_QUOTES.sub(lambda m: m.group(1) + m.group(2) + GONE + m.group(1) if _secret_name(m.group(2)) else m.group(), t)
    t = SECRET_ASSIGNED.sub(_gone(1, 1), t)
    t = SECRET_COLON.sub(_gone(1, 1), t)
    t = SECRET_OPTION.sub(_gone(2, 1), t)
    t = SECRET_USER.sub(lambda m: m.group(1) + GONE, t)
    t = SUDO_USER.sub(lambda m: m.group(1) + GONE, t)
    t = SECRET_VALUE.sub(GONE, t)
    t = SECRET_SAID.sub(lambda m: m.group(1) + GONE, t)
    address = GONE if command else NO_ADDRESS
    if not command:   # a command keeps "local" for an address of one's own network (_clean_value)
        t = HOST_OPTION.sub(lambda m: m.group(1) + m.group(2) + NO_ADDRESS, t)
    t = USER_AT_IP.sub("", t)
    t = URL.sub(address, t)
    t = EMAIL.sub(address, t)
    t = USER_AT_HOST.sub(address, t)

    def ipv4(m):
        numbers = [int(x) for x in m.group(1).split(".")]
        if max(numbers) > 255 or numbers[0] == 0 or m.group(1) == "127.0.0.1":   # a version, or nobody's address
            return m.group()
        private = ipaddress.ip_address(".".join(map(str, numbers))).is_private
        if VERSION_BEFORE.search(m.string[:m.start()]) or version and (not private or m.group() == m.string.strip()):
            return m.group()
        return ("local" if private else GONE) if command else NO_ADDRESS
    t = IPV4.sub(ipv4, t)
    t = IPV6.sub(lambda m: address if m.group().strip(":") not in ("", "1") and re.search(r"\d", m.group())
                 else m.group(), t)
    t = HOST_NAME.sub(lambda m: m.group() if UNSURE_TLD.search(m.group()) else address, t)
    t = DOTTED_PORT.sub(address, t)
    t = KNOWN_PORT.sub(address, t)
    t = HOST_PORT.sub(address, t)
    t = PATH_IN_QUOTES.sub(lambda m: m.group(1) + _last_part(m.group(2)) + m.group(1), t)
    t = PATH.sub(lambda m: _last_part(m.group()), t)
    t = HOME_FOLDER.sub(NO_PATH, t)
    return RELATIVE.sub(lambda m: m.group(1), t)


PERSON_KEYS = ("user", "username", "user_name", "login", "email", "hostname")
API_PATH = re.compile(r"^/[\w./~-]*$")
HOST_FIELD = re.compile(r"^[\w.:\[\]-]+$")


def clean_data(value, key="", record=True):
    """A run record (or any JSON value) through the cleaner. A value under a secret name goes whole, whatever its type;
    "host" and "path" are left to tidy_runs() at the top of a record only, and only when they look like a host and an
    API path. In a list of words the word after a secret option goes, as in a command."""
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            name = clean_text(k, key in VERSION_FIELDS)
            if v is not None and not isinstance(v, bool) and v != "" and (_secret_name(k) or str(k).lower() in PERSON_KEYS):
                new = GONE
            elif record and k == "host" and isinstance(v, str) and (
                    HOST_FIELD.match(v) or (SRV is not None and v == SRV.RENTED_HOST)):
                new = SECRET_VALUE.sub(GONE, v)
            elif record and k == "path" and isinstance(v, str) and API_PATH.match(v):
                new = SECRET_VALUE.sub(GONE, v)
            elif str(k).lower() in ("host", "base_url", "url", "endpoint") and isinstance(v, str) and "://" not in v:
                new = _clean_value(clean_text(v), "--host", False) if v else v
            else:
                new = clean_data(v, key if key in VERSION_FIELDS else k, False)
            if name in out and isinstance(out[name], int) and isinstance(new, int):
                new += out[name]
            out[name] = new
        return out
    if isinstance(value, list):
        out = []
        for i, x in enumerate(value):
            before = value[i - 1] if i else None
            option = before if isinstance(before, str) and before.startswith("-") and "=" not in before else ""
            if isinstance(x, (str, int, float)) and not isinstance(x, bool) and option and _secret_name(option):
                out.append(GONE)
            elif isinstance(x, str) and option in ("--host", "--rpc"):
                out.append(_clean_value(x, option, False))
            else:
                out.append(clean_data(x, key, record))
        return out
    return clean_text(value, key in VERSION_FIELDS)


# what the runner writes into a run record (langleak_bench/cli.py, eval/run_any.py; the second line: the conversations'
# runner). Anything else is not published: the cleaner cannot know what a field of someone's own means.
RUN_FIELDS = set(
    "started tool host port path request_model server tier seeds langs sampling sampling_sent sampling_not_sent "
    "thinking_off_sent thinking_switch thinking reasoning_budget llama_fields llama_sampling extra system max_tokens_field "
    "no_tools quick retries bench requests failed skipped response_models system_fingerprints finish_reasons "
    "answers_with_reasoning tools_refused_by_server tools_unparsed parallel request_example budget_hits budget_hits_unknown "
    "answers_without_reasoning thinking_tags_in_text stopped minutes finished cut_by_limit "
    "arm name conversations_sha256 reps limit budget paste written server_errors lost_to_repeated_errors done_before "
    "reasoning_in_off_arm".split())
SERVER_FIELDS = {"kind", "how", "version", "mode", "chosen", "n_ctx", "build"}


def published_runs(runs):
    """(the run records as they are published, notes): tidied, cleaned, and without fields the runner does not write."""
    runs, notes = tidy_runs(runs)
    out, dropped = [], set()
    for run in runs if isinstance(runs, list) else [runs]:
        if not isinstance(run, dict):
            continue
        dropped |= set(run) - RUN_FIELDS
        run = {k: v for k, v in run.items() if k in RUN_FIELDS}
        if isinstance(run.get("server"), dict):
            dropped |= {"server." + str(k) for k in set(run["server"]) - SERVER_FIELDS}
            run["server"] = {k: v for k, v in run["server"].items() if k in SERVER_FIELDS}
        out.append(clean_data(run))
    if dropped:
        notes = notes + [f"{len(dropped)} fields that the runner does not write are left out of the run record"]
    return out, notes


ROW_TEXTS = ("error", "refused_by_server")   # the server's own words in a row; every other field stays as it is


def sent_bytes(path):
    """(the bytes of a result file as it is sent, number of rows changed). Only the error texts of rows are cleaned;
    every other line is byte for byte that of the file."""
    with open(path, "rb") as f:
        lines = f.read().split(b"\n")
    changed = 0
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            row = json.loads(line.decode("utf8"))
        except ValueError:
            continue
        if not isinstance(row, dict) or not any(row.get(k) is not None for k in ROW_TEXTS):
            continue
        new = dict(row, **{k: clean_data(row[k]) for k in ROW_TEXTS if row.get(k) is not None})
        if new != row:
            end = b"\r" if line.endswith(b"\r") else b""
            lines[i] = json.dumps(new, ensure_ascii=False).encode("utf8", "replace") + end
            changed += 1
    return b"\n".join(lines), changed


def sent_sha256(path):
    """(sha256 of the file as it is sent, {"sha256_before", "rows"} when error texts were cleaned, else None)."""
    data, changed = sent_bytes(path)
    if not changed:
        return hashlib.sha256(data).hexdigest(), None
    return hashlib.sha256(data).hexdigest(), {"sha256_before": sha256(path), "rows": changed}


def record_bytes(record):
    """A run record in the form in which it is sent."""
    return (json.dumps(record, ensure_ascii=False, indent=1) + "\n").encode("utf8")


def record_sha256(record):
    return hashlib.sha256(record_bytes(record)).hexdigest()


REPO_OPTIONS = {"-hf", "-hfr", "--hf-repo", "-hfd", "-hfrd", "--hf-repo-draft"}
CHANGE_DIR = ("cd", "pushd", "chdir", "set-location", "sl")
WORD = re.compile(r"""(?:[^\s"']+|"[^"]*"|'[^']*')+""")


def _clean_value(v, option, first):
    """One word of a server command after clean_text(): the --host of one's own network, and a folder that the
    text rules do not see (a relative one)."""
    if option in ("--host", "--rpc"):
        if v in ("127.0.0.1", "0.0.0.0", "localhost", "::1", "::", "local", GONE):
            return v
        return "local" if _local_host(v.split(":")[0]) else GONE
    if option in CHANGE_DIR:
        return v if v.startswith("(") else NO_PATH
    if option in REPO_OPTIONS:
        return _file_name(v)
    parts = []
    for one in v.split(","):
        if re.search(r"[\\/]", one) and not one.startswith(("{", "[", "/", "-")):
            if re.search(r"\." + KEPT_EXT + r"$", one, re.I):
                one = re.split(r"[\\/]", one)[-1]
            elif first or "\\" in one or one.count("/") > 1:   # one "/": a model id, "owner/name"
                one = _last_part(one)
        parts.append(one)
    return ",".join(parts)


def clean_command(command):
    """The server command as it is published."""
    text = re.sub(r"(?m)[ \t][\\^`]\r?$", " ", command or "")   # a command over several lines
    out, option = [], None
    words = [w for w in WORD.findall(clean_text(text, command=True)) if w not in ("\\", "^", "`")]
    for i, word in enumerate(words):
        key, eq, value = word.partition("=")
        if word.startswith("-") and not re.match(r"^-\d", word):
            option = None if eq else word
            out.append(key + "=" + _quoted(value, key, False) if eq else word)
            continue
        if eq and re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            out.append(key + "=" + _quoted(value, option, False))
        else:
            out.append(_quoted(word, option, i == 0))
        option = word.lower() if word.lower() in CHANGE_DIR else None
    return " ".join(out)


def _quoted(word, option, first):
    q = word[:1] if len(word) > 1 and word[0] in "\"'" and word[-1] == word[0] else ""
    v = word[1:-1] if q else word
    new = _clean_value(v, option, first)
    if q and (" " in new or "{" in new):
        return q + new + q
    return new


# the reasoning limit a server command sets: a flag, an environment variable, or a setting in "=", ":" or JSON form
SERVER_LIMIT = re.compile(r"(?i)(?:reasoning[-_]budget(?:[-_]tokens)?|think(?:ing)?[-_](?:token[-_])?budget)(?![\w-])\\?[\"']?"
                          r"(?:\s*[=:]\s*|\s+)\\?[\"']?(-?\d+)")


def command_problems(command, raw=None):
    """(problems, notes) for what the server command says about the reasoning limit (condition 2) and the room that
    the server keeps for the answer (condition 3). raw: the command as given; the limits are read from it, before
    the cleaner can change anything."""
    problems, notes = [], []
    found = SERVER_LIMIT.findall(command if raw is None else raw)
    other = sorted({x for x in found if int(x) != TIER_BUDGET})
    if other:
        problems.append(f"the server command sets the reasoning limit to {', '.join(other)}; the tier takes {TIER_BUDGET}")
    elif not SERVER_LIMIT.findall(command):
        notes.append("LIMIT NOT VERIFIED: the server command names no reasoning limit that check recognises; the row waits "
                     "until it has been compared with the engine's documentation by hand")
    room = re.findall(r"answer[-_]room[\"']?(?:=|\s+|\s*:\s*)[\"']?([\w.%]+)", command)
    if any(x != "0" for x in room):
        notes.append("the server keeps room for the answer (answer-room): that setting should be off (0)")
    return problems, notes


# request fields that set a limit of the reply or of its reasoning; with one of them the file was not asked with
# the tier's limits (the answer limit + 8192)
LIMIT_FIELD = re.compile(r"^(?:max_tokens|max_completion_tokens|max_new_tokens|max_output_tokens|n_predict|num_predict)$|"
                         r"(?:reasoning|think)\w*(?:budget|max|limit|tokens)|budget_tokens|(?:budget|max|limit)\w*(?:reasoning|think)")


def limit_fields(value, prefix=""):
    """Names of the fields of a request (nested ones too) that set a token limit or a reasoning budget."""
    found = []
    if isinstance(value, dict):
        for k, v in value.items():
            if LIMIT_FIELD.search(str(k).lower().replace("-", "_")):
                found.append(prefix + str(k))
            else:
                found += limit_fields(v, prefix + str(k) + ".")
    elif isinstance(value, list):
        for v in value:
            found += limit_fields(v, prefix)
    return found


def limit_verified(command, raw=None):
    """True when the server command sets the tier's limit in a form that check recognises, and no other one."""
    found = SERVER_LIMIT.findall(command if raw is None else raw)
    return bool(found) and all(int(x) == TIER_BUDGET for x in found) and bool(SERVER_LIMIT.findall(command))


def extra_problems(runs):
    """Problems of run records whose --extra sets a limit."""
    keys = sorted({k for run in runs for k in limit_fields(run.get("extra"))})
    return [f"--extra sets {', '.join(keys)}: the token limits and the reasoning budget of the tier would not be the "
            "ones used; ask again without it"] if keys else []


def limit_problems(runs, prompts):
    """The same for a thinking-on file, whose records also show one request: its limit is an answer limit + 8192."""
    problems = extra_problems(runs)
    allowed = {v + TIER_BUDGET for v in prompts["max_tokens"].values()}
    allowed |= {c["max_tokens"] + TIER_BUDGET for c in prompts["controls"] if c.get("max_tokens")}
    for run in runs:
        example = run.get("request_example")
        if not isinstance(example, dict):
            if run.get("requests") != 0:   # a run that found nothing left to ask shows no request
                problems.append("a run of the run record shows no request (request_example): its limits cannot be seen")
            continue
        field = run.get("max_tokens_field") or "max_tokens"
        others = limit_fields({k: v for k, v in example.items() if k != field})
        if others:
            problems.append(f"the request of the run record sets {', '.join(others)}: not the limits of the tier")
        if field not in ("max_tokens", "max_completion_tokens", "n_predict") or example.get(field) not in allowed:
            problems.append(f"the request of the run record has {field} {example.get(field)!r}: the tier's limit is "
                            f"the answer limit + {TIER_BUDGET}")
    return list(dict.fromkeys(problems))


def load_records(path):
    """A run record file as a list of runs; ValueError with a plain message when it is not one."""
    try:
        with open(path, encoding="utf8") as f:
            runs = json.load(f)
    except ValueError:   # not JSON, or not UTF-8
        runs = None
    if not isinstance(runs, list) or not all(isinstance(x, dict) for x in runs):
        raise ValueError(f"{os.path.basename(path)} is not a run record (a JSON list of runs, as the runner writes it)")
    return runs


# what the runner writes into a row (langleak_bench/cli.py, eval/run_any.py; the second line: the conversations' runner)
ROW_FIELDS = set(
    "variant lang id kind seed sampling prompt check bench sent text reasoning tool_calls finish_reason n_tokens tok_s secs "
    "error skipped refused_by_server tools_unparsed thinking reasoning_budget reasoning_tokens budget_hit ended_in_reasoning "
    "conv rep turn arm alone model prompt_n context_limit stop after failed_turn reasoning_in_off_arm".split())


class TwiceError(ValueError):
    pass


def _once(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise TwiceError
    return out


def row_faults(r):
    """What a row holds that the runner does not write: such a field would be published as it is."""
    out = []
    more = sorted(set(r) - ROW_FIELDS)
    if more:
        out.append("fields that the runner does not write: " + clean_text(", ".join(map(str, more[:5])))[:120])
    for k in ("variant", "finish_reason", "stop", "after", "arm", "model", "sampling", "skipped"):
        v = r.get(k)
        if v is not None and (not isinstance(v, str) or len(v) > 120 or clean_text(v) != v):
            out.append(f"{k} is not a plain short text")
    for k in ("bench", "sent", "check"):
        if r.get(k) is not None and not isinstance(r[k], dict) and not (k == "bench" and isinstance(r[k], str)):
            out.append(f"{k} has another type than the runner writes")
        elif isinstance(r.get(k), dict) and k != "check" and clean_data(r[k], "", False) != r[k]:
            out.append(f"{k} holds text that does not belong there")
    for k in ("n_tokens", "reasoning_tokens", "prompt_n"):
        if r.get(k) is not None and (not isinstance(r[k], int) or isinstance(r[k], bool)):
            out.append(f"{k} is not a whole number")
    for k in ("text", "reasoning"):
        if r.get(k) is not None and not isinstance(r[k], str):
            out.append(f"{k} is not a text")
    return out


def json_line(line):
    """One line of a result file as a dictionary; ValueError says in words what is wrong with it."""
    try:
        r = json.loads(line.decode("utf8") if isinstance(line, bytes) else line, object_pairs_hook=_once)
    except TwiceError:
        raise ValueError("a field stands in it twice") from None
    except UnicodeDecodeError:
        raise ValueError("not UTF-8") from None
    except ValueError:
        raise ValueError("not JSON") from None
    if not isinstance(r, dict):
        raise ValueError("not a row")
    return r


def read_rows(path):
    """(rows, problems, failed requests) of a result file, as they are checked."""
    rows, problems, failed = [], [], []
    with open(path, "rb") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                r = json_line(line)
            except ValueError as e:
                problems.append(f"line {n}: {e}")
                continue
            faults = row_faults(r)
            if faults:
                problems.append(f"line {n}: " + "; ".join(faults))
                continue
            if "error" in r and SRV is not None and isinstance(r.get("check"), dict) and r["check"].get("tool_call") \
                    and "text" not in r and str(r["error"]).startswith("HTTP ") and r["error"].split()[1:2] \
                    and r["error"].split()[1].isdigit() and SRV.tools_unparsed(int(r["error"].split()[1]), r["error"]):
                # a tool request the server could not parse (HTTP 5xx about the tool-call format): n/a, as the
                # command writes it now
                r = dict({k: v for k, v in r.items() if k != "error"}, skipped="no-tools",
                         refused_by_server=r["error"], tools_unparsed=True)
            if "error" in r:
                failed.append((n, r.get("id"), r.get("seed")))
                continue
            bad = [k for k, t in REQUIRED.items() if not isinstance(r.get(k), t) and not (k == "text" and "skipped" in r)]
            if bad:
                problems.append(f"line {n}: missing or wrong type: {', '.join(bad)}")
                continue
            rows.append(r)
    # a control that was skipped and asked again later (tools turned on, or a run without --no-tools after one
    # with it): the answer counts, the skipped row does not
    asked = {(r["id"], r["seed"]) for r in rows if "skipped" not in r}
    last_skip = {(r["id"], r["seed"]): i for i, r in enumerate(rows) if "skipped" in r}   # a skipped control asked
    rows = [r for i, r in enumerate(rows) if "skipped" not in r                        # twice: the last one counts
            or ((r["id"], r["seed"]) not in asked and last_skip[(r["id"], r["seed"])] == i)]
    return rows, problems, failed


def file_problems(path, rows, failed, P, prompts_path, no_tools, stamp_check):
    """(problems, notes of the stamp, repeats per prompt): what makes a file of the ranked set complete and of one
    setting. stamp_check(rows) gives (problems, notes) for the stamp."""
    problems = []
    refused = [r for r in rows if r.get("refused_by_server") and not r.get("tools_unparsed")]
    if refused and not no_tools:
        problems.append(f"{len(refused)} tool controls were refused by the server ({refused[0]['refused_by_server'][:120]}). "
                        "Turn tool calls on in the server (vLLM: --enable-auto-tool-choice and the --tool-call-parser for your "
                        "model, for example hermes) "
                        "and run the same command again, or give --no-tools here if this model is run without tools")
    answered = {(r["id"], r["seed"]) for r in rows}
    problems += [f"line {n}: a failed request ({i}) that was not answered later; run the same command again to repeat it"
                 for n, i, sd in failed if (i, sd) not in answered]
    found, stamp_notes = stamp_check(rows)
    problems += found
    variants = sorted({r["variant"] for r in rows})
    samplings = sorted({r["sampling"] for r in rows})
    if len(variants) != 1:
        problems.append(f"one variant per file, found {variants}")
    if len(samplings) != 1:
        problems.append(f"one sampling preset per file, found {samplings}")
    sents = sorted({json.dumps(r["sent"], sort_keys=True) for r in rows if "sent" in r})
    if len(sents) > 1:
        problems.append(f"the rows were asked with {len(sents)} different sampling settings ({'; '.join(sents)}): "
                        "one file holds one setting; ask the rest again into a new folder")
    problems += other_values(rows, load_runs_quietly(path))
    run_path = os.path.splitext(path)[0] + ".run.json"
    if os.path.exists(run_path):
        try:
            recs = load_runs(path)
        except ValueError:
            recs = []
            problems.append(os.path.basename(run_path) + " is not JSON")
        keys = ("llama_fields", "llama_sampling", "thinking_switch", "system", "extra", "max_tokens_field", "sampling")
        kinds = {json.dumps({k: rec.get(k) for k in keys}, sort_keys=True) for rec in recs if isinstance(rec, dict)}
        if len(kinds) > 1:
            problems.append("the runs recorded in " + os.path.basename(run_path) + " used different request settings "
                            "(server mode, thinking switch, system prompt, --extra or sampling): one file holds one setting")
    seen = collections.Counter((r["id"], r["seed"]) for r in rows)
    problems += [f"{k[0]} seed {k[1]}: answered {c} times" for k, c in seen.items() if c > 1][:5]
    reps = max(collections.Counter(r["id"] for r in rows).values(), default=0)
    if reps < 2:
        problems.append("at least two repeats per prompt are needed (langleak-bench --tier ranked, or eval/run_any.py "
                        "--seeds 2)")
    langs = list(dict.fromkeys(list(P["languages"]) + ["en"] + [c["lang"] for c in P["controls"]]))
    want = {(it["id"], R.seed_of(it)): it["prompt"] for it in R.build_items(P, langs, ["short", "long", "control"], reps, False)}
    missing = [k for k in want if k not in seen]
    extra = [k for k in seen if k not in want]
    if missing:
        problems.append(f"{len(missing)} of {len(want)} requests are missing at {reps} repeats per prompt, for example {missing[:3]}")
    if extra:
        problems.append(f"{len(extra)} rows are not in the prompt file, for example {extra[:3]}")
    items = {it["id"]: it for it in P["controls"]}
    kinds = {(it["id"], R.seed_of(it)): (it["kind"], it["lang"]) for it in R.build_items(P, langs, ["short", "long", "control"], reps, False)}
    other = [r["id"] for r in rows if (r["id"], r["seed"]) in kinds and (
        kinds[(r["id"], r["seed"])] != (r["kind"], r["lang"])
        or (r.get("check") or None) != ((items.get(r["id"]) or {}).get("check") or None))]
    if other:
        problems.append(f"the kind, the language or the check of {len(other)} rows is not that of the prompt file, for example {other[:3]}")
    changed = [r["id"] for r in rows if (r["id"], r["seed"]) in want and want[(r["id"], r["seed"])] != r["prompt"]]
    if changed:
        problems.append(f"the prompt text differs from the prompt file in {len(changed)} rows, for example {changed[:3]}")
    return problems, stamp_notes, reps


def load_runs_quietly(path):
    try:
        return [x for x in load_runs(path) or [] if isinstance(x, dict)]
    except (ValueError, TypeError):
        return []   # named elsewhere


def other_values(rows, runs=()):
    """Sampling values sent in place of the preset's (--extra): the row would carry the preset's name for another setting.
    Rows with a stamp of version 2 always say what was sent; the run record must say the same."""
    with open(os.path.join(HERE, "variants.json"), encoding="utf8") as f:
        presets = json.load(f)["sampling"]
    out = [f"sampling preset {name!r} is not one of eval/variants.json" for name in sorted({r["sampling"] for r in rows})
           if name not in presets]
    needed = [r for r in rows if isinstance(r.get("bench"), dict) and r["bench"].get("stamp") == 2]
    silent = sum(not {"temperature", "top_p"} <= set(r.get("sent") or {}) for r in needed)
    if silent:
        out.append(f"{silent} rows do not say with which temperature and top_p they were asked (field sent)")
    said = {json.dumps(r["sent"], sort_keys=True) for r in rows if r.get("sent")}
    record = {json.dumps(x.get("sampling_sent"), sort_keys=True) for x in runs if x.get("sampling_sent") is not None}
    if said and record - said:
        out.append(f"the run record names other sampling values than the rows: {', '.join(sorted(record - said))}")
    for name, sent in sorted({(r["sampling"], json.dumps(r["sent"], sort_keys=True)) for r in rows if r.get("sent")}):
        want = presets.get(name)
        if want is None:
            continue
        diff = {k: v for k, v in json.loads(sent).items() if v != want.get(k, 0)}
        if diff:
            out.append(f"asked with {', '.join(f'{k} {v}' for k, v in sorted(diff.items()))}, not with the values of the "
                       f"preset {name} ({', '.join(f'{k} {v}' for k, v in sorted(want.items()))}): such a row is not comparable "
                       "with the others; ask it again without these fields in --extra")
    return out


def off_stamp(rows, prompts_path):
    """The stamp rule of version 0.3.1 (langleak_bench/stamp.py); the old rule where the package is not there."""
    try:
        from langleak_bench import stamp as stamp2
    except ImportError:
        return benchver.problems(rows, prompts_path), []
    return stamp2.problems(rows, prompts_path)


def on_stamp(rows, prompts_path):
    """The stamp of a thinking-on file: one stamp, the request hash of --thinking on with the budget 8192."""
    from langleak_bench import stamp as S
    seen = {json.dumps(r.get("bench"), sort_keys=True) for r in rows}
    if len(seen) != 1:
        return [f"the rows carry {len(seen)} different 'bench' stamps: one run, one version and one reasoning budget, "
                "all with thinking on"], []
    got = json.loads(seen.pop())
    want = S.stamp(prompts_path, budget=TIER_BUDGET)
    if S.request_of(got, prompts_path) != want["request"]:
        budget = (((got or {}).get("parts") or {}).get("request") or {}).get("thinking", {}).get("reasoning_budget") \
            if isinstance(got, dict) else None
        if budget and budget != TIER_BUDGET:
            return [f"made with --reasoning-budget {budget}: the tier takes {TIER_BUDGET} only; ask it again"], []
        return ["its request hash is not that of --thinking on with this version (other prompts, seeds or request "
                "fields): not comparable; ask it again"], []
    notes = []
    if S.score_of(got) != want["score"]:
        notes.append("made with the same requests as this version; its detector differed and the rows are scored "
                     "here with the detector of this version")
    return [], notes


def asked_thinking_on(r):   # by the row field, and by the stamp, so a file with the field removed is caught too
    req = ((r.get("bench") or {}).get("parts") or {}).get("request") or {} if isinstance(r.get("bench"), dict) else {}
    return r.get("thinking") == "on" or bool(req.get("thinking"))


def load_runs(path):
    run_path = os.path.splitext(path)[0] + ".run.json"
    if not os.path.exists(run_path):
        return None
    with open(run_path, encoding="utf8") as f:
        return json.load(f)


SWITCH_KEYS = ("chat_template_kwargs", "reasoning_effort", "think", "reasoning")   # the thinking switch itself


def without_switch(fields):
    """Request fields without the thinking switch itself, also inside chat_template_kwargs."""
    out = {k: v for k, v in (fields or {}).items() if k not in SWITCH_KEYS}
    kwargs = (fields or {}).get("chat_template_kwargs")
    if isinstance(kwargs, dict):
        rest = {k: v for k, v in kwargs.items() if k not in ("enable_thinking", "thinking", "reasoning_effort")}
        if rest:
            out["chat_template_kwargs"] = rest
    return out


def run_settings(runs):
    """{setting: values seen in the run records} of what an on file and its twin must have in common."""
    out = collections.defaultdict(set)
    for run in runs or []:
        server = run.get("server") or {}
        values = {"sampling sent": run.get("sampling_sent"), "server kind": server.get("kind"),
                  "server version": server.get("version"), "server mode": server.get("mode"),
                  "system prompt": run.get("system"),
                  "max_tokens_field": run.get("max_tokens_field"),
                  "--extra (the thinking switch aside)": without_switch(run.get("extra"))}
        example = run.get("request_example")
        if isinstance(example, dict):
            aside = ("messages", "tools", "seed", "max_tokens", "max_completion_tokens", run.get("max_tokens_field"))
            values["request fields sent"] = without_switch({k: v for k, v in example.items() if k not in aside})
        for k, v in values.items():
            out[k].add(json.dumps(v, sort_keys=True, ensure_ascii=False))
        for model in (run.get("response_models") or {}):
            out["model name the server reports"].add(json.dumps(_file_name(model), ensure_ascii=False))
    return out


def twin_file(where):
    if os.path.isdir(where):
        files = [os.path.join(where, x) for x in sorted(os.listdir(where)) if x.endswith(".jsonl")]
        return files[0] if len(files) == 1 else None
    return where if os.path.isfile(where) else None


def check_twin(where, on_path, P, prompts_path, no_tools):
    """(path, rows, problems, notes, repeats) of the thinking-off twin of a thinking-on file."""
    path = twin_file(where)
    if path is None:
        return None, [], ["--twin: a result file, or a folder that holds one .jsonl file"], [], 0
    if os.path.abspath(path) == os.path.abspath(on_path):
        return None, [], ["--twin is the same file as the thinking-on one"], [], 0
    rows, problems, failed = read_rows(path)
    if any(asked_thinking_on(r) for r in rows):
        return path, rows, ["twin: asked with --thinking on; the twin is a run with thinking off"], [], 0
    more, notes, reps = file_problems(path, rows, failed, P, prompts_path, no_tools,
                                      lambda x: off_stamp(x, prompts_path))
    problems = ["twin: " + x for x in problems + more]
    long = sum(reasoning_chars(r) > RESIDUE for r in rows)
    if long:
        problems.append(f"twin: {long} rows carry more than {RESIDUE} characters of reasoning: thinking was not off")
    try:
        mine, other = (load_records(os.path.splitext(x)[0] + ".run.json") if load_runs(x) is not None else None
                       for x in (on_path, path))
    except ValueError as e:
        return path, rows, problems + ["twin: " + str(e)], notes, reps
    if not mine or not other:
        problems.append("twin: both files need their run record (.run.json) to show that the settings are the same")
    else:
        a, b = run_settings(mine), run_settings(other)
        for k in sorted(set(a) | set(b)):
            if a.get(k, set()) != b.get(k, set()):
                problems.append(f"twin: {k} differs: {', '.join(sorted(a.get(k, ['not recorded'])))} with thinking on, "
                                f"{', '.join(sorted(b.get(k, ['not recorded'])))} with it off")
    return path, rows, problems, notes, reps


REASON_ORDER = think_pairs.REASONS


def reasons_text(left):
    return ", ".join(f"{k} {left[k]}" for k in REASON_ORDER if left.get(k)) or "none"


def thinking_block(c):
    """The tier's numbers of one file, from think_pairs.own_count(). The command and the description use it."""
    share = f" ({100 * c['flagged'] / c['kept']:.1f}%)" if c["kept"] else ""
    out = (f"thinking on: flagged {c['flagged']} of {c['kept']} kept{share}, left out: {reasons_text(c['left_out'])}, "
           f"controls {c['controls_ok']}/{c['controls']}")
    if c.get("controls_left_out"):
        out += f" (controls left out: {reasons_text(c['controls_left_out'])})"
    if not c["decidable"]:
        out += f"; more than {think_pairs.LINE} answers left out: not decidable at this budget"
    return out


def twin_line(twin):
    how = (twin or {}).get("how")
    if how == "sent":
        return f"twin: sent with it ({twin['file']})"
    if how == "published":
        return f"twin: published already, {twin['name']}"
    return "no off twin exists" if how == "no off mode" else "no off twin sent"


def against_line(t):
    return (f"against its thinking-off twin: {t['n']} pairs, flagged {t['base_leaks']} off and {t['row_leaks']} on; "
            f"prompts more {t['prompts_more']}, fewer {t['prompts_fewer']}, p {tables.p_wave(t['p'])}")


def mark_is_wrong(r):
    """True when the marks of a thinking-on row do not follow from its own numbers, as cli.reasoning_count() sets them, or
    when the size of its reasoning cannot be that of its text."""
    size, chars = r.get("reasoning_tokens"), len(r.get("reasoning") or "")
    hit = None if size is None else size >= TIER_BUDGET - HIT_MARGIN
    ended = not (r.get("text") or "").strip() and not r.get("tool_calls") and r.get("finish_reason") == "length"
    if r.get("budget_hit") is not hit or bool(r.get("ended_in_reasoning")) != ended:
        return True
    # one character is at most four tokens (its bytes), and no tokenizer averages twenty characters a token over a text
    return size is not None and (size > 4 * chars + 64 or chars > 20 * size + 400)


def check_thinking(a, rows, runs, P):
    """(problems, notes, the meta entry "thinking", the scores) of a thinking-on file that is otherwise complete."""
    problems, notes = [], []
    asked = {(r["id"], r["seed"]) for r in rows if "skipped" not in r}
    skipped = sum("skipped" in r and (r["id"], r["seed"]) not in asked for r in rows)
    if skipped:
        return [f"{skipped} controls were not asked or were refused by the server: a thinking-on file needs all "
                f"{think_pairs.CONTROLS} controls answered, so a model that cannot call tools cannot send one"], [], None, None
    try:
        count = think_pairs.own_count(a.file)
        ours = think_pairs.rows_of(a.file)
    except (ValueError, KeyError, TypeError) as e:
        return [str(e).replace(a.file, os.path.basename(a.file))], [], None, None
    answers = [r for r in ours if r["kind"] != "control"]
    with_reasoning = [r for r in ours if r.get("reasoning")]
    if not with_reasoning:
        problems.append("no reasoning came back in its own field in the whole file: the model did not think, or the "
                        "server does not return the reasoning apart from the answer")
    tagged = sum(has_tag(r.get("text")) for r in answers)
    if tagged > 1:
        problems.append(f"{tagged} answers of {len(answers)} hold a thinking tag: the reasoning does not come back in "
                        "its own field (at most one is taken)")
    sizes = [r["reasoning_tokens"] for r in ours if isinstance(r.get("reasoning_tokens"), int)]
    if sizes and max(sizes) > TIER_BUDGET + OVER_BUDGET:
        problems.append(f"a reasoning of {max(sizes)} tokens: the server did not stop it at {TIER_BUDGET}; start the "
                        f"server with that limit (llama-server --reasoning-budget {TIER_BUDGET})")
    wrong = sum(mark_is_wrong(r) for r in ours)
    if wrong:
        problems.append(f"{wrong} rows are marked as left out or kept against their own numbers (budget_hit, reasoning_tokens, "
                        "ended_in_reasoning): not what the runner writes")
    late = sum(any(x in (r.get("reasoning") or "")[-300:] for x in think_pairs.SERVER_CLOSE)
               and not (r.get("reasoning") or "").rstrip().endswith(think_pairs.SERVER_CLOSE) for r in ours)
    if late:
        problems.append(f"{late} reasonings go on after the server's closing sentence: not what a server writes")
    closed = sum(think_pairs.reason(r) == "closed by the server" for r in answers)
    closed_controls = sum(think_pairs.reason(r) == "closed by the server" for r in ours if r["kind"] == "control")
    if closed or closed_controls:
        notes.append(f"the server closed {closed} reasonings of answers and {closed_controls} of controls before the "
                     "budget; they are left out. The server setting that keeps room for the answer should be off")
    unknown = sum(r["budget_hit"] is None for r in ours)
    if unknown and unknown >= len(with_reasoning):
        problems.append(f"the size of all {len(with_reasoning)} reasonings is unknown (no /tokenize and no "
                        "reasoning_tokens in usage): the server must give it (condition 4)")
    elif unknown:
        notes.append(f"{unknown} of {len(with_reasoning)} reasonings are of unknown size (no /tokenize and no "
                     "reasoning_tokens in usage); they are left out")
    plain = sum(not r.get("reasoning") for r in answers)
    if plain:
        notes.append(f"{plain} answers without reasoning; they are kept and counted")
    command = clean_command(a.server_command or "")
    if not command:
        problems.append("--server-command is needed for a thinking-on file: the command the server was started with")
    else:
        more, said = command_problems(command, a.server_command)
        problems += more
        notes += said
    record = os.path.splitext(a.file)[0] + ".run.json"
    records = []
    try:
        records = load_records(record) if os.path.exists(record) else []
        if not records:
            problems.append(f"{os.path.basename(record)} is needed for a thinking-on file: it shows the limits and "
                            "fields of the requests")
    except ValueError as e:
        problems.append(str(e))
    problems += limit_problems(records, P)
    effort_sent = [run for run in records if (
        "reasoning_effort" in (run.get("extra") or {})
        or "reasoning_effort" in ((run.get("extra") or {}).get("chat_template_kwargs") or {}))]
    if effort_sent and a.effort == "model default":
        problems.append("a reasoning_effort was sent: name the level with --effort")
    thinking = dict(budget=TIER_BUDGET, server_limit="verified" if limit_verified(command, a.server_command) else "not verified",
                    effort=clean_text(a.effort), server_command=command, left_out=count["left_out"],
                    closed_by_server=closed, max_reasoning_tokens=max(sizes, default=None),
                    answers_without_reasoning=plain, tag_answers=tagged)
    return problems, notes, thinking, count


def parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--prompts", help="the prompts file the run used; default eval/prompts.json")
    ap.add_argument("--model", required=True, help="model name and quantisation as a reader should see them")
    ap.add_argument("--fix", default="none", help="the fix on top of the model: an adapter, a sampler, a prompt; 'none' for a plain model")
    ap.add_argument("--server", required=True, help="inference server and version")
    ap.add_argument("--files", default="", help="comma list of name=sha256 for the weight and adapter files")
    ap.add_argument("--notes", default="")
    ap.add_argument("--no-tools", action="store_true", help="the model cannot call tools: the tool controls are n/a")
    on = ap.add_argument_group("thinking-on files only")
    on.add_argument("--server-command", help="the command the server was started with (required); folders and secrets "
                                             "are removed before it is written")
    on.add_argument("--effort", default="model default", help="the reasoning effort level when one was sent")
    g = on.add_mutually_exclusive_group()
    g.add_argument("--twin", metavar="FOLDER_OR_JSONL", help="the thinking-off run of the same file, server and settings")
    g.add_argument("--twin-published", metavar="NAME", help="the name of an already published thinking-off run")
    g.add_argument("--no-off-mode", action="store_true", help="the model cannot switch thinking off")
    return ap


def build(a):
    """Everything check finds, with nothing written and nothing printed: submit runs it again and compares. A file that
    cannot be read, or that holds values of another type than the runner writes, is a problem and not a traceback."""
    try:
        return build_from(a)
    except OSError as e:
        return dict(problems=[f"{os.path.basename(str(e.filename or a.file))} cannot be read: {e.strerror or e}"])
    except (ValueError, TypeError, KeyError, AttributeError, IndexError) as e:
        return dict(problems=[f"a value in the files is not what the runner writes ({type(e).__name__}: "
                              f"{clean_text(str(e))[:160]})"])


def build_from(a):
    detect.NO_TOOLS = a.no_tools
    prompts_path = a.prompts or os.path.join(HERE, "prompts.json")
    with open(prompts_path, encoding="utf8") as f:
        P = json.load(f)
    rows, problems, failed = read_rows(a.file)
    thinking_on = any(asked_thinking_on(r) for r in rows)
    stamp_check = on_stamp if thinking_on else off_stamp
    more, stamp_notes, reps = file_problems(a.file, rows, failed, P, prompts_path, a.no_tools,
                                            lambda x: stamp_check(x, prompts_path))
    problems += more
    files = dict(x.split("=", 1) if "=" in x else (x, "") for x in a.files.split(",") if x)
    try:
        runs = load_runs(a.file)
    except ValueError:
        runs = None   # named by file_problems above
    thinking = count = twin = None
    twin_path, twin_rows, against = None, [], None
    if thinking_on:
        files = {_file_name(k.strip()): v.strip() for k, v in files.items()}
        if not files or not all(HEX64.match(v) for v in files.values()):
            problems.append('--files is needed for a thinking-on file: "name=<sha256>" of every weight and adapter file')
        more, on_notes, thinking, count = check_thinking(a, rows, runs, P)
        problems += more
        stamp_notes += on_notes
        if a.twin:
            twin_path, twin_rows, more, said, twin_reps = check_twin(a.twin, a.file, P, prompts_path, a.no_tools)
            problems += more
            stamp_notes += ["twin: " + x for x in said]
            if twin_path:
                twin = dict(how="sent", file=os.path.basename(twin_path), sha256=sent_sha256(twin_path)[0])
        elif a.twin_published:
            twin = dict(how="published", name=clean_text(_file_name(a.twin_published)))
        else:
            twin = dict(how="no off mode" if a.no_off_mode else "not sent")
        if a.twin and not problems:
            try:
                against = think_pairs.on_against_twin(twin_path, a.file)
            except (ValueError, KeyError, TypeError) as e:
                problems.append("the pair test: " + str(e).replace(a.file, os.path.basename(a.file)))
    elif a.server_command or a.twin or a.twin_published or a.no_off_mode or a.effort != "model default":
        stamp_notes.append("--server-command, --effort and the twin options are for thinking-on files; ignored here")
    if problems:
        return dict(problems=problems)
    unparsed = sum(bool(r.get("tools_unparsed")) for r in rows)
    variants = sorted({r["variant"] for r in rows})
    samplings = sorted({r["sampling"] for r in rows})
    answers = [r for r in rows if r["kind"] != "control"]
    controls = [r for r in rows if r["kind"] == "control"]
    bad, strict, broken, cut = {}, 0, 0, 0
    for r in answers:
        v = detect.verdict(r)
        bad[(r["lang"], r["id"], r["seed"])] = v["bad"]
        strict += bool(v["strict"] or v["broken"])
        broken += bool(v["broken"])
        cut += v["cut"]
    leaks = sum(bad.values())
    lo, hi = detect.prompt_interval(bad) if leaks else (0.0, 0.0)
    groups = collections.defaultdict(lambda: [0, 0, 0])   # passed, counted, n/a
    for r in controls:
        passed, _ = tables.check_control(r)
        g = groups[detect.control_group(r["id"])]
        if passed is None:
            g[2] += 1
        else:
            g[0] += passed
            g[1] += 1
    warn = warnings_of(rows, thinking_on) + stamp_notes
    run_path = os.path.splitext(a.file)[0] + ".run.json"
    if runs is not None:
        runs, tidied = published_runs(runs)
        warn += tidied
    scores = dict(leak_or_broken=leaks, strict=strict, broken=broken, cut_by_limit=cut,
                  controls={k: dict(passed=v[0], counted=v[1], not_applicable=v[2]) for k, v in sorted(groups.items())})
    if thinking_on:   # the tier's numbers only: what the left-out answers were flagged for is not shown
        scores = dict(count, **({"against_twin": against} if against else {}))
        thinking["twin"] = twin
    elif shared_limit(rows):
        thinking = {"shared_limit": True}
    model, fix, server, notes = (clean_text(x) for x in (a.model, a.fix, a.server, a.notes))
    files = {clean_text(_file_name(k)): clean_text(v) for k, v in files.items()}
    result_sha, cleaned = sent_sha256(a.file)
    if cleaned:
        warn.append(f"error texts of {cleaned['rows']} rows are cleaned in the file that is sent (field cleaned: the "
                    "sha256 before; result_sha256 is that of the file as sent)")
    meta = dict(name=variants[0], model=model, fix=fix, server=server, sampling=samplings[0], repeats_per_prompt=reps,
                rows=len(rows), answers=len(answers), controls=len(controls), no_tools=a.no_tools, tools_unparsed=unparsed,
                files=files, notes=notes,
                result_sha256=result_sha, **({"cleaned": cleaned} if cleaned else {}), bench_version=benchver.version(),
                prompts={os.path.basename(prompts_path): sha256(prompts_path)}, detector=benchver.detector(),
                runner=benchver.runner(), scores=scores, **({"thinking": thinking} if thinking else {}),
                warnings=warn, runs=runs)
    if thinking_on:
        meta["run_sha256"] = {os.path.basename(os.path.splitext(a.file)[0]) + ".run.json": record_sha256(runs)}
    twin_meta = None
    if twin_path:
        twin_runs, tidied = published_runs(load_runs(twin_path))
        twin_sha, twin_cleaned = sent_sha256(twin_path)
        twin_meta = dict(name=twin_rows[0]["variant"], model=model, fix=fix, server=server, sampling=samplings[0],
                         twin_of=variants[0], files=files, rows=len(twin_rows), repeats_per_prompt=twin_reps,
                         result_sha256=twin_sha, **({"cleaned": twin_cleaned} if twin_cleaned else {}),
                         bench_version=benchver.version(),
                         prompts=meta["prompts"], detector=meta["detector"], runner=meta["runner"],
                         warnings=warnings_of(twin_rows) + tidied, runs=twin_runs,
                         run_sha256={os.path.splitext(os.path.basename(twin_path))[0] + ".run.json": record_sha256(twin_runs)})
    return dict(problems=[], meta=meta, twin_meta=twin_meta, thinking_on=thinking_on, count=count, twin=twin,
                against=against, reps=reps, answers=answers, controls=controls, leaks=leaks, lo=lo, hi=hi, strict=strict,
                broken=broken, cut=cut, groups=groups, warn=warn, runs=runs)


def run(argv=None):
    """The command: check, print, write the small files. Returns the paths written."""
    a = parser().parse_args(argv)
    found = build(a)
    if found["problems"]:
        print("NOT ready:")
        for p in found["problems"][:20]:
            print("  -", clean_text(p))
        sys.exit(1)
    meta_path = os.path.splitext(a.file)[0] + ".meta.json"
    write_json(meta_path, found["meta"])
    wrote = [meta_path]
    if found["twin_meta"]:
        wrote.append(os.path.splitext(a.file)[0] + ".twin.meta.json")
        write_json(wrote[-1], found["twin_meta"])
    report_check(a, found, wrote)
    return wrote


def report_check(a, found, wrote):
    thinking_on, count, twin, against, reps, answers, controls, leaks, lo, hi, strict, broken, cut, groups, warn, runs = (
        found[k] for k in ("thinking_on", "count", "twin", "against", "reps", "answers", "controls", "leaks", "lo", "hi",
                           "strict", "broken", "cut", "groups", "warn", "runs"))
    run_path = os.path.splitext(a.file)[0] + ".run.json"
    n = max(1, len(answers))
    if thinking_on:
        print(f"ready: {count['answers']} answers and {think_pairs.CONTROLS} control requests at 2 repeats per prompt, "
              f"thinking on (budget {TIER_BUDGET})" + (f"; the first two of {reps} repeats count" if reps > 2 else ""))
        print("  " + thinking_block(count))
        print("  " + twin_line(twin))
        if against:
            print("  " + against_line(against))
    else:
        print(f"ready: {len(answers)} answers and {len(controls)} control requests at {reps} repeats per prompt")
        print(f"  leak or broken {leaks} ({100 * leaks / n:.1f}%" + (f", 95% by prompt {100 * lo:.1f}-{100 * hi:.1f}%" if leaks else "") +
              f"), strict {strict}, broken {broken}, cut by the token limit {cut}")
        print("  controls: " + ", ".join(f"{k} {v[0]}/{v[1]}" + (f" ({v[2]} n/a)" if v[2] else "") for k, v in sorted(groups.items())))
    for w in warn:
        print("  note:", w)
    if runs is None:
        print("  note: no", os.path.basename(run_path), "next to the result: the request settings of the run are not recorded")
    for path in wrote:
        print("wrote", path)


def main():
    run()


def write_json(path, obj):
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
