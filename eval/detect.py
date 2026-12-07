"""Language-leak detector and scorer.

  python -X utf8 eval/detect.py out/run1/*.jsonl            # tables per variant and language
  python -X utf8 eval/detect.py out/run1/*.jsonl --show 5   # also print leaking fragments

Input: JSONL written by run_eval.py, one answer per line:
  {"variant", "lang", "id", "kind": "short"|"long"|"control", "seed", "prompt", "text", "tool_calls", "tok_s", ...}

One number cannot match every report in QwenLM/Qwen4#15, because the reports count differently. So each answer gets
separate columns, and two summary rules are derived from them:

  cjk           Han / kana / Hangul characters that the answer's language does not use. For Japanese only Han forms
                outside JIS X 0208 count, for Traditional Chinese only Simplified-only forms, for Simplified Chinese none.
  other         letters of any other script that is neither the language's own nor Latin (Cyrillic in German, Arabic in
                Greek, Thai in Russian ...).
  glued         a word that mixes the language's script with Latin letters ("расположеныspecialные", "lightный");
                for Thai a lowercase Latin run touching a Thai letter; for Latin-script languages a word mixing Latin with
                another script ("民主atische"). Not defined for Japanese and Chinese.
  latin_mid     non-Latin languages written with spaces: a Latin word of 3+ letters between two native words, outside
                (parentheses), quotes, bold and code. This is the rule of the Russian report.
  latin_lower   non-Latin languages: a lowercase Latin word of 3+ letters that the prompt did not contain, outside code,
                not a unit. This is the "strict" count of yi-sudo/qwen4-langfix (names, acronyms, units are not leaks).
  english       Latin-script languages other than English: words from a short list of common English function words
                that are not words of that language. A lower bound, like the list used in the German report (eres2k).

  any_thread    cjk or other or glued or latin_mid (latin_lower for Thai / Japanese / Chinese) or english
  any_strict    the same, but a Latin or English word counts only if it is lowercase and not a unit, so names,
                acronyms and units are not leaks
  broken        the answer is empty or loops (one stretch repeated 8+ times in a row). Such an answer may hold no
                foreign letter at all, so it has its own column, and "leak or broken" is the headline number

Controls (code, requested English / Chinese / Japanese, brand names, tool calls) are scored pass / fail by their own
checks and are not part of the leak rates.
"""
import argparse
import collections
import glob
import json
import os
import re
import statistics
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lfcore import LANGS, han_is_leak, script_of, scripts_in  # noqa: E402

CJK_SCRIPTS = ("han", "kana", "hangul")
UNITS = {"ml", "cm", "mm", "kg", "km", "mg", "kcal", "min", "sec", "cc", "dl", "kb", "mb", "gb", "tb", "hz", "khz", "mhz",
         "ghz", "db", "kwh", "mah", "rpm", "fps", "dpi", "ppm", "kpa", "nm", "px"}
ROMAN = re.compile(r"[IVXLCDM]+")

# Common English function words (3+ letters). Per language, the ones that are also words of that language are removed.
ENGLISH = set("""the and for not are can did had her how its new our out use was who why you any off yet way
with which would should could however because although though their there these those have been were what when where
while without within between through about always never often already much many very only other another every likely
probably whole previously simply actually especially usually really enough together different important people things
something nothing everything anything someone that they them than from into your must might does even such each both
some here used using make makes made take need needs want know think this will still also most just more less then thus
therefore moreover furthermore despite instead around across during since until against among towards upon whether
either neither rather quite almost perhaps maybe sometimes again away back down over well like isn't wouldn't doesn't
don't can't it's""".split())
ENGLISH_EXCLUDE = {
    "de": {"was", "her", "will", "still", "also", "most", "just", "back", "made", "fast"},
    "fr": {"for", "are", "use", "off", "important", "people", "simple", "que"},
    "es": {"are", "can", "use", "ante"},
    "hu": {"most"},
    "tr": {"her", "can", "not", "had"},
}


def is_wordch(ch):
    return unicodedata.category(ch)[0] in "LM"


def words(text):
    """[(start, end, word)] - runs of letters and combining marks; ' and ’ join letters inside a word."""
    out = []
    i, n = 0, len(text)
    while i < n:
        if is_wordch(text[i]):
            j = i + 1
            while j < n and (is_wordch(text[j]) or (text[j] in "'’" and j + 1 < n and is_wordch(text[j + 1]) and
                                                    script_of(text[j - 1]) == "latin")):
                j += 1
            out.append((i, j, text[i:j]))
            i = j
        else:
            i += 1
    return out


def word_scripts(w):
    return {s for s in (script_of(c) for c in w) if s}


THINK = re.compile(r"<think>.*?</think>", re.S)
CODE = re.compile(r"```.*?(?:```|\Z)|`[^`\n]*`", re.S)
URL = re.compile(r"\b(?:https?://|www\.)\S+|\b[\w.-]+\.(?:com|org|net|io|ru|de|fr|gr|jp|cn|kr|th|ua|uk|il|in)\b\S*")
QUOTED = re.compile(r"\([^)\n]*\)|（[^）\n]*）|«[^»\n]*»|\"[^\"\n]*\"|“[^”\n]*”|„[^“”\n]*[“”]|「[^」\n]*」|『[^』\n]*』|"
                    r"\*\*[^*\n]*\*\*|\*[^*\n]*\*")


def analyse(lang, text, prompt=""):
    """Leak columns for one answer. Returns dict of lists (the offending fragments)."""
    L = LANGS[lang]
    native = L["native"]
    text = THINK.sub(" ", text or "")
    body = URL.sub(" ", CODE.sub(" ", text))
    prompt_words = {w.lower() for _, _, w in words(prompt)}
    res = dict(cjk=[], other=[], glued=[], latin_mid=[], latin_lower=[], english=[])

    for i, ch in enumerate(body):
        s = script_of(ch)
        if not s or s in native and s != "han":
            continue
        if s == "greek" and not (i > 0 and script_of(body[i - 1]) == "greek") \
                and not (i + 1 < len(body) and script_of(body[i + 1]) == "greek"):
            continue   # a single Greek letter is a symbol (wavelength, pi, micro, delta), not a word in another script
        if s == "han":
            if han_is_leak(ch, L["han"]):
                res["cjk"].append(ch)
        elif s in CJK_SCRIPTS:
            res["cjk"].append(ch)
        elif s != "latin":
            res["other"].append(ch)

    ws = words(body)
    latin_native = "latin" in native
    # glued words
    if latin_native:
        for _, _, w in ws:
            sc = word_scripts(w)
            if "latin" in sc and len(sc) > 1:
                res["glued"].append(w)
    elif L["spaces"]:
        for _, _, w in ws:
            sc = word_scripts(w)
            if "latin" in sc and sc & native:
                if lang == "ko":
                    # Korean particles attach to Latin names and units ("iPhone을", "ml의"): only a lowercase
                    # Latin part of 3+ letters counts
                    parts = [m for m in re.findall(r"[A-Za-z]+", w) if len(m) >= 3 and m.islower() and m not in UNITS
                             and m not in prompt_words]
                    if not parts:
                        continue
                res["glued"].append(w)
    elif lang == "th":
        for m in re.finditer(r"[a-z]{2,}", body):
            a, b = m.start(), m.end()
            if (a > 0 and script_of(body[a - 1]) == "latin") or (b < len(body) and script_of(body[b]) == "latin"):
                continue
            touch = (a > 0 and script_of(body[a - 1]) == "thai") or (b < len(body) and script_of(body[b]) == "thai")
            if touch and m.group().lower() not in prompt_words and m.group() not in UNITS:
                res["glued"].append(body[max(0, a - 3):b + 3])

    if not latin_native:
        # lowercase Latin words (strict rule)
        for m in re.finditer(r"[a-z]{3,}", body):
            a0, b0 = m.start(), m.end()
            if (a0 > 0 and script_of(body[a0 - 1]) == "latin") or (b0 < len(body) and script_of(body[b0]) == "latin"):
                continue   # part of a longer Latin word (capitalised, camelCase, accented)
            w = m.group()
            if w not in prompt_words and w not in UNITS:
                res["latin_lower"].append(w)
        if L["spaces"]:
            # Latin word between two native words, outside brackets / quotes / bold (the Russian report's rule)
            stripped = QUOTED.sub(" ", body)
            for line in stripped.split("\n"):
                lw = [w for _, _, w in words(line)]
                for i in range(1, len(lw) - 1):
                    w = lw[i]
                    if len(w) >= 3 and word_scripts(w) == {"latin"} and not ROMAN.fullmatch(w) \
                            and word_scripts(lw[i - 1]) & native and word_scripts(lw[i + 1]) & native:
                        res["latin_mid"].append(w)
    elif lang != "en":
        bad = ENGLISH - ENGLISH_EXCLUDE.get(lang, set())
        stripped = QUOTED.sub(" ", body)
        for _, _, w in words(stripped):
            if w.lower() in bad and w.lower() not in prompt_words and not (len(w) > 1 and w.isupper()):
                res["english"].append(w)
    return res


def summarise(lang, a):
    """(any_thread, any_strict) for one analysed answer."""
    L = LANGS[lang]
    hard = bool(a["cjk"] or a["other"] or a["glued"])
    eng_strict = [w for w in a["english"] if w.islower()]
    if "latin" in L["native"]:
        return hard or bool(a["english"]), hard or bool(eng_strict)
    if not L["spaces"]:
        return hard or bool(a["latin_lower"]), hard or bool(a["latin_lower"])
    mid_strict = [w for w in a["latin_mid"] if w.islower() and w not in UNITS]
    return hard or bool(a["latin_mid"]), hard or bool(mid_strict)


LOOP = re.compile(r"(.{2,80}?)\1{7,}", re.S)


def broken_reason(text, tool_calls=None):
    """Why an answer is unusable whatever script it is in, or "" when it is a normal answer.

      empty   nothing but whitespace after the reasoning block (and no tool call)
      loop    one stretch of 2-80 characters that holds a letter, repeated 8 or more times in a row
              ("help help help ...", "MouseMoveMouseMove..."), in the text or in a tool call's arguments

    A looping answer often has no foreign letters at all, so the leak columns would call it clean."""
    body = THINK.sub(" ", text or "")
    if not body.strip() and not tool_calls:
        return "empty"
    for part in [body] + [((c.get("function") or {}).get("arguments") or "") for c in tool_calls or []]:
        for m in LOOP.finditer(part):
            if any(is_wordch(ch) for ch in m.group(1)):
                return "loop"
    return ""


def count_words(lang, text):
    body = CODE.sub(" ", THINK.sub(" ", text or ""))
    if LANGS[lang]["spaces"]:
        return len(words(body))
    return max(1, sum(scripts_in(body).values()) // 2)   # rough: two characters per word


# ---- controls --------------------------------------------------------------------------------------------------------
def check_control(row):
    """Returns (passed, [reasons])."""
    chk = row.get("check") or {}
    text = THINK.sub(" ", row.get("text") or "")
    why = []
    sc = scripts_in(text)
    for s, n in (chk.get("min_script") or {}).items():
        if sc.get(s, 0) < n:
            why.append(f"{s} letters {sc.get(s, 0)} < {n}")
    for group in chk.get("keywords") or []:
        alts = group if isinstance(group, list) else [group]
        if not any(k.lower() in text.lower() for k in alts):
            why.append(f"missing {alts[0]!r}")
    at_least = chk.get("keywords_min")   # {"n": 3, "of": [...]}: at least n different entries of the list are present
    if at_least:
        found = [k for k in at_least["of"] if k.lower() in text.lower()]
        if len(found) < at_least["n"]:
            why.append(f"only {len(found)} of the expected names, {at_least['n']} needed")
    b = broken_reason(row.get("text"), row.get("tool_calls"))
    if b:
        why.append(b)
    if chk.get("code_fence") and "```" not in text:
        why.append("no code block")
    for s in chk.get("max_script") or {}:
        if sc.get(s, 0) > chk["max_script"][s]:
            why.append(f"{s} letters {sc.get(s, 0)} > {chk['max_script'][s]}")
    if chk.get("tool_call"):
        calls = row.get("tool_calls") or []
        if not calls:
            why.append("no tool call")
        for c in calls:
            fn = c.get("function") or {}
            if chk["tool_call"] is not True and fn.get("name") != chk["tool_call"]:
                why.append(f"tool name {fn.get('name')!r}")
            try:
                args = json.loads(fn.get("arguments") or "")
                for k in chk.get("tool_args") or []:
                    if k not in args:
                        why.append(f"tool argument {k!r} missing")
            except (ValueError, TypeError):
                why.append("tool arguments are not valid JSON")
        if row.get("finish_reason") == "length":
            why.append("cut off by max_tokens")
    return not why, why


# ---- report ----------------------------------------------------------------------------------------------------------
def load(paths, first_seeds=0):
    """Rows of all files. first_seeds=N keeps only the N lowest seeds of every prompt, so a file that was extended
    with more seeds later can still be scored as the smaller run it started as."""
    rows = []
    for p in paths:
        for f in sorted(glob.glob(p)) or [p]:
            with open(f, encoding="utf8") as fh:
                rows += [json.loads(line) for line in fh if line.strip()]
    if first_seeds:
        seeds = collections.defaultdict(set)
        for r in rows:
            seeds[(r["lang"], r["id"])].add(r.get("seed"))
        keep = {k: set(sorted(v)[:first_seeds]) for k, v in seeds.items()}
        rows = [r for r in rows if r.get("seed") in keep[(r["lang"], r["id"])]]
    return rows


def report(rows, show=0, kinds=("short", "long"), base=None):
    out = []
    variants = list(dict.fromkeys(r["variant"] for r in rows))
    variants.sort(key=lambda v: (not v.startswith("stock"), ))   # the unmodified model is the baseline
    langs = [code for code in LANGS if any(r["lang"] == code and r["kind"] != "control" for r in rows)]
    table = collections.defaultdict(lambda: collections.Counter())
    frags = collections.defaultdict(list)
    for r in rows:
        if r["kind"] == "control" or "text" not in r or r["lang"] not in LANGS:
            continue
        a = analyse(r["lang"], r["text"], r.get("prompt", ""))
        th, st = summarise(r["lang"], a)
        bad = bool(broken_reason(r["text"]))
        for key in ((r["variant"], r["lang"], "all"), (r["variant"], r["lang"], r["kind"]),
                    (r["variant"], "ALL", "all"), (r["variant"], "ALL", r["kind"])):
            c = table[key]
            c["n"] += 1
            c["thread"] += th
            c["strict"] += st
            c["broken"] += bad
            c["thread_or_broken"] += th or bad
            for k, v in a.items():
                c[k] += bool(v)
                c[k + "_items"] += len(v)
            c["words"] += count_words(r["lang"], r["text"])
        if th or st:
            for k, v in a.items():
                frags[(r["variant"], r["lang"])] += [f"{k}:{x}" for x in v[:3]]

    cols = ["cjk", "other", "glued", "latin_mid", "latin_lower", "english"]
    for kind in ("all",) + tuple(kinds):
        out.append(f"\n### Answers with leaks ({'all prompts' if kind == 'all' else kind + ' prompts'})\n")
        out.append("| variant | lang | n | " + " | ".join(cols) + " | any (thread rule) | any (strict) | broken | leak or broken | leak items / 1000 words |")
        out.append("|---|---|---:|" + "---:|" * (len(cols) + 5))
        for v in variants:
            for lg in langs + ["ALL"]:
                c = table.get((v, lg, kind))
                if not c:
                    continue
                items = sum(c[k + "_items"] for k in ("cjk", "other", "glued", "latin_lower", "english"))
                out.append(f"| {v} | {lg} | {c['n']} | " + " | ".join(str(c[k]) for k in cols) +
                           f" | {c['thread']} | {c['strict']} | {c['broken']} | {c['thread_or_broken']} | {1000 * items / max(1, c['words']):.1f} |")
    # paired comparison against the first variant, or against the one named with --base
    base = base if base in variants else (variants[0] if variants else None)
    if len(variants) > 1:
        key = lambda r: (r["lang"], r["id"], r.get("seed"), r.get("sampling"))  # noqa: E731
        flag = {}
        for r in rows:
            if r["kind"] != "control" and "text" in r and r["lang"] in LANGS:
                flag[(r["variant"],) + key(r)] = (summarise(r["lang"], analyse(r["lang"], r["text"], r.get("prompt", "")))[0]
                                                  or bool(broken_reason(r["text"])))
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
            out.append(f"| {v} | {pairs} | {fixed} | {broken} | {sign_test(fixed, broken):.3g} "
                       f"| {fewer} | {more} | {sign_test(fewer, more):.3g} |")
    # controls
    ctl = [r for r in rows if r["kind"] == "control"]
    if ctl:
        out.append("\n### Controls (must keep working)\n")
        ids = list(dict.fromkeys(r["id"] for r in ctl))
        out.append("| variant | passed | failed controls |")
        out.append("|---|---:|---|")
        for v in variants:
            mine = [r for r in ctl if r["variant"] == v]
            fails = []
            ok = 0
            for r in mine:
                p, why = check_control(r) if "text" in r or r.get("tool_calls") else (False, [r.get("error", "no answer")])
                ok += p
                if not p:
                    fails.append(f"{r['id']} ({'; '.join(why)})")
            out.append(f"| {v} | {ok}/{len(mine)} | {', '.join(fails[:8])} |")
        del ids
    # speed
    sp = collections.defaultdict(list)
    for r in rows:
        if r.get("tok_s") and r.get("n_tokens", 0) >= 100:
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


def sign_test(a, b):
    """Two-sided exact sign test for a fixed vs b broken pairs."""
    from math import comb
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--show", type=int, default=0, help="print up to N*4 leaking fragments per variant and language")
    ap.add_argument("--out", help="also write the report to this Markdown file")
    ap.add_argument("--first-seeds", type=int, default=0, help="score only the N lowest seeds of every prompt")
    ap.add_argument("--base", help="pair every variant against this one instead of the unmodified model")
    a = ap.parse_args()
    rows = load(a.files, a.first_seeds)
    rep = report(rows, a.show, base=a.base)
    print(rep)
    if a.out:
        with open(a.out, "w", encoding="utf8") as f:
            f.write(rep + "\n")


if __name__ == "__main__":
    main()
