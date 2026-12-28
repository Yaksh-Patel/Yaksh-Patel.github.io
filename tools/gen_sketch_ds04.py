#!/usr/bin/env python3
"""
Generates the hand-drawn sketches for Part 4 (EDA and preprocessing).

    python3 tools/gen_sketch_ds04.py _includes

Pens, paper and wobble come from gen_sketch.py and gen_sketch_xgb.py. The arrays
below are copied from the companion project's results/part04.json (geometry and
multiple_imputation), so every dot and every interval is a computed one.
"""
from gen_sketch import (BLUE, GHOST_2, GREEN, INK, INK_2, PURPLE, RED,
                        hand, hatch, stroke_g)
from gen_sketch_xgb import arrow, box, open_svg

LOG_MIN = [2.81, 1.92, 2.02, 3.11, 1.89, 3.21, 1.78, 2.32, 2.51, 2.17, 3.1, 2.7, 2.63, 2.35, 4.25, 3.03,
    2.88, 2.22, 2.37, 2.18, 2.38, 0.92, 1.93, 1.07, 1.42, 2.37, 1.27, 2.32, 3.59, 2.59, 2.73, 2.1, 2.4,
    1.72, 2.96, 3.4, 2.47, 1.75, 2.8, 1.32, 2.34, 0.98, 2.82, 2.18, 3.5, 1.62, 2.56, 2.8, 3.08, 3.23, 3.15,
    1.6, 2.99, 3.04, 1.99, 2.36, 2.77, 2.75, 3.21, 1.75, 2.2, 1.32, 2.8, 3.62, 2.34, 2.9, 1.67, 1.91, 1.82,
    3.26, 2.1, 1.34, 2.52, 2.4, 2.82, 1.47, 2.4, 2.9, 2.78, 1.68, 3.23, 2.42, 2.34, 2.95, 2.07, 1.99, 3.05,
    1.29, 2.69, 3.9, 2.62, 1.42, 2.2, 2.26, 2.39, 3.16, 1.76, 2.16, 1.98, 3.68, 1.45, 2.26, 2.87, 3.62,
    4.11, 1.5, 2.53, 2.61, 2.79, 1.5, 2.37, 3.61, 3.07, 2.39, 2.83, 2.31, 1.85, 3.64, 2.57, 2.37, 2.51,
    3.11, 2.28, 2.4, 2.17, 2.75, 1.92, 3.23, 3.6, 2.78, 2.42, 2.4, 2.46, 2.37, 1.38, 2.71, 3.27, 2.15, 3.47,
    1.77]
GONE = [0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1, 1, 0, 0, 0, 1,
    0, 1, 1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 1, 1, 1, 0, 0, 0, 0, 1, 0, 1, 1, 0, 0, 0, 1, 0, 1, 0, 0,
    1, 1, 1, 0, 0, 1, 1, 0, 1, 0, 0, 0, 1, 1, 0, 1, 1, 1, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 0, 1, 1, 0, 0, 0, 1,
    0, 1, 0, 1, 1, 1, 0, 0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0,
    0, 1]
LOG_MILES = {"truth": [0.8, 0.49, 0.02, 2.05, 0.74, 1.39, 0.21, 0.24, 0.14, 0.21, 0.44, 0.57, 0.47, 0.17,
    2.91, 1.39, 0.59, 0.15, 0.18, 0.53, -0.11, -0.43, -0.22, -0.39, -0.22, 0.6, -0.92, 0.29, 1.68, 0.29,
    0.52, -0.11, 0.86, -0.31, 0.22, 1.98, 0.55, 0.32, 0.96, -0.53, -0.13, -0.76, 1.06, -0.09, 2.79, -0.22,
    0.74, 0.25, 0.15, 1.46, 1.52, 0.03, 1.0, 0.85, 0.51, 0.43, 1.1, 0.92, 2.05, -0.43, 0.7, -0.08, 0.1,
    1.62, 0.52, 0.29, -0.13, 0.32, 0.54, 1.07, 0.64, -0.56, 0.22, 0.69, 0.26, -0.36, 0.2, 0.97, 1.15, 0.34,
    1.41, 1.65, 0.18, 0.89, -0.17, 0.07, 0.82, -0.27, 0.6, 1.8, 1.64, -0.65, -0.87, 0.59, 0.36, 1.25, -0.4,
    0.0, -0.2, 2.34, -0.51, 0.18, 2.13, 2.51, 2.96, -0.01, 0.31, 1.06, 0.88, -0.46, -0.22, 1.81, 0.78,
    -0.08, 0.34, 0.74, -0.51, 0.59, 1.84, -0.24, 0.46, 1.03, 0.5, 0.18, -0.05, 1.89, 0.64, 1.13, 1.78, 0.65,
    0.64, 0.25, -0.43, 0.41, 0.03, 0.05, 1.06, 0.2, 1.72, 0.34], "mean": [0.8, 0.49, 0.02, 2.05, 0.3, 1.39,
    0.21, 0.24, 0.3, 0.21, 0.3, 0.57, 0.47, 0.17, 0.3, 0.3, 0.3, 0.3, 0.18, 0.53, -0.11, -0.43, -0.22,
    -0.39, -0.22, 0.3, -0.92, 0.3, 0.3, 0.29, 0.52, -0.11, 0.3, -0.31, 0.3, 0.3, 0.3, 0.32, 0.3, -0.53,
    -0.13, -0.76, 1.06, -0.09, 2.79, -0.22, 0.3, 0.3, 0.15, 0.3, 0.3, 0.3, 1.0, 0.85, 0.51, 0.43, 0.3, 0.92,
    0.3, 0.3, 0.7, -0.08, 0.1, 0.3, 0.52, 0.3, -0.13, 0.32, 0.3, 0.3, 0.3, -0.56, 0.22, 0.3, 0.3, -0.36,
    0.3, 0.97, 1.15, 0.34, 0.3, 0.3, 0.18, 0.3, 0.3, 0.3, 0.82, -0.27, 0.3, 0.3, 0.3, -0.65, -0.87, 0.59,
    0.3, 0.3, -0.4, 0.3, 0.3, 2.34, -0.51, 0.18, 0.3, 2.51, 0.3, -0.01, 0.3, 0.3, 0.3, -0.46, -0.22, 0.3,
    0.3, -0.08, 0.3, 0.74, -0.51, 0.3, 0.3, -0.24, 0.46, 0.3, 0.3, 0.18, 0.3, 0.3, 0.64, 0.3, 0.3, 0.65,
    0.3, 0.25, -0.43, 0.3, 0.03, 0.3, 1.06, 0.2, 1.72, 0.3], "best_guess": [0.8, 0.49, 0.02, 2.05, -0.01,
    1.39, 0.21, 0.24, 0.55, 0.21, 1.08, 0.57, 0.47, 0.17, 2.12, 1.02, 0.89, 0.29, 0.18, 0.53, -0.11, -0.43,
    -0.22, -0.39, -0.22, 0.42, -0.92, 0.38, 1.53, 0.29, 0.52, -0.11, 0.45, -0.31, 0.96, 1.35, 0.51, 0.32,
    0.81, -0.53, -0.13, -0.76, 1.06, -0.09, 2.79, -0.22, 0.59, 0.82, 0.15, 1.2, 1.13, -0.28, 1.0, 0.85,
    0.51, 0.43, 0.78, 0.92, 1.18, -0.14, 0.7, -0.08, 0.1, 1.56, 0.52, 0.9, -0.13, 0.32, -0.07, 1.23, 0.18,
    -0.56, 0.22, 0.45, 0.83, -0.36, 0.45, 0.97, 1.15, 0.34, 1.21, 0.47, 0.18, 0.95, 0.15, 0.08, 0.82, -0.27,
    0.72, 1.81, 0.65, -0.65, -0.87, 0.59, 0.44, 1.14, -0.4, 0.23, 0.07, 2.34, -0.51, 0.18, 0.88, 2.51, 2.0,
    -0.01, 0.56, 0.64, 0.8, -0.46, -0.22, 1.54, 1.06, -0.08, 0.84, 0.74, -0.51, 1.58, 0.6, -0.24, 0.46,
    1.09, 0.34, 0.18, 0.24, 0.77, 0.64, 1.2, 1.54, 0.65, 0.47, 0.25, -0.43, 0.42, 0.03, 0.73, 1.06, 0.2,
    1.72, -0.12], "random_draw": [0.8, 0.49, 0.02, 2.05, 0.61, 1.39, 0.21, 0.24, 0.97, 0.21, 1.9, 0.57,
    0.47, 0.17, 2.77, 0.23, 0.48, 0.17, 0.18, 0.53, -0.11, -0.43, -0.22, -0.39, -0.22, 1.14, -0.92, 0.15,
    1.09, 0.29, 0.52, -0.11, 0.98, -0.31, 0.9, 1.94, 0.08, 0.32, 0.99, -0.53, -0.13, -0.76, 1.06, -0.09,
    2.79, -0.22, 0.53, 0.19, 0.15, 1.43, 0.83, -1.05, 1.0, 0.85, 0.51, 0.43, 0.1, 0.92, 0.5, 0.44, 0.7,
    -0.08, 0.1, 1.85, 0.52, 1.46, -0.13, 0.32, 0.12, 1.27, -0.04, -0.56, 0.22, 1.7, 0.67, -0.36, 0.42, 0.97,
    1.15, 0.34, 1.07, 1.36, 0.18, 0.53, -0.04, 0.28, 0.82, -0.27, 0.05, 1.94, 0.62, -0.65, -0.87, 0.59,
    0.19, 0.82, -0.4, 0.25, -0.08, 2.34, -0.51, 0.18, 0.83, 2.51, 1.81, -0.01, 1.39, 0.16, 0.23, -0.46,
    -0.22, 1.36, 1.16, -0.08, 1.02, 0.74, -0.51, 1.46, 1.99, -0.24, 0.46, 0.92, 0.6, 0.18, 0.4, 1.15, 0.64,
    2.08, 2.09, 0.65, 0.78, 0.25, -0.43, 0.65, 0.03, 0.55, 1.06, 0.2, 1.72, -0.57]}
INTERVALS = {"once": [[0.697, 0.777], [0.691, 0.771], [0.695, 0.77], [0.672, 0.74], [0.68, 0.744], [0.669,
    0.729], [0.73, 0.805], [0.718, 0.79], [0.678, 0.755], [0.682, 0.755], [0.684, 0.758], [0.687, 0.757],
    [0.678, 0.747], [0.699, 0.762], [0.72, 0.783], [0.662, 0.728], [0.678, 0.748], [0.689, 0.77], [0.714,
    0.787], [0.66, 0.734], [0.687, 0.744], [0.692, 0.786], [0.716, 0.788], [0.724, 0.798], [0.664, 0.735]],
    "draw": [[0.611, 0.686], [0.607, 0.683], [0.613, 0.683], [0.595, 0.665], [0.617, 0.679], [0.601, 0.662],
    [0.651, 0.726], [0.632, 0.702], [0.58, 0.657], [0.599, 0.671], [0.607, 0.678], [0.604, 0.673], [0.594,
    0.664], [0.627, 0.692], [0.647, 0.712], [0.582, 0.645], [0.602, 0.673], [0.602, 0.676], [0.626, 0.696],
    [0.576, 0.647], [0.614, 0.675], [0.6, 0.681], [0.629, 0.698], [0.632, 0.706], [0.581, 0.647]], "multi":
    [[0.606, 0.688], [0.602, 0.684], [0.612, 0.69], [0.588, 0.66], [0.615, 0.682], [0.597, 0.665], [0.644,
    0.726], [0.629, 0.707], [0.578, 0.662], [0.588, 0.667], [0.6, 0.677], [0.599, 0.68], [0.589, 0.661],
    [0.623, 0.692], [0.642, 0.714], [0.582, 0.656], [0.596, 0.67], [0.601, 0.684], [0.625, 0.707], [0.572,
    0.649], [0.609, 0.676], [0.597, 0.684], [0.631, 0.709], [0.629, 0.708], [0.58, 0.653]]}

# =========================================================================
#  Figure 1 -- the two lines you must not cross: the split, and pickup time
# =========================================================================
def split_figure():
    uid, W, H = "ds04a", 880, 800
    s = open_svg(uid, W, H, "The two lines that stop leakage: the split by month and the moment of pickup",
                 "Two timelines, one above the other. The top one is the calendar. January, February and "
                 "March 2024 sit in a green box marked train, where every number is learned; April sits in "
                 "a blue box marked validation, used to compare ideas; May sits in a purple box marked "
                 "test, opened once. A green arrow carries learned numbers such as medians, scales and "
                 "category codes from train to the later boxes; a crossed-out red arrow shows that nothing "
                 "may travel back. The bottom timeline is one trip. Left of a dashed line at pickup are "
                 "the facts already known: zones, hour, weekday and the route's past trips. Right of it, in "
                 "red, are the facts that do not exist yet: metered distance, fare, tip and payment. Four "
                 "bars give the April error in minutes: 4.05 with honest columns, 3.65 after adding the "
                 "tip, 3.32 after adding the distance and 2.06 after adding the fare.")
    # -- the calendar ----------------------------------------------------------
    s.append(hand(40, 48, "1. The calendar line", INK, 28))
    y0, h = 128, 84
    s.append(box(uid, 40, y0, 390, h, GREEN, 2.2))
    for i, m in enumerate(("Jan", "Feb", "Mar")):
        s.append(hand(105 + 130 * i, y0 + 36, m, GREEN, 24, "middle"))
    s.append(hand(235, y0 + 66, "train: learn every number here", GREEN, 21, "middle", 500))
    s.append(box(uid, 480, y0, 170, h, BLUE, 2.2))
    s.append(hand(565, y0 + 36, "Apr", BLUE, 24, "middle"))
    s.append(hand(565, y0 + 66, "validation", BLUE, 21, "middle", 500))
    s.append(box(uid, 700, y0, 140, h, PURPLE, 2.2))
    s.append(hand(770, y0 + 36, "May", PURPLE, 24, "middle"))
    s.append(hand(770, y0 + 66, "test, once", PURPLE, 21, "middle", 500))
    s.append(arrow(uid, f"M 330,{y0-6} C 380,88 510,88 556,{y0-8}", GREEN, "g", 2.0))
    s.append(arrow(uid, f"M 330,{y0-6} C 420,62 690,62 764,{y0-8}", GREEN, "g", 2.0))
    s.append(hand(806, 68, "medians, scales, codes", GREEN, 21, "end"))
    s.append(arrow(uid, f"M 768,{y0+h+8} C 690,262 380,262 262,{y0+h+10}", RED, "r", 2.0))
    s.append(stroke_g(uid, '<path d="M 500,234 L 526,264"/><path d="M 526,234 L 500,264"/>', RED, 3.0))
    s.append(hand(513, 290, "nothing travels back", RED, 21, "middle"))

    s.append(stroke_g(uid, '<path d="M 40,316 L 840,316"/>', "#cfc5aa", 1.2, "pen2", 0.9))

    # -- one trip --------------------------------------------------------------
    s.append(hand(40, 358, "2. The pickup line, inside every single trip", INK, 28))
    AX, PX = 470, 400
    s.append(stroke_g(uid, f'<path d="M 50,{AX} L 836,{AX}" marker-end="url(#{uid}-ai)"/>', INK, 2.0))
    s.append(stroke_g(uid, f'<path d="M {PX},392 L {PX},520"/>', INK, 2.6, "pen", 1, "10 8"))
    s.append(hand(PX, 546, "pickup: you predict now", INK, 22, "middle"))
    s.append(hand(PX - 24, 414, "known", GREEN, 25, "end"))
    s.append(hand(PX - 24, 446, "zones, hour, weekday, past trips", GREEN, 21, "end", 500))
    s.append(hand(PX + 24, 414, "does not exist yet", RED, 25))
    s.append(hand(PX + 24, 446, "metered distance, fare, tip, payment type", RED, 21, "start", 500))
    s.append(hand(836, 500, "drop-off", INK_2, 20, "end", 500))

    # -- what the leak does to the score ---------------------------------------
    s.append(hand(40, 594, "April error, in minutes, as you let the future in", INK, 23))
    X0, SC = 210, 118
    for i, (name, v, c) in enumerate((("honest columns", 4.05, GREEN), ("+ tip", 3.65, RED),
                                      ("+ distance", 3.32, RED), ("+ fare", 2.06, RED))):
        y = 616 + 42 * i
        w = v * SC
        s.append(hand(X0 - 16, y + 22, name, c, 21, "end"))
        s.append(f'<clipPath id="{uid}-b{i}"><rect x="{X0}" y="{y}" width="{w:.1f}" height="28"/></clipPath>'
                 f'<g clip-path="url(#{uid}-b{i})">' + hatch(uid, X0 - 8, y - 6, X0 + w + 8, y + 34, 8, c, 1.2, 0.6)
                 + "</g>")
        s.append(stroke_g(uid, f'<path d="M {X0},{y} L {X0+w:.1f},{y} L {X0+w:.1f},{y+28} L {X0},{y+28} Z"/>', c, 1.8))
        s.append(hand(X0 + w + 14, y + 23, f"{v:.2f}", c, 23))
    s.append(hand(842, 714, "better scores,", RED, 20, "end"))
    s.append(hand(842, 738, "useless model", RED, 20, "end"))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 2 -- which way to treat a gap
# =========================================================================
def decision_figure():
    uid, W, H = "ds04b", 880, 926
    s = open_svg(uid, W, H, "Deciding what to do with a missing value, one question at a time",
                 "A path of four questions running down the left side, each with a yes branch to the "
                 "right. One: does the gap itself mean something, such as none or not applicable? Yes: "
                 "write that meaning in, as zero or a none category, plus a flag. Two: do you need the "
                 "coefficients and their p-values, not just predictions? Yes: multiple imputation, with the "
                 "outcome in the imputation model. Three: does the model read missing values itself, as "
                 "LightGBM, XGBoost and CatBoost do? Yes: leave the gap alone. Four, reached by linear, "
                 "logistic, SVM, k nearest neighbours and neural networks: can other columns predict the "
                 "missing one? Yes: group median or iterative imputation, plus a flag. No: the median for "
                 "numbers, a missing level for categories, plus a flag. A blue strip at the bottom applies "
                 "to every branch: learn the filling from training rows only, and watch the missing share "
                 "every month.")
    QX, QW, AX, AW = 40, 370, 508, 332

    def question(y, n, lines):
        s.append(box(uid, QX, y, QW, 104, INK, 2.0))
        s.append(hand(QX + 20, y + 40, n, PURPLE, 30))
        for i, t in enumerate(lines):
            s.append(hand(QX + 52, y + 38 + 27 * i, t, INK if i < 2 else INK_2, 23 if i < 2 else 19,
                          weight=600 if i < 2 else 500))

    def answer(y, head, lines, h=104):
        s.append(box(uid, AX, y, AW, h, GREEN, 2.0))
        s.append(hand(AX + 18, y + 34, head, GREEN, 25))
        for i, t in enumerate(lines):
            s.append(hand(AX + 18, y + 61 + 25 * i, t, INK, 20, weight=500))

    def yes(y):
        s.append(arrow(uid, f"M {QX+QW+8},{y+52} L {AX-10},{y+52}", GREEN, "g", 2.0))
        s.append(hand((QX + QW + AX) / 2 - 2, y + 40, "yes", GREEN, 22, "middle"))

    def no(y):
        s.append(arrow(uid, f"M 225,{y+110} L 225,{y+150}", INK, "i", 2.0))
        s.append(hand(240, y + 138, "no", INK_2, 22))

    s.append(hand(40, 46, "A value is missing. First find out why.", INK, 29))
    ys = [70, 228, 386, 544]
    question(ys[0], "1", ["Does the gap itself mean", "something?", "none, never asked, not applicable"])
    answer(ys[0], "Write the meaning in", ["0 or a “none” level,", "plus a flag column"])
    question(ys[1], "2", ["Do you need coefficients", "and p-values?", "explaining, not only predicting"])
    answer(ys[1], "Multiple imputation", ["outcome included, m = 20 or more,", "pool with Rubin’s rules"])
    question(ys[2], "3", ["Does the model read", "gaps by itself?", "LightGBM, XGBoost, CatBoost"])
    answer(ys[2], "Leave the gap alone", ["the tree learns which side", "missing rows belong on"])
    question(ys[3], "4", ["Can other columns", "predict this one?", "linear, logistic, SVM, kNN, nets"])
    answer(ys[3], "Group median or iterative", ["learned from related columns,", "plus a flag"])
    for y in ys:
        yes(y)
    for y in ys[:3]:
        no(y)
    y = 702
    s.append(arrow(uid, "M 225,654 L 225,692", INK, "i", 2.0))
    s.append(hand(240, 681, "no", INK_2, 22))
    s.append(box(uid, QX, y, 800, 74, GREEN, 2.0))
    s.append(hand(QX + 20, y + 32, "Median, plus a flag", GREEN, 25))
    s.append(hand(QX + 20, y + 58, "for a category, make “missing” a level of its own", INK, 20, weight=500))
    s.append(stroke_g(uid, '<path d="M 40,806 L 840,806"/>', BLUE, 1.6, "pen2", 0.9, "9 8"))
    s.append(hand(440, 842, "On every branch: learn the filling from training rows only, save it with the model,",
                  BLUE, 22, "middle"))
    s.append(hand(440, 872, "and chart the missing share every month. When the reason for the gaps changes,", BLUE, 22,
                  "middle"))
    s.append(hand(440, 902, "the filling and the flag stop meaning what the model learned.", BLUE, 22, "middle"))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 3 -- what the filled values look like
# =========================================================================
def geometry_figure():
    uid, W, H = "ds04c", 880, 800
    s = open_svg(uid, W, H, "The same 140 taxi trips with missing distances filled three ways",
                 "Four scatter plots of the same 140 trips, trip time across and distance up, both on a log "
                 "scale. Grey dots are trips whose distance was kept, red dots are the ones hidden, "
                 "mostly long trips. Panel one shows the truth: the red dots form a rising cloud, with "
                 "correlation 0.81 across all trips. Panel two fills with the mean: the red dots lie on one "
                 "flat line and the correlation drops to 0.58. Panel three fills with the best guess from "
                 "a regression on trip time: the red dots lie on one rising line with no scatter, and the "
                 "correlation is inflated to 0.88. Panel four adds random scatter around that best guess: "
                 "the red dots form a cloud again and the correlation is 0.80, close to the truth.")
    ylo, yhi = -1.75, 3.2          # log miles
    xlo, xhi = min(LOG_MIN) - 0.1, max(LOG_MIN) + 0.1
    panels = (("truth", "The truth", "nothing missing", INK, "r = 0.81"),
              ("mean", "Fill with the mean", "a flat shelf: the link fades", INK, "r = 0.58"),
              ("best_guess", "Fill with the best guess", "a perfect line: too tidy", INK, "r = 0.88"),
              ("random_draw", "Best guess + random scatter", "looks like data again", INK, "r = 0.80"))
    for i, (k, title, note, c, r) in enumerate(panels):
        ox, oy = 30 + (i % 2) * 430, 16 + (i // 2) * 376
        L, R, T, B = ox + 30, ox + 372, oy + 80, oy + 322
        s.append(hand(ox + 8, oy + 34, title, c, 26))
        s.append(hand(ox + 8, oy + 60, note, INK_2, 20, weight=500))
        s.append(hand(R, oy + 60, r, BLUE, 25, "end"))
        s.append(stroke_g(uid, f'<path d="M {L},{B} L {R+8},{B}" marker-end="url(#{uid}-ai)"/>'
                               f'<path d="M {L},{B} L {L},{T}" marker-end="url(#{uid}-ai)"/>', INK, 1.7))
        s.append(hand((L + R) / 2, B + 24, "trip time", INK_2, 19, "middle", 500))
        s.append(f'<g transform="rotate(-90 {ox+18} {(T+B)/2})">'
                 + hand(ox + 18, (T + B) / 2, "distance", INK_2, 19, "middle", 500) + "</g>")
        for want in (0, 1):
            for x, y, g in zip(LOG_MIN, LOG_MILES[k], GONE):
                if g == want:
                    px = L + 10 + (R - L - 20) * (x - xlo) / (xhi - xlo)
                    py = B - 8 - (B - T - 14) * (y - ylo) / (yhi - ylo)
                    s.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{4.4 if g else 3.6}" '
                             f'fill="{RED if g else GHOST_2}" opacity="{0.78 if g else 0.6}"/>')
    s.append(f'<circle cx="196" cy="772" r="5" fill="{GHOST_2}" opacity="0.8"/>')
    s.append(hand(210, 779, "distance kept", GHOST_2, 21))
    s.append(f'<circle cx="376" cy="772" r="5.4" fill="{RED}" opacity="0.85"/>')
    s.append(hand(390, 779, "distance hidden, then filled in", RED, 21))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 4 -- intervals that do and do not cover the truth
# =========================================================================
def coverage_figure():
    uid, W, H = "ds04d", 880, 560
    truth = 0.6493
    s = open_svg(uid, W, H, "How often the 95% interval contains the true answer, for three ways of filling",
                 "Three panels, each with 25 horizontal lines. Every line is a 95 percent interval for the "
                 "same slope, from a new simulated sample of 500 trips with about 40 percent of distances "
                 "missing. A dashed vertical line marks the true slope, 0.65. Red intervals miss it, green "
                 "ones contain it. Filling once with the best guess: every interval drawn sits to the "
                 "right of the truth and is red; over 500 samples only 1 percent contain it. Filling once "
                 "with a random draw: the intervals are centred correctly but too short, and 88 percent "
                 "contain it. Multiple imputation: the intervals are slightly longer and 94 percent contain "
                 "it, close to the promised 95.")
    lo, hi, PW = 0.54, 0.82, 246
    for i, (k, t1, t2, pct) in enumerate((("once", "Best guess, once", "wrong place, sure of it", "1%"),
                                          ("draw", "Random draw, once", "right place, too short", "88%"),
                                          ("multi", "20 draws, pooled", "right place, right width", "94%"))):
        L = 36 + i * 281
        X = lambda v: L + PW * (v - lo) / (hi - lo)
        s.append(hand(L, 42, t1, INK, 26))
        s.append(hand(L, 68, t2, INK_2, 20, weight=500))
        s.append(stroke_g(uid, f'<path d="M {X(truth):.1f},88 L {X(truth):.1f},452"/>', PURPLE, 2.0, "pen2", 1, "8 6"))
        for j, (a, b) in enumerate(INTERVALS[k]):
            y = 100 + 14 * j
            c = GREEN if a <= truth <= b else RED
            s.append(stroke_g(uid, f'<path d="M {X(a):.1f},{y} L {X(b):.1f},{y}"/>', c, 2.6, "pen2", 0.9))
        s.append(hand(X(truth), 474, "truth", PURPLE, 20, "middle"))
        s.append(hand(L, 512, pct, BLUE, 34))
        s.append(hand(L + 62, 510, "contain the truth", BLUE, 20, weight=500))
    s.append(hand(440, 543, "each line is one “95%” interval; the percentages are over 500 repeats", INK_2, 20,
                  "middle", 500))
    s.append("</svg>")
    return "".join(s)


HEADER = """{%- comment -%}
  Hand-drawn sketch for Part 4 of the data science pipeline series. GENERATED by
  tools/gen_sketch_ds04.py: change the generator and re-run it, not this file:

      python3 tools/gen_sketch_ds04.py _includes
{%- endcomment -%}
"""

if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    for name, fn in (("split", split_figure), ("missing-path", decision_figure),
                     ("filled", geometry_figure), ("coverage", coverage_figure)):
        with open(f"{out}/diagram-ds04-{name}.html", "w", encoding="utf-8") as f:
            f.write(HEADER + fn() + "\n")
    print("wrote includes to", out)
