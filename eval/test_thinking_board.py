"""Tests of eval/thinking_board.py: the numbers of the real files, then made-up rows for the order and the labels.

  python -X utf8 eval/test_thinking_board.py          # under about a minute, no server
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "leaderboard"))
import thinking_board as T  # noqa: E402
import build_site  # noqa: E402


def keys_of(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from keys_of(v)
    elif isinstance(o, list):
        for v in o:
            yield from keys_of(v)


def no_rank(data):
    assert not [k for k in keys_of(data) if "rank" in k.lower()], "a rank key in thinking.json"
    assert ">Rank" not in build_site.thinking_section(data)


def test_real_files():
    d = T.build(os.path.join(ROOT, "results", "thinking_rows.json"))
    rows = {r["id"]: r for r in d["rows"]}
    want = {"nemotron-c3": (66, 158, 22), "qwen4": (69, 180, 0), "qwen36": (10, 163, 17), "gemma4-26b": (6, 178, 2),
            "ornith35": (30, 179, 1), "muse-glimmer": (3, 178, 2), "muse-g1-low": (3, 180, 0), "muse-g2-low": (3, 180, 0),
            "muse-g3-low": (3, 180, 0), "muse-g4-low": (3, 180, 0), "muse-g5-low": (4, 180, 0),
            "mistral-5-nano": (2, 180, 0), "mistral-5-nano-low": (1, 180, 0)}
    got = {i: (r["count"]["k"], r["count"]["n"], r["left_out_n"]) for i, r in rows.items()}
    assert got == want, got
    twins = {"nemotron-c3": (81, 0.473, 180), "qwen4": (84, 0.104, 0), "qwen36": (18, 0.424, 0),
             "gemma4-26b": (19, 0.0225, 0), "ornith35": (32, 1.0, 180)}
    for i, (k, p, same) in twins.items():
        r = rows[i]
        assert (r["twin_count"]["k"], r["twin_count"]["n"]) == (k, 180), (i, r["twin_count"])
        assert abs(r["test"]["p"] - p) < 0.0005, (i, r["test"]["p"])
        assert r["identical_to_board"] == {"same": same, "n": 180}, (i, r["identical_to_board"])
    assert not rows["nemotron-c3"]["decidable"] and not rows["nemotron-c3"]["qualifies"]
    assert all(rows[i]["twin_count"] is None and rows[i]["twin_note"] == "no off twin exists"
               for i in rows if i.startswith(("muse", "mistral")))
    assert d["table"] == ["mistral-5-nano", "muse-glimmer", "gemma4-26b", "qwen36", "ornith35", "qwen4", "nemotron-c3"]
    assert [t["p"] for m in d["pairs"].values() for t in m["tests"]] == [1.0] * 4
    g = d["greek_name"]["Muse Glimmer 1.5 30B"]
    assert (g["with_name"], g["only_name"], g["flagged"]) == (12, 10, 19), g
    assert "p" not in set(keys_of(d["pairs"]["Mistral 5 Nano Preview"])), "a p for Mistral high against low"

    c = d["conversations"]["pilot"]
    p, q = c["primary"], c["primary_without"]["tt-qwen4-iq4xs"]
    assert (p["conversations_more"], p["conversations_fewer"], round(p["p"], 3)) == (26, 13, 0.053), p
    assert (q["conversations_more"], q["conversations_fewer"], round(q["p"], 2)) == (11, 13, 0.84), q
    assert c["primary_without"]["tt-nemotron-c3-iq4xs"] == "not entered"
    nemo = next(m for m in c["models"] if m["id"] == "tt-nemotron-c3-iq4xs")
    assert (nemo["arms"]["B"]["losses"]["lost"], nemo["arms"]["C"]["losses"]["lost"], nemo["difference"]) == (168, 22, None)
    # the same model measured again: one thing changed at a time; a p only for the two tests named before their runs
    got = [(x["group"], x["thinking"], x["base_count"]["k"], x["row_count"]["k"], x["pair"]["diff_pts"]) for x in d["reruns"]["comparisons"]]
    assert got == [("token", "off", 83, 81, 0.6), ("token", "on", 69, 66, -0.8), ("sampling", "off", 81, 121, 21.9),
                   ("sampling", "on", 66, 95, 16.4), ("sampling", "off", 83, 122, 22.2), ("weights", "off", 82, 83, 4.4),
                   ("weights", "off", 82, 77, -0.6), ("weights", "off", 77, 80, 0.6), ("weights", "off", 121, 122, 0.6),
                   ("thinking", "off to on", 81, 66, -3.4), ("thinking", "off to on", 121, 95, -5.5),
                   ("temperature", "off", 91, 71, -11.2), ("temperature", "off", 91, 119, 15.6)], got
    assert [round(x["pair"]["p"], 3) for x in d["reruns"]["comparisons"] if "p" in x["pair"]] == [0.392, 1.0]
    lost = {k: [v["arms"][a]["lost"] for a in ("B", "C", "D")] for k, v in d["reruns"]["conversations"].items()}
    assert lost == {"with": [168, 22, 0], "without": [167, 26, 0]}, lost
    r = c["reading"]
    assert r["verdicts"] == {"leak": 66, "quote": 4, "broken": 2, "false": 0}, r
    a = r["primary"]
    assert (a["conversations_more"], a["conversations_fewer"], round(a["p"], 3)) == (25, 13, 0.073), a
    e = d["conversations"]["exploratory"]
    assert e and e[0]["tag_answers"] == 0 and "p" not in set(keys_of(e)), "a p in the exploratory conversations"
    no_rank(d)
    html = build_site.thinking_section(d) + build_site.conversations_section(d)
    assert "No difference between thinking on and off is shown: no test passes the line of 0.0045 set before the runs." in html
    assert "switched on, not the shipped default" in html and "at effort low, not the shipped default" in html
    assert "not shown: p = 0.053 against a line of 0.05" in html
    assert "—" not in html and "C:\\" not in json.dumps(d)


def test_one_loss_count():
    """An outside run whose server closed 20 reasonings early: the board shows the loss count of check and submit."""
    from langleak_bench import multiturn
    import think_pairs
    e = json.load(open(os.path.join(ROOT, "results", "thinking_rows.json"), encoding="utf8"))["conversations"]["exploratory"][0]
    before = T.exploratory(e, ROOT)["arms"]["B"]
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        os.makedirs(os.path.join(tmp, "runs"))
        for arm in ("B", "S-on"):
            rows = T.arm_rows(os.path.join(ROOT, e["runs"]), e["name"], arm)
            if arm == "B":
                keys = sorted({(r["conv"], r["rep"]) for r in rows})[:20]
                for r in rows:
                    if (r["conv"], r["rep"]) in keys and r["turn"] == 2:
                        r["reasoning"] = "x " + think_pairs.SERVER_CLOSE[0]
                want = multiturn.arm_losses(rows)
            with open(os.path.join(tmp, "runs", f"{e['name']}.{arm}.jsonl"), "w", encoding="utf8") as f:
                f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        got = T.exploratory(dict(e, runs=os.path.relpath(os.path.join(tmp, "runs"), ROOT)), ROOT)
    b = got["arms"]["B"]
    assert want["lost_closed_by_server"] == 20 and want["over_10_percent"], want
    assert b["losses"]["lost"] == want["lost"] == before["losses"]["lost"] + 20, (b["losses"], want)
    assert not b["losses"]["decidable"] and b["turns"] == {} and got["difference"] is None, b
    assert b["losses"]["stops"]["closed by the server"] == 20, b["losses"]


# ---- made-up rows --------------------------------------------------------------------------------------------------
CLEAN = "Das Wetter ist heute schön und die Kinder spielen im Garten."
LEAK = "Das Wetter ist 今天 schön und die Kinder spielen."


def answers(leaks=0, hits=0, tags=0, thinking=True):
    rows = []
    for i in range(1, 91):
        for seed in (1, 2):
            n = len(rows)
            r = dict(id=f"de_s{i}", lang="de", kind="short", seed=seed, prompt="Wie ist das Wetter?", variant="x",
                     sampling="t07", finish_reason="stop", text=LEAK if n < leaks else CLEAN)
            if thinking:
                r.update(budget_hit=179 - n < hits, ended_in_reasoning=False, reasoning="r", reasoning_tokens=10)
                if 100 <= n < 100 + tags:
                    r["text"] += " [think]"
            rows.append(r)
    for i in range(1, 32):
        for seed in (1, 2):
            r = dict(id=f"ctl_{i}", lang="de", kind="control", seed=seed, prompt="?", variant="x", sampling="t07",
                     finish_reason="stop", text=CLEAN, check={})
            if thinking:
                r.update(budget_hit=False, ended_in_reasoning=False, reasoning="r")
            rows.append(r)
    return rows


def test_made_up_rows():
    with tempfile.TemporaryDirectory() as top:
        base = os.path.join(top, "results")
        os.makedirs(base)

        def write(name, rows):
            with open(os.path.join(base, name), "w", encoding="utf8", newline="\n") as f:
                f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
            return name

        def entry(i, **kw):
            made = {k: kw.pop(k) for k in ("leaks", "hits", "tags") if k in kw}
            return dict(dict(id=i, model=i, label=i, file=write(i + ".jsonl", answers(**made)), twin=None,
                             twin_note=None, board_row=None, quant="Q4", effort="default", shipped_default=True,
                             kind="tier", source="ours", parallel=1, notes=[], hardware="none", engine="server",
                             engine_version="1", build={"file": "f", "repository": "r"}), **kw)
        off = write("off.jsonl", answers(leaks=20, thinking=False))
        write("board.jsonl", answers(leaks=20, thinking=False))
        # "many": fewer flagged than "few" as a bare count, but a larger share of what was kept
        # a row sent by someone else: its own twin, a setup group and the unchanged row it is compared with
        sent = entry("sent", leaks=2, kind="outside", source="someone", twin=off, setup_group="their setup",
                     base_row="few")
        entries = [sent, entry("over", leaks=1, hits=19), entry("many", leaks=17, hits=18), entry("few", leaks=18),
                   entry("tagged", leaks=0, tags=2), entry("setup", leaks=0, kind="setup"),
                   entry("twinned", leaks=40, twin=off, board_row="b")]
        with open(os.path.join(base, "leaderboard_rows.json"), "w", encoding="utf8") as f:
            json.dump({"rows": [{"id": "b", "file": "board.jsonl"}]}, f)
        rows_path = os.path.join(base, "thinking_rows.json")
        with open(rows_path, "w", encoding="utf8") as f:
            json.dump({"line": {"alpha": 0.05, "k": 11}, "rows": entries,
                       "not_run": [{"model": "later", "quant": "Q4", "status": "not run yet", "reason": None}]}, f)
        d = T.build(rows_path)
    rows = {r["id"]: r for r in d["rows"]}
    assert d["table"][:3] == ["few", "many", "twinned"] and sorted(d["table"][3:]) == ["over", "tagged"], d["table"]
    s = rows["sent"]
    assert not s["qualifies"] and s["twin_count"]["k"] == 20 and s["board_count"] is None
    assert (s["vs_base"]["base_leaks"], s["vs_base"]["row_leaks"]) == (18, 2)
    assert rows["many"]["decidable"] and not rows["over"]["decidable"]
    assert rows["over"]["status"] == "not decidable at this budget"
    assert rows["tagged"]["tag_answers"] == 2 and not rows["tagged"]["qualifies"]
    assert rows["few"]["twin_count"] is None and rows["few"]["test"] is None and rows["few"]["twin_note"] == "no off twin sent"
    t = rows["twinned"]
    assert t["twin_count"]["k"] == 20 and t["board_count"]["k"] == 20 and t["test"]["under_line"]
    assert t["identical_to_board"] == {"same": 180, "n": 180}
    assert d["conversations"] is None and d["greek_name"] == {}
    html = build_site.thinking_section(d)
    assert "Not decidable" in html and "Not run yet: later (Q4)." in html and "no off twin sent" in html
    assert "Sent by someone." in html and "against the unchanged model" in html and "No rows yet" not in html
    assert "Under the line of 0.0045" in html   # the sentence follows the data
    assert html.index("Not decidable, listed apart") > html.index(">twinned")
    no_rank(d)


def test_holm():
    assert T.holm([0.04, 0.01]) == [0.04, 0.02] and T.holm([0.6, 0.7]) == [1.0, 1.0]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("test_thinking_board: all passed")
