"""The tables of a results page (results/<model>/README.md), from the result files.

  python -X utf8 eval/tables.py                      # every set of eval/tables.json
  python -X utf8 eval/tables.py main six             # some sets
  python -X utf8 eval/tables.py --out out/tables.md
  python -X utf8 eval/tables.py --readme results/qwen4-35b-a3b/README.md
                                                     # refill every <!-- table:NAME --> ... <!-- /table:NAME --> block

eval/tables.json names the sets: which result file is which row, how many seeds to use, which row is the baseline.
One row per variant:

  leak or broken   answers with a leak by the thread rule of detect.py, or empty, or looping; the headline number
  95% by prompt    interval of that rate from resampling whole prompts (answers to one prompt are not independent)
  strict           the same without capitalised Latin words (names, acronyms) and units
  broken           empty or looping answers alone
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
                   and that the answer does not define; an answer without a Python block fails)

A set with "code": true gets one more table: the state of every answer to a control that asks for code.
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
    if code_check.wants_code(row):
        res = code_check.check_answer(row.get("text"))
        if res["state"] != "ok":
            return False, list(why) + ["code: " + res["state"] + (f" `{res['detail']}`" if res["detail"] else "")]
    return passed, why


def score(path, first_seeds=0, langs=None, skip=(), checks=None):
    rows = detect.load([path], first_seeds)
    s = dict(bad={}, strict=0, thread=0, broken=0, cols=collections.Counter(), items=0, tokens=[], per_lang=collections.Counter(),
             n_lang=collections.Counter(), ok=0, controls=0, fails=[], counted_tokens=0)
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
            passed, why = check_control(r) if "text" in r or r.get("tool_calls") else (False, [r.get("error", "no answer")])
            s["controls"] += 1
            s["ok"] += passed
            if code_check.wants_code(r):
                s.setdefault("code", []).append(code_check.check_answer(r.get("text")))
            s.setdefault("ctl", []).append((r["id"], passed))
            if not passed:
                s["fails"].append(f"{r['id']} ({'; '.join(why)})")
            continue
        if "text" not in r or r["lang"] not in detect.LANGS:
            continue
        a = detect.analyse(r["lang"], r["text"], r.get("prompt", ""))
        th, st = detect.summarise(r["lang"], a)
        br = bool(detect.broken_reason(r["text"]))
        s["bad"][(r["lang"], r["id"], r.get("seed"))] = th or br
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
            s["counted_tokens"] += r.get("n_tokens") or 0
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
    g = by_prompt(s)
    keys = sorted(g)
    return boot(lambda ks: sum(sum(g[k]) for k in ks) / max(1, sum(len(g[k]) for k in ks)), keys)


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
    out = ["\nControls that ask for code, by the state of their Python blocks (eval/code_check.py):\n",
           "| Variant | Code answers | ok | Does not parse | Undefined name | No Python block | Name not ASCII |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    for label, s in rows:
        c = collections.Counter(x["state"] for x in s.get("code", []))
        out.append(f"| {label} | {len(s.get('code', []))} | {c['ok']} | {c['does not parse']} | {c['undefined name']} | "
                   f"{c['no Python block']} | {sum(x['name_not_ascii'] for x in s.get('code', []))} |")
    return out


HOLD = ()   # parts of result paths that are left out (rows of a later release); set from the spec in main()


def table(name, spec, root, bare=False):
    """bare: for the README - no heading and no list of rows that have no result file yet."""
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
            out.append(f"| {label} | {s['ok']}/{s['controls']} | " + " | ".join(cells) + " |")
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
    out.append("| Variant | Answers | Leak or broken | 95% by prompt | Strict | Broken | CJK | Glued | Latin word | English | "
               "Per 1k tokens | Tokens | Fixed / broken | Prompts fewer / more | p by prompt | Controls |")
    out.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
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
                   f"{1000 * s['items'] / max(1, s['counted_tokens']):.2f} | {statistics.median(s['tokens']) if s['tokens'] else 0:.0f} | "
                   f"{cmp_cells} | {s['ok']}/{s['controls']} |")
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
    ap.add_argument("--all", action="store_true", help="also the rows the spec holds back for a later release")
    a = ap.parse_args()
    with open(a.spec, encoding="utf8") as f:
        whole = json.load(f)
    spec, root = whole["sets"], os.path.join(ROOT, whole.get("root", "results"))
    global HOLD
    HOLD = () if a.all else tuple(whole.get("hold_back") or ())
    if a.readme:
        with open(a.readme, encoding="utf8") as f:
            doc = f.read()
        for name in re.findall(r"<!-- table:(\w+) -->", doc):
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
