"""Rebuild everything after new rows, in one command: leaderboard.json, charts, the static pages for GitHub Pages
(docs/, committed) and for the Hugging Face Space, and the dataset folder. Nothing is uploaded.

  python -X utf8 leaderboard/export.py                 # -> docs/, out/hf/dataset/ and out/hf/space/
  python -X utf8 leaderboard/export.py --out DIR

Steps: build leaderboard.json and leaderboard.csv (eval/leaderboard.py), draw the charts
(eval/leaderboard_chart.py, needs matplotlib), then copy:

  dataset/  README.md (the card), results/leaderboard_rows.json, every answer file the rows name with its
            .meta.json and .labels.json, the WHAT.txt of its folder and the folders above, the README.md of its
            model folder, the record folders results/wave-*/, results/ngram-*/ and results/large-models/ of a batch of rows, the selection-note files of a requested row, and leaderboard/ (json, csv, charts)
            With results/thinking_rows.json also: that registry, leaderboard/thinking.json, the answer files of the
            thinking-on rows and conversations with their run records and rules (eval/thinking_board.py)
  space/    the static pages (sdk: static): the pages, README.md card with the main table, charts, leaderboard.json/.csv
  docs/     the same pages for GitHub Pages, with llms.txt, sitemap.xml and .nojekyll (leaderboard/build_site.py)

The output folders are rebuilt each time. Upload out/hf/ with `huggingface-cli upload` and commit docs/ once they
are approved.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def copy_tree(rel, dst_root):
    """Every file of a folder of the repository (no caches), at the same path under dst_root."""
    n = 0
    for dirpath, dirs, names in os.walk(os.path.join(ROOT, rel)):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for name in sorted(names):
            path = os.path.join(dirpath, name)
            copy(path, os.path.join(dst_root, os.path.relpath(path, ROOT)))
            n += 1
    return n


def thinking(rows_path, build, ds):
    """The thinking-on rows and the conversations: thinking.json into the build and the dataset, and beside it the
    registry, every answer file it names with its run record, and the rules. Returns thinking.json's path."""
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "eval", "thinking_board.py"), "--rows", rows_path,
                    "--out", build], check=True)
    with open(rows_path, encoding="utf8") as f:
        reg = json.load(f)
    copy(rows_path, os.path.join(ds, "results", "thinking_rows.json"))
    named = [(r["file"], r["twin"]) for r in reg["rows"]]
    named += [(c["base"], c["row"]) for c in reg.get("reruns", {}).get("comparisons", [])]
    for pair in named:
        for name in pair:
            if not name:
                continue
            stem = os.path.splitext(name)[0]
            for ext in (".jsonl", ".run.json", ".meta.json"):
                src = os.path.join(ROOT, "results", stem + ext)
                if os.path.exists(src):
                    copy(src, os.path.join(ds, "results", stem + ext))
            readme = os.path.join(ROOT, "results", os.path.dirname(name), "README.md")
            if os.path.exists(readme):
                copy(readme, os.path.join(ds, "results", os.path.dirname(name), "README.md"))
    # the folders of the models with a rule or a rerun of their own, the pilot with its rule, runs and result, and the tier's rule
    for rel in ("results/thinking-2026-12-23", "results/muse-glimmer-1.5", "results/mistral-5-nano", "results/nemotron-labs-cascade-3", "pilot/multiturn"):
        copy_tree(rel, ds)
    copy(os.path.join(ROOT, "eval", "thinking-tier-rule.md"), os.path.join(ds, "eval", "thinking-tier-rule.md"))
    path = os.path.join(build, "thinking.json")
    copy(path, os.path.join(ds, "leaderboard", "thinking.json"))
    return path


def missing_answers(pages, ds):
    """The files of the results dataset that a page links to and that are not in the export."""
    link = re.compile(r"datasets/Baguvics/langleak-bench-results/blob/main/([^\"#]+)")
    out = set()
    for name in sorted(os.listdir(pages)):
        if name.endswith(".html"):
            with open(os.path.join(pages, name), encoding="utf8") as f:
                out |= {p for p in link.findall(f.read()) if not os.path.exists(os.path.join(ds, p))}
    return sorted(out)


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
    tabs = []
    registry = os.path.join(ROOT, "results", "thinking_rows.json")
    if os.path.exists(registry):
        tabs = ["--thinking", thinking(registry, build, ds)]
    # the pages: GitHub Pages (docs/) and the static Space, from the same leaderboard.json
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_site.py"), "--lb",
                    os.path.join(build, "leaderboard.json"), "--charts", os.path.join(build, "charts"),
                    "--pages", a.pages, "--space", sp] + tabs, check=True)
    gone = missing_answers(a.pages, ds)
    if gone:
        raise SystemExit(f"the pages link to {len(gone)} answer files that are not in the dataset export: {gone[:5]}")
    print(f"dataset: {ds} ({n} result files)")
    print(f"space:   {sp}  (static: open index.html)")
    print(f"pages:   {a.pages}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
