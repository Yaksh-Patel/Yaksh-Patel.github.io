#!/usr/bin/env python3
"""
Sketches for "Part 5: Feature engineering and selection".

    python3 tools/gen_sketch_ds05.py _includes

Every number is copied from results/part05.json in the companion project
(parts/part05_features.py and parts/part05_selection.py write it).
"""
import math

from gen_sketch import (BLUE, GHOST, GHOST_2, GREEN, INK, INK_2, PURPLE, RED,
                        double_stroke, hand, hatch, polyline, stroke_g)
from gen_sketch_xgb import AMBER, arrow, open_svg

# minutes above the route's usual time, by pickup hour, training months
OVER = [-1.07, -1.09, -1.50, -2.14, -3.19, -3.66, -1.51, 0.61, 1.43, 1.79, 1.91, 2.34,
        2.47, 2.50, 3.20, 3.69, 3.35, 2.90, 1.72, 0.45, -0.40, -0.70, -0.66, -0.87]
LINE = (1.26, 1.37)      # straight-line fit at hour 0 and hour 23
WAVE = [-1.72, -1.93, -1.96, -1.82, -1.51, -1.06, -0.49, 0.15, 0.82, 1.48, 2.09, 2.59,
        2.95, 3.16, 3.19, 3.05, 2.75, 2.29, 1.73, 1.08, 0.41, -0.25, -0.85, -1.35]

# validation MAE by number of features, best first (3 seeds, 60,000 training rows)
KS = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 18, 22, 27, 32]
VALID = [4.961, 4.699, 4.202, 4.025, 3.981, 3.957, 3.945, 3.916, 3.888, 3.887, 3.878, 3.871, 3.871, 3.879, 3.888]


def dot(x, y, color, r=5):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}"/>'


def clock_figure():
    uid, W, H = "ds05a", 880, 700
    s = open_svg(uid, W, H, "Hour of day as a line, as a circle, and what each lets a linear model see",
                 "Three drawings. Top left, the hours 0 to 23 sit on a straight ruler, with 23 and 0 at "
                 "opposite ends, 23 steps apart. Top right, the same hours sit on a clock circle, where 23 and "
                 "0 are neighbours, one step apart; the two coordinates of a point on the circle are its sine "
                 "and cosine. Below, a chart of how many minutes above the route's usual time trips take, by "
                 "pickup hour, in the training months. The real averages fall to minus 3.7 minutes at 5 am and "
                 "rise to plus 3.7 at 3 pm. The straight-line fit on the raw hour is almost flat, near plus 1.3 "
                 "everywhere, so it misses the pattern. The sine and cosine fit is a smooth wave that follows "
                 "the day but misses the sharp early-morning dip.")
    # the ruler
    s.append(hand(40, 48, "hour as a number", RED, 27))
    X0, X1, Y = 50, 440, 150
    ticks = "".join(f'<path d="M {X0 + (X1 - X0) * h / 23:.1f},{Y - 8} L {X0 + (X1 - X0) * h / 23:.1f},{Y + 8}"/>'
                    for h in range(24))
    s.append(stroke_g(uid, f'<path d="M {X0},{Y} L {X1},{Y}"/>' + ticks, INK, 1.8))
    for h in (0, 6, 12, 18, 23):
        s.append(hand(X0 + (X1 - X0) * h / 23, Y + 34, str(h), INK, 22, "middle"))
    s.append(dot(X0, Y, RED, 7) + dot(X1, Y, RED, 7))
    s.append(stroke_g(uid, f'<path d="M {X0},{Y - 20} C {X0 + 70},{Y - 62} {X1 - 70},{Y - 62} {X1},{Y - 20}" '
                           f'marker-start="url(#{uid}-ar)" marker-end="url(#{uid}-ar)"/>', RED, 1.7))
    s.append(hand((X0 + X1) / 2, Y - 60, "11 pm and midnight: 23 steps apart", RED, 21, "middle"))
    s.append(hand(X0, Y + 74, "a linear model gets one slope for all of it", INK_2, 20, weight=500))

    # the clock
    CX, CY, R = 620, 156, 84
    s.append(hand(852, 48, "hour on a circle", GREEN, 27, "end"))
    circ = [(CX + R * math.sin(2 * math.pi * i / 60), CY - R * math.cos(2 * math.pi * i / 60)) for i in range(61)]
    s.append(double_stroke(uid, polyline(circ), INK, 1.8))
    tk = ""
    for h in range(24):
        a = 2 * math.pi * h / 24
        tk += (f'<path d="M {CX + (R - 6) * math.sin(a):.1f},{CY - (R - 6) * math.cos(a):.1f} '
               f'L {CX + (R + 6) * math.sin(a):.1f},{CY - (R + 6) * math.cos(a):.1f}"/>')
    s.append(stroke_g(uid, tk, INK, 1.5))
    for h, dx, dy, anc in ((6, 16, 7, "start"), (12, 0, 30, "middle"), (18, -16, 7, "end")):
        a = 2 * math.pi * h / 24
        s.append(hand(CX + R * math.sin(a) + dx, CY - R * math.cos(a) + dy, str(h), INK, 22, anc))
    for h, dx, t in ((0, 6, "0"), (23, -8, "23")):
        a = 2 * math.pi * h / 24
        x, y = CX + R * math.sin(a), CY - R * math.cos(a)
        s.append(dot(x, y, GREEN, 7))
        s.append(hand(x + dx, y - 14, t, GREEN, 22, "start" if h == 0 else "end"))
    s.append(hand(740, 106, "one step apart", GREEN, 21))
    s.append(hand(740, 190, "sin = across", BLUE, 20, weight=500))
    s.append(hand(740, 214, "cos = up", BLUE, 20, weight=500))

    s.append(stroke_g(uid, '<path d="M 40,292 L 840,292"/>', "#cfc5aa", 1.2, "pen2", 0.9))

    # the real curve and two fits
    s.append(hand(40, 334, "minutes above the route's usual time, by pickup hour", INK, 25))
    s.append(hand(40, 360, "300,000 training trips, January to March 2024", INK_2, 19, weight=500))
    L, RR, MID, U = 96, 690, 516, 32.0
    px = lambda h: L + (RR - L) * h / 23
    py = lambda v: MID - U * v
    s.append(stroke_g(uid, f'<path d="M {L - 14},{py(4.3)} L {L - 14},{py(-4.2)}"/>'
                           f'<path d="M {L - 14},{MID} L {RR + 8},{MID}"/>', INK, 1.6))
    for v, t in ((3, "+3"), (0, "0"), (-3, "&#8722;3")):
        s.append(hand(L - 26, py(v) + 7, t, INK_2, 20, "end"))
    for h in (0, 6, 12, 18, 23):
        s.append(hand(px(h), py(-4.2) + 26, str(h), INK_2, 20, "middle"))
    s.append(double_stroke(uid, polyline([(px(h), py(v)) for h, v in enumerate(WAVE)]), GREEN, 2.6))
    s.append(stroke_g(uid, f'<path d="M {px(0)},{py(LINE[0])} L {px(23)},{py(LINE[1])}"/>', RED, 2.4, "pen", 1, "11 8"))
    s.append(stroke_g(uid, f'<path d="{polyline([(px(h), py(v)) for h, v in enumerate(OVER)])}"/>', PURPLE, 1.4, "pen2", 0.7))
    s += [dot(px(h), py(v), PURPLE, 4.5) for h, v in enumerate(OVER)]
    s.append(hand(708, py(1.37) + 2, "straight line:", RED, 21))
    s.append(hand(708, py(1.37) + 25, "sees nothing", RED, 21))
    s.append(hand(708, py(-1.35) + 8, "one sin/cos pair", GREEN, 21))
    s.append(hand(708, py(-1.35) + 31, "gets the day", GREEN, 21))
    s.append(hand(px(5) + 36, py(-3.7) + 6, "the real averages; 5 am is too sharp for one wave", PURPLE, 21))
    s.append("</svg>")
    return "".join(s)


def window_figure():
    uid, W, H = "ds05b", 880, 640
    X = lambda m: 420 + 4.0 * m              # minutes from pickup -> x
    s = open_svg(uid, W, H, "Which trips may count towards the pace in the last hour",
                 "A timeline of taxi trips drawn as horizontal bars from pickup to drop-off, with a vertical "
                 "purple line at the pickup of the trip being predicted. A green hatched window covers the 60 "
                 "minutes before it. Three trips whose drop-off falls inside the window count. A trip that ended "
                 "before the window opened is too old. A trip that started before our pickup but has not ended "
                 "is not known yet, even though its pickup is in the past. Our own trip is the answer itself, "
                 "and a trip that starts later is the future. A note gives the validation error: 3.80 minutes with "
                 "the last hour's pace, 3.76 with the next hour's pace, which looks better and cannot exist.")
    TOP, BOT = 112, 470
    s.append(f'<clipPath id="{uid}-c"><rect x="{X(-60)}" y="{TOP}" width="{X(0) - X(-60)}" height="{BOT - TOP}"/></clipPath>'
             f'<g clip-path="url(#{uid}-c)">' + hatch(uid, X(-60) - 10, TOP, X(0) + 10, BOT, 15, GREEN, 0.9, 0.26) + "</g>")
    s.append(stroke_g(uid, f'<path d="M {X(-60)},{TOP} L {X(-60)},{BOT}"/>', GREEN, 1.8, "pen", 1, "8 7"))
    s.append(hand(X(-30), 64, "the last hour", GREEN, 27, "middle"))
    s.append(hand(X(-30), 90, "drop-offs in here are known", GREEN, 20, "middle", 500))
    s.append(double_stroke(uid, f"M {X(0)},{TOP - 14} L {X(0)},{BOT + 10}", PURPLE, 2.8))
    s.append(hand(X(0) + 14, 64, "now: our passenger gets in", PURPLE, 25))
    s.append(hand(X(0) + 14, 90, "everything to the right does not exist yet", RED, 20, weight=500))

    # (start, end, colour, note, note side)
    trips = [(-95, -66, GHOST_2, "too old", None), (-72, -46, GREEN, "counts", None), (-50, -22, GREEN, "counts", None),
             (-30, -5, GREEN, "counts", None), (-20, 14, RED, "still on the road: no duration yet", "r"),
             (0, 24, PURPLE, "our own trip: this is the answer", "r"), (18, 46, RED, "the future", "r")]
    for i, (a, b, c, note, side) in enumerate(trips):
        y = 142 + 49 * i
        if a < 0 < b:
            s.append(double_stroke(uid, f"M {X(a)},{y} L {X(0)},{y}", c, 4.2))
            s.append(stroke_g(uid, f'<path d="M {X(0)},{y} L {X(b)},{y}"/>', c, 3.6, "pen", 0.8, "3 9"))
        elif a >= 0:
            s.append(stroke_g(uid, f'<path d="M {X(a)},{y} L {X(b)},{y}"/>', c, 3.6, "pen", 0.9, "3 9"))
        else:
            s.append(double_stroke(uid, f"M {X(a)},{y} L {X(b)},{y}", c, 4.2))
        s.append(f'<circle cx="{X(a):.1f}" cy="{y}" r="6" fill="#f5efdf" stroke="{c}" stroke-width="2.4"/>')
        s.append(dot(X(b), y, c, 6.5))
        if side:
            s.append(hand(X(b) + 18, y + 7, note, c, 21))
        else:
            s.append(hand(X(b) if a < -60 < b else (X(a) + X(b)) / 2, y + 28, note, c, 20, "middle"))
    s.append(stroke_g(uid, f'<path d="M 40,{BOT + 12} L 836,{BOT + 12}" marker-end="url(#{uid}-ai)"/>', INK, 1.8))
    for m, t in ((-60, "&#8722;60 min"), (0, "pickup"), (60, "+60 min")):
        s.append(hand(X(m), BOT + 40, t, INK_2, 20, "middle"))
    s.append(f'<circle cx="56" cy="{BOT + 72}" r="6" fill="#f5efdf" stroke="{INK}" stroke-width="2.4"/>')
    s.append(hand(70, BOT + 79, "pickup", INK, 20, weight=500) + dot(142, BOT + 72, INK, 6.5)
             + hand(156, BOT + 79, "drop-off", INK, 20, weight=500))
    s.append(hand(836, 556, "validation error with the last hour's pace: 3.80 minutes", GREEN, 23, "end"))
    s.append(hand(836, 586, "with the next hour's pace: 3.76, and no way to have it", RED, 23, "end"))
    s.append(hand(836, 614, "a small leak looks like a small improvement", INK_2, 20, "end", 500))
    s.append("</svg>")
    return "".join(s)


def elbow_figure():
    uid, W, H = "ds05c", 880, 600
    L, Rr, T, B = 104, 780, 70, 478
    px = lambda k: L + (Rr - L) * (k - 1) / 31
    py = lambda v: B - (B - T) * (v - 3.7) / (5.2 - 3.7)
    s = open_svg(uid, W, H, "Error against the number of features kept, best features first",
                 "A falling curve of mean absolute error in minutes on the validation month, April, against the "
                 "number of features, 1 to 32. It falls from 4.96 with one feature to 4.20 with three, 3.98 with "
                 "five and 3.89 with ten, then is flat, with its lowest value of 3.87 at 18 to 22. The first "
                 "features are the route's usual minutes, the distance between zones, the pace in the last hour "
                 "and the hour. Past about 20 the added columns are mostly planted noise, and the curve rises by "
                 "about 0.02.")
    s.append(f'<clipPath id="{uid}-c"><rect x="{px(20.5)}" y="{T + 50}" width="{px(32.4) - px(20.5)}" height="{B - T - 50}"/></clipPath>'
             f'<g clip-path="url(#{uid}-c)">' + hatch(uid, px(20.5) - 5, T, px(32.4) + 5, B, 16, AMBER, 0.9, 0.3) + "</g>")
    s.append(stroke_g(uid, f'<path d="M {L - 16},{T - 6} L {L - 16},{B}"/><path d="M {L - 16},{B} L {Rr + 30},{B}" '
                           f'marker-end="url(#{uid}-ai)"/>', INK, 1.8))
    for v in (4.0, 4.5, 5.0):
        s.append(hand(L - 28, py(v) + 7, f"{v:.1f}", INK_2, 21, "end"))
        s.append(stroke_g(uid, f'<path d="M {L - 21},{py(v)} L {L - 11},{py(v)}"/>', INK, 1.5))
    for k in (1, 5, 10, 15, 20, 25, 32):
        s.append(hand(px(k), B + 28, str(k), INK_2, 21, "middle"))
    s.append(hand(36, 42, "average error, minutes", INK, 23))
    s.append(hand((L + Rr) / 2, B + 62, "how many features the model gets, best first", INK, 23, "middle"))
    s.append(double_stroke(uid, polyline([(px(k), py(v)) for k, v in zip(KS, VALID)]), GREEN, 2.7))
    s += [dot(px(k), py(v), GREEN, 4.5) for k, v in zip(KS, VALID)]
    s.append(hand(px(12.5), py(3.887) - 16, "validation, April", GREEN, 24))
    names = ["1  the route's usual minutes", "2  + distance between the zones", "3  + pace in the last hour",
             "4  + hour of day"]
    for i, t in enumerate(names):
        s.append(hand(px(5.6), 112 + 30 * i, t, BLUE, 22))
    for x0, y0, k in ((px(5.4), 105, 1), (px(5.4), 135, 2), (px(5.4), 165, 3), (px(5.4), 195, 4)):
        yy = py(VALID[k - 1])
        s.append(arrow(uid, f"M {x0:.1f},{y0} C {x0 - 14:.1f},{y0} {px(k) + 26:.1f},{yy - 16:.1f} {px(k) + 11:.1f},{yy - 5:.1f}", BLUE, "b", 1.4))
    s.append(hand(px(26.4), T + 82, "mostly planted noise", AMBER, 23, "middle"))
    s.append(hand(px(26.4), T + 108, "error creeps up by 0.02", AMBER, 21, "middle", 500))
    s.append(hand(836, 578, "ten features get you to within 0.02 minutes of the best", BLUE, 23, "end"))
    s.append("</svg>")
    return "".join(s)


HEADER = """{%- comment -%}
  Hand-drawn sketch for Part 5 of the data science pipeline series. GENERATED by
  tools/gen_sketch_ds05.py from numbers in the companion project's
  results/part05.json: change the generator and re-run it, not this file.

      python3 tools/gen_sketch_ds05.py _includes
{%- endcomment -%}
"""

if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    for name, fn in (("diagram-ds05-clock", clock_figure), ("diagram-ds05-window", window_figure),
                     ("diagram-ds05-elbow", elbow_figure)):
        with open(f"{out}/{name}.html", "w", encoding="utf-8") as f:
            f.write(HEADER + fn() + "\n")
    print("wrote includes to", out)
