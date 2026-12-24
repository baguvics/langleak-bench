"""langleak-bench: ask a model the benchmark's prompts through any OpenAI-compatible server, score the answers.

  langleak-bench --base-url http://127.0.0.1:8080 --quick          # run and score: the quick tier (121 requests)
  langleak-bench --base-url http://127.0.0.1:8080                  # the ranked tier (242 requests; adds seed 2)
  langleak-bench run   --base-url URL [options]                    # only ask
  langleak-bench score langleak-results/my-model [--tier quick]    # only score: summary.json, REPORT.md, the block
  langleak-bench check langleak-results/my-model/my-model.jsonl --model "..." --server "..."   # before submitting
  langleak-bench submit langleak-results/my-model --model "..." --server "..."  # check, then a pull request on the
                                                                   # results dataset (asks before it sends)
  langleak-bench multiturn --base-url URL --name my-model          # conversations of three turns (multiturn --help;
                                                                   # then multiturn check and multiturn submit)

Tiers are seeds over all 90 prompts of the main set, and they nest: quick = seed 1 (90 answers and 31 controls),
ranked = seeds 1 and 2 (242 requests), full = six seeds (726). A bigger tier after a smaller one in the same
folder only asks what is missing. quick means fewer requests, not a fixed time: the time depends on the model,
the hardware, the length of the answers and thinking. The first requests are timed and the expected time is
printed; above about 20 minutes the command asks before it continues (--yes skips the question).

The server: llama.cpp is recognised (or chosen with --server llama); the request then carries what the published
rows carried: top_k and min_p of the preset, cache_prompt off and thinking switched off through
chat_template_kwargs (Strata, which takes the same fields, is treated alike). --standard-sampling leaves top_k and
min_p out: the sampling policy for ranked rows, which becomes the default after one comparison run. Any other server (--server openai) gets the standard fields only; thinking is not switched
off for it unless you send the switch with --extra. The fields that go out are printed before the first request
and recorded in every row. When answers come back with reasoning, the command says so: the token limits leave no
room for reasoning, and the score is of the answer text only.

Output goes to ./langleak-results/<name>/ in the current folder (--out DIR: DIR/<name>/): <name>.jsonl (the answers),
<name>.run.json (the record of each run: host, settings, the model strings the server returned; loopback and
private hosts are written as "local"), summary.json (counts per column with their range, controls, per language),
REPORT.md (the detector's full report). The key of a hosted API is read from the environment variable named by
--key-env and written nowhere.
"""
import argparse
import collections
import concurrent.futures
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse

from langleak_bench import EVAL, ROOT, __version__, servers  # noqa: F401
import run_any as A  # noqa: E402
import run_eval as R  # noqa: E402

TIER_SEEDS = {"quick": 1, "ranked": 2, "full": 6}
WARN_MINUTES = float(os.environ.get("LANGLEAK_WARN_MINUTES", "20"))   # the variable is for the tests
PROBE_PER_KIND = 2       # requests of each kind asked first, to time them
LLAMA_FIELDS = {"cache_prompt": False, "chat_template_kwargs": {"enable_thinking": False}}
# --thinking on (the thinking-on tier, from 0.5.0): thinking is not switched off; a model whose template does not
# reason by default gets its documented switch through --extra. The token limit of every request is the answer
# limit plus the reasoning budget, so the answer keeps the room it has with thinking off; the server is started
# with the same budget (llama-server --reasoning-budget). A reply whose reasoning reaches the budget is a budget hit.
REASONING_BUDGET = 8192
BUDGET_HIT_MARGIN = 6    # reasoning tokens >= budget - 6 is a budget hit (as in pilot/thinking)
THINKING_NOT_SCORED = "thinking-on file: not scored here"   # followed by the reason; see thinking_on_text()
# the switch that these servers take in the request (tried on LM Studio with a reasoning model, 2026-12-23; Ollama takes
# the same value; both refuse "off")
OFF_SWITCH = {k: "--extra reasoning_effort=none" for k in ("lm-studio", "ollama")}   # this form passes every shell
LLAMA_KINDS = ("llama.cpp", "strata")   # servers that take the llama.cpp fields; mode "llama" for them
# The sampling policy of ranked rows (decided 2026-12-09): standard fields only (temperature, top_p), thinking off.
# Until the comparison run of the unchanged Qwen4 model under that policy is done, mode "llama" still sends top_k
# and min_p of the preset, as the published rows did. After that run this switches to False; --llama-sampling
# keeps the old request, --standard-sampling the new one, whatever the default.
LLAMA_SAMPLING_DEFAULT = True


def utf8_console():
    """A console script cannot be started with -X utf8; set the encoding of the output streams here."""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def sent_fields(preset, mode, llama_sampling=None):
    """The sampling fields of the preset that go out: the standard ones always, top_k and min_p only in mode
    "llama" with the llama sampling (the request of the published rows)."""
    llama_sampling = LLAMA_SAMPLING_DEFAULT if llama_sampling is None else llama_sampling
    return {k: v for k, v in preset.items() if k in A.STANDARD or (mode == "llama" and llama_sampling)}


def request_body(it, P, preset, mode, max_tokens_field, model, system, extra, llama_sampling=None, budget=None):
    """The request for one item, as eval/run_any.py builds it (mode "llama" with the llama sampling = its --llama).
    Mode "llama" with llama_sampling False: the same without top_k and min_p (the policy for ranked rows).
    budget (thinking on): the token limit grows by it and thinking is not switched off."""
    messages = [{"role": "user", "content": it["prompt"]}]
    if system:
        messages.insert(0, {"role": "system", "content": system.replace("{language}", R.lfcore.LANGS[it["lang"]]["name"])})
    body = dict(stream=False, seed=R.seed_of(it), messages=messages)
    body[max_tokens_field] = (it.get("max_tokens") or P["max_tokens"][it["kind"]]) + (budget or 0)
    body.update(sent_fields(preset, mode, llama_sampling))
    if mode == "llama":
        body.update({k: v for k, v in json.loads(json.dumps(LLAMA_FIELDS)).items()
                     if not (budget and k == "chat_template_kwargs")})
    if model:
        body["model"] = model
    if it.get("tools"):
        body["tools"] = P["tools"][it["tools"]]
    body.update(extra)
    return body


def parse_answer(r, t0):
    """A row's answer fields from a chat-completions response, as eval/run_any.py reads them."""
    if "error" in r:
        return {"error": json.dumps(r["error"], ensure_ascii=False)[:300]}, None
    ch = r["choices"][0]
    m = ch["message"]
    tm = r.get("timings") or {}
    res = dict(text=m.get("content") or "", reasoning=m.get("reasoning_content") or m.get("reasoning") or "",
               tool_calls=m.get("tool_calls") or [], finish_reason=R.norm_finish(ch.get("finish_reason")),
               n_tokens=tm.get("predicted_n") or (r.get("usage") or {}).get("completion_tokens"),
               tok_s=tm.get("predicted_per_second"), secs=round(time.time() - t0, 2))
    return res, ch


def reasoning_count(res, r, base, key, mode, budget, timeout):
    """reasoning_tokens and budget_hit of one thinking-on answer. The count is the server's own: llama.cpp's
    /tokenize of the reasoning text (as in pilot/thinking), else usage.completion_tokens_details.reasoning_tokens;
    None when neither is there, and budget_hit is then None too (unknown, not "no"). ended_in_reasoning: no answer text and the reply stopped at the token limit."""
    rt = None
    det = ((r or {}).get("usage") or {}).get("completion_tokens_details") or {}
    if res.get("reasoning") and mode == "llama":
        try:
            rt = len(A.post(base + "/tokenize", {"content": res["reasoning"]}, key, timeout, 2)["tokens"])
        except (OSError, KeyError, ValueError, TypeError, urllib.error.HTTPError):
            rt = None
    if rt is None and isinstance(det.get("reasoning_tokens"), int):
        rt = det["reasoning_tokens"]
    if rt is None and not res.get("reasoning"):
        rt = 0
    hit = None if rt is None else rt >= budget - BUDGET_HIT_MARGIN   # None: reasoning came back, its size is unknown
    ended = not (res.get("text") or "").strip() and not res.get("tool_calls") and res.get("finish_reason") == "length"
    return dict(reasoning_tokens=rt, budget_hit=hit, ended_in_reasoning=ended)


def order_for_timing(todo):
    """The first PROBE_PER_KIND requests of each kind first (controls without tools), the rest in their order.
    Requests are independent (fixed seed each), so the order changes no answer."""
    first, seen = [], collections.Counter()
    for it in todo:
        k = it["kind"]
        if seen[k] < PROBE_PER_KIND and not it.get("tools"):
            first.append(it)
            seen[k] += 1
    ids = {id(x) for x in first}
    return first + [it for it in todo if id(it) not in ids], len(first)


def estimate(timed, todo_rest):
    """Seconds still to go: the mean time per request of each kind, times the requests of that kind left. The first
    request is left out when there are others: a server that loads the model on demand (Ollama, LM Studio) spends
    the loading time in it."""
    per = collections.defaultdict(list)
    for kind, secs in (timed[1:] if len(timed) > 1 else timed):
        per[kind].append(secs)
    every = [s for v in per.values() for s in v]
    mean_all = sum(every) / len(every) if every else 0
    return sum((sum(per[it["kind"]]) / len(per[it["kind"]]) if per.get(it["kind"]) else mean_all) for it in todo_rest)


TTY = None


def progress(text, keep):
    """One line that is overwritten in a terminal; in a log only every few requests."""
    global TTY
    if TTY is None:
        TTY = sys.stdout.isatty()
    if TTY:
        print(text[:110].ljust(110), end="\r", flush=True)
    elif keep:
        print(text, flush=True)


def clear_line():
    if TTY:
        print(" " * 110, end="\r")


def ask_yes(question):
    if not sys.stdin or not sys.stdin.isatty():
        return True
    try:
        return input(question + " [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return True


def parse_extra(text):
    """--extra as a dictionary: JSON, @file.json, or key=value pairs with commas for simple values (the form that
    every shell passes as it is; Windows PowerShell 5.1 takes the quotes out of JSON)."""
    text = (text or "").strip()
    hint = "--extra takes key=value pairs (reasoning_effort=none), @file.json, or a JSON object"
    try:
        if text.startswith("@"):
            with open(text[1:], encoding="utf-8-sig") as f:
                value = json.load(f)
        elif not text or text.startswith("{"):
            value = json.loads(text or "{}")
        else:
            value = {}
            for pair in text.split(","):
                key, eq, v = (x.strip() for x in pair.partition("="))
                if not eq or not re.match(r"^[A-Za-z_][\w.-]*$", key):
                    raise ValueError(pair)
                value[key] = json.loads(v) if re.match(r"^(true|false|null|-?\d+(\.\d+)?)$", v) else v
    except OSError as e:
        sys.exit(f"--extra: cannot read {text[1:]!r} ({e.strerror}); {hint}")
    except ValueError:
        sys.exit(f"--extra: not understood: {text[:80]!r}; {hint}")
    if not isinstance(value, dict):
        sys.exit(f"--extra: not an object: {text[:80]!r}; {hint}")
    return value


def run_args(ap):
    ap.add_argument("--base-url", default="http://127.0.0.1:8080",
                    help="the server (default http://127.0.0.1:8080, llama-server's address); a trailing /v1 is removed")
    ap.add_argument("--model", help="value of the request's 'model' field; needed where the server lists several models")
    ap.add_argument("--name", help="label of the row and file name; default: from --model or the server's model list")
    ap.add_argument("--key-env", help="environment variable that holds the API key")
    ap.add_argument("--tier", choices=list(TIER_SEEDS), default="ranked",
                    help="quick = 1 seed (121 requests), ranked = 2 (242), full = 6 (726); default ranked")
    ap.add_argument("--quick", action="store_true", help="the same as --tier quick")
    ap.add_argument("--server", choices=["auto", "llama", "openai"], default="auto",
                    help="llama: also send cache_prompt off and thinking off through chat_template_kwargs (llama.cpp, "
                         "Strata); openai: standard fields only; auto (default): llama when the server is recognised "
                         "as llama.cpp or Strata")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--llama-sampling", dest="llama_sampling", action="store_true", default=None,
                   help="in mode llama also send top_k and min_p of the preset, as the published rows were made"
                        + (" (the default for now)" if LLAMA_SAMPLING_DEFAULT else ""))
    g.add_argument("--standard-sampling", dest="llama_sampling", action="store_false",
                   help="in mode llama send temperature and top_p only: the sampling policy for ranked rows"
                        + ("" if LLAMA_SAMPLING_DEFAULT else " (the default)"))
    ap.add_argument("--sampling", default="t07", help="a preset of eval/variants.json (default t07)")
    ap.add_argument("--extra", default="{}", help="fields merged into every request: key=value pairs with commas, "
                    "@file.json or a JSON object; recorded in the run file, so no secrets")
    ap.add_argument("--max-tokens-field", default="max_tokens", help="for example max_completion_tokens")
    ap.add_argument("--path", default="/v1/chat/completions", help="path of the endpoint under --base-url")
    ap.add_argument("--retries", type=int, default=5, help="repeats of a request answered with HTTP 429 or 5xx")
    ap.add_argument("--pause", type=float, default=2.0, help="seconds before the first repeat; doubled every time")
    ap.add_argument("--no-tools", action="store_true", help="the model cannot call tools: the tool controls are n/a")
    ap.add_argument("--system", help="a system prompt; {language} is replaced by the name of the request's language")
    ap.add_argument("--langs", default="", help="comma list of languages; such a run is partial and never ranked")
    ap.add_argument("--timeout", type=int, default=900, help="seconds per request")
    ap.add_argument("--out", help="parent folder of the output; the files go to <out>/<name>/ "
                                  "(default ./langleak-results/<name>/)")
    ap.add_argument("--parallel", type=int, default=1, metavar="N",
                    help="N requests at a time (default 1). The server needs N slots: llama.cpp -np N (and -c N times "
                         "the context of one request); vLLM batches by itself")
    ap.add_argument("--yes", action="store_true", help="do not ask before a run expected to take more than 20 minutes")
    ap.add_argument("--thinking", choices=["off", "on"], default="off",
                    help="on: the thinking-on tier. Thinking is not switched off (send a model's documented switch "
                         "with --extra when its template does not reason by default), every token limit grows by "
                         "--reasoning-budget, and the rows get their own request hash. Start the server with the same "
                         f"budget (llama-server --reasoning-budget {REASONING_BUDGET}). check and submit take the "
                         f"full ranked set at {REASONING_BUDGET} only; see SUBMITTING.md")
    ap.add_argument("--reasoning-budget", type=int, default=REASONING_BUDGET, metavar="N",
                    help=f"with --thinking on: reasoning tokens added to every token limit (default {REASONING_BUDGET})")


def run(a):
    """Ask what the tier still needs. Returns (result file, prompts file)."""
    if a.quick:
        a.tier = "quick"
    if a.parallel < 1:
        sys.exit("--parallel: 1 or more")
    key = os.environ.get(a.key_env) if a.key_env else None
    if a.key_env and not key:
        sys.exit(f"the environment variable {a.key_env} is empty")
    base, cut_v1 = servers.split_base(a.base_url)
    if cut_v1:
        print(f"   base URL taken as {base} (the path {a.path} is added)")
    srv = servers.probe(base, key)
    mode = a.server if a.server != "auto" else ("llama" if srv["kind"] in LLAMA_KINDS else "openai")
    model = a.model
    if not model and mode == "openai" and len(srv["models"]) == 1:
        model = srv["models"][0]          # servers such as vLLM and Ollama want the field
    if not a.model and len(srv["models"]) > 1:
        sys.exit("the server lists several models; choose one with --model: " + ", ".join(srv["models"][:10]))
    name = a.name or servers.name_of(a.model or (srv["models"][0] if srv["models"] else ""))
    if not name:
        sys.exit("no model name from the server; give --name (letters, digits, '-', '_' and '.')")
    if not all(ch.isascii() and (ch.isalnum() or ch in "-_.") for ch in name):
        sys.exit("--name: letters, digits, '-', '_' and '.' only")
    with open(os.path.join(EVAL, "prompts.json"), encoding="utf8") as f:
        P = json.load(f)
    with open(os.path.join(EVAL, "variants.json"), encoding="utf8") as f:
        preset = json.load(f)["sampling"][a.sampling]
    extra = parse_extra(a.extra)
    langs = [x for x in a.langs.split(",") if x]
    all_langs = list(dict.fromkeys(list(P["languages"]) + ["en"] + [c["lang"] for c in P["controls"]]))
    bad = [x for x in langs if x not in all_langs]
    if bad:
        sys.exit(f"--langs: unknown {bad}; the languages are {', '.join(all_langs)}")
    seeds = TIER_SEEDS[a.tier]
    items = R.build_items(P, [x for x in all_langs if not langs or x in langs], ["short", "long", "control"], seeds, False)
    out_dir = os.path.abspath(os.path.join(a.out or "langleak-results", name))   # one folder per name: no two runs
    # share a summary.json
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, name + ".jsonl")
    from langleak_bench import stamp as S
    budget = a.reasoning_budget if getattr(a, "thinking", "off") == "on" else None
    if budget is not None and budget < 1:
        sys.exit("--reasoning-budget: 1 or more")
    bench = S.row_stamp(budget=budget)
    done = set()
    if os.path.exists(out_path):
        with open(out_path, encoding="utf8") as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                if r.get("bench") != bench:
                    sys.exit(f"{out_path} was started with another version of the benchmark, prompts file or detector; "
                             "use another --out")
                if "error" not in r and (a.no_tools or "skipped" not in r):
                    done.add((r["id"], r["seed"]))
    todo = [it for it in items if (it["id"], R.seed_of(it)) not in done]
    todo, n_probe = order_for_timing(todo)
    llama_sampling = LLAMA_SAMPLING_DEFAULT if a.llama_sampling is None else a.llama_sampling
    sent = sent_fields(preset, mode, llama_sampling)
    sent.update({k: v for k, v in extra.items() if k in preset or k in A.STANDARD})
    probe_body = request_body(dict(items[0]), P, preset, mode, a.max_tokens_field, model, a.system, extra,
                              llama_sampling, budget)
    switch = {k: probe_body[k] for k in ("chat_template_kwargs", "reasoning_effort", "think", "reasoning") if k in probe_body}
    # True only for the switch whose meaning is known (enable_thinking false); "extra" for any other field sent with
    # --extra, whose effect on that server is not known here
    if budget:
        thinking_off = False
    elif (probe_body.get("chat_template_kwargs") or {}).get("enable_thinking") is False:
        thinking_off = True
    else:
        thinking_off = "extra" if switch else False
    print(f"== langleak-bench {__version__}: {name}, tier {a.tier} ({seeds} seed{'s' if seeds > 1 else ''}), "
          f"{len(items)} requests, {len(todo)} to do")
    reused = len(items) - len(todo)
    if reused:
        print(f"   reusing {reused} answers from {out_dir}; give another --name for a new configuration")
    if a.parallel > 1:
        print(f"   {a.parallel} requests at a time: the server needs {a.parallel} slots (llama.cpp: -np {a.parallel}, "
              f"and -c {a.parallel} times the context of one request; vLLM batches by itself). With fewer slots the "
              "requests wait in the server's queue")
    print(f"   server: {srv['kind']} ({srv['how']}{', ' + str(srv['version']) if srv['version'] else ''}); "
          f"mode {mode}" + (" (chosen)" if a.server != "auto" else ""))
    if os.path.exists(out_path):
        other = mixed_settings(out_path, sent, probe_body, a, model)
        if other:
            sys.exit(f"{out_dir} holds answers asked another way ({other}). One result file is one setting: use "
                     "another --out or --name, or the same options as before")
    example = probe_body
    shown = {k: v for k, v in example.items() if k not in ("messages", "tools", "seed", a.max_tokens_field)}
    print("   fields sent with every request: " + json.dumps(shown, ensure_ascii=True))
    if budget:
        print(f"   thinking ON: every token limit + {budget} for reasoning; start the server with the same budget "
              f"(llama-server --reasoning-budget {budget})")
    elif not thinking_off:
        print("   thinking is not switched off for this server; a reasoning model may spend the token limit on it"
              + (f". To switch it off: {OFF_SWITCH[srv['kind']]}" if srv["kind"] in OFF_SWITCH else ""))
    elif thinking_off == "extra":
        print("   a thinking field is sent with --extra; whether it switches thinking off is seen only in the answers")
    url = base + "/" + a.path.lstrip("/")
    host = urllib.parse.urlsplit(base if "//" in base else "//" + base)
    if servers.is_rented_proxy(host.hostname):
        print(f'   NOTE: the address is a proxy of a rented GPU server; the run record says "{servers.RENTED_HOST}"')
    run_rec = dict(started=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   tool=f"langleak-bench {__version__}", host=servers.public_host(host.hostname), port=host.port,
                   path="/" + a.path.lstrip("/"), request_model=servers.short_model(model),
                   server=dict(kind=srv["kind"], how=srv["how"], version=srv["version"], mode=mode,
                               chosen=a.server != "auto"),
                   tier=a.tier, seeds=seeds, langs=langs or "all",
                   sampling=a.sampling, sampling_sent=sent, sampling_not_sent=sorted(k for k in preset if k not in sent),
                   thinking_off_sent=thinking_off, thinking_switch=switch or None,
                   **({"thinking": "on", "reasoning_budget": budget} if budget else {}),
                   llama_fields=mode == "llama", llama_sampling=mode == "llama" and llama_sampling, extra=extra,
                   system=a.system, max_tokens_field=a.max_tokens_field,
                   no_tools=a.no_tools, quick=a.tier == "quick", retries=a.retries, bench=bench,
                   requests=len(todo), failed=0, skipped=0, response_models={}, system_fingerprints={}, finish_reasons={},
                   answers_with_reasoning=0, tools_refused_by_server=0, tools_unparsed=0, parallel=a.parallel, request_example=None,
                   **({"budget_hits": 0, "budget_hits_unknown": 0, "answers_without_reasoning": 0,
                       "thinking_tags_in_text": 0} if budget else {}))
    models, prints, reasons = collections.Counter(), collections.Counter(), collections.Counter()
    st = dict(n=0, errors=0, reasoning=0, tools_refused=0, tools_unparsed=0, budget_hits=0, no_reasoning=0,
              hits_unknown=0, tags_in_text=0)
    timed = []
    t_start = time.time()
    stopped = None

    def ask(it):
        """One request; nothing is written here, so it can run in a worker thread."""
        body = request_body(it, P, preset, mode, a.max_tokens_field, model, a.system, extra, llama_sampling, budget)
        t0 = time.time()
        ch = r = None
        refused = False   # True: the server refused tools; "unparsed": it could not parse the model's tool call
        try:
            r = A.post(url, body, key, a.timeout, a.retries, a.pause)
            res, ch = parse_answer(r, t0)
            if budget and "error" not in res:
                res.update(reasoning_count(res, r, base, key, mode, budget, a.timeout))
        except urllib.error.HTTPError as e:
            body_text = e.read().decode("utf8", "replace")
            res = {"error": servers.http_error_text(e.code, body_text)}
            if it.get("tools"):
                if servers.tools_refused(e.code, body_text):
                    refused = True
                elif servers.tools_unparsed(e.code, body_text):
                    refused = "unparsed"
        except (OSError, KeyError, ValueError, IndexError, TypeError) as e:
            res = {"error": f"{type(e).__name__} {e}"[:300]}
        return it, body, res, ch, r, refused, time.time() - t0

    def base_row(it):
        row = dict(variant=name, lang=it["lang"], id=it["id"], kind=it["kind"], seed=R.seed_of(it),
                   sampling=a.sampling, prompt=it["prompt"], check=it.get("check"), bench=bench, sent=sent)
        if budget:
            row.update(thinking="on", reasoning_budget=budget)
        return row

    def record(f, it, body, res, ch, r, refused, secs):
        """Write one answer and count it; only the main thread calls this."""
        st["n"] += 1
        n = st["n"]
        if run_rec["request_example"] is None:
            run_rec["request_example"] = {k: v for k, v in body.items() if k not in ("messages", "tools")}
            if "model" in run_rec["request_example"]:
                run_rec["request_example"]["model"] = servers.short_model(run_rec["request_example"]["model"])
        if refused:
            # the server cannot take tool calls: not applicable, like --no-tools, and marked so that
            # eval/check_submission.py does not take the row for a deliberate --no-tools run
            unparsed = refused == "unparsed"
            f.write(json.dumps(dict(base_row(it), skipped="no-tools", refused_by_server=res["error"],
                                    **({"tools_unparsed": True} if unparsed else {})), ensure_ascii=False) + "\n")
            f.flush()
            run_rec["skipped"] += 1
            key = "tools_unparsed" if unparsed else "tools_refused"
            st[key] += 1
            if st[key] == 1:
                clear_line()
                print("   NOTE: " + (servers.TOOLS_UNPARSED_HINT if unparsed else servers.TOOLS_HINT))
            return
        if ch is not None:
            models[str(servers.short_model(r.get("model")))] += 1
            prints[str(r.get("system_fingerprint"))] += 1
        st["errors"] += "error" in res
        if "error" not in res:
            timed.append((it["kind"], secs))
        f.write(json.dumps(dict(base_row(it), **res), ensure_ascii=False) + "\n")
        f.flush()
        if "error" not in res:
            reasons[str(ch.get("finish_reason"))] += 1
            if budget:
                st["reasoning"] += bool(res["reasoning"])
                st["budget_hits"] += res.get("budget_hit") is True
                st["hits_unknown"] += res.get("budget_hit") is None
                st["no_reasoning"] += not res["reasoning"]
                if "</think>" in res["text"] or "<think>" in res["text"]:
                    st["tags_in_text"] += 1
                    clear_line()
                    print(f"   NOTE: {it['id']}: a thinking tag inside the answer text; the reasoning does not come "
                          "back in its own field on this server")
            elif res["reasoning"] or "</think>" in res["text"] or "<think>" in res["text"]:
                st["reasoning"] += 1
                if st["reasoning"] == 1:
                    clear_line()
                    print("   NOTE: this answer came back with reasoning: thinking is on. The token limits leave "
                          "no room for it and the score is of the answer text only; switch thinking off "
                          + (f"with {OFF_SWITCH[srv['kind']]}." if srv["kind"] in OFF_SWITCH else
                             "(--server llama for llama.cpp, or the server's own switch through --extra)."))
        progress(f"   {n}/{len(todo)} {it['id']} {res.get('error') or str(res.get('n_tokens')) + ' tok'}",
                 n == len(todo) or n % 20 == 0)
        if st["errors"] >= 5 and st["errors"] == n:
            print()
            sys.exit(f"the first five requests failed; the last error: {res['error']}")

    def skip(f, it):
        """A tool control of a run with --no-tools: written, not sent."""
        st["n"] += 1
        f.write(json.dumps(dict(base_row(it), skipped="no-tools"), ensure_ascii=False) + "\n")
        run_rec["skipped"] += 1

    def sent_now(it):
        return not (a.no_tools and it.get("tools"))

    try:
        with open(out_path, "a", encoding="utf8", newline="\n") as f:
            first, rest = todo[:n_probe], todo[n_probe:]
            for it in first:   # one at a time: their time is the measure of one request
                record(f, *ask(it)) if sent_now(it) else skip(f, it)
            if first and rest:
                left = estimate(timed, rest) / max(1, a.parallel)
                done_min = (time.time() - t_start) / 60
                clear_line()
                speed = (f"requests 2 to {len(timed)} (the first may include loading the model)"
                         if len(timed) > 2 else "the first requests")
                par = (f", {a.parallel} at a time if the server really serves them together"
                       if a.parallel > 1 else "")
                print(f"   {len(timed)} requests in {done_min:.1f} min; about {left / 60:.0f} more minutes for "
                      f"the {len(rest)} left at the speed of {speed}{par}")
                if left / 60 >= WARN_MINUTES:
                    print(f"   this is more than {WARN_MINUTES:g} minutes (a big model, long answers or thinking on). "
                          "The answers so far are kept; the same command continues later.")
                    if not a.yes and not ask_yes("   continue now?"):
                        stopped = "stopped after the timing requests"
                        rest = []
            for it in [x for x in rest if not sent_now(x)]:
                skip(f, it)
            rest = [x for x in rest if sent_now(x)]
            if a.parallel <= 1:
                for it in rest:
                    record(f, *ask(it))
            elif rest:
                pool = concurrent.futures.ThreadPoolExecutor(max_workers=a.parallel)
                try:
                    futures = [pool.submit(ask, it) for it in rest]
                    for fu in concurrent.futures.as_completed(futures):
                        record(f, *fu.result())   # answers go into the file as they come: keyed by prompt and seed
                finally:
                    pool.shutdown(wait=False, cancel_futures=True)
    except KeyboardInterrupt:
        stopped = "interrupted"
    clear_line()
    errors, tools_refused = st["errors"], st["tools_refused"]
    run_rec.update(failed=errors, response_models=dict(models), system_fingerprints=dict(prints),
                   finish_reasons=dict(reasons), answers_with_reasoning=st["reasoning"], stopped=stopped,
                   **({"budget_hits": st["budget_hits"], "budget_hits_unknown": st["hits_unknown"],
                       "answers_without_reasoning": st["no_reasoning"], "thinking_tags_in_text": st["tags_in_text"]}
                      if budget else {}),
                   tools_refused_by_server=tools_refused, tools_unparsed=st["tools_unparsed"],
                   minutes=round((time.time() - t_start) / 60, 2),
                   finished=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    cut, lines = R.cut_report(out_path, P["max_tokens"])
    run_rec["cut_by_limit"] = cut
    if todo:
        A.write_run(os.path.join(out_dir, name + ".run.json"), run_rec)
    for line in lines:
        print(line)
    if errors:
        print(f"   {errors} requests failed; run the same command again to repeat only those")
    if tools_refused:
        print(f"   {tools_refused} tool controls refused by the server: " + servers.TOOLS_HINT)
    if st["tools_unparsed"]:
        print(f"   {st['tools_unparsed']} tool controls n/a: " + servers.TOOLS_UNPARSED_HINT)
    if budget:
        print(f"   thinking on: {st['reasoning']} answers with reasoning, {st['no_reasoning']} without, "
              f"{st['budget_hits']} budget hits (reasoning >= {budget} - {BUDGET_HIT_MARGIN} tokens)"
              + (f", {st['hits_unknown']} with reasoning of unknown size" if st["hits_unknown"] else "")
              + (f", {st['tags_in_text']} with a thinking tag in the answer text" if st["tags_in_text"] else ""))
        if st["no_reasoning"] and not st["reasoning"]:
            print("   NOTE: no answer came back with reasoning: the model does not think, needs its documented switch through "
                  "--extra, or the server does not return the reasoning apart from the answer. Such a file is not accepted")
    if stopped:
        print(f"   {stopped}: the same command continues where this run stopped")
    return out_path, stopped


def request_settings(body, model_field=True):
    """What decides a request apart from the prompt, its seed and its token limit: the body without them."""
    out = {k: v for k, v in (body or {}).items() if k not in ("messages", "tools", "seed", "max_tokens",
                                                                "max_completion_tokens")}
    if "model" in out:
        out["model"] = servers.short_model(out["model"])
    return out


def mixed_settings(out_path, sent, body, a, model):
    """Why the run about to start would ask differently from the rows already in out_path; "" when it would not.
    Compared: the sampling fields of every row ("sent"), and the request body, system prompt and token-limit field of
    the last run record."""
    seen = set()
    with open(out_path, encoding="utf8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                if "sent" in r:
                    seen.add(json.dumps(r["sent"], sort_keys=True))
    want = json.dumps(sent, sort_keys=True)
    if seen and seen != {want}:
        return f"sampling sent {', '.join(sorted(seen))}, now {want}"
    run_path = os.path.splitext(out_path)[0] + ".run.json"
    if not os.path.exists(run_path):
        return ""
    runs = run_records(run_path)
    last = next((r for r in reversed(runs) if r.get("request_example")), None)
    if last is None:
        return ""
    before, now = request_settings(last["request_example"]), request_settings(body)
    diff = sorted(k for k in set(before) | set(now) if before.get(k) != now.get(k))
    if diff:
        return "request fields " + ", ".join(f"{k}: {before.get(k)!r} then, {now.get(k)!r} now" for k in diff)
    if (last.get("system") or None) != (a.system or None):
        return "the system prompt differs"
    if last.get("max_tokens_field", "max_tokens") != a.max_tokens_field:
        return "the token-limit field differs"
    return ""


def run_records(path):
    """The run record next to a result file; a plain message when it is not one."""
    import check_submission as C
    try:
        return C.load_records(path)
    except ValueError as e:
        sys.exit(f"{e}: move it aside, or use another --out")


def find_result(path):
    """A result file from a file or a folder that holds one."""
    if os.path.isdir(path):
        files = [os.path.join(path, x) for x in sorted(os.listdir(path)) if x.endswith(".jsonl")]
        if len(files) != 1:
            sys.exit(f"{path}: expected one .jsonl result file, found {len(files)}; name the file")
        return files[0]
    if not os.path.exists(path):
        sys.exit(f"{path}: no such file")
    return path


def report_with_parse_check(rows):
    """The detector's report (eval/report.py) with the control check of the tables: a control that asks for code
    also has to parse (tables.check_control), as in summary.json and the block."""
    import report
    import tables
    return report.report(rows, check=tables.check_control)


def thinking_on_text(path):
    """(text, counted) for a thinking-on result file: the tier's block from eval/think_pairs.py own_count(), or why
    there is none. The ordinary block is not shown: it counts every reply, the left out ones included."""
    import check_submission as C
    import think_pairs
    with open(path, encoding="utf8") as f:
        rows = [json.loads(x) for x in f if x.strip()]
    budgets = sorted({r["reasoning_budget"] for r in rows if r.get("reasoning_budget")})
    if budgets and budgets != [REASONING_BUDGET]:
        return (f"{THINKING_NOT_SCORED}: the tier's count is for a reasoning budget of {REASONING_BUDGET}, this file "
                f"has {', '.join(map(str, budgets))}"), False
    needs = f"{THINKING_NOT_SCORED}: the tier's count needs the full ranked set (180 answers, 62 controls, 2 repeats)"
    answered = {(r.get("id"), r.get("seed")) for r in rows if "skipped" not in r and "error" not in r}
    skipped = sum("skipped" in r and (r.get("id"), r.get("seed")) not in answered for r in rows)
    if skipped:
        return (f"{needs}; {skipped} controls were not asked or were refused by the server (all 62 controls are needed: a "
                "model that cannot call tools cannot send a thinking-on file)"), False
    try:
        count = think_pairs.own_count(path)
    except (ValueError, KeyError, TypeError) as e:
        return f"{needs}; {str(e).replace(path, os.path.basename(path))}", False
    return C.thinking_block(count) + "; compared with its thinking-off twin on the tab", True


def on_submit_hint(path):
    folder = shown_folder(path)
    return ("to send this run (it checks the file, shows what goes out and asks before it sends):\n"
            f'  langleak-bench submit {folder} --model "Model, quant" --server "server and version" '
            '--files "model.gguf=<sha256>" --server-command "llama-server ... --reasoning-budget 8192"\n'
            "  and, for the thinking-off twin, one of: --twin FOLDER, --twin-published NAME, --no-off-mode "
            "(the model cannot switch thinking off)")


def score(path, tier=None, no_tools=False, quiet=False):
    from langleak_bench import summary as S
    import detect
    path = os.path.abspath(find_result(path))
    out_dir = os.path.dirname(path)
    stem = os.path.splitext(path)[0]
    runs = None
    if os.path.exists(stem + ".run.json"):
        runs = run_records(stem + ".run.json")
    prompts_path = os.path.join(EVAL, "prompts.json")
    with open(prompts_path, encoding="utf8") as f:
        P = json.load(f)
    summ = S.summarise(path, P, prompts_path, tier, no_tools, runs)
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(summ, ensure_ascii=False, indent=1) + "\n")
    detect.NO_TOOLS = no_tools
    rows = [dict({k: v for k, v in r.items() if k != "error"}, skipped="no-tools", refused_by_server=r["error"],
                 **({"tools_unparsed": True} if S.unparsed_tools(r) else {}))
            if "error" in r and S.refused_tools(r) else r for r in detect.load([path], summ["seeds"])]
    rep = report_with_parse_check(rows)   # a tool request the server refused is n/a there too, as in summary.json
    with open(path, encoding="utf8") as f:   # by the stamp, or by the row field of another runner
        asked_on = summ.get("thinking_budget") or any(json.loads(x).get("thinking") == "on" for x in f if x.strip())
    with open(os.path.join(out_dir, "REPORT.md"), "w", encoding="utf8", newline="\n") as f:
        if asked_on:
            f.write("THINKING ON: this report takes every reply as it is, budget hits included; it is not the tier's "
                    "number.\n")
        f.write(f"Report of the detector for {os.path.basename(path)}, {summ['tier']} tier ({summ['seeds']} seed(s)). "
                "A control that asks for code passes only when its Python also parses (eval/code_check.py), as in the "
                "tables and summary.json.\n" + rep + "\n")
    if asked_on:   # a thinking-on file: its ordinary block is not the tier's number
        text = (thinking_on_text(path)[0]
                + "\n(summary.json and REPORT.md take every reply as it is; they are not the tier's number)")
    else:
        text = S.block(summ)
    if not quiet:
        print()
        print(text)
        print()
        print(f"wrote {os.path.join(out_dir, 'summary.json')} and REPORT.md")
    return summ, text


def main(argv=None):
    utf8_console()
    servers.user_agent(__version__)
    argv = list(sys.argv[1:] if argv is None else argv)
    sub = argv[0] if argv and argv[0] in ("run", "score", "check", "submit", "multiturn") else None
    if sub:
        argv = argv[1:]
    if sub == "multiturn":
        from langleak_bench import multiturn
        return multiturn.main(argv)
    if sub == "check":
        import check_submission
        sys.argv = ["langleak-bench check"] + argv
        return check_submission.main()
    if sub == "submit":
        from langleak_bench import submit
        return submit.main(argv)
    if sub == "score":
        ap = argparse.ArgumentParser(prog="langleak-bench score", description="Score a result file: summary.json, "
                                     "REPORT.md and the short block.")
        ap.add_argument("path", help="a result folder or its .jsonl file")
        ap.add_argument("--tier", choices=list(TIER_SEEDS), help="score this tier's seeds only; default: the largest "
                        "tier the file holds")
        ap.add_argument("--no-tools", action="store_true", help="the tool controls are n/a")
        a = ap.parse_args(argv)
        score(a.path, a.tier, a.no_tools)
        return 0
    ap = argparse.ArgumentParser(prog="langleak-bench" + (" run" if sub else ""), description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"langleak-bench {__version__}")
    run_args(ap)
    a = ap.parse_args(argv)
    path, stopped = run(a)
    if sub == "run":
        print(f"score with: langleak-bench score {os.path.dirname(path)}")
        return 0
    if stopped:
        return 1
    if getattr(a, "thinking", "off") == "on":   # no ordinary block and no summary.json: see thinking_on_text()
        import detect
        detect.NO_TOOLS = a.no_tools
        text, counted = thinking_on_text(path)
        print(text)
        if counted:
            print(on_submit_hint(path))
        return 0
    summ, _ = score(path, a.tier, a.no_tools)
    print(next_step(path, summ))
    return 0


def shown_folder(path):
    """The folder of a result file as a command takes it."""
    folder = os.path.dirname(path)
    try:
        folder = os.path.relpath(folder)
    except ValueError:   # Windows: another drive than the current folder
        pass
    return f'"{folder}"' if " " in folder else folder


def next_step(path, summ):
    """The line after the block: how this run becomes a leaderboard row."""
    folder = shown_folder(path)
    line = f'  langleak-bench submit {folder} --model "Model, quant" --server "server and version"'
    if summ.get("seeds", 0) < TIER_SEEDS["ranked"]:
        return "for the leaderboard: the same command with --tier ranked (asks only what is missing), then\n" + line
    if not summ.get("complete", True):
        return ("for the leaderboard: this file is partial; run the same command again (without --langs) until "
                "nothing is missing, then\n" + line)
    return ("to put this row on the leaderboard:\n" + line + "\n  (it checks the file, shows what goes out and asks "
            "before it opens a pull request on the results dataset)")


if __name__ == "__main__":
    sys.exit(main())
