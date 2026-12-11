"""Builds english_words.txt, the list of the rule `english_word`: common English words that are not words of German,
French or Spanish.

  python -X utf8 -I eval/make_english_words.py FOLDER            # writes english_words.txt at the root

FOLDER holds en_50k.txt, de_50k.txt, fr_50k.txt and es_50k.txt of https://github.com/hermitdave/FrequencyWords
(content/2018/<language>/, word counts of OpenSubtitles 2018; content licence CC-BY-SA-4.0), the same four files as
for common_words.txt. They are not part of this repository; english_words.txt is, and it names the revision and the
sha256 of each file it was made from.

What goes into the list: each of the TOP (5,000) most frequent English entries that has at least MIN_LETTERS (5)
letters a-z, with the languages among German, French and Spanish whose whole 50,000-entry list does not hold it.
A German, French or Spanish answer counts such a word, written in lowercase, as an English word (the rule in
eval/detect.py says where it is not counted: in the prompt, in quotation marks or brackets, in code). The constants
were fixed on 2026-12-11 with the human-text floor (see the README) and are not tuned further.

Each line is "word<TAB>languages", for example "breathing<TAB>de,fr,es"; a word that all three lists hold is left
out.
"""
import argparse
import hashlib
import os
import re

TARGETS = ("de", "fr", "es")
WORD = re.compile(r"[a-z]+")
SOURCE = "https://github.com/hermitdave/FrequencyWords"
REVISION = "525f9b560de45753a5ea01069454e72e9aa541c6"
TOP = 5000
MIN_LETTERS = 5


def entries(path, top=None):
    out = []
    with open(path, encoding="utf8") as f:
        for line in f:
            w = line.split()[0].lower() if line.strip() else ""
            if w:
                out.append(w)
            if top and len(out) >= top:
                break
    return out


def build(folder):
    english = entries(os.path.join(folder, "en_50k.txt"), TOP)
    own = {lang: set(entries(os.path.join(folder, f"{lang}_50k.txt"))) for lang in TARGETS}
    rows = []
    for w in english:
        if len(w) < MIN_LETTERS or not WORD.fullmatch(w):
            continue
        langs = [lang for lang in TARGETS if w not in own[lang]]
        if langs:
            rows.append((w, langs))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                  "english_words.txt"))
    a = ap.parse_args()
    rows = build(a.folder)
    head = [f"# English words for the rule english_word: word<TAB>languages whose answers count it (de, fr, es).",
            f"# Made by eval/make_english_words.py: the top {TOP} entries of English with {MIN_LETTERS}+ letters a-z,",
            f"# each with the languages whose whole 50k list does not hold it.",
            f"# Derived from {SOURCE} (revision {REVISION}),",
            "# content/2018/<language>/<language>_50k.txt, word counts of OpenSubtitles 2018 by Hermit Dave.",
            "# Licence of this file: CC-BY-SA-4.0, https://creativecommons.org/licenses/by-sa/4.0/ (the licence of the"
            " source's",
            "# content). Changes: cut to the most frequent English entries, counts removed, compared with three other"
            " lists."]
    for lang in ("en",) + TARGETS:
        p = os.path.join(a.folder, f"{lang}_50k.txt")
        head.append(f"# sha256 {lang}_50k.txt " + hashlib.sha256(open(p, "rb").read()).hexdigest())
    with open(a.out, "w", encoding="utf8", newline="\n") as f:
        f.write("\n".join(head) + "\n")
        for w, langs in rows:
            f.write(f"{w}\t{','.join(langs)}\n")
    print(f"{len(rows)} words written to {a.out}")


if __name__ == "__main__":
    main()
