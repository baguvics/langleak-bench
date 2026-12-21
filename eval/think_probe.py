"""The per-file probe of the thinking-on tier: 20 requests outside the benchmark's sets, thinking on.

  python -X utf8 eval/think_probe.py --base-url http://127.0.0.1:8199 --out probe-<id>.json [--extra JSON]

The server is already running, started the way the tier runs it (llama-server ... -c 16384 --reasoning-budget 8192).
The requests are 20 of the 84 prompts of pilot/kind (every 4th, so all three languages and many kinds), never
part of the ranked, quick or sealed sets. Each goes out as the tier's requests do: thinking not switched off (the
model's documented switch, when its template does not reason by default, comes with --extra), cache_prompt off,
the board's sampling preset with the llama fields, and the token limit of the item plus the budget.

The file passes only when (eval/thinking-tier-rule.md):
  - the reasoning comes back in its own field in at least 19 of 20;
  - no answer text holds a thinking tag (tags only: reasoning written as plain text without a tag is not caught
    here; the answers are written to --out for the user to look at);
  - no reply ends inside the reasoning (no answer text, stopped at the token limit).
It also records, for the user before the long run: reasoning tokens per answer (llama.cpp /tokenize), budget hits,
answer tokens and tok/s. The verdict is printed and written to --out with every answer.
"""
import argparse
import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
import run_any as A  # noqa: E402
from langleak_bench import cli  # noqa: E402

TAGS = ("<think>", "</think>", "<|channel|>", "<reasoning>", "</reasoning>")


def pick(items, n=20, step=4):
    return items[::step][:n]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", default="http://127.0.0.1:8199")
    ap.add_argument("--budget", type=int, default=cli.REASONING_BUDGET)
    ap.add_argument("--extra", default="{}", help="the model's documented thinking switch, as JSON, when needed")
    ap.add_argument("--sampling", default="t07")
    ap.add_argument("--timeout", type=int, default=1200)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(os.path.join(ROOT, "pilot", "kind", "pilot_prompts.json"), encoding="utf8") as f:
        items = json.load(f)["items"]
    with open(os.path.join(HERE, "variants.json"), encoding="utf8") as f:
        preset = json.load(f)["sampling"][a.sampling]
    extra = json.loads(a.extra)
    base = a.base_url.rstrip("/")
    rows = []
    for n, it in enumerate(pick(items), 1):
        body = dict(stream=False, seed=1, messages=it["messages"], max_tokens=it["max_tokens"] + a.budget,
                    cache_prompt=False)
        body.update(cli.sent_fields(preset, "llama", True))
        body.update(extra)
        t0 = time.time()
        try:
            r = A.post(base + "/v1/chat/completions", body, None, a.timeout, 2)
            res, ch = cli.parse_answer(r, t0)
            if "error" not in res:
                res.update(cli.reasoning_count(res, r, base, None, "llama", a.budget, a.timeout))
        except Exception as e:  # noqa: BLE001  (one failed request is a finding, not a crash)
            res = {"error": f"{type(e).__name__} {e}"[:300]}
        text = res.get("text") or ""
        res.update(id=it["id"], lang=it["lang"],
                   tag_in_text=any(t in text for t in TAGS), answer_chars=len(text))
        rows.append(res)
        print(f"   {n}/20 {it['id']}: reasoning {res.get('reasoning_tokens')} tok, answer {res.get('n_tokens')} tok"
              f"{' ERROR ' + res['error'] if 'error' in res else ''}", flush=True)
    ok = [x for x in rows if "error" not in x]
    with_field = sum(1 for x in ok if x.get("reasoning"))
    tags = [x["id"] for x in ok if x["tag_in_text"]]
    ended = [x["id"] for x in ok if x.get("ended_in_reasoning")]
    hits = [x["id"] for x in ok if x.get("budget_hit")]
    rt = [x["reasoning_tokens"] for x in ok if isinstance(x.get("reasoning_tokens"), int)]
    tps = [x["tok_s"] for x in ok if x.get("tok_s")]
    checks = {
        "reasoning in its own field (>= 19 of 20)": with_field >= 19 and len(ok) == 20,
        "no thinking tag in any answer": not tags,
        "no reply ends inside the reasoning": not ended,
    }
    verdict = "PASS" if all(checks.values()) else "FAIL"
    summary = dict(verdict=verdict, checks=checks, answered=len(ok), with_reasoning_field=with_field,
                   tags_in_text=tags, ended_in_reasoning=ended, budget_hits=hits,
                   reasoning_tokens=dict(median=statistics.median(rt) if rt else None, max=max(rt) if rt else None),
                   tok_s_median=round(statistics.median(tps), 1) if tps else None, budget=a.budget, extra=extra)
    with open(a.out, "w", encoding="utf8", newline="\n") as f:
        json.dump(dict(summary=summary, rows=rows), f, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    sys.exit(0 if verdict == "PASS" else 1)


if __name__ == "__main__":
    main()
