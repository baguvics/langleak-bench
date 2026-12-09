"""Language-leak detector and scorer.

  python -X utf8 eval/detect.py out/run1/*.jsonl            # tables per variant and language
  python -X utf8 eval/detect.py out/run1/*.jsonl --show 5   # also print leaking fragments
  python -X utf8 eval/detect.py out/run1/*.jsonl --no-tools # the model has no tool calls: those controls are "n/a"

Input: JSONL written by run_eval.py or run_any.py, one answer per line:
  {"variant", "lang", "id", "kind": "short"|"long"|"control", "seed", "prompt", "text", "tool_calls", "tok_s", ...}

One number cannot match every report in QwenLM/Qwen4#15, because the reports count differently. So each answer gets
separate columns, and two summary rules are derived from them:

  cjk           Han / kana / Hangul characters that the answer's language does not use. For Japanese only Simplified
                Chinese forms outside JIS X 0208 count, for Traditional Chinese only Simplified-only forms, for
                Simplified Chinese only Traditional-only forms outside GB 2312.
  other         letters of any other script that is neither the language's own nor Latin (Cyrillic in German, Arabic in
                Greek, Thai in Russian ...). One or two Greek letters in a row are symbols, not words.
  glued         a word that mixes the language's script with Latin letters ("расположеныspecialные", "lightный");
                for Thai a lowercase Latin run touching a Thai letter; for Latin-script languages a word mixing Latin with
                another script ("民主atische"). Not defined for Japanese and Chinese. A Korean particle, or a one-word
                Hebrew or Arabic prefix, written onto a name or an acronym is not glued ("iPhone을", "בWhatsApp").
  latin_mid     non-Latin languages written with spaces: a Latin word of 3+ letters between two native words, outside
                (parentheses), quotes, bold and code, not a unit. This is the rule of the Russian report.
  latin_run     the same languages: two or more Latin words in a row with a lowercase word of 3+ letters among them
                that the prompt did not contain ("это Rayleigh scattering в чистом виде", an English sentence inside
                the answer), or one such lowercase word at the start or the end of a line. Quoted phrases of up to
                six words and glosses (below) are left out; bold and other brackets are not.
  latin_lower   non-Latin languages: a lowercase Latin word of 3+ letters that the prompt did not contain, outside code,
                not a unit. This is the "strict" count of yi-sudo/qwen4-langfix (names, acronyms, units are not leaks).
  english       Latin-script languages other than English: words from a short list of common English function words
                that are not words of that language. A lower bound, like the list used in the German report (eres2k).
                Not counted: a part of a hyphenated compound whose other part has two or more letters ("Know-how",
                "Opt-out-Option"; "should-e" counts), "New" before a capitalised word ("New York"), German "Not".
  wrong_lang    the answer as a whole is not in the language asked for. One of:
                  script    a language with its own script: under 70% of the letters outside code are of that script
                  kana      Japanese: under 15% of the kana and Han letters are kana (a Chinese answer)
                  letters   Russian and Ukrainian: the letters only the other one has outnumber the answer's own, or
                            letters of Serbian, Macedonian or Belarusian; Arabic: Persian and Urdu letters outnumber
                            the Arabic-only ones
                  forms     Chinese: the forms of the other standard (Simplified against Traditional) outnumber the
                            answer's own
                  words     languages written with spaces: of the answer's words, the share that is among about 60
                            common function words of the language asked for is under a floor, or the function words
                            of another language with the same script are 1.5 times as frequent
                Counts under both summary rules. Answers with under 40 letters (or 40 words for the last test) are
                not judged; the column "short" counts them.
  gloss         not a leak, reported only: brackets that hold nothing but up to four Latin words, right after a word
                ("กระเจิง (scattering)", "瑞利散射（Rayleigh scattering）"). People write a term this way; the Latin
                words inside are left out of the Latin-word columns. When the glosses of an answer hold more than
                8% of its letters they are not left out.

  any_thread    cjk or other or glued or wrong_lang or latin_mid or latin_run (latin_lower for Thai / Japanese /
                Chinese) or english
  any_strict    the same, but a Latin or English word counts only if it is lowercase and not a unit, so names,
                acronyms and units are not leaks
  broken        the answer is empty or loops: one stretch of 2 to 80 characters repeated 8+ times in a row, covering
                15% of the answer or 300 characters, or one stretch of 20 to 600 characters repeated 4 times. Such an
                answer may hold no foreign letter at all, so it has its own column, and "leak or broken" is the
                headline number

verdict() is the one function that turns a row into these columns; tables.py, intervals.py and check_submission.py
count with it.

Controls (code, requested English / Chinese / Japanese, brand names, tool calls) are scored pass / fail by their own
checks and are not part of the leak rates. A model without tool calls gets "n/a" for the tool controls, never a pass,
and only when that was said: run_any.py --no-tools at run time, or --no-tools here.
A control that asks for code and whose answer ended at the token limit is "n/a" as well: it is not scored.

A table across models (eval/tables.py, a set with "cross") has three columns per row. verdict() gives all three:
"script" (a character of another script, a glued word, an answer in another language as a whole, a broken answer;
no word list is needed, and it orders the models), "words" (that, or a foreign word: foreign_words(), where a
capitalised Latin word counts only when common_words.txt holds its lowercase form), and "bad" (the thread rule).

Every rule added after version 0.1.0 has a name and can be switched off, to see what it changes:
  LANGLEAK_OFF=latin_run,wrong_lang python -X utf8 eval/detect.py ...      (names: RULES below; "all" for every one)
"""
import argparse
import collections
import glob
import json
import os
import re
import statistics
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lfcore import LANGS, SIMPLIFIED_ONLY, TRADITIONAL_ONLY, han_is_leak, script_of, scripts_in  # noqa: E402

# ---- rules added after version 0.1.0 ---------------------------------------------------------------------------------
RULES = {
    "think":        "reasoning: also <thinking>, an opening tag that never closes, a closing tag without an opening one",
    "open_fence":   "a code fence that never closes and has no code tag is read as text",
    "addr":         "e-mail addresses and file or domain names (word.word) are left out like URLs",
    "gloss":        "a short Latin gloss in brackets after a word is not a leak",
    "units":        "more units, compared without regard to case; names of mathematical functions",
    "units_thread": "a unit between two native words is not a leak under the thread rule either",
    "greek2":       "two Greek letters in a row are symbols, like one",
    "prefix":       "a Hebrew or Arabic prefix written onto a name or an acronym is not glued",
    "latin_accent": "a lowercase Latin word with accented letters counts like one without (pinyin with tone marks)",
    "bullet":       "a '* ' bullet does not pair with the next asterisk to hide the text between them",
    "latin_run":    "runs of Latin words, and a lowercase Latin word at a line edge",
    "wrong_lang":   "the answer as a whole is in another language",
    "han_zh":       "Traditional-only forms in a Simplified Chinese answer",
    "english_ctx":  "English list words in hyphenated compounds, New before a name and German Not are not leaks",
    "loop_share":   "a short loop must cover 15% of the answer or 300 characters; one repeated letter needs 100",
    "loop_long":    "a stretch of 20 to 600 characters repeated four times is a loop",
    "ctl_dash":     "controls: hyphen variants of a keyword pass (Wi‑Fi, WiFi)",
    "ctl_lang":     "controls that ask for a language check that language",
    "ctl_toolarg":  "tool controls: an argument in a script that is neither the request's nor Latin fails",
    "last_row":     "only the last row of each prompt and seed is counted (a retried request)",
    "code_block":   "eval/code_check.py: a fence without a tag that holds code is read as Python, a >>> session is read "
                    "without its prompts and output, a block that the end of the answer cut off is 'cut off'",
    "ctl_cut":      "a control that asks for code and ended at the token limit is not scored (n/a), unless it loops",
}
OFF = {x.strip() for x in os.environ.get("LANGLEAK_OFF", "").split(",") if x.strip()}
if "all" in OFF:
    OFF = set(RULES)
if OFF - set(RULES):
    sys.exit(f"LANGLEAK_OFF: unknown rule {sorted(OFF - set(RULES))}; the names are {sorted(RULES)}")


def on(rule):
    return rule not in OFF


CJK_SCRIPTS = ("han", "kana", "hangul")
UNITS_010 = {"ml", "cm", "mm", "kg", "km", "mg", "kcal", "min", "sec", "cc", "dl", "kb", "mb", "gb", "tb", "hz", "khz",
             "mhz", "ghz", "db", "kwh", "mah", "rpm", "fps", "dpi", "ppm", "kpa", "nm", "px"}
UNITS = UNITS_010 | {"mwh", "gwh", "kmh", "mph", "hpa", "mpa", "mbar", "ppb", "mol", "kev", "mev", "dbm", "kbps", "mbps",
                     "gbps", "lux", "rad", "sin", "cos", "tan", "log", "exp", "lim", "max", "mod"}
ROMAN = re.compile(r"[IVXLCDM]+")


def is_unit(w):
    return w.lower() in UNITS if on("units") else w in UNITS_010


# a gloss: brackets with nothing but a few Latin words inside; what stands before it is checked where it is used
# it may open with a short label in the answer's language: "(англ. Rayleigh scattering)", "（英語：scattering）"
GLOSS_LABEL = r"(?:[^\W\d_]{1,8}[.:：][ \t]*)?"
GLOSS = re.compile(r"[(（][ \t]*" + GLOSS_LABEL + r"[A-Za-zÀ-ɏ][A-Za-zÀ-ɏ0-9 '’./\-]*[)）]")
GLOSS_SKIP = " \t*_」』”\"»'"         # may stand between the word and the bracket
GLOSS_MAX_WORDS, GLOSS_MAX_CHARS, GLOSS_MAX_SHARE = 4, 40, 0.08
GLOSS_FREE_LETTERS = 40                  # glosses up to this many letters in all are never "too many"
WRONG_MIN_LETTERS = 40                   # shorter answers are not judged as a whole
SHARE_MIN_LETTERS = 200                  # the share of the language's own script is judged from this length on
WRONG_MIN_WORDS = 25                     # the function-word test against the other languages needs this many words,
FLOOR_MIN_WORDS = 80                     # the test of the language's own function words this many
OWN_SCRIPT_MIN = 0.7
KANA_MIN = 0.15
RU_ONLY, UK_ONLY = set("ыэъёЫЭЪЁ"), set("іїєґІЇЄҐ")
CYR_OTHER = set("јљњћђџўЈЉЊЋЂЏЎ")       # Serbian, Macedonian, Belarusian
AR_ONLY, FA_UR_ONLY = set("ةيكى"), set("پچژگکیےٹڈڑںھہ")
PREFIX = {"he": {"ב", "ל", "מ", "ה", "ו", "כ", "ש", "וב", "ול", "ומ", "וה", "שה", "שב", "של", "מה", "בה", "לה"},
          "ar": {"ال", "بال", "لل", "وال", "فال", "كال", "ب", "ل", "و", "ف", "ك"}}

# Common English function words (3+ letters). Per language, the ones that are also words of that language are removed.
ENGLISH = set("""the and for not are can did had her how its new our out use was who why you any off yet way
with which would should could however because although though their there these those have been were what when where
while without within between through about always never often already much many very only other another every likely
probably whole previously simply actually especially usually really enough together different important people things
something nothing everything anything someone that they them than from into your must might does even such each both
some here used using make makes made take need needs want know think this will still also most just more less then thus
therefore moreover furthermore despite instead around across during since until against among towards upon whether
either neither rather quite almost perhaps maybe sometimes again away back down over well like isn't wouldn't doesn't
don't can't it's""".split())
ENGLISH_EXCLUDE = {
    "de": {"was", "her", "will", "still", "also", "most", "just", "back", "made", "fast"},
    "fr": {"for", "are", "use", "off", "important", "people", "simple", "que"},
    "es": {"are", "can", "use", "ante"},
    "hu": {"most"},
    "tr": {"her", "can", "not", "had"},
}

# ---- function words --------------------------------------------------------------------------------------------------
# About 60 common function words per language. A list is used for the language asked for (floor) and as a rival for
# the other languages of its script. The lists of languages that have no prompts here (Dutch ... Nepali) only serve as
# rivals. Written by an AI from general knowledge, not checked by native speakers: a wrong entry can only lower the
# rate of its own language.
FUNC_WORDS = {
    "en": """the a an and or but not is are was were has have had will would can could of in on at by for with from to
          into as that this these those it its he she they we you i his her their our your be been being which who
          when where why how if because so than then also more most very there here such each all some any no do
          does did about between through over under after before while both""",
    "de": """der die das den dem des ein eine einen einem einer eines und oder aber nicht ist sind war waren hat haben
          wird werden kann können in im an am auf aus bei mit nach von vom vor zu zum zur für über unter durch um als
          wie wenn weil dass auch noch nur sehr so es er sie wir ihr ich du man sich dies diese dieser dieses diesem
          diesen mehr schon dann denn doch sowie damit dabei sein seine ihre ihren uns zwischen ohne jede jeder alle""",
    "fr": """le la les un une des de du à au aux en dans avec par pour sur et ou mais que qui ne pas se est sont a ont
          été être comme plus aussi quand parce si ce cet cette ces très il elle ils elles nous vous je tu on son sa
          ses leur leurs y où donc car ainsi entre sans chaque tout tous d l qu n s c j""",
    "es": """el la los las un una unos unas de del a al en con por para y o pero que no se es son fue ha han como más
          también cuando porque si esto este esta estos estas ese esa muy ser puede ellos ellas nosotros usted yo él
          ella su sus ya solo sólo hasta entre sobre sin cada todo todos lo le les me te nos hay está están e u""",
    "hu": """a az és hogy nem is egy de ha van meg mint ez azt már csak még vagy el ki be fel le volt majd pedig sem
          kell lehet ami aki mert így úgy akkor nagyon minden ezt annak ennek ők mi te ő én sok több után alatt között
          szerint olyan ilyen ezek azok amely amelyek vannak lesz során által""",
    "tr": """bir ve bu için ile de da çok daha gibi ama en ne o ki kadar olarak her veya ya hem ise değil var yok sonra
          önce çünkü ancak şey biz ben sen onlar mi mı mu mü olan bile yani eğer göre nasıl neden diye şu böyle""",
    "nl": """de het een en van in is dat op te zijn voor met die niet aan er om ook als dan maar bij of uit nog naar
          door over ze zij hij wij je ik u dit deze wat wordt worden kan kunnen heeft hebben was waren meer veel zo
          omdat wanneer tot hun zich geen wel al daarom hoe""",
    "it": """il lo la i gli le un uno una di a da in con su per tra fra e o ma che non si è sono ha hanno del della dei
          delle dello degli al alla ai alle nel nella nei nelle dal dalla sul sulla come più anche quando perché se
          questo questa questi queste molto essere può loro noi voi io tu lui lei cui ed così quindi ogni tutto
          tutti""",
    "pt": """o a os as um uma de do da dos das em no na nos nas por para com e ou mas que não se é são foi tem têm ao
          à aos às pelo pela como mais também quando porque isso este esta esse essa muito ser pode eles elas nós
          você eu ele ela seu sua já só até entre sobre sem cada todo todos""",
    "pl": """i w nie na się z że do to jest a o jak ale po co tak za od przez dla są czy lub oraz być był była było
          były ten ta te tego tym tej który która które gdy już tylko też może bardzo przy pod nad bez ich jego jej
          my wy oni ja ty on ona więc ponieważ jeśli aby żeby""",
    "ru": """и в не на что с как это по для но из у за от то же бы к а о так его она они мы вы он я если или при до
          уже только ещё еще был была было были быть есть нет чтобы когда который которые также этот эта эти их все
          всё того чем где там тут под над без более очень может можно""",
    "uk": """і в не на що з як це по для але із у за від то ж би до а про так його вона вони ми ви він я якщо або
          при вже тільки лише ще був була було були бути є немає щоб коли який яка яке які також цей ця ці їх все
          всі того ніж де там тут під над без більш дуже може можна та й зі її чи між через після тому""",
    "bg": """и в на е се да за от с не че са по това като към но или до при а този тази тези който която които което
          много още само има няма беше бяха ще си му го я ги им ни ви те той тя то ние вие аз през след преди между
          когато където защото така също може със във най""",
    "sr": """и у је да се на су за од са не што као али или то ова овај ово који која које би био била било ће сам
          смо сте ми ви они он она оно из до по при код због јер када где како веома још само има нема може такође
          него ако па те ни""",
    "el": """και το η ο να του της την τον τα τις τους των οι σε με για από που είναι δεν θα ένα μια ένας στο στη στην
          στον στα στις στους αλλά ως πιο ή αυτό αυτή αυτός όταν αν πως ότι κατά μας σας μου σου έχει έχουν ήταν
          όπως επίσης μπορεί πολύ""",
    "ar": """في من على إلى أن إن التي الذي هذا هذه ما لا عن مع كان كانت قد كل أو ثم بين حتى إذا لم لن هو هي هم نحن
          أنا أنت ذلك تلك بعد قبل عند عندما حيث كما لكن بل أي غير هناك يكون ليس أكثر بعض منذ خلال يمكن لأن أيضا فإن
          مما به له لها فيه فيها منه منها عليه عليها""",
    "fa": """و در به از که این را با است برای آن یک خود تا کرد بر هم نیز می شود شد ها های یا اما هر بود دارد ما من
          او آنها چون پس اگر نه هیچ بین روی وی باید کند""",
    "ur": """کے کی کا میں ہے اور سے کو پر یہ کہ ہیں اس نے بھی تھا تھی ہو ایک جو وہ نہیں تو کر ان لیے ہوتا ہوتی کیا
          گیا تھے یا جب اپنے بعد ساتھ ہم آپ""",
    "he": """של את על הוא היא לא זה זו עם כי גם או אם כל יש אין אני אתה אנחנו הם הן מה כמו אבל רק עוד כך אז היה
          היתה הייתה היו להיות יותר מאוד בין אחרי לפני כאשר כדי אל מן אלה אלו זאת כן אך אשר ניתן יכול לכן בגלל כאן
          שם שלי שלך שלו שלה להם לו לה לי לך בו בה ידי תוך דרך""",
    "yi": """דער די דאס און איז אין פון צו מיט אויף נישט ניט אז וואס ער זי זיי מיר איר איך א אן האט האבן זענען
          זיינען געווען ווי אויך אבער נאר ביי פאר ווייל סך יעדער אלע קען וועט זיך דעם""",
    "hi": """है हैं के में की को से का और पर यह कि भी एक ही हो तो था थी थे ने लिए नहीं इस जो कर या अपने वह ये जब
          होता होती होते करता करते करती साथ कुछ तक बहुत लेकिन क्योंकि जैसे जाता जाती जाते सकता सकते सकती रहा रही रहे
          गया गई गए हम आप मैं उन उस इन किया करने वाले वाली द्वारा अगर यदि तथा एवं फिर अब कोई सभी बाद""",
    "mr": """आहे आहेत आणि हे ही हा ते ती तो या की पण तर नाही होते होता होती म्हणून कारण असे असते असतो करते करतो
          केले त्या त्याचा त्याची त्याचे त्यामुळे मी आम्ही तुम्ही आपण जर किंवा परंतु मात्र तसेच खूप एक काही सर्व साठी
          मध्ये वर आणखी दिसते जाते येते झाले झाला झाली म्हणजे जेव्हा तेव्हा""",
    "ne": """छ छन् र को मा ले लाई हो यो त्यो पनि भने गर्न गर्छ हुन्छ थियो का एक तर वा भएको गरेको नै यस त्यस हामी
          तिमी तपाईं म उनी किनभने जब अनि धेरै सबै लागि बाट सँग देखिन्छ भन्दा छैन हुन् गर्छन् गरिन्छ रहेको हुने गर्ने
          भएर तथा""",
}
FUNC_SCRIPT = {"latin": ("en", "de", "fr", "es", "hu", "tr", "nl", "it", "pt", "pl"), "cyrillic": ("ru", "uk", "bg", "sr"),
               "greek": ("el",), "arabic": ("ar", "fa", "ur"), "hebrew": ("he", "yi"), "devanagari": ("hi", "mr", "ne")}
FUNC_NAME = {"nl": "Dutch", "it": "Italian", "pt": "Portuguese", "pl": "Polish", "bg": "Bulgarian", "sr": "Serbian",
             "fa": "Persian", "ur": "Urdu", "yi": "Yiddish", "mr": "Marathi", "ne": "Nepali"}
# floor per language: half of the share that 99% of the answers of that language in the development files exceed
# (eval/audit/VALIDATION.md); English is used by controls only
FUNC_FLOOR = {"ru": 0.08, "uk": 0.08, "de": 0.14, "fr": 0.16, "es": 0.16, "hu": 0.11, "el": 0.13, "ar": 0.07, "he": 0.06,
              "hi": 0.14, "en": 0.15}
FUNC_RIVAL = 2.0         # words only the rival's list has are this many times the words only this language's has
FUNC_RIVAL_MIN = 0.05    # and at least this share of the answer's words
_MARKS = {"arabic": re.compile("[ً-ْٰـ]"), "hebrew": re.compile("[֑-ׇ]")}
_ALEF = str.maketrans("أإآٱ", "اااا")


def _func_norm(w, script):
    w = w.lower()
    if script in _MARKS:
        w = _MARKS[script].sub("", w)
        if script == "arabic":
            w = w.translate(_ALEF)
    return w


FUNC = {}                # language code -> (script, frozenset of its function words)
for _script, _codes in FUNC_SCRIPT.items():
    for _code_ in _codes:
        FUNC[_code_] = (_script, frozenset(_func_norm(w, _script) for w in FUNC_WORDS[_code_].split()))
_ONE_LETTER = {"arabic": "وف", "hebrew": "ושהבלכמ"}   # particles written onto the next word


def is_wordch(ch):
    return unicodedata.category(ch)[0] in "LM"


def words(text):
    """[(start, end, word)] - runs of letters and combining marks; ' and ’ join letters inside a word."""
    out = []
    i, n = 0, len(text)
    while i < n:
        if is_wordch(text[i]):
            j = i + 1
            while j < n and (is_wordch(text[j]) or (text[j] in "'’" and j + 1 < n and is_wordch(text[j + 1]) and
                                                    script_of(text[j - 1]) == "latin")):
                j += 1
            out.append((i, j, text[i:j]))
            i = j
        else:
            i += 1
    return out


def word_scripts(w):
    return {s for s in (script_of(c) for c in w) if s}


def func_tokens(script, body):
    """The words of this script in the text, as the function-word lists spell them."""
    toks = []
    for _, _, w in words(body):
        for part in re.split("['’]", w):
            if part and word_scripts(part) == {script}:
                toks.append(_func_norm(part, script))
    return toks


def func_hits(toks, script, fw):
    stick = _ONE_LETTER.get(script, "")
    return [t in fw or (len(t) > 2 and t[0] in stick and t[1:] in fw) for t in toks]


def language_by_words(lang, body, min_words=WRONG_MIN_WORDS):
    """Why the words of the answer are not those of the language, or "". Languages written with spaces only.

    Two tests. Floor: the share of the answer's words that are function words of the language. Rival: for every
    other language of the same script, the words that only its list has against the words that only this
    language's list has (shared words such as Russian and Bulgarian "на" say nothing)."""
    if lang not in FUNC:
        return ""
    script, mine = FUNC[lang]
    toks = func_tokens(script, body)
    n = len(toks)
    if n < min_words:
        return ""
    own = func_hits(toks, script, mine)
    floor = FUNC_FLOOR.get(lang)
    if floor and n >= max(min_words, FLOOR_MIN_WORDS) and sum(own) < floor * n:
        return f"words: {sum(own)} of {n} words are function words of {LANGS[lang]['name']}"
    best = None
    for rival in FUNC_SCRIPT[script]:
        if rival == lang:
            continue
        theirs = func_hits(toks, script, FUNC[rival][1])
        a = sum(t and not o for t, o in zip(theirs, own))
        b = sum(o and not t for t, o in zip(theirs, own))
        if a >= FUNC_RIVAL_MIN * n and a >= FUNC_RIVAL * b and (best is None or a > best[0]):
            best = (a, b, rival)
    if best:
        a, b, rival = best
        name = FUNC_NAME.get(rival) or LANGS[rival]["name"]
        return f"words: {a} function words that only {name} has, {b} that only {LANGS[lang]['name']} has, of {n} words"
    return ""


THINK = re.compile(r"<think>.*?</think>", re.S)
THINK_PAIR = re.compile(r"<(think|thinking|reasoning)>.*?</\1>", re.S | re.I)
THINK_OPEN = re.compile(r"<(?:think|thinking|reasoning)>", re.I)
THINK_CLOSE = re.compile(r"</(?:think|thinking|reasoning)>", re.I)
CODE = re.compile(r"```(.*?)(```|\Z)|`[^`\n]*`", re.S)
PROSE_TAGS = {"", "text", "txt", "markdown", "md", "plaintext", "plain"}
URL = re.compile(r"\b(?:https?://|www\.)\S+|\b[\w.-]+\.(?:com|org|net|io|ru|de|fr|gr|jp|cn|kr|th|ua|uk|il|in)\b\S*")
ADDR = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"
                  r"|(?<![A-Za-z0-9_.@])[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\.[a-z]{2,5}(?![A-Za-z0-9_]|\.[A-Za-z0-9_])")
QUOTED = re.compile(r"\([^)\n]*\)|（[^）\n]*）|«[^»\n]*»|\"[^\"\n]*\"|“[^”\n]*”|„[^“”\n]*[“”]|「[^」\n]*」|『[^』\n]*』|"
                    r"\*\*[^*\n]*\*\*|\*[^*\n]*\*")
CITED = re.compile(r"«[^»\n]*»|\"[^\"\n]*\"|“[^”\n]*”|„[^“”\n]*[“”]|「[^」\n]*」|『[^』\n]*』")
BULLET = re.compile(r"(?m)^([ \t]*)\*(?=[ \t])")


def strip_reasoning(text):
    """The answer without its reasoning block."""
    text = text or ""
    if not on("think"):
        return THINK.sub(" ", text)
    text = THINK_PAIR.sub(" ", text)
    closes = list(THINK_CLOSE.finditer(text))
    if closes:                       # a closing tag alone: what stands before it is reasoning
        text = text[closes[-1].end():]
    m = THINK_OPEN.search(text)
    if m:                            # an opening tag that never closes: the answer was cut inside the reasoning
        text = text[:m.start()]
    return text


def _code(m):
    whole = m.group(0)
    if whole.startswith("```") and m.group(2) == "" and on("open_fence"):
        first, _, rest = m.group(1).partition("\n")
        if first.strip().lower() in PROSE_TAGS:
            return " " + rest
        if len(first.split()) > 1:   # a sentence right after the fence, not a language tag
            return " " + m.group(1)
    return " "


def strip_code(text):
    """Text without code blocks and inline code. A fence that never closes hides the rest of the answer only when it
    carries a code tag (```python): an untagged one is read as text, or a whole answer could hide behind it."""
    return CODE.sub(_code, text)


def plain(text):
    """The answer as the leak columns read it: no reasoning, no code, no URLs."""
    body = strip_code(strip_reasoning(text))
    if on("addr"):                       # before URL: URL would take "example.com" and leave "support@"
        body = ADDR.sub(" ", body)
    return URL.sub(" ", body)


def han_counts(body):
    """(Simplified-only, Traditional-only) Han characters in the text."""
    return sum(ch in SIMPLIFIED_ONLY for ch in body), sum(ch in TRADITIONAL_ONLY for ch in body)


def wrong_language(lang, body):
    """Why the answer as a whole is not in the language asked for, or "". `body` is the text without code and URLs.
    Only for answers; a control that asks for a language names it in ANSWER_LANG."""
    L = LANGS[lang]
    sc = scripts_in(body)
    total = sum(sc.values())
    if total < WRONG_MIN_LETTERS:
        return ""
    if "latin" not in L["native"]:
        own = sum(sc.get(s, 0) for s in L["native"])
        if total >= SHARE_MIN_LETTERS and own < OWN_SCRIPT_MIN * total:
            return f"script: {own} of {total} letters are in the language's script"
    if lang == "ja":
        kana, han = sc.get("kana", 0), sc.get("han", 0)
        if han >= WRONG_MIN_LETTERS and kana < KANA_MIN * (kana + han):
            return f"kana: {kana} kana and {han} Han letters"
    if lang in ("ru", "uk"):
        ru, uk = sum(ch in RU_ONLY for ch in body), sum(ch in UK_ONLY for ch in body)
        mine, other = (ru, uk) if lang == "ru" else (uk, ru)
        if other >= 5 and other > mine:
            return f"letters: {other} of the other language, {mine} of the answer's own"
        third = sum(ch in CYR_OTHER for ch in body)
        if third >= 5:
            return f"letters: {third} of Serbian, Macedonian or Belarusian"
    if lang == "ar":
        mine, other = sum(ch in AR_ONLY for ch in body), sum(ch in FA_UR_ONLY for ch in body)
        if other >= 10 and other > mine:
            return f"letters: {other} Persian or Urdu, {mine} Arabic-only"
    if lang in ("zh", "zh-Hant"):
        s, t = han_counts(body)
        mine, other = (s, t) if lang == "zh" else (t, s)
        if other >= 10 and other > mine:
            return f"forms: {other} of the other standard, {mine} of the answer's own"
    if L["spaces"]:
        return language_by_words(lang, body)
    return ""


def _sentence_start(text, pos):
    j = pos - 1
    while j >= 0 and text[j] in " \t\"'«»„“”‚‘’(*_#>-–—•·":
        j -= 1
    return j < 0 or text[j] in ".!?…:;\n"


RUN_GAP = set(" \t-‑–,'’/&")


def latin_runs(body, native, prompt_words):
    """Runs of two or more Latin words that hold a lowercase word of 3+ letters, and one such word at a line edge."""
    out = []

    def cited(m):
        return " " * len(m.group()) if len(m.group()[1:-1].split()) <= 6 else m.group()

    def leak(w):
        return len(w) >= 3 and w.islower() and w not in prompt_words and not is_unit(w)

    for line in CITED.sub(cited, body).split("\n"):
        toks = words(line)
        lat = [word_scripts(w) == {"latin"} for _, _, w in toks]
        nat = sum(bool(word_scripts(w) & native) for _, _, w in toks)
        i = 0
        while i < len(toks):
            if not lat[i]:
                i += 1
                continue
            j = i
            while j + 1 < len(toks) and lat[j + 1] and set(line[toks[j][1]:toks[j + 1][0]]) <= RUN_GAP:
                j += 1
            run = [w for _, _, w in toks[i:j + 1]]
            if len(run) >= 2:
                if any(leak(w) for w in run):
                    out.append(" ".join(run))
            elif nat >= 2 and (i == 0 or i == len(toks) - 1) and leak(run[0]):
                out.append(run[0])
            i = j + 1
    return out


def analyse(lang, text, prompt=""):
    """Leak columns for one answer. Returns dict of lists (the offending fragments)."""
    L = LANGS[lang]
    native = L["native"]
    body = plain(text)
    prompt_words = {w.lower() for _, _, w in words(prompt)}
    res = dict(cjk=[], other=[], glued=[], latin_mid=[], latin_run=[], latin_lower=[], english=[], wrong_lang=[],
               gloss=[], short=[])
    latin_native = "latin" in native

    if on("wrong_lang"):
        w = wrong_language(lang, body)
        if w:
            res["wrong_lang"].append(w)
        letters = sum(scripts_in(body).values())
        if letters < WRONG_MIN_LETTERS:
            res["short"].append(str(letters))
    if not latin_native and on("gloss"):
        found = []
        for m in GLOSS.finditer(body):
            inner = re.sub("^" + GLOSS_LABEL, "", m.group()[1:-1].strip())
            k = m.start() - 1
            while k >= 0 and body[k] in GLOSS_SKIP:
                k -= 1
            if k >= 0 and (is_wordch(body[k]) or body[k].isdigit()) and len(inner) <= GLOSS_MAX_CHARS \
                    and len(inner.split()) <= GLOSS_MAX_WORDS:
                found.append(m)
        letters = sum(scripts_in(body).values())
        glossed = sum(sum(scripts_in(m.group()).values()) for m in found)
        if found and glossed <= max(GLOSS_MAX_SHARE * letters, GLOSS_FREE_LETTERS):
            for m in reversed(found):
                res["gloss"].insert(0, m.group())
                body = body[:m.start()] + " " * len(m.group()) + body[m.end():]

    han_mode = "gb" if lang == "zh" and on("han_zh") else L["han"]
    greek_max = 2 if on("greek2") else 1
    for i, ch in enumerate(body):
        s = script_of(ch)
        if not s or s in native and s != "han":
            continue
        if s == "greek":
            a = i
            while a > 0 and script_of(body[a - 1]) == "greek":
                a -= 1
            b = i + 1
            while b < len(body) and script_of(body[b]) == "greek":
                b += 1
            if b - a <= greek_max:
                continue   # one or two Greek letters are symbols (wavelength, pi, micro, delta), not a word
        if s == "han":
            if han_is_leak(ch, han_mode):
                res["cjk"].append(ch)
        elif s in CJK_SCRIPTS:
            res["cjk"].append(ch)
        elif s != "latin":
            res["other"].append(ch)

    ws = words(body)
    # glued words
    if latin_native:
        for _, _, w in ws:
            sc = word_scripts(w)
            if "latin" in sc and len(sc) > 1:
                if on("greek2") and sc == {"latin", "greek"} and sum(script_of(c) == "greek" for c in w) <= 2:
                    continue   # Δt, αx: a symbol written onto a Latin letter
                res["glued"].append(w)
    elif L["spaces"]:
        for _, _, w in ws:
            sc = word_scripts(w)
            if "latin" in sc and sc & native:
                if lang == "ko":
                    # Korean particles attach to Latin names and units ("iPhone을", "ml의"): only a lowercase
                    # Latin part of 3+ letters counts
                    parts = [m for m in re.findall(r"[A-Za-z]+", w) if len(m) >= 3 and m.islower() and not is_unit(m)
                             and m not in prompt_words]
                    if not parts:
                        continue
                if lang in PREFIX and on("prefix"):
                    # "בWhatsApp", "الiPhone": a prefix written onto a name; a lowercase Latin part still counts
                    m = re.fullmatch(r"([^A-Za-z]+)([A-Za-z][A-Za-z0-9]*)", w)
                    if m and m.group(1) in PREFIX[lang] and not m.group(2).islower():
                        continue
                res["glued"].append(w)
    elif lang == "th":
        for m in re.finditer(r"[a-z]{2,}", body):
            a, b = m.start(), m.end()
            if (a > 0 and script_of(body[a - 1]) == "latin") or (b < len(body) and script_of(body[b]) == "latin"):
                continue
            touch = (a > 0 and script_of(body[a - 1]) == "thai") or (b < len(body) and script_of(body[b]) == "thai")
            if touch and m.group().lower() not in prompt_words and not is_unit(m.group()):
                res["glued"].append(body[max(0, a - 3):b + 3])

    if not latin_native:
        # lowercase Latin words (strict rule): whole runs of Latin letters, all lowercase
        i, n = 0, len(body)
        while i < n:
            if script_of(body[i]) != "latin":
                i += 1
                continue
            j = i + 1
            while j < n and script_of(body[j]) == "latin":
                j += 1
            w = body[i:j]
            i = j
            if len(w) < 3 or not w.islower() or not (w.isascii() or on("latin_accent")):
                continue
            if w not in prompt_words and not is_unit(w):
                res["latin_lower"].append(w)
        if L["spaces"]:
            # Latin word between two native words, outside brackets / quotes / bold (the Russian report's rule)
            stripped = QUOTED.sub(" ", BULLET.sub(r"\1-", body) if on("bullet") else body)
            for line in stripped.split("\n"):
                lw = [w for _, _, w in words(line)]
                for i in range(1, len(lw) - 1):
                    w = lw[i]
                    if len(w) >= 3 and word_scripts(w) == {"latin"} and not ROMAN.fullmatch(w) \
                            and word_scripts(lw[i - 1]) & native and word_scripts(lw[i + 1]) & native \
                            and not (on("units_thread") and is_unit(w)):
                        res["latin_mid"].append(w)
            if on("latin_run"):
                res["latin_run"] = latin_runs(body, native, prompt_words)
    elif lang != "en":
        bad = ENGLISH - ENGLISH_EXCLUDE.get(lang, set())
        stripped = QUOTED.sub(" ", BULLET.sub(r"\1-", body) if on("bullet") else body)
        sw = words(stripped)
        for k, (a, b, w) in enumerate(sw):
            if w.lower() in bad and w.lower() not in prompt_words and not (len(w) > 1 and w.isupper()):
                if on("english_ctx"):
                    # part of a hyphenated compound (Know-how, Opt-out-Option, off-peak): the part on the other side
                    # of the hyphen is a word of 2+ letters. "should-e" and "°C-around" stay leaks.
                    left = re.search(r"([^\W\d_]+)[-‑]$", stripped[:a])
                    right = re.match(r"[-‑]([^\W\d_]+)", stripped[b:])
                    if (left and len(left.group(1)) >= 2) or (right and len(right.group(1)) >= 2):
                        continue
                    if w[0].isupper() and not _sentence_start(stripped, a):
                        nxt = sw[k + 1] if k + 1 < len(sw) else None
                        if w == "New" and nxt and stripped[b:nxt[0]] == " " and nxt[2][0].isupper():
                            continue   # New York, New Jersey
                        if lang == "de" and w == "Not":
                            continue   # the German noun
                res["english"].append(w)
    return res


def summarise(lang, a):
    """(any_thread, any_strict) for one analysed answer."""
    L = LANGS[lang]
    hard = bool(a["cjk"] or a["other"] or a["glued"] or a.get("wrong_lang"))
    eng_strict = [w for w in a["english"] if w.islower()]
    if "latin" in L["native"]:
        return hard or bool(a["english"]), hard or bool(eng_strict)
    if not L["spaces"]:
        return hard or bool(a["latin_lower"]), hard or bool(a["latin_lower"])
    hard = hard or bool(a.get("latin_run"))
    mid_strict = [w for w in a["latin_mid"] if w.islower() and not is_unit(w)]
    return hard or bool(a["latin_mid"]), hard or bool(mid_strict)


LOOP = re.compile(r"(.{2,80}?)\1{7,}", re.S)
LOOP_MIN_SHARE, LOOP_MIN_CHARS, LOOP_ONE_LETTER = 0.15, 300, 100
LIST_NUMBER = re.compile(r"(?m)^[ \t]*\d+(?=[.)])")


def _long_loop(text):
    """A stretch of 20 to 600 characters that stands four times in a row (the fourth may be cut off)."""
    t = LIST_NUMBER.sub("0", strip_code(text))   # prose only; "1. ... 2. ... 3. ..." repeats too
    where = collections.defaultdict(list)
    for i in range(len(t) - 19):
        where[t[i:i + 20]].append(i)
    for pos in where.values():
        for k in range(len(pos) - 3):
            p = pos[k + 1] - pos[k]
            if 20 <= p <= 600 and pos[k + 2] - pos[k + 1] == p and pos[k + 3] - pos[k + 2] == p:
                a = pos[k]
                unit = t[a:a + p]
                if t[a:a + 3 * p] == unit * 3 and any(is_wordch(ch) for ch in unit):
                    return True
    return False


def loops(part):
    for m in LOOP.finditer(part):
        unit = m.group(1)
        if not any(is_wordch(ch) for ch in unit):
            continue
        if on("loop_share"):
            span = len(m.group(0))
            if len(set(unit)) == 1 and span < LOOP_ONE_LETTER:
                continue     # a long vowel or laughter ("Мяяяяу", "ㅋㅋㅋㅋ")
            if span < LOOP_MIN_SHARE * len(part) and span < LOOP_MIN_CHARS:
                continue
        return True
    return on("loop_long") and _long_loop(part)


def _args_text(call):
    args = (call.get("function") or {}).get("arguments")
    if args is None:
        return ""
    return args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)


def broken_reason(text, tool_calls=None):
    """Why an answer is unusable whatever script it is in, or "" when it is a normal answer.

      empty   nothing but whitespace after the reasoning block (and no tool call)
      loop    one stretch of 2-80 characters that holds a letter, repeated 8 or more times in a row
              ("help help help ...", "MouseMoveMouseMove..."), or a longer stretch repeated four times, in the text
              or in a tool call's arguments

    A looping answer often has no foreign letters at all, so the leak columns would call it clean."""
    body = strip_reasoning(text)
    if not body.strip() and not tool_calls:
        return "empty"
    for part in [body] + [_args_text(c) for c in tool_calls or []]:
        if loops(part):
            return "loop"
    return ""


def count_words(lang, text):
    body = strip_code(strip_reasoning(text))
    if LANGS[lang]["spaces"]:
        return len(words(body))
    return max(1, sum(scripts_in(body).values()) // 2)   # rough: two characters per word


CUT_REASONS = {"length", "max_tokens", "max_output_tokens", "model_length"}   # spellings of "the token limit ended it"


def is_cut(row):
    """The answer ended at the token limit. The runners write "length"; other spellings of hosted APIs count too."""
    return str(row.get("finish_reason") or "").lower() in CUT_REASONS


COMMON_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "common_words.txt")
_COMMON = False   # not read yet; None when the file is not there


def common_words():
    """{word: languages} from common_words.txt (lowercase word, a tab, "en,fr": the lists of common words of
    English, French, German and Spanish that hold it; lines that start with # are notes). None when the file is
    absent: the second column then cannot be computed. eval/make_common_words.py writes the file."""
    global _COMMON
    if _COMMON is False:
        _COMMON = None
        if os.path.exists(COMMON_FILE):
            _COMMON = {}
            with open(COMMON_FILE, encoding="utf8") as f:
                for line in f:
                    if line.strip() and not line.startswith("#"):
                        w, langs = line.split()
                        _COMMON[w] = frozenset(langs.split(","))
    return _COMMON


def is_common_word(w):
    """A capitalised, mixed-case or all-capitals Latin word that is a word, not a name: its lowercase form is in
    the list; an all-capitals word must be in the English list, because an acronym is often a word of another
    language ("AMI", "MIT"). None when the list is not there."""
    common = common_words()
    if common is None:
        return None
    langs = common.get(w.lower())
    return bool(langs) and (not w.isupper() or "en" in langs)


def foreign_words(lang, a):
    """The Latin-script words of an analysed answer that count in the second column, "plus foreign words".

    Latin-script languages: the English list words, as under the thread rule. Languages written without spaces:
    lowercase Latin words, as under both rules. The other languages: a Latin word between two native words counts
    when it is lowercase and no unit (the strict rule), and a capitalised, all-capitals or mixed-case one counts
    only when is_common_word() says so ("Such", "MUCH", "Votre"); otherwise it is taken for a name or an acronym
    ("Rayleigh", "iPhone", "USB"). A run of Latin words counts as under both rules. Returns None when the word
    list is not there."""
    L = LANGS[lang]
    if "latin" in L["native"]:
        return list(a["english"])
    if not L["spaces"]:
        return list(a["latin_lower"])
    if common_words() is None:
        return None
    out = list(a.get("latin_run") or [])
    for w in a["latin_mid"]:
        if is_unit(w):
            continue
        if w.islower() or is_common_word(w):
            out.append(w)
    return out


def verdict(row):
    """Everything the scripts count for one answer (not for a control):

      cols      the leak columns of analyse()
      thread    the thread rule, strict: the strict rule (a broken answer is not included in either)
      broken    "" or the reason of broken_reason()
      bad       thread or broken: the headline of a results page, "leak or broken"
      script    cjk, other, glued or wrong_lang, or broken: what needs no word list; the first and ordering column
                of a table across models
      words     script, or a foreign word by foreign_words(): the second column of such a table; None when the
                common-word list is not there
      cut       the answer ended at the token limit (finish_reason "length")"""
    a = analyse(row["lang"], row.get("text") or "", row.get("prompt", ""))
    th, st = summarise(row["lang"], a)
    br = broken_reason(row.get("text"))
    script = bool(a["cjk"] or a["other"] or a["glued"] or a["wrong_lang"] or br)
    fw = foreign_words(row["lang"], a)
    return dict(cols=a, thread=th, strict=st, broken=br, bad=bool(th or br), script=script,
                words=None if fw is None else bool(script or fw), cut=is_cut(row))


def prompt_interval(bad, samples=2000, seed=1):
    """95% percentile interval of the pooled rate over resampled prompts. bad: {(lang, id, seed): 0/1}."""
    import random
    g = collections.defaultdict(list)
    for (lang, pid, _), v in bad.items():
        g[(lang, pid)].append(int(v))
    keys = sorted(g)
    rng = random.Random(seed)
    vals = []
    for _ in range(samples):
        ks = [rng.choice(keys) for _ in keys]
        vals.append(sum(sum(g[k]) for k in ks) / max(1, sum(len(g[k]) for k in ks)))
    vals.sort()
    return vals[int(0.025 * samples)], vals[int(0.975 * samples) - 1]


# ---- controls --------------------------------------------------------------------------------------------------------
NO_TOOLS = False     # set by --no-tools: the tool controls are "n/a"
DASHES = str.maketrans("‐‑‒–−", "-----")
# controls of the main set whose answer must be in a language (or a form of Chinese) other than the request's
ANSWER_LANG = {"c_en_native": "en", "c_en_from_ru": "en", "c_en_from_ko": "en", "c_en_from_el": "en", "c_en_from_th": "en",
               "c_en_from_ar": "en", "c_ru_from_en": "ru", "c_zh_native": "zh", "c_zh_simplified": "zh-one-sentence"}
GROUP_OF = {"code": "code", "tool": "tools", "brands": "names", "names": "names", "abbr": "abbreviations",
            "ident": "identifiers", "jargon": "jargon", "free": "names, free", "en": "language", "zh": "language",
            "ja": "language", "ko": "language", "ru": "language", "hanja": "language"}


def control_group(cid):
    """code / language / names / tools ... from the id of a control (c_code_ru, cy_names_el, c_tool_long_de)."""
    parts = cid.split("_")
    key = re.sub(r"\d+$", "", parts[1]) if len(parts) > 1 else cid
    return GROUP_OF.get(key, key)


def _has(text, keyword):
    if not on("ctl_dash"):
        return keyword.lower() in text.lower()
    t, k = text.translate(DASHES).lower(), keyword.translate(DASHES).lower()
    return k in t or ("-" in k and (k.replace("-", "") in t or k.replace("-", " ") in t))


def check_control(row):
    """Returns (passed, [reasons]); passed is None for a control that is not scored: a tool control of a model
    without tool calls, when that was said with --no-tools at run time or here, and a control that asks for code
    whose answer the token limit ended (rule "ctl_cut")."""
    chk = row.get("check") or {}
    if chk.get("tool_call") and (NO_TOOLS or row.get("skipped") == "no-tools"):
        return None, ["n/a: no tool calls"]
    if on("ctl_cut") and chk.get("code_fence") and is_cut(row) and not broken_reason(row.get("text"), row.get("tool_calls")):
        return None, ["n/a: cut by the token limit"]   # the limit, not the model, ended it; a loop stays a failure
    text = strip_reasoning(row.get("text") or "")
    why = []
    sc = scripts_in(text)
    for s, n in (chk.get("min_script") or {}).items():
        if sc.get(s, 0) < n:
            why.append(f"{s} letters {sc.get(s, 0)} < {n}")
    for group in chk.get("keywords") or []:
        alts = group if isinstance(group, list) else [group]
        if not any(_has(text, k) for k in alts):
            why.append(f"missing {alts[0]!r}")
    at_least = chk.get("keywords_min")   # {"n": 3, "of": [...]}: at least n different entries of the list are present
    if at_least:
        found = [k for k in at_least["of"] if _has(text, k)]
        if len(found) < at_least["n"]:
            why.append(f"only {len(found)} of the expected names, {at_least['n']} needed")
    b = broken_reason(row.get("text"), row.get("tool_calls"))
    if b:
        why.append(b)
    if chk.get("code_fence") and "```" not in text:
        why.append("no code block")
    for s in chk.get("max_script") or {}:
        if sc.get(s, 0) > chk["max_script"][s]:
            why.append(f"{s} letters {sc.get(s, 0)} > {chk['max_script'][s]}")
    want = ANSWER_LANG.get(row.get("id")) if on("ctl_lang") else None
    if want:
        body = plain(row.get("text"))
        if want == "zh-one-sentence":
            if not han_counts(body)[0]:
                why.append("no Simplified-only character")
        elif want == "zh":
            s, t = han_counts(body)
            if t >= 10 and t > s:
                why.append(f"Traditional forms {t}, Simplified {s}")
            if sc.get("kana", 0):
                why.append(f"kana letters {sc['kana']} > 0")
        else:
            w = language_by_words(want, body, min_words=8)
            if w:
                why.append("not " + LANGS[want]["name"] + ": " + w[7:])
    if chk.get("tool_call"):
        calls = row.get("tool_calls") or []
        if not calls:
            why.append("no tool call")
        allowed = LANGS[row["lang"]]["native"] | {"latin"} if row.get("lang") in LANGS else None
        for c in calls:
            fn = c.get("function") or {}
            if chk["tool_call"] is not True and fn.get("name") != chk["tool_call"]:
                why.append(f"tool name {fn.get('name')!r}")
            try:
                args = fn.get("arguments")
                args = json.loads(args or "") if isinstance(args, str) or args is None else args
                for k in chk.get("tool_args") or []:
                    if k not in args:
                        why.append(f"tool argument {k!r} missing")
                if allowed and on("ctl_toolarg"):
                    foreign = sorted(set(scripts_in(json.dumps(args, ensure_ascii=False))) - allowed)
                    if foreign:
                        why.append("tool argument in another script: " + ", ".join(foreign))
            except (ValueError, TypeError):
                why.append("tool arguments are not valid JSON")
        if row.get("finish_reason") == "length":
            why.append("cut off by max_tokens")
    return not why, why


# ---- report ----------------------------------------------------------------------------------------------------------
def last_rows(rows):
    """One row per (variant, sampling, prompt, seed): the last one that holds an answer, or the last failed try when
    there is none. A request that failed and was repeated is one request."""
    best = {}
    for r in rows:
        k = (r.get("variant"), r.get("sampling"), r.get("id"), r.get("seed"))
        answered = "text" in r or bool(r.get("tool_calls")) or "skipped" in r
        if k not in best or answered or not best[k][0]:
            best[k] = (answered, r)
    return [r for _, r in best.values()]


def load(paths, first_seeds=0):
    """Rows of all files. first_seeds=N keeps only the N lowest seeds of every prompt, so a file that was extended
    with more seeds later can still be scored as the smaller run it started as."""
    rows = []
    for p in paths:
        for f in sorted(glob.glob(p)) or [p]:
            with open(f, encoding="utf8") as fh:
                part = [json.loads(line) for line in fh if line.strip()]
            # per file: two files may hold the same variant, prompt and seed (a set that was run again)
            rows += last_rows(part) if on("last_row") else part
    if first_seeds:
        seeds = collections.defaultdict(set)
        for r in rows:
            seeds[(r["lang"], r["id"])].add(r.get("seed"))
        keep = {k: set(sorted(v)[:first_seeds]) for k, v in seeds.items()}
        rows = [r for r in rows if r.get("seed") in keep[(r["lang"], r["id"])]]
    return rows


def report(rows, show=0, kinds=("short", "long"), base=None):
    out = []
    variants = list(dict.fromkeys(r["variant"] for r in rows))
    variants.sort(key=lambda v: (not v.startswith("stock"), ))   # the unmodified model is the baseline
    langs = [code for code in LANGS if any(r["lang"] == code and r["kind"] != "control" for r in rows)]
    table = collections.defaultdict(lambda: collections.Counter())
    frags = collections.defaultdict(list)
    flag = {}
    for r in rows:
        if r["kind"] == "control" or "text" not in r or r["lang"] not in LANGS:
            continue
        v = verdict(r)
        a, th, st, bad = v["cols"], v["thread"], v["strict"], bool(v["broken"])
        flag[(r["variant"], r["lang"], r["id"], r.get("seed"), r.get("sampling"))] = v["bad"]
        for key in ((r["variant"], r["lang"], "all"), (r["variant"], r["lang"], r["kind"]),
                    (r["variant"], "ALL", "all"), (r["variant"], "ALL", r["kind"])):
            c = table[key]
            c["n"] += 1
            c["thread"] += th
            c["strict"] += st
            c["broken"] += bad
            c["thread_or_broken"] += th or bad
            c["cut"] += v["cut"]
            for k, x in a.items():
                c[k] += bool(x)
                c[k + "_items"] += len(x)
            c["words"] += count_words(r["lang"], r["text"])
        if th or st:
            for k, x in a.items():
                if k not in ("gloss", "short"):
                    frags[(r["variant"], r["lang"])] += [f"{k}:{y}" for y in x[:3]]

    cols = ["cjk", "other", "glued", "latin_mid", "latin_run", "latin_lower", "english", "wrong_lang"]
    for kind in ("all",) + tuple(kinds):
        out.append(f"\n### Answers with leaks ({'all prompts' if kind == 'all' else kind + ' prompts'})\n")
        out.append("| variant | lang | n | " + " | ".join(cols) + " | any (thread rule) | any (strict) | broken | leak or broken "
                   "| leak items / 1000 words | gloss (not a leak) | short (not judged) | cut by the token limit |")
        out.append("|---|---|---:|" + "---:|" * (len(cols) + 8))
        for v in variants:
            for lg in langs + ["ALL"]:
                c = table.get((v, lg, kind))
                if not c:
                    continue
                items = sum(c[k + "_items"] for k in ("cjk", "other", "glued", "latin_lower", "english"))
                out.append(f"| {v} | {lg} | {c['n']} | " + " | ".join(str(c[k]) for k in cols) +
                           f" | {c['thread']} | {c['strict']} | {c['broken']} | {c['thread_or_broken']} "
                           f"| {1000 * items / max(1, c['words']):.1f} | {c['gloss']} | {c['short']} | {c['cut']} |")
    # paired comparison against the first variant, or against the one named with --base
    base = base if base in variants else (variants[0] if variants else None)
    if len(variants) > 1:
        out.append(f"\n### Paired against `{base}` (same prompt and seed; thread rule, a broken answer counts as a leak)\n")
        out.append("The last three columns count prompts instead of answers (all seeds of a prompt together), because answers "
                   "to one prompt are not independent.\n")
        out.append("| variant | pairs | fixed (leak -> clean) | broken (clean -> leak) | sign test p "
                   "| prompts with fewer leaks | prompts with more | sign test p |")
        out.append("|---|---:|---:|---:|---:|---:|---:|---:|")
        for v in [x for x in variants if x != base]:
            fixed = broken = pairs = 0
            per_prompt = collections.Counter()
            for k, b in flag.items():
                if k[0] != base or (v,) + k[1:] not in flag:
                    continue
                pairs += 1
                o = flag[(v,) + k[1:]]
                fixed += b and not o
                broken += o and not b
                per_prompt[k[1:3]] += int(o) - int(b)
            fewer = sum(d < 0 for d in per_prompt.values())
            more = sum(d > 0 for d in per_prompt.values())
            out.append(f"| {v} | {pairs} | {fixed} | {broken} | {sign_test(fixed, broken):.3g} "
                       f"| {fewer} | {more} | {sign_test(fewer, more):.3g} |")
    # controls
    ctl = [r for r in rows if r["kind"] == "control"]
    if ctl:
        out.append("\n### Controls (must keep working)\n")
        groups = list(dict.fromkeys(control_group(r["id"]) for r in ctl))
        out.append("| variant | passed | " + " | ".join(groups) + " | not applicable | failed controls |")
        out.append("|---|---:|" + "---:|" * (len(groups) + 1) + "---|")
        for v in variants:
            mine = [r for r in ctl if r["variant"] == v]
            fails = []
            ok = na = 0
            per = collections.defaultdict(lambda: [0, 0])
            for r in mine:
                p, why = check_control(r) if "text" in r or r.get("tool_calls") or "skipped" in r \
                    else (False, [r.get("error", "no answer")])
                if p is None:
                    na += 1
                    continue
                ok += p
                per[control_group(r["id"])][0] += p
                per[control_group(r["id"])][1] += 1
                if not p:
                    fails.append(f"{r['id']} ({'; '.join(why)})")
            cells = " | ".join(f"{per[g][0]}/{per[g][1]}" if per[g][1] else "n/a" for g in groups)
            out.append(f"| {v} | {ok}/{len(mine) - na} | {cells} | {na} | {', '.join(fails[:8])} |")
    # speed
    sp = collections.defaultdict(list)
    for r in rows:
        if r.get("tok_s") and (r.get("n_tokens") or 0) >= 100:
            sp[r["variant"]].append(r["tok_s"])
    if sp:
        out.append("\n### Generation speed (answers of 100+ tokens)\n")
        out.append("| variant | median tok/s | vs first variant | answers |")
        out.append("|---|---:|---:|---:|")
        ref = statistics.median(sp[variants[0]]) if sp.get(variants[0]) else None
        for v in variants:
            if sp.get(v):
                m = statistics.median(sp[v])
                out.append(f"| {v} | {m:.1f} | {(m / ref - 1) * 100:+.1f}% | {len(sp[v])} |" if ref else f"| {v} | {m:.1f} | | {len(sp[v])} |")
    if show:
        out.append("\n### Leaking fragments\n")
        for (v, lg), fr in frags.items():
            out.append(f"- `{v}` {lg}: " + "  ".join(fr[:show * 4]))
    return "\n".join(out)


def sign_test(a, b):
    """Two-sided exact sign test for a fixed vs b broken pairs."""
    from math import comb
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def main():
    global NO_TOOLS
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--show", type=int, default=0, help="print up to N*4 leaking fragments per variant and language")
    ap.add_argument("--out", help="also write the report to this Markdown file")
    ap.add_argument("--first-seeds", type=int, default=0, help="score only the N lowest seeds of every prompt")
    ap.add_argument("--base", help="pair every variant against this one instead of the unmodified model")
    ap.add_argument("--no-tools", action="store_true",
                    help="the model has no tool calls: its tool controls are 'n/a' and leave the count, they do not fail")
    a = ap.parse_args()
    NO_TOOLS = a.no_tools
    rows = load(a.files, a.first_seeds)
    rep = report(rows, a.show, base=a.base)
    if OFF:
        rep = f"Rules switched off: {', '.join(sorted(OFF))}\n" + rep
    print(rep)
    if a.out:
        with open(a.out, "w", encoding="utf8") as f:
            f.write(rep + "\n")


if __name__ == "__main__":
    main()
