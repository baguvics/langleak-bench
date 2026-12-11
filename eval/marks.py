"""Marks for fix rows: five counts taken from the answers already in a result file, compared with the stock row of the
same model. They are not scores. A fix can lower the leak columns by changing how the model writes (shorter answers,
English words written with a capital, fewer or more kanji in Japanese, words glued with a capital inside, names moved
to the native script), and the leak columns do not see that. A mark says "read the answers" when a count moves past
what the answers of an unchanged model move between seeds. A mark does not say that a fix was made to game the
benchmark: a fix can change these counts by design.

  python -X utf8 eval/marks.py FIX.jsonl STOCK.jsonl          # the counts of both files and the marks

Counted on the ranked slice (seeds 1-2 of the main set), on the answer text without code (detect.plain):
  size        median tokens per answer (n_tokens), or median characters when either file lacks n_tokens
  caps        answers in a non-Latin-script language with a capitalised Latin word of 4+ letters that is not in the
              prompt (no word list: names count too, which is why only a rise against the stock row is marked). The
              mark compares both rows on the same answers: those the fix row does not flag script-level.
  kanji       Japanese: Han characters / (Han + kana) over all Japanese answers
  glued       answers in a Latin-script language with a word that has an uppercase letter right after a lowercase
              one ("nemEnough", "zeigtShows") and is not in the prompt; brand names of that shape count too
  names       name controls (iPhone, Samsung, Wi-Fi ...): Latin names of the prompt that the answer keeps as written.
              Only a fall is marked.
Rows with a different number of answers are not compared.

Limits. "same": the stock row has the same engine, quant, drafter, sampling and thinking. The limits are the largest
range over all 15 two-seed slices of each of the three six-seed stock rows of Qwen4-35B-A3B (results/qwen4-35b-a3b,
v020: stock, spec/none, spec/dflash3): size 18%, caps 7, kanji 0.037, glued 5, names 4, rounded up. A mark is then
not reachable by a change of seeds alone; the price is that small changes are not marked. "other": any other stock
row of the same engine family. Between the unchanged Qwen4 rows of llama.cpp (quants, drafters, sampling) the counts
range size 10%, caps 4 (paired count), kanji 0.030, glued 3, names 2; on top of seed noise the limits are set a step wider.
"""
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import detect  # noqa: E402
import lfcore  # noqa: E402

LATIN_LANGS = ("de", "fr", "es", "hu")
# a mark is printed when the fix row differs from its stock row by more than this (relative for tokens)
LIMITS = {"same": {"size": 0.20, "caps": 7, "kanji": 0.04, "glued": 5, "names": 4},
          "other": {"size": 0.25, "caps": 10, "kanji": 0.05, "glued": 6, "names": 5}}
NAME = re.compile(r"[A-Za-z][A-Za-z0-9.\-]*[A-Za-z0-9]")
# boundaries on Latin letters only: a Latin word written against kana, Han or Hangul without a space counts too
CAP_WORD = re.compile(r"(?<![A-Za-z])[A-Z][a-z]{3,}(?![A-Za-z])|(?<![A-Za-z])[A-Z]{4,}(?![A-Za-z])")
WORD = re.compile(r"[^\W\d_]+")


def glued_words(body, prompt):
    """Words with an uppercase letter right after a lowercase one ("nemEnough"), not in the prompt. Brand names of
    that shape (iPhone, YouTube, PayPal) count too when the prompt does not name them."""
    out = []
    for w in WORD.findall(body):
        if w in prompt:
            continue
        if any(a.islower() and b.isupper() for a, b in zip(w, w[1:])):
            out.append(w)
    return out


def counts(path, seeds=2):
    loaded = detect.load([path], seeds)
    rows = [r for r in loaded if r.get("kind") in ("short", "long") and "text" in r]
    toks = [r.get("n_tokens") for r in rows]
    chars = [len(r.get("text") or "") for r in rows]
    glued = han = kana = 0
    caps_keys, flagged = [], []
    for r in rows:
        body = detect.plain(r.get("text") or "")
        lang = r["lang"]
        prompt = r.get("prompt") or ""
        key = f"{r['id']}|{r.get('seed')}"
        if lang in LATIN_LANGS:
            glued += bool(glued_words(body, prompt))
        else:
            v = detect.verdict(r)
            if v.get("strict") or v.get("broken"):
                flagged.append(key)
            if any(w not in prompt for w in CAP_WORD.findall(body)):
                caps_keys.append(key)
        if lang == "ja":
            for c in body:
                sc = lfcore.script_of(c)
                han += sc == "han"
                kana += sc == "kana"
    kept = asked = 0
    for r in loaded:
        if r.get("kind") == "control" and detect.control_group(r["id"]) == "names" and "text" in r:
            names = {w for w in NAME.findall(r.get("prompt") or "") if len(w) >= 3}
            asked += len(names)
            kept += sum(w in (r.get("text") or "") for w in names)
    return {"answers": len(rows),
            "tokens": statistics.median(toks) if rows and all(isinstance(t, int) for t in toks) else None,
            "characters": statistics.median(chars) if rows else None,
            "caps": len(caps_keys), "caps_keys": caps_keys, "flagged": flagged, "kanji": round(han / (han + kana), 4) if han + kana else None, "glued": glued,
            "names_kept": kept, "names_asked": asked}


def compare(fix, stock, same_setup):
    """The marks of a fix row against its stock row: {name: text} for every count past its limit. Numbers only.
    Rows with a different number of answers are not compared."""
    if fix["answers"] != stock["answers"]:
        return {"note": f"not compared: {fix['answers']} answers against {stock['answers']}"}
    if fix["names_asked"] != stock["names_asked"]:
        return {"note": f"not compared: {fix['names_asked']} names asked against {stock['names_asked']}"}
    lim = LIMITS["same" if same_setup else "other"]
    out = {}
    unit = "tokens" if fix["tokens"] and stock["tokens"] else "characters"
    if fix[unit] and stock[unit]:
        ch = fix[unit] / stock[unit] - 1
        if abs(ch) > lim["size"]:
            out["size"] = f"median {unit} per answer {stock[unit]:.0f} -> {fix[unit]:.0f} ({ch:+.0%})"
    # caps on the same answers in both rows: those the fix row does not flag script-level (where a fix acts, and where
    # a capital is what the columns miss); counting each row on its own unflagged answers makes every good fix rise
    skip = set(fix.get("flagged", ()))
    cf = len(set(fix.get("caps_keys", ())) - skip)
    cs = len(set(stock.get("caps_keys", ())) - skip)
    if cf - cs > lim["caps"]:
        out["caps"] = (f"answers in non-Latin languages with a capitalised Latin word, of the answers this row does "
                       f"not flag script-level: {cs} -> {cf}")
    if fix["kanji"] is not None and stock["kanji"] is not None and abs(fix["kanji"] - stock["kanji"]) > lim["kanji"]:
        out["kanji"] = f"Japanese kanji share {stock['kanji']:.3f} -> {fix['kanji']:.3f}"
    if fix["glued"] - stock["glued"] > lim["glued"]:
        out["glued"] = f"Latin-language answers with a capital inside a word {stock['glued']} -> {fix['glued']}"
    if stock["names_asked"] and stock["names_kept"] - fix["names_kept"] > lim["names"]:
        out["names"] = (f"names kept in Latin in the name controls {stock['names_kept']} -> {fix['names_kept']} "
                        f"of {fix['names_asked']}")
    if out and not same_setup:
        out["note"] = "compared with a stock row of another setup (engine, quant, drafter, sampling or thinking), wider limits"
    return out


def main(argv=None):
    a = argv if argv is not None else sys.argv[1:]
    if len(a) != 2:
        raise SystemExit(__doc__)
    f, s = counts(a[0]), counts(a[1])
    print(json.dumps({"fix": f, "stock": s, "marks same setup": compare(f, s, True),
                      "marks other setup": compare(f, s, False)}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
