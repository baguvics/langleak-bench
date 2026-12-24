"""The texts agree with the board, and leaderboard/fill_texts.py notices when they do not.

  python -X utf8 eval/test_texts.py
"""
import copy
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "leaderboard"))
import fill_texts as F  # noqa: E402


def with_text(path, change, lb, check=F.stale):
    """What the check says when one text is changed (in memory only)."""
    real = F.read
    F.read = lambda p: change(real(p)) if p == path else real(p)
    try:
        return "\n".join(check(lb))
    finally:
        F.read = real


def main():
    with open(F.BOARD, encoding="utf8") as f:
        lb = json.load(f)
    assert F.stale(lb) == [], F.stale(lb)
    for path, names in F.FILLED.items():
        assert F.filled(F.read(path), names, lb) == F.read(path), path

    moved = copy.deepcopy(lb)
    row = next(r for r in moved["rows"] if r["id"] == moved["boards"]["main"][0]["id"])
    row["ranked"]["columns"][moved["order_by"]]["k"] += 1
    assert "README.md: a filled block" in "\n".join(F.stale(moved)), "a new count on the board"

    add = lambda more: lambda t: t + more  # noqa: E731
    for path, change, says in (
            ("README.md", lambda t: t.replace("| Qwen4-35B-A3B |", "| Qwen4 |"), "a filled block"),
            ("README.md", add("\nQwen4 has 90 of 180.\n"), "'90 of 180' typed by hand"),
            ("README.md", add("\n" + "word " * 3000), "the limit is"),
            ("README.md", add("\n[m](METHOD.md)\n"), "full addresses"),
            ("README.md", lambda t: t.replace('<a name="versions"></a>', ""), "the anchor #versions is gone"),
            ("CHANGELOG.md", lambda t: t.replace(f"\n## {F.DETECTOR[0]}\n", "\n## 0.0.1\n"), "has no section"),
            ("METHOD.md", add("\nscored with the detector of 0.4.0\n"), "'detector of 0.4.0' typed by hand"),
            ("USAGE.md", add("\n[x](METHOD.md#no-such-part)\n"), "no such section"),
            ("USAGE.md", add("\n[x](GONE.md)\n"), "no such file"),
            ("README.md", add(f"\n[x]({F.OWN}METHOD.md#no-such-part)\n"), "no such section")):
        got = with_text(path, change, lb)
        assert says in got, (path, says, got)

    real, F.DETECTOR = F.DETECTOR, ("0.1.0", "0" * 64)
    try:
        assert "score hash" in "\n".join(F.stale(lb))
    finally:
        F.DETECTOR = real

    day = lambda _: F.names()  # noqa: E731
    assert "CITATION.cff 9.9.9" in with_text("CITATION.cff", lambda t: t.replace(f'version: "{F.version()}"', 'version: "9.9.9"'), lb, day)
    assert "the first section of the CHANGELOG '9.9.9'" in with_text("CHANGELOG.md", lambda t: t.replace("\n## ", "\n## 9.9.9\n\n## ", 1), lb, day)
    assert "in preparation" in with_text("CHANGELOG.md", add("\n(in preparation)\n"), lb, day)

    # two builds of one board on two days are the same site; another number, a missing page and an extra page are not
    with tempfile.TemporaryDirectory() as tmp:
        a, b = os.path.join(tmp, "a"), os.path.join(tmp, "b")
        page = '<p>90 of 180</p>"dateModified": "2026-12-24" built %s <img src="hero-debates.svg" width="%d" height="5">'

        def put(folder, name, text):
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, name), "w", encoding="utf8") as f:
                f.write(text)
        put(a, "index.html", page % ("2026-12-24", 900))
        put(b, "index.html", page % ("2026-12-25", 901))
        assert F.pages(a, b) == []
        put(b, "index.html", (page % ("2026-12-25", 901)).replace("90 of", "91 of"))
        put(b, "old.html", "x")
        assert len(F.pages(a, b)) == 2, F.pages(a, b)
    print("texts: all checks passed")


if __name__ == "__main__":
    main()
