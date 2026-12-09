"""langleak-bench as a package: the command `langleak-bench` (langleak_bench/cli.py) around the scripts in eval/.

In a checkout the scripts are in ../eval; in the wheel they are in eval/ inside this folder, next to lfcore.py and
the data files, in the same layout. ROOT is that folder. The scripts are imported as they are, by their own names
(run_eval, detect, ...), from ROOT/eval; nothing of them is copied or changed.
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = _HERE if os.path.isdir(os.path.join(_HERE, "eval")) else os.path.dirname(_HERE)
EVAL = os.path.join(ROOT, "eval")


def _paths():
    for p in (EVAL, ROOT):
        if p not in sys.path:
            sys.path.insert(0, p)


_paths()

with open(os.path.join(ROOT, "VERSION"), encoding="utf8") as _f:
    __version__ = _f.read().strip()
