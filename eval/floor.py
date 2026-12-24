"""The human-text floor: how often the detector flags text written by people (METHOD.md, "Text written by people").

Pieces of about 130 words (Chinese, Japanese and Thai counted by detect.count_words), one per document from a random
paragraph on, 1,000 per language and source, drawn with a fixed seed from:

  wikipedia  the wikimedia/wikipedia dump 20231101, revision b04c8d1ceb2f5cd4588862100d08de323dccfbaa, the last
             parquet shard of each language; zh and zh-Hant from the zh shard, converted by OpenCC (t2s / s2t), so
             their Simplified/Traditional-form cells are not a measurement; articles of results/reference/ left out
  web        the test split of HuggingFaceFW/fineweb-2, revision af9c13333eb981300149d5ca60a8e9d659b276b9 (crawled
             2014 to 2024; pages passed a language-ID filter, and may hold machine-translated or generated text);
             zh-Hant = cmn_Hani pages on .tw / .hk domains and zh = on .cn, without pages that OpenCC finds wholly in
             the other standard (other_standard_only)
  aya        the human-written answers of CohereLabs/aya_dataset (revision f9ea04583f02a8f86404ff6c58bf75fe637df8a2,
             train split) of 60 words or more; reported apart, only where a language has 100 or more

  python -X utf8 eval/floor.py build  --data DIR --seed 20261211 --out pieces.jsonl   # needs pandas, pyarrow, opencc
  python -X utf8 eval/floor.py score  --pieces pieces.jsonl --out scored.jsonl         # the detector of this checkout
  python -X utf8 eval/floor.py report --scored scored.jsonl > report.md
  python -X utf8 eval/floor.py ids    --pieces pieces.jsonl > ids.jsonl                 # what results/reference/floor holds

DIR holds wiki/<lang>.parquet (zh for both Chinese), fw2/<config>.parquet (the test file of each FineWeb-2 config) and
aya/train.parquet. The text is not part of this repository; results/reference/floor/ holds the document ids and
paragraph offsets of both draws, so a draw can be rebuilt and checked.
"""
import argparse
import collections
import json
import math
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
import detect  # noqa: E402

LANGS = ["ru", "uk", "de", "fr", "es", "hu", "el", "ar", "he", "hi", "th", "ko", "ja", "zh", "zh-Hant"]
FW2 = {"ru": "rus_Cyrl", "uk": "ukr_Cyrl", "de": "deu_Latn", "fr": "fra_Latn", "es": "spa_Latn", "hu": "hun_Latn",
       "el": "ell_Grek", "ar": "arb_Arab", "he": "heb_Hebr", "hi": "hin_Deva", "th": "tha_Thai", "ko": "kor_Hang",
       "ja": "jpn_Jpan", "zh": "cmn_Hani", "zh-Hant": "cmn_Hani"}
AYA = {"ru": "Russian", "uk": "Ukrainian", "de": "German", "fr": "French", "es": "Spanish", "hu": "Hungarian",
       "el": "Greek", "ar": "Standard Arabic", "hi": "Hindi", "th": "Thai", "ko": "Korean", "ja": "Japanese",
       "zh": "Simplified Chinese", "zh-Hant": "Traditional Chinese"}
WANT_WORDS = 130
MIN_PARAGRAPH = 20
TARGET = 1000
AYA_MIN = 100


def piece(lang, text, rng, min_par=MIN_PARAGRAPH):
    """One piece of about WANT_WORDS words, from a random paragraph on. Returns (offset, text)
    or None. offset = index of the first paragraph among the usable ones."""
    paras = [p.strip() for p in text.split("\n") if p.strip() and detect.count_words(lang, p) >= min_par]
    if not paras:
        return None
    starts = list(range(len(paras)))
    rng.shuffle(starts)
    for st in starts:
        cur = []
        for para in paras[st:]:
            cur.append(para)
            if detect.count_words(lang, "\n\n".join(cur)) >= WANT_WORDS:
                return st, "\n\n".join(cur)
    return None


_CC = {}


def other_standard_only(lang, text):
    """True when a Chinese text has no character of its own standard and at least one of the other :
    a page on a .tw domain written fully in Simplified, or the reverse. Judged by OpenCC, not by our han_forms."""
    import opencc
    if not _CC:
        _CC["t2s"], _CC["s2t"] = opencc.OpenCC("t2s"), opencc.OpenCC("s2t")
    han = "".join(c for c in text if "\u4e00" <= c <= "\u9fff")
    if not han:
        return False
    trad_only = sum(a != b for a, b in zip(han, _CC["t2s"].convert(han)))
    simp_only = sum(a != b for a, b in zip(han, _CC["s2t"].convert(han)))
    own, other = (trad_only, simp_only) if lang == "zh-Hant" else (simp_only, trad_only)
    return own == 0 and other > 0


def build(args):
    import pandas as pd
    rng = random.Random(args.seed)
    dropped = collections.Counter()
    out = open(args.out, "w", encoding="utf8")
    counts = collections.Counter()

    def emit(lang, source, doc_id, got):
        if got is None or counts[(lang, source)] >= TARGET:
            return
        out.write(json.dumps(dict(lang=lang, source=source, doc=str(doc_id), offset=got[0], text=got[1]),
                             ensure_ascii=False) + "\n")
        counts[(lang, source)] += 1

    ref_titles = collections.defaultdict(set)
    for line in open(os.path.join(ROOT, "results", "reference", "wikipedia.jsonl"), encoding="utf8"):
        r = json.loads(line)
        title = (r.get("source") or {}).get("title")
        if title:
            ref_titles[r["lang"]].add(title)

    # Wikipedia: one shard of the dump per language; zh and zh-Hant both from the zh shard, converted by OpenCC
    for lang in LANGS:
        conv = None
        if lang in ("zh", "zh-Hant"):   # the zh dump, converted by OpenCC (form cells are n/a: converted text)
            import opencc
            conv = opencc.OpenCC("t2s" if lang == "zh" else "s2t")
        df = pd.read_parquet(f"{args.data}/wiki/{'zh' if conv else lang}.parquet", columns=["id", "title", "text"])
        idx = list(range(len(df)))
        rng.shuffle(idx)
        for i in idx:
            if counts[(lang, "wikipedia")] >= TARGET:
                break
            if df.title.iat[i] in ref_titles[lang] | (ref_titles["zh"] | ref_titles["zh-Hant"] if conv else set()):
                continue
            got = piece(lang, df.text.iat[i], rng)
            if got and conv:
                got = (got[0], conv.convert(got[1]))
            emit(lang, "wikipedia", df.id.iat[i], got)

    # FineWeb-2 test split ("web text"); zh-Hant = cmn_Hani pages on .tw / .hk domains, zh = on .cn (no character test)
    for lang in LANGS:
        df = pd.read_parquet(f"{args.data}/fw2/{FW2[lang]}.parquet", columns=["id", "url", "text"])
        idx = list(range(len(df)))
        rng.shuffle(idx)
        for i in idx:
            if counts[(lang, "web")] >= TARGET:
                break
            text = df.text.iat[i]
            if lang in ("zh", "zh-Hant"):
                m = re.match(r"https?://([^/:]+)", df.url.iat[i] or "")
                host = m.group(1).lower() if m else ""
                ok = host.endswith((".tw", ".hk")) if lang == "zh-Hant" else host.endswith(".cn")
                if not ok:
                    continue
                if other_standard_only(lang, text):
                    dropped[(lang, "web")] += 1
                    continue
            emit(lang, "web", df.id.iat[i], piece(lang, text, rng, min_par=10))

    # Aya: human-written answers, where they are long enough (reported apart)
    aya = pd.read_parquet(f"{args.data}/aya/train.parquet", columns=["targets", "language"])
    for lang, name in AYA.items():
        s = aya[aya.language == name]
        for j, t in enumerate(s.targets):
            if lang in ("zh", "zh-Hant") and other_standard_only(lang, t):
                dropped[(lang, "aya")] += 1
                continue
            if detect.count_words(lang, t) >= 60:
                out.write(json.dumps(dict(lang=lang, source="aya", doc=str(j), offset=0, text=t), ensure_ascii=False) + "\n")
                counts[(lang, "aya")] += 1
    out.close()
    for k in sorted(counts):
        print(k, counts[k], file=sys.stderr)
    print("dropped as fully the other standard:", dict(dropped), file=sys.stderr)


def score(args):
    out = open(args.out, "w", encoding="utf8")
    for line in open(args.pieces, encoding="utf8"):
        r = json.loads(line)
        v = detect.verdict(dict(lang=r["lang"], text=r["text"], prompt=""))
        cols = {k: list(x) for k, x in v["cols"].items() if x and k != "short"}
        r.update(script=v["script"], words=bool(v["words"]), thread=v["thread"], cols=cols)
        out.write(json.dumps(r, ensure_ascii=False) + "\n")
    out.close()


def ids(args):
    for line in open(args.pieces, encoding="utf8"):
        r = json.loads(line)
        print(json.dumps({k: r[k] for k in ("lang", "source", "doc", "offset")}, ensure_ascii=False))


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, c - h), min(1.0, c + h)


def report(args):
    rows = [json.loads(x) for x in open(args.scored, encoding="utf8")]
    by = collections.defaultdict(list)
    for r in rows:
        by[(r["source"], r["lang"])].append(r)
    rules = sorted({k for r in rows for k in r["cols"]})
    print("# Human-text floor: share of pieces flagged, %\n")
    print("Not a false-alarm rate: nearly all of it is foreign text that people do write. Two headline columns with "
          "the 95% Wilson range, then one column per detector column.\n")
    for source in ("wikipedia", "web", "aya"):
        print(f"\n## {source}\n")
        print("| lang | pieces | script-level | 95% | plus foreign words | 95% | " + " | ".join(rules) + " |")
        print("|---|---:|---:|---|---:|---|" + "---:|" * len(rules))
        for lang in LANGS:
            rs = by.get((source, lang), [])
            n = len(rs)
            if not n or (source == "aya" and n < AYA_MIN):
                continue
            s, w = sum(r["script"] for r in rs), sum(r["words"] for r in rs)
            (ls, hs), (lw, hw) = wilson(s, n), wilson(w, n)
            print(f"| {lang} | {n} | {100*s/n:.1f} | {100*ls:.1f}–{100*hs:.1f} | {100*w/n:.1f} | {100*lw:.1f}–{100*hw:.1f} | "
                  + " | ".join(f"{100*sum(bool(r['cols'].get(k)) for r in rs)/n:.1f}" for k in rules) + " |")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("--data", required=True); b.add_argument("--out", required=True)
    b.add_argument("--seed", type=int, required=True)
    s = sub.add_parser("score"); s.add_argument("--pieces", required=True); s.add_argument("--out", required=True)
    r = sub.add_parser("report"); r.add_argument("--scored", required=True)
    i = sub.add_parser("ids"); i.add_argument("--pieces", required=True)
    a = ap.parse_args()
    {"build": build, "score": score, "report": report, "ids": ids}[a.cmd](a)
