"""The paired tests of the wave of 2026-12-14 (rule edit 4) and the tables that print them.

  python -X utf8 eval/test_wave_tables.py

eval/tables.py computes every test from the answer files; this checks that
  - the pair list of eval/tables.json has k = 29 counted pairs and the stored results/wave-2026-12-14/pairs-result.json
    is what the code gives now;
  - every pair of the first run of the pair list (pairs-result-first-run.json, made before the fresh Qwen4 reference
    row existed) is reproduced number for number without the rule "latex" of 0.6.0, the Qwen4 ISTA pair with its older
    reference row included, and that rule changes no verdict;
  - the sentences the release record states are the numbers of those tests, and exactly the three pairs under the line
    p < 0.05 / 29 show a difference;
  - the tables never print a verdict for a descriptive pair and carry the exact footnote of the rows outside the rule.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import detect  # noqa: E402
import tables  # noqa: E402

K = 29
FOOTNOTE = "Outside the selection rule: added because its authors say it fixes wrong-language replies, so not a neutral pick."


def key(r):
    return (r["n"], r["left_out_broken"], r["base_leaks"], r["row_leaks"], r["prompts_fewer"], r["prompts_more"], round(r["p"], 12))


def main():
    with open(os.path.join(HERE, "tables.json"), encoding="utf8") as f:
        whole = json.load(f)
    sets = {n: s for n, s in whole["sets"].items() if s.get("wave")}
    root = os.path.join(ROOT, whole.get("root", "results"))
    assert len(sets) == 8, sorted(sets)
    now = {n: tables.wave_pairs(s, root) for n, s in sets.items()}
    counted = [r for res in now.values() for r in res["rule"] if r["counted"]]
    assert len(counted) == K and all(s["k"] == K for s in sets.values()), len(counted)
    # the stored results are what the code gives
    with open(os.path.join(ROOT, "results", "wave-2026-12-14", "pairs-result.json"), encoding="utf8") as f:
        stored = json.load(f)
    assert json.loads(json.dumps(now)) == stored, "results/wave-2026-12-14/pairs-result.json is out of date: eval/tables.py --wave-json"
    # the first run of the pair list is reproduced, under the detector it was made with (before the rule "latex" of 0.6.0)
    with open(os.path.join(ROOT, "results", "wave-2026-12-14", "pairs-result-first-run.json"), encoding="utf8") as f:
        first = json.load(f)
    assert first["k"] == K
    every = [r for res in now.values() for r in res["rule"]]
    saved = detect.OFF
    tables._PAIR_CACHE.clear()
    detect.OFF = set(saved) | {"latex"}
    try:
        then = {n: tables.wave_pairs(s, root) for n, s in sets.items()}
    finally:
        detect.OFF = saved
        tables._PAIR_CACHE.clear()
    have = [key(r) for res in then.values() for r in res["rule"]]
    for r in first["rule"]:
        assert key(r) in have, ("not reproduced", r["base"], r["row"])
    assert [key(r) for r in first["descriptive"]] == [key(r) for res in then.values() for r in res["descriptive"]]
    assert [r["difference"] for res in then.values() for r in res["rule"]] == [r["difference"] for r in every], "a verdict moved"
    # exactly three pairs of the count are under the line, and they are the ones the release record states
    diff = sorted((r["base"][:2], r["row"][:2], r["n"], r["base_leaks"], r["row_leaks"]) for r in counted if r["difference"])
    assert len(diff) == 3, diff
    byrow = {(r["base"], r["row"]): r for r in every}
    e2b = [r for r in every if r["row"].startswith("c: UD-Q2_K_XL") and "E2B" not in r["row"] and r["n"] == 178][0]
    assert (e2b["n"], e2b["base_leaks"], e2b["row_leaks"], e2b["difference"]) == (178, 14, 46, True)
    bonsai = [r for r in every if "Ternary-Bonsai" in r["row"]][0]
    assert (bonsai["n"], bonsai["base_leaks"], bonsai["row_leaks"], bonsai["difference"]) == (171, 16, 42, True)
    ista = [r for r in every if "ISTA" in r["row"]]
    fresh = [r for r in ista if r["counted"]][0]
    old = [r for r in ista if not r["counted"]][0]
    assert (fresh["n"], fresh["base_leaks"], fresh["row_leaks"], fresh["prompts_fewer"], fresh["prompts_more"]) == (179, 69, 97, 11, 34)
    assert round(fresh["p"], 5) == 0.00082 and fresh["difference"], fresh["p"]
    assert (old["n"], old["base_leaks"], old["row_leaks"]) == (179, 67, 97) and round(old["p"], 5) == 0.00094
    # the three rows outside the rule: descriptive, 31 of 176 against 84, 23 and 22 against 92 of 180
    desc = now["wave_qwen4_35b_a3b"]["descriptive"]
    assert [(r["n"], r["base_leaks"], r["row_leaks"]) for r in desc] == [(176, 84, 31), (180, 92, 23), (180, 92, 22)], desc
    # the tables
    text = tables.wave_table("wave_qwen4_35b_a3b", sets["wave_qwen4_35b_a3b"], root, bare=True)
    assert text.rstrip().endswith(FOOTNOTE), text[-200:]
    head, _, tail = text.partition("Outside the rule, descriptive")
    assert tail and "difference" not in tail.split("\n\nRows marked")[0].lower().replace("no difference", ""), "a descriptive pair must carry no verdict"
    for n, s in sets.items():
        t = tables.wave_table(n, s, root, bare=True)
        assert "rank" not in t.lower().replace("not ranked", "").replace("the order of the rule, not ranked", ""), n
    print("wave tables: all checks passed")


if __name__ == "__main__":
    main()
