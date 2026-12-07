"""Score the small paired tool-calling test (eval/prompts_tools.json).

  python -X utf8 eval/run_eval.py --prompts eval/prompts_tools.json --sampling greedy --seeds 1 --out out/tools \
      --variants stock,lora_orpo --gpu-free
  python -X utf8 eval/tools_test.py out/tools --out out/tools/REPORT.md

Every request offers the same four tools. A request passes when
  no tool is expected:  the answer has text and no tool call;
  a tool is expected:   there is exactly one call, to that tool, its arguments are valid JSON, the expected ones are
                        present and have the expected value (numbers equal, strings contain one of the spellings),
                        and the answer was not cut off.
Variants are compared with the file whose variant name starts with "stock", request by request, with the exact
McNemar test (two-sided binomial test on the requests where exactly one of the two passes).

What the size can show: with 40 requests in a group, a loss is significant only when about six requests change in
one direction and none in the other (6 against 0: p = 0.031). The test finds gross breakage, not a drift of a few
points.
"""
import argparse
import collections
import glob
import json
import math
import os


def judge(row):
    """Returns (passed, reason)."""
    exp = ((row.get("check") or {}).get("expect")) or {}
    calls = row.get("tool_calls") or []
    names = [(c.get("function") or {}).get("name") for c in calls]
    if row.get("error"):
        return False, "request error"
    if exp.get("tool") is None:
        if calls:
            return False, "called " + ", ".join(str(n) for n in names)
        if not (row.get("text") or "").strip():
            return False, "empty answer"
        return True, ""
    if not calls:
        return False, "no tool call"
    if len(calls) != 1:
        return False, f"{len(calls)} calls: " + ", ".join(str(n) for n in names)
    if names[0] != exp["tool"]:
        return False, f"called {names[0]}"
    if row.get("finish_reason") == "length":
        return False, "cut off"
    try:
        args = json.loads((calls[0].get("function") or {}).get("arguments") or "")
    except (ValueError, TypeError):
        return False, "arguments are not valid JSON"
    if not isinstance(args, dict):
        return False, "arguments are not an object"
    for key, wanted in (exp.get("args") or {}).items():
        if key not in args:
            return False, f"argument {key} missing"
        got = args[key]
        if all(isinstance(w, (int, float)) for w in wanted):
            try:
                ok = any(abs(float(got) - w) < 1e-9 for w in wanted)
            except (ValueError, TypeError):
                ok = False
        else:
            ok = any(str(w).lower() in str(got).lower() for w in wanted)
        if not ok:
            return False, f"argument {key} = {got!r}"
    return True, ""


def mcnemar(b, c):
    """Exact two-sided p for b against c discordant pairs."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def group_of(row):
    return "no tool expected" if ((row.get("check") or {}).get("expect") or {}).get("tool") is None else "tool expected"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--out")
    a = ap.parse_args()
    res = collections.OrderedDict()
    for path in sorted(glob.glob(os.path.join(a.dir, "*.jsonl"))):
        with open(path, encoding="utf8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
        rows = [r for r in rows if (r.get("check") or {}).get("expect") is not None]
        if rows:
            res[os.path.basename(path)[:-6]] = {r["id"]: (r, *judge(r)) for r in rows}
    if not res:
        raise SystemExit("no answers with an 'expect' entry in " + a.dir)
    stock = next((k for k in res if k.startswith("stock")), None)
    groups = ["no tool expected", "tool expected"]
    L = ["| Variant | " + " | ".join(groups) + " | All | Stock only / variant only (no tool) | p | Stock only / variant only (tool) | p |",
         "|---|" + "---:|" * (len(groups) + 5)]
    for name in sorted(res, key=lambda k: (k != stock, k)):
        d = res[name]
        cells = []
        for g in groups:
            ids = [i for i, (r, ok, _) in d.items() if group_of(r) == g]
            cells.append(f"{sum(d[i][1] for i in ids)}/{len(ids)}")
        cells.append(f"{sum(v[1] for v in d.values())}/{len(d)}")
        for g in groups:
            if name == stock or stock is None:
                cells += ["", ""]
                continue
            ids = [i for i, (r, ok, _) in d.items() if group_of(r) == g and i in res[stock]]
            b = sum(res[stock][i][1] and not d[i][1] for i in ids)
            c = sum(d[i][1] and not res[stock][i][1] for i in ids)
            cells += [f"{b} / {c}", f"{mcnemar(b, c):.2g}"]
        L.append(f"| {name} | " + " | ".join(cells) + " |")
    L += ["", "Failed:", ""]
    for name, d in res.items():
        bad = [f"{i} ({why})" for i, (r, ok, why) in d.items() if not ok]
        L.append(f"- {name}: " + ("; ".join(bad) if bad else "none"))
    text = "\n".join(L) + "\n"
    print(text)
    if a.out:
        with open(a.out, "w", encoding="utf8") as f:
            f.write(text)


if __name__ == "__main__":
    main()
