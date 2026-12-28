#!/usr/bin/env python3
"""
Generates the four hand-drawn sketches for Part 7 (classification).

    python3 tools/gen_sketch_ds07.py _includes

Pens, paper and wobble come from gen_sketch.py and gen_sketch_xgb.py. Every
number below was copied from results/part07.json in the companion project
(parts/part07_logit.py and parts/part07_metrics.py write it).
"""
from gen_sketch import (BLUE, GHOST_2, GREEN, INK, INK_2, PURPLE, RED, hand,
                        polyline, stroke_g)
from gen_sketch_xgb import arrow, box, open_svg

# metrics.april["0.18"], per 1,000 trips
TP, FP, FN, TN = 53, 53, 48, 846

# logit.logit_by_hour_weekday / _weekend, and the straight line fitted to weekdays
WEEKDAY = [-3.05, -3.03, -3.03, -3.04, -2.85, -2.89, -2.48, -2.34, -2.41, -2.20, -2.04, -1.96,
           -2.05, -2.13, -1.94, -1.83, -1.86, -2.12, -2.82, -3.43, -3.55, -3.43, -3.41, -3.18]
WEEKEND = [-3.18, -3.32, -3.43, -3.66, -3.19, -3.22, -3.09, -3.41, -3.54, -3.68, -3.65, -3.54,
           -3.15, -2.82, -2.63, -2.52, -2.51, -2.46, -2.54, -2.66, -2.87, -3.34, -2.98, -3.18]
LINE = (-1.831, -0.0399)

# metrics.cost: every third point of the grid from 0.01, 16-30 April, Platt-scaled LightGBM
COST = [784.9, 452.3, 345.0, 310.2, 298.5, 292.9, 291.1, 296.9, 301.1, 309.6, 318.4, 326.0,
        334.8, 343.0, 350.8, 357.2, 364.5, 372.6, 379.2, 386.1, 391.2]
AT_THEORY, AT_HALF, NEVER, ALWAYS = 292, 368, 509, 898

# metrics.calibration, 16-30 April, ten equal groups: (mean prediction, share late)
RAW = [(.005, .004), (.009, .009), (.013, .013), (.018, .028), (.025, .036), (.035, .052),
       (.049, .075), (.075, .114), (.137, .183), (.436, .504)]
WEIGHTED = [(.048, .004), (.084, .010), (.121, .012), (.169, .027), (.228, .033), (.295, .050),
            (.380, .077), (.494, .118), (.650, .179), (.862, .507)]
REPAIRED = [(.005, .004), (.010, .010), (.015, .012), (.022, .027), (.033, .033), (.047, .050),
            (.070, .077), (.110, .118), (.201, .179), (.523, .507)]


def dots(uid, pts, color, r=5):
    return "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}"/>' for x, y in pts)


def line(uid, d, color, width=2.4, dash=None, f="pen", opacity=1.0):
    return stroke_g(uid, f'<path d="{d}"/>', color, width, f, opacity, dash)


# ---------------------------------------------------------------- confusion
def confusion_figure():
    uid, W, H = "ds07a", 880, 640
    X, Y, CW, RH = 170, 150, 200, 116
    s = open_svg(uid, W, H, "The confusion matrix, and the direction each metric reads it",
                 f"One thousand April taxi trips, flagged as late when the predicted probability is at "
                 f"least 0.18. Rows are what happened, columns are what the model said. Of the trips "
                 f"that were late, {TP} were flagged (true positives) and {FN} were missed (false "
                 f"negatives). Of the trips that were on time, {FP} were flagged (false positives) and "
                 f"{TN} were left alone (true negatives). Reading along the late row gives recall, 0.52. "
                 f"Reading along the on-time row gives specificity, 0.94. Reading down the flagged "
                 f"column gives precision, 0.50. Reading down the not-flagged column gives negative "
                 f"predictive value, 0.95. The diagonal gives accuracy, 0.90, and most of it is the "
                 f"single true-negative cell.")
    s.append(hand(40, 50, "1,000 April trips, flagged when p is 0.18 or more", INK, 28))
    s.append(hand(X + CW / 2, 108, "model says: late", PURPLE, 23, "middle"))
    s.append(hand(X + 1.5 * CW, 108, "model says: on time", PURPLE, 23, "middle"))
    s.append(hand(X + CW / 2, 134, "(flagged)", INK_2, 18, "middle", 500))
    s.append(hand(X + 1.5 * CW, 134, "(not flagged)", INK_2, 18, "middle", 500))
    s.append(hand(X - 18, Y + 52, "it was late", INK, 23, "end"))
    s.append(hand(X - 18, Y + RH + 52, "it was", INK, 23, "end"))
    s.append(hand(X - 18, Y + RH + 78, "on time", INK, 23, "end"))
    cells = [(0, 0, TP, "caught", "TP", GREEN), (1, 0, FN, "missed", "FN", RED),
             (0, 1, FP, "false alarm", "FP", RED), (1, 1, TN, "rightly left alone", "TN", GREEN)]
    for cx, cy, n, word, code, col in cells:
        x, y = X + cx * CW, Y + cy * RH
        s.append(box(uid, x + 4, y + 4, CW - 8, RH - 8, col, 2.0))
        s.append(hand(x + 24, y + 58, str(n), col, 40, weight=700))
        s.append(hand(x + CW - 24, y + 42, code, col, 22, "end"))
        s.append(hand(x + 24, y + 92, word, INK_2, 20, weight=500))
    # rows: to the right
    RX = X + 2 * CW
    for r, (name, frac, val) in enumerate([("recall", f"{TP} / ({TP} + {FN})", "0.52"),
                                            ("specificity", f"{TN} / ({TN} + {FP})", "0.94")]):
        y = Y + r * RH + RH / 2
        s.append(arrow(uid, f"M {RX + 8},{y} L {RX + 50},{y}", BLUE, "b", 2.0))
        s.append(hand(RX + 62, y - 6, f"{name} = {val}", BLUE, 26))
        s.append(hand(RX + 62, y + 22, frac, INK_2, 20, weight=500))
    # columns: downwards
    by = Y + 2 * RH
    for c, (name, frac, val) in enumerate([("precision", f"{TP} / ({TP} + {FP})", "0.50"),
                                            ("NPV", f"{TN} / ({TN} + {FN})", "0.95")]):
        x = X + (c + 0.5) * CW
        s.append(arrow(uid, f"M {x},{by + 8} L {x},{by + 44}", BLUE, "b", 2.0))
        s.append(hand(x, by + 74, f"{name} = {val}", BLUE, 26, "middle"))
        s.append(hand(x, by + 102, frac, INK_2, 20, "middle", 500))
    s.append(hand(RX + 62, by + 62, "rows: of what happened,", INK_2, 20, weight=500))
    s.append(hand(RX + 62, by + 86, "how much did we get?", INK_2, 20, weight=500))
    s.append(hand(40, by + 62, "columns: of", INK_2, 20, weight=500))
    s.append(hand(40, by + 86, "what we said,", INK_2, 20, weight=500))
    s.append(hand(40, by + 110, "how much held?", INK_2, 20, weight=500))
    s.append(line(uid, f"M 60,{H - 118} L {W - 60},{H - 118}", "#cfc5aa", 1.2, f="pen2"))
    s.append(hand(40, H - 76, f"accuracy = the green diagonal = ({TP} + {TN}) / 1,000 = 0.90", INK, 25))
    s.append(hand(40, H - 42, "Say “on time” to everyone and you also get 0.90: the big green cell does all the work.",
                  RED, 22))
    s.append("</svg>")
    return "".join(s)


# ---------------------------------------------------------------- log-odds
def logit_figure():
    uid, W, H = "ds07b", 880, 590
    X0, X1, Y0, Y1 = 110, 800, 470, 100
    fx = lambda h: X0 + (X1 - X0) * h / 23
    fy = lambda z: Y0 - (Y0 - Y1) * (z + 3.9) / 2.3
    s = open_svg(uid, W, H, "Log-odds of a late trip by pickup hour, against the straight line a model would fit",
                 "The horizontal axis is the pickup hour, 0 to 23. The vertical axis is the log-odds "
                 "that a trip runs late, with the matching probability written beside it. Weekday dots "
                 "sit near minus 3.0 at night, climb through the morning to about minus 1.8 at 3 and 4 "
                 "in the afternoon, then drop steeply to about minus 3.5 by 8 in the evening. Weekend "
                 "dots stay low until late morning and peak around 5 in the afternoon at about minus "
                 "2.5. A dashed red straight line, the best line for weekdays, slopes gently down "
                 "from minus 1.8 to minus 2.7, missing nearly every dot.")
    s.append(hand(40, 48, "Is “hour” a straight line in the log-odds? No.", INK, 28))
    s.append(line(uid, f"M {X0},{Y1 - 14} L {X0},{Y0} L {X1 + 14},{Y0}", INK, 1.8))
    for z, pct in ((-3.5, "2.9%"), (-3.0, "4.7%"), (-2.5, "7.6%"), (-2.0, "11.9%")):
        s.append(line(uid, f"M {X0 - 6},{fy(z)} L {X0 + 4},{fy(z)}", INK, 1.6, f="pen2"))
        s.append(hand(X0 - 14, fy(z) + 6, f"{z:.1f}".replace("-", "−"), INK, 20, "end"))
        s.append(hand(X0 - 58, fy(z) + 6, pct, INK_2, 18, "end", 500))
    s.append(hand(20, 84, "chance", INK_2, 18, weight=500))
    s.append(hand(72, 84, "log-odds", INK, 19))
    for h in range(0, 24, 3):
        s.append(line(uid, f"M {fx(h)},{Y0 - 4} L {fx(h)},{Y0 + 6}", INK, 1.6, f="pen2"))
        s.append(hand(fx(h), Y0 + 28, f"{h:02d}", INK, 20, "middle"))
    s.append(hand((X0 + X1) / 2, Y0 + 58, "pickup hour (training trips, January to March 2024)", INK, 21, "middle"))
    s.append(line(uid, f"M {fx(0)},{fy(LINE[0])} L {fx(23)},{fy(LINE[0] + 23 * LINE[1])}", RED, 2.4, "11 8"))
    wd = [(fx(h), fy(z)) for h, z in enumerate(WEEKDAY)]
    we = [(fx(h), fy(z)) for h, z in enumerate(WEEKEND)]
    s.append(line(uid, polyline(wd), PURPLE, 2.6))
    s.append(line(uid, polyline(we), GREEN, 2.2, opacity=0.85))
    s.append(dots(uid, wd, PURPLE) + dots(uid, we, GREEN, 4.5))
    s.append(hand(fx(16.6), fy(-1.72), "weekdays", PURPLE, 24))
    s.append(hand(fx(13.3), fy(-3.2), "weekends", GREEN, 24))
    s.append(hand(fx(0.3), fy(-1.67), "the straight line a plain model fits to weekdays", RED, 21))
    s.append(hand(W / 2, H - 22, "too high at night, too low mid-afternoon: give hour a curve, one for each kind of day",
                  BLUE, 22, "middle"))
    s.append("</svg>")
    return "".join(s)


# ---------------------------------------------------------------- cost curve
def cost_figure():
    uid, W, H = "ds07c", 880, 580
    X0, X1, Y0, Y1 = 110, 830, 450, 110
    fx = lambda c: X0 + (X1 - X0) * c / 0.62
    fy = lambda v: Y0 - (Y0 - Y1) * (v - 240) / 360
    s = open_svg(uid, W, H, "What each threshold costs, when a missed late trip is five times as bad as a false alarm",
                 f"A curve of cost per thousand trips against the threshold. Cost falls steeply as the "
                 f"threshold rises from zero, reaches a flat bottom of about 291 between 0.15 and 0.20, "
                 f"then climbs steadily. A green line at one sixth, the threshold the cost formula "
                 f"gives, meets the curve at {AT_THEORY}. A red line at 0.5 meets it at {AT_HALF}. A "
                 f"dashed pencil line at {NEVER} is the cost of never flagging anything. Flagging "
                 f"everything costs {ALWAYS}, above the top of the sheet.")
    s.append(hand(40, 48, "Cost per 1,000 trips at every threshold", INK, 28))
    s.append(hand(40, 78, "example prices: false alarm = 1, missed late trip = 5", INK_2, 21, weight=500))
    s.append(line(uid, f"M {X0},{Y1 - 8} L {X0},{Y0} L {X1 + 12},{Y0}", INK, 1.8))
    for v in (300, 400, 500, 600):
        s.append(line(uid, f"M {X0 - 6},{fy(v)} L {X0 + 4},{fy(v)}", INK, 1.6, f="pen2"))
        s.append(hand(X0 - 14, fy(v) + 6, str(v), INK, 20, "end"))
    for c in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6):
        s.append(line(uid, f"M {fx(c)},{Y0 - 4} L {fx(c)},{Y0 + 6}", INK, 1.6, f="pen2"))
        s.append(hand(fx(c), Y0 + 30, f"{c:.1f}", INK, 20, "middle"))
    s.append(hand((X0 + X1) / 2, Y0 + 62, "flag a trip when its predicted chance of being late is at least…", INK, 21,
                  "middle"))
    s.append(line(uid, f"M {X0},{fy(NEVER)} L {X1},{fy(NEVER)}", GHOST_2, 1.8, "8 7"))
    s.append(hand(X1, fy(NEVER) - 12, f"never flag anyone: {NEVER}", GHOST_2, 21, "end"))
    pts = [(0.01 + 0.03 * i, v) for i, v in enumerate(COST)]
    # the first segment starts above the sheet: cut it where it crosses 600
    (c0, v0), (c1, v1) = pts[0], pts[1]
    start = (c0 + (c1 - c0) * (v0 - 600) / (v0 - v1), 600)
    curve = [start] + pts[1:]
    s.append(line(uid, polyline([(fx(c), fy(v)) for c, v in curve]), PURPLE, 3.0))
    s.append(hand(fx(start[0]) + 14, fy(588), f"flag everyone: {ALWAYS}, off the sheet", PURPLE, 20, weight=500))
    for c, v, col in ((1 / 6, AT_THEORY, GREEN), (0.5, AT_HALF, RED)):
        s.append(line(uid, f"M {fx(c)},{Y0} L {fx(c)},{fy(v) + 9}", col, 2.2, "7 6"))
        s.append(dots(uid, [(fx(c), fy(v))], col, 7))
    s.append(hand(fx(1 / 6) + 6, fy(AT_THEORY) - 104, "the formula’s cut, 1 / (1 + 5) = 0.17", GREEN, 22))
    s.append(hand(fx(1 / 6) + 6, fy(AT_THEORY) - 78, f"costs {AT_THEORY}; the lowest point is 291", GREEN, 20, weight=500))
    s.append(hand(fx(0.5), fy(AT_HALF) - 46, "the default, 0.5,", RED, 22, "middle"))
    s.append(hand(fx(0.5), fy(AT_HALF) - 20, f"costs {AT_HALF}", RED, 22, "middle"))
    s.append(hand(W / 2, H - 22, "the bottom is flat: being roughly right about the prices is enough", BLUE, 22, "middle"))
    s.append("</svg>")
    return "".join(s)


# ---------------------------------------------------------------- calibration
def reliability_figure():
    uid, W, H = "ds07d", 880, 640
    X0, X1, Y0, Y1 = 110, 800, 500, 110
    fx = lambda p: X0 + (X1 - X0) * p / 0.9
    fy = lambda q: Y0 - (Y0 - Y1) * q / 0.62
    s = open_svg(uid, W, H, "Predicted probability against what happened, for three versions of one model",
                 "A reliability diagram for late April. The horizontal axis is the average predicted "
                 "chance of being late in each tenth of trips; the vertical axis is the share that were "
                 "late. A dashed pencil diagonal marks perfect honesty. The plain model, in green, "
                 "sits slightly above the diagonal: it says 0.44 for the top tenth and 0.50 were late. "
                 "The class-weighted model, in red, sags far below: it says 0.65 where 0.18 were late, and "
                 "0.86 where 0.51 were late. The same class-weighted model after Platt scaling, in "
                 "purple, lands on the diagonal: it says 0.52 where 0.51 were late.")
    s.append(hand(40, 48, "When the model says 65%, how often is it right?", INK, 28))
    s.append(hand(40, 78, "each dot is a tenth of the trips from 16 to 30 April", INK_2, 21, weight=500))
    s.append(line(uid, f"M {X0},{Y1 - 8} L {X0},{Y0} L {X1 + 14},{Y0}", INK, 1.8))
    for p in (0.2, 0.4, 0.6, 0.8):
        s.append(line(uid, f"M {fx(p)},{Y0 - 4} L {fx(p)},{Y0 + 6}", INK, 1.6, f="pen2"))
        s.append(hand(fx(p), Y0 + 30, f"{p:.1f}", INK, 20, "middle"))
    for q in (0.2, 0.4, 0.6):
        s.append(line(uid, f"M {X0 - 6},{fy(q)} L {X0 + 4},{fy(q)}", INK, 1.6, f="pen2"))
        s.append(hand(X0 - 14, fy(q) + 6, f"{q:.1f}", INK, 20, "end"))
    s.append(hand((X0 + X1) / 2, Y0 + 62, "what the model said (average prediction)", INK, 21, "middle"))
    s.append(f'<g transform="rotate(-90 44 {(Y0 + Y1) / 2})">'
             + hand(44, (Y0 + Y1) / 2, "what happened (share late)", INK, 21, "middle") + "</g>")
    s.append(line(uid, f"M {fx(0)},{fy(0)} L {fx(0.6)},{fy(0.6)}", GHOST_2, 1.8, "8 7"))
    s.append(hand(fx(0.6) + 10, fy(0.6) + 4, "perfectly honest", GHOST_2, 21))
    for pts, col, w in ((WEIGHTED, RED, 2.6), (RAW, GREEN, 2.4), (REPAIRED, PURPLE, 2.6)):
        xy = [(fx(a), fy(b)) for a, b in pts]
        s.append(line(uid, polyline(xy), col, w) + dots(uid, xy, col, 5.5))
    s.append(hand(fx(0.425), fy(0.525), "plain model: a little low", GREEN, 22, "end"))
    s.append(hand(fx(0.545), fy(0.475), "weighted, then", PURPLE, 21))
    s.append(hand(fx(0.545), fy(0.475) + 25, "Platt-scaled", PURPLE, 21))
    s.append(hand(fx(0.90), fy(0.16), "class weights:", RED, 22, "end"))
    s.append(hand(fx(0.90), fy(0.16) + 26, "says 0.65, delivers 0.18", RED, 21, "end", 500))
    s.append(hand(W / 2, H - 22, "all three rank trips almost equally well (AUC 0.858); only the numbers differ", BLUE, 22,
                  "middle"))
    s.append("</svg>")
    return "".join(s)


HEADER = """{%- comment -%}
  Hand-drawn sketch for Part 7 of the data science pipeline series. GENERATED by
  tools/gen_sketch_ds07.py: change the generator and re-run it.

      python3 tools/gen_sketch_ds07.py _includes
{%- endcomment -%}
"""

if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    for name, fn in (("diagram-ds07-confusion", confusion_figure),
                     ("diagram-ds07-logit", logit_figure),
                     ("diagram-ds07-cost", cost_figure),
                     ("diagram-ds07-reliability", reliability_figure)):
        with open(f"{out}/{name}.html", "w", encoding="utf-8") as f:
            f.write(HEADER + fn() + "\n")
    print("wrote includes to", out)
