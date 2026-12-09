"""Assemble the Hugging Face dataset and Space folders from this checkout. Nothing is uploaded.

  python -X utf8 leaderboard/export.py                 # -> out/hf/dataset/ and out/hf/space/
  python -X utf8 leaderboard/export.py --out DIR

Steps: build leaderboard.json and leaderboard.csv (eval/leaderboard.py), draw the charts
(eval/leaderboard_chart.py, needs matplotlib), then copy:

  dataset/  README.md (the card), results/leaderboard_rows.json, every answer file the rows name with its
            .meta.json and .labels.json, the WHAT.txt of its folder and the folders above, the README.md of its
            model folder, and leaderboard/ (json, csv, charts)
  space/    app.py, README.md, requirements.txt, leaderboard.json, hero-debates.png

The folders are rebuilt from scratch each time. Upload them with `huggingface-cli upload` once they are approved.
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
    for model_dir in sorted({r["file"].split("/")[0] for r in rows}):
        readme = os.path.join(ROOT, "results", model_dir, "README.md")
        if os.path.exists(readme):
            copy(readme, os.path.join(ds, "results", model_dir, "README.md"))
    for name in ("leaderboard.json", "leaderboard.csv"):
        copy(os.path.join(build, name), os.path.join(ds, "leaderboard", name))
    shutil.copytree(os.path.join(build, "charts"), os.path.join(ds, "leaderboard", "charts"))
    # space
    for name in ("app.py", "README.md", "requirements.txt"):
        copy(os.path.join(HERE, "space", name), os.path.join(sp, name))
    copy(os.path.join(build, "leaderboard.json"), os.path.join(sp, "leaderboard.json"))
    copy(os.path.join(build, "charts", "hero-debates.png"), os.path.join(sp, "hero-debates.png"))
    print(f"dataset: {ds} ({n} result files)")
    print(f"space:   {sp}  (run: cd {sp} && python app.py)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
