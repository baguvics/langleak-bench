---
title: langleak-bench leaderboard
emoji: 🌐
colorFrom: blue
colorTo: gray
sdk: gradio
sdk_version: 6.33.0
app_file: app.py
pinned: false
license: apache-2.0
short_description: How often models leak foreign words into answers
datasets:
  - Baguvics/langleak-bench-results
---

# langleak-bench leaderboard

How often does a language model put foreign words or characters into answers in 15 languages? Each row is one
configuration (model, weights, quant, engine, sampling, thinking), measured with
[langleak-bench](https://github.com/baguvics/langleak-bench) on the same prompts and seeds.

The table is built from the answer files in
[Baguvics/langleak-bench-results](https://huggingface.co/datasets/Baguvics/langleak-bench-results) by
`eval/leaderboard.py` of the benchmark; this Space only shows `leaderboard.json`.

Add a model: `uvx langleak-bench --base-url http://127.0.0.1:8080 --tier ranked`, then a pull request to the
dataset ([SUBMITTING.md](https://github.com/baguvics/langleak-bench/blob/main/SUBMITTING.md)).
