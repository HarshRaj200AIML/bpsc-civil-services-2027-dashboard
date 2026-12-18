"""Loads the compact pipe-delimited question files in this folder.

File format, one question per line, '|' separated:
question|A|B|C|D|answer letter|topic|subtopic|difficulty|priority|explanation|reference|selection reason

Lines starting with '#' and blank lines are ignored. The loader validates the
record shape and raises on a malformed line, so a typo cannot reach the books.
"""
import os

FIELDS = ["q", "a", "b", "c", "d", "ans", "topic", "sub", "diff", "pri", "exp", "ref", "why"]
HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    files = sorted(
        f for f in os.listdir(HERE)
        if f.endswith(".txt") and (f[:-4] == name or f.startswith(name + "_"))
    )
    out = []
    for fname in files:
        path = os.path.join(HERE, fname)
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, start=1):
                line = line.rstrip("\n")
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                parts = [x.strip() for x in line.split("|")]
                if len(parts) != len(FIELDS):
                    raise ValueError("%s line %d has %d fields, expected %d: %s"
                                     % (fname, n, len(parts), len(FIELDS), line[:80]))
                rec = dict(zip(FIELDS, parts))
                if rec["ans"] not in "ABCD":
                    raise ValueError("%s line %d bad answer %r" % (fname, n, rec["ans"]))
                out.append(rec)
    return out


EXTRA = {k: _load(k) for k in ("history", "polity", "economy", "geography_env",
                               "science_tech", "bihar_special", "mental_ability")}
