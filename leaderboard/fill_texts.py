"""The numbers in the texts people read first, written from the board's data and never typed by hand.

  python -X utf8 leaderboard/fill_texts.py             # rewrite the blocks between <!-- fill:NAME --> marks
  python -X utf8 leaderboard/fill_texts.py --check     # change nothing; fail when a text is stale (CI)
  python -X utf8 leaderboard/fill_texts.py --check --release --built out/release   # before a release

The data is docs/leaderboard.json, the board the site shows. The blocks are in README.md, METHOD.md and
leaderboard/dataset/README.md. --check also looks for what went stale before: a detector version or a result typed into a
text, a link to a section that is gone, a README that grows back into a manual. --release adds that VERSION,
CITATION.cff and the CHANGELOG name one version, that nothing is "in preparation", that the tables of the result pages are what
eval/tables.py gives, and, with --built (the --out folder of leaderboard/export.py, its pages in DIR/pages), that docs/ is the
site built from the answers now. Results typed into METHOD.md, USAGE.md or the notes of the site are not seen.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, ROOT]
from site_data import Data, model_name  # noqa: E402

BOARD = os.path.join(ROOT, "docs", "leaderboard.json")
# The version whose detector scores the rows, with the score hash of its files (langleak_bench/stamp.py). A change of the
# detector changes the hash, and the check fails until both are set here.
DETECTOR = ("0.6.0", "cadde0ffea1e385ddf06a4ab86f88aa3f6a38a7a0ae881eac07e9802b7366375")
OLDEST = "0.2.0"   # the first version whose requests are the present ones
README_LIMIT = 14000   # bytes; details belong in METHOD.md and USAGE.md
FILLED = {"README.md": ["board"], "METHOD.md": ["comparable"], "leaderboard/dataset/README.md": ["comparable"]}
TEXTS = ["README.md", "METHOD.md", "USAGE.md", "SUBMITTING.md", "results/README.md", "leaderboard/dataset/README.md"]
# sections of the README of 0.6.0 that other pages link to; it keeps an anchor for each
OLD_ANCHORS = ["status", "gaming-the-benchmark", "the-detector-rules-and-limits", "versions", "version-020", "version-040",
               "results-across-models", "licence-and-citation"]
# the pages whose tables follow the present detector; the Qwen4 page is the record of 0.1.0 and is not among them
TABLES = ["results/README.md"] + [f"results/{m}/README.md" for m in (
    "gemma-4-e2b-it", "gemma4-26b-a4b", "ornith-1.5-35b-a3b", "ornith-1.5-9b", "qwen3.5-9b", "qwen3.6-35b-a3b", "qwen3.8-27b")]
OWN = "https://github.com/baguvics/langleak-bench/blob/main/"


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf8") as f:
        return f.read()


def version():
    return read("VERSION").strip()


def board(lb):
    d = Data(lb)
    ranked = [e for e in lb["boards"]["main"] if e.get("rank")]
    dev = len(lb["boards"]["main"]) - len(ranked)
    lines = [f"{len(ranked) + dev} models, unchanged weights, thinking off, 180 answers each. Counted: answers with a foreign word or "
             "character, or broken; lower is better. Ranks are ranges, because most neighbours cannot be told apart.", "",
             "| Rank | Model | Flagged of 180 | Share (95% range) | Quant | Engine |", "|---|---|---:|---:|---|---|"]
    for e in lb["boards"]["main"]:
        r = d.rows[e["id"]]
        c = r["ranked"]["columns"][d.col]
        cells = [str(e.get("rank") or "–").replace("-", "–"), model_name(r), str(c["k"]) if c["n"] == 180 else f"{c['k']} of {c['n']}",
                 f"{100 * c['k'] / c['n']:.0f}% ({100 * c['lo']:.0f}–{100 * c['hi']:.0f})", r.get("quant", ""), r["engine"]]
        lines.append("| " + " | ".join(x.replace("|", "/") for x in cells) + " |")
    if dev:
        lines += ["", "(dev): the detector's rules were tuned on this model's answers, so it has no rank."]
    return "\n".join(lines)


def comparable(lb):
    return (f"- Rows of benchmark {OLDEST} to {version()} were asked the same way and are scored with the detector of {DETECTOR[0]}, so they\n"
            "  are comparable. A change of the detector rescores every row from its stored answers, and the CHANGELOG of the\n"
            "  repository says what moved; a change of the prompts or token limits needs the rows asked again.")


BLOCKS = {"board": board, "comparable": comparable}


def mark(name):
    return re.compile(rf"(<!-- fill:{name} -->\n).*?(<!-- /fill:{name} -->)", re.S)


def filled(text, names, lb):
    for name in names:
        text, n = mark(name).subn(lambda m: m.group(1) + BLOCKS[name](lb) + "\n" + m.group(2), text)
        if n != 1:
            raise SystemExit(f"the marks of the block {name!r} stand {n} times in a text that needs them once")
    return text


def slugs(text):
    """The anchors GitHub gives the headings of a page, and the ones set by hand."""
    out, seen = set(re.findall(r'<a (?:name|id)="([^"]+)"', text)), {}
    body = re.sub(r"(?ms)^```.*?^```", "", text)
    for h in re.findall(r"(?m)^#{1,6} +(.+?) *$", body):
        h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h).replace("`", "").lower()
        s = re.sub(r"[^\w\- ]", "", h).replace(" ", "-")
        n = seen.get(s, 0)
        seen[s] = n + 1
        out.add(f"{s}-{n}" if n else s)
    return out


def links(path, text):
    """Links of a text to files of this repository that lead nowhere."""
    bad = []
    for target in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"(?ms)^ *```.*?^ *```", "", text)):
        if target.startswith(OWN):
            file, _, anchor = target[len(OWN):].partition("#")
        elif re.match(r"[a-z]+:", target):
            continue
        else:
            file, _, anchor = target.partition("#")
            file = os.path.normpath(os.path.join(os.path.dirname(path), file)).replace("\\", "/") if file else path
        if not os.path.exists(os.path.join(ROOT, file)):
            bad.append(f"{path}: {target}: no such file")
        elif anchor and file.endswith(".md") and anchor not in slugs(read(file)):
            bad.append(f"{path}: {target}: no such section")
    return bad


def stale(lb):
    """Everything that is out of date in the texts, as sentences."""
    bad = []
    from langleak_bench import stamp
    now = stamp.stamp()["score"]
    if now != DETECTOR[1]:
        bad.append(f"leaderboard/fill_texts.py: the detector files have the score hash {now}, DETECTOR names {DETECTOR}: set the version and the hash")
    section = re.search(rf"(?ms)^## {re.escape(DETECTOR[0])}$(.*?)(?=^## |\Z)", read("CHANGELOG.md"))
    if not section or "detector" not in section.group(1):
        bad.append(f"leaderboard/fill_texts.py: the CHANGELOG has no section {DETECTOR[0]} that names a change of the detector")
    for path in TEXTS:
        text = read(path)
        if path in FILLED and filled(text, FILLED[path], lb) != text:
            bad.append(f"{path}: a filled block is not what the board says: run leaderboard/fill_texts.py")
        typed = re.sub(r"(?s)<!-- fill:(\w+) -->.*?<!-- /fill:\1 -->", "", text)
        for m in re.finditer(r"detector of (?:version )?\d+\.\d+\.\d+", typed):
            bad.append(f"{path}: {m.group()!r} typed by hand")
        if path == "README.md":
            for m in re.finditer(r"\b\d+ of (?:180|540)\b|\b\d+ models\b", typed):
                bad.append(f"{path}: the result {m.group()!r} typed by hand")
            if len(text.encode("utf8")) > README_LIMIT:
                bad.append(f"{path}: {len(text.encode('utf8'))} bytes, the limit is {README_LIMIT}: move the details to METHOD.md or USAGE.md")
            bad += [f"{path}: the anchor #{x} is gone, other pages link to it" for x in OLD_ANCHORS if x not in slugs(text)]
            for target in re.findall(r"\]\(([^)\s]+)\)", text):
                if not re.match(r"https?:|#", target):
                    bad.append(f"{path}: {target}: PyPI shows this page, so its links have to be full addresses")
        bad += links(path, text)
    return bad


def undated(page):
    """A page without what differs between two builds of the same data: the day, and the size of a drawn picture."""
    page = re.sub(r"built \d{4}-\d\d-\d\d|\"dateModified\": \"\d{4}-\d\d-\d\d\"", "", page)
    return re.sub(r'(<img src="hero-debates\.svg") width="\d+" height="\d+"', r"\1", page)


def pages(built, docs):
    """The pages of docs/ that are not the ones built now."""
    bad = []
    for name in sorted(x for x in set(os.listdir(built)) | set(os.listdir(docs)) if x.endswith((".html", ".txt", ".csv", ".json"))
                       and not x.startswith("google")):
        got = []
        for folder in (built, docs):
            path = os.path.join(folder, name)
            if os.path.exists(path):
                with open(path, encoding="utf8") as f:
                    got.append(undated(f.read()))
        if len(got) != 2 or got[0] != got[1]:
            bad.append(f"docs/{name} is not the page built from the answers: export the pages again")
    return bad


def tables():
    """The result pages whose tables are not what eval/tables.py writes now."""
    def stands(path):
        with tempfile.TemporaryDirectory() as tmp:
            copy = os.path.join(tmp, "page.md")
            with open(copy, "w", encoding="utf8", newline="\n") as f:
                f.write(read(path))
            subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "eval", "tables.py"), "--readme", copy], check=True,
                           stdout=subprocess.DEVNULL)
            with open(copy, encoding="utf8") as f:
                return f.read() == read(path)
    with ThreadPoolExecutor(3) as pool:
        return [f"{path}: its tables are stale: python -X utf8 eval/tables.py --readme {path}"
                for path, ok in zip(TABLES, pool.map(stands, TABLES)) if not ok]


def names():
    """One version in VERSION, CITATION.cff and the CHANGELOG, and nothing in preparation."""
    bad, v = [], version()
    cff = re.search(r'(?m)^version: *"?([^"\s]+)', read("CITATION.cff")).group(1)
    top = re.search(r"(?m)^## (.+)$", read("CHANGELOG.md")).group(1).strip()
    if not cff == v == top:
        bad.append(f"VERSION is {v}, CITATION.cff {cff}, the first section of the CHANGELOG {top!r}")
    return bad + [f"{p}: says 'in preparation'" for p in TEXTS + ["CHANGELOG.md"] if "in preparation" in read(p).lower()]


def release(built):
    """What has to be true on the day of a release."""
    if not built:
        print("without --built the pages of docs/ are NOT compared with the answers")
    return names() + tables() + (pages(os.path.join(built, "pages"), os.path.join(ROOT, "docs")) if built else [])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--release", action="store_true", help="with --check: also what a release needs")
    ap.add_argument("--built", help="with --release: the --out folder of leaderboard/export.py, its pages in pages/")
    a = ap.parse_args(argv)
    if a.release and not a.check:
        ap.error("--release goes with --check")
    with open(BOARD, encoding="utf8") as f:
        lb = json.load(f)
    if not a.check:
        new = {path: filled(read(path), names, lb) for path, names in FILLED.items()}   # all of them before one is written
        for path, text in new.items():
            with open(os.path.join(ROOT, path), "w", encoding="utf8", newline="\n") as f:
                f.write(text)
            print("filled", path)
    bad = stale(lb) + (release(a.built) if a.release else [])
    if bad:
        sys.exit("stale texts:\n  " + "\n  ".join(bad))
    print("the texts agree with the board")


if __name__ == "__main__":
    main()
