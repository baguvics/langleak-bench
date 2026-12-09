"""Compare han_forms.txt with an installed OpenCC (only needed when the table is rebuilt; the detector never imports OpenCC).

  pip install opencc-python-reimplemented
  python -X utf8 eval/check_han_forms.py

For every Han code point the detector knows, "the s2t conversion changes this character" must equal "the character
is in the set simplified", and the same for t2s and the set traditional. Prints the number of differences.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lfcore  # noqa: E402


def main():
    try:
        import opencc
    except ImportError:
        sys.exit("OpenCC is not installed: pip install opencc-python-reimplemented")
    s2t, t2s = opencc.OpenCC("s2t"), opencc.OpenCC("t2s")
    han = [chr(cp) for name, ranges in lfcore._RANGES if name == "han" for lo, hi in ranges for cp in range(lo, hi + 1)]
    bad_s = [ch for ch in han if (s2t.convert(ch) != ch) != (ch in lfcore.SIMPLIFIED_ONLY)]
    bad_t = [ch for ch in han if (t2s.convert(ch) != ch) != (ch in lfcore.TRADITIONAL_ONLY)]
    print(f"{len(han)} Han code points; simplified set {len(lfcore.SIMPLIFIED_ONLY)}, differences {len(bad_s)}; "
          f"traditional set {len(lfcore.TRADITIONAL_ONLY)}, differences {len(bad_t)}")
    return 1 if bad_s or bad_t else 0


if __name__ == "__main__":
    sys.exit(main())
