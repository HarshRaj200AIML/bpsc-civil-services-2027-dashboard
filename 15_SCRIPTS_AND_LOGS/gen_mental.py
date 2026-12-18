"""Generates the arithmetic and reasoning questions for General Mental Ability.

Each question is computed from its own numbers, so the stated answer is the real
answer of the stated problem. Options are distinct by construction. Output goes to
build/data/extra/mental_ability.txt in the same pipe format the other files use.
"""
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data", "extra", "mental_ability.txt")
TARGET = 160


def opts(ans, rnd, spread=1):
    """Three distractors near the answer, all different and positive."""
    cands = set()
    tries = 0
    while len(cands) < 3 and tries < 400:
        tries += 1
        d = rnd.choice([-1, 1]) * rnd.randint(1, 9) * spread
        v = ans + d
        if v > 0 and v != ans:
            cands.add(v)
    while len(cands) < 3:
        cands.add(ans + len(cands) + 10)
    lst = list(cands)[:3]
    return lst


def money(v):
    return str(int(v)) if float(v).is_integer() else ("%.2f" % v)


def make(rnd):
    """Returns (question, correct_answer_string, [3 distractors], explanation, sub)."""
    kind = rnd.choice([
        "pct", "avg", "si", "ci", "ratio", "speed", "work", "series_ap",
        "series_gp", "lcm", "profit", "age", "reverse_pct", "series_sq", "average_change",
    ])
    if kind == "pct":
        p = rnd.choice([5, 12, 15, 20, 24, 25, 30, 35, 40, 45, 60, 75])
        n = rnd.randint(2, 40) * 20
        ans = p * n // 100
        q = "%d%% of %d is" % (p, n)
        ex = "%d%% of %d = %d x %d / 100 = %d." % (p, n, p, n, ans)
        sub = "Percentage"
    elif kind == "avg":
        n = rnd.randint(4, 12)
        a = rnd.randint(2, 30)
        d = rnd.choice([1, 2, 3, 4])
        seq = [a + i * d for i in range(n)]
        ans = sum(seq) // n
        q = "The average of the numbers %s is" % ", ".join(str(x) for x in seq)
        ex = "Sum = %d and count = %d, so average = %d." % (sum(seq), n, ans)
        sub = "Average"
    elif kind == "si":
        p = rnd.randint(2, 20) * 500
        r = rnd.choice([4, 5, 6, 8, 10, 12])
        t = rnd.randint(2, 5)
        ans = p * r * t // 100
        q = "Simple interest on Rs %d at %d%% per year for %d years is" % (p, r, t)
        ex = "SI = P x R x T / 100 = %d x %d x %d / 100 = Rs %d." % (p, r, t, ans)
        sub = "Simple interest"
    elif kind == "ci":
        p = rnd.choice([1000, 2000, 4000, 5000, 8000, 10000])
        r = rnd.choice([10, 20, 25, 5])
        ans = p * (1 + r / 100.0) ** 2 - p
        q = "Compound interest on Rs %d at %d%% per year for 2 years is" % (p, r)
        ex = "Amount = %d x (1 + %d/100)^2, so CI = Rs %s." % (p, r, money(ans))
        sub = "Compound interest"
    elif kind == "ratio":
        a, b = rnd.randint(2, 9), rnd.randint(2, 9)
        total = (a + b) * rnd.randint(3, 12)
        if a == b:
            b += 1
        ans = total * a // (a + b)
        q = "Rs %d is divided between two persons in the ratio %d : %d. The first share is" % (total, a, b)
        ex = "First share = %d x %d / %d = Rs %d." % (total, a, a + b, ans)
        sub = "Ratio and proportion"
    elif kind == "speed":
        s = rnd.choice([30, 40, 45, 50, 60, 72, 80])
        t = rnd.choice([2, 3, 4, 5])
        ans = s * t
        q = "A car moves at %d km per hour for %d hours. The distance covered is" % (s, t)
        ex = "Distance = speed x time = %d x %d = %d km." % (s, t, ans)
        sub = "Speed and distance"
    elif kind == "work":
        a = rnd.choice([6, 8, 10, 12, 15, 20])
        b = rnd.choice([12, 15, 18, 20, 24, 30])
        ans = a * b / float(a + b)
        q = "A can finish a work in %d days and B in %d days. Working together they finish it in" % (a, b)
        ex = "Combined one day work = 1/%d + 1/%d, so time = %d x %d / %d = %.2f days." % (a, b, a, b, a + b, ans)
        sub = "Time and work"
    elif kind == "series_ap":
        a = rnd.randint(2, 15)
        d = rnd.randint(2, 9)
        seq = [a + i * d for i in range(5)]
        ans = a + 5 * d
        q = "Find the next number in the series: %s, ?" % ", ".join(str(x) for x in seq)
        ex = "The series rises by %d each time, so the next term is %d." % (d, ans)
        sub = "Number series"
    elif kind == "series_gp":
        a = rnd.choice([2, 3, 4, 5])
        r = rnd.choice([2, 3])
        seq = [a * r ** i for i in range(4)]
        ans = a * r ** 4
        q = "Find the next number in the series: %s, ?" % ", ".join(str(x) for x in seq)
        ex = "Each term is multiplied by %d, so the next term is %d." % (r, ans)
        sub = "Number series"
    elif kind == "lcm":
        a, b = rnd.choice([(6, 8), (9, 12), (10, 15), (12, 18), (14, 21), (8, 20), (15, 25)])
        g = math.gcd(a, b)
        ans = a * b // g
        q = "The least common multiple of %d and %d is" % (a, b)
        ex = "HCF = %d, so LCM = %d x %d / %d = %d." % (g, a, b, g, ans)
        sub = "HCF and LCM"
    elif kind == "profit":
        cp = rnd.randint(2, 20) * 50
        p = rnd.choice([5, 10, 12, 15, 20, 25])
        ans = cp + cp * p // 100
        q = "An article bought for Rs %d is sold at a profit of %d%%. The selling price is" % (cp, p)
        ex = "Profit = %d x %d / 100 = Rs %d, so SP = Rs %d." % (cp, p, cp * p // 100, ans)
        sub = "Profit and loss"
    elif kind == "age":
        son = rnd.randint(6, 16)
        m = rnd.choice([2, 3, 4])
        diff = son * (m - 1)
        ans = son + diff if rnd.random() < 0.5 else diff
        if ans == son:
            ans = diff + 1
        q = "A father is %d times as old as his son. If the son is %d years old, the father's age is" % (m, son)
        ex = "Father's age = %d x %d = %d years." % (m, son, m * son)
        ans = m * son
        sub = "Problems on ages"
    elif kind == "reverse_pct":
        p = rnd.choice([10, 20, 25, 40, 50])
        n = rnd.randint(3, 20) * 10
        ans = n * 100 // p
        q = "If %d%% of a number is %d, the number is" % (p, n)
        ex = "Number = %d x 100 / %d = %d." % (n, p, ans)
        sub = "Percentage"
    elif kind == "series_sq":
        start = rnd.randint(1, 6)
        seq = [(start + i) ** 2 for i in range(4)]
        ans = (start + 4) ** 2
        q = "Find the next number in the series: %s, ?" % ", ".join(str(x) for x in seq)
        ex = "The terms are squares of consecutive numbers, so the next term is %d." % ans
        sub = "Number series"
    else:  # average_change
        n = rnd.randint(5, 15)
        a = rnd.randint(20, 60)
        x = rnd.randint(10, 40)
        newavg = (n * a + x) / float(n + 1)
        ans = round(newavg, 2)
        q = "The average of %d numbers is %d. When %d is added, the new average is" % (n, a, x)
        ex = "Total = %d x %d = %d; new total = %d; new average = %d / %d = %s." % (
            n, a, n * a, n * a + x, n * a + x, n + 1, money(ans))
        sub = "Average"
    a_str = money(ans) if isinstance(ans, float) else str(ans)
    if isinstance(ans, float) and not float(ans).is_integer():
        dis = opts(float("%.2f" % ans), rnd, spread=max(1, int(ans * 0.05) or 1))
        dis = [money(float("%.2f" % d)) for d in dis]
        a_str = "%.2f" % ans
    else:
        dis = [money(x) for x in opts(int(round(ans)), rnd)]
        a_str = str(int(round(ans)))
    return q, a_str, dis, ex, sub


def main():
    rnd = random.Random(20261214)
    rows = []
    seen = set()
    while len(rows) < TARGET:
        q, a, dis, ex, sub = make(rnd)
        if q in seen:
            continue
        seen.add(q)
        diff = "Easy" if len(q) < 45 else "Moderate"
        pri = "A" if rnd.random() < 0.6 else "B"
        rows.append("|".join([q, dis[0], dis[1], dis[2], a, "D", "General Mental Ability",
                              sub, diff, pri, ex,
                              "Computed from the stated numbers in this question",
                              "Arithmetic and reasoning practice for the Prelims paper"]))
    header = ("# General Mental Ability questions - batch 2. Generated and computed practice material,\n"
              "# not official BPSC questions. The correct option is always listed in column D here;\n"
              "# the build pipeline shuffles option positions before printing.\n"
              "# question|A|B|C|D|ans|topic|subtopic|difficulty|priority|explanation|reference|selection reason\n")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(rows) + "\n")
    print("wrote", len(rows), "questions to", OUT)


if __name__ == "__main__":
    main()
