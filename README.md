# langleak-bench: a benchmark for language leaks in multilingual answers

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25027455.svg)](https://doi.org/10.5281/zenodo.25027455)
[![PyPI](https://img.shields.io/pypi/v/langleak-bench)](https://pypi.org/project/langleak-bench/)

Measures how often a model that answers in Russian, Greek or Thai drops Chinese characters or English words into
the text (language confusion, language mixing, code-switching). An example from the first model measured, in German:

> Die Atmosphäre enthält viele kleine Moleküle,主要是 Stickstoff und Sauerstoff.

It asks 90 prompts in 15 languages, checks that code, translations, names and tool calls still work, and publishes every answer
behind every number.

**[Leaderboard](https://baguvics.github.io/langleak-bench/)** ·
[method and limits](https://github.com/baguvics/langleak-bench/blob/main/METHOD.md) ·
[FAQ](https://baguvics.github.io/langleak-bench/method.html#faq) ·
[all answers](https://huggingface.co/datasets/Baguvics/langleak-bench-results) ·
[changelog](https://github.com/baguvics/langleak-bench/blob/main/CHANGELOG.md)

## Try it on your model

With [uv](https://docs.astral.sh/uv/) and a running server with an OpenAI-compatible chat API (llama.cpp, vLLM, Ollama, LM Studio,
Strata, Basalt), thinking switched off:

```
uvx langleak-bench --base-url http://127.0.0.1:8080 --quick
```

It prints a block to share (the numbers here show the format, they are not a measured model):

```
langleak-bench  quick (90 answers, 1 seed)   model: my-model
  script-level or broken       4 / 90   (1.2-11.0%)
  + foreign words              9 / 90   (4.7-18.1%)
  thread rule                 12 / 90   (7.1-22.1%)
  controls   code 5/5  language 15/15  names 5/5  tools 6/6
```

To put a model on the leaderboard, run the ranked tier (two seeds) and send it. `submit` shows what goes out and asks first:

```
uvx langleak-bench --base-url http://127.0.0.1:8080 --tier ranked
uvx langleak-bench submit langleak-results/<name> --model "Some-Model-8B, Q4_K_M" --server "llama.cpp b1234"
```

Server settings, thinking on, conversations of three turns and the scripts:
[USAGE.md](https://github.com/baguvics/langleak-bench/blob/main/USAGE.md). The rules for a row:
[SUBMITTING.md](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md).

## The main board

<!-- fill:board -->
17 models, unchanged weights, thinking off, 180 answers each. Counted: answers with a foreign word or character, or broken; lower is better. Ranks are ranges, because most neighbours cannot be told apart.

| Rank | Model | Flagged of 180 | Share (95% range) | Quant | Engine |
|---|---|---:|---:|---|---|
| 1–9 | Llama 4 Scout 17B-16E Instruct | 9 | 5% (2–9) | IQ4_XS | llama.cpp |
| 1–10 | Qwen3.8-27B | 11 | 6% (3–11) | UD-IQ4_XS | llama.cpp |
| 1–10 | Qwen3.6-35B-A3B | 11 | 6% (3–11) | UD-IQ4_XS | llama.cpp |
| 1–10 | Gemma 4 26B-A4B it | 13 | 7% (4–12) | UD-IQ4_XS | llama.cpp |
| 1–11 | Gemma 4 E2B it | 14 | 8% (4–13) | IQ4_XS | llama.cpp |
| 1–11 | Gemma 4 31B it | 15 | 8% (5–13) | IQ4_XS | llama.cpp |
| 1–11 | Qwen3.8-Flash-Next 125B | 18 | 10% (6–15) | UD-Q4_K_XL | llama.cpp |
| 1–13 | Mistral Small 4 119B (2603) | 22 | 12% (8–18) | UD-IQ4_XS | llama.cpp |
| 1–13 | Qwen3.5-9B | 22 | 12% (8–18) | IQ4_XS | llama.cpp |
| 2–13 | Mistral Small 3.2 24B (2506) | 26 | 14% (10–20) | IQ4_XS | llama.cpp |
| 5–13 | Ornith-1.5-35B-A3B | 32 | 18% (12–24) | Q4_K_M | llama.cpp |
| 8–13 | Ministral 3 14B (2512) | 39 | 22% (16–28) | IQ4_XS | llama.cpp |
| 8–13 | Ornith-1.5-9B | 41 | 23% (17–30) | Q4_K_M | llama.cpp |
| 14–15 | Nemotron-Labs-Cascade-3-30B-A3B | 80 | 44% (37–52) | IQ4_XS | llama.cpp |
| 14–15 | Qwen4-35B-A3B | 90 | 50% (42–58) | UD-IQ4_XS | llama.cpp |
| – | Gemma 3 12B it QAT (dev) | 7 | 4% (2–8) | UD-Q4_K_XL | llama.cpp |
| – | Qwen3-4B-Instruct-2507 (dev) | 12 | 7% (3–11) | Q4_K_M | llama.cpp |

(dev): the detector's rules were tuned on this model's answers, so it has no rank.
<!-- /fill:board -->

Fixes, engines, quants, sampling, languages and thinking on have pages of their own on the
[site](https://baguvics.github.io/langleak-bench/); the pages of single models are in
[results/](https://github.com/baguvics/langleak-bench/blob/main/results/README.md).

## Before you trust a number

- **The detector errs in both directions.** It misses some leaks (estimated recall about 0.8 in the audit of 0.1.0) and counts
  some names and deliberate quotations. Read a few flagged answers of your own run.
- **The labels were checked by an AI assistant**, not by native speakers. A person, the author, has read 90 Russian answers and nothing else.
- **The rules grew out of one model**, Qwen4-35B-A3B, the only one measured in depth. Other models may fail in ways they count poorly.
- **Rows are self-reported, on public prompts.** The answers are scored again here, but nothing proves which model wrote them.
- **The board asks at temperature 0.7 and top-p 0.8**, the makers' values for thinking off for some models (Qwen) and not for
  others (Gemma 4 names 1.0 and 0.95). Two models were also asked at 1.0 and 0.95 and both leaked more
  ([sampling](https://baguvics.github.io/langleak-bench/experiments.html#nemotron)); the others were not asked that way.
- **The author also made two of the measured fixes.** They are listed apart and are not ranked.

More on each: [METHOD.md](https://github.com/baguvics/langleak-bench/blob/main/METHOD.md).

## Help wanted

- **Native speakers**, to check the detector on their language: corrected labels for one language, as an issue or a pull request, are the
  most useful contribution ([how the answers were read](https://github.com/baguvics/langleak-bench/blob/main/eval/audit/AUDIT.md)).
- **Results for other models and fixes**, and a run on Apple Silicon: nothing here was run on macOS.

## Used by

- **kataguru, Qwen4-35B-A3B No-CJK-Bleed** ([model card](https://huggingface.co/kataguru/Qwen4-35B-A3B-No-CJK-Bleed-GGUF)
  and five sibling builds), for the scope of the build.

Used it in a model card, a paper or a fix? Open an issue or a pull request and it goes here.

## Part of langleak

[Qwen4 fix](https://github.com/baguvics/qwen4-langleak-fix) (finished) ·
[adapter](https://huggingface.co/Baguvics/Qwen4-35B-A3B-langleak-fix-LoRA) ·
[merged GGUF](https://huggingface.co/Baguvics/Qwen4-35B-A3B-langleak-fix-GGUF)

## Credits

- The counting rules follow the reports in [QwenLM/Qwen4#15](https://github.com/QwenLM/Qwen4/issues/15); the
  strict rule is that of yi-sudo's [qwen4-langfix](https://github.com/yi-sudo/qwen4-langfix) (Apache-2.0), three
  of whose prompts are the short topics `s1` to `s3` here and whose published answers validate the detector.
- Marchisio, Ko, Berard, Dehaze, Ruder: *Understanding and Mitigating Language Confusion in LLMs*, EMNLP 2024:
  the metrics of the second detector.
- The list of common words is derived from Hermit Dave's
  [FrequencyWords](https://github.com/hermitdave/FrequencyWords) (word counts from OpenSubtitles 2018; content
  under CC-BY-SA-4.0). The reference row is text from Wikipedia (CC BY-SA 4.0); `results/reference/README.md`
  names every article and revision.
- Everyone whose fixes, reports and prompts went into the first results is credited on the
  [Qwen4 page](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md#credits). Related work is listed [there](https://github.com/baguvics/langleak-bench/blob/main/results/qwen4-35b-a3b/README.md#related-work)
  and in [references.bib](https://github.com/baguvics/langleak-bench/blob/main/references.bib).

## Licence and citation

Apache-2.0, see [LICENSE](https://github.com/baguvics/langleak-bench/blob/main/LICENSE), with two exceptions that carry their own licence: `common_words.txt` and `english_words.txt` (derived
from FrequencyWords, CC-BY-SA-4.0; their headers name the source and the revision) and the text in
`results/reference/` (Wikipedia, CC BY-SA 4.0; the README there names the articles and their revisions).
[NOTICE.md](https://github.com/baguvics/langleak-bench/blob/main/NOTICE.md) lists both with source, changes and licence.

To cite, use the concept DOI [10.5281/zenodo.25027455](https://doi.org/10.5281/zenodo.25027455) (it resolves to the
latest version; each release has its own DOI on Zenodo) or
[CITATION.cff](https://github.com/baguvics/langleak-bench/blob/main/CITATION.cff):

```bibtex
@software{langleak_bench,
  author    = {baguvics},
  title     = {langleak-bench: a benchmark for language leaks in the answers of multilingual language models},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25027455},
  url       = {https://doi.org/10.5281/zenodo.25027455}
}
```

## Where things moved

The README was one long page until 0.6.0. Its parts now:
<a name="status"></a><a name="gaming-the-benchmark"></a><a name="the-detector-rules-and-limits"></a><a name="versions"></a>
[status, detector rules, gaming, versions](https://github.com/baguvics/langleak-bench/blob/main/METHOD.md);
<a name="results-across-models"></a>[results across models](https://github.com/baguvics/langleak-bench/blob/main/results/README.md);
<a name="version-020"></a><a name="version-040"></a>[older version notes](https://github.com/baguvics/langleak-bench/blob/main/CHANGELOG.md#older-version-notes).
