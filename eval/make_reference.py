"""Fetches the text of the reference row: Wikipedia articles on the six topics in the 15 languages, written by
people. Nothing in them is a leak, and the detector still flags the foreign text their authors quote on purpose
(original titles, English terms, names): the row shows that it cannot tell a quotation from a leak. It is not a
noise floor for chat answers. The row costs nothing to score: the text is in the repository, no model is asked.

  python -X utf8 -I eval/make_reference.py --raw FOLDER --out results/reference/wikipedia.jsonl
  python -X utf8 -I eval/make_reference.py --raw FOLDER --out results/reference/wikipedia.jsonl --from-raw
                                                     # cut the rows again from the stored API answers, no network

For every topic the first article of its list that exists in the language is taken (through the language links
of the English article), as plain text (the TextExtracts API, without headings, tables and references). The text
is cut into pieces at paragraph ends: about 130 words for a short topic and 350 for a long one, at most six pieces
per article; a piece of less than half that length is dropped. Only paragraphs of at least 20 words are used:
shorter lines are headings, list items, captions and the lists of links and sources at the end of an article, not
running text. Each piece is one row in the format of a result file (kind "short" or "long", seed = number of the
piece). Chinese is fetched twice, converted by Wikipedia to Simplified (zh) and to Traditional (zh-Hant)
characters.

FOLDER receives the API answers as they came (one JSON file per article) and SOURCES.json: title, URL, revision
id and time, and the sha256 of each extract. The text is under CC BY-SA 4.0; the README.md written next to the
rows names every article and revision.
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import detect  # noqa: E402

TOPICS = {   # prompt id -> English articles, in order of preference
    "s1": ["Rayleigh scattering", "Diffuse sky radiation", "Sky"],
    "s2": ["Sleep hygiene", "Sleep", "Insomnia"],
    "s3": ["Gratitude", "Letter (message)", "Etiquette"],
    "l1": ["Smart meter", "Electricity meter", "Smart grid"],
    "l2": ["Internal combustion engine", "Engine"],
    "l3": ["Puss in Boots", "Fairy tale", "Cat"],
}
WIKI = {"zh": ("zh", "zh-hans"), "zh-Hant": ("zh", "zh-hant")}   # language -> (wiki, variant)
WORDS = {"short": 130, "long": 350}
PIECES = 6
MIN_PARAGRAPH = 20   # words; shorter lines are headings, list items and link lists
AGENT = "langleak-bench-reference/0.2 (benchmark reference text; python urllib)"


def api(wiki, **params):
    url = f"https://{wiki}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(dict(params, format="json", formatversion=2))
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf8"))
        except OSError as e:   # HTTP 429 included: wait as long as the server says, or longer each time
            if attempt == 5:
                raise
            wait = getattr(e, "headers", None) and e.headers.get("Retry-After")
            time.sleep(min(300, int(wait)) if wait and str(wait).isdigit() else 20 * (attempt + 1))


def pieces(lang, text, kind):
    want = WORDS[kind]
    out, cur = [], []
    for para in [p.strip() for p in text.split("\n") if p.strip()]:
        if detect.count_words(lang, para) < MIN_PARAGRAPH:
            continue
        cur.append(para)
        if detect.count_words(lang, "\n\n".join(cur)) >= want:
            out.append("\n\n".join(cur))
            cur = []
            if len(out) == PIECES:
                break
    if cur and len(out) < PIECES and detect.count_words(lang, "\n\n".join(cur)) >= want / 2:
        out.append("\n\n".join(cur))
    return out


def main_languages():
    with open(os.path.join(HERE, "prompts.json"), encoding="utf8") as f:
        return list(json.load(f)["languages"])


def fetch(raw):
    """Asks Wikipedia; writes the API answers and SOURCES.json into the folder raw."""
    os.makedirs(raw, exist_ok=True)
    langs = main_languages()
    links = {}
    for titles in TOPICS.values():
        for title in titles:
            r = api("en", action="query", titles=title, prop="langlinks", lllimit=500, redirects=1)
            links[title] = {x["lang"]: x["title"] for x in r["query"]["pages"][0].get("langlinks", [])}
            time.sleep(1.5)
    sources = []
    for lang in langs:
        wiki, variant = WIKI.get(lang, (lang, None))
        for topic, titles in TOPICS.items():
            kind = "short" if topic.startswith("s") else "long"
            got = None
            for en_title in titles:
                title = links[en_title].get(wiki)
                if not title:
                    continue
                params = dict(action="query", titles=title, prop="extracts|revisions|info", explaintext=1,
                              exsectionformat="plain", exlimit=1, rvprop="ids|timestamp", inprop="url", redirects=1)
                if variant:
                    params["variant"] = variant
                r = api(wiki, **params)
                time.sleep(1.5)
                page = r["query"]["pages"][0]
                text = page.get("extract") or ""
                if pieces(lang, text, kind):
                    got = (en_title, page, text, r)
                    break
            if not got:
                print("no article:", lang, topic)
                continue
            en_title, page, text, r = got
            name = f"{lang}_{topic}.json"
            with open(os.path.join(raw, name), "w", encoding="utf8", newline="\n") as f:
                json.dump(r, f, ensure_ascii=False)
            rev = page["revisions"][0]
            sources.append(dict(lang=lang, topic=topic, wiki=wiki, variant=variant, title=page["title"], english_title=en_title,
                                url=page.get("canonicalurl") or page.get("fullurl"), revid=rev["revid"],
                                timestamp=rev["timestamp"], extract_sha256=hashlib.sha256(text.encode("utf8")).hexdigest(),
                                raw=name))
            print(lang, topic, page["title"])
    with open(os.path.join(raw, "SOURCES.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump(dict(fetched=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), api="https://<wiki>.wikipedia.org/w/api.php",
                       articles=sources), f, ensure_ascii=False, indent=1)


def build(raw, out):
    """Cuts the stored extracts into rows; writes the rows and the README that names every article."""
    with open(os.path.join(raw, "SOURCES.json"), encoding="utf8") as f:
        sources = json.load(f)["articles"]
    rows, table = [], []
    langs = main_languages()
    for src in sources:
        if src["lang"] not in langs:
            continue
        with open(os.path.join(raw, src["raw"]), encoding="utf8") as f:
            text = json.load(f)["query"]["pages"][0].get("extract") or ""
        if hashlib.sha256(text.encode("utf8")).hexdigest() != src["extract_sha256"]:
            sys.exit(f"{src['raw']} is not the extract that SOURCES.json records")
        kind = "short" if src["topic"].startswith("s") else "long"
        parts = pieces(src["lang"], text, kind)
        table.append((src, len(parts)))
        for n, part in enumerate(parts):
            rows.append(dict(variant="wikipedia", lang=src["lang"], id=f"{src['lang']}_{src['topic']}", kind=kind, seed=n,
                             sampling="none", prompt="", text=part, finish_reason="stop",
                             source=dict(title=src["title"], url=src["url"], revid=src["revid"])))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    readme = ["# Reference text: Wikipedia", "",
              "`wikipedia.jsonl` holds text written by people on the six topics of the benchmark in its 15 languages, in the",
              "format of a result file. It is scored by the same code as a model's answers, from this file alone: no model",
              "is asked. Nothing here is a leak, and the detector still flags the foreign text the authors quote on purpose",
              "(original titles, English terms in brackets, names and acronyms). So the row is not a noise floor for chat",
              "answers; it shows that the detector cannot tell a deliberate quotation from a leak. Made by",
              "`eval/make_reference.py`; only the passages of the row are kept here, not the whole articles.", "",
              "The text comes from the Wikipedia articles below (the revisions named), cut into pieces at paragraph ends, and is",
              "available under the Creative Commons Attribution-ShareAlike 4.0 licence",
              "(https://creativecommons.org/licenses/by-sa/4.0/). The authors are the contributors of each article; its history",
              "page lists them. Changes: headings, tables and references removed by the TextExtracts API; lines of fewer than",
              f"{MIN_PARAGRAPH} words left out; cut to pieces; the Chinese text converted by Wikipedia to Simplified and to",
              "Traditional characters.", "",
              "| Language | Topic | Article | Revision | Time | Pieces |", "|---|---|---|---:|---|---:|"]
    table = [(s, n) for s, n in table if n]   # an article that gave no passage is not used and not listed
    for s, n in table:
        readme.append(f"| {s['lang']} | {s['topic']} | [{s['title']}]({s['url']}) | {s['revid']} | {s['timestamp']} | {n} |")
    have = {(s["lang"], s["topic"]) for s, _ in table}
    none = [f"{lang} {topic}" for lang in langs for topic in TOPICS if (lang, topic) not in have]
    if none:   # say which pairs of language and topic the row lacks, so 86 rows are not taken for 90
        at = readme.index("| Language | Topic | Article | Revision | Time | Pieces |")
        readme[at:at] = [f"{len(have)} of the {len(langs) * len(TOPICS)} pairs of language and topic have an article in the table. "
                         f"The other {len(none)} have none ({', '.join(none)}): no article in that language is linked from",
                         "the English ones, or it holds no passage that is long enough.", ""]
    with open(os.path.join(os.path.dirname(os.path.abspath(out)), "README.md"), "w", encoding="utf8", newline="\n") as f:
        f.write("\n".join(readme) + "\n")
    print(len(rows), "rows from", len(table), "articles ->", out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", required=True, help="a folder for the API answers (new and empty for a fetch)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--from-raw", action="store_true", help="no network: cut the rows again from the stored answers")
    a = ap.parse_args()
    if not a.from_raw:
        fetch(a.raw)
    build(a.raw, a.out)


if __name__ == "__main__":
    main()
