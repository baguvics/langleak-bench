"""What the pages say about a row: constants, the reading of leaderboard.json, names and numbers as text.
No markup here (build_site.py and the page modules make it)."""
import html
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PAGES_URL = "https://baguvics.github.io/langleak-bench/"
REPO = "https://github.com/baguvics/langleak-bench"
DATASET = "https://huggingface.co/datasets/Baguvics/langleak-bench-results"
SPACE = "https://huggingface.co/spaces/Baguvics/langleak-leaderboard"
PYPI = "https://pypi.org/project/langleak-bench/"
FIX_REPO = "https://github.com/baguvics/qwen4-langleak-fix"
LPF = "https://huggingface.co/LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA"
KATAGURU = "https://huggingface.co/kataguru/Qwen4-35B-A3B-No-CJK-Bleed-GGUF"
ARCHIVE = PAGES_URL + "archive/0.3.2/"   # only the GitHub Pages folder holds it, so the address is absolute
# every public fix measured here, in one neutral list (the author's own among them, not first)
KNOWN_FIXES = [
    ("LPFchan, Multilingual-Fix LoRA (output matrix)", LPF),
    ("Cold-ServeLabs, Ungarbled LoRA v1 and v2", "https://huggingface.co/Cold-ServeLabs/Qwen4-35B-A3B-Ungarbled-v2-JP-DE-FR-PL-LoRA"),
    ("kataguru, No-CJK-Bleed merged builds", KATAGURU),
    ("baguvics (the author of this benchmark), qwen4-langleak-fix adapter; project finished", FIX_REPO),
]
DOI = "10.5281/zenodo.25027455"  # concept DOI on Zenodo: every version, resolves to the latest
DOI_URL = "https://doi.org/" + DOI
COMMAND = "uvx langleak-bench --base-url http://127.0.0.1:8080 --tier ranked"
SUBMIT = 'uvx langleak-bench submit langleak-results/<name> --model "Some-Model-8B, Q4_K_M" --server "llama.cpp b1234"'
EXAMPLE = ("Die Atmosphäre enthält viele kleine Moleküle,主要是 Stickstoff und Sauerstoff.",
           "A German answer of the unchanged Qwen4-35B-A3B, with a Chinese phrase in the middle")
EXAMPLE_ROW = "qwen4-stock-standard"
WEIGHTS = {"official": "official", "lora": "adapter (LoRA)", "merged": "adapter merged", "modified": "modified weights, third party"}
SAMPLING = {"standard": "standard (t 0.7, top-p 0.8)", "llama": "+ top_k 20, min_p 0"}
SAMPLING_SHORT = {"standard": "standard sampling", "llama": "+ top_k, min_p"}
# the three counts, in plain words
METRIC = "foreign words or characters"
METRIC_SCRIPT = "other script or broken"
METRIC_THREAD = "thread rule"
SCRIPT_MEANS = ("characters of another script, a glued word, a whole answer in another language, or an empty or looping "
                "answer; no word list is involved")
THREAD_MEANS = ("an answer is flagged when it holds characters of another script, a glued word, Latin words inside a text "
                "in another script, English function words in another Latin-script language, is as a whole in another "
                "language, or is broken (empty or looping). Unlike the count of foreign words or characters, it also "
                "counts names and acronyms between native words")
E = html.escape


class Data:
    def __init__(self, lb):
        self.lb = lb
        self.rows = {r["id"]: r for r in lb["rows"]}
        self.col = lb["order_by"]
        self.names = lb["column_names"]
        self.reruns = None   # thinking.json's "reruns", set by build_site.py

    def k(self, rid, col=None, tier="ranked"):
        r = self.rows.get(rid)
        if not r or not r.get(tier):
            return None
        return r[tier]["columns"][col or "words"]["k"]

    def have(self, *ids, tier="ranked"):
        return all(self.k(i, tier=tier) is not None for i in ids)


def flat(d, name):
    return [e for m in d.lb["boards"][name].values() for e in m]


def cell(c):
    """'9/180 · 5% (2–9)' and the share, for the Space card."""
    if not c:
        return "n/a", -1
    return f"{c['k']}/{c['n']} · {100 * c['k'] / c['n']:.0f}% ({100 * c['lo']:.0f}–{100 * c['hi']:.0f})", c["k"] / c["n"]


def count_text(c):
    """'9 of 180, 5% (2–9%)'"""
    if not c:
        return "n/a"
    return f"{c['k']} of {c['n']}, {100 * c['k'] / c['n']:.0f}% ({100 * c['lo']:.0f}–{100 * c['hi']:.0f}%)"


def controls(rk):
    t = f"{rk['controls_passed']}/{rk['controls_n']}"
    return t + (f" ({rk['controls_na']} n/a)" if rk["controls_na"] else ""), rk["controls_passed"] / max(1, rk["controls_n"])


def params(r):
    t, a = r.get("params_total_b"), r.get("params_active_b")
    if t is None:
        return ""
    return f"{t}B" if a in (t, None) else f"{t}B / {a}B {r.get('params_active_label') or 'active'}"


def model_name(r):
    return r["model"] + (" (dev)" if r.get("status") == "development" else "")


def config_name(r):
    return ("stock" if r["weights"] == "official" else r["config"]) + (" †" if r.get("picked_on_main_set") else "")


def engine(r):
    v = r.get("engine_version") or ""
    if v.lower().startswith(r["engine"].lower()):   # "Strata 0.1.75.1" already names the engine
        v = v[len(r["engine"]):].strip()
    t = r["engine"] + (f" {v}" if v else "")
    t += f" ({r['engine_build']})" if r.get("engine_build") else ""
    return t + (f", {r['parallel']} requests at a time" if (r.get("parallel") or 1) > 1 else "")


def short_engine(r):
    v = (r.get("engine_version") or "")
    if v.lower().startswith(r["engine"].lower()):
        v = v[len(r["engine"]):].strip()
    return (r["engine"] + " " + v.split("-")[0]).strip()


def slug(model):
    return re.sub(r"[^a-z0-9.]+", "-", model.lower()).strip("-")


def p_short(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def p_text(p):
    return "1" if p >= 0.995 else f"{p:.2g}" if p >= 0.001 else f"{p:.1e}".replace("e-0", "e-")


def signed(x):
    return f"{x:+.1f}".replace("-", "−")


def vs_base_text(r):
    """A row of a setup group: the base itself, the paired test against the base, or "base pending"."""
    vb = r.get("vs_base")
    if vb:
        return (f"{signed(vb['diff_pts'])} points ({signed(vb['ci'][0])} to {signed(vb['ci'][1])}); "
                f"{vb['prompts_fewer']} prompts fewer, {vb['prompts_more']} more, p {p_short(vb['p'])}")
    if r.get("setup_group") and r.get("weights") == "official":
        return "the group's base"
    return "base pending"


def quality_text(r):
    """Top-1 agreement, mean KL and code that parses, when the row carries them."""
    q = r.get("quality") or {}
    parts = []
    if q.get("top1_agreement") is not None:
        parts.append(f"top-1 {q['top1_agreement']:.1%}")
    if q.get("kl_mean") is not None:
        parts.append(f"KL {q['kl_mean']:.3f}")
    if q.get("code_pass") is not None:
        parts.append(f"code {q['code_pass']:.0%}")
    return "; ".join(parts)


def marks_text(r):
    """The marks of a fix row (eval/marks.py): numbers against its stock row, or nothing."""
    mk = r.get("marks") or {}
    note = str((mk.get("marks") or {}).get("note", ""))
    if note.startswith("not compared"):
        return note
    items = [v for k, v in (mk.get("marks") or {}).items() if k != "note"]
    if not items:
        return ""
    return "; ".join(items) + f" (against {mk['stock_row']}" + ("" if mk.get("same_setup") else ", another setup") + ")"


def limit_notes(r, tier="ranked"):
    """What limits the reading of a row's count: the row's own note, then what the counts themselves say."""
    out = [r["note"]] if r.get("note") else []
    rk = r[tier]
    if rk.get("controls_na") and "n/a" not in (r.get("note") or ""):
        out.append(f"{rk['controls_na']} of {rk['controls_n'] + rk['controls_na']} controls are not applicable.")
    if (rk.get("broken") or 0) >= 5 and "broken" not in (r.get("note") or ""):
        out.append(f"{rk['broken']} of {rk['answers']} answers are broken (empty or looping) and count as flagged.")
    return out


def answer_url(rel):
    """An answer file in the results dataset; rel is the path inside the repository (results/..., pilot/...)."""
    return f"{DATASET}/blob/main/{rel}"


# The n-gram experiment of 2026-12-16 (results/ngram-2026-12-16): weights and the n-gram table changed one at a time.
NGRAM_TABLE = {
    "qwen4-35b-a3b-ngram-iq4xs-iq4nl": "IQ4_NL (as shipped)", "qwen4-35b-a3b-ngram-iq4xs-q51": "Q5_1",
    "qwen4-35b-a3b-ngram-iq4xs-q80": "Q8_0", "qwen4-35b-a3b-ngram-iq4xs-bf16": "BF16",
    "qwen4-35b-a3b-ud-iq3s-ref": "IQ4_NL (as shipped)", "qwen4-35b-a3b-ngram-iq3s-q80": "Q8_0",
    "qwen4-35b-a3b-ista-gsq-rco-iq3s": "Q8_0 (as shipped)", "qwen4-35b-a3b-ngram-iq2m-q80": "Q8_0",
}
NGRAM_ROWS = list(NGRAM_TABLE)
OUTSIDE_FOOTNOTE = "Outside the selection rule: added because its authors say it fixes wrong-language replies, so not a neutral pick."
TYPES = [("official", "Official weights: quants"),
         ("setup", "Engines, drafters, sampling"),
         ("fix", "Fixes (adapters and merged)"),
         ("author's fix", "Fixes by the author of this benchmark"),
         ("third party", "Third-party builds (modified weights)"),
         ("Basalt", "Other engines (Basalt)"),
         ("outside rule", "Outside the selection rule")]


def block_reference(rs):
    """The settings the rows of a model share most: the main-board row's drafter and engine, the most common sampling."""
    off = [r for r in rs if r["weights"] == "official" and r["engine"] == "llama.cpp"] or rs
    samp = {}
    for r in off:
        samp[r.get("sampling")] = samp.get(r.get("sampling"), 0) + 1
    ref = next((r for r in off if r.get("drafter_default")), off[0])
    return {"drafter": ref.get("drafter"), "engine": ref["engine"], "engine_build": ref.get("engine_build"),
            "sampling": max(samp, key=samp.get)}


def row_type(r, ref):
    if r["weights"] == "modified":
        return 6 if "outside the rule" in (r.get("config") or "") else 4
    if r["weights"] in ("lora", "merged"):
        return 3 if r.get("author_row") else 2
    if r["engine"] == "Basalt":
        return 5
    if r["engine"] != "llama.cpp" or r.get("sampling") != ref["sampling"] or (
            r.get("drafter") not in (None, "", "not recorded", ref["drafter"])):
        return 1
    return 0


def row_label(r, ref):
    """What the row is, in a few words: quant and source, then what differs from the usual rows of the model."""
    q = r.get("quant") or ""
    src = r.get("weights_source") or ""
    owner = src.split("/")[0] if src else ""
    if r["weights"] == "modified":
        base = src.split("/")[-1] if "/" in src else r["config"]
        name = (owner + " " if owner else "") + re.sub(r"[-_.]?(GGUF|gguf|Basalt)(-MTP)?$", "", base)
        ver = re.search(r" (v1\.\d)", r.get("config") or "")
        head = name + (" " + ver.group(1) if ver else "") + (f", {q}" if q else "")
    elif r["weights"] in ("lora", "merged"):
        head = config_name(r) + (f", {q}" if q else "")
    else:
        head = q + (f" ({owner})" if owner and r["engine"] == "llama.cpp" else "")
    parts = [head]
    if r["engine"] != ref["engine"]:
        parts.append(short_engine(r))
    elif r.get("engine_build") and r.get("engine_build") != ref.get("engine_build"):
        parts.append(r["engine_build"])
    dr = r.get("drafter")
    if r["engine"] == "llama.cpp" and dr not in (None, "", "not recorded") and dr != ref["drafter"]:
        parts.append("no speculation" if dr == "none" else dr)
    if r.get("sampling") != ref["sampling"]:
        parts.append(SAMPLING_SHORT.get(r.get("sampling"), str(r.get("sampling"))))
    if (r.get("parallel") or 1) > 1:
        parts.append(f"{r['parallel']} requests at a time")
    if (r.get("seeds_in_file") or 2) >= 6:
        parts.append("six seeds")
    if r.get("source") == "outside":
        parts.append("outside submission")
    if r.get("start_token"):
        parts.append(r["start_token"])
    if r["id"].startswith("qwen4-35b-a3b-ngram-"):
        parts.append(NGRAM_TABLE[r["id"]] + " table (n-gram experiment)")
    suffix = ""
    if r["weights"] == "modified":
        suffix = " (third party, outside the rule)" if "outside the rule" in (r.get("config") or "") else " (third party)"
    return " \u00b7 ".join(parts) + suffix
