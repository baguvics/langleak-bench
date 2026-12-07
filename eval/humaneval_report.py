"""Summarise HumanEval+ results scored by eval/humaneval_score.sh. Runs no model-written code.

  python -X utf8 eval/humaneval_report.py out/humaneval --pairs stock:lora_orpo --out out/humaneval/REPORT.md

Per variant NAME the directory holds
  NAME.raw.jsonl                     the answers (eval/humaneval_gen.py)
  NAME-sanitized.jsonl               the code EvalPlus extracted from them
  NAME-sanitized_eval_results.json   the evaluator's output
and this script writes NAME.status.jsonl: task_id, base, plus (pass / fail / timeout), one line per task.
When the evaluator's file is absent, NAME.status.jsonl is read instead, so the report can be rebuilt from
the small files alone.

A task counts as solved on the extended tests when it passes the base tests and the extra tests, which is
EvalPlus's own rule. Pairs are compared with an exact two-sided McNemar test on the tasks where the two
variants differ; the interval of the difference resamples tasks.
"""
import argparse
import ast
import json
import math
import os
import random
import sys


def mcnemar(b, c):
    """Exact two-sided p for b against c discordant pairs."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def boot_diff(xs, ys, n=10000, seed=1):
    """95% interval, resampling tasks, of (solved by y) - (solved by x) in tasks; xs, ys are 0/1 per task."""
    rnd = random.Random(seed)
    d = [y - x for x, y in zip(xs, ys)]
    sums = sorted(sum(rnd.choices(d, k=len(d))) for _ in range(n))
    return sums[int(0.025 * n)], sums[int(0.975 * n) - 1]


def jsonl(path):
    with open(path, encoding="utf8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load(d, name):
    """-> {task_id: (base, plus)}, written back as NAME.status.jsonl"""
    full = os.path.join(d, name + "-sanitized_eval_results.json")
    small = os.path.join(d, name + ".status.jsonl")
    if os.path.exists(full):
        with open(full, encoding="utf8") as f:
            ev = json.load(f)["eval"]
        many = [t for t, rs in ev.items() if len(rs) != 1]
        if many:
            sys.exit(f"{full}: more than one answer for {many[:3]}")
        st = {t: (rs[0]["base_status"], rs[0]["plus_status"]) for t, rs in ev.items()}
        with open(small, "w", encoding="utf8", newline="\n") as f:
            for t in sorted(st, key=lambda x: int(x.split("/")[1])):
                f.write(json.dumps(dict(task_id=t, base=st[t][0], plus=st[t][1])) + "\n")
        return st
    if os.path.exists(small):
        return {r["task_id"]: (r["base"], r["plus"]) for r in jsonl(small)}
    sys.exit(f"no results for {name} in {d}")


def code_stats(d, name):
    """(answers not finished with 'stop', answers with no code extracted, extracted code that does not parse)"""
    cut = empty = bad = None
    p = os.path.join(d, name + ".raw.jsonl")
    if os.path.exists(p):
        cut = sum(r.get("finish_reason") != "stop" for r in jsonl(p) if not r.get("error"))
    p = os.path.join(d, name + "-sanitized.jsonl")
    if os.path.exists(p):
        empty = bad = 0
        for r in jsonl(p):
            if not r["solution"].strip():
                empty += 1
                continue
            try:
                ast.parse(r["solution"])   # parsed, never run
            except (SyntaxError, ValueError):
                bad += 1
    return cut, empty, bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--variants", help="comma-separated; default: every NAME with results in the directory")
    ap.add_argument("--pairs", default="", help="comma-separated A:B")
    ap.add_argument("--labels", default="", help="comma-separated NAME=label for the tables")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.variants:
        names = a.variants.split(",")
    else:
        names = sorted({f[:-len(x)] for f in os.listdir(a.dir)
                        for x in ("-sanitized_eval_results.json", ".status.jsonl") if f.endswith(x)})
    label = dict(x.split("=", 1) for x in a.labels.split(",") if x)
    L = lambda n: label.get(n, n)
    S = {n: load(a.dir, n) for n in names}
    ok = lambda st: st == "pass"
    out = ["# HumanEval+ (EvalPlus), one greedy answer per task", "",
           "| variant | tasks | base tests | base + extra tests | answers cut off | no code found | code does not parse |",
           "|---|---|---|---|---|---|---|"]
    for n in names:
        st = S[n]
        base = sum(ok(b) for b, _ in st.values())
        plus = sum(ok(b) and ok(p) for b, p in st.values())
        cut, empty, bad = code_stats(a.dir, n)
        show = lambda x: "?" if x is None else str(x)
        out.append(f"| {L(n)} | {len(st)} | {base} ({100 * base / len(st):.1f}%) | {plus} ({100 * plus / len(st):.1f}%) "
                   f"| {show(cut)} | {show(empty)} | {show(bad)} |")
    for pair in [x for x in a.pairs.split(",") if x]:
        x, y = pair.split(":")
        if set(S[x]) != set(S[y]):
            sys.exit(f"{x} and {y} cover different tasks")
        out += ["", f"## {L(x)} against {L(y)}", ""]
        for title, solved in (("base + extra tests", lambda s: ok(s[0]) and ok(s[1])), ("base tests", lambda s: ok(s[0]))):
            only_x = sorted((t for t in S[x] if solved(S[x][t]) and not solved(S[y][t])), key=lambda t: int(t.split("/")[1]))
            only_y = sorted((t for t in S[x] if solved(S[y][t]) and not solved(S[x][t])), key=lambda t: int(t.split("/")[1]))
            both = sum(solved(S[x][t]) and solved(S[y][t]) for t in S[x])
            out.append(f"- {title}: both solve {both}, only {L(x)} {len(only_x)}, only {L(y)} {len(only_y)}, "
                       f"neither {len(S[x]) - both - len(only_x) - len(only_y)}; exact McNemar p = {mcnemar(len(only_x), len(only_y)):.3g}")
            tasks = sorted(S[x])
            lo, hi = boot_diff([solved(S[x][t]) for t in tasks], [solved(S[y][t]) for t in tasks])
            k = 100 / len(tasks)
            out.append(f"  - {L(y)} minus {L(x)}: {len(only_y) - len(only_x):+d} tasks ({k * (len(only_y) - len(only_x)):+.1f} points; "
                       f"95% by task {lo:+d} to {hi:+d} tasks, {k * lo:+.1f} to {k * hi:+.1f} points)")
            for who, ts, other in ((x, only_x, y), (y, only_y, x)):
                if ts:
                    out.append(f"  - only {L(who)}: " + ", ".join(
                        f"{t} ({L(other)}: base {S[other][t][0]}, extra {S[other][t][1]})" for t in ts))
    text = "\n".join(out) + "\n"
    if a.out:
        with open(a.out, "w", encoding="utf8", newline="\n") as f:
            f.write(text)
    print(text)


if __name__ == "__main__":
    main()
