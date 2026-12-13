"""Thinking pilot runner (see thinking-pilot-rule.md): run_pilot.py with thinking on. Starts llama-server
for one model, sends every pilot item with seeds 1 and 2, writes rows in the run_any row format (plus task_kind,
topic, reasoning_tokens, budget_hit) and stops the server it started.

  python -X utf8 run_pilot_think.py MODEL_KEY [--port 8196] [--limit N]

Resumable: rows already in runs-think/<key>.jsonl with an answer are skipped. Same settings as the models' board rows:
llama.cpp db7654fe6 (b13015), --fit on, -np 1, -c 16384, no drafter, "llama" sampling preset, thinking ON with
--reasoning-budget 8192 (max_tokens = the kind pilot's value + 8192), cache_prompt off. Output: runs-think/<key>.jsonl.
"""
import argparse
import json
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).parent
# Machine paths (llama-server.exe and one GGUF per model key) live in local_paths.json next to this file:
# {"server": "...", "models": {"qwen4-35b-a3b": "...", ...}}. Keys used by the pilot:
KEYS = ["qwen4-35b-a3b", "qwen3.6-35b-a3b", "qwen3.8-27b", "gemma4-26b-a4b"]
BUDGET = 8192
PATHS = json.loads((HERE / "local_paths.json").read_text(encoding="utf8"))
SERVER, MODELS = PATHS["server"], PATHS["models"]
SAMPLING = dict(temperature=0.7, top_p=0.8, top_k=20, min_p=0)


def post(url, body, timeout=1200):
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf8"), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf8"))


def wait_ready(base, proc, secs=900):
    t0 = time.time()
    while time.time() - t0 < secs:
        if proc.poll() is not None:
            raise SystemExit(f"server exited with code {proc.returncode}")
        try:
            with urllib.request.urlopen(base + "/health", timeout=5) as r:
                if r.status == 200:
                    return
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(3)
    raise SystemExit("server not ready in time")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model", choices=KEYS)
    ap.add_argument("--port", type=int, default=8196)
    ap.add_argument("--limit", type=int, default=0, help="only the first N requests (a smoke test)")
    ap.add_argument("--out", default="")
    ap.add_argument("--prompts", default="", help="another prompt file (tests only; the pilot uses pilot_prompts.json)")
    a = ap.parse_args()

    data = json.loads((pathlib.Path(a.prompts) if a.prompts else HERE / "pilot_prompts.json").read_text(encoding="utf8"))
    out = pathlib.Path(a.out) if a.out else HERE / "runs-think" / f"{a.model}.jsonl"
    out.parent.mkdir(exist_ok=True)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf8").splitlines():
            r = json.loads(line)
            if "text" in r:
                done.add((r["id"], r["seed"]))
    todo = [(it, s) for it in data["items"] for s in data["seeds"] if (it["id"], s) not in done]
    if a.limit:
        todo = todo[:a.limit]
    print(f"{a.model}: {len(todo)} requests to send, {len(done)} already done", flush=True)
    if not todo:
        return

    log = open(out.with_suffix(".server.log"), "a", encoding="utf8")
    cmd = [SERVER, "-m", MODELS[a.model], "--host", "127.0.0.1", "--port", str(a.port), "--jinja", "--no-webui",
           "-np", "1", "-c", "16384", "--fit", "on", "--reasoning-budget", str(BUDGET)]
    proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
    print(f"server pid {proc.pid}", flush=True)
    base = f"http://127.0.0.1:{a.port}"
    try:
        wait_ready(base, proc)
        with open(out, "a", encoding="utf8") as f:
            for n, (it, seed) in enumerate(todo, 1):
                body = dict(stream=False, seed=seed, messages=it["messages"], max_tokens=it["max_tokens"] + BUDGET,
                            cache_prompt=False, chat_template_kwargs={"enable_thinking": True}, **SAMPLING)
                t0 = time.time()
                try:
                    r = post(base + "/v1/chat/completions", body)
                    ch = r["choices"][0]
                    m = ch["message"]
                    tm = r.get("timings") or {}
                    fr = ch.get("finish_reason")
                    res = dict(text=m.get("content") or "",
                               reasoning=m.get("reasoning_content") or "",
                               finish_reason="length" if str(fr).lower() in ("length", "max_tokens") else fr,
                               n_tokens=tm.get("predicted_n"), tok_s=tm.get("predicted_per_second"),
                               secs=round(time.time() - t0, 2))
                    rt = 0
                    if res["reasoning"]:
                        rt = len(post(base + "/tokenize", dict(content=res["reasoning"]))["tokens"])
                    res.update(reasoning_tokens=rt, budget_hit=rt >= BUDGET - 6)
                except (urllib.error.URLError, OSError, KeyError, ValueError, IndexError) as e:
                    res = dict(error=f"{type(e).__name__} {e}"[:300])
                row = dict(variant=a.model, lang=it["lang"], id=it["id"], task_kind=it["task_kind"], topic=it["topic"],
                           kind="long" if it["task_kind"] == "K04" else "short", seed=seed,
                           sampling="llama", prompt=it["detector_prompt"], **res)
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                print(f"{n}/{len(todo)} {it['id']} s{seed} {res.get('n_tokens')} tok {res.get('secs')} s"
                      f" {res.get('finish_reason') or res.get('error')}", flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(30)
        except subprocess.TimeoutExpired:
            proc.kill()
        print(f"server pid {proc.pid} stopped", flush=True)


if __name__ == "__main__":
    sys.exit(main())
