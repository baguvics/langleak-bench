#!/usr/bin/env python3
"""The same answers counted by topic and by language instead of by prompt.

The prompts of the main set are six topics, each written in fifteen languages. Prompts on one topic are not
independent of each other, and neither are prompts in one language, so the by-prompt intervals of eval/tables.py
are on the narrow side. This script prints, for every row of one table of eval/tables.json:

  - the answers with a leak per topic;
  - the range of the rate when one topic at a time is left out;
  - a 95% percentile interval from resampling whole languages (2,000 samples, fixed seed);
  - in how many topics and languages the row has fewer / more leaking answers than the first row.

Six topics are too few for an interval of their own, and a sign test on six units cannot give p below 0.031.

  python -X utf8 eval/by_topic.py            # the six-seed table
  python -X utf8 eval/by_topic.py main       # another table of the spec
"""
import argparse
import collections
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tables  # noqa: E402

TOPICS = ["s1", "s2", "s3", "l1", "l2", "l3"]


def groups(s, key):
    g = collections.defaultdict(list)
    for k, v in s["bad"].items():
        g[key(k)].append(int(v))
    return g


def topic(k):
    return k[1].rsplit("_", 1)[-1]


def lang(k):
    return k[0]


def rate(g, keys):
    return sum(sum(g[k]) for k in keys) / max(1, sum(len(g[k]) for k in keys))


def signs(base, s, key):
    d = collections.defaultdict(int)
    for k in base["bad"]:
        if k in s["bad"]:
            d[key(k)] += int(s["bad"][k]) - int(base["bad"][k])
    return sum(v < 0 for v in d.values()), sum(v > 0 for v in d.values())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("set", nargs="?", default="six")
    ap.add_argument("--spec", default=os.path.join(HERE, "tables.json"))
    ap.add_argument("--all", action="store_true", help="also the rows the spec holds back for a later release")
    a = ap.parse_args()
    with open(a.spec, encoding="utf8") as f:
        whole = json.load(f)
    root = os.path.join(tables.ROOT, whole.get("root", "results"))
    hold = () if a.all else tuple(whole.get("hold_back") or ())
    rows = [r for r in whole["sets"][a.set]["rows"] if not any(h in r[1] for h in hold)]
    rows = [r for r in rows if os.path.exists(os.path.join(root, r[1]))]   # a row without a result file is left out
    off = whole["sets"][a.set].get("rules_off")   # as in eval/tables.py: a set of an older version keeps its rules
    if off:
        detect, code_check = tables.detect, tables.code_check
        detect.OFF = set(detect.OFF) | (set(detect.RULES) if off == "all" else set(off))
        code_check.NEW = code_check.NEW and "code_block" not in detect.OFF
    print("| variant | answers with a leak | " + " | ".join(TOPICS) +
          " | one topic left out | 95% by language | topics fewer / more | languages fewer / more |")
    print("|---|---:|" + "---:|" * len(TOPICS) + "---:|---:|---:|---:|")
    base = None
    for name, path in rows:
        s = tables.score(os.path.join(root, path))
        t, lg = groups(s, topic), groups(s, lang)
        unknown = sorted(set(t) - set(TOPICS))
        if unknown:
            sys.exit(f"{path}: prompt ids that end in none of the six topics: {unknown}")
        loo = sorted(rate(t, [k for k in t if k != out]) for out in t)
        rng, keys = random.Random(1), sorted(lg)
        vals = sorted(rate(lg, [rng.choice(keys) for _ in keys]) for _ in range(2000))
        cmp_t = cmp_l = ""
        if base is None:
            base = s
        else:
            cmp_t, cmp_l = ("%d / %d" % signs(base, s, topic)), ("%d / %d" % signs(base, s, lang))
        print(f"| {name} | {s['leak']} of {s['n']} | " + " | ".join(str(sum(t[k])) for k in TOPICS) +
              f" | {100 * loo[0]:.1f}–{100 * loo[-1]:.1f}% | {100 * vals[50]:.1f}–{100 * vals[1949]:.1f}% |"
              f" {cmp_t} | {cmp_l} |")
    n = len(next(iter(groups(base, topic).values())))
    print(f"\nEach topic cell is out of {n} answers.")
    if off:
        print("Scored with the rules of version 0.1.0." if off == "all"
              else "Scored without the rules " + ", ".join(sorted(off)) + ".")


if __name__ == "__main__":
    main()
