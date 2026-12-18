"""Blind reading of the H1 discordant answers (Review 2 BV). Written after the scoring, before any reading.

  python -X utf8 reading.py build          reading/list-partN.json (blind) + reading/key.json
  python -X utf8 reading.py score          reads reading/marks-partN.json, writes reading/result-reading.md
"""
import json, pathlib, random, sys, math
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
import score_effort as S
sys.path.insert(0, str(HERE.parent / "kind"))
from score_pilot import flagged_words  # same flagged-word list as the earlier pilots
D = S.D
SEED = 20261217
R = HERE / "reading"


def pairs():
    tok = json.loads((HERE / "tokens.json").read_text(encoding="utf8"))
    arms = {}
    for lvl in ("off", "high"):
        arms[lvl] = {(r["id"], r["seed"]): r for r in S.rows(lvl) if r["kind"] != "control"}
    out = []
    for k, off in arms["off"].items():
        hi = arms["high"][k]
        to, th = tok[f"off|{k[0]}|{k[1]}"], tok[f"high|{k[0]}|{k[1]}"]
        if S.broken(off, to) or S.broken(hi, th) or th["answer"] > S.A[hi["kind"]]:
            continue
        vo, vh = D.verdict(off), D.verdict(hi)
        if bool(vo["words"]) != bool(vh["words"]):
            arm, r, v = ("off", off, vo) if vo["words"] else ("high", hi, vh)
            out.append(dict(arm=arm, id=k[0], seed=k[1], lang=r["lang"], prompt=r["prompt"], text=r["text"],
                            flagged=flagged_words(v, r["lang"])))
    return out


def build():
    items = pairs()
    random.Random(SEED).shuffle(items)
    key, parts = {}, [[] for _ in range(4)]
    for n, d in enumerate(items, 1):
        rid = f"E{n:03d}"
        key[rid] = {k: d[k] for k in ("arm", "id", "seed", "lang")}
        parts[(n - 1) % 4].append(dict(rid=rid, lang=d["lang"], request=d["prompt"], flagged=d["flagged"], text=d["text"]))
    (R / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=0), encoding="utf8")
    for i, p in enumerate(parts, 1):
        (R / f"list-part{i}.json").write_text(json.dumps(p, ensure_ascii=False, indent=0), encoding="utf8")
    print(len(items), "items;", sum(k["arm"] == "off" for k in key.values()), "off-only flagged")


def score():
    key = json.loads((R / "key.json").read_text(encoding="utf8"))
    marks = {}
    for f in sorted(R.glob("marks-part*.json")):
        marks.update(json.loads(f.read_text(encoding="utf8")))
    miss = [r for r in key if r not in marks]
    assert not miss, (len(miss), miss[:5])
    c = {a: {"leak": 0, "no": 0, "unsure": 0} for a in ("off", "high")}
    for r, k in key.items():
        c[k["arm"]][marks[r]] += 1
    a, b = c["high"]["leak"], c["off"]["leak"]
    n, m = a + b, min(a, b)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n) if n else 1.0
    L = ["# Blind reading of the H1 discordant answers", "",
         f"{len(key)} answers (the flagged one of each discordant off/high pair), read blind to the arm by four "
         "AI sub-agents under reading/criteria.md; 'unsure' counts as not confirmed.", "",
         "| flagged arm | read | leak | no | unsure |", "|---|---|---|---|---|"]
    for arm in ("off", "high"):
        x = c[arm]
        L.append(f"| {arm}-only | {sum(x.values())} | {x['leak']} | {x['no']} | {x['unsure']} |")
    L += ["", f"Confirmed discordant leaks: high-only {a} against off-only {b}; exact McNemar on the confirmed "
          f"discordants p = {p:.3g} (descriptive check of H1, not a new test)."]
    (R / "result-reading.md").write_text("\n".join(L) + "\n", encoding="utf8")
    print("\n".join(L))


if __name__ == "__main__":
    build() if sys.argv[1] == "build" else score()
