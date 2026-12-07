"""Speed cost of a per-request option, measured inside one server process.

  python -X utf8 eval/bench_speed.py --server guard --option script_guard --gpu-free
  python -X utf8 eval/bench_speed.py --server patched --option lang_guard --langs ru,uk --gpu-free
  python -X utf8 eval/bench_speed.py --server clean --lora path/adapter.gguf --gpu-free     # cost of an unmerged LoRA

Tokens per second drift by several percent between server launches and over a session (temperature, other programs),
which is more than the cost of a sampler. Here the same prompts are sent with the option off and on, alternating, to
one running server, so both conditions share the same state. Reported: median tokens per second of each condition
and the median of the per-prompt ratios.
"""
import argparse
import json
import os
import statistics
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import lfcore  # noqa: E402
import lfserver  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--server", default="guard", help="entry of local.json 'servers'")
    ap.add_argument("--option", default="script_guard", help="boolean request field to switch")
    ap.add_argument("--lora", help="instead of --option: load this adapter and switch its scale between 0 and 1 per request")
    ap.add_argument("--langs", default="ru,de,el,th,ja,ar,hi,fr")
    ap.add_argument("--rounds", type=int, default=2, help="passes over the prompts; the order of off/on alternates")
    ap.add_argument("--max-tokens", type=int, default=400)
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "speed"))
    ap.add_argument("--gpu-free", action="store_true")
    ap.add_argument("--local")
    a = ap.parse_args()
    if not a.gpu_free:
        sys.exit("this starts llama-server: pass --gpu-free when the GPU is free for it")
    cfg = lfcore.load_local(a.local)
    P = json.load(open(os.path.join(HERE, "prompts.json"), encoding="utf8"))
    prompts = [(lang, P["languages"][lang]["l1"]) for lang in a.langs.split(",") if lang in P["languages"]]
    os.makedirs(a.out, exist_ok=True)
    rows = []
    extra = ["--lora", os.path.abspath(a.lora)] if a.lora else []
    name = "lora" if a.lora else a.option
    with lfserver.Server(cfg, a.server, extra_args=extra, log_path=os.path.join(a.out, f"{a.server}.server.log")) as base:
        def ask(prompt, on, seed):
            body = dict(stream=False, cache_prompt=False, seed=seed, max_tokens=a.max_tokens, temperature=0.7, top_p=0.8,
                        top_k=20, chat_template_kwargs={"enable_thinking": False},
                        messages=[{"role": "user", "content": prompt}])
            if a.lora:
                body["lora"] = [{"id": 0, "scale": 1.0 if on else 0.0}]
            elif on:
                body[a.option] = True
            t = lfserver.post(base + "/v1/chat/completions", body).get("timings") or {}
            return t.get("predicted_n", 0), t.get("predicted_per_second", 0.0)
        ask(prompts[0][1], False, 1)   # warm-up, not counted
        for rnd in range(a.rounds):
            for i, (lang, prompt) in enumerate(prompts):
                seed = zlib.crc32(f"{lang}{rnd}".encode())
                order = (False, True) if (i + rnd) % 2 == 0 else (True, False)
                res = {on: ask(prompt, on, seed) for on in order}
                rows.append(dict(lang=lang, round=rnd, off=res[False], on=res[True]))
                print(f"   {lang} round {rnd}: off {res[False][1]:.1f} tok/s, on {res[True][1]:.1f} tok/s", flush=True)
    rows = [r for r in rows if r["off"][0] >= 100 and r["on"][0] >= 100]
    off = statistics.median(r["off"][1] for r in rows)
    on = statistics.median(r["on"][1] for r in rows)
    ratio = statistics.median(r["on"][1] / r["off"][1] for r in rows)
    summary = dict(server=a.server, option=name, pairs=len(rows), median_off=round(off, 1), median_on=round(on, 1),
                   median_ratio=round(ratio, 4), cost_percent=round((1 - ratio) * 100, 1))
    with open(os.path.join(a.out, f"{a.server}.{name}.json"), "w", encoding="utf8") as f:
        json.dump(dict(summary=summary, rows=rows), f, indent=1)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
