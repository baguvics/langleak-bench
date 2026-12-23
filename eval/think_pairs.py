"""Left-out answers of the thinking-on tier and the paired tests without them (rule: eval/thinking-tier-rule.md,
Amendment 4). The counting is the board's own: eval/tables.py score() and pair_test(), unchanged.

  python -X utf8 eval/think_pairs.py --selftest

on_against_twin(twin, on)   a pair leaves when the on answer is left out
either(base, row)           a pair leaves when the answer in either row is left out (two rows with thinking on)
own_count(path)             flagged of the kept answers, the left out by reason, the line of 18, the controls
"""
import collections
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import detect  # noqa: E402
import tables  # noqa: E402

ANSWERS, CONTROLS, LINE = 180, 62, 18   # the ranked set with two seeds; more than LINE answers left out: not decidable
REASONS = ("budget hit", "ended in the reasoning", "size unknown", "closed by the server")
SERVER_CLOSE = ("I have thought about this long enough; time to give my answer.",)   # Basalt


def reason(row):
    """Why an answer is left out, or None. A row without the field budget_hit was not asked with --thinking on."""
    if row["budget_hit"] is True:
        return REASONS[0]
    if row.get("ended_in_reasoning"):
        return REASONS[1]
    if row["budget_hit"] is None:
        return REASONS[2]
    if (row.get("reasoning") or "").rstrip().endswith(SERVER_CLOSE):
        return REASONS[3]
    return None


def rows_of(path, first=2):
    """The rows of a complete thinking-on file; ValueError names what is wrong with any other."""
    rows = detect.load([path], first)
    failed = [f"{r.get('id')} seed {r.get('seed')}" for r in rows if "error" in r]
    if failed:
        raise ValueError(f"{path}: {len(failed)} requests ended in an error ({', '.join(failed[:5])}); run them again")
    plain = [r for r in rows if "budget_hit" not in r]
    if plain:
        raise ValueError(f"{path}: {len(plain)} rows without the field budget_hit; not a file of --thinking on")
    n = sum(r["kind"] != "control" for r in rows)
    if (n, len(rows) - n) != (ANSWERS, CONTROLS):
        raise ValueError(f"{path}: {n} answers and {len(rows) - n} controls; the ranked set has {ANSWERS} and {CONTROLS}")
    return rows


def left_out(path, first=2):
    """{(lang, id, seed): reason} of the answers and of the controls."""
    ans, ctl = {}, {}
    for r in rows_of(path, first):
        why = reason(r)
        if why:
            (ctl if r["kind"] == "control" else ans)[(r["lang"], r["id"], r.get("seed"))] = why
    return ans, ctl


def _pair(base, row, gone, first):
    """pair_test on both files without the keys in gone; the cache of tables.py gets the filtered copies."""
    names = []
    for i, p in enumerate((base, row)):
        s = tables.score(p, first)
        name = f"think_pairs:{i}:{p}"
        tables._PAIR_CACHE[name] = dict(s, bad={k: v for k, v in s["bad"].items() if k not in gone},
                                        brk={k: v for k, v in s["brk"].items() if k not in gone})
        names.append(name)
    try:
        res = tables.pair_test(*names, first)
    finally:
        for name in names:
            tables._PAIR_CACHE.pop(name, None)
    res.pop("headline")   # it would be the count over the kept pairs, not the file's own
    res["left_out"] = dict(collections.Counter(gone.values()))
    return res


def on_against_twin(twin, on, first=2):
    return _pair(twin, on, left_out(on, first)[0], first)


def either(base, row, first=2):
    return _pair(base, row, {**left_out(row, first)[0], **left_out(base, first)[0]}, first)


def own_count(path, first=2):
    ans, ctl = left_out(path, first)
    s = tables.score(path, first)
    kept = {k: v for k, v in s["bad"].items() if k not in ans}
    passed = [r for r in rows_of(path, first) if r["kind"] == "control"
              and (r["lang"], r["id"], r.get("seed")) not in ctl]
    checks = [tables.check_control(r)[0] for r in passed]
    return dict(flagged=sum(kept.values()), kept=len(kept), answers=len(s["bad"]),
                left_out=dict(collections.Counter(ans.values())), decidable=len(ans) <= LINE,
                controls_ok=sum(c is True for c in checks), controls=sum(c is not None for c in checks),
                controls_left_out=dict(collections.Counter(ctl.values())))


def selftest():
    clean, leak = "Das Wetter ist heute schön und die Kinder spielen im Garten.", "Das Wetter ist 今天 schön und die Kinder spielen."

    def row(i, seed, text, hit=False, **kw):
        return dict(id=f"de_s{i}", lang="de", kind="short", seed=seed, prompt="Wie ist das Wetter?", text=text, variant="x",
                    sampling="t07", finish_reason="stop", budget_hit=hit, ended_in_reasoning=False, reasoning="r", **kw)

    def write(d, name, rows):
        p = os.path.join(d, name)
        with open(p, "w", encoding="utf8", newline="\n") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        return p

    def refused(path, word):
        try:
            own_count(path)
        except ValueError as e:
            assert word in str(e), e
            return
        raise AssertionError(f"not refused: {word}")
    ctl = [dict(row(i, s, clean), id=f"ctl_{i}", kind="control", check={}) for i in range(1, 32) for s in (1, 2)]
    with tempfile.TemporaryDirectory() as d:
        base = [row(i, s, clean) for i in range(1, 91) for s in (1, 2)]
        on = [row(i, s, leak if i <= 6 else clean) for i in range(1, 91) for s in (1, 2)]
        on[0]["budget_hit"] = True                                   # i=1, seed 1: a leak that must not count
        on[1].update(ended_in_reasoning=True, text="")               # i=1, seed 2: prompt 1 is gone altogether
        on[2]["budget_hit"] = None                                   # i=2, seed 1
        on[19]["reasoning"] = "x\n\n" + SERVER_CLOSE[0]              # i=10, seed 2, a clean one
        base2 = [dict(r) for r in base]
        base2[4]["budget_hit"] = True                                # i=3, seed 1, only the base row
        hits = [dict(r, budget_hit=k < 19) for k, r in enumerate(base)]
        b, o, b2 = (write(d, n, r + ctl) for n, r in (("b.jsonl", base), ("o.jsonl", on), ("b2.jsonl", base2)))
        before = tables.pair_test(b, o, 2)
        r = on_against_twin(b, o)
        assert r["n"] == 176 and r["left_out"] == {x: 1 for x in REASONS} and "headline" not in r, r
        assert (r["base_leaks"], r["row_leaks"], r["prompts_more"], r["prompts_fewer"]) == (0, 9, 5, 0), r
        assert on_against_twin(b2, o) == r                           # the twin's own field changes nothing
        e = either(b2, o)
        assert e["n"] == 175 and e["left_out"]["budget hit"] == 2 and e["row_leaks"] == 8, e
        c = own_count(o)
        assert (c["flagged"], c["kept"], c["answers"], c["decidable"]) == (9, 176, 180, True), c
        assert own_count(b)["left_out"] == {} and own_count(b)["kept"] == 180
        assert not own_count(write(d, "h19.jsonl", hits + ctl))["decidable"]          # 19 left out: over the line
        hits[18]["budget_hit"] = False
        assert own_count(write(d, "h18.jsonl", hits + ctl))["decidable"]              # 18: on the line
        ctl2 = [dict(ctl[0], budget_hit=True)] + ctl[1:]
        k = own_count(write(d, "c.jsonl", base + ctl2))
        assert k["controls_left_out"] == {"budget hit": 1} and k["controls"] == own_count(b)["controls"] - 1, k
        refused(write(d, "p.jsonl", [{k: v for k, v in x.items() if k != "budget_hit"} for x in base + ctl]), "without the field")
        refused(write(d, "s.jsonl", base[1:] + ctl), "179 answers")
        err = {k: base[0][k] for k in ("id", "lang", "kind", "seed", "prompt", "variant", "sampling")}
        refused(write(d, "e.jsonl", [dict(err, error="HTTP 500")] + base[1:] + ctl), "ended in an error")
        assert tables.pair_test(b, o, 2) == before                   # the cache of tables.py is not disturbed
    print("think_pairs: selftest passed")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        sys.exit(__doc__)
