#!/usr/bin/env python3
"""
Generates the hand-drawn sketches for Part 13 of the data science series.

    python3 tools/gen_sketch_ds13.py _includes

Measured numbers are pasted from the companion project's results/part13.json.
"""
import sys

from gen_sketch import (BLUE, GHOST, GHOST_2, GREEN, INK, INK_2, PURPLE, RED,
                        double_stroke, gauss_pts, hand, polyline, stroke_g)
from gen_sketch_xgb import FILL, arrow, box, open_svg

# week starting (Monday), mean signed error in minutes, largest input PSI
WEEKS = [
    ("2024-04-29", 1.62, 0.0041),
    ("2024-05-06", 2.35, 0.0016),
    ("2024-05-13", 2.87, 0.0029),
    ("2024-05-20", 1.76, 0.0027),
    ("2024-05-27", 1.70, 0.0073),
    ("2024-06-03", 2.20, 0.0021),
    ("2024-06-10", 1.13, 0.0034),
    ("2024-06-17", 1.26, 0.0036),
    ("2024-06-24", 2.52, 0.0061),
    ("2024-12-30", -0.53, 0.0238),
    ("2025-01-06", -0.25, 0.0023),
    ("2025-01-13", -0.11, 0.0040),
    ("2025-01-20", -0.18, 0.0030),
    ("2025-01-27", 0.36, 0.0176),
]


# =========================================================================
#  Figure 1 -- when each layer can speak
# =========================================================================
def layers_figure():
    uid, W, H = "ds13a", 880, 566
    s = open_svg(uid, W, H, "When each of the four monitoring layers can first tell you something",
                 "A time axis runs left to right after one prediction is made: seconds, hours, once "
                 "outcomes arrive, and weeks. Four horizontal lanes start at different points on it. "
                 "Service monitoring starts within seconds and sees latency, errors and traffic; it "
                 "cannot tell whether an answer is right. Data monitoring starts after an hour or a "
                 "day, once enough rows have collected, and sees missing values, new categories and "
                 "shifted inputs; it only hints at trouble. Model monitoring starts when real "
                 "outcomes have been joined to predictions, and sees error, bias and calibration. "
                 "Business monitoring starts after weeks and sees whether the decision was worth "
                 "making. An arrow underneath says evidence gets later and stronger to the right.")
    xs = [196, 356, 536, 716]
    s.append(hand(40, 48, "one prediction is made. who can speak, and when?", INK, 27))
    s.append(stroke_g(uid, f'<path d="M 176,104 L 850,104" marker-end="url(#{uid}-ai)"/>', INK, 2.0))
    for x, t in zip(xs, ["seconds", "an hour, a day", "outcomes arrive", "weeks"]):
        s.append(stroke_g(uid, f'<path d="M {x},97 L {x},112"/>', INK, 2.0))
        s.append(hand(x, 88, t, BLUE, 21))
    lanes = [
        ("service", "is it up?", 0, GREEN, "latency, errors, traffic", "blind to wrong answers"),
        ("data", "same inputs?", 1, PURPLE, "missing values, new categories,", "shifted inputs: only a hint"),
        ("model", "still right?", 2, RED, "error, bias, calibration,", "by segment: the proof"),
        ("business", "still useful?", 3, INK, "decisions,", "money, trust"),
    ]
    for i, (name, q, k, col, a, b) in enumerate(lanes):
        y = 134 + i * 88
        s.append(hand(40, y + 32, name, col, 27))
        s.append(hand(40, y + 56, q, INK_2, 20, weight=500))
        s.append(box(uid, xs[k], y, 848 - xs[k], 68, col, 2.0))
        s.append(hand(xs[k] + 18, y + 30, a, col, 21))
        s.append(hand(xs[k] + 18, y + 54, b, INK_2, 20, weight=500))
        if k:
            s.append(stroke_g(uid, f'<path d="M 176,{y + 34} L {xs[k] - 10},{y + 34}"/>', GHOST, 1.6, "pen2", 0.8, "3 9"))
    s.append(arrow(uid, "M 196,508 L 846,508", BLUE, "b", 1.8))
    s.append(hand(196, 538, "early, weak evidence", BLUE, 22))
    s.append(hand(846, 538, "late, strong evidence", BLUE, 22, "end"))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 2 -- three kinds of drift
# =========================================================================
def drift_figure():
    uid, W, H = "ds13b", 880, 470
    s = open_svg(uid, W, H, "Covariate drift, label drift and concept drift side by side",
                 "Three small panels, each with last year in faint pencil and today in colour. Left, "
                 "covariate drift: the bell curve of an input slides right along the axis while the "
                 "purple line linking input to outcome stays where it was, so the model meets more of "
                 "a region it may know less well. Middle, label drift: two bars show the share of late "
                 "trips, 12.9 percent in May 2024 and 5.8 percent in January 2025, so the outcome's "
                 "mix has changed. Right, concept drift: the bell curve of the input has not moved, "
                 "but the line linking input to outcome has risen, so the same input now has a "
                 "different answer. A note says the last one can happen with every input standing still.")
    ox = [30, 316, 602]
    heads = [("covariate drift", "the inputs move", GREEN), ("label drift", "the outcomes' mix moves", BLUE),
             ("concept drift", "the link itself moves", RED)]
    base = 330
    for x, (a, b, c) in zip(ox, heads):
        s.append(hand(x, 46, a, c, 27))
        s.append(hand(x, 72, b, INK_2, 20, weight=500))
    for x in (302, 588):
        s.append(stroke_g(uid, f'<path d="M {x},30 L {x},400"/>', "#cfc5aa", 1.2, "pen2", 0.9))

    def frame(x):
        s.append(stroke_g(uid, f'<path d="M {x},{base} L {x + 244},{base}" marker-end="url(#{uid}-ai)"/>', INK, 1.9))
        s.append(hand(x + 122, base + 26, "an input, x", INK_2, 20, "middle", 500))

    def link(x, lift):
        pts = [(x + 14 + i * 2.16, 232 - lift - 88 * (i / 100) ** 1.35) for i in range(101)]
        return polyline(pts)

    x = ox[0]
    frame(x)
    s.append(stroke_g(uid, f'<path d="{polyline(gauss_pts(x + 84, 24, base, 78, span=2.9))}"/>', GHOST_2, 2.0, "pen2", 0.8))
    s.append(double_stroke(uid, polyline(gauss_pts(x + 156, 24, base, 78, span=2.9)), GREEN, 2.6))
    s.append(double_stroke(uid, link(x, 0), PURPLE, 2.6))
    s.append(hand(x + 10, 170, "x to outcome:", PURPLE, 20))
    s.append(hand(x + 10, 192, "unchanged", PURPLE, 20))

    x = ox[1]
    s.append(stroke_g(uid, f'<path d="M {x},{base} L {x + 244},{base}"/>', INK, 1.9))
    scale = 13.0
    for bx, v, col, lab in ((x + 36, 12.9, GHOST_2, "May 2024"), (x + 146, 5.8, BLUE, "Jan 2025")):
        h = v * scale
        s.append(box(uid, bx, base - h, 66, h, col, 2.2, r=3))
        s.append(hand(bx + 33, base - h - 12, f"{v}%", col, 25, "middle"))
        s.append(hand(bx + 33, base + 26, lab, INK_2, 20, "middle", 500))
    s.append(hand(x, 114, "share of late trips", BLUE, 20))

    x = ox[2]
    frame(x)
    s.append(double_stroke(uid, polyline(gauss_pts(x + 120, 24, base, 62, span=2.9)), GREEN, 2.6))
    s.append(stroke_g(uid, f'<path d="{link(x, 0)}"/>', GHOST_2, 2.0, "pen2", 0.8))
    s.append(double_stroke(uid, link(x, 42), RED, 2.6))
    s.append(arrow(uid, f"M {x + 60},{211} L {x + 60},{183}", RED, "r", 1.8))
    s.append(hand(x, 118, "same x,", RED, 20))
    s.append(hand(x, 140, "different answer", RED, 20))

    s.append(hand(440, 404, "pencil = before, colour = now", INK_2, 20, "middle", 500))
    s.append(hand(440, 442, "the last one can happen with every input standing still", INK, 25, "middle"))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 3 -- fourteen real weeks: the quiet monitor and the loud one
# =========================================================================
def weeks_figure():
    uid, W, H = "ds13c", 880, 720
    s = open_svg(uid, W, H, "Fourteen live weeks: input drift stays flat while the error does not",
                 "Two charts share one time axis of fourteen weeks, nine in May and June 2024 and "
                 "five in January 2025, with a gap between. The top chart is the largest population "
                 "stability index of any input each week. Every point sits near zero, far below the "
                 "dashed alarm line at 0.1. The bottom chart is the mean signed error in minutes. "
                 "In every May and June week trips ran 1.1 to 2.9 minutes longer than predicted, "
                 "above the plus one minute alarm line. In January 2025 the bars sit between minus "
                 "0.5 and plus 0.4, inside the band.")
    X0, X1 = 92, 846
    n = len(WEEKS)
    split = sum(1 for w in WEEKS if w[0].startswith("2024-0"))
    step = (X1 - X0 - 60) / n
    cx = [X0 + step * (i + 0.5) + (44 if i >= split else 0) for i in range(n)]

    # top: PSI, 0 .. 0.12
    top, bot = 118, 262
    py = lambda v: bot - v / 0.12 * (bot - top)
    s.append(hand(40, 46, "what the input monitor saw", GREEN, 27))
    s.append(hand(40, 72, "largest PSI of any input that week", INK_2, 20, weight=500))
    s.append(stroke_g(uid, f'<path d="M {X0},{top - 10} L {X0},{bot} L {X1},{bot}"/>', INK, 1.9))
    s.append(stroke_g(uid, f'<path d="M {X0},{py(0.1):.1f} L {X1},{py(0.1):.1f}"/>', RED, 2.0, "pen", 1, "10 8"))
    s.append(hand(X0 - 12, py(0.1) + 6, "0.1", RED, 20, "end"))
    s.append(hand(X0 - 12, bot + 6, "0", INK, 20, "end"))
    s.append(hand(X1, py(0.1) + 26, "the usual alarm line", RED, 20, "end"))
    for i, w in enumerate(WEEKS):
        s.append(f'<circle cx="{cx[i]:.1f}" cy="{py(w[2]):.1f}" r="5.5" fill="{GREEN}"/>')
    s.append(hand((cx[0] + cx[split - 1]) / 2, 214, "nothing to report", GREEN, 23, "middle"))

    # bottom: bias, -1.5 .. 3
    top, bot = 390, 636
    by = lambda v: bot - (v + 1.5) / 4.7 * (bot - top)
    s.append(hand(40, 326, "what the finished trips said", PURPLE, 27))
    s.append(hand(40, 352, "actual minus predicted, average minutes", INK_2, 20, weight=500))
    s.append(stroke_g(uid, f'<path d="M {X0},{top - 10} L {X0},{bot}"/><path d="M {X0},{by(0):.1f} L {X1},{by(0):.1f}"/>', INK, 1.9))
    for v, t in ((1, "+1"), (-1, "&#8722;1")):
        s.append(stroke_g(uid, f'<path d="M {X0},{by(v):.1f} L {X1},{by(v):.1f}"/>', RED, 1.8, "pen", 1, "10 8"))
        s.append(hand(X0 - 12, by(v) + 6, t, RED, 20, "end"))
    s.append(hand(X0 - 12, by(0) + 6, "0", INK, 20, "end"))
    for i, w in enumerate(WEEKS):
        y0, y1 = by(max(w[1], 0)), by(min(w[1], 0))
        s.append(box(uid, round(cx[i] - 15, 1), round(y0, 1), 30, round(y1 - y0, 1), PURPLE, 2.0, r=2))
        s.append(hand(round(cx[i], 1), round(y0 - 8, 1),
                      f"{w[1]:+.1f}".replace("-", "&#8722;"), PURPLE, 20, "middle"))
    for a, b, t in ((0, split - 1, "May and June 2024"), (split, n - 1, "January 2025")):
        s.append(stroke_g(uid, f'<path d="M {cx[a] - 18:.1f},656 L {cx[b] + 18:.1f},656"/>', BLUE, 1.7))
        s.append(hand((cx[a] + cx[b]) / 2, 684, t, BLUE, 23, "middle"))
    s.append(hand((cx[split] + cx[-1]) / 2, 432, "back inside the band,", INK_2, 20, "middle", 500))
    s.append(hand((cx[split] + cx[-1]) / 2, 454, "with nobody touching it", INK_2, 20, "middle", 500))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 4 -- from alert to action
# =========================================================================
def action_figure():
    uid, W, H = "ds13d", 880, 760
    s = open_svg(uid, W, H, "From an alert to the right action, in four questions",
                 "A vertical path of four questions with an exit to the right of each. An alert "
                 "fires. First: is the data itself right? If not, fix the pipeline and do not "
                 "retrain on broken rows. If it is: did we change something, such as a release or a "
                 "feature? If so, roll back first and explain later. If not: did the same weeks last "
                 "year look like this? If so it is a season: add history or a seasonal feature and "
                 "adjust the alert. If not: does a retrained challenger win on the newest labelled "
                 "weeks? If yes, promote it through the gate. If no, keep the model, or fall back to "
                 "the simple baseline, and look for a missing feature.")
    s.append(box(uid, 60, 30, 340, 58, RED, 2.4))
    s.append(hand(230, 67, "an alert fires", RED, 28, "middle"))
    qs = [
        ("1. is the data itself right?", "nulls, units, late files, new codes", "yes",
         "no", "fix the pipeline, then backfill", "never retrain on broken rows"),
        ("2. did we change something?", "a release, a feature, a schema", "no",
         "yes", "roll back first", "explain it afterwards"),
        ("3. did last year look like this?", "same weeks, same segments", "no",
         "yes", "it is a season", "add history or a season feature"),
        ("4. does a challenger win?", "on the newest labelled weeks", "no",
         "yes", "promote it through the gate", "canary first, old one kept warm"),
    ]
    y = 124
    s.append(arrow(uid, "M 230,92 L 230,120", INK, "i"))
    for i, (q, sub, down, right, act, why) in enumerate(qs):
        s.append(box(uid, 60, y, 340, 84, PURPLE, 2.2))
        s.append(hand(80, y + 36, q, PURPLE, 25))
        s.append(hand(80, y + 64, sub, INK_2, 20, weight=500))
        s.append(arrow(uid, f"M 406,{y + 42} L 490,{y + 42}", INK, "i"))
        s.append(hand(446, y + 32, right, BLUE, 23, "middle"))
        s.append(box(uid, 496, y, 344, 84, GREEN, 2.2))
        s.append(hand(516, y + 36, act, GREEN, 24))
        s.append(hand(516, y + 64, why, INK_2, 20, weight=500))
        s.append(arrow(uid, f"M 230,{y + 88} L 230,{y + 132}", INK, "i"))
        s.append(hand(246, y + 118, down, BLUE, 23))
        y += 136
    s.append(box(uid, 60, y, 780, 66, INK, 2.0))
    s.append(hand(80, y + 42, "keep it, or fall back to the baseline, and hunt for the missing feature", INK, 24))
    s.append("</svg>")
    return "".join(s)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "_includes"
    for name, fn in (("layers", layers_figure), ("drift", drift_figure),
                     ("weeks", weeks_figure), ("action", action_figure)):
        with open(f"{out}/diagram-ds13-{name}.html", "w") as f:
            f.write(fn() + "\n")
