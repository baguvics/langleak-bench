"""How far a fix moves the model's next-token distribution on text the unchanged model wrote itself.

  python -X utf8 eval/kl_agree.py collect --answers out/main/stock.jsonl --variants stock,lora_orpo --out out/kl --gpu-free
  python -X utf8 eval/kl_agree.py report out/kl

collect: takes answers of the unchanged model that the detector calls clean (two per language, plus English and
code controls), and for every variant replays each answer token by token through llama-server: the request is
the chat prompt plus the first i tokens of the answer, one token is generated, and the server's top
probabilities for that position are stored. They are read before any sampler, so sampling settings play no part.

report: compares every variant with the file named stock.jsonl, position by position:
  top-1 agreement   the most likely token is the same
  KL(stock || variant), in nats, over the top tokens of the unchanged model plus one bucket for all the rest.
                    Only tokens that both lists have are compared one by one; merging the others into a bucket
                    can only lower a KL divergence, so this is a lower bound.
A second pass of the unchanged model (variant "stock#2") gives the noise floor of the method.
"""
import argparse
import collections
import contextlib
import json
import math
import random
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import lfcore  # noqa: E402
import lfserver  # noqa: E402
import detect  # noqa: E402


def pick(rows, per_lang, controls):
    """Clean answers of the unchanged model: per language the first short and the first long ones, then controls."""
    rows = sorted(rows, key=lambda r: (r["lang"], r["id"], r["seed"]))
    out, seen = [], collections.Counter()
    for r in rows:
        if r.get("error") or r.get("tool_calls") or not (r.get("text") or "").strip():
            continue
        if detect.broken_reason(r["text"]):
            continue
        if r["kind"] == "control":
            if not detect.check_control(r)[0]:
                continue
            group = "code" if (r.get("check") or {}).get("code_fence") else ("en" if r["id"].startswith("c_en") else "")
            if not group or seen[("control", r["id"])] or seen[("group", group)] >= controls:
                continue
            seen[("control", r["id"])] += 1
            seen[("group", group)] += 1
        else:
            if any(detect.summarise(r["lang"], detect.analyse(r["lang"], r["text"], r["prompt"]))):
                continue
            key = (r["lang"], r["kind"])
            if seen[key] >= per_lang:
                continue
            seen[key] += 1
            group = "answer"
        out.append(dict(lang=r["lang"], id=r["id"], seed=r["seed"], kind=r["kind"], group=group, prompt=r["prompt"], text=r["text"]))
    return out


def collect(a):
    cfg = lfcore.load_local(a.local)
    with open(os.path.join(HERE, "variants.json"), encoding="utf8") as f:
        V = json.load(f)["variants"]
    with open(a.answers, encoding="utf8") as f:
        items = pick([json.loads(x) for x in f if x.strip()], a.per_lang, a.controls)
    print(f"{len(items)} answers:", dict(collections.Counter(i["group"] for i in items)))
    if not a.gpu_free and not a.attach:
        sys.exit("nothing started: pass --gpu-free when the GPU is free for this run")
    os.makedirs(a.out, exist_ok=True)
    for spec in a.variants.split(","):
        name = spec.split("#")[0]
        v = V[name]
        tag = spec.replace("#", "_").replace("+", "_")
        path = os.path.join(a.out, tag + ".jsonl")
        done = set()
        if os.path.exists(path):
            with open(path, encoding="utf8") as f:
                done = {(r["id"], r["seed"]) for r in map(json.loads, f)}
        todo = [i for i in items if (i["id"], i["seed"]) not in done]
        print(f"== {spec}: {len(todo)} answers to replay")
        if not todo:
            continue
        subst = lambda s: next((s.replace("{" + k + "}", val) for k, val in cfg.items() if isinstance(val, str) and "{" + k + "}" in s), s)
        args = []
        for x in v.get("args", []):
            while "{" in x and subst(x) != x:
                x = subst(x)
            args.append(x)
        with (contextlib.nullcontext(a.attach) if a.attach else
              lfserver.Server(cfg, v.get("server", "clean"), extra_args=args, log_path=os.path.join(a.out, tag + ".server.log"))) as base:
            with open(path, "a", encoding="utf8") as f:
                for n, it in enumerate(todo, 1):
                    try:
                        head, body, pos = replay(base, it, a.max_pos, a.top)
                    except (OSError, KeyError, ValueError) as e:   # one answer must not end the run; a re-run picks it up
                        print(f"   {it['id']}: {type(e).__name__} {e}")
                        continue
                    f.write(json.dumps(dict(variant=spec, lang=it["lang"], id=it["id"], seed=it["seed"], group=it["group"],
                                            n_prompt=len(head), tokens=body[:len(pos)], top=pos)) + "\n")
                    f.flush()
                    print(f"   {n}/{len(todo)} {it['id']} {len(pos)} positions", end="\r")
            print()


def replay(base, it, max_pos, top):
    """Prompt tokens, answer tokens and, per answer position, the server's top next-token log-probabilities."""
    prompt = lfserver.post(base + "/apply-template", dict(
        messages=[{"role": "user", "content": it["prompt"]}], chat_template_kwargs={"enable_thinking": False}))["prompt"]
    head = lfserver.post(base + "/tokenize", dict(content=prompt, add_special=False, parse_special=True))["tokens"]
    body = lfserver.post(base + "/tokenize", dict(content=it["text"], add_special=False, parse_special=False))["tokens"]
    pos = []
    for i in range(min(len(body), max_pos)):
        # the server holds back a token that ends inside a multi-byte character, and its probabilities with it:
        # let it generate a few tokens more until the first one is reported
        for n_predict in (1, 2, 4, 8):
            r = lfserver.post(base + "/completion", dict(prompt=head + body[:i], n_predict=n_predict, n_probs=top,
                                                         cache_prompt=True, temperature=0.0, seed=1))
            probs = r.get("completion_probabilities")
            if probs:
                break
        pos.append([[t["id"], round(t["logprob"], 5)] for t in probs[0]["top_logprobs"]] if probs else None)
    return head, body, pos


def kl_lower(p_top, q_top):
    """A lower bound of KL(P || Q) in nats: the tokens that both lists have are compared one by one, everything else
    of either distribution goes into one bucket. Merging outcomes can only lower a KL divergence, so the true value
    over the whole vocabulary is at least this."""
    q = {t: math.exp(lp) for t, lp in q_top}
    kl = p_sum = q_sum = 0.0
    for t, lp in p_top:
        if t not in q:
            continue
        p = math.exp(lp)
        if p > 0:
            kl += p * (lp - math.log(max(q[t], 1e-12)))
        p_sum += p
        q_sum += q[t]
    p_rest, q_rest = max(1.0 - p_sum, 0.0), max(1.0 - q_sum, 1e-12)
    if p_rest > 1e-9:
        kl += p_rest * math.log(p_rest / q_rest)
    return max(kl, 0.0)


def boot_by_answer(per_answer, samples=2000, seed=1):
    """95% percentile interval of the share of positions with the same top token, resampling whole answers."""
    rng = random.Random(seed)
    keys = sorted(per_answer)
    vals = []
    for _ in range(samples):
        drawn = [per_answer[rng.choice(keys)] for _ in keys]
        vals.append(sum(s for s, _ in drawn) / max(1, sum(n for _, n in drawn)))
    vals.sort()
    return vals[int(0.025 * samples)], vals[int(0.975 * samples) - 1]


def report(a):
    files = {os.path.splitext(f)[0]: os.path.join(a.dir, f) for f in sorted(os.listdir(a.dir)) if f.endswith(".jsonl")}
    if "stock" not in files:
        sys.exit("no stock.jsonl in " + a.dir)
    load = lambda p: {(r["id"], r["seed"]): r for r in map(json.loads, open(p, encoding="utf8"))}
    base = load(files.pop("stock"))
    n_pos = sum(bool(t) for r in base.values() for t in r["top"])
    lines = [f"Replayed answers of the unchanged model: {len(base)}, {n_pos} token positions "
             f"({', '.join(f'{k} {v}' for k, v in sorted(collections.Counter(r['group'] for r in base.values()).items()))}).", "",
             "| Variant | Text | Positions | Top-1 agreement | KL mean | KL median | KL 95th pct | Positions with KL > 0.1 |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    notes = []
    for tag, path in files.items():
        rows = load(path)
        by = collections.defaultdict(list)
        per_answer, sure, unsure = {}, [0, 0], [0, 0]
        for key, b in base.items():
            r = rows.get(key)
            if not r:
                continue
            if r["tokens"] != b["tokens"]:
                sys.exit(f"{tag}: token sequence of {key} differs from stock's")
            for p_top, q_top in zip(b["top"], r["top"]):
                if not p_top or not q_top:
                    continue   # no probabilities reported for this position
                rec = (p_top[0][0] == q_top[0][0], kl_lower(p_top, q_top))
                by[b["group"]].append(rec)
                by["all"].append(rec)
                s, n = per_answer.get(key, (0, 0))
                per_answer[key] = (s + rec[0], n + 1)
                p1 = math.exp(p_top[0][1])
                for box, hit in ((sure, p1 >= 0.9), (unsure, p1 < 0.5)):
                    if hit:
                        box[0] += not rec[0]
                        box[1] += 1
        lo, hi = boot_by_answer(per_answer)
        notes.append(f"- {tag}: top-1 agreement {100 * sum(s for s, _ in by['all']) / len(by['all']):.1f}% "
                     f"(95% interval by answer {100 * lo:.1f} to {100 * hi:.1f}); the top token changes at {sure[0]} of "
                     f"{sure[1]} positions where the unchanged model gives its top token p >= 0.9 "
                     f"({100 * sure[0] / max(1, sure[1]):.1f}%) and at {unsure[0]} of {unsure[1]} where p < 0.5")
        for group in ("all", "answer", "en", "code"):
            recs = by.get(group)
            if not recs:
                continue
            kls = sorted(k for _, k in recs)
            lines.append(f"| {tag if group == 'all' else ''} | {group} | {len(recs)} | {100 * sum(s for s, _ in recs) / len(recs):.1f}% | "
                         f"{statistics.fmean(kls):.4f} | {kls[len(kls) // 2]:.4f} | {kls[int(len(kls) * 0.95)]:.4f} | "
                         f"{100 * sum(k > 0.1 for k in kls) / len(kls):.1f}% |")
    text = "\n".join(lines + [""] + notes) + "\n"
    print(text)
    if a.out:
        with open(a.out, "w", encoding="utf8") as f:
            f.write(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--answers", required=True, help="result file of the unchanged model (eval/run_eval.py)")
    c.add_argument("--variants", default="stock")
    c.add_argument("--out", default="out/kl")
    c.add_argument("--per-lang", type=int, default=1, help="short and long answers per language")
    c.add_argument("--controls", type=int, default=4, help="code controls and English controls, each")
    c.add_argument("--max-pos", type=int, default=120, help="token positions per answer")
    c.add_argument("--top", type=int, default=20)
    c.add_argument("--local")
    c.add_argument("--attach", help="base URL of a server that is already running (no launch; one variant)")
    c.add_argument("--gpu-free", action="store_true")
    r = sub.add_parser("report")
    r.add_argument("dir")
    r.add_argument("--out")
    a = ap.parse_args()
    (collect if a.cmd == "collect" else report)(a)


if __name__ == "__main__":
    main()
