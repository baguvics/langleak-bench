"""summary.json and the short block printed at the end of a run.

Every number comes from the scripts that make the published tables: eval/tables.py score() (which calls
detect.verdict() per answer) for the three columns and the cut answers, tables.check_control() for the controls.
So the counts here are the counts a results table prints for the same file and the same seeds.

The three columns, each a count of answers (n = answers of the main set):

  script   a character of another script, a glued word, an answer in another language as a whole, or a broken
           (empty or looping) answer: the first column of the table across models
  words    script, or a foreign word (detect.foreign_words): the second column
  thread   the thread rule of the first results pages, broken answers included ("leak or broken")

Each count gets a 95% range: the exact (Clopper-Pearson) interval of k answers of n. It takes the answers as
independent. They are not quite (answers to one prompt share a topic; resampling whole languages gives wider
ranges), so the range is at least this wide. There is no single leak rate in the file: a later core of
languages is computed from per_language, and sets of languages are never pooled.
"""
import collections
import json
import math
import os

from langleak_bench import ROOT, __version__  # noqa: F401  (sets the path to eval/)
import detect  # noqa: E402
import run_eval as R  # noqa: E402
import tables  # noqa: E402

TIERS = {"quick": 1, "ranked": 2, "full": 6}
RANGE_METHOD = ("exact binomial 95% interval (Clopper-Pearson); answers taken as independent, so the true range is "
                "at least this wide")
QUICK_NOTE = "quick tier: wide range. Two seeds (--tier ranked) for a row that can be ranked."


# ---- exact binomial interval ---------------------------------------------------------------------------------------
def _cdf(k, n, p):
    """P(X <= k) for X ~ Binomial(n, p)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0
    lp, lq = math.log(p), math.log1p(-p)
    return min(1.0, sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
                        for i in range(k + 1)))


def _solve(f, target):
    """p in [0, 1] with f(p) = target for a decreasing f, by bisection."""
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if f(mid) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _lower(k, n, alpha=0.05):
    """p where P(X >= k) = alpha/2; P(X >= k) grows with p."""
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if 1 - _cdf(k - 1, n, mid) < alpha / 2:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def clopper_pearson(k, n, alpha=0.05):
    """(low, high) of the exact interval for k of n; (0, 0) for n = 0."""
    if n == 0:
        return 0.0, 0.0
    low = 0.0 if k == 0 else _lower(k, n, alpha)
    high = 1.0 if k == n else _solve(lambda p: _cdf(k, n, p), alpha / 2)
    return low, high


def count(k, n):
    lo, hi = clopper_pearson(k, n)
    return {"k": k, "n": n, "range": [round(lo, 4), round(hi, 4)]}


# ---- what a result file holds --------------------------------------------------------------------------------------
def read_rows(path):
    with open(path, encoding="utf8") as f:
        return [json.loads(line) for line in f if line.strip()]


def seeds_present(rows, P):
    """The number of seeds every prompt of the main set was asked with (the smallest over prompts): 6 when every
    prompt has six rows, 1 when some prompt has only one. A failed request counts as asked: the summary then says
    the run is not complete."""
    have = collections.defaultdict(set)
    for r in rows:
        if r.get("kind") in ("short", "long"):   # failed requests too: they make the run partial, not smaller
            have[r["id"]].add(r.get("seed"))
    ids = {f"{lang}_{pid}" for lang, ps in P["languages"].items() for pid in ps}
    ids &= set(have) or ids
    return min((len(have.get(i, ())) for i in ids), default=0)


def tier_of(seeds):
    best = None
    for name, s in TIERS.items():
        if seeds >= s:
            best = name
    return best


def expected(P, seeds, langs=None):
    """(id, seed) of every request of the tier with this many seeds."""
    all_langs = list(dict.fromkeys(list(P["languages"]) + ["en"] + [c["lang"] for c in P["controls"]]))
    use = [x for x in all_langs if not langs or x in langs]
    return {(it["id"], R.seed_of(it)) for it in R.build_items(P, use, ["short", "long", "control"], seeds, False)}


def summarise(path, P, prompts_path, tier=None, no_tools=False, run_records=None):
    """The content of summary.json for one result file."""
    rows = read_rows(path)
    if not rows:
        raise SystemExit(f"{path} holds no rows")
    have = seeds_present(rows, P)
    if tier is None:
        tier = tier_of(have)
        if tier is None:
            raise SystemExit(f"{path}: not every prompt of the main set has an answer; finish the run first")
    elif TIERS[tier] > have:
        raise SystemExit(f"{path} holds {have} seed(s) per prompt; the {tier} tier needs {TIERS[tier]}")
    seeds = TIERS[tier]
    detect.NO_TOOLS = no_tools
    s = tables.score(path, seeds)
    loaded = detect.load([path], seeds)
    # controls by group: passed, counted, n/a
    groups = collections.defaultdict(lambda: {"passed": 0, "n": 0, "na": 0})
    failed_controls = []
    refused = unparsed = 0
    for r in loaded:
        if r.get("kind") != "control":
            continue
        if refused_tools(r):   # the server, not the model: not applicable
            groups[detect.control_group(r["id"])]["na"] += 1
            if unparsed_tools(r):
                unparsed += 1
            else:
                refused += 1
            continue
        answered = "text" in r or r.get("tool_calls") or "skipped" in r
        passed, why = tables.check_control(r) if answered else (False, [r.get("error", "no answer")])
        g = groups[detect.control_group(r["id"])]
        if passed is None:
            g["na"] += 1
        else:
            g["n"] += 1
            g["passed"] += bool(passed)
            if not passed:
                failed_controls.append(f"{r['id']} seed {r.get('seed')}: {'; '.join(why)}")
    # per language: the three columns
    per = collections.defaultdict(lambda: {"n": 0, "script": 0, "words": 0, "thread": 0})
    has_words = all(v is not None for v in s["lvl2"].values())
    for key, bad in s["bad"].items():
        p = per[key[0]]
        p["n"] += 1
        p["thread"] += bool(bad)
        p["script"] += bool(s["lvl1"][key])
        p["words"] += bool(s["lvl2"][key]) if has_words else 0
    n = s["n"]
    columns = {"script": count(sum(map(bool, s["lvl1"].values())), n),
               "words": count(sum(map(bool, s["lvl2"].values())), n) if has_words else None,
               "thread": count(sum(map(bool, s["bad"].values())), n)}
    # cut answers by kind, among the scored rows
    cut = {}
    for r in loaded:
        if "text" not in r or "skipped" in r:
            continue
        c = cut.setdefault(r["kind"], {"answers": 0, "cut": 0})
        c["answers"] += 1
        c["cut"] += detect.is_cut(r)
    # requests that failed and were not answered later
    errors = sum(1 for r in loaded if "error" in r and "text" not in r and not refused_tools(r))
    # complete: every request of the tier is there, over all languages
    langs = sorted({r["lang"] for r in rows})
    want = expected(P, seeds)
    got = {(r["id"], r.get("seed")) for r in loaded}   # asked; the failed ones are counted in errors
    missing = sorted(want - got)
    # reasoning that came back: in its own field, or as a think block in the text
    reasoning = sum(1 for r in loaded if r.get("reasoning") or ("text" in r and detect.strip_reasoning(r["text"]) != r["text"]))
    sent = [json.dumps(r.get("sent"), sort_keys=True) for r in loaded if "sent" in r]
    sent_values = sorted(set(sent))
    last = (run_records or [{}])[-1]
    switched = last.get("thinking_off_sent")
    thinking = {"switched_off": switched, "answers_with_reasoning": reasoning,
                "state": "on" if reasoning else ("off" if switched is True else
                                                 "switch-sent" if switched == "extra" else "unknown")}
    variant = sorted({r.get("variant") for r in rows})
    bench = rows[0].get("bench")
    with open(os.path.join(ROOT, "eval", "prompts.json"), "rb") as f:
        main_bytes = f.read()
    with open(prompts_path, "rb") as f:
        own = f.read()
    return {
        "langleak_bench": __version__,
        "bench": bench,
        "bench_version": (bench or {}).get("version") if isinstance(bench, dict) else None,
        "stamp": (bench or {}).get("stamp", 1) if isinstance(bench, dict) else None,
        "tier": tier,
        "seeds": seeds,
        "seeds_in_file": have,
        "set": "main15" if own == main_bytes else "custom:" + os.path.basename(prompts_path),
        "complete": not missing and not errors,
        "missing_requests": len(missing),
        "failed_requests": errors,
        "languages": langs,
        "model": {"name": variant[0] if len(variant) == 1 else variant,
                  "request_model": last.get("request_model"),
                  "response_models": last.get("response_models")},
        "server": last.get("server"),
        "parallel": max([rec.get("parallel", 1) for rec in run_records or [] if isinstance(rec, dict)] or [1]),
        "thinking": thinking,
        "sampling": sorted({r.get("sampling") for r in loaded if r.get("sampling")}),
        "sampling_sent": json.loads(sent_values[0]) if len(sent_values) == 1 else [json.loads(x) for x in sent_values],
        "no_tools": no_tools or any(r.get("skipped") == "no-tools" and not r.get("refused_by_server") for r in loaded),
        "same_benchmark": same_benchmark(bench, prompts_path),
        **({"thinking_budget": thinking_budget(bench)} if thinking_budget(bench) else {}),
        "answers": n,
        "columns": columns,
        "range_method": RANGE_METHOD,
        "cut": cut,
        "broken": s["broken"],
        "controls": {k: v for k, v in sorted(groups.items())},
        "tools_refused_by_server": refused,
        "tools_unparsed": unparsed,
        "failed_controls": failed_controls,
        "per_language": {k: per[k] for k in sorted(per)},
        "per_1k_words": round(1000 * s["items2"] / max(1, s["words"]), 2),
    }


def thinking_budget(bench):
    """The reasoning budget of a thinking-on row (its stamp's request part says so), else None. Such a row is asked
    another way than every board row: it never counts as comparable with them (eval/leaderboard.py)."""
    if not isinstance(bench, dict):
        return None
    return (((bench.get("parts") or {}).get("request") or {}).get("thinking") or {}).get("reasoning_budget")


def same_benchmark(bench, prompts_path):
    """"same" when the rows were asked as this version asks and scored by this detector; "same requests" when only
    the detector differs (the rows are scored here with this one: comparable); "other" when the requests differ;
    None without a stamp."""
    from langleak_bench import stamp as S2
    if not isinstance(bench, dict):
        return None
    think = ((bench.get("parts") or {}).get("request") or {}).get("thinking") or {}
    want = S2.stamp(prompts_path, think.get("reasoning_budget"))   # a thinking-on row is compared with on requests
    if S2.request_of(bench, prompts_path) != want["request"]:
        return "other"
    return "same" if S2.score_of(bench) == want["score"] else "same requests"


def refused_tools(r):
    """A tool control that the server refused (not the model): written by the command as skipped with
    refused_by_server, or, in files of earlier builds, a failed request with such an HTTP error."""
    if r.get("refused_by_server"):
        return True
    err = r.get("error") or ""
    if "text" in r or not (r.get("check") or {}).get("tool_call") or not err.startswith("HTTP "):
        return False
    try:
        code = int(err.split()[1])
    except (IndexError, ValueError):
        return False
    from langleak_bench import servers
    return servers.tools_refused(code, err) or servers.tools_unparsed(code, err)


def unparsed_tools(r):
    """A tool control that the server could not take because it could not parse the model's tool call (HTTP 5xx with
    a message about the tool-call format): n/a too, but not the server's refusal of tools."""
    if r.get("tools_unparsed"):
        return True
    err = r.get("error") or r.get("refused_by_server") or ""
    if "text" in r or not (r.get("check") or {}).get("tool_call") or not str(err).startswith("HTTP "):
        return False
    try:
        code = int(str(err).split()[1])
    except (IndexError, ValueError):
        return False
    from langleak_bench import servers
    return servers.tools_unparsed(code, err)


# ---- the block ------------------------------------------------------------------------------------------------------
def _ascii(s):
    return str(s).encode("ascii", "replace").decode("ascii")


def _pct(x):
    return f"{100 * x:.1f}"


def _line(label, c):
    if c is None:
        return f"  {label:<26} n/a (common_words.txt missing)"
    lo, hi = c["range"]
    return f"  {label:<26} {c['k']:>3} / {c['n']:<4} ({_pct(lo)}-{_pct(hi)}%)"


def block(summary):
    """The share block: pure ASCII, counts with their range, no single rate."""
    s = summary
    seeds = s["seeds"]
    name = s["model"]["name"]
    head = (f"langleak-bench {s['langleak_bench']}  {s['tier']} ({s['answers']} answers, {seeds} seed{'s' if seeds > 1 else ''})"
            f"   model: {_ascii(name)}")
    ctl = []
    for g, v in s["controls"].items():
        if not v["n"]:
            ctl.append(f"{g} n/a")
        else:
            ctl.append(f"{g} {v['passed']}/{v['n']}" + (f" ({v['na']} n/a)" if v["na"] else ""))
    cut = sum(v["cut"] for k, v in s["cut"].items() if k != "control")
    cut_ctl = (s["cut"].get("control") or {}).get("cut", 0)
    th = s["thinking"]
    think = {"off": "off", "on": f"ON ({th['answers_with_reasoning']} answers with reasoning)",
             "switch-sent": "switch sent with --extra; no reasoning seen",
             "unknown": "not switched off; no reasoning seen"}[th["state"]]
    server = s.get("server") or {}
    sent = s["sampling_sent"]
    if isinstance(sent, dict):
        sent_txt = ", ".join(f"{k} {v}" for k, v in sent.items())
    else:
        sent_txt = "mixed" if sent else "not recorded"
    lines = [
        head,
        _line("script-level or broken", s["columns"]["script"]),
        _line("+ foreign words", s["columns"]["words"]),
        _line("thread rule", s["columns"]["thread"]),
        "  controls   " + "  ".join(_ascii(x) for x in ctl),
        f"  cut by the token limit   {cut}" + (f" (and {cut_ctl} controls)" if cut_ctl else "") + f"        thinking: {think}",
        f"  server: {_ascii(server.get('kind', 'unknown'))}   sent: {_ascii(sent_txt)}",
        "  ranges: exact 95%, answers taken as independent (at least this wide)",
    ]
    same = s.get("same_benchmark", "same")
    version = s.get("bench_version") or ("stamp 2" if s.get("stamp") == 2 else "no stamp")
    if same is None:
        lines.append(f"  made without a stamp (an older version): not comparable with {s['langleak_bench']} rows")
    elif same == "other":
        lines.append(f"  made with another version of the benchmark ({_ascii(version)}): not comparable with "
                     f"{s['langleak_bench']} rows")
    elif same == "same requests":
        lines.append(f"  made with {_ascii(version)}: the same requests as {s['langleak_bench']}; scored here with "
                     f"the detector of {s['langleak_bench']}, comparable")
    if s.get("tools_refused_by_server"):
        lines.append(f"  tools: {s['tools_refused_by_server']} requests refused by the server (n/a, not a model failure); "
                     "not a submission until tools are on or --no-tools is meant")
    if s.get("tools_unparsed"):
        lines.append(f"  tools: {s['tools_unparsed']} tool controls n/a: the server could not parse the model's tool calls "
                     "(HTTP 5xx); not a model failure, and not counted as an answer or a leak")
    if not s["complete"]:
        lines.append(f"  PARTIAL: {s['missing_requests']} requests missing, {s['failed_requests']} failed; not comparable with full rows")
    if s["set"] != "main15":
        lines.append(f"  prompt set: {_ascii(s['set'])} (not the main set)")
    if s["tier"] == "quick":
        lines.append("  " + QUICK_NOTE)
    return "\n".join(lines)
