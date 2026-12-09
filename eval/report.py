"""The report that eval/detect.py prints for result files: the leak table per variant and language, the paired
comparison against the unmodified model, the controls, the speed and, on request, flagged fragments.

  python -X utf8 eval/detect.py out/run1/*.jsonl            # prints this report

It only counts and prints what eval/detect.py decides (verdict(), check_control()); it was split out of detect.py
in version 0.3.1 so that the file that decides a score holds nothing else. `check` replaces the control check, for
example with tables.check_control, which also parses the code that a control asked for.
"""
import collections
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import detect  # noqa: E402


def report(rows, show=0, kinds=("short", "long"), base=None, check=None):
    check = check or detect.check_control   # tables.check_control adds the parse check of code answers
    out = []
    variants = list(dict.fromkeys(r["variant"] for r in rows))
    variants.sort(key=lambda v: (not v.startswith("stock"), ))   # the unmodified model is the baseline
    langs = [code for code in detect.LANGS if any(r["lang"] == code and r["kind"] != "control" for r in rows)]
    table = collections.defaultdict(lambda: collections.Counter())
    frags = collections.defaultdict(list)
    flag = {}
    for r in rows:
        if r["kind"] == "control" or "text" not in r or r["lang"] not in detect.LANGS:
            continue
        v = detect.verdict(r)
        a, th, st, bad = v["cols"], v["thread"], v["strict"], bool(v["broken"])
        flag[(r["variant"], r["lang"], r["id"], r.get("seed"), r.get("sampling"))] = v["bad"]
        for key in ((r["variant"], r["lang"], "all"), (r["variant"], r["lang"], r["kind"]),
                    (r["variant"], "ALL", "all"), (r["variant"], "ALL", r["kind"])):
            c = table[key]
            c["n"] += 1
            c["thread"] += th
            c["strict"] += st
            c["broken"] += bad
            c["thread_or_broken"] += th or bad
            c["cut"] += v["cut"]
            for k, x in a.items():
                c[k] += bool(x)
                c[k + "_items"] += len(x)
            c["words"] += detect.count_words(r["lang"], r["text"])
        if th or st:
            for k, x in a.items():
                if k not in ("gloss", "short"):
                    frags[(r["variant"], r["lang"])] += [f"{k}:{y}" for y in x[:3]]

    cols = ["cjk", "other", "glued", "latin_mid", "latin_run", "latin_lower", "english", "wrong_lang"]
    for kind in ("all",) + tuple(kinds):
        out.append(f"\n### Answers with leaks ({'all prompts' if kind == 'all' else kind + ' prompts'})\n")
        out.append("| variant | lang | n | " + " | ".join(cols) + " | any (thread rule) | any (strict) | broken | leak or broken "
                   "| leak items / 1000 words | gloss (not a leak) | short (not judged) | cut by the token limit |")
        out.append("|---|---|---:|" + "---:|" * (len(cols) + 8))
        for v in variants:
            for lg in langs + ["ALL"]:
                c = table.get((v, lg, kind))
                if not c:
                    continue
                items = sum(c[k + "_items"] for k in ("cjk", "other", "glued", "latin_lower", "english"))
                out.append(f"| {v} | {lg} | {c['n']} | " + " | ".join(str(c[k]) for k in cols) +
                           f" | {c['thread']} | {c['strict']} | {c['broken']} | {c['thread_or_broken']} "
                           f"| {1000 * items / max(1, c['words']):.1f} | {c['gloss']} | {c['short']} | {c['cut']} |")
    # paired comparison against the first variant, or against the one named with --base
    base = base if base in variants else (variants[0] if variants else None)
    if len(variants) > 1:
        out.append(f"\n### Paired against `{base}` (same prompt and seed; thread rule, a broken answer counts as a leak)\n")
        out.append("The last three columns count prompts instead of answers (all seeds of a prompt together), because answers "
                   "to one prompt are not independent.\n")
        out.append("| variant | pairs | fixed (leak -> clean) | broken (clean -> leak) | sign test p "
                   "| prompts with fewer leaks | prompts with more | sign test p |")
        out.append("|---|---:|---:|---:|---:|---:|---:|---:|")
        for v in [x for x in variants if x != base]:
            fixed = broken = pairs = 0
            per_prompt = collections.Counter()
            for k, b in flag.items():
                if k[0] != base or (v,) + k[1:] not in flag:
                    continue
                pairs += 1
                o = flag[(v,) + k[1:]]
                fixed += b and not o
                broken += o and not b
                per_prompt[k[1:3]] += int(o) - int(b)
            fewer = sum(d < 0 for d in per_prompt.values())
            more = sum(d > 0 for d in per_prompt.values())
            out.append(f"| {v} | {pairs} | {fixed} | {broken} | {detect.sign_test(fixed, broken):.3g} "
                       f"| {fewer} | {more} | {detect.sign_test(fewer, more):.3g} |")
    # controls
    ctl = [r for r in rows if r["kind"] == "control"]
    if ctl:
        out.append("\n### Controls (must keep working)\n")
        groups = list(dict.fromkeys(detect.control_group(r["id"]) for r in ctl))
        out.append("| variant | passed | " + " | ".join(groups) + " | not applicable | failed controls |")
        out.append("|---|---:|" + "---:|" * (len(groups) + 1) + "---|")
        for v in variants:
            mine = [r for r in ctl if r["variant"] == v]
            fails = []
            ok = na = 0
            per = collections.defaultdict(lambda: [0, 0])
            for r in mine:
                p, why = check(r) if "text" in r or r.get("tool_calls") or "skipped" in r \
                    else (False, [r.get("error", "no answer")])
                if p is None:
                    na += 1
                    continue
                ok += p
                per[detect.control_group(r["id"])][0] += p
                per[detect.control_group(r["id"])][1] += 1
                if not p:
                    fails.append(f"{r['id']} ({'; '.join(why)})")
            cells = " | ".join(f"{per[g][0]}/{per[g][1]}" if per[g][1] else "n/a" for g in groups)
            out.append(f"| {v} | {ok}/{len(mine) - na} | {cells} | {na} | {', '.join(fails[:8])} |")
    # speed
    sp = collections.defaultdict(list)
    for r in rows:
        if r.get("tok_s") and (r.get("n_tokens") or 0) >= 100:
            sp[r["variant"]].append(r["tok_s"])
    if sp:
        out.append("\n### Generation speed (answers of 100+ tokens)\n")
        out.append("| variant | median tok/s | vs first variant | answers |")
        out.append("|---|---:|---:|---:|")
        ref = statistics.median(sp[variants[0]]) if sp.get(variants[0]) else None
        for v in variants:
            if sp.get(v):
                m = statistics.median(sp[v])
                out.append(f"| {v} | {m:.1f} | {(m / ref - 1) * 100:+.1f}% | {len(sp[v])} |" if ref else f"| {v} | {m:.1f} | | {len(sp[v])} |")
    if show:
        out.append("\n### Leaking fragments\n")
        for (v, lg), fr in frags.items():
            out.append(f"- `{v}` {lg}: " + "  ".join(fr[:show * 4]))
    return "\n".join(out)
