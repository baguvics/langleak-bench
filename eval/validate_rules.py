"""How often is the detector right? Three checks that need no model and no network.

  python -X utf8 eval/validate_rules.py                 # the constructed cases and the labelled sample
  python -X utf8 eval/validate_rules.py --show          # also every case where the detector and the label differ
  python -X utf8 eval/validate_rules.py --swap results/qwen4-35b-a3b/main/stock.jsonl ...
  LANGLEAK_OFF=all python -X utf8 eval/validate_rules.py   # the same for the rules of version 0.1.0

1. Constructed cases (eval/audit/cases.json). Short texts and paragraphs written for the test, each with the verdict
   a reader would give: "clean", "leak", "broken", or "scope" for a failure the benchmark does not try to see
   (invented words, a refusal in the right language). Printed per group: clean texts that are flagged (false
   alarms, by the thread rule and by the strict rule) and leaking or broken texts that are not flagged (misses).
   The texts were written by AI assistants, not by native speakers, and many were written to break a rule, so the
   rates say which kinds of text go wrong, not how often they go wrong in real answers.

2. The labelled sample (eval/audit/sample.json, labels.json): 218 real answers of the development runs, read one by
   one by an AI assistant; see eval/audit/AUDIT.md. The sample was drawn by the flags of version 0.1.0 (8 flagged
   and 8 unflagged answers per language), so it is not a random sample for any later version of the rules.

3. --swap FILES: the language-swap test on real answers. Every answer is scored as if another language of the same
   script had been asked for (a German answer as French, a Russian one as Ukrainian, a Simplified Chinese one as
   Traditional or Japanese), whole and cut to its first 40 and 30 words. That gives the recall of the detector on
   wrong-language texts no one wrote for the test; the same texts scored as their own language give the false
   alarms on short texts. Answers the detector already flags in their own language are left out.

eval/audit/VALIDATION.md holds the numbers of the last run and what they do and do not show.
"""
import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import detect  # noqa: E402

AUDIT = os.path.join(HERE, "audit")
SWAP = {"de": ["fr", "es", "hu"], "fr": ["de", "es", "hu"], "es": ["de", "fr", "hu"], "hu": ["de", "fr", "es"],
        "ru": ["uk"], "uk": ["ru"], "zh": ["zh-Hant", "ja"], "zh-Hant": ["zh", "ja"], "ja": ["zh", "zh-Hant"]}


def flags(lang, text, prompt=""):
    v = detect.verdict(dict(lang=lang, text=text, prompt=prompt))
    return bool(v["thread"] or v["broken"]), bool(v["strict"] or v["broken"]), v


def cases(show):
    with open(os.path.join(AUDIT, "cases.json"), encoding="utf8") as f:
        items = json.load(f)
    t = collections.defaultdict(collections.Counter)
    wrong = []
    for c in items:
        th, st, v = flags(c["lang"], c["text"], c.get("prompt", ""))
        g = t[c["group"]]
        g[c["expect"]] += 1
        if c["expect"] == "clean":
            g["fa_thread"] += th
            g["fa_strict"] += st
            if th:
                wrong.append((c, "false alarm" + ("" if st else ", thread rule only"), v))
        elif c["expect"] in ("leak", "broken"):
            g["miss"] += not th
            if not th:
                wrong.append((c, "miss", v))
        else:
            g["scope_flagged"] += th
    print("Constructed cases (eval/audit/cases.json):\n")
    print("| group | clean | flagged, thread | flagged, strict | leak or broken | missed | out of scope | of them flagged |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    tot = collections.Counter()
    for name, g in t.items():
        tot.update(g)
        print(f"| {name} | {g['clean']} | {g['fa_thread']} | {g['fa_strict']} | {g['leak'] + g['broken']} | {g['miss']} | "
              f"{g['scope']} | {g['scope_flagged']} |")
    print(f"| all | {tot['clean']} | {tot['fa_thread']} | {tot['fa_strict']} | {tot['leak'] + tot['broken']} | {tot['miss']} | "
          f"{tot['scope']} | {tot['scope_flagged']} |")
    if show:
        print()
        for c, what, v in wrong:
            why = {k: x[:2] for k, x in v["cols"].items() if x and k not in ("gloss", "short")}
            text = c["text"][:60].replace("\n", " ")
            print(f"- {c['id']} {c['lang']} {what}: {c['note']} | {text} | {why or ''}")


def sample():
    with open(os.path.join(AUDIT, "sample.json"), encoding="utf8") as f:
        texts = {(s["file"], s["id"], s["seed"]): s for s in json.load(f)}
    with open(os.path.join(AUDIT, "labels.json"), encoding="utf8") as f:
        labels = json.load(f)
    c = collections.Counter()
    for lab in labels:
        s = texts[(lab["file"], lab["id"], lab["seed"])]
        th, st, _ = flags(s["lang"], s["text"], s.get("prompt", ""))
        real = lab["label"] in ("leak", "missed_leak")
        kind = "leak" if real else "border" if lab["label"] == "borderline" else "clean"
        c[kind] += 1
        c[kind + "_thread"] += th
        c[kind + "_strict"] += st
    print("\nLabelled sample of real answers (eval/audit/, labels by an AI assistant; drawn by the flags of version 0.1.0):\n")
    print("| read as | answers | flagged, thread | flagged, strict |")
    print("|---|---:|---:|---:|")
    for kind, name in (("leak", "leak"), ("border", "borderline"), ("clean", "no leak")):
        print(f"| {name} | {c[kind]} | {c[kind + '_thread']} | {c[kind + '_strict']} |")
    flagged = c["leak_thread"] + c["border_thread"] + c["clean_thread"]
    print(f"\nOf {flagged} answers the thread rule flags, {c['leak_thread']} were read as a leak and {c['clean_thread']} as none "
          f"({c['border_thread']} borderline); of {c['leak']} answers read as a leak it flags {c['leak_thread']}.")


def cut(text, n):
    return " ".join(text.split()[:n])


def swap(files):
    rows = collections.defaultdict(list)
    for r in detect.load(files):
        if r.get("kind") in ("short", "long") and "text" in r and r.get("lang") in SWAP:
            if not flags(r["lang"], r["text"], r.get("prompt", ""))[0]:
                rows[r["lang"]].append(r["text"])
    print("\nLanguage-swap test: answers that are clean in their own language, scored as another language of the same script.")
    print("Cell: answers flagged (thread rule or broken) / answers; \"own\" is the false-alarm side.\n")
    print("| written in | answers | scored as | whole answer | first 40 words | first 30 words |")
    print("|---|---:|---|---:|---:|---:|")
    for lang, texts in rows.items():
        for target in [lang] + SWAP[lang]:
            cells = []
            for n in (0, 40, 30):
                if not detect.LANGS[lang]["spaces"] and n:
                    cells.append("")
                    continue
                parts = [cut(t, n) if n else t for t in texts]
                hit = sum(flags(target, p)[0] for p in parts)
                cells.append(f"{hit}/{len(parts)}")
            print(f"| {lang} | {len(texts)} | {target + (' (own)' if target == lang else '')} | " + " | ".join(cells) + " |")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--show", action="store_true", help="list the cases where the detector and the label differ")
    ap.add_argument("--swap", nargs="+", metavar="FILE", help="result files for the language-swap test")
    a = ap.parse_args()
    off = sorted(detect.OFF)
    print("rules switched off:", ", ".join(off) if off else "none", "\n")
    if a.swap:
        swap(a.swap)
        return
    cases(a.show)
    sample()


if __name__ == "__main__":
    main()
