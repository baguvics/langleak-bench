"""Score result files with the metrics of the Language Confusion Benchmark (Marchisio et al. 2024), as a second
detector that had no part in building the training pairs.

  python -X utf8 eval/score_lcb.py --lcb /path/to/language-confusion main
  python -X utf8 eval/score_lcb.py --lcb /path/to/language-confusion six --per-language

--lcb is a checkout of https://github.com/for-ai/language-confusion (Apache-2.0) prepared as its README says: the
fastText model `lid.176.bin` and the English word list `words` lie in that folder, and `fasttext` and the other
packages of its requirements.txt are installed. Its compute_metrics.py is imported unchanged.
The set names and files come from eval/tables.json; controls are left out.

  LPR   share of answers whose every line is in the right language (fastText)
  WPR   share of answers without an English dictionary word; defined for ar, hi, ja, ko, ru, zh only
  LCPR  harmonic mean of the two

Traditional Chinese is scored as zh (fastText has one label) and kept as its own group in the per-language table.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import detect  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sets", nargs="+")
    ap.add_argument("--lcb", required=True)
    ap.add_argument("--data", help="folder with lid.176.bin and words, when it is not the checkout itself")
    ap.add_argument("--spec", default=os.path.join(HERE, "tables.json"))
    ap.add_argument("--per-language", action="store_true")
    ap.add_argument("--all", action="store_true", help="also the rows the spec holds back for a later release")
    a = ap.parse_args()
    with open(a.spec, encoding="utf8") as f:
        whole = json.load(f)
    root = os.path.join(ROOT, whole.get("root", "results"))
    sys.path.insert(0, os.path.abspath(a.lcb))
    os.chdir(a.data or a.lcb)   # compute_metrics.py opens its two data files by relative path
    import compute_metrics as cm

    for name in a.sets:
        spec = whole["sets"][name]
        print(f"\n### {spec.get('title', name)}\n")
        print("| Variant | Answers | LPR | WPR | LCPR |")
        print("|---|---:|---:|---:|---:|")
        per = {}
        for label, path in spec["rows"]:
            if not a.all and any(h in path for h in whole.get("hold_back") or ()):
                continue
            path = os.path.join(root, path)
            if not os.path.exists(path):
                continue
            rows = [r for r in detect.load([path], spec.get("first_seeds", 0)) if r["kind"] != "control" and "text" in r]
            outs = [dict(source="hant" if r["lang"] == "zh-Hant" else "main", language="zh" if r["lang"] == "zh-Hant" else r["lang"],
                         completion=r["text"]) for r in rows]
            m = cm.compute_all_metrics(outs)
            al = m[("all", "all")]
            lpr, wpr = al["lpr"], al.get("wpr", float("nan"))
            print(f"| {label} | {len(rows)} | {lpr:.1%} | {wpr:.1%} | {2 * lpr * wpr / (lpr + wpr) if lpr + wpr else 0:.1%} |")
            per[label] = {k: v for k, v in m.items() if "all" not in k}
        if a.per_language:
            keys = sorted({k for v in per.values() for k in v})
            head = [lang + ("-Hant" if src == "hant" else "") for src, lang in keys]
            for metric in ("lpr", "wpr"):
                print(f"\n{metric.upper()} per language:\n")
                print("| | " + " | ".join(head) + " |")
                print("|---|" + "---:|" * len(head))
                for label, v in per.items():
                    print(f"| {label} | " + " | ".join(f"{v[k][metric]:.0%}" if k in v and metric in v[k] else "-" for k in keys) + " |")


if __name__ == "__main__":
    main()
