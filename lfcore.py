"""Shared helpers: Unicode script classes, language table, token classes, local config.

Everything here is pure Python (standard library only) so the detector and the tools run anywhere. The one data
file is han_forms.txt next to this file.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))

# ---- scripts ---------------------------------------------------------------------------------------------------------
# (name, [(lo, hi), ...]) - first match wins. Only letters matter; digits, punctuation and spaces are "neutral".
_RANGES = [
    ("latin", [(0x41, 0x5A), (0x61, 0x7A), (0xAA, 0xAA), (0xBA, 0xBA), (0xC0, 0xD6), (0xD8, 0xF6), (0xF8, 0x24F),
               (0x1E00, 0x1EFF), (0xFF21, 0xFF3A), (0xFF41, 0xFF5A)]),
    ("greek", [(0x370, 0x373), (0x376, 0x377), (0x37B, 0x37D), (0x37F, 0x37F), (0x386, 0x386), (0x388, 0x3FF),
               (0x1F00, 0x1FFF)]),
    ("cyrillic", [(0x400, 0x481), (0x48A, 0x52F), (0x1C80, 0x1C8F), (0x2DE0, 0x2DFF), (0xA640, 0xA69F)]),
    ("armenian", [(0x531, 0x556), (0x561, 0x587)]),
    ("hebrew", [(0x591, 0x5C7), (0x5D0, 0x5EA), (0x5EF, 0x5F2), (0xFB1D, 0xFB4F)]),
    ("arabic", [(0x610, 0x61A), (0x620, 0x65F), (0x66E, 0x6D3), (0x6D5, 0x6DC), (0x6DF, 0x6E8), (0x6EA, 0x6EF),
                (0x6FA, 0x6FF), (0x750, 0x77F), (0x8A0, 0x8FF), (0xFB50, 0xFDFF), (0xFE70, 0xFEFC)]),
    ("devanagari", [(0x900, 0x963), (0x966, 0x97F), (0xA8E0, 0xA8FF)]),
    ("bengali", [(0x980, 0x9FF)]),
    ("indic_other", [(0xA00, 0xDFF)]),          # Gurmukhi, Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam, Sinhala
    ("thai", [(0xE01, 0xE3A), (0xE40, 0xE4E)]),
    ("sea_other", [(0xE80, 0xEFF), (0x1000, 0x109F), (0x1780, 0x17FF)]),   # Lao, Myanmar, Khmer
    ("tibetan", [(0xF00, 0xFFF)]),
    ("georgian", [(0x10A0, 0x10FF), (0x1C90, 0x1CBF)]),
    ("hangul", [(0x1100, 0x11FF), (0x3130, 0x318F), (0xA960, 0xA97F), (0xAC00, 0xD7AF), (0xD7B0, 0xD7FF)]),
    ("kana", [(0x3041, 0x3096), (0x309D, 0x309F), (0x30A1, 0x30FA), (0x30FD, 0x30FF), (0x31F0, 0x31FF),
              (0xFF66, 0xFF9F)]),
    ("han", [(0x2E80, 0x2FDF), (0x3005, 0x3007), (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF),
             (0x20000, 0x2FA1F), (0x30000, 0x323AF)]),
    ("other", [(0x530, 0x58F), (0x700, 0x74F), (0x780, 0x7BF), (0x1200, 0x139F), (0x13A0, 0x13FF), (0x1400, 0x167F),
               (0x1800, 0x18AF), (0xA000, 0xA4CF)]),
]
SCRIPTS = [n for n, _ in _RANGES]
_TABLE = sorted((lo, hi, n) for n, rs in _RANGES for lo, hi in rs)
_LOS = [t[0] for t in _TABLE]
_CACHE = {}


def script_of(ch):
    """Script name of one character, or None for neutral characters (digits, punctuation, spaces, symbols, emoji)."""
    cp = ord(ch)
    if cp < 0x41:
        return None
    s = _CACHE.get(cp, 0)
    if s != 0:
        return s
    import bisect
    i = bisect.bisect_right(_LOS, cp) - 1
    s = None
    # ranges may nest (indic_other covers several blocks), so look back a few entries
    for j in range(i, max(-1, i - 4), -1):
        lo, hi, n = _TABLE[j]
        if lo <= cp <= hi:
            s = n
            break
    _CACHE[cp] = s
    return s


def scripts_in(text):
    """Counter-like dict: script -> number of letters."""
    out = {}
    for ch in text:
        s = script_of(ch)
        if s:
            out[s] = out.get(s, 0) + 1
    return out


# ---- languages -------------------------------------------------------------------------------------------------------
# native: scripts the language is written in. tolerated: scripts that are not leaks by themselves (Latin is handled by
# the Latin-word rules, not here). spaces: words are separated by spaces. han: how Han characters are judged:
#   "leak"     - any Han character is a leak (non-CJK languages, Korean)
#   "jis"      - a Han character outside JIS X 0208 (not encodable in cp932) is a leak (Japanese)
#   "big5"     - a Simplified-only character is a leak (Traditional Chinese)
#   "native"   - never a leak by this table (Simplified Chinese; the detector judges Traditional-only forms there
#                with the mode "gb" of han_is_leak)
LANGS = {
    "ru":      dict(name="Russian",             native={"cyrillic"},        spaces=True,  han="leak"),
    "uk":      dict(name="Ukrainian",           native={"cyrillic"},        spaces=True,  han="leak"),
    "de":      dict(name="German",              native={"latin"},           spaces=True,  han="leak"),
    "fr":      dict(name="French",              native={"latin"},           spaces=True,  han="leak"),
    "es":      dict(name="Spanish",             native={"latin"},           spaces=True,  han="leak"),
    "hu":      dict(name="Hungarian",           native={"latin"},           spaces=True,  han="leak"),
    "tr":      dict(name="Turkish",             native={"latin"},           spaces=True,  han="leak"),
    "en":      dict(name="English",             native={"latin"},           spaces=True,  han="leak"),
    "el":      dict(name="Greek",               native={"greek"},           spaces=True,  han="leak"),
    "ar":      dict(name="Arabic",              native={"arabic"},          spaces=True,  han="leak"),
    "he":      dict(name="Hebrew",              native={"hebrew"},          spaces=True,  han="leak"),
    "hi":      dict(name="Hindi",               native={"devanagari"},      spaces=True,  han="leak"),
    "th":      dict(name="Thai",                native={"thai"},            spaces=False, han="leak"),
    "ko":      dict(name="Korean",              native={"hangul"},          spaces=True,  han="leak"),
    "ja":      dict(name="Japanese",            native={"kana", "han"},     spaces=False, han="jis"),
    "zh":      dict(name="Simplified Chinese",  native={"han"},             spaces=False, han="native"),
    "zh-Hant": dict(name="Traditional Chinese", native={"han"},             spaces=False, han="big5"),
}

def _han_forms():
    """The two character sets of han_forms.txt: Simplified-only and Traditional-only forms."""
    out = {}
    with open(os.path.join(ROOT, "han_forms.txt"), encoding="utf8") as f:
        for line in f:
            if not line.startswith("#") and " " in line:
                name, chars = line.rstrip("\n").split(" ", 1)
                out[name] = frozenset(chars)
    return out["simplified"], out["traditional"]


# Which Han characters are Simplified-only or Traditional-only is read from a table in this repository, so the
# detector needs no package and gives the same counts on every machine. The table was derived from OpenCC (see the
# head of han_forms.txt); eval/check_han_forms.py compares it with an installed OpenCC.
SIMPLIFIED_ONLY, TRADITIONAL_ONLY = _han_forms()


def _enc(ch, codec):
    try:
        ch.encode(codec)
        return True
    except UnicodeEncodeError:
        return False


def _big5_level1(ch):
    try:
        b = ch.encode("cp950")
    except UnicodeEncodeError:
        return False
    return len(b) == 2 and 0xA440 <= (b[0] << 8 | b[1]) <= 0xC67E


def han_is_leak(ch, mode):
    """Is this Han character foreign for a language with the given han mode?
    "gb" (a Simplified Chinese answer, used by the detector when its rule is on): a Traditional-only form that
    GB 2312 does not hold."""
    if mode == "leak":
        return True
    if mode == "native":
        return False
    if mode == "gb":
        return ch in TRADITIONAL_ONLY and not _enc(ch, "gb2312")
    if mode == "big5":
        return ch in SIMPLIFIED_ONLY and not _big5_level1(ch)
    return ch in SIMPLIFIED_ONLY and not _enc(ch, "cp932")


# ---- token classes (for logit_bias files, LoRA masks and vocabulary statistics) --------------------------------------
def decode_piece(raw):
    """GGUF token bytes -> (text, complete). Incomplete UTF-8 pieces are returned with errors replaced."""
    try:
        return raw.decode("utf-8"), True
    except UnicodeDecodeError:
        return raw.decode("utf-8", errors="replace"), False


def utf8_lead_script(raw):
    """For a token that is a partial UTF-8 sequence: the scripts its lead byte can start (a coarse guess)."""
    for b in raw:
        if b >= 0xC0:
            lead = b
            break
    else:
        return set()
    if 0xC3 <= lead <= 0xC9:
        return {"latin"}
    if lead in (0xCD, 0xCE, 0xCF):
        return {"greek"}
    if 0xD0 <= lead <= 0xD4:
        return {"cyrillic"}
    if lead in (0xD5, 0xD6, 0xD7):
        return {"armenian", "hebrew"}
    if 0xD8 <= lead <= 0xDB:
        return {"arabic"}
    if lead == 0xE0:
        return {"devanagari", "bengali", "indic_other", "thai", "sea_other", "tibetan", "arabic"}
    if lead == 0xE1:
        return {"georgian", "hangul", "sea_other", "greek", "latin", "other"}
    if lead == 0xE3:
        return {"kana", "han", "hangul"}
    if 0xE4 <= lead <= 0xE9:
        return {"han"}
    if lead in (0xEA, 0xEB, 0xEC, 0xED):
        return {"hangul", "other"}
    if lead == 0xEF:
        return {"han", "kana", "arabic", "hebrew", "latin"}
    if lead >= 0xF0:
        return {"han"}  # astral: CJK extensions or emoji; treated as possibly Han
    return set()


def token_info(raw):
    """Describe one vocabulary piece.

    Returns dict(text, complete, scripts=set, lead_space, first=script of the first letter or None,
                 has_digit, ascii_lower_word, glue_latin).
    glue_latin: the piece starts with a Latin letter without a leading space, i.e. it continues the previous word.
    """
    text, complete = decode_piece(raw)
    scripts = set()
    first = None
    has_digit = False
    for ch in text:
        if ch.isdigit():
            has_digit = True
        s = script_of(ch)
        if s:
            scripts.add(s)
            if first is None:
                first = s
    if not complete:
        scripts |= utf8_lead_script(raw)
    stripped = text.lstrip(" \t\n")
    lead_space = len(stripped) != len(text)
    first_ch = stripped[:1]
    glue_latin = bool(first_ch) and not lead_space and script_of(first_ch) == "latin"
    body = stripped
    ascii_lower_word = len(body) >= 3 and body.isascii() and body.isalpha() and body.islower()
    return dict(text=text, complete=complete, scripts=scripts, lead_space=lead_space, first=first,
                has_digit=has_digit, ascii_lower_word=ascii_lower_word, glue_latin=glue_latin)


# ---- local config and GGUF vocabulary --------------------------------------------------------------------------------
def load_local(path=None):
    path = path or os.environ.get("LANGFIX_LOCAL") or os.path.join(ROOT, "local.json")
    if not os.path.exists(path):
        sys.exit(f"missing {path}: copy local.example.json to local.json and set your paths")
    with open(path, encoding="utf8") as f:
        return json.load(f)


def gguf_reader(cfg, model=None):
    if cfg.get("gguf_py"):
        sys.path.insert(0, cfg["gguf_py"])
    import gguf  # noqa: PLC0415
    return gguf.GGUFReader(model or cfg["model"])


def _gpt2_byte_decoder():
    """Inverse of the GPT-2 byte-level BPE table (printable stand-ins for the 256 byte values)."""
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(0xA1, 0xAC + 1)) + list(range(0xAE, 0xFF + 1))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return {chr(c): b for b, c in zip(bs, cs)}


def read_vocab(reader):
    """List of raw token bytes (the real UTF-8 bytes of each piece), and list of token types
    (1 normal, 3 control, 4 user defined, ...)."""
    f = reader.fields["tokenizer.ggml.tokens"]
    toks = [bytes(f.parts[i]) for i in f.data]
    t = reader.fields.get("tokenizer.ggml.token_type")
    types = [int(t.parts[i][0]) for i in t.data] if t is not None else [1] * len(toks)
    model = reader.fields.get("tokenizer.ggml.model")
    kind = bytes(model.parts[model.data[0]]).decode() if model is not None else ""
    if kind == "gpt2":   # byte-level BPE: every character of the stored string stands for one byte
        dec = _gpt2_byte_decoder()
        out = []
        for raw, ty in zip(toks, types):
            s = raw.decode("utf-8", errors="replace")
            if ty in (3, 4) or any(ch not in dec for ch in s):
                out.append(raw)
            else:
                out.append(bytes(dec[ch] for ch in s))
        toks = out
    return toks, types
