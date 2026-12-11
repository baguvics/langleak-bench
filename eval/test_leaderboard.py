"""The leaderboard builder gives the counts that were published for the same files and seeds.

  python -X utf8 eval/test_leaderboard.py

eval/leaderboard.py scores through langleak_bench/summary.py and re-implements nothing; this checks it against
counts printed elsewhere (the Qwen4, Qwen3-4B and Gemma pages, and the run blocks of the 0.3.0 runs), and checks
the boards and the rank ranges. From 0.4.0 the counts are those of the detector of 0.4.0 (rule english_word); the
CHANGELOG lists the numbers of 0.3.2 next to them.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaderboard as L  # noqa: E402

# id: (script, words, thread) at the ranked tier, controls passed/n
RANKED = {
    "qwen4-stock-llama-6s": ((60, 90, 91), (61, 62)),
    "qwen4-stock-standard": ((59, 90, 91), (61, 62)),
    "qwen4-merged-v1-f16": ((14, 29, 29), (62, 62)),
    "qwen4-strata-stock": ((68, 99, 99), (62, 62)),
    "qwen4-strata-merged-v1-q8": ((16, 36, 36), (61, 62)),
    "qwen4-stock-nospec": ((64, 87, 88), (62, 62)),
    "qwen4-stock-dflash3": ((48, 82, 82), (61, 62)),
    "qwen4-q8_0-a40": ((58, 87, 88), (62, 62)),
    "qwen3.6-35b-a3b": ((7, 11, 13), (58, 62)),
    "gemma4-26b-a4b": ((9, 17, 17), (62, 62)),
    "gemma4-31b": ((8, 24, 24), (62, 62)),
    "qwen4-bf16-h200": ((57, 85, 85), (62, 62)),
    "qwen4-iq3s": ((45, 67, 68), (62, 62)),
    "qwen4-iq2m": ((44, 60, 61), (62, 62)),
    "qwen4-kataguru-nocjk": ((30, 50, 52), (49, 62)),
    "qwen3.8-27b": ((9, 11, 12), (61, 62)),
    "mistral-small-4-119b": ((15, 22, 22), (56, 62)),
    "gemma4-31b-par4": ((8, 21, 21), (62, 62)),
    "qwen4-q5km": ((60, 87, 87), (62, 62)),
    "qwen4-nomtp-030": ((64, 87, 88), (62, 62)),
    "mistral-small-3.2-24b": ((13, 26, 27), (59, 62)),
    "ministral-3-14b": ((28, 39, 40), (57, 62)),
}
# id: (script, words, thread) at six seeds, controls passed/n, n/a
FULL = {
    "qwen4-stock-llama-6s": ((178, 268, 269), (182, 186, 0)),
    "qwen3-4b": ((28, 31, 31), (182, 186, 0)),
    "gemma3-12b": ((4, 10, 16), (150, 150, 36)),
    "qwen4-stock-nospec": ((180, 259, 260), (184, 186, 0)),
    "qwen4-stock-dflash3": ((168, 256, 256), (183, 186, 0)),
}


def cols(c):
    return tuple(c["columns"][k]["k"] for k in L.COLUMNS)


def main():
    lb = L.build(os.path.join(L.ROOT, "results", "leaderboard_rows.json"))
    rows = {r["id"]: r for r in lb["rows"]}
    for i, (want, ctl) in RANKED.items():
        r = rows[i]["ranked"]
        assert r["answers"] == 180, (i, r["answers"])
        assert cols(r) == want, (i, cols(r), want)
        assert (r["controls_passed"], r["controls_n"]) == ctl, (i, r["controls_passed"], r["controls_n"])
    for i, (want, ctl) in FULL.items():
        f = rows[i]["full"]
        assert f["answers"] == 540, (i, f["answers"])
        assert cols(f) == want, (i, cols(f), want)
        assert (f["controls_passed"], f["controls_n"], f["controls_na"]) == ctl, (i, f["controls_passed"], f["controls_n"], f["controls_na"])
    # Llama 4 Scout: the server answered 12 tool requests with HTTP 500 (it could not parse the tool calls); since 0.3.1
    # those are n/a, not failed requests, so the file is complete
    sc = rows["llama-4-scout"]
    assert sc["comparable"] and cols(sc["ranked"]) == (9, 9, 10) and sc["ranked"]["controls_na"] == 12
    for r in lb["rows"]:
        assert r["comparable"], r["id"]
        assert sum(p["n"] for p in r["ranked"]["per_language"].values()) == 180, r["id"]
        assert r["full"] is None or r["seeds_in_file"] >= 6
    # one reference row per model, standard sampling where it exists
    main_ids = [b["id"] for b in lb["boards"]["main"]]
    assert sorted(main_ids) == ["gemma3-12b", "gemma4-26b-a4b", "gemma4-31b", "llama-4-scout", "ministral-3-14b",
                                "mistral-small-3.2-24b", "mistral-small-4-119b", "qwen3-4b", "qwen3.6-35b-a3b", "qwen3.8-27b",
                                "qwen4-stock-standard"], main_ids
    # ordered by + foreign words; development rows come after the ranked rows, without a rank
    assert lb["order_by"] == "words"
    ranks = {b["id"]: b["rank"] for b in lb["boards"]["main"]}
    assert ranks["qwen4-stock-standard"] == "9" and ranks["ministral-3-14b"] == "5-8" and ranks["gemma3-12b"] == "" and ranks["qwen3-4b"] == "", ranks
    assert main_ids[-2:] == ["gemma3-12b", "qwen3-4b"], main_ids
    # a check of another row stays off the boards and counts identical answers
    assert all(b["id"] != "gemma4-31b-par4" for b in lb["boards"]["main"])
    assert rows["gemma4-31b-par4"]["identical_to_pair"] == {"same": 36, "n": 242}
    # the no-MTP row asked again with 0.3.0: every answer repeats (tool-call ids left out)
    assert rows["qwen4-nomtp-030"]["identical_to_pair"] == {"same": 242, "n": 242}
    assert all(b["id"] != "qwen4-nomtp-030" for es in lb["boards"]["drafters"].values() for b in es)
    # every fix row names a stock row of the same engine and sampling
    for r in lb["rows"]:
        if r["weights"] in ("lora", "merged"):
            s = rows[r["stock_row"]]
            assert s["weights"] == "official" and s["sampling"] == r["sampling"], (r["id"], s["id"])
    assert rows["qwen4-strata-merged-v1-q8"]["stock_row"] == "qwen4-strata-stock"
    assert rows["qwen4-fix-v1"]["stock_row"] == "qwen4-stock-llama-6s"   # the usual drafter, not the speculation runs
    # comparison boards: one field varies, the others are held
    q = "Qwen4-35B-A3B"
    ids = lambda name: sorted(e["id"] for e in lb["boards"][name][q])  # noqa: E731
    assert ids("sampling") == ["qwen4-stock-llama-6s", "qwen4-stock-standard"], ids("sampling")
    assert ids("drafters") == ["qwen4-stock-dflash3", "qwen4-stock-llama-6s", "qwen4-stock-nospec"], ids("drafters")
    # the author's merged build is on no comparison board from 0.4.0: the engine pair is the stock file on both
    assert ids("engines") == ["qwen4-stock-llama-6s", "qwen4-strata-stock"], ids("engines")
    assert ids("quants") == ["qwen4-bf16-h200", "qwen4-iq2m", "qwen4-iq3s", "qwen4-q5km", "qwen4-q8_0-a40",
                             "qwen4-stock-llama-6s", "qwen4-stock-nospec",
                             # Strata at two quants since the outside row (UD-Q4_K_M) joined UD-IQ4_XS
                             "qwen4-strata-stock", "qwen4-strata-udq4km-ext"], ids("quants")
    # rank ranges: a row whose range lies wholly below another's ranks before it, overlapping rows share ranks
    fx = {b["id"]: b for b in lb["boards"]["fixes"]["Qwen4-35B-A3B"]}
    assert sorted(i for i in fx if rows[i]["weights"] == "official") == ["qwen4-stock-llama-6s"]
    assert fx["qwen4-stock-llama-6s"]["rank_best"] > fx["qwen4-ungarbled2"]["rank_worst"]
    # the author's fixes (author_row) are in a block of their own, without ranks, and in no ranked fixes board
    mine = [b["id"] for b in lb["boards"]["fixes_author"]["Qwen4-35B-A3B"]]
    assert len(mine) == 12 and all(rows[i].get("author_row") for i in mine), mine
    assert all("rank" not in b for b in lb["boards"]["fixes_author"]["Qwen4-35B-A3B"])
    assert not set(mine) & set(fx)
    print("leaderboard: all checks passed")


if __name__ == "__main__":
    main()
