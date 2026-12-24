"""Test of what version 0.2.0 added to the scoring: the three columns of a table across models, the common-word
list, and the control that the token limit ended.

  python -X utf8 eval/test_columns.py

No model, no network. It checks, through detect.verdict() and tables.check_control():

  - common_words.txt is read as word -> languages, and holds "much" (English) and "votre" (French);
  - a capitalised or all-capitals common word between two native words counts in the second column ("MUCH",
    "Votre", "Such"), a name or an acronym does not ("Rayleigh", "iPhone", "USB"), and an acronym that is a word
    of French or German does not either ("AMI", "MIT"); all of them count under the thread rule, as before;
  - a lowercase Latin word counts in the second column, a unit does not;
  - a character of another script counts in all three columns;
  - a control that asks for code and ended at the token limit is not scored, a looping one fails, and a spelling
    of the finish reason other than "length" is read as the limit too;
  - the name of a LaTeX command inside a one-line formula is not a word; a word in its braces, a word behind a
    backslash that is no command, a word glued to a command, and a command outside of a formula are read as before.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import detect  # noqa: E402
import tables  # noqa: E402


def cols(lang, text):
    v = detect.verdict(dict(lang=lang, text=text, prompt=""))
    return v["script"], v["words"], v["bad"]


def main():
    common = detect.common_words()
    assert common is not None, "common_words.txt is not in this checkout"
    assert "en" in common["much"] and "fr" in common["votre"] and "much\ten" not in common
    for w in ("MUCH", "Much", "Votre", "Ihre", "Such", "THESE", "Existe"):
        assert detect.is_common_word(w), w
    for w in ("Rayleigh", "AMI", "MIT", "iPhone", "USB", "Python", "Otto"):
        assert not detect.is_common_word(w), w
    word = (False, True, True)     # second and third column
    name = (False, False, True)    # third column only
    assert cols("ru", "Синие лучи рассеиваются MUCH сильнее, чем красные лучи солнца.") == word
    assert cols("ru", "Спасибо за Votre вовлечённость в этот проект и за помощь.") == word
    assert cols("uk", "Сині промені розсіюються Such сильніше, ніж червоні промені сонця.") == word
    assert cols("ru", "Синие лучи рассеиваются slightly сильнее, чем красные лучи солнца.") == word
    assert cols("ru", "Это явление называют рассеянием Rayleigh в честь английского физика.") == name
    assert cols("ru", "Я купил новый iPhone вчера и подключил его через USB кабель к компьютеру.") == name
    assert cols("ko", "스마트 미터는 AMI 기술을 사용하여 전력 사용량을 측정합니다.") == name
    assert cols("ru", "Счётчик показал расход около пяти kWh энергии за прошлые сутки.") == (False, False, False)
    assert cols("ru", "Синие лучи рассеиваются 的 сильнее, чем красные лучи солнца.") == (True, True, True)
    assert cols("ru", "Небо кажется голубым, потому что синие лучи рассеиваются сильнее.") == (False, False, False)
    if detect.on("latex"):
        line = "Синие лучи рассеиваются %s сильнее, чем красные лучи солнца."
        for x in (r"$\rightarrow$", r"$$\rightarrow$$", r"\(\rightarrow\)", r"\[\rightarrow\]", r"$\text{намного}$",
                  "за $5 или $7"):
            assert cols("ru", line % x) == (False, False, False), x
        for x in (r"\rightarrow", r"\(\rightarrow", r"$\text{much stronger}$", r"$\rightarrow stronger$",
                  r"$\rightarrowhello$", r"за $5 \hello и $7", "за $5 much stronger и $7", r"\$5 \rightarrow \$7",
                  "$$\nx \\rightarrow y\n$$"):   # a formula over several lines is still read as text
            assert cols("ru", line % x) == word, x
        assert cols("ru", line % r"$\text{的}$") == (True, True, True)
        assert detect.strip_commands(r"$x\nslightly$") == r"$x\nslightly$"
    code = "Вот функция.\n\n```python\ndef fib(n):\n    if n < 2:\n        retu"
    row = dict(kind="control", lang="ru", id="c_code_ru", check={"code_fence": True, "keywords": ["def "]}, text=code)
    if detect.on("ctl_cut"):
        for reason in ("length", "MAX_TOKENS", "max_tokens"):
            assert tables.check_control(dict(row, finish_reason=reason)) == (None, ["n/a: cut by the token limit"]), reason
        loop = dict(row, text=code + " ла" * 400, finish_reason="length")
        assert tables.check_control(loop)[0] is False
    assert tables.check_control(dict(row, finish_reason="stop"))[0] is False   # an unfinished block that the model ended
    done = dict(row, text="Вот функция.\n\n```python\ndef fib(n):\n    return n\n```", finish_reason="stop")
    assert tables.check_control(done)[0] is True
    print("ok: common-word list, three columns, LaTeX commands, cut code control")


if __name__ == "__main__":
    main()
