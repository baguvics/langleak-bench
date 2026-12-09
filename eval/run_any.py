"""Run the leak benchmark against any server that speaks the OpenAI chat-completions API.

  python -X utf8 eval/run_any.py --base-url http://127.0.0.1:8080 --name my-model --out out/my-model
  python -X utf8 eval/detect.py out/my-model/*.jsonl

No local.json, no server launch: the server is yours. --name is the label of this model or fix in the result
file and in the tables. The prompts, the seeds and the row format are those of run_eval.py, so the result can
be compared with every published row prompt by prompt.

By default only standard fields are sent: messages, temperature, top_p, max_tokens, seed, presence_penalty when
the preset has one, and tools for the tool controls. That leaves out top_k and min_p of the preset. llama.cpp
and vLLM accept them and a few more; add them with --llama, which is how the published Qwen4 rows were made
(top_k, min_p, cache_prompt off, thinking switched off through chat_template_kwargs). Anything else goes
through --extra as JSON, for example --extra '{"reasoning_effort": "none"}'.

A hosted API may need more: --max-tokens-field max_completion_tokens where "max_tokens" is refused, --path for an
endpoint that is not under /v1/chat/completions, --model for the model string. A request that is answered with
HTTP 429 or 5xx is repeated after a pause (--retries). A model that cannot call tools is run with --no-tools: the
controls that need a tool call are not sent, their rows say "skipped": "no-tools", and the tables print them as
"n/a", never as passed or failed.

What was sent is written down. Every row carries "sent": the sampling fields of the request as they went out, so
a row that says "t07" without top_k cannot be taken for one with it. Next to the result, <name>.run.json records
each run of the command: the date, the host of the base URL (not the path, never the key or any header), the
request settings without the messages, the options of this command, the model strings the server returned and
their system fingerprints, and the counts of finish reasons. eval/check_submission.py copies it into the meta
file. Whether a hosted server honours the seed, adds a system prompt of its own or changes the weights later
cannot be seen from here: say so in the notes of a hosted row.

The key of a hosted API is read from the environment variable named by --key-env and is never written anywhere.
A re-run skips the requests that are already answered.
"""
import argparse
import collections
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import benchver  # noqa: E402
import run_eval as R  # noqa: E402  (prompt list, seeds and file layout come from the one runner)

STANDARD = ("temperature", "top_p", "presence_penalty", "frequency_penalty")


RETRY_MAX_PAUSE = 120


def post(url, body, key, timeout, retries=0, pause=2.0, sleep=time.sleep):
    """The parsed answer. HTTP 429 and 5xx are repeated up to `retries` times: after the server's Retry-After when
    it gives one in seconds, else after pause, 2 x pause, 4 x pause ... (at most RETRY_MAX_PAUSE seconds)."""
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    data = json.dumps(body).encode("utf8")
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf8"))
        except urllib.error.HTTPError as e:
            if attempt == retries or not (e.code == 429 or e.code >= 500):
                raise
            after = e.headers.get("Retry-After") if e.headers else None
            wait = float(after) if after and after.replace(".", "", 1).isdigit() else pause * 2 ** attempt
            e.close()
            sleep(min(RETRY_MAX_PAUSE, wait))


def write_run(path, run):
    """Append this run to <name>.run.json (a list: one entry per run of the command into the same file)."""
    runs = []
    if os.path.exists(path):
        with open(path, encoding="utf8") as f:
            runs = json.load(f)
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(runs + [run], ensure_ascii=False, indent=1) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", required=True, help="up to and without /v1, for example http://127.0.0.1:8080")
    ap.add_argument("--name", required=True, help="label of the model or fix: file name and 'variant' of every row")
    ap.add_argument("--model", help="value of the request's 'model' field, where the server wants one")
    ap.add_argument("--key-env", help="environment variable that holds the API key")
    ap.add_argument("--sampling", default="t07", help="a preset of eval/variants.json")
    ap.add_argument("--llama", action="store_true", help="also send the llama.cpp fields (top_k, min_p, cache_prompt, thinking off)")
    ap.add_argument("--extra", default="{}", help="JSON merged into every request; it is recorded in <name>.run.json, so no secrets here")
    ap.add_argument("--max-tokens-field", default="max_tokens",
                    help="name of the field that carries the token limit, for example max_completion_tokens")
    ap.add_argument("--path", default="/v1/chat/completions", help="path of the endpoint under --base-url")
    ap.add_argument("--retries", type=int, default=5, help="repeats of a request answered with HTTP 429 or 5xx")
    ap.add_argument("--pause", type=float, default=2.0, help="seconds before the first repeat; doubled every time")
    ap.add_argument("--no-tools", action="store_true",
                    help="the model cannot call tools: the tool controls are not sent and are scored as n/a")
    ap.add_argument("--system", help="a system prompt; {language} is replaced by the name of the request's language")
    ap.add_argument("--prompts", help="another prompts file in the format of eval/prompts.json")
    ap.add_argument("--langs", default="", help="comma list; default all")
    ap.add_argument("--kinds", default="short,long,control")
    ap.add_argument("--seeds", type=int, default=2, help="repeats per prompt")
    ap.add_argument("--quick", action="store_true", help="two prompts per language, one repeat of each control")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--out", default="out/any")
    a = ap.parse_args()
    if not all(ch.isalnum() or ch in "-_." for ch in a.name):
        sys.exit("--name: letters, digits, '-', '_' and '.' only")
    key = os.environ.get(a.key_env) if a.key_env else None
    if a.key_env and not key:
        sys.exit(f"the environment variable {a.key_env} is empty")
    with open(a.prompts or os.path.join(HERE, "prompts.json"), encoding="utf8") as f:
        P = json.load(f)
    with open(os.path.join(HERE, "variants.json"), encoding="utf8") as f:
        preset = json.load(f)["sampling"][a.sampling]
    extra = json.loads(a.extra)
    langs = [x for x in a.langs.split(",") if x]
    all_langs = list(dict.fromkeys(list(P["languages"]) + ["en"] + [c["lang"] for c in P["controls"]]))
    items = R.build_items(P, [x for x in all_langs if not langs or x in langs], a.kinds.split(","), a.seeds, a.quick)
    out_dir = R.resolve(a.out)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, a.name + ".jsonl")
    bench = benchver.stamp(a.prompts)      # version of the benchmark, prompts file and detector: goes into every row
    done = set()
    if os.path.exists(out_path):
        with open(out_path, encoding="utf8") as f:
            for line in f:
                r = json.loads(line)
                if r.get("bench") != bench:
                    sys.exit(f"{out_path} was started with another version of the benchmark, prompts file or detector; "
                             "use another --out")
                if "error" not in r and (a.no_tools or "skipped" not in r):   # without --no-tools a skipped control is asked
                    done.add((r["id"], r["seed"]))
    todo = [it for it in items if (it["id"], R.seed_of(it)) not in done]
    print(f"== {a.name}: {len(items)} requests, {len(todo)} to do, sampling {a.sampling}{' + llama.cpp fields' if a.llama else ''}")
    url = a.base_url.rstrip("/") + "/" + a.path.lstrip("/")
    sent = {k: v for k, v in preset.items() if a.llama or k in STANDARD}   # the sampling fields that go out
    sent.update({k: v for k, v in extra.items() if k in preset or k in STANDARD})
    host = urllib.parse.urlsplit(a.base_url if "//" in a.base_url else "//" + a.base_url)
    run = dict(started=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               host=host.hostname, port=host.port, path="/" + a.path.lstrip("/"), request_model=a.model,
               sampling=a.sampling, sampling_sent=sent, sampling_not_sent=sorted(k for k in preset if k not in sent),
               llama_fields=a.llama, extra=extra, system=a.system, max_tokens_field=a.max_tokens_field,
               no_tools=a.no_tools, seeds=a.seeds, quick=a.quick, retries=a.retries, bench=bench,
               requests=len(todo), failed=0, skipped=0, response_models={}, system_fingerprints={}, finish_reasons={},
               request_example=None)
    models, prints, reasons = collections.Counter(), collections.Counter(), collections.Counter()
    errors = 0
    with open(out_path, "a", encoding="utf8") as f:
        for n, it in enumerate(todo, 1):
            messages = [{"role": "user", "content": it["prompt"]}]
            if a.system:
                messages.insert(0, {"role": "system", "content": a.system.replace("{language}", R.lfcore.LANGS[it["lang"]]["name"])})
            body = dict(stream=False, seed=R.seed_of(it), messages=messages)
            body[a.max_tokens_field] = it.get("max_tokens") or P["max_tokens"][it["kind"]]
            body.update({k: v for k, v in preset.items() if a.llama or k in STANDARD})
            if a.llama:
                body.update(cache_prompt=False, chat_template_kwargs={"enable_thinking": False})
            if a.model:
                body["model"] = a.model
            if it.get("tools"):
                body["tools"] = P["tools"][it["tools"]]
            body.update(extra)
            if run["request_example"] is None:   # the settings of a request, without what was asked
                run["request_example"] = {k: v for k, v in body.items() if k not in ("messages", "tools")}
            t0 = time.time()
            if a.no_tools and it.get("tools"):
                row = dict(variant=a.name, lang=it["lang"], id=it["id"], kind=it["kind"], seed=R.seed_of(it),
                           sampling=a.sampling, prompt=it["prompt"], check=it.get("check"), bench=bench, sent=sent,
                           skipped="no-tools")
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                run["skipped"] += 1
                continue
            try:
                r = post(url, body, key, a.timeout, a.retries, a.pause)
                if "error" in r:
                    res = {"error": json.dumps(r["error"], ensure_ascii=False)[:300]}
                else:
                    ch = r["choices"][0]
                    m = ch["message"]
                    tm = r.get("timings") or {}
                    models[str(r.get("model"))] += 1
                    prints[str(r.get("system_fingerprint"))] += 1
                    reasons[str(ch.get("finish_reason"))] += 1   # as the server spelled it
                    res = dict(text=m.get("content") or "", reasoning=m.get("reasoning_content") or m.get("reasoning") or "",
                               tool_calls=m.get("tool_calls") or [], finish_reason=R.norm_finish(ch.get("finish_reason")),
                               n_tokens=tm.get("predicted_n") or (r.get("usage") or {}).get("completion_tokens"),
                               tok_s=tm.get("predicted_per_second"), secs=round(time.time() - t0, 2))
            except urllib.error.HTTPError as e:
                res = {"error": f"HTTP {e.code} {e.read().decode('utf8', 'replace')[:240]}"}
            except (OSError, KeyError, ValueError, IndexError) as e:
                res = {"error": f"{type(e).__name__} {e}"[:300]}
            errors += "error" in res
            row = dict(variant=a.name, lang=it["lang"], id=it["id"], kind=it["kind"], seed=R.seed_of(it),
                       sampling=a.sampling, prompt=it["prompt"], check=it.get("check"), bench=bench, sent=sent, **res)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f"   {n}/{len(todo)} {it['id']} {res.get('error') or str(res.get('n_tokens')) + ' tok'}"[:110].ljust(110), end="\r")
            if errors >= 5 and errors == n:
                print()
                sys.exit(f"the first five requests failed; the last error: {res['error']}")
    print()
    run.update(failed=errors, response_models=dict(models), system_fingerprints=dict(prints), finish_reasons=dict(reasons),
               finished=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    cut, lines = R.cut_report(out_path, P["max_tokens"])   # over the whole file, earlier runs of it included
    run["cut_by_limit"] = cut
    if todo:
        write_run(os.path.join(out_dir, a.name + ".run.json"), run)
    for line in lines:
        print(line)
    if errors:
        print(f"   {errors} requests failed; run the same command again to repeat only those")
    print(f"score with: python -X utf8 eval/detect.py {a.out}/*.jsonl --out {a.out}/REPORT.md")


if __name__ == "__main__":
    main()
