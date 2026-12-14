"""The pictures of the leaderboard, from leaderboard.json (eval/leaderboard.py). Needs matplotlib.

  python -X utf8 eval/leaderboard_chart.py                          # out/leaderboard/ -> out/leaderboard/charts/
  python -X utf8 eval/leaderboard_chart.py --lb DIR/leaderboard.json --out DIR --column words

Three variants, each as PNG and SVG:

  debates   one dot with its 95% range per configuration, grouped by the questions people argue about: the engine,
            the sampling fields, the quant, fixes, other models. Groups fill themselves from the boards of
            leaderboard.json (engines, sampling, quants, main); a group with no rows yet says so.
  languages heatmap: configurations x the 15 languages, leaking answers of the 12 per language and row.
  dumbbell  per language: the unchanged model, then the fix (default: the merged adapter on llama.cpp).

Every number is read from leaderboard.json, at the shared ranked slice (180 answers a row, 12 a language), so the
pictures change when rows are added and the builder is run again.
"""
import argparse
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# dataviz reference palette (light): the first three categorical slots validate all-pairs
SERIES = {"official": "#257de0", "lora": "#f47230", "merged": "#00b894", "modified": "#6a4ce2"}
WEIGHT_NAMES = {"official": "Official weights", "lora": "Adapter loaded at run time (LoRA)",
                "merged": "Adapter merged into the GGUF", "modified": "Modified weights"}
INK, INK2, GRID, AXIS, SURFACE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
SEQ = ["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
FONT = ["Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"]
SITE = "baguvics.github.io/langleak-bench"
FOOT = 1.35   # inches below the plot: four footer lines
COMMAND = "uvx langleak-bench --base-url http://127.0.0.1:8080 --tier ranked"

# The fixes shown in the debates chart (the newest public build of each), in this order, when present. The fixes of
# the benchmark's author (rows with author_row) are not shown in the charts: they sit in a block of their own.
FIX_PICKS = ["qwen4-lpfchan32", "qwen4-ungarbled2", "qwen4-kataguru-nocjk"]
# Rows of the heatmap besides the main board, when present.
HEAT_PICKS = ["qwen4-stock-llama-6s", "qwen4-strata-stock", "qwen4-lpfchan32", "qwen4-ungarbled2",
              "qwen4-kataguru-nocjk"]


def setup():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": FONT, "font.size": 10,
                         "svg.fonttype": "none", "axes.edgecolor": AXIS, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "figure.facecolor": SURFACE,
                         "axes.facecolor": SURFACE})


def short_model(r):
    return {"Qwen4-35B-A3B": "Qwen4-35B-A3B", "Qwen3-4B-Instruct-2507": "Qwen3-4B-2507",
            "Gemma 3 12B it QAT": "Gemma 3 12B"}.get(r["model"], r["model"])


QUANT_ORDER = ("BF16", "F16", "Q8_0", "Q6_K", "Q5_K_M", "IQ4_XS", "Q4_K_M", "IQ3_S", "IQ3_XXS", "IQ2_M")


def quant_rank(q):
    """Larger quants first; unknown names last."""
    q = q.replace("UD-", "")
    return QUANT_ORDER.index(q) if q in QUANT_ORDER else len(QUANT_ORDER)


def label(r, with_model=False):
    parts = [short_model(r) + (f" {r['quant']}" if r.get("_quant") else "")] if with_model else []
    parts.append("stock" if r["weights"] == "official" else r["config"])
    if r.get("_quant") and not with_model:
        parts[-1] += f" {r['quant']}"
    eng = r["engine"].split(" ")[0]
    if r.get("_build") and r.get("engine_build"):
        eng += f" {r['engine_build']}"
    if r.get("_build") and (r.get("parallel") or 1) > 1:
        eng += f", {r['parallel']} at a time"
    extra = [eng]
    if r.get("_drafter"):
        extra.append({"none": "no speculation"}.get(r["drafter"], r["drafter"]))
    elif r.get("_quant") and r.get("_build") and r.get("drafter") == "none":   # the quant ladder only
        extra.append("no speculation")
    if r["sampling"] == "standard":
        extra.append("standard sampling")
    elif r["sampling"] == "llama":
        extra.append("+top_k/min_p")
    text = ", ".join(parts) + "  (" + ", ".join(extra) + ")"
    if r.get("chart_note") and r.get("_model"):
        text += f" — {r['chart_note']}"
    if r.get("picked_on_main_set"):
        text += " †"
    if r.get("status") == "development":
        text += " (dev)"
    if r.get("_quant") and str(r.get("second_file", "")).startswith("own n-gram"):
        text += " ‡"
    return text


def footer(fig, lb, column, extra="", ranges=True):
    v = sorted({r["bench_version"] for r in lb["rows"]})
    lines = [f"langleak-bench {' / '.join(v)} (same prompts and detector) · Qwen4-35B-A3B: UD-IQ4_XS GGUF unless a row names another quant · "
             "thinking off · every row: 180 answers = 15 languages × 6 prompts × 2 seeds",
             f"counted: {lb['column_names'][column]}"
             + (" · lines: exact 95% range (answers taken as independent, so at least this wide)" if ranges else ""),
             "† fix tuned or picked on this prompt set (flatters it; see the held-out sets in the repo)   "
             "(dev) development row: the detector's rules were tuned on this model, not ranked" + extra,
             f"Measure your model: {COMMAND}      {SITE}"]
    for i, t in enumerate(lines):
        # fixed spacing in inches, so the footer keeps its size on a taller figure (FOOT inches in all)
        fig.text(0.012, (0.12 + 0.24 * (len(lines) - 1 - i)) / fig.get_figheight(), t, fontsize=8.2,
                 color=INK if i == len(lines) - 1 else INK2, weight="bold" if i == len(lines) - 1 else "normal")


def pct(c):
    return 100 * c["k"] / c["n"], 100 * c["lo"], 100 * c["hi"]


# ---- variant 1: the debates ----------------------------------------------------------------------------------------
DEBATE_MODEL = "Qwen4-35B-A3B"


def debate_groups(lb):
    rows = {r["id"]: r for r in lb["rows"]}
    b = lb["boards"]

    def board(name, **flags):
        out = []
        for model, entries in b[name].items():
            if model != DEBATE_MODEL:   # the chart is about Qwen4: the quant ladders of other models are not rows of it
                continue
            for e in sorted(entries, key=lambda e: (e["group"], rows[e["id"]]["engine"] != "llama.cpp",
                                                    quant_rank(rows[e["id"]].get("quant", "")))):
                out.append(dict(rows[e["id"]], **flags))
        return out

    groups = [
        ("Is it the engine?", "same GGUF on llama.cpp and Strata; the merged fix is F16 on llama.cpp, Q8_0 on Strata",
         board("engines"), "vLLM, LM Studio, Ollama: no rows yet"),
        ("Is it the sampling settings?", "same model, engine and drafter, with and without top_k / min_p", board("sampling"), None),
        ("Is it the drafter?", "native MTP head, no speculation, DFlash2 drafter (draft 3)",
         board("drafters", _drafter=1), "no rows yet"),
        ("Is it the quant?", "‡ loaded its own n-gram table (11.5 or 15.4 GB; the UD-IQ4_XS rows the Q8_0 table, 21.8 GB): not a clean quant effect yet",
         board("quants", _quant=1, _build=1), "no quant ladder yet"),
    ]
    stock = rows.get("qwen4-stock-llama-6s")
    fixes = ([stock] if stock else []) + [rows[i] for i in FIX_PICKS if i in rows]
    groups.append(("Do the fixes work?", "Qwen4-35B-A3B, llama.cpp", fixes, None))
    others = [dict(rows[x["id"]], _model=1, _quant=1) for x in b["main"]]
    groups.append(("Is it just Qwen4?", "one row per model: official weights, llama.cpp", others, "one family so far"))
    return groups


def headline(lb, column):
    main = {x["id"] for x in lb["boards"]["main"]}
    q = [r for r in lb["rows"] if r["id"] in main and r["family"] == "Qwen4"]
    if not q:
        return "Which configurations put foreign words into answers?"
    c = q[0]["ranked"]["columns"][column]
    return (f"{q[0]['model']} leaks into {round(100 * c['k'] / c['n'])}% of its answers. "
            "Is it the engine, the settings, the quant?")


def chart_debates(lb, column, out):
    groups = debate_groups(lb)
    items = []   # (kind, payload)
    for title, sub, rs, pending in groups:
        items.append(("head", (title, sub)))
        for r in rs:
            items.append(("row", r))
        if pending and len(rs) < 2:
            items.append(("pending", pending))
    h = 1.9 + 0.34 * len(items) + FOOT
    fig = plt.figure(figsize=(12, h), dpi=160)
    top, bottom = 1 - 1.65 / h, FOOT / h
    ax = fig.add_axes([0.40, bottom, 0.50, top - bottom])
    n = len(items)
    ax.set_ylim(n - 0.4, -0.7)
    xmax = 70
    ax.set_xlim(0, xmax)
    for x in range(0, xmax + 1, 10):
        ax.axvline(x, color=GRID, lw=1, zorder=0)
    ax.set_yticks([])
    ax.tick_params(axis="x", length=0, labelsize=9)
    ax.xaxis.tick_top()
    ax.set_xticks(range(0, xmax + 1, 10))
    ax.set_xticklabels([f"{x}%" for x in range(0, xmax + 1, 10)])
    for s in ("left", "right", "bottom", "top"):
        ax.spines[s].set_visible(False)
    used = set()
    for y, (kind, p) in enumerate(items):
        if kind == "head":
            title, sub = p
            ax.text(-0.765, y + 0.12, title, transform=ax.get_yaxis_transform(), ha="left", va="center",
                    fontsize=11.5, weight="bold", color=INK)
            if sub:
                ax.text(1.0, y + 0.12, sub, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=8.5,
                        color=INK2, style="italic")
            ax.axhline(y + 0.55, color=AXIS, lw=0.6, xmin=-0.78, xmax=1.0, clip_on=False)
        elif kind == "pending":
            ax.text(-0.74, y, "—", transform=ax.get_yaxis_transform(), ha="left", va="center", color=INK2)
            ax.text(1, y, p, ha="left", va="center", fontsize=9, color=INK2, style="italic")
        else:
            r = p
            c = r["ranked"]["columns"][column]
            mid, lo, hi = pct(c)
            col = SERIES[r["weights"]]
            used.add(r["weights"])
            ax.plot([lo, hi], [y, y], color=col, lw=2.2, solid_capstyle="round", zorder=2, alpha=0.55)
            ax.scatter([mid], [y], s=58, color=col, edgecolors=SURFACE, linewidths=2, zorder=3)
            ax.text(min(hi, xmax) + 1.2, y, f"{c['k']}/{c['n']}", va="center", fontsize=9, color=INK)
            ax.text(-0.74, y, label(r, with_model=bool(r.get("_model"))),
                    transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=9.3, color=INK)
    fig.text(0.012, 1 - 0.35 / h, headline(lb, column), fontsize=17, weight="bold", color=INK, va="top")
    fig.text(0.012, 1 - 0.80 / h, f"Share of answers with a leak ({lb['column_names'][column]}), dot = measured, "
             "line = 95% range. Lines that do not overlap differ clearly.", fontsize=10.5, color=INK2, va="top")
    handles = [plt.Line2D([], [], marker="o", ls="", markersize=8, markerfacecolor=SERIES[w],
                          markeredgecolor=SURFACE, label=WEIGHT_NAMES[w]) for w in SERIES if w in used]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 1 - 1.02 / h), frameon=False, fontsize=9,
               labelcolor=INK2, handletextpad=0.3, ncol=len(handles))
    footer(fig, lb, column)
    save(fig, out, "hero-debates")


# ---- variant 2: languages heatmap ----------------------------------------------------------------------------------
def heat_rows(lb):
    rows = {r["id"]: r for r in lb["rows"]}
    ids = [i for i in HEAT_PICKS if i in rows]
    ids += [x["id"] for x in lb["boards"]["main"] if x["id"] not in ids and not x["id"].startswith("qwen4")]
    return [rows[i] for i in ids]


def chart_languages(lb, column, out):
    rs = heat_rows(lb)
    langs = list(lb["languages"])
    fig_h = 1.9 + 0.42 * len(rs) + FOOT
    fig = plt.figure(figsize=(13, fig_h), dpi=160)
    top, bottom = 1 - 1.55 / fig_h, FOOT / fig_h
    ax = fig.add_axes([0.335, bottom, 0.60, top - bottom])
    cmap = LinearSegmentedColormap.from_list("seq", SEQ)
    for y, r in enumerate(rs):
        for x, lang in enumerate(langs):
            p = r["ranked"]["per_language"].get(lang)
            if not p:
                continue
            k, n = p[column], p["n"]
            v = k / n
            ax.add_patch(plt.Rectangle((x + 0.04, y + 0.06), 0.92, 0.88, color=cmap(v), lw=0))
            ax.text(x + 0.5, y + 0.5, str(k) if k else "·", ha="center", va="center", fontsize=9.5,
                    color=SURFACE if v > 0.45 else (INK2 if not k else INK))
        tot = r["ranked"]["columns"][column]
        ax.text(len(langs) + 0.25, y + 0.5, f"{tot['k']}/{tot['n']}", ha="left", va="center", fontsize=9.5, color=INK)
        ax.text(-0.25, y + 0.5, label(r, with_model=r["model"] != "Qwen4-35B-A3B" or r["id"] == "qwen4-stock-llama-6s"),
                ha="right", va="center", fontsize=9.2, color=INK)
    ax.set_xlim(0, len(langs))
    ax.set_ylim(len(rs), 0)
    ax.axis("off")
    for x, lang in enumerate(langs):
        name = lb["languages"][lang].replace("Chinese (Simplified)", "Chinese S.").replace("Chinese (Traditional)", "Chinese T.")
        ax.text(x + 0.5, -0.15, name, rotation=40, ha="left", va="bottom", fontsize=9, color=INK2,
                rotation_mode="anchor")
    ax.text(len(langs) + 0.25, -0.15, "all", ha="left", va="bottom", fontsize=9, color=INK2)
    fig.text(0.012, 1 - 0.3 / fig_h, "Where does Qwen4-35B-A3B leak, and what do the fixes leave?", fontsize=17,
             weight="bold", color=INK, va="top")
    fig.text(0.012, 1 - 0.72 / fig_h, f"Answers with a leak ({lb['column_names'][column]}) of the 12 per language "
             "(6 prompts × 2 seeds). Darker = more. Rows are configurations.", fontsize=10.5, color=INK2, va="top")
    footer(fig, lb, column, ranges=False, extra="   · 12 answers a cell: a single cell is a rough number")
    save(fig, out, "hero-languages")


# ---- variant 3: dumbbell, stock -> fix by language -----------------------------------------------------------------
def chart_dumbbell(lb, column, out, fix_id="qwen4-merged-v1-f16", stock_id=None):
    rows = {r["id"]: r for r in lb["rows"]}
    fix = rows[fix_id]
    stock = rows[stock_id or fix["stock_row"]]
    langs = list(lb["languages"])
    order = sorted(langs, key=lambda l: -stock["ranked"]["per_language"][l][column])
    h = 1.6 + 0.36 * len(order) + FOOT
    fig = plt.figure(figsize=(12, h), dpi=160)
    top, bottom = 1 - 1.5 / h, FOOT / h
    ax = fig.add_axes([0.2, bottom, 0.68, top - bottom])
    a_col, b_col = "#1757ac", "#84b9f3"   # one hue, two shades
    ax.set_xlim(0, 12)
    ax.set_ylim(len(order) - 0.4, -0.6)
    for x in range(0, 13, 2):
        ax.axvline(x, color=GRID, lw=1, zorder=0)
    for y, l in enumerate(order):
        s = stock["ranked"]["per_language"][l][column]
        f = fix["ranked"]["per_language"][l][column]
        ax.plot([f, s], [y, y], color=AXIS, lw=2, zorder=1, solid_capstyle="round")
        ax.scatter([s], [y], s=64, color=a_col, edgecolors=SURFACE, linewidths=2, zorder=3, clip_on=False)
        ax.scatter([f], [y], s=64, color=b_col, edgecolors=SURFACE, linewidths=2, zorder=4, clip_on=False)
        ax.text(-0.3, y, lb["languages"][l], ha="right", va="center", fontsize=9.8, color=INK)
        ax.text(12.3, y, f"{s} → {f}", ha="left", va="center", fontsize=9.5, color=INK)
    ax.set_yticks([])
    ax.xaxis.tick_top()
    ax.set_xticks(range(0, 13, 2))
    ax.set_xticklabels([f"{x}/12" for x in range(0, 13, 2)])
    ax.tick_params(axis="x", length=0, labelsize=9)
    for s in ("left", "right", "bottom", "top"):
        ax.spines[s].set_visible(False)
    tot_s, tot_f = stock["ranked"]["columns"][column], fix["ranked"]["columns"][column]
    fig.text(0.012, 1 - 0.3 / h, f"One file, {tot_s['k']} → {tot_f['k']} leaking answers of 180",
             fontsize=17, weight="bold", color=INK, va="top")
    fig.text(0.012, 1 - 0.72 / h, f"Qwen4-35B-A3B on llama.cpp, by language: answers with a leak "
             f"({lb['column_names'][column]}) of 12.", fontsize=10.5, color=INK2, va="top")
    handles = [plt.Line2D([], [], marker="o", ls="", markersize=8, markerfacecolor=c, markeredgecolor=SURFACE,
                          label=t) for c, t in ((a_col, label(stock)), (b_col, label(fix)))]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 1 - 1.0 / h), frameon=False, fontsize=9,
               labelcolor=INK2, ncol=2, handletextpad=0.3)
    footer(fig, lb, column, ranges=False, extra="   · 12 answers a language: a single row is a rough number")
    save(fig, out, "hero-dumbbell")


def save(fig, out, name):
    os.makedirs(out, exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(os.path.join(out, f"{name}.{ext}"), facecolor=SURFACE)
    plt.close(fig)
    print("wrote", os.path.join(out, name + ".png"), "and .svg")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lb", default=os.path.join(ROOT, "out", "leaderboard", "leaderboard.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "out", "leaderboard", "charts"))
    ap.add_argument("--column", choices=("script", "words", "thread"), default="words")
    a = ap.parse_args(argv)
    with open(a.lb, encoding="utf8") as f:
        lb = json.load(f)
    setup()
    chart_debates(lb, a.column, a.out)
    chart_languages(lb, a.column, a.out)
    chart_dumbbell(lb, a.column, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
