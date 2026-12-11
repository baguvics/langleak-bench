# The human-text floor

How often the detector flags text written by people (README, "Text written by people: how often it is flagged").
Made with `eval/floor.py` on 2026-12-11, scored with the detector of 0.4.0. The text itself is not here: the files
give the dataset revisions, the document ids and the paragraph offsets, so each draw can be rebuilt with
`eval/floor.py build` and checked. The rule for what to do with the result was written down before anything was
scored.

## Sources

| source | what | revision | in the tables as |
|---|---|---|---|
| Wikipedia | `wikimedia/wikipedia`, dump 20231101, the last parquet shard of each language; zh and zh-Hant both from the zh shard, converted by OpenCC (so their Simplified/Traditional-form cells are not a measurement); the articles of `results/reference/` left out | `b04c8d1ceb2f5cd4588862100d08de323dccfbaa` | wikipedia |
| web text | `HuggingFaceFW/fineweb-2`, test split, crawled 2014 to 2024. Its pages passed a language-ID filter (English-heavy pages were already removed) and may hold machine-translated or generated text. zh-Hant = `cmn_Hani` pages on `.tw` and `.hk` domains, zh = on `.cn`; pages that OpenCC finds wholly in the other standard are left out (104 of the `.tw`/`.hk` pages, 1 of the `.cn` pages in the draw of seed 20261211) | `af9c13333eb981300149d5ca60a8e9d659b276b9` | web |
| Aya | human-written answers of `CohereLabs/aya_dataset`, train split, of 60 words or more; reported only where a language has 100 or more; written by volunteers, the closest to what a model is asked for | `f9ea04583f02a8f86404ff6c58bf75fe637df8a2` | aya |

One piece per document, about 130 words, starting at a random paragraph (not always the lead, which often carries
the original-script name in brackets); 1,000 per language and source for Wikipedia and web text (812 for
Traditional Chinese web text: the pool ran out).

## Files

| file | what |
|---|---|
| `ids-20261211.jsonl`, `ids-20261212.jsonl` | the two draws (seeds 20261211 and 20261212): language, source, document id, paragraph offset |
| `report-20261211.md`, `report-20261212.md` | share of pieces flagged per language, source and detector column. The README table is the draw of seed 20261211 |
| `read-hits.jsonl` | every hit of the rule `english_word` on the Wikipedia pieces of both draws, and 50 random hits per language on web text, read one by one: the word, a few words of context, the label "English or a loan" or "detector error" |

The reader of `read-hits.jsonl` is an AI assistant (Claude), not a native speaker; it is the same assistant that
wrote the rule. The web hits come from a first build of seed 20261211 whose web pieces differ from the published
draw of that seed (the Chinese step was changed after it, which moves the random sequence); its document ids are in
the file.

## What it says about the rule `english_word`

Detector errors (a native word the English list does not exclude) on the Wikipedia pieces of both draws: German 3
of 2,000 (0.15%, 95% range 0.05 to 0.44%), French 8 of 2,000 (0.40%, 0.20 to 0.79%), Spanish 0 of 2,000 (under
0.19%). On web text an error is rarer still: 3 of 150 read hits, while 5 to 8% of pieces carry a hit. The rule
written before scoring asked for at most 1% per language. "superior" (Latin, in Roman province names) is counted
as an error to stay on the safe side.

## What it does not say

The hits of the other columns have not been sorted into "foreign text that people write" and "detector error".
Until they are, a share in these reports is an upper bound on the detector's error, not an error rate.

## Licences

The ids, reports and labels are under the licence of this repository. The few words of context in `read-hits.jsonl`
are quoted from the sources: Wikipedia under CC BY-SA 4.0, FineWeb-2 under ODC-By 1.0 (the crawled pages keep the
rights of their owners; only a few words around each hit are quoted, no whole piece).
