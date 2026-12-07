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

The key of a hosted API is read from the environment variable named by --key-env and is never written anywhere.
A re-run skips the requests that are already answered.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import benchver  # noqa: E402
import run_eval as R  # noqa: E402  (prompt list, seeds and file layout come from the one runner)

STANDARD = ("temperature", "top_p", "presence_penalty", "frequency_penalty")


def post(url, body, key, timeout):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf8"), headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf8"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", required=True, help="up to and without /v1, for example http://127.0.0.1:8080")
    ap.add_argument("--name", required=True, help="label of the model or fix: file name and 'variant' of every row")
    ap.add_argument("--model", help="value of the request's 'model' field, where the server wants one")
    ap.add_argument("--key-env", help="environment variable that holds the API key")
    ap.add_argument("--sampling", default="t07", help="a preset of eval/variants.json")
    ap.add_argument("--llama", action="store_true", help="also send the llama.cpp fields (top_k, min_p, cache_prompt, thinking off)")
    ap.add_argument("--extra", default="{}", help="JSON merged into every request")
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
                if "error" not in r:
                    done.add((r["id"], r["seed"]))
    todo = [it for it in items if (it["id"], R.seed_of(it)) not in done]
    print(f"== {a.name}: {len(items)} requests, {len(todo)} to do, sampling {a.sampling}{' + llama.cpp fields' if a.llama else ''}")
    url = a.base_url.rstrip("/") + "/v1/chat/completions"
    errors = 0
    with open(out_path, "a", encoding="utf8") as f:
        for n, it in enumerate(todo, 1):
            messages = [{"role": "user", "content": it["prompt"]}]
            if a.system:
                messages.insert(0, {"role": "system", "content": a.system.replace("{language}", R.lfcore.LANGS[it["lang"]]["name"])})
            body = dict(stream=False, seed=R.seed_of(it), messages=messages,
                        max_tokens=it.get("max_tokens") or P["max_tokens"][it["kind"]])
            body.update({k: v for k, v in preset.items() if a.llama or k in STANDARD})
            if a.llama:
                body.update(cache_prompt=False, chat_template_kwargs={"enable_thinking": False})
            if a.model:
                body["model"] = a.model
            if it.get("tools"):
                body["tools"] = P["tools"][it["tools"]]
            body.update(extra)
            t0 = time.time()
            try:
                r = post(url, body, key, a.timeout)
                if "error" in r:
                    res = {"error": json.dumps(r["error"], ensure_ascii=False)[:300]}
                else:
                    ch = r["choices"][0]
                    m = ch["message"]
                    tm = r.get("timings") or {}
                    res = dict(text=m.get("content") or "", reasoning=m.get("reasoning_content") or "",
                               tool_calls=m.get("tool_calls") or [], finish_reason=ch.get("finish_reason"),
                               n_tokens=tm.get("predicted_n") or (r.get("usage") or {}).get("completion_tokens"),
                               tok_s=tm.get("predicted_per_second"), secs=round(time.time() - t0, 2))
            except urllib.error.HTTPError as e:
                res = {"error": f"HTTP {e.code} {e.read().decode('utf8', 'replace')[:240]}"}
            except (OSError, KeyError, ValueError, IndexError) as e:
                res = {"error": f"{type(e).__name__} {e}"[:300]}
            errors += "error" in res
            row = dict(variant=a.name, lang=it["lang"], id=it["id"], kind=it["kind"], seed=R.seed_of(it),
                       sampling=a.sampling, prompt=it["prompt"], check=it.get("check"), bench=bench, **res)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f"   {n}/{len(todo)} {it['id']} {res.get('error') or str(res.get('n_tokens')) + ' tok'}"[:110].ljust(110), end="\r")
            if errors >= 5 and errors == n:
                print()
                sys.exit(f"the first five requests failed; the last error: {res['error']}")
    print()
    if errors:
        print(f"   {errors} requests failed; run the same command again to repeat only those")
    print(f"score with: python -X utf8 eval/detect.py {a.out}/*.jsonl --out {a.out}/REPORT.md")


if __name__ == "__main__":
    main()
