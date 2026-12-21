"""Rebuild everything after new rows, in one command: leaderboard.json, charts, the static page for GitHub Pages
(docs/, committed) and for the Hugging Face Space, and the dataset folder. Nothing is uploaded.

  python -X utf8 leaderboard/export.py                 # -> docs/, out/hf/dataset/ and out/hf/space/
  python -X utf8 leaderboard/export.py --out DIR

Steps: build leaderboard.json and leaderboard.csv (eval/leaderboard.py), draw the charts
(eval/leaderboard_chart.py, needs matplotlib), then copy:

  dataset/  README.md (the card), results/leaderboard_rows.json, every answer file the rows name with its
            .meta.json and .labels.json, the WHAT.txt of its folder and the folders above, the README.md of its
            model folder, the record folders results/wave-*/, results/ngram-*/ and results/large-models/ of a batch of rows, the selection-note files of a requested row, and leaderboard/ (json, csv, charts)
  space/    the static page (sdk: static): index.html, README.md card with the main table, charts, leaderboard.json/.csv
  docs/     the same page for GitHub Pages, with llms.txt, sitemap.xml and .nojekyll (leaderboard/build_site.py)

The output folders are rebuilt each time. Upload out/hf/ with `huggingface-cli upload` and commit docs/ once they
are approved.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "hf"))
    ap.add_argument("--column", default="words", help="the column the charts show")
    ap.add_argument("--pages", default=os.path.join(ROOT, "docs"), help="the GitHub Pages folder (committed)")
    a = ap.parse_args(argv)
    build = os.path.join(a.out, "build")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "eval", "leaderboard.py"), "--out", build], check=True)
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "eval", "leaderboard_chart.py"), "--lb",
                    os.path.join(build, "leaderboard.json"), "--out", os.path.join(build, "charts"),
                    "--column", a.column], check=True)
    ds, sp = os.path.join(a.out, "dataset"), os.path.join(a.out, "space")
    for d in (ds, sp):
        if os.path.isdir(d):
            shutil.rmtree(d)
    # dataset
    copy(os.path.join(HERE, "dataset", "README.md"), os.path.join(ds, "README.md"))
    rows_path = os.path.join(ROOT, "results", "leaderboard_rows.json")
    copy(rows_path, os.path.join(ds, "results", "leaderboard_rows.json"))
    with open(rows_path, encoding="utf8") as f:
        rows = json.load(f)["rows"]
    n = 0
    for r in rows:
        src = os.path.join(ROOT, "results", r["file"])
        stem = os.path.splitext(r["file"])[0]
        for ext in (".jsonl", ".meta.json", ".labels.json"):
            if os.path.exists(os.path.join(ROOT, "results", stem + ext)):
                copy(os.path.join(ROOT, "results", stem + ext), os.path.join(ds, "results", stem + ext))
                n += 1
        # the WHAT.txt of the file's folder and of every folder above it up to results/
        rel = os.path.dirname(r["file"])
        while rel:
            what = os.path.join(ROOT, "results", rel, "WHAT.txt")
            if os.path.exists(what):
                copy(what, os.path.join(ds, "results", rel, "WHAT.txt"))
            rel = os.path.dirname(rel)
    # the record of a batch of rows (results/wave-*/, results/ngram-*/, results/large-models/: rules, listings, every
    # row, the tests) is cited by the cards and the WHAT.txt files
    for rec in sorted(os.listdir(os.path.join(ROOT, "results"))):
        rec_dir = os.path.join(ROOT, "results", rec)
        if (rec.startswith(("wave-", "ngram-")) or rec == "large-models") and os.path.isdir(rec_dir):
            for dirpath, _, names in os.walk(rec_dir):
                for name in sorted(names):
                    rel = os.path.relpath(os.path.join(dirpath, name), os.path.join(ROOT, "results"))
                    copy(os.path.join(dirpath, name), os.path.join(ds, "results", rel))
                    n += 1
    # a dated selection note of a requested row (results/<model>/selection-note-*), cited by the model's README
    for model_dir in sorted({r["file"].split("/")[0] for r in rows}):
        d = os.path.join(ROOT, "results", model_dir)
        for name in sorted(os.listdir(d)):
            if name.startswith("selection-note"):
                copy(os.path.join(d, name), os.path.join(ds, "results", model_dir, name))
    for model_dir in sorted({r["file"].split("/")[0] for r in rows}):
        readme = os.path.join(ROOT, "results", model_dir, "README.md")
        if os.path.exists(readme):
            copy(readme, os.path.join(ds, "results", model_dir, "README.md"))
    for name in ("leaderboard.json", "leaderboard.csv"):
        copy(os.path.join(build, name), os.path.join(ds, "leaderboard", name))
    shutil.copytree(os.path.join(build, "charts"), os.path.join(ds, "leaderboard", "charts"))
    # the page: GitHub Pages (docs/) and the static Space, from the same leaderboard.json
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_site.py"), "--lb",
                    os.path.join(build, "leaderboard.json"), "--charts", os.path.join(build, "charts"),
                    "--pages", a.pages, "--space", sp], check=True)
    print(f"dataset: {ds} ({n} result files)")
    print(f"space:   {sp}  (static: open index.html)")
    print(f"pages:   {a.pages}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
