"""The leaderboard builder gives the counts that were published for the same files and seeds.

  python -X utf8 eval/test_leaderboard.py

eval/leaderboard.py scores through langleak_bench/summary.py and re-implements nothing; this checks it against
counts printed elsewhere (the Qwen4, Qwen3-4B and Gemma pages, and the run blocks of the 0.3.0 runs), and checks
the boards and the rank ranges. The counts are those of the detector of 0.6.0 (rules english_word and latex); the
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
    "gemma4-26b-a4b": ((9, 13, 13), (62, 62)),
    "gemma4-31b": ((8, 15, 15), (62, 62)),
    "qwen4-bf16-h200": ((57, 85, 85), (62, 62)),
    "qwen4-iq3s": ((45, 67, 68), (62, 62)),
    "qwen4-iq2m": ((44, 60, 61), (62, 62)),
    "qwen4-kataguru-nocjk": ((30, 50, 52), (49, 62)),
    "qwen3.8-27b": ((9, 11, 12), (61, 62)),
    "mistral-small-4-119b": ((15, 22, 22), (56, 62)),
    "gemma4-31b-par4": ((8, 13, 13), (62, 62)),
    "qwen4-q5km": ((60, 87, 87), (62, 62)),
    "qwen4-nomtp-030": ((64, 87, 88), (62, 62)),
    "mistral-small-3.2-24b": ((13, 26, 27), (59, 62)),
    "ministral-3-14b": ((28, 39, 40), (57, 62)),
    # the wave of 2026-12-14 (results/wave-2026-12-14/): script and thread counts and controls equal the table of the wave
    # runner (written when each row finished), the middle number is the column "plus foreign words"
    "qwen3.5-9b-iq4xs": ((18, 22, 22), (56, 62)),
    "qwen3.5-9b-ud-iq3xxs": ((15, 18, 19), (59, 62)),
    "qwen3.5-9b-ud-q2kxl": ((20, 20, 20), (58, 62)),
    "qwen3.5-9b-defiant-fable-iq4xs": ((7, 10, 10), (59, 62)),
    "qwen3.5-9b-ternary-bonsai-2-q2_0": ((36, 49, 49), (55, 62)),
    "ornith-1.5-9b-q4km": ((36, 41, 41), (61, 62)),
    "ornith-1.5-9b-iq3xxs": ((21, 31, 31), (60, 62)),
    "ornith-1.5-9b-iq2m": ((71, 79, 79), (57, 62)),
    "ornith-1.5-9b-mradermacher-iq4xs": ((28, 33, 33), (61, 62)),
    "ornith-1.5-9b-atomicchat-ad-iq4xs": ((24, 30, 30), (61, 62)),
    "ornith-1.5-35b-a3b-q4km": ((24, 32, 32), (59, 62)),
    "ornith-1.5-35b-a3b-iq3xxs": ((31, 42, 42), (59, 62)),
    "ornith-1.5-35b-a3b-iq2m": ((31, 42, 43), (59, 62)),
    "ornith-1.5-35b-a3b-cyber-tiel-coder-ud-iq4xs": ((25, 32, 33), (59, 62)),
    "ornith-1.5-35b-a3b-tiel-coder-ud-iq4xs": ((22, 29, 30), (62, 62)),
    "gemma-4-e2b-it-iq4xs": ((13, 14, 14), (58, 62)),
    "gemma-4-e2b-it-ud-iq3xxs": ((22, 26, 26), (60, 62)),
    "gemma-4-e2b-it-ud-q2kxl": ((36, 48, 48), (61, 62)),
    "gemma-4-e2b-it-hauhaucs-aggressive-q4kp": ((17, 25, 25), (62, 62)),
    "gemma-4-e2b-it-artemis-iq3xxs": ((14, 23, 23), (60, 62)),
    "gemma4-26b-a4b-ud-iq3xxs": ((10, 14, 15), (62, 62)),
    "gemma4-26b-a4b-ud-q2kxl": ((17, 21, 23), (61, 62)),
    "gemma4-26b-a4b-qat-q4_0": ((18, 25, 25), (61, 62)),
    "gemma4-26b-a4b-hauhaucs-qat-balanced-q4km": ((18, 25, 26), (62, 62)),
    "gemma4-26b-a4b-apex-icompact": ((9, 14, 14), (62, 62)),
    "gemma4-26b-a4b-basalt-nvfp4-f8": ((11, 15, 16), (62, 62)),
    "qwen3.8-27b-ud-iq3xxs": ((7, 9, 9), (59, 62)),
    "qwen3.8-27b-ud-q2kxl": ((19, 21, 23), (59, 62)),
    "qwen3.8-27b-byteshape-iq4xs-3.84bpw": ((10, 12, 14), (59, 62)),
    "qwen3.6-35b-a3b-ud-iq3xxs": ((8, 19, 21), (56, 62)),
    "qwen3.6-35b-a3b-ud-q2kxl": ((10, 17, 19), (56, 62)),
    "qwen3.6-35b-a3b-hauhaucs-aggressive-iq4xs": ((5, 9, 11), (58, 62)),
    "qwen3.6-35b-a3b-apex-icompact": ((6, 21, 23), (58, 62)),
    "qwen4-35b-a3b-atomicchat-ad-iq4xs": ((56, 84, 84), (61, 62)),
    "qwen4-35b-a3b-ista-gsq-rco-iq3s": ((68, 98, 98), (61, 62)),
    "qwen4-35b-a3b-basalt-nvfp4": ((62, 92, 92), (62, 62)),
    "qwen4-35b-a3b-ud-iq3s-ref": ((38, 70, 70), (62, 62)),
    "qwen4-35b-a3b-unbound-1.4-iq4xs": ((14, 33, 33), (62, 62)),
    "qwen4-35b-a3b-unbound-1.4-basalt-nvfp4": ((6, 22, 23), (62, 62)),
    "qwen4-35b-a3b-unbound-1.3-basalt-nvfp4": ((7, 22, 22), (62, 62)),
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
    assert sorted(main_ids) == ["gemma-4-e2b-it-iq4xs", "gemma3-12b", "gemma4-26b-a4b", "gemma4-31b", "llama-4-scout",
                                "ministral-3-14b", "mistral-small-3.2-24b", "mistral-small-4-119b",
                                "nemotron-c3-iq4xs-nobos",
                                "ornith-1.5-35b-a3b-q4km", "ornith-1.5-9b-q4km", "qwen3-4b", "qwen3.5-9b-iq4xs",
                                "qwen3.6-35b-a3b", "qwen3.8-27b", "qwen38fn-ud-q4kxl", "qwen4-stock-standard"], main_ids
    # the 3-bit, 2-bit, pair and modified rows of the wave are never a model's reference row ("reference": false)
    assert not any("wave-2026-12-14" in rows[i]["file"] and rows[i].get("reference") is False for i in main_ids)
    # ordered by + foreign words; development rows come after the ranked rows, without a rank
    assert lb["order_by"] == "words"
    ranks = {b["id"]: b["rank"] for b in lb["boards"]["main"]}
    assert ranks["qwen4-stock-standard"] == "14-15" and ranks["nemotron-c3-iq4xs-nobos"] == "14-15" and ranks["ministral-3-14b"] == "8-13" and ranks["gemma3-12b"] == "" and ranks["qwen3-4b"] == "", ranks
    assert main_ids[-2:] == ["gemma3-12b", "qwen3-4b"], main_ids
    # Nemotron C3: the rerun without the extra start token is the board's row; the row before it is kept, on no board
    assert cols(rows["nemotron-c3-iq4xs-nobos"]["ranked"]) == (63, 80, 81), cols(rows["nemotron-c3-iq4xs-nobos"]["ranked"])
    assert rows["nemotron-c3-iq4xs"]["ranked"]["columns"]["words"]["k"] == 83
    off = ("nemotron-c3-iq4xs", "nemotron-c3-iq4xs-a100", "nemotron-c3-bf16-a100", "nemotron-c3-q8-a100",
           "nemotron-c3-synthetic0x-q8-a100")
    assert not any(rows[i]["on_boards"] for i in off)
    assert not [e for b in ("engines", "sampling", "drafters", "quants") for es in lb["boards"][b].values() for e in es if e["id"] in off]
    # a check of another row stays off the boards and counts identical answers
    assert all(b["id"] != "gemma4-31b-par4" for b in lb["boards"]["main"])
    assert rows["gemma4-31b-par4"]["identical_to_pair"] == {"same": 36, "n": 242}
    # the no-MTP row asked again with 0.3.0: every answer repeats (tool-call ids left out)
    assert rows["qwen4-nomtp-030"]["identical_to_pair"] == {"same": 242, "n": 242}
    assert all(b["id"] != "qwen4-nomtp-030" for es in lb["boards"]["drafters"].values() for b in es)
    # a modified build is marked against a stock row that may be a model's reference, never a 3-bit or 2-bit row
    for r in lb["rows"]:
        if r["weights"] == "modified" and r.get("marks"):
            s = rows[r["marks"]["stock_row"]]   # (a Basalt row is marked against the one Basalt stock row there is)
            # or against the official weights at its own quant of 4 bits or more in the same setup (Nemotron C3 at Q8_0)
            same = r["marks"]["same_setup"] and s["quant"] == r["quant"] and not s["quant"].startswith(("IQ1", "IQ2", "IQ3", "Q2", "Q3", "UD-IQ1", "UD-IQ2", "UD-IQ3", "UD-Q2", "UD-Q3"))
            assert s["engine"] != "llama.cpp" or s.get("reference", True) is not False or same, (r["id"], s["id"])
    assert rows["nemotron-c3-synthetic0x-q8-a100"]["marks"]["stock_row"] == "nemotron-c3-q8-a100"
    # every fix row names a stock row of the same engine and sampling
    for r in lb["rows"]:
        if r["weights"] in ("lora", "merged") and not r.get("setup_group"):
            s = rows[r["stock_row"]]
            assert s["weights"] == "official" and s["sampling"] == r["sampling"], (r["id"], s["id"])
    # fixes on another setup (0.4.4): their own block, led by their own base, tested against it, never ranked,
    # on no other board and never the stock row of another fix
    grp = {g["group"]: g for g in lb["boards"]["setups"]["Qwen4-35B-A3B"]}
    vl = grp["qwen4-vllm-xpu-w4a16"]
    assert vl["base"] == "qwen4-w4a16-base-lxkees" and vl["rows"][0]["id"] == vl["base"], vl
    assert all("rank" not in e for g in grp.values() for e in g["rows"])
    vb = rows["qwen4-w4a16-lpfchan31-lxkees"]["vs_base"]
    assert (vb["prompts_fewer"], vb["prompts_more"], vb["diff_pts"]) == (40, 6, -24.6), vb
    assert rows["qwen4-w4a16-langfix-nl-lxkees"]["vs_base"]["diff_pts"] == -43.0
    assert rows["qwen4-w4a16-langfix-nl-lxkees"]["marks"]["stock_row"] == "qwen4-w4a16-base-lxkees"
    bs = grp["qwen4-basalt-0.8.0-nvfp4"]
    assert bs["base"] == "qwen4-basalt080-base-serega404" == bs["rows"][0]["id"], bs   # the base came with 0.5.0
    vb = rows["qwen4-basalt080-mlfix32-serega404"]["vs_base"]
    assert (vb["prompts_fewer"], vb["prompts_more"], vb["diff_pts"]) == (38, 8, -21.8), vb
    setup_ids = {e["id"] for g in grp.values() for e in g["rows"]}
    for name, board in lb["boards"].items():
        if name == "setups":
            continue
        for part in ([board] if isinstance(board, list) else board.values()):
            assert not setup_ids & {e["id"] for e in part}, (name, setup_ids & {e["id"] for e in part})
    assert all((r.get("marks") or {}).get("stock_row") not in setup_ids for r in lb["rows"] if not r.get("setup_group"))
    assert "qwen4-kasch1-merged-v1-q8-cpu" in [e["id"] for e in lb["boards"]["fixes_author"]["Qwen4-35B-A3B"]]
    assert rows["qwen4-strata-merged-v1-q8"]["stock_row"] == "qwen4-strata-stock"
    assert rows["qwen4-fix-v1"]["stock_row"] == "qwen4-stock-llama-6s"   # the usual drafter, not the speculation runs
    # comparison boards: one field varies, the others are held
    q = "Qwen4-35B-A3B"
    ids = lambda name: sorted(e["id"] for e in lb["boards"][name][q])  # noqa: E731
    assert ids("sampling") == ["qwen4-stock-llama-6s", "qwen4-stock-standard"], ids("sampling")
    assert ids("drafters") == ["qwen4-stock-dflash3", "qwen4-stock-llama-6s", "qwen4-stock-nospec"], ids("drafters")
    # the fresh UD-IQ3_S reference row of the ISTA pair and the three outside rows are on no board
    off = ["qwen4-35b-a3b-ud-iq3s-ref", "qwen4-35b-a3b-unbound-1.4-iq4xs", "qwen4-35b-a3b-unbound-1.4-basalt-nvfp4",
           "qwen4-35b-a3b-unbound-1.3-basalt-nvfp4"]
    for name, board in lb["boards"].items():
        for part in ([board] if isinstance(board, list) else board.values()):
            ids_ = {e["id"] for e in part} if name != "setups" else {e["id"] for g in part for e in g["rows"]}
            assert not set(off) & ids_, (name, off)
    assert all(rows[i]["weights"] == "modified" and rows[i]["on_boards"] is False for i in off[1:])
    # the main board is the models themselves: every modified third-party build is on no board, so the variants board is empty
    mods = [r["id"] for r in lb["rows"] if r["weights"] == "modified"]
    assert len(mods) == 19 and all(rows[i]["on_boards"] is False for i in mods), mods   # 0.5.0: + N3 of the precision rule
    assert lb["boards"]["variants"] == [], lb["boards"]["variants"]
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
    assert len(mine) == 13 and all(rows[i].get("author_row") for i in mine), mine   # 0.4.4: + the CPU run sent by kasch1
    assert all("rank" not in b for b in lb["boards"]["fixes_author"]["Qwen4-35B-A3B"])
    assert not set(mine) & set(fx)
    # the Models tab: a block for every model, every wave row once and in its model's block, no rank anywhere in it
    import json
    import re
    sys.path.insert(0, os.path.join(L.ROOT, "leaderboard"))
    import build_site as B
    with open(os.path.join(L.ROOT, "results", "wave-2026-12-14", "pairs-result.json"), encoding="utf8") as f:
        pairs = json.load(f)
    html = B.page(B.Data(lb), "2026-12-14", pairs=pairs)
    sec = html[html.index('<section class="tab" id="models">'):]
    sec = sec[:sec.index("</section>")]
    blocks = {m.group(1): chunk for chunk in sec.split('<div class="mblock" id="')[1:] for m in [re.match(r'(m-[^"]+)"', chunk)]}
    for b_ in lb["boards"]["main"]:
        slug = "m-" + B.slug(rows[b_["id"]]["model"])
        assert slug in blocks, slug
        assert f'href="#{slug}"' in html, slug   # the model name on the main board links to its block
    for r in lb["rows"]:
        if "wave-2026-12-14" in r["file"]:
            hits = [k for k, chunk in blocks.items() if f'id="mrow-{r["id"]}"' in chunk]
            assert hits == ["m-" + B.slug(r["model"])], (r["id"], hits)
    assert "Rank" not in sec, "a rank in the Models tab"
    # one table per block, the first column tells every row of the block apart, the rows stand in their groups
    for k, chunk in blocks.items():
        assert chunk.count("<table") == 1 + chunk.count("<h4>Paired tests</h4>") + chunk.count("<h4>Outside the rule, descriptive</h4>"), k
        firsts = re.findall(r'<tr id="mrow-[^"]+"[^>]*><td data-v="([^"]*)"', chunk)
        assert len(firsts) == len(set(firsts)), (k, [x for x in firsts if firsts.count(x) > 1])
    # every table of the page is sortable: the script keys on table.board and on data-type of the header cells
    tables = re.findall(r"<table[^>]*>", html)
    assert tables and all('class="board' in t for t in tables), [t for t in tables if 'class="board' not in t]
    for chunk in re.findall(r"<thead>(.*?)</thead>", html, re.S):
        assert all("data-type=" in th for th in re.findall(r"<th[^>]*>", chunk)), chunk[:200]
    assert B.OUTSIDE_FOOTNOTE in blocks["m-qwen4-35b-a3b"] and "outside the rule" in blocks["m-qwen4-35b-a3b"]
    assert "Outside the rule, descriptive" in blocks["m-qwen4-35b-a3b"]
    # the hero chart: its sections about the engine, sampling, drafter and quant hold Qwen4-35B-A3B rows only
    try:
        import leaderboard_chart as C   # needs matplotlib
    except ImportError:
        print("chart check skipped: matplotlib is not installed")
    else:
        for title, _note, rs, _empty in C.debate_groups(lb):
            if title in ("Is it the engine?", "Is it the sampling settings?", "Is it the drafter?", "Is it the quant?",
                         "Do the fixes work?"):
                assert rs and all(r["model"] == "Qwen4-35B-A3B" for r in rs), (title, sorted({r["model"] for r in rs}))
    # one CSV column, one meaning: the upper end of the range is a number, the languages have names of their own
    for r in lb["rows"]:
        line = L.flat(r)
        w = r["ranked"]["columns"]["words"]
        assert w is None or (line["words_lo"], line["words_hi"]) == (w["lo"], w["hi"]), (r["id"], line["words_hi"])
        assert "/" in (line["words_lang_hi"] or "/"), r["id"]
    thinking_gate(lb)
    print("leaderboard: all checks passed")



def thinking_gate(lb):
    """Rows asked with --thinking on (the 0.5.0 tier) never join a board and change no other row: two made-up rows
    (budgets 8192 and 4096, a published answer file with the on stamp) are added to a copy of the registry."""
    import json
    import tempfile
    sys.path.insert(0, L.ROOT)
    from langleak_bench import stamp as S
    reg_path = os.path.join(L.ROOT, "results", "leaderboard_rows.json")
    with open(reg_path, encoding="utf8") as f:
        reg = json.load(f)
    src = next(e for e in reg["rows"] if e["id"] == "nemotron-c3-iq4xs")
    with tempfile.TemporaryDirectory() as tmp:
        for e in reg["rows"]:
            e["file"] = os.path.abspath(os.path.join(L.ROOT, "results", e["file"]))
        for budget in (8192, 4096):
            out = os.path.join(tmp, f"on-{budget}.jsonl")
            bench = S.stamp(budget=budget)
            with open(src["file"], encoding="utf8") as f, open(out, "w", encoding="utf8", newline="\n") as g:
                for line in f:
                    if line.strip():
                        r = json.loads(line)
                        r.update(bench=bench, thinking="on", reasoning_budget=budget)
                        g.write(json.dumps(r, ensure_ascii=False) + "\n")
            reg["rows"].append(dict(src, id=f"t-on-{budget}", file=out, thinking="on"))
        tmp_reg = os.path.join(tmp, "rows.json")
        with open(tmp_reg, "w", encoding="utf8") as f:
            json.dump(reg, f, ensure_ascii=False)
        lb2 = L.build(tmp_reg)
    rows2 = {r["id"]: r for r in lb2["rows"]}
    for budget in (8192, 4096):
        r = rows2[f"t-on-{budget}"]
        assert r["comparable"] is False and r["thinking_budget"] == budget, r.get("thinking_budget")
        assert r["thinking_tier"] is (budget == 8192), (budget, r["thinking_tier"])
    on_ids = {"t-on-8192", "t-on-4096"}
    for name, entries in lb2["boards"].items():
        flat_ids = json.dumps(entries)
        assert not any(i in flat_ids for i in on_ids), name
    assert lb2["boards"] == lb["boards"], "a thinking-on row changed a board"
    old = {r["id"]: r for r in lb["rows"]}
    for i, r in old.items():
        r2 = dict(rows2[i])
        assert {k: v for k, v in r2.items() if k != "file"} == {k: v for k, v in r.items() if k != "file"}, i
    assert not any("thinking_budget" in r for r in lb["rows"])


if __name__ == "__main__":
    main()
