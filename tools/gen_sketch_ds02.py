#!/usr/bin/env python3
"""
Generates the hand-drawn sketches for Part 2 of the data science pipeline series.

    python3 tools/gen_sketch_ds02.py _includes

Pens, paper and helpers come from gen_sketch.py and gen_sketch_xgb.py. The curve
numbers are copied from results/part02.json in the companion project
(ds-pipeline-nyc-taxi, parts/part02_baselines.py).
"""
from gen_sketch import (BLUE, GREEN, INK, INK_2, PURPLE, RED, double_stroke, hand,
                        polyline, stroke_g)
from gen_sketch_xgb import AMBER, arrow, box, open_svg


# =========================================================================
#  Figure 1 -- one prediction, laid out in time
# =========================================================================
def moment_figure():
    uid, W, H = "ds02a", 880, 640
    PX, DX, AX = 400, 700, 330          # pickup, drop-off, axis height
    s = open_svg(uid, W, H, "One prediction laid out along a time line",
                 "A horizontal time line with two marks. The first, a tall purple line, is the pickup: "
                 "the prediction moment. The second is the drop-off, when the truth arrives. Everything "
                 "to the left of the pickup is in a green box marked already known: the two zones, "
                 "the clock and the date, and what this route usually takes, learned from past trips. "
                 "Everything to the right is in a red box marked not known yet, leakage if used: the "
                 "miles driven, the fare and tolls, the tip and how they paid. Under the line, an amber "
                 "bracket from pickup to drop-off is the target, minutes. An arrow down from the pickup "
                 "leads to the action, the app shows an arrival time. An arrow down from the drop-off "
                 "leads to the two ways of being wrong: too late, or too early, which cost different "
                 "amounts.")

    s.append(box(uid, 36, 40, 326, 218, GREEN, 2.0))
    s.append(hand(58, 76, "already known", GREEN, 27))
    for i, t in enumerate(["pickup and drop-off zone", "hour, weekday, date", "passenger count (if entered)",
                           "this route's usual minutes,", "learned from earlier trips"]):
        s.append(hand(58, 112 + 30 * i, t, INK, 21, weight=500))

    s.append(box(uid, 444, 40, 400, 218, RED, 2.0))
    s.append(hand(466, 76, "not known yet", RED, 27))
    for i, t in enumerate(["miles actually driven", "fare, tolls and surcharges", "tip, and how they paid"]):
        s.append(hand(466, 112 + 30 * i, t, INK, 21, weight=500))
    s.append(hand(466, 216, "sitting in the same table, and", RED, 20, weight=500))
    s.append(hand(466, 240, "leakage if the model sees them", RED, 20, weight=500))

    # the time line and its two marks
    s.append(stroke_g(uid, f'<path d="M 40,{AX} L 844,{AX}" marker-end="url(#{uid}-ai)"/>', INK, 2.2))
    s.append(hand(44, AX - 14, "earlier trips", INK_2, 20, weight=500))
    s.append(double_stroke(uid, f"M {PX},44 L {PX},{AX + 16}", PURPLE, 3.0))
    s.append(double_stroke(uid, f"M {DX},{AX - 16} L {DX},{AX + 16}", INK, 2.4))
    s.append(hand(PX - 14, AX + 34, "pickup: the prediction moment", PURPLE, 23, "end"))
    s.append(hand(DX + 14, AX + 34, "drop-off", INK, 23))

    # the target
    y = AX + 62
    s.append(stroke_g(uid, f'<path d="M {PX + 4},{AX + 26} C {PX + 6},{y} {PX + 20},{y} {PX + 60},{y} '
                           f'L {DX - 60},{y} C {DX - 20},{y} {DX - 6},{y} {DX - 4},{AX + 26}"/>', AMBER, 2.2))
    s.append(hand((PX + DX) / 2, y - 14, "the target: minutes", AMBER, 23, "middle"))

    # what happens because of it
    s.append(arrow(uid, f"M {PX - 60},{AX + 48} C {PX - 70},{AX + 80} {PX - 90},{AX + 96} {PX - 110},{AX + 112}", BLUE, "b"))
    s.append(box(uid, 36, 448, 380, 150, BLUE, 1.9))
    s.append(hand(58, 484, "the action", BLUE, 25))
    s.append(hand(58, 518, "the app shows an arrival time,", INK, 21, weight=500))
    s.append(hand(58, 546, "once, for this one trip", INK, 21, weight=500))
    s.append(hand(58, 578, "no action, no project", BLUE, 20, weight=500))

    s.append(arrow(uid, f"M {DX + 40},{AX + 48} L {DX + 40},{AX + 112}", BLUE, "b"))
    s.append(box(uid, 464, 448, 380, 150, BLUE, 1.9))
    s.append(hand(486, 484, "the cost of being wrong", BLUE, 25))
    s.append(hand(486, 518, "quoted too few: a missed train", INK, 21, weight=500))
    s.append(hand(486, 546, "quoted too many: a short wait", INK, 21, weight=500))
    s.append(hand(486, 578, "not the same size, so measure both", BLUE, 20, weight=500))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 2 -- the best error and the lowest cost sit in different places
# =========================================================================
SWEEP = [  # quantile, MAE in minutes, cost per trip
    (0.30, 5.63, 15.678),
    (0.35, 5.388, 14.609),
    (0.40, 5.199, 13.647),
    (0.45, 5.059, 12.783),
    (0.50, 4.969, 11.979),
    (0.55, 4.932, 11.257),
    (0.60, 4.959, 10.625),
    (0.65, 5.056, 10.095),
    (0.70, 5.238, 9.65),
    (0.75, 5.537, 9.326),
    (0.80, 5.998, 9.16),
    (0.85, 6.716, 9.249),
    (0.90, 7.86, 9.745),
]


def cost_figure():
    uid, W, H = "ds02b", 880, 700
    X0, X1 = 110, 640
    px = lambda q: X0 + (q - 0.30) / 0.60 * (X1 - X0)
    s = open_svg(uid, W, H, "The quote with the smallest error is not the quote with the lowest cost",
                 "Two curves drawn over the same horizontal axis, the quantile of past trips used as the "
                 "quote, from 0.30 to 0.90. The upper, purple curve is the mean absolute error on April "
                 "trips: 5.6 minutes at 0.30, lowest at 4.93 minutes at the 0.55 quantile, then "
                 "rising to 7.9 at 0.90. The lower, green curve is the cost per trip when a minute late "
                 "counts three times a minute early: 15.7 at 0.30, falling until it is lowest, 9.16, at "
                 "the 0.80 quantile, and turning up again to 9.7 at 0.90. Dashed lines mark the two "
                 "different best points. A note says the textbook answer for this cost is 0.75, and that "
                 "the real best point is a little higher, because quotes for rarely seen routes run short and "
                 "because April trips ran longer than January to March.")
    mq = min(SWEEP, key=lambda r: r[1])
    cq = min(SWEEP, key=lambda r: r[2])

    def panel(top, bottom, lo, hi, k, color, ticks):
        py = lambda v: bottom - (v - lo) / (hi - lo) * (bottom - top)
        s.append(stroke_g(uid, f'<path d="M {X0},{bottom} L {X1 + 14},{bottom}"/><path d="M {X0},{bottom} L {X0},{top - 6}"/>', INK, 1.8))
        for t in ticks:
            s.append(stroke_g(uid, f'<path d="M {X0 - 6},{py(t):.1f} L {X0},{py(t):.1f}"/>', INK, 1.4))
            s.append(hand(X0 - 14, py(t) + 6, str(t), INK_2, 19, "end", 500))
        s.append(double_stroke(uid, polyline([(px(r[0]), py(r[k])) for r in SWEEP]), color, 2.9))
        for r in SWEEP:
            s.append(f'<circle cx="{px(r[0]):.1f}" cy="{py(r[k]):.1f}" r="3.4" fill="{color}"/>')
        return py

    s.append(hand(40, 48, "average error, in minutes (MAE)", PURPLE, 26))
    p1 = panel(80, 290, 4, 8, 1, PURPLE, [4, 6, 8])
    s.append(hand(40, 350, "average cost: a minute late counts 3, a minute early counts 1", GREEN, 26))
    p2 = panel(384, 590, 8, 16, 2, GREEN, [8, 12, 16])

    for q, y0, y1, c in ((mq, p1(mq[1]) + 8, 290, PURPLE), (cq, p2(cq[2]) + 8, 590, GREEN)):
        s.append(stroke_g(uid, f'<path d="M {px(q[0]):.1f},{y0:.1f} L {px(q[0]):.1f},{y1}"/>', c, 2.2, "pen", 1, "8 7"))
    s.append(hand(px(mq[0]), p1(mq[1]) - 38, "smallest error", PURPLE, 23, "middle"))
    s.append(hand(px(mq[0]), p1(mq[1]) - 14, f"{mq[1]:.2f} min at {mq[0]:.2f}", PURPLE, 21, "middle", 500))
    s.append(hand(px(cq[0]), p2(cq[2]) - 38, "lowest cost", GREEN, 23, "middle"))
    s.append(hand(px(cq[0]), p2(cq[2]) - 14, f"{cq[2]:.2f} at {cq[0]:.2f}", GREEN, 21, "middle", 500))

    for q in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        s.append(stroke_g(uid, f'<path d="M {px(q):.1f},590 L {px(q):.1f},597"/>', INK, 1.4))
        s.append(hand(px(q), 618, f"{q:.1f}", INK_2, 19, "middle", 500))
    s.append(hand((X0 + X1) / 2, 650, "which quantile of the route's past trips we quote", INK, 22, "middle"))

    for i, t in enumerate(["on this side we quote", "generously: fewer late,", "more waiting around"]):
        s.append(hand(676, 130 + 26 * i, t, BLUE, 20, weight=500))
    for i, t in enumerate(["the textbook answer", "is 3 / (3 + 1) = 0.75.", "Thin routes and a", "slower April push", "the real best point", "a step higher"]):
        s.append(hand(676, 430 + 26 * i, t, BLUE, 20, weight=500))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 3 -- what lives in Git, and how the rest is rebuilt from it
# =========================================================================
def fence_figure():
    uid, W, H = "ds02c", 880, 660
    s = open_svg(uid, W, H, "What goes in Git, and how everything outside it is rebuilt",
                 "On the left, inside a dashed green fence labelled in Git, are four small groups of files: the "
                 "download script with its file hashes, the lockfile, the training code with its settings and "
                 "seed, and an example env file holding names without values. On the right, outside the fence, "
                 "are the four things that must stay out: the data folder, the virtual environment, the "
                 "trained model, and, in red, the real secrets. An arrow runs from each group on the left "
                 "to its partner on the right, labelled with what does the rebuilding: python -m taxi.download, "
                 "uv pip sync, and python -m taxi.model. The arrow to the secrets is different: "
                 "it runs from a secret manager, and nothing in Git can recreate them.")
    s.append(box(uid, 26, 26, 334, 556, GREEN, 2.3, "12 9", None, 16))
    s.append(hand(48, 64, "in Git", GREEN, 29))
    s.append(hand(594, 64, "never in Git", INK, 29))
    rows = [
        ("download.py", "and a hash for each file", "data/", "about 400 MB, raw", "python -m taxi.download", "then compare the hashes", INK),
        ("requirements.txt", "every version, pinned", ".venv/", "131 packages here", "uv pip sync", "requirements.txt", INK),
        ("src/ + seed", "code, settings, tests", "artifacts/", "the trained model", "python -m taxi.model", "same inputs, same model", INK),
        (".env.example", "names, no values", ".env", "the real passwords", "from a secret manager,", "by whoever may see them", RED),
    ]
    for i, (a, a2, b, b2, how, how2, c) in enumerate(rows):
        y = 88 + 122 * i
        s.append(box(uid, 48, y, 288, 92, GREEN, 1.8))
        s.append(hand(68, y + 40, a, INK, 25))
        s.append(hand(68, y + 70, a2, INK_2, 20, weight=500))
        s.append(box(uid, 594, y, 256, 92, c, 1.8))
        s.append(hand(614, y + 40, b, c, 25))
        s.append(hand(614, y + 70, b2, INK_2 if c == INK else RED, 20, weight=500))
        s.append(hand(466, y + 34, how, BLUE if c == INK else RED, 20, "middle", 600))
        s.append(hand(466, y + 78, how2, BLUE if c == INK else RED, 19, "middle", 500))
        dash = None if c == INK else "7 7"
        d = f"M 344,{y + 50} L 586,{y + 50}"
        if dash:
            s.append(stroke_g(uid, f'<path d="M 372,{y + 50} L 586,{y + 50}" marker-end="url(#{uid}-ar)"/>', RED, 1.8, "pen", 1, dash))
        else:
            s.append(arrow(uid, d, BLUE, "b"))
    s.append(hand(W / 2, 624, "a new machine should be able to rebuild everything on the right, except the secrets", INK_2, 21, "middle", 500))
    s.append("</svg>")
    return "".join(s)


HEADER = """{%- comment -%}
  Hand-drawn sketch for Part 2 of the data science pipeline series. GENERATED by
  tools/gen_sketch_ds02.py -- change the generator and re-run it:

      python3 tools/gen_sketch_ds02.py _includes
{%- endcomment -%}
"""

if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    for name, fn in (("diagram-ds02-moment", moment_figure),
                     ("diagram-ds02-cost", cost_figure),
                     ("diagram-ds02-fence", fence_figure)):
        with open(f"{out}/{name}.html", "w", encoding="utf-8") as f:
            f.write(HEADER + fn() + "\n")
    print("wrote includes to", out)
