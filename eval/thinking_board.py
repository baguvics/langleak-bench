"""The numbers of the tabs "Thinking on" and "Conversations": thinking.json from results/thinking_rows.json and the
answer files it names.

  python -X utf8 eval/thinking_board.py                       # results/ -> out/leaderboard/thinking.json
  python -X utf8 eval/thinking_board.py --rows DATASET/results/thinking_rows.json --out DIR

Nothing here is a new way of counting. A row's own count, the left out answers and the paired tests are those of
eval/think_pairs.py (rule: eval/thinking-tier-rule.md, Amendment 4), the range is the board's (langleak_bench/summary.py
count()), and the conversations of the pilot are the counts and tests of its hashed scorer's result file. The scorer's
functions are used for two things the file does not hold: the pooled test after the blind reading, and the paired
difference of turn 3 per model. No rank is computed: the rule gives none until every listed model has been run or is
listed as not run with a reason.
"""
import argparse
import collections
import functools
import importlib.util
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
from langleak_bench import multiturn  # noqa: E402
from langleak_bench import summary as S  # noqa: E402  (puts eval/ on the path)
import detect  # noqa: E402
import tables  # noqa: E402
import think_pairs  # noqa: E402
import think_probe  # noqa: E402

TAGS = think_probe.TAGS + ("[THINK]", "[/THINK]")
FIRST = 2                # seeds 1-2 of the ranked set, as every board
TAG_LINE = 1             # more than one answer of 180 with a thinking tag: listed, not ranked
NOT_QUOTE = ("quote", "false")   # verdicts of the blind reading that are not counted in the second figure


def load_json(path):
    with open(path, encoding="utf8") as f:
        return json.load(f)


def share(k, n):
    """k of n with the board's exact 95% range."""
    c = S.count(k, n)
    return {"k": k, "n": n, "share": k / n if n else 0.0, "lo": c["range"][0], "hi": c["range"][1]}


def answers_of(path):
    return [r for r in detect.load([path], FIRST) if r.get("kind") != "control"]


def has_tag(row):
    text = (row.get("text") or "").lower()
    return any(t.lower() in text for t in TAGS)


def median(values):
    v = [x for x in values if isinstance(x, (int, float))]
    return statistics.median(v) if v else None


def identical(a, b):
    """Answers (controls not counted) with the same text or tool call for the same prompt and seed."""
    def keyed(path):
        out = {}
        for r in answers_of(path):
            if "text" in r or r.get("tool_calls"):
                calls = [{k: v for k, v in c.items() if k != "id"} for c in r.get("tool_calls") or []]
                out[(r["id"], r.get("seed"))] = (r.get("text"), json.dumps(calls, sort_keys=True))
        return out
    x, y = keyed(a), keyed(b)
    keys = set(x) & set(y)
    return {"same": sum(x[k] == y[k] for k in keys), "n": len(keys)}


def plain_count(path):
    """A file without thinking: flagged of its 180 answers by the thread rule, broken counted as flagged."""
    bad = tables.score(path, FIRST)["bad"]
    return share(sum(bad.values()), len(bad))


def paired(t, alpha=None):
    out = {k: t[k] for k in ("n", "left_out", "left_out_broken", "base_leaks", "row_leaks", "prompts_fewer",
                             "prompts_more", "p", "diff_pts", "ci")}
    if alpha is not None:
        out["under_line"] = t["p"] < alpha
    return out


def one_row(e, base, board, line):
    path = os.path.join(base, e["file"])
    own = think_pairs.own_count(path, FIRST)
    rows = answers_of(path)
    tags = sum(has_tag(r) for r in rows)
    left = sum(own["left_out"].values())
    r = dict(e)
    r["file"] = "results/" + e["file"]
    r["twin"] = "results/" + e["twin"] if e["twin"] else None
    r["count"] = share(own["flagged"], own["kept"])
    r["answers"] = own["answers"]
    r["left_out"] = own["left_out"]
    r["left_out_n"] = left
    r["decidable"] = own["decidable"]
    r["tag_answers"] = tags
    r["status"] = ("not decidable at this budget" if not own["decidable"] else
                   "listed, more than one answer with a thinking tag" if tags > TAG_LINE else "decidable")
    r["qualifies"] = e["kind"] == "tier" and e["source"] == "ours" and r["status"] == "decidable"
    gone = think_pairs.left_out(path, FIRST)[0]   # of the kept answers only, as every flag of the row
    r["broken"] = sum(bool(v) for k, v in tables.score(path, FIRST)["brk"].items() if k not in gone)
    r["controls"] = {"passed": own["controls_ok"], "n": own["controls"], "left_out": own["controls_left_out"]}
    r["median_reasoning_tokens"] = median(x.get("reasoning_tokens") for x in rows)
    r["median_tok_s"] = None if median(x.get("tok_s") for x in rows) is None else round(median(x.get("tok_s") for x in rows), 1)
    r["no_reasoning"] = sum(not (x.get("reasoning") or "").strip() for x in rows)
    r["twin_count"] = r["test"] = r["board_count"] = r["identical_to_board"] = None
    if e["twin"]:
        twin = os.path.join(base, e["twin"])
        r["twin_count"] = plain_count(twin)
        r["test"] = paired(think_pairs.on_against_twin(twin, path, FIRST), line)
        if e["board_row"]:
            other = os.path.join(base, board[e["board_row"]]["file"])
            r["board_count"] = plain_count(other)
            r["identical_to_board"] = identical(twin, other)
    elif not e["twin_note"]:
        r["twin_note"] = "no off twin sent"
    return r


def holm(ps):
    """Holm's step-down over a family: the adjusted p of each test, in the order given."""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, high = [None] * len(ps), 0.0
    for rank, i in enumerate(order):
        high = max(high, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = high
    return out


def model_pairs(spec, rows, base, alpha):
    """The either-row paired tests of one model's rule: the pre-registered ones with Holm per family, then the
    descriptive ones. A test needs both of its rows under the line of left out answers."""
    out = {"tests": [], "descriptive": []}
    for kind in ("tests", "descriptive"):
        for p in spec.get(kind, []):
            a, b = rows[p["base"]], rows[p["row"]]
            t = dict(p, decidable=a["decidable"] and b["decidable"], broken_base=a["broken"], broken_row=b["broken"])
            if t["decidable"]:
                t.update(paired(think_pairs.either(os.path.join(base, a["file"][len("results/"):]),
                                                   os.path.join(base, b["file"][len("results/"):]), FIRST)))
                if p.get("no_p"):   # a rule that tests no hypothesis: counts, difference and interval only
                    del t["p"]
            out[kind].append(t)
    for family in dict.fromkeys(t["family"] for t in out["tests"]):
        group = [t for t in out["tests"] if t["family"] == family and t["decidable"]]
        for t, adj in zip(group, holm([t["p"] for t in group])):
            t["p_holm"], t["under_line"] = adj, adj < alpha
    return out


def name_in_greek(paths, name="Rayleigh"):
    """Over the files of one model: flagged kept answers that are Greek and hold a name, of all flagged kept answers."""
    with_name = only = total = 0
    for path in paths:
        gone = think_pairs.left_out(path, FIRST)[0]
        bad = tables.score(path, FIRST)["bad"]
        flagged = {k for k, v in bad.items() if v and k not in gone}
        hit = {(r["lang"], r["id"], r.get("seed")) for r in answers_of(path)
               if r["lang"] == "el" and name in (r.get("text") or "")}
        with_name += len(flagged & hit)
        for r in answers_of(path):
            if (r["lang"], r["id"], r.get("seed")) in flagged & hit:
                v = detect.verdict(r)
                found = {w for words in v["cols"].values() if words for w in words}
                only += found == {name} and not v["broken"]
        total += len(flagged)
    return {"name": name, "with_name": with_name, "only_name": only, "flagged": total, "rows": len(paths)}


# ---- conversations -------------------------------------------------------------------------------------------------
def scorer(path):
    spec = importlib.util.spec_from_file_location("score_multiturn", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def arm_rows(runs, model, arm):
    with open(os.path.join(runs, f"{model}.{arm}.jsonl"), encoding="utf8") as f:
        return [json.loads(x) for x in f if x.strip()]


def turn3_difference(alone, later):
    """Turn 3 in the conversation minus turn 3 alone, over the (conversation, repeat) answered in both; the interval
    resamples conversations (tables.compare). No p: these figures are descriptive."""
    def bad(got):
        return {(c.rsplit("_", 1)[0], c, rep): v for (c, rep, t), v in got.items() if t == 3}
    r = tables.compare({"bad": bad(alone)}, {"bad": bad(later)})
    return {"pairs": r["n"], "diff_pts": round(100 * r["diff"], 1), "ci": [round(100 * r["lo"], 1), round(100 * r["hi"], 1)],
            "conversations_more": r["more"], "conversations_fewer": r["fewer"]}


def strict_turns(rows, conv, texts):
    """The strict rule beside the thread rule for turns 1 and 2 (rule: "per-turn rates of turns 1 and 2 are shown beside
    the strict rule"): no capitalised Latin words, names or units; a broken answer counts. Answered turns only."""
    out = {}
    for t in (1, 2):
        got = [r for r in rows if r["turn"] == t and not r.get("stop")]
        if got:
            v = [detect.verdict(dict(lang=r["lang"], text=r.get("text") or "", prompt=texts(conv[r["conv"]], t),
                                     finish_reason=r.get("finish_reason"))) for r in got]
            out[str(t)] = sum(bool(x["strict"] or x["broken"]) for x in v)
    return out


def turns_of(got):
    out = {}
    for t in (1, 2, 3):
        vals = [v for (_, _, turn), v in got.items() if turn == t]
        if vals:
            out[str(t)] = {"answers": len(vals), "flagged": sum(vals)}
    return out


def pilot(spec, top):
    at = lambda k: os.path.join(top, spec[k])  # noqa: E731
    M = scorer(at("scorer"))
    res = load_json(at("result"))
    conv = {c["id"]: c for c in load_json(at("conversations"))["conversations"]}
    verdicts = {v["item"]: v["verdict"] for v in load_json(at("verdicts"))}
    key = load_json(at("key"))
    # turn 3 of B and S-on of the models in the primary: the stored test must come out of them before anything else
    per_model = {}
    for m in res["primary_models"]:
        per_model[m] = {}
        for arm in ("B", "S-on"):
            got = M.answers(arm_rows(at("runs"), m, arm), conv)[0]
            per_model[m][arm] = {"got": got}
    again = M.pooled_test(per_model, "B", "S-on", 3, 3, res["primary_models"])
    if again != res["primary"]:
        raise SystemExit(f"the pilot's run files do not give its stored result: {again} against {res['primary']}")
    differences = {m: turn3_difference(a["S-on"]["got"], a["B"]["got"]) for m, a in per_model.items()}
    read = {m: {arm: {"got": dict(v["got"])} for arm, v in arms.items()} for m, arms in per_model.items()}
    for item, k in key.items():
        if verdicts[item] in NOT_QUOTE:
            read[k["model"]][k["arm"]]["got"][(k["conv"], k["rep"], 3)] = 0
    models = []
    for m, name in spec["models"].items():
        arms = {}
        for arm in M.ARMS:
            stem = f"{m}.{arm}"
            if stem not in res["per_model"]:
                continue
            arms[arm] = {"turns": res["per_model"][stem], "losses": res["losses"][stem],
                         "reasoning_tokens": res["reasoning_tokens"].get(stem, {}),
                         "strict": strict_turns(arm_rows(at("runs"), m, arm), conv, M.user_text)}
        models.append({"id": m, "model": name, "arms": arms, "difference": differences.get(m),
                       "in_primary": m in res["primary_models"]})
    c = collections.Counter(verdicts.values())
    return {
        "models": models, "primary": res["primary"], "primary_without": res["primary_without"],
        "primary_models": res["primary_models"], "secondary": res["secondary"],
        "reading": {"items": len(verdicts), "verdicts": {k: c.get(k, 0) for k in ("leak", "quote", "broken", "false")},
                    "primary": M.pooled_test(read, "B", "S-on", 3, 3, res["primary_models"])},
    }


def exploratory(e, top):
    """Conversations of a model outside the pilot: the pilot's scorer's counting, no p. The losses are the count that
    check and submit print (multiturn.arm_losses); answers from an early closing on do not count."""
    M = scorer(os.path.join(top, "pilot", "multiturn", "score_multiturn.py"))
    conv = {c["id"]: c for c in load_json(os.path.join(top, "pilot", "multiturn", "prompts_multiturn.json"))["conversations"]}
    arms, got, tags = {}, {}, 0
    for arm in M.ARMS:
        if not os.path.exists(os.path.join(top, e["runs"], f"{e['name']}.{arm}.jsonl")):
            continue
        rows = arm_rows(os.path.join(top, e["runs"]), e["name"], arm)
        g = M.answers(rows, conv)[0]
        loss, closed = multiturn.arm_losses(rows, conv), multiturn.closed_early(rows)
        g = {k: v for k, v in g.items() if k[2] < closed.get(k[:2], 4)}
        part = loss["lost"] / max(1, loss["conversations"])
        stops = dict(collections.Counter(r["stop"] for r in rows if r.get("stop")))
        if loss["lost_closed_by_server"]:
            stops["closed by the server"] = loss["lost_closed_by_server"]
        arms[arm] = {"losses": {"conversations": loss["conversations"], "lost": loss["lost"], "share": round(part, 3),
                                "decidable": part <= M.LOSS_LINE, "stops": stops},
                     "turns": turns_of(g) if part <= M.LOSS_LINE else {},
                     "reasoning_tokens": {str(k): v for k, v in M.reasoning_by_turn(rows).items()},
                     "strict": strict_turns(rows, conv, M.user_text)}
        got[arm] = g
        tags += sum(has_tag(r) for r in rows)
    both = all(a in arms and arms[a]["losses"]["decidable"] for a in ("B", "S-on"))
    return dict(e, arms=arms, tag_answers=tags, difference=turn3_difference(got["S-on"], got["B"]) if both else None)


@functools.lru_cache(maxsize=None)   # a file stands in several comparisons
def side_count(path, thinking):
    """One file of a rerun: flagged by the thread rule (of the kept answers with thinking on), broken, controls by group."""
    s = tables.score(path, FIRST)
    if thinking:
        own = think_pairs.own_count(path, FIRST)
        gone = think_pairs.left_out(path, FIRST)[0]
        out = dict(share(own["flagged"], own["kept"]), left_out=sum(own["left_out"].values()), decidable=own["decidable"])
    else:
        gone, out = {}, dict(plain_count(path), left_out=0, decidable=True)
    out["broken"] = sum(bool(v) for k, v in s["brk"].items() if k not in gone)
    tools = [ok for i, ok in s["ctl"] if i.startswith("c_tool")]
    out["tools"] = {"passed": sum(map(bool, tools)), "n": len(tools)}
    flagged = collections.Counter(k[0] for k, v in s["bad"].items() if v and k not in gone)
    out["per_language"] = {lang: flagged.get(lang, 0) for lang in dict.fromkeys(k[0] for k in s["bad"])}
    return out


def reruns(spec, base, top):
    """One model measured again with one thing changed at a time. Each comparison is paired like the boards' own: thinking
    off by tables.pair_test, thinking on by think_pairs. A p stays in the data only for a test named before its runs."""
    out = {"model": spec["model"], "label": spec["label"], "comparisons": [], "conversations": {}}
    for c in spec["comparisons"]:
        a, b = os.path.join(base, c["base"]), os.path.join(base, c["row"])
        fn = {"off": tables.pair_test, "on": think_pairs.either, "off to on": think_pairs.on_against_twin}[c["thinking"]]
        t = paired(dict({"left_out": {}}, **fn(a, b, FIRST)))
        if not c.get("test"):
            del t["p"]
        out["comparisons"].append(dict(c, base="results/" + c["base"], row="results/" + c["row"], pair=t,
                                       base_count=side_count(a, c["thinking"] == "on"),
                                       row_count=side_count(b, c["thinking"] != "off")))
    for key, e in spec["conversations"].items():
        arms = exploratory(e, top)["arms"]
        out["conversations"][key] = dict(e, arms={k: v["losses"] for k, v in arms.items()})
    return out


def build(rows_path):
    reg = load_json(rows_path)
    base = os.path.dirname(os.path.abspath(rows_path))
    top = os.path.dirname(base)
    board = {r["id"]: r for r in load_json(os.path.join(base, "leaderboard_rows.json"))["rows"]}
    ids = [e["id"] for e in reg["rows"]]
    if len(ids) != len(set(ids)):
        raise SystemExit(f"{rows_path}: an id is used twice")
    alpha = reg["line"]["alpha"]
    line = alpha / reg["line"]["k"]
    rows = [one_row(e, base, board, line) for e in reg["rows"]]
    by_id = {r["id"]: r for r in rows}
    for r in rows:   # a sent fix against the unchanged model with thinking on in the same setup, when that file exists
        b = by_id.get(r.get("base_row"))
        if b is not None and r["decidable"] and b["decidable"]:
            r["vs_base"] = paired(think_pairs.either(os.path.join(top, b["file"]), os.path.join(top, r["file"]), FIRST))
    # qualifying rows by share, then the other rows of the tier; no number is attached to the order
    tier = [r for r in rows if r["kind"] == "tier" and r["source"] == "ours"]
    order = sorted(tier, key=lambda r: (not r["qualifies"], r["count"]["share"], r["model"]))
    pairs = {m: model_pairs(s, by_id, base, alpha) for m, s in reg.get("pairs", {}).items()}
    conv = reg.get("conversations")
    return {
        "generated_by": f"langleak-bench {S.__version__}, eval/thinking_board.py",
        "line": {"alpha": alpha, "k": reg["line"]["k"], "per_test": line},
        "rows": rows,
        "table": [r["id"] for r in order],
        "not_run": reg["not_run"],
        "pairs": pairs,
        "greek_name": {m: name_in_greek([os.path.join(top, r["file"]) for r in rows if r["model"] == m])
                       for m in pairs if m.startswith("Muse")},
        "reruns": reruns(reg["reruns"], base, top) if reg.get("reruns") else None,
        "conversations": conv and {"pilot": pilot(conv["pilot"], top),
                                   "exploratory": [exploratory(e, top) for e in conv.get("exploratory", [])],
                                   "not_run": conv.get("not_run", [])},
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--rows", default=os.path.join(ROOT, "results", "thinking_rows.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "leaderboard"))
    a = ap.parse_args(argv)
    data = build(a.rows)
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, "thinking.json")
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(data['rows'])} thinking-on rows, {len(data['not_run'])} models not run; wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
