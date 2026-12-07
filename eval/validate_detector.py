"""Check the detector against public raw answers with known counts (no model needed).

  python -X utf8 eval/validate_detector.py third_party/qwen4-langfix/results

Uses the raw outputs published in yi-sudo/qwen4-langfix (Apache-2.0):
  leak210_base.json / leak210_fix.json   7 languages x 30 answers, each with that repo's own leak list
  community_base.json / community_fix.json   re-runs of the tests posted in QwenLM/Qwen4#15

For leak210 the reference label is "the published leak list is not empty". That repo counts foreign scripts, plus
lowercase Latin words for the non-Latin languages; the same columns of our detector should agree on nearly every
answer. Disagreements are printed so they can be read (known one: for Japanese we also flag Chinese-only forms such
as 步 / 您 / 每, which that repo's Simplified-only test lets through). For the community sets we print our counts next
to the counts published in that repo's README.
"""
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from detect import analyse, summarise  # noqa: E402

MAP = {"zh": "zh-Hant"}   # the leak210 Chinese prompts are Traditional Chinese
PUBLISHED = {  # README of yi-sudo/qwen4-langfix: (off, on)
    "leak210": ("85/210", "11/210"),
    "russian": ("38/48, original rule 39/48", "9/48, original rule 16/48"),
    "greek": ("16/50, original rule 19/50", "5/50, original rule 9/50"),
    "german": ("CJK 9/12, English 7/12", "CJK 0/12, English 8/12"),
    "hungarian": ("Han 3/24", "Han 1/24"),
    "lora_thai": ("Han 10/16", "Han 1/16"),
    "lora_ko": ("Han 28/45", "Han 2/45"),
    "lora_tw": ("Simplified 13/16", "Simplified 1/16"),
    "cyberq_rec": ("Simplified 28/30", "Simplified 0/30"),
}
COMMUNITY_LANG = {"russian": "ru", "greek": "el", "german": "de", "hungarian": "hu", "lora_thai": "th", "lora_ko": "ko",
                  "lora_tw": "zh-Hant", "cyberq_rec": "zh-Hant", "cyberq_t0": "zh-Hant"}


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "third_party/qwen4-langfix/results"
    ok = True
    for tag, which in (("base", 0), ("fix", 1)):
        rows = json.load(open(os.path.join(d, f"leak210_{tag}.json"), encoding="utf8"))
        agree = 0
        ref_n = ours_n = 0
        per = collections.defaultdict(lambda: [0, 0, 0])
        diffs = []
        for r in rows:
            lang = MAP.get(r["lang"], r["lang"])
            a = analyse(lang, r["text"])
            # that repo counts only foreign scripts for German and Spanish, and lowercase Latin words anywhere for the rest
            if lang in ("de", "es"):
                ours = bool(a["cjk"] or a["other"])
            else:
                ours = bool(a["cjk"] or a["other"] or a["latin_lower"])
            ref = bool(r["leaks"])
            ref_n += ref
            ours_n += ours
            agree += ours == ref
            p = per[r["lang"]]
            p[0] += 1
            p[1] += ref
            p[2] += ours
            if ours != ref:
                diffs.append((r["lang"], "ref" if ref else "ours", r["leaks"][:4] if ref else {k: v[:3] for k, v in a.items() if v}))
        print(f"leak210_{tag}: published {PUBLISHED['leak210'][which]}; reference labels {ref_n}/{len(rows)}; "
              f"ours (scripts + lowercase Latin) {ours_n}/{len(rows)}; agreement {agree}/{len(rows)}")
        print("   per language (n, reference, ours): " + "  ".join(f"{k} {v[0]}/{v[1]}/{v[2]}" for k, v in per.items()))
        for x in diffs[:12]:
            print("   differs:", x)
        ok &= agree >= 0.95 * len(rows)
    for tag, which in (("base", 0), ("fix", 1)):
        rows = json.load(open(os.path.join(d, f"community_{tag}.json"), encoding="utf8"))
        by = collections.defaultdict(list)
        for r in rows:
            by[r["test"]].append(r)
        print(f"community_{tag}:")
        for test, lang in COMMUNITY_LANG.items():
            if test not in by:
                continue
            c = collections.Counter()
            for r in by[test]:
                a = analyse(lang, r["text"], r.get("q", ""))
                th, st = summarise(lang, a)
                c["thread"] += th
                c["strict"] += st
                for k, v in a.items():
                    c[k] += bool(v)
                    c[k + "_n"] += len(v)
            n = len(by[test])
            print(f"   {test:11s} n={n:2d}  cjk {c['cjk']:2d}  other {c['other']:2d}  glued {c['glued']:2d}  latin_mid {c['latin_mid']:2d}  "
                  f"latin_lower {c['latin_lower']:2d}  english {c['english']:2d} ({c['english_n']} words)  "
                  f"any thread/strict {c['thread']}/{c['strict']}   published: {PUBLISHED.get(test, ('', ''))[which]}")
    print("OK" if ok else "CHECK THE DIFFERENCES ABOVE")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
