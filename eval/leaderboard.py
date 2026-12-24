"""Build the leaderboard: leaderboard.json and leaderboard.csv from the result files and results/leaderboard_rows.json.

  python -X utf8 eval/leaderboard.py                       # results/ -> out/leaderboard/
  python -X utf8 eval/leaderboard.py --rows DATASET/leaderboard_rows.json --out DIR

A row is a configuration: model, weights (official, an adapter loaded at run time, an adapter merged into the
weights, or weights modified by someone else), quant, engine, thinking, sampling, bench version and tier. The
configuration comes from the rows file; every number comes from langleak_bench/summary.py (summarise(), which
calls eval/tables.py score() and check_control()), so a number here is the number `langleak-bench score` prints for
the same file and the same seeds. Nothing is scored here.

The shared slice. Every row is scored at the ranked tier (seeds 1-2 of the main set: 180 answers and 62 control
requests), whatever more the file holds, so all rows of a board are counted on the same requests. A file with six
seeds also gets its full-tier numbers ("full"), shown as a precision column and never mixed into the ranks.

Ranks are ranges. Rows are ordered by one column (--order-by, default the second, + foreign words, as in the table
across models). Development rows (the detector's rules were tuned on them) are shown after the ranked rows, without a
rank. The rank of a row is "a-b": a = 1 + the rows whose 95% range lies wholly below this row's range, b = the
number of rows minus the rows whose range lies wholly above it. Rows whose ranges overlap share ranks. The ranges
are the exact binomial ranges of summary.py, which take the answers as independent, so they are on the narrow side
and the bands at least this wide.

Boards (lists of row ids in leaderboard.json):
  main       one row per model in its reference configuration: official weights, llama.cpp, thinking off;
             standard sampling when there is such a row, else the llama.cpp sampling fields
  fixes_author  per model: the fixes of the benchmark's author (field author_row), without ranks, in the order of
             the column; they are never ranked against other people's fixes
  fixes      per model: its stock rows and every adapter or merged row of other people, each fix with the stock row of the same
             engine and sampling next to it (field "stock_row")
  setups     per model: rows sent by others on another setup (field "setup_group": one server, engine version, quant
             and sampling), grouped by setup, each group led by its own unchanged row (the fix rows name it in
             "base_row"). Not ranked: each fix carries "vs_base", the paired test against its own base (eval/tables.py
             pair_test); a fix whose base has not been sent is "base pending". These rows are on no other board and
             are never a stock row of another fix. When a group gets a ranking of its own: SUBMITTING.md, "Fixes on
             another setup".
  engines    per model: the same weights and sampling on more than one engine (usual drafter only)
  sampling   per model: one configuration with more than one sampling policy
  drafters   per model: one configuration with more than one speculative-decoding setting
  quants     per model: official weights on one engine at more than one quant
Each comparison board varies one field and holds the others; its entries carry a group number.
  variants   weights modified by someone else (rows with "board": false are on no board, so it is empty while all are); the Space hides it until it is switched on
Fix rows (an adapter, a merged adapter, modified weights) carry "tuned_on_public_prompts" as the submitter declared it
(yes / no / unknown; "unknown" when not declared; rows we ran of other people's fixes are unknown unless their author
says) and "marks": five counts from the answers against a stock row of the
same model, printed when they move past what the answers of an unchanged model move between seeds (eval/marks.py). A
mark asks a reader to read the answers; it is not a score, changes no rank and does not say the fix was made to game
the benchmark. In the CSV an empty "marks" with "marks_against" filled means: compared, nothing past the limits. "quality" (optional, from the submitter or the maintainer):
top-1 agreement and mean KL against the unchanged model (eval/kl_agree.py) and the share of code answers that parse.
Rows that are not comparable with the current benchmark (another prompt set or detector, a partial run) are in
"rows" with "comparable": false and on no board.
"""
import argparse
import csv
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from langleak_bench import summary as S  # noqa: E402  (puts eval/ on the path)
import marks as M  # noqa: E402

COLUMNS = ("script", "words", "thread")
COLUMN_NAMES = {"script": "script-level or broken", "words": "+ foreign words", "thread": "thread rule"}
SHARED_TIER = "ranked"
REFERENCE = {"weights": "official", "engine": "llama.cpp", "thinking": "off"}
TIER_BUDGET = 8192   # the reasoning budget of the thinking-on tier (rule of 0.5.0); rows of another budget: no tab
SAMPLING_PREFERENCE = ("standard", "llama")
LANG_NAMES = {"ru": "Russian", "uk": "Ukrainian", "de": "German", "fr": "French", "es": "Spanish", "hu": "Hungarian",
              "el": "Greek", "ar": "Arabic", "he": "Hebrew", "hi": "Hindi", "th": "Thai", "ko": "Korean",
              "ja": "Japanese", "zh": "Chinese (Simplified)", "zh-Hant": "Chinese (Traditional)"}
COMPARABLE = ("same", "same requests", "same prompts and detector")
FIX_WEIGHTS = ("lora", "merged", "modified")
SETUP = ("quant", "drafter", "sampling", "thinking")   # with the engine family: the same setup gets the narrow limits
UNKNOWN = (None, "", "not recorded")


def same_field(a, b, k):
    """A field that is missing or "not recorded" on either side is not a match."""
    return a.get(k) not in UNKNOWN and b.get(k) not in UNKNOWN and str(a.get(k)) == str(b.get(k))


def mark_rows(rows, base):
    """Marks of every comparable fix row against a stock row of the same model (eval/marks.py): the stock row of the
    same engine family, quant, drafter, sampling and thinking when there is one (narrow limits), else of the same engine family
    and sampling (wide limits, and the mark says so). Counts are taken from the answer files; nothing is run."""
    cache = {}

    def counts(r):
        if r["id"] not in cache:
            cache[r["id"]] = M.counts(os.path.join(base, r["file"]))
        return cache[r["id"]]
    # rows of a setup group are compared with their own base only, and are never the stock row of another fix
    stock = [r for r in rows if r.get("weights") == "official" and r["comparable"] and not r.get("setup_group")]
    by_id = {r["id"]: r for r in rows}
    for r in rows:
        if r.get("weights") not in FIX_WEIGHTS or not r["comparable"]:
            continue
        if r.get("setup_group"):
            b = by_id.get(r.get("base_row"))
            if b is None or not b["comparable"]:
                continue   # base pending: no marks
            f, s_ = counts(r), counts(b)
            slim = lambda c: {k: v for k, v in c.items() if k not in ("caps_keys", "flagged")}  # noqa: E731
            r["marks"] = {"stock_row": b["id"], "same_setup": True, "fix": slim(f), "stock": slim(s_),
                          "marks": M.compare(f, s_, True)}
            continue
        cand = [s for s in stock if s["model"] == r["model"] and engine_family(s) == engine_family(r)
                and s.get("sampling") == r.get("sampling")]
        same = [s for s in cand if all(same_field(s, r, k) for k in SETUP)]
        # the closest stock row: most setup fields shared, then a row that may be a reference ("reference" is not false:
        # a 3-bit or 2-bit row is not the stock row of a build at 4 bits), then the most seeds
        pick = max(same or cand, key=lambda s: (sum(same_field(s, r, k) for k in SETUP), s.get("reference", True),
                                                 s.get("source") != "outside", s["seeds_in_file"], s["id"]), default=None)
        if pick is None:
            continue
        f, s_ = counts(r), counts(pick)
        slim = lambda c: {k: v for k, v in c.items() if k not in ("caps_keys", "flagged")}  # noqa: E731
        r["marks"] = {"stock_row": pick["id"], "same_setup": bool(same), "fix": slim(f), "stock": slim(s_),
                      "marks": M.compare(f, s_, bool(same))}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_meta(path):
    meta = os.path.splitext(path)[0] + ".meta.json"
    if not os.path.exists(meta):
        return None
    with open(meta, encoding="utf8") as f:
        return json.load(f)


def counts(summ):
    """The three columns, controls, cut answers and the rate per 1,000 words of one summary."""
    cols = {}
    for c in COLUMNS:
        v = summ["columns"][c]
        cols[c] = None if v is None else {"k": v["k"], "n": v["n"], "lo": v["range"][0], "hi": v["range"][1]}
    ctl = {g: dict(v) for g, v in summ["controls"].items()}
    cut = sum(v["cut"] for k, v in summ["cut"].items() if k != "control")
    return {
        "answers": summ["answers"],
        "columns": cols,
        "controls": ctl,
        "controls_passed": sum(v["passed"] for v in ctl.values()),
        "controls_n": sum(v["n"] for v in ctl.values()),
        "controls_na": sum(v["na"] for v in ctl.values()),
        "broken": summ.get("broken"),
        "cut": cut,
        "cut_controls": (summ["cut"].get("control") or {}).get("cut", 0),
        "per_language": summ["per_language"],
        "per_1k_words": summ["per_1k_words"],
    }


def score_row(entry, base, models, P, prompts_path):
    path = os.path.normpath(os.path.join(base, entry["file"]))
    meta = load_meta(path)
    no_tools = bool(meta and meta.get("no_tools"))
    runs = (meta or {}).get("runs")
    row = dict(models.get(entry["model"], {}))
    row.update({k: v for k, v in entry.items()})
    row.setdefault("status", "ranked")
    row.setdefault("picked_on_main_set", False)
    if row.get("weights") in FIX_WEIGHTS:
        # declared by the submitter; a fix row that does not say is shown as "unknown", never as "no"
        if row["picked_on_main_set"]:
            row["tuned_on_public_prompts"] = "yes"
        row.setdefault("tuned_on_public_prompts", "unknown")
    row.setdefault("drafter", "not recorded")
    row["drafter_default"] = row["drafter"] == models.get(entry["model"], {}).get("drafter")
    row["hidden"] = row.get("weights") == "modified"
    row["on_boards"] = entry.get("board", True)
    row["parallel"] = ((runs or [{}])[-1] or {}).get("parallel") or None
    summ = S.summarise(path, P, prompts_path, SHARED_TIER, no_tools, runs)
    row["file"] = entry["file"].replace("\\", "/")
    row["sha256"] = sha256(path)
    # a stamp-2 row carries no version number: the version of the command that ran it (run record), else of check
    row["bench_version"] = (summ["bench_version"] or
                            next((r.get("tool", "").split()[-1] for r in reversed(runs or []) if isinstance(r, dict)
                                  and str(r.get("tool", "")).startswith("langleak-bench ")), None) or
                            (meta or {}).get("bench_version") or "stamp 2")
    row["stamp"] = summ["stamp"]
    row["same_benchmark"] = summ["same_benchmark"]
    # a thinking-on row (0.5.0 tier) is asked another way: never comparable with the boards' rows; the tier takes
    # only rows of the tier's budget (TIER_BUDGET), on their own tab
    budget = summ.get("thinking_budget")
    row["comparable"] = (summ["same_benchmark"] in COMPARABLE and summ["complete"] and summ["set"] == "main15"
                         and budget is None)
    if budget is not None:   # the keys exist on thinking-on rows only, so no earlier row changes
        row["thinking_budget"] = budget
        row["thinking_tier"] = (budget == TIER_BUDGET and summ["same_benchmark"] in COMPARABLE
                                and summ["complete"] and summ["set"] == "main15")
    row["complete"] = summ["complete"]
    row["seeds_in_file"] = summ["seeds_in_file"]
    row["tier"] = S.tier_of(summ["seeds_in_file"])
    row["no_tools"] = no_tools
    row["server_recorded"] = (summ.get("server") or {}).get("kind")
    row["engine_version"] = (summ.get("server") or {}).get("version") or row.get("engine_version")
    row["thinking_recorded"] = summ["thinking"]["state"]
    row["sampling_sent"] = summ["sampling_sent"]
    row["ranked"] = counts(summ)
    row["full"] = None
    if summ["seeds_in_file"] >= S.TIERS["full"]:
        row["full"] = counts(S.summarise(path, P, prompts_path, "full", no_tools, runs))
    return row


def rate(row, col, tier="ranked"):
    c = row[tier]["columns"][col]
    return c["k"] / c["n"] if c and c["n"] else float("nan")


def rank_ranges(rows, col):
    """Rows in order of the column (then the next columns) with their rank range "a-b" (see the module text).
    Only rows with status "ranked" get a rank; development rows follow them in the same order with rank "" and are
    not counted in anyone's rank."""
    def key(r):
        return tuple(rate(r, c) for c in COLUMNS[COLUMNS.index(col):] + COLUMNS[:COLUMNS.index(col)]) + (r["id"],)
    ordered = sorted([r for r in rows if r.get("status", "ranked") == "ranked"], key=key)
    out = []
    for r in ordered:
        lo, hi = r["ranked"]["columns"][col]["lo"], r["ranked"]["columns"][col]["hi"]
        better = sum(1 for o in ordered if o is not r and o["ranked"]["columns"][col]["hi"] < lo)
        worse = sum(1 for o in ordered if o is not r and o["ranked"]["columns"][col]["lo"] > hi)
        a, b = 1 + better, len(ordered) - worse
        out.append({"id": r["id"], "rank": f"{a}" if a == b else f"{a}-{b}", "rank_best": a, "rank_worst": b})
    for r in sorted([r for r in rows if r.get("status", "ranked") != "ranked"], key=key):
        out.append({"id": r["id"], "rank": "", "rank_best": None, "rank_worst": None})
    return out


def reference_row(rows):
    """The reference configuration of one model, or None: the model's usual drafter before other drafter settings.
    A row with "reference": false (a lower quant of the same repository, a pair row, a fresh reference row) is never
    picked; the rows of one model are otherwise told apart by id only."""
    cand = [r for r in rows if all(r.get(k) == v for k, v in REFERENCE.items()) and r.get("reference", True)]
    for s in SAMPLING_PREFERENCE:
        pick = [r for r in cand if r.get("sampling") == s]
        if pick:
            return max(pick, key=lambda r: (r["drafter_default"], r["seeds_in_file"], r["id"]))
    return None


def engine_family(r):
    return r["engine"].split(" ")[0]


def vary(rows, dim, hold):
    """Comparison boards: rows grouped by the fields in hold, groups kept where dim takes more than one value.
    Each entry carries its group number, so a table can draw the groups apart."""
    groups = {}
    for r in rows:
        groups.setdefault(tuple(str(r.get(h)) for h in hold), []).append(r)
    out = []
    for g in groups.values():
        if len({str(dim(x)) for x in g}) > 1:
            n = len({e["group"] for e in out})
            out += [{"id": r["id"], "group": n} for r in sorted(g, key=lambda r: (str(dim(r)), r["id"]))]
    return out


def boards(rows, col):
    shown = [r for r in rows if r["comparable"] and not r["hidden"] and r["on_boards"]]
    # rows of a setup group leave the pool before any rank or comparison board is made (see the module text)
    grouped = [r for r in shown if r.get("setup_group")]
    shown = [r for r in shown if not r.get("setup_group")]
    by_model = {}
    for r in shown:
        by_model.setdefault(r["model"], []).append(r)
    out = {"main": [], "fixes": {}, "fixes_author": {}, "engines": {}, "sampling": {}, "drafters": {}, "quants": {},
           "variants": []}
    refs = [reference_row(rs) for rs in by_model.values()]
    out["main"] = rank_ranges([r for r in refs if r], col)
    for model, rs in by_model.items():
        stock = [r for r in rs if r["weights"] == "official"]
        fixed = [r for r in rs if r["weights"] in ("lora", "merged")]
        if fixed:
            for r in fixed:
                same = [s for s in stock if engine_family(s) == engine_family(r) and s["sampling"] == r["sampling"]]
                r["stock_row"] = max(same, key=lambda s: (s["drafter_default"], s["seeds_in_file"]))["id"] if same else None
            # the author's own fixes are not ranked against other people's: a block of their own, no rank
            mine = [r for r in fixed if r.get("author_row")]
            others = [r for r in fixed if not r.get("author_row")]
            paired = {r["stock_row"] for r in others}   # the stock rows the fixes are compared with
            if others:
                out["fixes"][model] = rank_ranges([r for r in stock if r["id"] in paired] + others, col)
            if mine:
                key = lambda r: (r["ranked"]["columns"][col]["k"] if r.get("ranked") else 999, r["id"])
                out["fixes_author"][model] = [{"id": r["id"]} for r in sorted(mine, key=key)]
        # one field varies, the others are held: engine (the merged fix counts as one configuration across engines
        # even when an engine needs another storage type; rows with a non-default drafter are left out)
        # the author's own fixes are on no comparison board either (they would compare engines on a pair that differs
        # in storage type too): engine, sampling and drafter comparisons use other rows only
        rs = [r for r in rs if not r.get("author_row")]
        usual = [r for r in rs if r["drafter_default"] or r["drafter"] == "not recorded"]
        for r in rs:   # the quant of the model file; a merged fix may store its own tensors in another type
            r["base_quant"] = (r.get("quant") or "").split(" ")[0]
        boards_of = {
            "engines": vary(usual, engine_family, ("weights", "sampling", "base_quant")),
            "sampling": vary(rs, lambda r: r["sampling"], ("weights", "fix", "engine", "drafter", "quant")),
            "drafters": vary(rs, lambda r: r["drafter"], ("weights", "fix", "engine", "sampling", "quant")),
            # the drafter is not held here: rented runs do not record it; the labels name it where it is known
            # (a row without speculation stays in, so the ladder shows that setting next to the default drafter)
            "quants": vary([r for r in stock if r in usual or r["drafter"] == "none"], lambda r: r["quant"],
                           ("engine", "sampling")),
        }
        for name, entries in boards_of.items():
            if entries:
                out[name][model] = entries
    out["variants"] = rank_ranges([r for r in rows if r["comparable"] and r["hidden"] and r["on_boards"]], col)
    # other setups: per model, per group; the base first, then the fixes in the order of the column; no rank
    out["setups"] = {}
    for r in sorted(grouped, key=lambda r: (r["model"], r["setup_group"])):
        groups = out["setups"].setdefault(r["model"], [])
        if not groups or groups[-1]["group"] != r["setup_group"]:
            groups.append({"group": r["setup_group"], "base": None, "rows": []})
        groups[-1]["rows"].append(r)
    for groups in out["setups"].values():
        for g in groups:
            members = g["rows"]
            ids = {m["id"] for m in members}
            bases = {m.get("base_row") for m in members if m.get("base_row") in ids}
            base = next((m for m in members if m["id"] in bases), None)
            g["base"] = base["id"] if base else None
            fixes = sorted([m for m in members if m is not base],
                           key=lambda m: (rate(m, col), m["id"]))
            g["rows"] = [{"id": m["id"]} for m in ([base] if base else []) + fixes]
    return out


def flat(row):
    """One CSV line."""
    rk = row["ranked"]
    d = {k: row.get(k) for k in ("id", "model", "family", "params_total_b", "params_active_b", "config", "weights", "fix",
                                 "quant", "engine", "engine_version", "drafter", "thinking", "sampling", "bench_version", "stamp",
                                 "tier", "seeds_in_file", "status", "picked_on_main_set", "tuned_on_public_prompts", "author_row",
                                 "comparable", "hidden")}
    mk = row.get("marks")
    not_compared = bool(mk) and str(mk["marks"].get("note", "")).startswith("not compared")
    d["marks"] = (mk["marks"]["note"] if not_compared else
                  "; ".join(v for k, v in mk["marks"].items() if k != "note")) if mk else None
    d["marks_against"] = (mk["stock_row"] + ("" if mk["same_setup"] else " (another setup)")) if mk and not not_compared else None
    q = row.get("quality") or {}
    d["kl_top1"], d["kl_mean"], d["code_pass"] = q.get("top1_agreement"), q.get("kl_mean"), q.get("code_pass")
    for c in COLUMNS:
        v = rk["columns"][c]
        d[f"{c}_k"], d[f"{c}_n"] = (v["k"], v["n"]) if v else (None, None)
        d[f"{c}_lo"], d[f"{c}_hi"] = (v["lo"], v["hi"]) if v else (None, None)
    d["controls"] = f"{rk['controls_passed']}/{rk['controls_n']}" + (f" ({rk['controls_na']} n/a)" if rk["controls_na"] else "")
    d["cut"] = rk["cut"]
    d["per_1k_words"] = rk["per_1k_words"]
    if row["full"]:
        f = row["full"]["columns"]
        d["full_script"] = f"{f['script']['k']}/{f['script']['n']}"
        d["full_words"] = f"{f['words']['k']}/{f['words']['n']}" if f["words"] else None
    for lang in LANG_NAMES:
        p = rk["per_language"].get(lang)
        # words_lang_xx, not words_xx: until 0.4.4 the Hindi count was written over words_hi, the upper end of the range
        d[f"words_lang_{lang}"] = f"{p['words']}/{p['n']}" if p else None
    d["file"] = row["file"]
    d["sha256"] = row["sha256"]
    # new columns go last (0.4.4): rows sent on another setup
    vb = row.get("vs_base")
    d["setup_group"] = row.get("setup_group")
    d["base_row"] = row.get("base_row")
    d["vs_base_pts"] = vb["diff_pts"] if vb else None
    d["vs_base_ci"] = f"{vb['ci'][0]} to {vb['ci'][1]}" if vb else None
    d["vs_base_prompts"] = f"{vb['prompts_fewer']} fewer, {vb['prompts_more']} more" if vb else None
    d["vs_base_p"] = vb["p"] if vb else None
    return d


def identical(a, b):
    """{"same": answers with the same text (or the same tool call, its random id left out) for the same request,
    "n": requests in both}."""
    def answers(path):
        out = {}
        for r in S.read_rows(path):
            if "text" in r or r.get("tool_calls"):
                calls = [{k: v for k, v in c.items() if k != "id"} for c in r.get("tool_calls") or []]
                out[(r["id"], r.get("seed"))] = (r.get("text"), json.dumps(calls, sort_keys=True))
        return out
    x, y = answers(a), answers(b)
    keys = set(x) & set(y)
    return {"same": sum(x[k] == y[k] for k in keys), "n": len(keys)}


def build(rows_path, order_by="words"):
    with open(rows_path, encoding="utf8") as f:
        reg = json.load(f)
    base = os.path.dirname(os.path.abspath(rows_path))
    prompts_path = os.path.join(ROOT, "eval", "prompts.json")
    with open(prompts_path, encoding="utf8") as f:
        P = json.load(f)
    ids = [e["id"] for e in reg["rows"]]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        raise SystemExit(f"{rows_path}: ids used twice: {sorted(dup)}")
    rows = [score_row(e, base, reg.get("models", {}), P, prompts_path) for e in reg["rows"]]
    by_id = {r["id"]: r for r in rows}
    mark_rows(rows, base)
    import tables as T   # noqa: E402  (the paired test of the wave rule, for rows of a setup group)
    for r in rows:   # a fix of a setup group against its own base; none while the base is pending
        b = by_id.get(r.get("base_row")) if r.get("setup_group") else None
        if b is not None and b is not r and r["comparable"] and b["comparable"]:
            t = T.pair_test(os.path.join(base, b["file"]), os.path.join(base, r["file"]))
            r["vs_base"] = dict(base_row=b["id"], **{k: t[k] for k in (
                "n", "left_out_broken", "base_leaks", "row_leaks", "prompts_fewer", "prompts_more", "p", "diff_pts", "ci")})
    for r in rows:   # a check of another row: how many answers are the same text
        if r.get("pair_with") in by_id:
            r["identical_to_pair"] = identical(os.path.join(base, r["file"]), os.path.join(base, by_id[r["pair_with"]]["file"]))
    return {
        "generated_by": f"langleak-bench {S.__version__}, eval/leaderboard.py",
        "shared_tier": SHARED_TIER,
        "order_by": order_by,
        "column_names": COLUMN_NAMES,
        "languages": LANG_NAMES,
        "rank_rule": "rank a-b: a = 1 + rows whose 95% range lies wholly below this row's, b = rows minus those whose "
                     "range lies wholly above it; overlapping ranges share ranks",
        "range_method": S.RANGE_METHOD,
        "reference_configuration": dict(REFERENCE, sampling=" then ".join(SAMPLING_PREFERENCE)),
        "boards": boards(rows, order_by),
        "rows": rows,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--rows", default=os.path.join(ROOT, "results", "leaderboard_rows.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "leaderboard"))
    ap.add_argument("--order-by", choices=COLUMNS, default="words")
    a = ap.parse_args(argv)
    lb = build(a.rows, a.order_by)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "leaderboard.json"), "w", encoding="utf8", newline="\n") as f:
        f.write(json.dumps(lb, ensure_ascii=False, indent=1) + "\n")
    lines = [flat(r) for r in lb["rows"]]
    with open(os.path.join(a.out, "leaderboard.csv"), "w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for d in lines for k in d)))
        w.writeheader()
        w.writerows(lines)
    main_ids = [b["id"] + " " + b["rank"] for b in lb["boards"]["main"]]
    print(f"{len(lb['rows'])} rows, main board: {', '.join(main_ids)}")
    print(f"wrote {os.path.join(a.out, 'leaderboard.json')} and leaderboard.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
