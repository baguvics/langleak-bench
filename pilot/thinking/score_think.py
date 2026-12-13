"""Thinking pilot scoring (see thinking-pilot-rule.md). Written after the run; it applies the rule, it does not change it.

  python -X utf8 score_think.py build          left-out rows, detector on both modes, blind list + key (key before reading)
  python -X utf8 score_think.py score MARKS    MARKS: {"T001": "leak"|"no"|"unsure", ...}; writes result-thinking.scored.md (the table part of result-thinking.md)

The same detector, verdict()["words"], and the same flagged-word list as score_pilot.py.
"""
import collections
import json
import math
import pathlib
import random
import re
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "kind"))
from score_pilot import D, flagged_words  # noqa: E402  (same detector import as the kind pilot)

MODELS = ["gemma4-26b-a4b", "qwen3.6-35b-a3b", "qwen3.8-27b", "qwen4-35b-a3b"]
STRONG = ["qwen3.6-35b-a3b", "qwen3.8-27b", "gemma4-26b-a4b"]
SEED = 20261212
BUDGET = 8192
TAGS = re.compile(r"</?think>|<\|channel\|?>|<channel\|>|<\|message\|>|<\|?start_of_thought|<\|?end_of_thought", re.I)


def load(folder, m):
    out = {}
    for line in (pathlib.Path(folder) / f"{m}.jsonl").read_text(encoding="utf8").splitlines():
        r = json.loads(line)
        if "text" in r:
            out[(r["id"], r["seed"])] = r
    return out


def left_out(r):
    """Reason an on-row is left out, or None (the rule's order: budget hit first, whatever content holds)."""
    t, rs = (r.get("text") or ""), (r.get("reasoning") or "")
    if r.get("budget_hit"):
        return "budget hit"
    if not t.strip():
        return "no answer"
    if TAGS.search(t) or (rs.strip() and t.lstrip().startswith(rs.strip()[:200])):
        return "parse failure"
    if not rs.strip():
        return "no reasoning"
    return None


def det_row(m, mode, r):
    v = D.verdict(r)
    return dict(model=m, mode=mode, id=r["id"], seed=r["seed"], lang=r["lang"], task_kind=r["task_kind"],
                topic=r["topic"], prompt=r["prompt"], flag=bool(v["words"]), cut=bool(v["cut"]),
                flagged=flagged_words(v, r["lang"]), text=r["text"])


def build():
    det, out, drop = [], collections.defaultdict(collections.Counter), {}
    for m in MODELS:
        off, on = load(HERE.parent / "kind" / "runs", m), load(HERE / "runs", m)
        assert len(off) == len(on) == 168, (m, len(off), len(on))
        for k, r in on.items():
            why = left_out(r)
            if why:
                out[m][why] += 1
                continue
            det.append(det_row(m, "off", off[k]))
            det.append(det_row(m, "on", r))
        n = 168
        drop[m] = out[m]["parse failure"] > 0.05 * n or (out[m]["budget hit"] + out[m]["no answer"]) > 0.10 * n
    (HERE / "detector-think.json").write_text(json.dumps(dict(det=det, left_out={m: dict(out[m]) for m in MODELS},
                                                              dropped=drop), ensure_ascii=False, indent=0), encoding="utf8")
    rnd = random.Random(SEED)
    flagged = [d for d in det if d["flag"]]
    unflagged_de = []
    for m in MODELS:
        pool = [d for d in det if d["model"] == m and d["mode"] == "on" and d["lang"] == "de" and not d["flag"]]
        unflagged_de += rnd.sample(pool, min(4, len(pool)))
    items = flagged + unflagged_de
    rnd.shuffle(items)
    key, page = {}, []
    for n, d in enumerate(items, 1):
        rid = f"T{n:03d}"
        key[rid] = {k: d[k] for k in ("model", "mode", "id", "seed", "lang", "task_kind", "topic", "flag")}
        page.append(dict(rid=rid, lang=d["lang"], request=d["prompt"], flagged=d["flagged"], text=d["text"]))
    (HERE / "reading-key-think.json").write_text(json.dumps(key, ensure_ascii=False, indent=0), encoding="utf8")
    (HERE / "reading-list-think.json").write_text(json.dumps(page, ensure_ascii=False, indent=0), encoding="utf8")
    c = collections.Counter(d["mode"] for d in flagged)
    print("left out:", {m: dict(out[m]) for m in MODELS})
    print("dropped:", drop)
    print(f"kept answers {len(det)}, flagged {len(flagged)} (off {c['off']}, on {c['on']}), "
          f"unflagged de {len(unflagged_de)}, list {len(page)}")


def binom_two_sided(a, b):
    n, k = a + b, min(a, b)
    if n == 0:
        return 1.0
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def score(marks_path):
    marks = json.loads(pathlib.Path(marks_path).read_text(encoding="utf8"))
    key = json.loads((HERE / "reading-key-think.json").read_text(encoding="utf8"))
    D_ = json.loads((HERE / "detector-think.json").read_text(encoding="utf8"))
    det, lo, drop = D_["det"], D_["left_out"], D_["dropped"]
    missing = [r for r, k in key.items() if k["flag"] and r not in marks]
    assert not missing, f"unmarked flagged items: {missing[:5]} ({len(missing)})"
    leak = {(k["model"], k["mode"], k["id"], k["seed"]) for r, k in key.items() if k["flag"] and marks[r] == "leak"}
    pairs = collections.defaultdict(dict)     # (model,id,seed) -> {mode: leak?}
    for d in det:
        pairs[(d["model"], d["id"], d["seed"])][d["mode"]] = (d["model"], d["mode"], d["id"], d["seed"]) in leak

    used = [m for m in STRONG if not drop[m]]
    two = len(used) == 2
    per = {}
    for m in MODELS:
        ps = [(k, v) for k, v in pairs.items() if k[0] == m]
        per[m] = dict(n=len(ps), off=sum(v["off"] for _, v in ps), on=sum(v["on"] for _, v in ps),
                      a=sum(v["on"] and not v["off"] for _, v in ps), b=sum(v["off"] and not v["on"] for _, v in ps),
                      reqs={k[1] for k, v in ps if v["on"] and not v["off"]})
    L = ["# Thinking pilot result", ""]
    if len(used) < 2:
        L += ["**Not decided:** two strong models dropped out.", ""]
    else:
        off = sum(per[m]["off"] for m in used)
        on = sum(per[m]["on"] for m in used)
        a = sum(per[m]["a"] for m in used)
        b = sum(per[m]["b"] for m in used)
        p = binom_two_sided(a, b)
        reqs = set().union(*(per[m]["reqs"] for m in used))
        exc = [m for m in used if per[m]["on"] - per[m]["off"] > 0]
        ca, cb, cc = on >= 2 * off and on > 0, on - off >= 10, p < 0.05
        cd = len(exc) == 2 if two else len(exc) >= 2
        ce = len(reqs) >= 8
        yes = ca and cb and cc and cd and ce
        first = "Decided over two models (" + ", ".join(used) + "). " if two else ""
        if yes:
            L.append(f"{first}**Yes:** thinking on raised confirmed leaks in the strong set's answers: "
                     f"off {off}, on {on}, discordant {a} against {b}, p = {p:.3g}.")
        else:
            L.append(f"{first}**No:** no rise of twice or more was found: off {off}, on {on}, discordant {a} against {b}, p = {p:.3g}.")
        L += ["", "| clause | needed | got | holds |", "|---|---|---|---|",
              f"| (a) on ≥ 2 × off | ≥ {2 * off} | {on} | {'yes' if ca else 'no'} |",
              f"| (b) on − off ≥ 10 | ≥ 10 | {on - off} | {'yes' if cb else 'no'} |",
              f"| (c) exact binomial on discordant pairs | p < 0.05 | {p:.3g} ({a} on-only, {b} off-only) | {'yes' if cc else 'no'} |",
              f"| (d) excess > 0 in {'both' if two else '≥ 2 of 3'} models | {'2 of 2' if two else '2 of 3'} | {len(exc)} ({', '.join(exc) or '-'}) | {'yes' if cd else 'no'} |",
              f"| (e) on-only leaks from ≥ 8 requests | ≥ 8 | {len(reqs)} | {'yes' if ce else 'no'} |", ""]
    L += ["## Rows left out (thinking-on rows; each pair removed from both modes)", "",
          "| model | budget hit | no answer | parse failure | no reasoning | pairs kept | dropped |", "|---|---|---|---|---|---|---|"]
    for m in MODELS:
        c = lo[m]
        L.append(f"| {m} | {c.get('budget hit', 0)} | {c.get('no answer', 0)} | {c.get('parse failure', 0)} | "
                 f"{c.get('no reasoning', 0)} | {per[m]['n']} | {'yes' if drop[m] else 'no'} |")
    L += ["", "## Per model, off vs on (secondary, not tested)", "",
          "| model | pairs | off | on | on-only | off-only | detector flags off | detector flags on |", "|---|---|---|---|---|---|---|---|"]
    fc = collections.Counter((d["model"], d["mode"]) for d in det if d["flag"])
    for m in MODELS:
        x = per[m]
        L.append(f"| {m} | {x['n']} | {x['off']} | {x['on']} | {x['a']} | {x['b']} | {fc[(m, 'off')]} | {fc[(m, 'on')]} |")
    L += ["", "## Per kind, confirmed leaks, strong models used in the decision (secondary, not tested)", "",
          "| kind | off | on |", "|---|---|---|"]
    for kd in [f"K{i:02d}" for i in range(1, 15)]:
        o = sum(1 for k in leak if k[0] in used and k[1] == "off" and k[2].startswith(kd))
        n_ = sum(1 for k in leak if k[0] in used and k[1] == "on" and k[2].startswith(kd))
        L.append(f"| {kd} | {o} | {n_} |")
    unf = [(r, k) for r, k in key.items() if not k["flag"]]
    L += ["", f"Unflagged German thinking-on answers read: {sum(r in marks for r, _ in unf)} of {len(unf)}; "
          f"leaks found among them: {sum(marks.get(r) == 'leak' for r, _ in unf)} (outside the decision)."]
    (HERE / "result-thinking.scored.md").write_text("\n".join(L) + "\n", encoding="utf8")
    print("\n".join(L))


if __name__ == "__main__":
    build() if sys.argv[1] == "build" else score(sys.argv[2])
