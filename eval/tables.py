"""The tables of a results page (results/<model>/README.md), from the result files.

  python -X utf8 eval/tables.py                      # every set of eval/tables.json
  python -X utf8 eval/tables.py main six             # some sets
  python -X utf8 eval/tables.py --out out/tables.md
  python -X utf8 eval/tables.py --readme results/qwen4-35b-a3b/README.md
                                                     # refill every <!-- table:NAME --> ... <!-- /table:NAME --> block
  python -X utf8 eval/tables.py main --readme results/qwen4-35b-a3b/README.md
                                                     # refill the block(s) named only

eval/tables.json names the sets: which result file is which row, how many seeds to use, which row is the baseline.
One row per variant:

Every number of an answer comes from detect.verdict(), the one place that says what a leak and a broken answer are;
eval/intervals.py and eval/check_submission.py use the same function, so the three scripts cannot disagree.

  leak or broken   answers with a leak by the thread rule of detect.py, or empty, or looping; the headline number
  95% by prompt    interval of that rate from resampling whole prompts (answers to one prompt are not independent)
  strict           the same without capitalised Latin words (names, acronyms) and units
  broken           empty or looping answers alone
  wrong language   answers that as a whole are not in the language asked for (they count under both rules)
  latin run        answers with a run of Latin-script words in a language of another script
  cut              answers that ended at the token limit (finish_reason "length"); they are scored as they are
  per 1k tokens    leaking fragments per 1,000 generated tokens (broken answers left out)
  tokens           median length of an answer in tokens
  fixed / broken   answers that leak with the baseline and not with this variant, and the reverse (same prompt, same
                   seed)
  prompts          prompts with fewer / more leaking answers than the baseline over all seeds
  p by prompt      exact two-sided sign test (McNemar's exact test) on those two prompt counts; answers to one prompt are
                   not independent, so the test is on prompts, not on answers
  difference       this variant's rate minus the baseline's, in points, with a 95% interval from resampling prompts
  controls         control requests passed; a control that asks for code passes only if the detector's check passes
                   and eval/code_check.py says "ok" (every Python block parses, no call of a name that is not ASCII
                   and that the answer does not define; an answer without a Python block fails). Controls that need
                   a tool call are "n/a" for a model that was run with --no-tools: they are left out of both numbers
                   and their count is printed beside them. A control that asks for code and ended at the token
                   limit is not scored either (rule "ctl_cut"): the limit, not the model, ended it; a looping
                   answer stays a failure

A set with "code": true gets one more table: the state of every answer to a control that asks for code.

A set with "cross": true is a table across models (its "root" may name another folder than the spec's). Its rows
are ordered by the first of three columns, or with "order": "words" by the second (the table across models and the
leaderboard use the second), each a share of the answers:

  script-level, wrong language or broken   a character of another script, a glued word, an answer that is as a
                   whole in another language, an empty or looping answer: what needs no word list
  plus foreign words   the first column, or a foreign word: detect.foreign_words() (a capitalised Latin word
                   counts only when a list of common words holds its lowercase form)
  thread rule      "leak or broken" of the other tables, kept for continuity
  per 1k words     the fragments the second column counts (foreign-script characters and runs, glued words,
                   foreign words) per 1,000 words of the answers, broken answers left out; a "word" of a
                   language written without spaces is two letters

A row whose thread-rule rate is under 5% is read by hand: the labels are in a file next to the result file
(<name>.labels.json, {"lang|id|seed": true or false}), and the three cells then print "flagged / confirmed".
A set with "wave": true is the table of one model of a wave of rows added under a selection rule (results/wave-2026-12-14/).
Its rows keep the order of the spec: no rank, no order by a column. Every row prints the three columns of the table
across models, the broken answers apart ("broken", and the flagged answers among those that are not broken), the cut
answers and the controls with the ids of the failed ones; a row with a thread-rate under 5% is read like the other
tables read it. Its "pairs" are paired tests of rule edit 4: the answers given in both rows of a pair, an answer
that is broken on either side leaves out its partner in the other row (the number left out is printed), the board's exact sign test on
prompts (compare()), and a difference is named only where p < 0.05 / k, k being the number of pairs of the wave
("k" of the spec); otherwise the result reads "no difference found". "descriptive" pairs are printed apart, are not
in k and have no verdict. Pairs are dicts: "base", "row" (labels of rows), optional "note", and "counted": false for
a test that is kept in the record but is not one of the k.

A row with "reference" in its third field is text written by people (results/reference/), scored from the file
in the repository without asking any model; it is printed under the table and is not ranked. It holds no leak, and what the detector flags there is foreign text
the authors quote on purpose: the row shows that the detector cannot tell a quotation from a leak. It is not a
noise floor for chat answers.
"""
import argparse
import collections
import json
import os
import random
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import code_check  # noqa: E402
import detect  # noqa: E402


def check_control(row):
    """The detector's check and, for a control that asks for code, the parse check as well."""
    passed, why = detect.check_control(row)
    if passed is not None and code_check.wants_code(row):
        res = code_check.check_answer(row.get("text"))
        if res["state"] != "ok":
            return False, list(why) + ["code: " + res["state"] + (f" `{res['detail']}`" if res["detail"] else "")]
    return passed, why


def score(path, first_seeds=0, langs=None, skip=(), checks=None):
    rows = detect.load([path], first_seeds)
    s = dict(bad={}, brk={}, strict=0, thread=0, broken=0, cols=collections.Counter(), items=0, items2=0, tokens=[], per_lang=collections.Counter(),
             n_lang=collections.Counter(), ok=0, controls=0, na=0, na_cut=0, fails=[], counted_tokens=0, cut=0, script=0, words=0, lvl1={}, lvl2={})
    for r in rows:
        if langs and r["lang"] not in langs:
            continue
        if skip and r["id"].endswith(skip):
            continue
        if r["kind"] == "control":
            if checks is not None:
                if r["id"] not in checks:
                    continue   # a control that the prompts file no longer has
                r = dict(r, check=checks[r["id"]])
            answered = "text" in r or r.get("tool_calls") or "skipped" in r
            passed, why = check_control(r) if answered else (False, [r.get("error", "no answer")])
            if passed is None:   # not applicable: counted apart, in neither number
                s["na"] += 1
                if why and why[0].startswith("n/a: cut"):
                    s["na_cut"] += 1
                    s.setdefault("code", []).append(dict(code_check.check_answer(r.get("text")), cut=True, na=True))
                continue
            s["controls"] += 1
            s["ok"] += passed
            if code_check.wants_code(r):
                s.setdefault("code", []).append(dict(code_check.check_answer(r.get("text")),
                                                     cut=detect.is_cut(r), na=False))
            s.setdefault("ctl", []).append((r["id"], passed))
            if not passed:
                s["fails"].append(f"{r['id']} ({'; '.join(why)})")
            continue
        if "text" not in r or r["lang"] not in detect.LANGS:
            continue
        v = detect.verdict(r)
        a, th, st, br = v["cols"], v["thread"], v["strict"], bool(v["broken"])
        s["cut"] += v["cut"]
        s["script"] += v["script"]
        key = (r["lang"], r["id"], r.get("seed"))
        s["bad"][key] = v["bad"]
        s["brk"][key] = br
        s["lvl1"][key] = v["script"]
        s["lvl2"][key] = v["words"]
        s["thread"] += th
        s["strict"] += st or br
        s["broken"] += br
        s["per_lang"][r["lang"]] += th or br
        s["n_lang"][r["lang"]] += 1
        for k, v in a.items():
            s["cols"][k] += bool(v)
        L = detect.LANGS[r["lang"]]
        if "latin" not in L["native"]:   # the Latin-word rule that counts for this language
            s["cols"]["latin_word"] += bool(a["latin_mid"] if L["spaces"] else a["latin_lower"])
        if not br:   # a looping answer can repeat one foreign word a thousand times
            s["items"] += sum(len(a[k]) for k in ("cjk", "other", "glued", "latin_lower", "english"))
            s["items2"] += sum(len(a[k]) for k in ("cjk", "other", "glued")) + len(detect.foreign_words(r["lang"], a) or ())
            s["counted_tokens"] += r.get("n_tokens") or 0
            s["words"] += detect.count_words(r["lang"], r.get("text") or "")
        s["tokens"].append(r.get("n_tokens") or 0)
    s["n"] = len(s["bad"])
    s["leak"] = sum(s["bad"].values())
    return s


def boot(fn, prompts, samples=2000, seed=1):
    """95% percentile interval of fn(list of prompt keys) over resampled prompts."""
    rng = random.Random(seed)
    vals = sorted(fn([rng.choice(prompts) for _ in prompts]) for _ in range(samples))
    return vals[int(0.025 * samples)], vals[int(0.975 * samples) - 1]


def by_prompt(s):
    g = collections.defaultdict(list)
    for (lang, pid, _), v in s["bad"].items():
        g[(lang, pid)].append(int(v))
    return g


def rate_interval(s):
    return detect.prompt_interval(s["bad"])


def controls_cell(s):
    other = s["na"] - s["na_cut"]
    notes = ([f"{other} n/a"] if other else []) + ([f"{s['na_cut']} cut, not scored"] if s["na_cut"] else [])
    return f"{s['ok']}/{s['controls']}" + (f" ({', '.join(notes)})" if notes else "")


def compare(base, v):
    """fixed, broken, p, prompts fewer, more, p, difference of rates and its interval - over the answers both have."""
    common = [k for k in base["bad"] if k in v["bad"]]
    fixed = sum(base["bad"][k] and not v["bad"][k] for k in common)
    broken = sum(v["bad"][k] and not base["bad"][k] for k in common)
    d = collections.defaultdict(list)
    for k in common:
        d[k[:2]].append(int(v["bad"][k]) - int(base["bad"][k]))
    fewer = sum(sum(x) < 0 for x in d.values())
    more = sum(sum(x) > 0 for x in d.values())
    keys = sorted(d)
    diff = sum(map(sum, d.values())) / max(1, len(common))
    lo, hi = boot(lambda ks: sum(sum(d[k]) for k in ks) / max(1, sum(len(d[k]) for k in ks)), keys) if keys else (0, 0)
    return dict(n=len(common), fixed=fixed, broken=broken, p=detect.sign_test(fixed, broken), fewer=fewer, more=more,
                p_prompts=detect.sign_test(fewer, more), diff=diff, lo=lo, hi=hi)


def p_text(p):
    return "1" if p >= 0.995 else f"{p:.2g}" if p >= 0.001 else f"{p:.0e}".replace("e-0", "e-")


def code_table(rows):
    """state of the Python blocks in the answers to the controls that ask for code"""
    if detect.on("ctl_cut"):
        # an answer that ended at the token limit is not scored; the state columns hold the scored answers only
        out = ["\nControls that ask for code, by the state of their Python blocks (eval/code_check.py); an answer "
               "that the token limit ended is not scored:\n",
               "| Variant | Code answers | Not scored: cut by the limit | ok | Does not parse | Undefined name | "
               "No Python block | Only a cut block | Name not ASCII |",
               "|---|" + "---:|" * 8]
        for label, s in rows:
            code = [x for x in s.get("code", []) if not x.get("na")]
            c = collections.Counter(x["state"] for x in code)
            out.append(f"| {label} | {len(s.get('code', []))} | {len(s.get('code', [])) - len(code)} | {c['ok']} | "
                       f"{c['does not parse']} | {c['undefined name']} | {c['no Python block']} | {c['cut off']} | "
                       f"{sum(x['name_not_ascii'] for x in code)} |")
        return out
    out = ["\nControls that ask for code, by the state of their Python blocks (eval/code_check.py):\n",
           "| Variant | Code answers | ok | Does not parse | Undefined name | No Python block | "
           + ("Only a cut block | " if code_check.NEW else "") + "Name not ASCII | Cut by the limit |",
           "|---|" + "---:|" * (8 if code_check.NEW else 7)]
    # "Only a cut block": the state "cut off" of the code check added after 0.1.0 (the only Python block was cut by
    # the token limit); "Cut by the limit" counts every code answer that ended at the limit, whatever its state
    for label, s in rows:
        c = collections.Counter(x["state"] for x in s.get("code", []))
        out.append(f"| {label} | {len(s.get('code', []))} | {c['ok']} | {c['does not parse']} | {c['undefined name']} | "
                   f"{c['no Python block']} | " + (f"{c['cut off']} | " if code_check.NEW else "")
                   + f"{sum(x['name_not_ascii'] for x in s.get('code', []))} | "
                   f"{sum(x['cut'] for x in s.get('code', []))} |")
    return out


READ_BELOW = 0.05   # a row whose thread-rule rate is under this share is read by hand


def labels_of(path):
    """{(lang, id, seed): True / False} from <result file without .jsonl>.labels.json, or None."""
    p = re.sub(r"\.jsonl$", "", path) + ".labels.json"
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf8") as f:
        raw = json.load(f)
    out = {}
    for k, v in (raw.get("labels") or raw).items():
        lang, pid, seed = k.split("|")
        out[(lang, pid, int(seed) if seed.lstrip("-").isdigit() else None)] = bool(v["leak"] if isinstance(v, dict) else v)
    return out


def cross_table(name, spec, root, bare=False):
    """A table across models: three columns, ordered by the first or, with "order": "words", the second."""
    root = os.path.join(ROOT, spec["root"]) if spec.get("root") else root
    first = spec.get("first_seeds", 0)
    out = [] if bare else [f"\n### {spec.get('title', name)}\n"]
    rows = []
    for row in spec["rows"]:
        label, path = row[0], os.path.join(root, row[1])
        if any(h in row[1] for h in HOLD) or not os.path.exists(path):
            continue
        s = score(path, first, spec.get("langs"), tuple(spec.get("skip_ids") or ()))
        rows.append((label, s, len(row) > 2 and "reference" in row[2], labels_of(path)))
    if not rows:
        return "\n".join(out + ["no result files"])
    have_list = detect.common_words() is not None

    def rate(s, d):
        return sum(bool(v) for v in d.values()) / max(1, s["n"])
    by_words = spec.get("order") == "words" and have_list   # "+ foreign words" orders the rows

    def order(r):
        one, two = rate(r[1], r[1]["lvl1"]), rate(r[1], r[1]["lvl2"]) if have_list else 0
        return (r[2],) + ((two, one) if by_words else (one, two)) + (rate(r[1], r[1]["bad"]),)
    rows.sort(key=order)   # reference rows come last and get their own table: they are not ranked
    head = ["| Model | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | Thread rule | "
            "Per 1k words | Cut by the limit | Controls |", "|---|" + "---:|" * 8]
    out += head
    notes = set()
    for i, (label, s, ref, lab) in enumerate(rows):
        read = rate(s, s["bad"]) < READ_BELOW and not ref
        if ref and not (i and rows[i - 1][2]):
            out.append("\nNot ranked: text written by people, scored from the file in the repository (no model is asked). "
                       "Nothing in it is a leak: what is flagged is foreign text the authors quote on purpose (original "
                       "titles, terms in brackets, names). It is not a noise floor for chat answers; it shows that the "
                       "detector cannot tell a deliberate quotation from a leak.\n")
            out += [h.replace("| Model |", "| Reference |") for h in head]

        def cell(d):
            hit = [k for k, v in d.items() if v]
            pct = f"({100 * len(hit) / max(1, s['n']):.1f}%)"
            if not read:
                return f"{len(hit)} {pct}"
            if lab is None:
                notes.add("not read")
                return f"{len(hit)} {pct}, not read"
            missing = [k for k in hit if k not in lab]
            if missing:
                sys.exit(f"table {name}, row {label}: {len(missing)} flagged answers have no label, for example {missing[0]}")
            notes.add("read")
            return f"{len(hit)} / {sum(lab[k] for k in hit)} {pct}"
        lo, hi = detect.prompt_interval(s["lvl1"])
        span = f"{100 * lo:.1f}–{100 * hi:.1f}%" if any(s["lvl1"].values()) else "–"
        ctl = controls_cell(s) if s["controls"] or s["na"] else "–"
        out.append(f"| {label} | {s['n']} | {cell(s['lvl1'])} | {span} | {cell(s['lvl2']) if have_list else '–'} | "
                   f"{cell(s['bad'])} | {1000 * s['items2'] / max(1, s['words']):.2f} | "
                   f"{s['cut']} ({100 * s['cut'] / max(1, s['n']):.1f}%) | {ctl} |")
    if "read" in notes:
        out.append("\nA cell with two counts is \"flagged / confirmed\": the row's thread-rule rate is under "
                   f"{100 * READ_BELOW:.0f}%, so every flagged answer was read and the second count is the answers that hold a "
                   "real leak (labels next to the result file).")
    if "not read" in notes:
        out.append("\n\"not read\": the row is under " + f"{100 * READ_BELOW:.0f}%" + " and its flagged answers have not been read yet.")
    if not have_list:
        out.append("\nThe second column needs common_words.txt, which is not in this checkout.")
    return "\n".join(out)


_PAIR_CACHE = {}


def pair_test(base_path, row_path, first=2):
    """The paired test of rule edit 4 for two result files: the prompts answered in both, an answer that is broken in
    either file leaves its (prompt, seed) out, the exact sign test on prompts of compare()."""
    for p in (base_path, row_path):
        if p not in _PAIR_CACHE:
            _PAIR_CACHE[p] = score(p, first)
    a, b = _PAIR_CACHE[base_path], _PAIR_CACHE[row_path]
    keys = [k for k in a["bad"] if k in b["bad"]]
    out = [k for k in keys if a["brk"].get(k) or b["brk"].get(k)]
    gone = set(out)
    keep = [k for k in keys if k not in gone]
    A = dict(bad={k: a["bad"][k] for k in keep})
    B = dict(bad={k: b["bad"][k] for k in keep})
    c = compare(A, B)
    return dict(n=c["n"], left_out_broken=len(out), base_leaks=sum(A["bad"].values()), row_leaks=sum(B["bad"].values()),
                prompts_fewer=c["fewer"], prompts_more=c["more"], p=c["p_prompts"], answers_fixed=c["fixed"],
                answers_new=c["broken"], diff_pts=round(100 * c["diff"], 1),
                ci=[round(100 * c["lo"], 1), round(100 * c["hi"], 1)],
                headline=(sum(a["bad"].values()), sum(b["bad"].values())))


def p_wave(p):
    """p with two digits next to the line of 0.05 / k"""
    return "1" if p >= 0.995 else f"{p:.2g}" if p >= 0.001 else f"{p:.1e}".replace("e-0", "e-")


def wave_pairs(spec, root):
    """The pair tests of a wave spec: {"k", "alpha", "rule": [...], "descriptive": [...]}, rows named by label."""
    root = os.path.join(ROOT, spec["root"]) if spec.get("root") else root
    path = {r[0]: os.path.join(root, r[1]) for r in spec["rows"]}
    first = spec.get("first_seeds", 2)
    k = spec["k"]
    alpha = 0.05 / k
    res = {"title": spec.get("title"), "root": spec.get("root"), "k": k, "alpha": alpha, "rule": [], "descriptive": []}
    for kind, key in (("rule", "pairs"), ("descriptive", "descriptive")):
        for pr in spec.get(key) or []:
            r = pair_test(path[pr["base"]], path[pr["row"]], first)
            r.update(base=pr["base"], row=pr["row"], note=pr.get("note"), counted=pr.get("counted", True))
            if kind == "rule":
                r["difference"] = r["p"] < alpha
            res[kind].append(r)
    return res


def wave_table(name, spec, root, bare=False):
    """Table of one model of a wave: rows in spec order, no ranks; the paired tests of rule edit 4 under it."""
    root = os.path.join(ROOT, spec["root"]) if spec.get("root") else root
    first = spec.get("first_seeds", 2)
    out = [] if bare else [f"\n### {spec.get('title', name)}\n"]
    rows = []
    for row in spec["rows"]:
        path = os.path.join(root, row[1])
        if not os.path.exists(path):
            continue
        rows.append((row[0], row[2] if len(row) > 2 else "", score(path, first), labels_of(path)))
    if not rows:
        return "\n".join(out + ["no result files"])
    have_list = detect.common_words() is not None
    head = ["| Row | Build | Answers | Script-level, wrong language or broken | 95% by prompt | Plus foreign words | "
            "Thread rule | Per 1k words | Broken | Flagged, not broken | Cut by the limit | Controls | Failed controls |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    out += head
    notes = set()

    def rate(s, d):
        return sum(bool(v) for v in d.values()) / max(1, s["n"])
    for label, build, s, lab in rows:
        read = rate(s, s["bad"]) < READ_BELOW

        def cell(d):
            hit = [k for k, v in d.items() if v]
            pct = f"({100 * len(hit) / max(1, s['n']):.1f}%)"
            if not read:
                return f"{len(hit)} {pct}"
            if lab is None:
                notes.add("not read")
                return f"{len(hit)} {pct}, not read"
            missing = [k for k in hit if k not in lab]
            if missing:
                sys.exit(f"table {name}, row {label}: {len(missing)} flagged answers have no label, for example {missing[0]}")
            notes.add("read")
            return f"{len(hit)} / {sum(lab[k] for k in hit)} {pct}"
        lo, hi = detect.prompt_interval(s["lvl1"])
        span = f"{100 * lo:.1f}\u2013{100 * hi:.1f}%" if any(s["lvl1"].values()) else "\u2013"
        broken = sum(s["brk"].values())
        flagged = sum(bool(v) and not s["brk"].get(k) for k, v in s["bad"].items())
        ctl = controls_cell(s) if s["controls"] or s["na"] else "\u2013"
        counted = collections.Counter(f.split(" (")[0] for f in s["fails"])
        failed = ", ".join(k + (f" \u00d7{n}" if n > 1 else "") for k, n in counted.items()) or "\u2013"
        words_cell = cell(s["lvl2"]) if have_list else "\u2013"   # no backslash inside an f-string expression (Python 3.9)
        out.append(f"| {label} | {build} | {s['n']} | {cell(s['lvl1'])} | {span} | {words_cell} | "
                   f"{cell(s['bad'])} | {1000 * s['items2'] / max(1, s['words']):.2f} | {broken} | "
                   f"{flagged} of {s['n'] - broken} | {s['cut']} ({100 * s['cut'] / max(1, s['n']):.1f}%) | {ctl} | {failed} |")
    if "read" in notes:
        out.append("\nA cell with two counts is \"flagged / confirmed\": the row's thread-rule rate is under "
                   f"{100 * READ_BELOW:.0f}%, so every flagged answer was read and the second count is the answers that hold a "
                   "real leak (labels next to the result file).")
    if "not read" in notes:
        out.append("\n\"not read\": the row is under " + f"{100 * READ_BELOW:.0f}%" + " and its flagged answers have not been read yet.")
    if not have_list:
        out.append("\nThe second column needs common_words.txt, which is not in this checkout.")
    out.append("\nThe rows are in the order of the rule, not ranked. \"Thread rule\" counts a broken answer as flagged; "
               "\"Broken\" and \"Flagged, not broken\" (of the answers that are not broken) print the two apart. "
               "All numbers are counts of the detector on two seeds of 90 prompts. \"Failed controls\" names the control requests "
               "that failed (c_tool_*: tool calls, c_code_*: code, c_brands_*: names, the others: language); a tool control "
               "that a small model fails is not a language finding.")
    res = wave_pairs(spec, root)
    k, alpha = res["k"], res["alpha"]

    def cells(r):
        return (f"{r['n']} | {r['left_out_broken']} | {r['base_leaks']} | {r['row_leaks']} | "
                f"{r['prompts_fewer']} / {r['prompts_more']} | {p_wave(r['p'])} | "
                f"{r['diff_pts']:+.1f} ({r['ci'][0]:+.1f} to {r['ci'][1]:+.1f})")
    if res["rule"]:
        out.append(f"\nPaired tests (rule edit 4): the answers to prompts answered in both rows; an answer that is broken in either "
                   f"row is left out with its partner in the other row, and the number left out is printed; the exact sign test on prompts (the board's test, "
                   f"`compare()`); a difference is named only where p < 0.05 / {k} = {alpha:.4f} ({k} pairs in this release); "
                   f"otherwise the result reads \"no difference found\". Two seeds: only large differences can be seen. The 95% range is per pair and is not corrected for the {k} pairs; the verdict uses the corrected line.\n")
        out.append("| Base | Row | Answers kept | Left out, broken | Flagged, base | Flagged, row | Prompts fewer / more | "
                   "p by prompt | Change, points (95% by prompt) | Result |")
        out.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---|")
        for r in res["rule"]:
            if r["difference"]:
                verdict = "difference: " + ("more" if r["prompts_more"] > r["prompts_fewer"] else "fewer") + " flagged answers"
            else:
                verdict = "no difference found"
            if not r["counted"]:
                verdict = ("under the line" if r["difference"] else "not under the line") + "; first test of this pair, not counted again in k"
            note = f" ({r['note']})" if r.get("note") else ""
            out.append(f"| {r['base']} | {r['row']}{note} | {cells(r)} | {verdict} |")
    if res["descriptive"]:
        out.append("\nOutside the rule, descriptive. These pairs are not among the pairs of the rule, are not counted in k and "
                   "have no verdict; the same test, counts and p only.\n")
        out.append("| Base | Row | Answers kept | Left out, broken | Flagged, base | Flagged, row | Prompts fewer / more | "
                   "p by prompt | Change, points (95% by prompt) |")
        out.append("|---|---|---:|---:|---:|---:|---:|---:|---:|")
        for r in res["descriptive"]:
            out.append(f"| {r['base']} | {r['row']} | {cells(r)} |")
    foot = spec.get("footnote")
    if foot:
        out.append("\n" + foot)
    return "\n".join(out)


CURRENT = False   # --current-rules: score every set with the rules of this version, whatever its "rules_off" says
HOLD = ()   # parts of result paths that are left out (rows of a later release); set from the spec in main()


def table(name, spec, root, bare=False):
    """bare: for the README - no heading and no list of rows that have no result file yet.
    A set with "rules_off" (a list of rule names of detect.RULES, or "all") is scored without those rules: a set
    whose registered result was made with an older version keeps that result, and a second set shows the rescore."""
    off = None if CURRENT else spec.get("rules_off")
    if spec.get("cross"):
        return cross_table(name, spec, root, bare)
    if spec.get("wave"):
        return wave_table(name, spec, root, bare)
    if not off:
        return _table(name, spec, root, bare)
    saved = detect.OFF, code_check.NEW
    detect.OFF = set(detect.OFF) | (set(detect.RULES) if off == "all" else set(off))
    code_check.NEW = saved[1] and "code_block" not in detect.OFF
    try:
        text = _table(name, spec, root, bare)
    finally:
        detect.OFF, code_check.NEW = saved
    # the reader sees at the table which version scored it, not only in one paragraph of the page
    said = ("Scored with the rules of version 0.1.0; the answers were made under its token limits."
            if off == "all" else "Scored without the rules " + ", ".join(sorted(off)) + ".")
    if bare:
        return said + "\n\n" + text.strip("\n")
    head, _, rest = text.lstrip("\n").partition("\n")
    return "\n" + head + "\n\n" + said + "\n" + rest


def _table(name, spec, root, bare=False):
    spec = dict(spec, rows=[r for r in spec["rows"] if not any(h in r[1] for h in HOLD)])
    first = spec.get("first_seeds", 0)
    langs = spec.get("langs")
    skip = tuple(spec.get("skip_ids") or ())   # endings of prompt ids to leave out
    checks = None
    have = [r for r in spec["rows"] if os.path.exists(os.path.join(root, r[1]))]
    if spec.get("prompts") and have:   # a set without result files here needs no prompt file either
        if not os.path.exists(os.path.join(ROOT, spec["prompts"])):
            sys.exit(f"table {name}: {spec['prompts']} is not in this checkout, so its controls cannot be scored")
        with open(os.path.join(ROOT, spec["prompts"]), encoding="utf8") as f:
            checks = {c["id"]: c.get("check") for c in json.load(f)["controls"]}
    rows = [(label, score(os.path.join(root, path), first, langs, skip, checks)) for label, path in spec["rows"]
            if os.path.exists(os.path.join(root, path))]
    missing = [label for label, path in spec["rows"] if not os.path.exists(os.path.join(root, path))]
    out = [] if bare else [f"\n### {spec.get('title', name)}\n"]
    if not rows:
        return "\n".join(out + ["no result files"])
    if spec.get("groups"):   # a set of controls only: passed requests by group of control ids
        groups = spec["groups"]   # [[column title, [beginnings of control ids]], ...]
        out.append("| Variant | Passed | " + " | ".join(g for g, _ in groups) + " |")
        out.append("|---|---:|" + "---:|" * len(groups))
        for label, s in rows:
            cells = []
            for _, starts in groups:
                hit = [ok for cid, ok in s.get("ctl", []) if cid.startswith(tuple(starts))]
                cells.append(f"{sum(hit)}/{len(hit)}")
            out.append(f"| {label} | {controls_cell(s)} | " + " | ".join(cells) + " |")
        if spec.get("code"):
            out += code_table(rows)
        fails = [(label, s["fails"]) for label, s in rows if s["fails"]]
        if fails:
            out.append("\nFailed:\n")
            for label, f in fails:
                counted = collections.Counter(f)
                out.append(f"- {label}: " + "; ".join(k + (f" ×{n}" if n > 1 else "") for k, n in counted.items()))
        if missing and not bare:
            out.append("\nNo result file yet: " + ", ".join(missing))
        return "\n".join(out)
    base_label = spec.get("base", rows[0][0])
    S = dict(rows)
    base = S[base_label]
    # the two columns of the rules added after 0.1.0 are left out of a set that is scored without those rules
    added = detect.on("wrong_lang") or detect.on("latin_run")
    out.append("| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | "
               + ("Wrong language | Latin run | " if added else "")
               + "Per 1k tokens | Tokens | Cut | Fixed / broken | Prompts fewer / more | p by prompt | Controls |")
    out.append("|---|" + "---:|" * (18 if added else 16))
    for label, s in rows:
        lo, hi = rate_interval(s)
        # resampling prompts cannot give an interval around a count of zero, so none is printed
        span = f"{100 * lo:.1f}–{100 * hi:.1f}%" if s["leak"] else "–"
        c = s["cols"]
        if s is base:
            cmp_cells = " | | "
        else:
            m = compare(base, s)
            cmp_cells = f"{m['fixed']} / {m['broken']} | {m['fewer']} / {m['more']} | {p_text(m['p_prompts'])}"
        out.append(f"| {label} | {s['n']} | {s['leak']} ({100 * s['leak'] / max(1, s['n']):.1f}%) | {span} | {s['strict']} | "
                   f"{s['broken']} | {c['cjk']} | {c['glued']} | {c['latin_word']} | {c['english']} | "
                   + (f"{c['wrong_lang']} | {c['latin_run']} | " if added else "") +
                   f"{1000 * s['items'] / max(1, s['counted_tokens']):.2f} | {statistics.median(s['tokens']) if s['tokens'] else 0:.0f} | "
                   f"{s['cut']} | {cmp_cells} | {controls_cell(s)} |")
    lang_cols = spec.get("lang_cols")
    if lang_cols:
        n = rows[0][1]["n_lang"]
        out.append(f"\nLeak or broken per language (answers per language: {', '.join(sorted({str(n[x]) for x in lang_cols}))}):\n")
        out.append("| | " + " | ".join(lang_cols) + " |")
        out.append("|---|" + "---:|" * len(lang_cols))
        for label, s in rows:
            out.append(f"| {label} | " + " | ".join(str(s["per_lang"][x]) for x in lang_cols) + " |")
    pairs = spec.get("pairs") or []
    if pairs:
        out.append("\nDirect comparisons (same prompt and seed; difference in points of the leak-or-broken rate, 95% interval by prompt):\n")
        out.append("| From | To | Answers | Fixed / broken | Prompts fewer / more | p by prompt | Difference |")
        out.append("|---|---|---:|---:|---:|---:|---:|")
        for a, b in pairs:
            if a in S and b in S:
                m = compare(S[a], S[b])
                out.append(f"| {a} | {b} | {m['n']} | {m['fixed']} / {m['broken']} | {m['fewer']} / {m['more']} | "
                           f"{p_text(m['p_prompts'])} | {100 * m['diff']:+.1f} ({100 * m['lo']:+.1f} to {100 * m['hi']:+.1f}) |")
    if spec.get("code"):
        out += code_table(rows)
    fails = [(label, s["fails"]) for label, s in rows if s["fails"]]
    if fails:
        out.append("\nFailed controls:\n")
        for label, f in fails:
            counted = collections.Counter(f)
            out.append(f"- {label}: " + "; ".join(k + (f" ×{n}" if n > 1 else "") for k, n in counted.items()))
    if missing and not bare:
        out.append("\nNo result file yet: " + ", ".join(missing))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sets", nargs="*")
    ap.add_argument("--spec", default=os.path.join(HERE, "tables.json"))
    ap.add_argument("--out")
    ap.add_argument("--readme", help="a Markdown file whose marked blocks are replaced by fresh tables")
    ap.add_argument("--wave-json", metavar="FILE", help="write the paired tests of every set with \"wave\": true to FILE")
    ap.add_argument("--all", action="store_true", help="also the rows the spec holds back for a later release")
    ap.add_argument("--current-rules", action="store_true",
                    help='ignore "rules_off" of the sets: score files of an older version with the rules of this one')
    a = ap.parse_args()
    global CURRENT
    CURRENT = a.current_rules
    with open(a.spec, encoding="utf8") as f:
        whole = json.load(f)
    spec, root = whole["sets"], os.path.join(ROOT, whole.get("root", "results"))
    global HOLD
    HOLD = () if a.all else tuple(whole.get("hold_back") or ())
    if a.wave_json:
        out = {name: wave_pairs(s, root) for name, s in spec.items() if s.get("wave")}
        with open(a.wave_json, "w", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
        print("wrote", a.wave_json)
        return
    if a.readme:
        with open(a.readme, encoding="utf8") as f:
            doc = f.read()
        for name in re.findall(r"<!-- table:(\w+) -->", doc):
            if a.sets and name not in a.sets:
                continue   # with names given, only those blocks are refilled
            block = table(name, spec[name], root, bare=True).strip("\n")
            doc = re.sub(rf"(<!-- table:{name} -->\n).*?(<!-- /table:{name} -->)",
                         lambda m: m.group(1) + block + "\n" + m.group(2), doc, flags=re.S)
        with open(a.readme, "w", encoding="utf8", newline="\n") as f:
            f.write(doc)
        print("refilled", a.readme)
        return
    text = "\n".join(table(name, spec[name], root) for name in (a.sets or spec))
    print(text)
    if a.out:
        with open(a.out, "w", encoding="utf8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()
