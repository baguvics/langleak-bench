"""Builds common_words.txt, the list that decides whether a capitalised Latin word in a text of another script is a
word of English, French, German or Spanish ("Such", "MUCH", "Votre") or a name or an acronym ("Rayleigh", "USB").

  python -X utf8 -I eval/make_common_words.py FOLDER            # writes common_words.txt at the root
  python -X utf8 -I eval/make_common_words.py FOLDER --top 5000 --out /tmp/try.txt

FOLDER holds en_50k.txt, fr_50k.txt, de_50k.txt and es_50k.txt of https://github.com/hermitdave/FrequencyWords
(content/2018/<language>/, word counts of OpenSubtitles 2018; content licence CC-BY-SA-4.0). The four files are not
part of this repository; common_words.txt is, and it names the revision and the sha256 of each file it was made from.

What goes into the list:

  - the TOP (10,000) most frequent entries of each language that are words of three or more letters a-z, with the
    accented letters of the four languages;
  - but not a word that is about equally frequent in three or four of the lists: the best of its four ranks times
    SPREAD (3) reaches its third-best rank. Subtitles are full of names, and a name or an international term has
    about the same rank in every language ("john" 562 to 644, "paris", "google", "nasa"), while a word of one
    language is frequent in that language and rare in the others ("your": 23 in English, 3,125 and more elsewhere).
    The ranks of all 50,000 entries are used for this test.

Each line is "word<TAB>languages". The detector takes an all-capitals word for a word only when the English list
holds it: an acronym is often a word of another language ("AMI", "MIT").
"""
import argparse
import hashlib
import os
import re

LANGS = ("en", "fr", "de", "es")
WORD = re.compile(r"[a-zàâäáãçéèêëíîïñóôöœúùûüßæ]{3,}")
SOURCE = "https://github.com/hermitdave/FrequencyWords"
REVISION = "525f9b560de45753a5ea01069454e72e9aa541c6"


def build(folder, top=10000, spread=3.0):
    rank, sums = {}, {}
    for lang in LANGS:
        path = os.path.join(folder, f"{lang}_50k.txt")
        with open(path, "rb") as f:
            raw = f.read()
        sums[lang] = hashlib.sha256(raw).hexdigest()
        for i, line in enumerate(raw.decode("utf8").splitlines(), 1):
            rank.setdefault(line.split(" ")[0], {})[lang] = i
    out, international = {}, 0
    for w, r in rank.items():
        if not WORD.fullmatch(w):
            continue
        langs = [lang for lang in LANGS if r.get(lang, top + 1) <= top]
        if not langs:
            continue
        got = sorted(r.values())
        if len(got) >= 3 and got[0] * spread >= got[2]:
            international += 1
            continue
        out[w] = langs
    return out, sums, international


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--top", type=int, default=10000)
    ap.add_argument("--spread", type=float, default=3.0)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "common_words.txt"))
    a = ap.parse_args()
    words, sums, international = build(a.folder, a.top, a.spread)
    head = ["# Common words of English, French, German and Spanish: word<TAB>languages. Made by eval/make_common_words.py",
            f"# (top {a.top} of each language, without {international} entries that are about equally frequent in three or four",
            f"# of the lists: names and international terms; spread {a.spread:g}).",
            f"# Derived from {SOURCE} (revision {REVISION}),",
            "# content/2018/<language>/<language>_50k.txt, word counts of OpenSubtitles 2018 by Hermit Dave.",
            "# Licence of this file: CC-BY-SA-4.0, https://creativecommons.org/licenses/by-sa/4.0/ (the licence of the source's",
            "# content). Changes: cut to the most frequent entries, counts removed, names removed, the four lists merged."]
    head += [f"# sha256 {lang}_50k.txt {sums[lang]}" for lang in LANGS]
    with open(a.out, "w", encoding="utf8", newline="\n") as f:
        f.write("\n".join(head) + "\n")
        for w in sorted(words):
            f.write(w + "\t" + ",".join(words[w]) + "\n")
    print(a.out, len(words), "words;", international, "left out as international")


if __name__ == "__main__":
    main()
