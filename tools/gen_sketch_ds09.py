#!/usr/bin/env python3
"""
Generates the hand-drawn sketches for Part 9 (tuning and the final model).

    python3 tools/gen_sketch_ds09.py _includes

Sketch a is geometry with example points. Sketches b, c and d are drawn from
real results: the numbers below are copied from results/part09.json and
results/part00.json in the companion project (parts/part09_*.py).
"""
import math
import random
import sys
from pathlib import Path

from gen_sketch import BLUE, GHOST_2, GREEN, INK, INK_2, PURPLE, RED, hand, polyline, stroke_g
from gen_sketch_xgb import AMBER, arrow, open_svg


def line(uid, pts, color, width=2.2, dash=None, f="pen", opacity=1.0):
    return stroke_g(uid, f'<path d="{polyline(pts)}"/>', color, width, f, opacity, dash)


def dot(x, y, color, r=5, fill=True):
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color if fill else "none"}" '
            f'stroke="{color}" stroke-width="1.6"/>')


# =========================================================================
#  a -- where 24 trials go: grid, random, successive halving
# =========================================================================
def budget_figure():
    uid, W, H = "ds09a", 880, 880
    s = open_svg(uid, W, H, "Where the same budget goes: grid, random and successive halving",
                 "Two square panels at the top share a hill-shaped curve above them showing how the score "
                 "depends on the one setting that matters, drawn left to right; the other setting, bottom to top, barely "
                 "matters. On the left, a grid of 24 trials, 6 columns by 4 rows: seen from above it "
                 "tests only 6 different values of the setting that matters, and the narrow peak falls between "
                 "two of them. On the right, 24 random trials test 24 different values, and several land "
                 "under the peak. Below, successive halving drawn as lines growing to the right with the number "
                 "of trees: 27 configurations start, 9 survive past 11 trees, 3 survive past 33 trees and 1 "
                 "goes on from 100 to 300 trees. In total 896 trees are grown instead of the 8,100 needed to run "
                 "all 27 to the end.")
    PW, PY, PH, TOP = 330, 236, 200, 90
    hill = lambda u: 0.22 + 0.16 * math.sin(2.2 * u) + 0.62 * math.exp(-0.5 * ((u - 0.685) / 0.055) ** 2)
    rnd = random.Random(11)
    grid = [((i + 0.5) / 6, (j + 0.5) / 4) for i in range(6) for j in range(4)]
    us = [rnd.random() for _ in range(24)]
    vs = [rnd.uniform(0.06, 0.94) for _ in range(24)]
    for x0, name, pts, col, note in (
        (50, "grid: 6 × 4 = 24 trials", grid, PURPLE, "6 different values tried"),
        (500, "random: 24 trials", list(zip(us, vs)), GREEN, "24 different values tried")):
        s.append(hand(x0, 44, name, col, 27))
        base = PY - 26
        s.append(line(uid, [(x0 + PW * i / 80, base - (base - TOP) * hill(i / 80)) for i in range(81)], INK, 2.0))
        s.append(stroke_g(uid, f'<path d="M {x0},{PY} L {x0+PW},{PY} L {x0+PW},{PY+PH} L {x0},{PY+PH} Z"/>', INK_2, 1.5))
        for u in sorted({round(p[0], 4) for p in pts}):
            y = base - (base - TOP) * hill(u)
            s.append(line(uid, [(x0 + PW * u, PY), (x0 + PW * u, y + 5)], col, 1.1, "4 5", "pen2", 0.75))
            s.append(dot(x0 + PW * u, y, col, 4.5))
        for u, v in pts:
            s.append(dot(x0 + PW * u, PY + PH * v, col, 4.5, False))
        s.append(hand(x0 + PW / 2, PY + PH + 28, "the setting that matters →", INK_2, 20, "middle", 500))
        s.append(hand(x0 + PW / 2, PY + PH + 58, note, col, 23, "middle"))
        s.append(f'<g transform="rotate(-90 {x0-14} {PY+PH/2})">'
                 + hand(x0 - 14, PY + PH / 2, "one that barely does", INK_2, 19, "middle", 500) + "</g>")
    s.append(hand(50, 78, "the higher the curve, the better", INK_2, 19, weight=500))
    s.append(hand(500, 78, "same hill, same budget", INK_2, 19, weight=500))

    # -- successive halving -------------------------------------------------
    s.append(line(uid, [(40, 520), (840, 520)], "#cfc5aa", 1.2, None, "pen2"))
    s.append(hand(50, 560, "successive halving: 27 start, the best third go on", AMBER, 27))
    X0, Y0, GAP = 60, 590, 7.4
    xs = {0: X0, 11: 150, 33: 272, 100: 440, 300: 700}
    alive9 = {1, 4, 8, 11, 14, 17, 20, 22, 25}
    alive3 = {4, 14, 22}
    for i in range(27):
        y = Y0 + GAP * i
        end = 300 if i == 14 else 100 if i in alive3 else 33 if i in alive9 else 11
        col = GREEN if end == 300 else AMBER if end >= 33 else GHOST_2
        s.append(line(uid, [(X0, y), (xs[end], y)], col, 3.0 if end == 300 else 2.0 if end >= 33 else 1.4, None, "pen2"))
        s.append(dot(xs[end], y, col, 5 if end == 300 else 2.6))
    bottom = Y0 + GAP * 26
    for t in (11, 33, 100, 300):
        s.append(line(uid, [(xs[t], Y0 - 8), (xs[t], bottom + 14)], BLUE, 1.0, "3 6", "pen2", 0.7))
        s.append(hand(xs[t], bottom + 38, f"{t} trees", BLUE, 20, "middle", 500))
    s.append(hand(xs[11] + 12, Y0 + 2, "18 stop", GHOST_2, 20, weight=500))
    s.append(hand(xs[33] + 14, Y0 + 2, "6 stop", AMBER, 20, weight=500))
    s.append(hand(xs[100] + 14, Y0 + 24, "2 stop", AMBER, 20, weight=500))
    s.append(hand(xs[300] + 16, Y0 + 14 * GAP + 7, "the winner", GREEN, 23))
    s.append(hand(W / 2, H - 22, "trees grown: 896, against 8,100 if all 27 ran to 300", INK, 23, "middle"))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  b -- two roads from the plain default model to the final one
# =========================================================================
def roads_figure():
    uid, W, H = "ds09b", 880, 560
    start, feat, tune, end, route = 5.562, 4.098, 4.371, 3.895, 4.969   # April MAE, results/part09.json
    s = open_svg(uid, W, H, "Two roads to the same model: features first or tuning first",
                 "A chart with validation error in minutes on the vertical axis, lower is better. Both roads start on the "
                 "left at 5.56, the default LightGBM model on plain pickup columns, and end on the right at 3.90, the "
                 "tuned model with route history features. The green road adds the features first: it drops 1.46 to "
                 "4.10, then tuning takes off another 0.20. The purple road tunes first: it drops 1.19 to 4.37, then "
                 "the features take off 0.48. A dashed line marks the route median, a lookup table, at 4.97; the starting model is worse than it.")
    y = lambda v: 80 + (5.7 - v) / 2.0 * 400
    XA, XB, XC = 190, 480, 730
    for v in (5.5, 5.0, 4.5, 4.0):
        s.append(line(uid, [(92, y(v)), (840, y(v))], "#cfc5aa", 1.1, None, "pen2", 0.8))
        s.append(hand(80, y(v) + 7, f"{v:.1f}", INK_2, 20, "end", 500))
    s.append(hand(40, 46, "average miss on April trips, in minutes", INK_2, 21, weight=500))
    s.append(line(uid, [(92, y(route)), (840, y(route))], AMBER, 1.8, "9 8", "pen2"))
    s.append(hand(838, y(route) + 26, "route median, a lookup table: 4.97", AMBER, 21, "end"))
    s.append(arrow(uid, f"M {XA+10},{y(start)+8:.0f} L {XB-10},{y(feat)-6:.0f}", GREEN, "g", 3.0))
    s.append(arrow(uid, f"M {XB+12},{y(feat)+2:.0f} L {XC-12},{y(end)-2:.0f}", GREEN, "g", 2.4))
    s.append(arrow(uid, f"M {XA+12},{y(start)+4:.0f} L {XB-8},{y(tune)-8:.0f}", PURPLE, "p", 3.0))
    s.append(arrow(uid, f"M {XB+12},{y(tune)+4:.0f} L {XC-10},{y(end)-10:.0f}", PURPLE, "p", 2.4))
    for x, v, c in ((XA, start, INK), (XB, feat, GREEN), (XB, tune, PURPLE), (XC, end, INK)):
        s.append(dot(x, y(v), c, 8))
    s.append(hand(XA + 20, y(start) - 6, "5.56  default model, plain columns", INK, 23))
    s.append(hand(XB + 4, y(tune) - 18, "4.37  tuned", PURPLE, 23))
    s.append(hand(XB - 44, y(4.0) + 28, "4.10  with route features", GREEN, 23, "middle"))
    s.append(hand(XC + 20, y(end) + 40, "3.90  both", INK, 25, "middle"))
    s.append(hand(214, y(4.76), "features", GREEN, 23, "middle"))
    s.append(hand(214, y(4.76) + 26, "first: −1.46", GREEN, 23, "middle"))
    s.append(hand(XB - 74, y(5.1), "tuning first: −1.19", PURPLE, 23))
    s.append(hand(XC + 4, y(4.27), "then features: −0.48", PURPLE, 21, "middle"))
    s.append(hand(618, y(4.0) + 50, "then tuning: −0.20", GREEN, 21, "middle"))
    s.append(hand(W / 2, H - 22, "same place in the end; the credit depends on the order", INK, 23, "middle"))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  c -- best-so-far curves, means over five seeds
# =========================================================================
BEST = {  # results/part09.json -> search.<method>.curve_mean
    "grid": [
        5.46, 5.168, 5.168, 5.011, 5.011, 5.011, 5.011, 4.989,
        4.989, 4.989, 4.989, 4.903, 4.903, 4.903, 4.903, 4.856,
        4.856, 4.856, 4.856, 4.856, 4.856, 4.856, 4.856, 4.851,
    ],
    "random": [
        5.037, 4.937, 4.876, 4.851, 4.851, 4.851, 4.83, 4.83,
        4.83, 4.83, 4.83, 4.83, 4.83, 4.83, 4.825, 4.825,
        4.825, 4.825, 4.824, 4.824, 4.824, 4.824, 4.824, 4.824,
    ],
    "hyperopt": [
        5.164, 4.96, 4.927, 4.927, 4.902, 4.875, 4.875, 4.875,
        4.863, 4.863, 4.838, 4.838, 4.838, 4.838, 4.838, 4.838,
        4.838, 4.838, 4.837, 4.837, 4.825, 4.82, 4.807, 4.807,
    ],
    "optuna": [
        5.047, 5.025, 4.993, 4.976, 4.948, 4.9, 4.9, 4.886,
        4.87, 4.87, 4.856, 4.848, 4.846, 4.846, 4.839, 4.801,
        4.801, 4.799, 4.795, 4.795, 4.788, 4.788, 4.788, 4.787,
    ],
}


SEED_RANGE = {  # results/part09.json -> search.<method>.best_mae_per_seed, min and max
    "grid": (4.851, 4.851), "random": (4.792, 4.840), "hyperopt": (4.779, 4.846), "optuna": (4.770, 4.810),
}


def race_figure():
    uid, W, H = "ds09c", 880, 600
    s = open_svg(uid, W, H, "Best validation error so far for four search methods over 24 trials",
                 "Step curves of the best error found so far, in minutes, against the trial number from 1 to 24. Random search "
                 "falls fastest, to 4.83 by trial 7, and then barely moves, ending at 4.82. The grid falls "
                 "in stairs and ends worst at 4.85. Optuna is behind random search until about trial 15, then "
                 "drops below everything and ends at 4.79. Hyperopt tracks above random search until trial 21, then falls and "
                 "ends at 4.81. Two vertical marks show where the random warm-up ends: after trial 10 for "
                 "Optuna and after trial 20 for Hyperopt. To the right of trial 24, a vertical bar for each of the three "
                 "seeded methods runs from its best seed to its worst: random search 4.79 to 4.84, Hyperopt 4.78 to 4.85, "
                 "Optuna 4.77 to 4.81. The three bars overlap. The grid has one run and a single dot.")
    X0, X1, Y0, Y1, LO, HI = 96, 630, 84, 500, 4.76, 5.21
    x = lambda t: X0 + (t - 1) / 23 * (X1 - X0)
    y = lambda v: Y0 + (HI - min(v, HI)) / (HI - LO) * (Y1 - Y0)
    s.append(hand(40, 44, "best average miss so far, in minutes", INK_2, 21, weight=500))
    for v in (5.2, 5.1, 5.0, 4.9, 4.8):
        s.append(line(uid, [(X0, y(v)), (X1, y(v))], "#cfc5aa", 1.1, None, "pen2", 0.8))
        s.append(hand(X0 - 12, y(v) + 7, f"{v:.1f}", INK_2, 20, "end", 500))
    for t in (1, 5, 10, 15, 20, 24):
        s.append(hand(x(t), Y1 + 32, str(t), INK_2, 20, "middle", 500))
    s.append(hand((X0 + X1) / 2, Y1 + 62, "trials spent", INK_2, 21, "middle", 500))
    for t, c, a, b in ((10.5, GREEN, "Optuna stops", "guessing here"), (20.5, PURPLE, "Hyperopt", "does here")):
        s.append(line(uid, [(x(t), Y0 + 40), (x(t), Y1)], c, 1.5, "4 7", "pen2", 0.8))
        s.append(hand(x(t), Y0 + 4, a, c, 21, "middle"))
        s.append(hand(x(t), Y0 + 27, b, c, 21, "middle"))
    for m, c, w in (("grid", GHOST_2, 2.0), ("random", BLUE, 2.4), ("hyperopt", PURPLE, 2.6), ("optuna", GREEN, 3.2)):
        pts = []
        for i, v in enumerate(BEST[m], 1):
            if v > HI:
                continue
            if pts:
                pts.append((x(i), pts[-1][1]))
            pts.append((x(i), y(v)))
        s.append(line(uid, pts, c, w))
    for m, c, yy, txt in (("grid", GHOST_2, -20, "grid  4.85"), ("random", BLUE, -8, "random  4.82"),
                          ("hyperopt", PURPLE, 8, "Hyperopt  4.81"), ("optuna", GREEN, 20, "Optuna  4.79")):
        s.append(hand(X1 + 84, y(BEST[m][-1]) + yy + 4, txt, c, 23))
    for k, (m, c) in enumerate((("grid", GHOST_2), ("random", BLUE), ("hyperopt", PURPLE), ("optuna", GREEN))):
        xx = X1 + 18 + 16 * k
        lo, hi = SEED_RANGE[m]
        if hi > lo:
            s.append(line(uid, [(xx, y(lo)), (xx, y(hi))], c, 3.0, None, "pen2"))
            for v in (lo, hi):
                s.append(line(uid, [(xx - 5, y(v)), (xx + 5, y(v))], c, 2.0, None, "pen2"))
        s.append(dot(xx, y(BEST[m][-1]), c, 3.4))
    s.append(hand(X1 + 8, Y1 + 62, "bars: best to worst of five seeds", INK_2, 19, weight=500))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  d -- one trip, taken apart with SHAP
# =========================================================================
def onetrip_figure():
    uid, W, H = "ds09d", 880, 600
    base, pred, actual = 15.00, 45.93, 47.48            # results/part09.json -> explain.one_trip
    steps = [("the route usually takes 50.2 min", 24.39), ("the route is usually 18.1 miles", 6.66),
             ("it is a Monday", -2.08), ("trips from JFK are long", 1.99), ("it is 6 pm", -0.49)]
    steps.append(("the other nine features together", pred - base - sum(v for _, v in steps)))
    s = open_svg(uid, W, H, "One taxi prediction taken apart, feature by feature",
                 "A waterfall read from top to bottom, in minutes. It starts at the model's average prediction, 15.0. The "
                 "route's usual time of 50.2 minutes adds 24.4. Its usual distance of 18.1 miles adds 6.7. Being a "
                 "Monday takes off 2.1. The long trips that usually start at JFK add 2.0. The hour, 6 pm, takes off 0.5. The "
                 "other nine features together add 0.5. The total is the prediction, 45.9 minutes; the steps are each rounded to one "
                 "decimal, and unrounded they sum to 45.93. A dashed line marks what the trip really took, 47.5 minutes.")
    X0, X1 = 352, 830
    x = lambda m: X0 + (m - 10) / 40 * (X1 - X0)
    s.append(hand(40, 46, "JFK Airport to the Lower East Side, Monday, 6 pm", INK, 27))
    y = 98
    s.append(hand(40, y + 7, "the model's average prediction", INK_2, 21))
    s.append(dot(x(base), y, INK, 7))
    s.append(hand(x(base) + 16, y + 7, "15.0", INK, 23))
    at = base
    for name, v in steps:
        y2 = y + 58
        c = GREEN if v > 0 else RED
        s.append(line(uid, [(x(at), y + 9), (x(at), y2 - 12)], INK_2, 1.2, "3 5", "pen2", 0.8))
        s.append(line(uid, [(x(at), y2), (x(at + v), y2)], c, 9 if abs(v) > 1 else 8, None, "pen2", 0.75))
        s.append(hand(40, y2 + 7, name, INK, 21, weight=500))
        lab = f"{'+' if v > 0 else '−'}{abs(v):.1f}"
        if abs(v) > 5:
            s.append(hand((x(at) + x(at + v)) / 2, y2 - 12, lab, c, 24, "middle"))
        else:
            s.append(hand(min(x(at), x(at + v)) - 16, y2 + 7, lab, c, 24, "end"))
        at, y = at + v, y2
    yp = y + 58
    s.append(line(uid, [(x(at), y + 9), (x(at), yp - 12)], INK_2, 1.2, "3 5", "pen2", 0.8))
    s.append(line(uid, [(x(actual), 90), (x(actual), yp + 8)], BLUE, 1.8, "8 7", "pen2"))
    s.append(hand(40, yp + 7, "the prediction", INK, 23))
    s.append(dot(x(pred), yp, INK, 8))
    s.append(hand(x(pred) - 18, yp + 7, "45.9 minutes", INK, 25, "end"))
    s.append(hand(850, yp + 38, "it really took 47.5", BLUE, 22, "end"))
    s.append(hand(40, H - 14, "green adds minutes, red takes them off; steps are rounded, unrounded they sum to 45.93", INK_2, 19, weight=500))
    s.append("</svg>")
    return "".join(s)


FIGURES = {"budget": budget_figure, "roads": roads_figure, "race": race_figure, "onetrip": onetrip_figure}

if __name__ == "__main__":
    out = Path(sys.argv[1])
    for name, fn in FIGURES.items():
        (out / f"diagram-ds09-{name}.html").write_text(fn() + "\n")
        print("wrote", name)
