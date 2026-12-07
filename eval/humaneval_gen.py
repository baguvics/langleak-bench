"""Generate answers to HumanEval+ for several variants; the answers are scored elsewhere, in a sandbox.

  python -X utf8 eval/humaneval_gen.py --data path/to/HumanEvalPlus.jsonl.gz --variants stock,lora_orpo \
      --out out/humaneval --gpu-free

Nothing here runs model-written code. Per variant it writes
  <out>/<variant>.raw.jsonl   task_id, the full answer, finish_reason, token count
  <out>/<variant>.jsonl       {"task_id", "solution"}: the input format of EvalPlus. "solution" is the full answer;
                              `evalplus.sanitize` extracts the code from it, the same way for every variant.
Scoring, on a machine where running untrusted code is acceptable (a throwaway container or VM):
  evalplus.sanitize --samples <variant>.jsonl
  evalplus.evaluate --dataset humaneval --samples <variant>-sanitized.jsonl

The request is one user message: the instruction below, then the task's prompt in a code block. Greedy
(temperature 0), thinking off, no system prompt, no presence penalty. The dataset file is the one EvalPlus
publishes; it is not part of this repository.
"""
import argparse
import contextlib
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import lfcore  # noqa: E402
import lfserver  # noqa: E402

INSTRUCTION = "Please provide a self-contained Python script that solves the following problem in a markdown code block:"


def load_tasks(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf8") as f:
        tasks = [json.loads(line) for line in f if line.strip()]
    missing = [k for k in ("task_id", "prompt") if k not in tasks[0]]
    if missing:
        sys.exit(f"{path}: no field {missing} in the first record; its fields are {sorted(tasks[0])}")
    return tasks


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--variants", default="stock")
    ap.add_argument("--out", default="out/humaneval")
    ap.add_argument("--max-tokens", type=int, default=4096)
    ap.add_argument("--limit", type=int, default=0, help="first N tasks only (for a trial run)")
    ap.add_argument("--local")
    ap.add_argument("--attach", help="base URL of a server that is already running (no launch; one variant)")
    ap.add_argument("--gpu-free", action="store_true")
    a = ap.parse_args()
    cfg = lfcore.load_local(a.local)
    with open(os.path.join(HERE, "variants.json"), encoding="utf8") as f:
        V = json.load(f)["variants"]
    tasks = load_tasks(a.data)
    if a.limit:
        tasks = tasks[:a.limit]
    print(f"{len(tasks)} tasks from {os.path.basename(a.data)}")
    if not a.gpu_free and not a.attach:
        sys.exit("nothing started: pass --gpu-free when the GPU is free for this run")
    os.makedirs(a.out, exist_ok=True)
    for name in a.variants.split(","):
        v = V[name]
        tag = name.replace("+", "_")
        raw_path = os.path.join(a.out, tag + ".raw.jsonl")
        done = {}
        if os.path.exists(raw_path):
            with open(raw_path, encoding="utf8") as f:
                done = {r["task_id"]: r for r in map(json.loads, f) if not r.get("error")}
        todo = [t for t in tasks if t["task_id"] not in done]
        print(f"== {name}: {len(todo)} tasks to answer")
        if todo:
            subst = lambda s: next((s.replace("{" + k + "}", val) for k, val in cfg.items()
                                    if isinstance(val, str) and "{" + k + "}" in s), s)
            args = []
            for x in v.get("args", []):
                while "{" in x and subst(x) != x:
                    x = subst(x)
                args.append(x)
            with (contextlib.nullcontext(a.attach) if a.attach else
                  lfserver.Server(cfg, v.get("server", "clean"), extra_args=args,
                                  log_path=os.path.join(a.out, tag + ".server.log"))) as base:
                with open(raw_path, "a", encoding="utf8") as f:
                    for n, t in enumerate(todo, 1):
                        body = dict(stream=False, cache_prompt=False, seed=1, temperature=0, max_tokens=a.max_tokens,
                                    chat_template_kwargs={"enable_thinking": False},
                                    messages=[{"role": "user", "content": f"{INSTRUCTION}\n```\n{t['prompt'].strip()}\n```"}])
                        body.update(v.get("body", {}))
                        try:
                            r = lfserver.post(base + "/v1/chat/completions", body)
                            ch = r["choices"][0]
                            row = dict(task_id=t["task_id"], variant=name, text=ch["message"].get("content") or "",
                                       finish_reason=ch.get("finish_reason"),
                                       n_tokens=(r.get("usage") or {}).get("completion_tokens"))
                        except (OSError, KeyError, ValueError) as e:   # a re-run picks the task up again
                            row = dict(task_id=t["task_id"], variant=name, error=f"{type(e).__name__} {e}"[:300])
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")
                        f.flush()
                        if not row.get("error"):
                            done[t["task_id"]] = row
                        print(f"   {n}/{len(todo)} {t['task_id']} {row.get('error') or row['finish_reason']}", end="\r")
                print()
        rows = [done[t["task_id"]] for t in tasks if t["task_id"] in done]
        with open(os.path.join(a.out, tag + ".jsonl"), "w", encoding="utf8") as f:
            for r in rows:
                f.write(json.dumps(dict(task_id=r["task_id"], solution=r["text"]), ensure_ascii=False) + "\n")
        cut = sum(r["finish_reason"] != "stop" for r in rows)
        empty = sum(not r["text"].strip() for r in rows)
        print(f"   {len(rows)}/{len(tasks)} answers; not finished with 'stop': {cut}; empty: {empty}")


if __name__ == "__main__":
    main()
