"""Rates of "leak or broken" with 95% intervals, per variant and language.

  python -X utf8 eval/intervals.py out/main/stock.jsonl out/orpo_b/lora_orpo.jsonl
  python -X utf8 eval/intervals.py out/main/stock.jsonl out/v31/*.jsonl --out out/intervals.md

One line per input file (a file holds one variant). The number is the headline of eval/tables.py, from the same
function (detect.verdict): answers with a leak by the thread rule, or empty, or looping. Per language it gets a
Wilson interval, which treats the answers as independent. They are not quite: answers to the same prompt share a
topic. The total therefore also gets the interval of eval/tables.py from resampling whole prompts
(detect.prompt_interval: 2,000 bootstrap samples, fixed seed), which is wider when the leaks sit in a few prompts.
With six prompts per language that resampling is too coarse to be useful per language, so languages only get the
Wilson interval.
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import detect  # noqa: E402


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", help="also write the table to this Markdown file")
    a = ap.parse_args()
    lines = []
    for path in a.files:
        rows = [r for r in detect.load([path]) if r.get("kind") != "control" and "text" in r and r.get("lang") in detect.LANGS]
        if not rows:
            continue
        langs, per_lang, bad = [], {}, {}
        for r in rows:
            v = detect.verdict(r)
            if r["lang"] not in per_lang:
                langs.append(r["lang"])
            per_lang.setdefault(r["lang"], []).append(int(v["bad"]))
            bad[(r["lang"], r["id"], r.get("seed"))] = v["bad"]
        if not lines:
            lines.append("| variant | " + " | ".join(langs) + " | all | all, 95% by prompt |")
            lines.append("|---|" + "---|" * (len(langs) + 2))
            first = langs
        cells = []
        for lang in first:
            v = per_lang.get(lang, [])
            lo, hi = wilson(sum(v), len(v))
            cells.append(f"{sum(v)}/{len(v)} ({lo * 100:.0f}–{hi * 100:.0f}%)" if v else "")
        k, n = sum(map(sum, per_lang.values())), sum(map(len, per_lang.values()))
        lo, hi = wilson(k, n)
        blo, bhi = detect.prompt_interval(bad)
        lines.append(f"| {rows[0]['variant']} | " + " | ".join(cells) + f" | {k}/{n} = {k / n * 100:.1f}% ({lo * 100:.1f}–{hi * 100:.1f}%) "
                     f"| {blo * 100:.1f}–{bhi * 100:.1f}% |")
    text = "\n".join(lines)
    print(text)
    if a.out:
        with open(a.out, "w", encoding="utf8") as f:
            f.write("Answers with a leak or broken (empty, looping), Wilson 95% interval in brackets.\n\n" + text + "\n")


if __name__ == "__main__":
    main()
