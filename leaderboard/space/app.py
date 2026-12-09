"""langleak-bench leaderboard: a Gradio Space over leaderboard.json (built by eval/leaderboard.py).

  python app.py                      # reads leaderboard.json next to this file; no network
  LEADERBOARD_DATASET=Baguvics/langleak-bench-results python app.py   # fetch leaderboard.json from the dataset

Every table goes through table(): one flat DataFrame per tab. When the boards reach 15-20 rows, table() is the one
place to swap gr.Dataframe for the gradio_leaderboard component (search, column filters).
SHOW_VARIANTS=1 shows the tab of modified weights (hidden until decided).
"""
import json
import os

import gradio as gr
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.environ.get("LEADERBOARD_DATASET")
SHOW_VARIANTS = os.environ.get("SHOW_VARIANTS") == "1"
REPO = "https://github.com/baguvics/langleak-bench"
SUBMITTING = REPO + "/blob/main/SUBMITTING.md"
WEIGHTS = {"official": "official", "lora": "adapter (LoRA)", "merged": "adapter merged", "modified": "modified"}
SAMPLING = {"standard": "standard (t 0.7, top-p 0.8)", "llama": "+ top_k 20, min_p 0"}


def load():
    path = os.path.join(HERE, "leaderboard.json")
    if DATASET:
        from huggingface_hub import hf_hub_download
        path = hf_hub_download(DATASET, "leaderboard/leaderboard.json", repo_type="dataset")
    with open(path, encoding="utf8") as f:
        return json.load(f)


LB = load()
ROWS = {r["id"]: r for r in LB["rows"]}
COLS = LB["column_names"]


def cell(c):
    """'89/180 · 49% (42–57)'."""
    if not c:
        return "n/a"
    return f"{c['k']}/{c['n']} · {100 * c['k'] / c['n']:.0f}% ({100 * c['lo']:.0f}–{100 * c['hi']:.0f})"


def note(r):
    out = []
    if r.get("status") == "development":
        out.append("development row: the detector's rules were tuned on this model")
    if r.get("picked_on_main_set"):
        out.append("fix picked on this prompt set")
    if r.get("no_tools"):
        out.append("no tool calls: tool controls n/a")
    return "; ".join(out)


def controls(rk):
    t = f"{rk['controls_passed']}/{rk['controls_n']}"
    return t + (f" ({rk['controls_na']} n/a)" if rk["controls_na"] else "")


def params(r):
    t, a = r.get("params_total_b"), r.get("params_active_b")
    if t is None:
        return ""
    return f"{t}B" if t == a else f"{t}B / {a}B active"


def config_columns(r):
    return {
        "Model": r["model"],
        "Configuration": "stock" if r["weights"] == "official" else r["config"],
        "Weights": WEIGHTS.get(r["weights"], r["weights"]),
        "Quant": r.get("quant", ""),
        "Engine": r["engine"] + (f" {r['engine_version']}" if r.get("engine_version") else "")
                  + (f" ({r['engine_build']})" if r.get("engine_build") else ""),
        "Sampling": SAMPLING.get(r["sampling"], r["sampling"]),
        "Drafter": r.get("drafter", ""),
        "Thinking": r["thinking"],
    }


def score_columns(r):
    rk = r["ranked"]
    return {
        COLS["script"]: cell(rk["columns"]["script"]),
        COLS["words"]: cell(rk["columns"]["words"]),
        COLS["thread"]: cell(rk["columns"]["thread"]),
        "Controls": controls(rk),
        "Cut": rk["cut"],
        "Leak items / 1k words": rk["per_1k_words"],
        "Bench": r["bench_version"],
        "Seeds in file": r["seeds_in_file"],
    }


def table(entries, extra=None, lead=()):
    """One flat DataFrame for a board: entries are {"id", optional "rank"}; extra(row) adds columns.
    Order: rank, what the row is, its counts, then the rest of the configuration."""
    lines = []
    for e in entries:
        r = ROWS[e["id"]]
        cfg = config_columns(r)
        d = {}
        if "rank" in e:
            d["Rank"] = e["rank"]
        d["Model"] = cfg.pop("Model") + (" (dev)" if r.get("status") == "development" else "")
        d["Configuration"] = cfg.pop("Configuration") + (" †" if r.get("picked_on_main_set") else "")
        for k in lead:                       # the field a comparison board varies, next to the configuration
            d[k] = cfg.pop(k)
        sc = score_columns(r)
        for k in (COLS["script"], COLS["words"], COLS["thread"], "Controls"):
            d[k] = sc.pop(k)
        if extra:
            d.update(extra(r))
        d.update(cfg)
        d.update(sc)
        d["Note"] = note(r)
        lines.append(d)
    return pd.DataFrame(lines)


def show(df, empty):
    if df.empty:
        return gr.Markdown(empty)
    return gr.Dataframe(df, interactive=False, wrap=True)


def main_table():
    def extra(r):
        return {"Family": r.get("family", ""), "Params": params(r)}
    return table(LB["boards"]["main"], extra)


def fixes_tables():
    out = {}
    for model, entries in LB["boards"]["fixes"].items():
        def extra(r):
            s = ROWS.get(r.get("stock_row") or "")
            return {"Stock row, same engine and sampling": cell(s["ranked"]["columns"][LB["order_by"]]) if s else ""}
        out[model] = table(entries, extra)
    return out


def per_language():
    ids = [e["id"] for e in LB["boards"]["main"]]
    for entries in LB["boards"]["fixes"].values():
        ids += [e["id"] for e in entries if e["id"] not in ids]
    col = "words"
    lines = []
    for i in ids:
        r = ROWS[i]
        d = {"Model": r["model"], "Configuration": "stock" if r["weights"] == "official" else r["config"],
             "Engine": r["engine"], "Sampling": r["sampling"]}
        for lang, name in LB["languages"].items():
            p = r["ranked"]["per_language"].get(lang)
            d[name] = f"{p[col]}/{p['n']}" if p else ""
        d["All"] = f"{r['ranked']['columns'][col]['k']}/{r['ranked']['columns'][col]['n']}"
        lines.append(d)
    return pd.DataFrame(lines)


def six_seeds():
    lines = []
    for r in LB["rows"]:
        if not r.get("full") or r["hidden"]:
            continue
        f = r["full"]
        d = config_columns(r)
        d.update({COLS[c]: cell(f["columns"][c]) for c in ("script", "words", "thread")})
        d.update({"Controls": controls(f), "Cut": f["cut"], "Leak items / 1k words": f["per_1k_words"], "Note": note(r)})
        lines.append(d)
    return pd.DataFrame(lines)


LEAD = {"engines": ("Engine",), "sampling": ("Sampling",), "drafters": ("Drafter",), "quants": ("Quant",)}


def flat_board(name):
    entries = [e for m in LB["boards"][name].values() for e in m]
    return table(entries, lead=LEAD.get(name, ()))


HOW_TO = f"""
**Add your model.** Start any OpenAI-compatible server (llama.cpp, vLLM, LM Studio, Ollama, ...) with thinking off, then:

```
uvx langleak-bench --base-url http://127.0.0.1:8080 --tier ranked
uvx langleak-bench check langleak-results/<name>/<name>.jsonl --model "Some-Model-8B, Q4_K_M" --server "llama.cpp b1234"
```

About 240 requests (15 languages × 6 prompts × 2 seeds, plus 62 controls). Open a pull request on the
[results dataset](https://huggingface.co/datasets/Baguvics/langleak-bench-results) with the `.jsonl` and the
`.meta.json` that `check` writes, and one entry in `leaderboard_rows.json`. The answers are scored again from the
file, so no number is taken over. Details: [SUBMITTING.md]({SUBMITTING}).
"""

ABOUT = f"""
**What is counted.** Answers in 15 languages (Russian, Ukrainian, German, French, Spanish, Hungarian, Greek, Arabic,
Hebrew, Hindi, Thai, Korean, Japanese, Simplified and Traditional Chinese) are checked for text that does not belong:

- **{COLS['script']}**: a character of another script, a glued word, an answer in another language, or a broken
  (empty or looping) answer;
- **{COLS['words']}**: the first column, or a foreign word;
- **{COLS['thread']}**: the rule of the first results pages, broken answers included.

A row is a configuration: model, weights, quant, engine, sampling, drafter (speculative decoding), thinking.

Each cell is *answers flagged / answers* · share (95% range). Lower is better. **Controls** are requests where
switching language, writing code, keeping a name or calling a tool is the right answer: a fix that makes a model
refuse to switch language fails them.

**One slice for every row.** All boards count seeds 1–2 of the main set (180 answers, 62 controls), whatever more a
file holds; six-seed files also appear in the *Six seeds* tab. Rows of benchmark 0.2.0 and 0.3.0 share prompts and
detector and are comparable.

**Ranks are ranges.** Rows are ordered by *{COLS[LB['order_by']]}*. {LB['rank_rule']}. The ranges take answers as
independent; answers to one prompt share a topic, so the true ranges are at least this wide.

**Reference configuration** (main board): official weights, llama.cpp, thinking off; standard sampling where such
a row exists.

**Caveats.** Rows marked *development* are the two models the detector's rules were tuned on. Fixes marked *picked
on this prompt set* were chosen while looking at these prompts; their held-out numbers are in the
[Qwen4 results page]({REPO}/blob/main/results/qwen4-35b-a3b/README.md). The detector has blind spots and false
alarms: see [the detector's rules and limits]({REPO}#the-detector-rules-and-limits).

Built by `eval/leaderboard.py` ({LB['generated_by']}).
"""


def build():
    with gr.Blocks(title="langleak-bench leaderboard") as demo:
        gr.Markdown("# langleak-bench leaderboard\nHow often does a model put foreign words or characters into "
                    "answers in 15 languages? One row per configuration: model, weights, quant, engine, sampling, "
                    "thinking. Cells: answers flagged / answers · share (95% range); lower is better. "
                    "*(dev)*: development row, the detector was tuned on this model; not ranked. †: fix picked on this prompt set.")
        with gr.Accordion("How to add your model", open=False):
            gr.Markdown(HOW_TO)
        with gr.Tabs():
            with gr.Tab("Leaderboard"):
                gr.Markdown("One row per model in its reference configuration (official weights, llama.cpp, "
                            "thinking off).")
                show(main_table(), "No rows yet.")
                hero = os.path.join(HERE, "hero-debates.png")
                if os.path.exists(hero):
                    gr.Image(hero, show_label=False, interactive=False)
            with gr.Tab("Fixes and weights"):
                gr.Markdown("Adapters and merged builds next to the stock rows of the same model. Each fix names the "
                            "stock row of the same engine and sampling.")
                for model, df in fixes_tables().items():
                    gr.Markdown(f"### {model}")
                    show(df, "")
            with gr.Tab("Engines"):
                gr.Markdown("The same weights and sampling on more than one engine. The merged fix is stored F16 on "
                            "llama.cpp and Q8_0 on Strata (Strata cannot read F16 attention weights). Strata runs do "
                            "not record a drafter.")
                show(flat_board("engines"), "No configuration on more than one engine yet.")
            with gr.Tab("Sampling"):
                gr.Markdown("The same model with standard fields only, and with the llama.cpp fields top_k and min_p.")
                show(flat_board("sampling"), "No configuration with two sampling policies yet.")
            with gr.Tab("Drafters"):
                gr.Markdown("The same configuration with other speculative-decoding settings (native MTP head, no "
                            "speculation, a separate drafter). Each setting changes which answer a seed gives, so "
                            "rows are samples, not copies.")
                show(flat_board("drafters"), "No configuration with two drafter settings yet.")
            with gr.Tab("Quant ladder"):
                gr.Markdown("Official weights of one model at several quants, same engine, sampling and drafter. "
                            "The engine build is named in the Engine column: the Qwen4 UD-IQ4_XS rows ran on a local "
                            "llama.cpp build, the Q8_0 row on the upstream release on a rented GPU.")
                show(flat_board("quants"), "*Waiting for data:* quant ladders (BF16 / Q8 / Q6 / Q4 / Q3) come with "
                     "the next wave of runs.")
            with gr.Tab("Per language"):
                gr.Markdown(f"*{COLS['words']}*: answers flagged of 12 per language (6 prompts × 2 seeds). A single "
                            "cell is a rough number.")
                show(per_language(), "")
            with gr.Tab("Six seeds"):
                gr.Markdown("Files with six seeds (540 answers): narrower ranges. Not mixed into the ranks.")
                show(six_seeds(), "No six-seed rows.")
            if SHOW_VARIANTS:
                with gr.Tab("Modified weights"):
                    show(table(LB["boards"]["variants"]), "No rows.")
            with gr.Tab("About"):
                gr.Markdown(ABOUT)
    return demo


if __name__ == "__main__":
    build().launch()
