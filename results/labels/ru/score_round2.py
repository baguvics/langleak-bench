"""Scores the second round of Russian labels by its rule (scoring-rule-ru-2.md), with the pilot of 2026-12-11.

  python -X utf8 results/labels/ru/score_round2.py KEY2 LABELS2            # from the repository root

Reads the pilot's key and labels from this folder, the round-2 key and labels given, and docs/leaderboard.json for
which rows are on a board. Prints every figure the rule names; changes nothing.

The judged column is "plus foreign words" (the key's "flagged"). An answer counts as "a leak marked" when the reader
marked at least one span "leak" or ticked "whole answer in another language". Precision counts a leak anywhere in a
flagged answer (where the detector flagged or elsewhere), as in the pilot.
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from langleak_bench.summary import clopper_pearson  # noqa: E402

PILOT_KEY = os.path.join(HERE, "key-ru.json")
PILOT_LABELS = os.path.join(HERE, "labels-ru-20261211-fd50eb45.json")
UNFLAGGED_POOL_2 = 429   # unflagged answers of the round-2 pool (the 200 are a uniform draw from them)
PRECISION_LINE = 0.80    # a lower bound under this names the kinds behind the false flags
MISS_LINE = 0.05         # a lower bound over this names the kinds behind the misses


def load(key_path, labels_path):
    key = json.load(open(key_path, encoding="utf8"))
    got = json.load(open(labels_path, encoding="utf8"))
    if got.get("kit") != key["kit"]:
        raise SystemExit(f"labels are for kit {got.get('kit')}, key is {key['kit']}")
    return key, got["labels"]


def leak_marked(lab):
    return bool(lab.get("whole")) or any(m["label"] == "leak" for m in lab.get("marks", []))


def labelled(lab):
    return bool(lab) and lab.get("bother") is not None


def ci(k, n):
    lo, hi = clopper_pearson(k, n)
    return f"{k}/{n} = {100 * k / n:.1f}% ({100 * lo:.1f}-{100 * hi:.1f})" if n else f"{k}/0"


def rows(key, labels, on_board):
    out = []
    for it in key["items"]:
        lab = labels.get(it["item"])
        if not labelled(lab) or it.get("glue"):
            continue
        out.append(dict(it, leak=leak_marked(lab), on_board=on_board.get(it["row"], False)))
    return out


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    lb = json.load(open(os.path.join(ROOT, "docs", "leaderboard.json"), encoding="utf8"))
    on_board = {r["id"]: bool(r.get("on_boards")) for r in lb["rows"]}
    k1, l1 = load(PILOT_KEY, PILOT_LABELS)
    k2, l2 = load(sys.argv[1], sys.argv[2])
    pilot = rows(k1, l1, on_board)
    r2_all = rows(k2, l2, on_board)
    repeats = [x for x in r2_all if x.get("repeat_of")]
    r2 = [x for x in r2_all if not x.get("repeat_of")]
    print(f"round 2: kit {k2['kit']}, {len(r2)} answers labelled (+{len(repeats)} repeats); pilot: {len(pilot)}")

    # 1. precision of the flags, round 2, all rows and on-board rows, Qwen4 against the rest
    print("\n1. precision of the flags (round 2; a leak marked anywhere in a flagged answer)")
    for name, sel in (("all rows", lambda x: True), ("on-board rows", lambda x: x["on_board"]),
                      ("Qwen4-35B-A3B", lambda x: x["model"] == "Qwen4-35B-A3B"),
                      ("other models", lambda x: x["model"] != "Qwen4-35B-A3B")):
        f = [x for x in r2 if x["flagged"] and sel(x)]
        print(f"   {name:15s} {ci(sum(x['leak'] for x in f), len(f))}")

    # 2. misses, round 2
    print("\n2. misses (round 2; unflagged answers with a leak marked)")
    u_all = [x for x in r2 if not x["flagged"]]
    u_on = [x for x in u_all if x["on_board"]]
    m_all, m_on = sum(x["leak"] for x in u_all), sum(x["leak"] for x in u_on)
    print(f"   all rows        {ci(m_all, len(u_all))}")
    print(f"   on-board rows   {ci(m_on, len(u_on))}")
    by_model = collections.defaultdict(lambda: [0, 0])
    for x in u_all:
        by_model[x["model"]][0] += x["leak"]
        by_model[x["model"]][1] += 1
    print("   by model (descriptive):", {m: f"{a}/{b}" for m, (a, b) in sorted(by_model.items())})
    thread_only = [x for x in u_all if x.get("thread")]
    print(f"   unflagged but flagged by the thread rule: {len(thread_only)} (leak marked in {sum(x['leak'] for x in thread_only)})")

    # 3. recall over the whole pool of both rounds, two strata
    print("\n3. combined (descriptive): both rounds, two strata of the pool")
    flagged_all = [x for x in pilot + r2 if x["flagged"]]
    tp = sum(x["leak"] for x in flagged_all)
    pilot_u = [x for x in pilot if not x["flagged"]]
    pm = sum(x["leak"] for x in pilot_u)
    n2 = len(u_all)
    lo, hi = clopper_pearson(m_all, n2)
    est = lambda rate: pm + UNFLAGGED_POOL_2 * rate  # noqa: E731
    mid, lo_m, hi_m = est(m_all / n2 if n2 else 0), est(lo), est(hi)
    print(f"   true positives (all {len(flagged_all)} flagged answers of both rounds): {tp}")
    print(f"   misses: {pm} of the pilot's {len(pilot_u)} + {UNFLAGGED_POOL_2} x {m_all}/{n2} = {mid:.1f} "
          f"(range {lo_m:.1f}-{hi_m:.1f})")
    rec = lambda m: tp / (tp + m) if tp + m else 0  # noqa: E731
    print(f"   recall of the detector on these answers: {100 * rec(mid):.1f}% (range {100 * rec(hi_m):.1f}-{100 * rec(lo_m):.1f})")

    # 4. repeats
    print("\n4. read again (outside 1-3; a repeat never replaces a pilot label)")
    pil = {f"{k1['kit']}/{x['item']}": x["leak"] for x in pilot}
    same = [x for x in repeats if pil.get(x["repeat_of"]) == x["leak"]]
    known = [x for x in repeats if x["repeat_of"] in pil]
    print(f"   same leak / no-leak decision: {len(same)} of {len(known)}")
    for x in repeats:
        if pil.get(x["repeat_of"]) != x["leak"]:
            print(f"     differs: {x['item']} (was {x['repeat_of']}): pilot {pil.get(x['repeat_of'])}, now {x['leak']}")

    # 5. both rounds together, next to each round
    print("\n5. pilot + round 2 (reported next to each round, never instead)")
    pf = [x for x in pilot if x["flagged"]]
    f2 = [x for x in r2 if x["flagged"]]
    print(f"   precision: pilot {ci(sum(x['leak'] for x in pf), len(pf))}; round 2 {ci(sum(x['leak'] for x in f2), len(f2))}; "
          f"both {ci(tp, len(flagged_all))}")
    print(f"   misses: pilot {ci(pm, len(pilot_u))} (Qwen4 only); round 2 {ci(m_all, n2)}; both strata: "
          f"{mid:.1f} of {len(pilot_u) + UNFLAGGED_POOL_2} unflagged answers of the pool ({100 * mid / (len(pilot_u) + UNFLAGGED_POOL_2):.1f}%)")

    # decision lines (round 2, all rows)
    print("\ndecision lines (round 2, all rows, as fixed in the rule)")
    f = [x for x in r2 if x["flagged"]]
    plo, _ = clopper_pearson(sum(x["leak"] for x in f), len(f))
    mlo, _ = clopper_pearson(m_all, n2)
    print(f"   precision lower bound {100 * plo:.1f}% {'<' if plo < PRECISION_LINE else '>='} 80%: "
          + ("name the kinds behind the false flags for the next detector version" if plo < PRECISION_LINE else "state the figure"))
    print(f"   miss lower bound {100 * mlo:.1f}% {'>' if mlo > MISS_LINE else '<='} 5%: "
          + ("name the kinds behind the misses for the next detector version" if mlo > MISS_LINE else "state the figure"))


if __name__ == "__main__":
    main()
