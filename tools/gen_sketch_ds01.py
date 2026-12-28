#!/usr/bin/env python3
"""
Generates the hand-drawn sketches for Part 1 of the data science pipeline series.

    python3 tools/gen_sketch_ds01.py _includes

Paper, pens and wobble filters come from gen_sketch.py and gen_sketch_xgb.py, so
every post keeps the same look. Read gen_sketch.py's docstring before touching
the filters.

Pens, the same on all three sheets:
  purple = the regression track      green = the classification track
  amber  = the unsupervised track    blue  = what is handed over / measured
  red    = feedback and stop signs   ink   = the shared route
"""
from gen_sketch import BLUE, GHOST_2, GREEN, INK, INK_2, PURPLE, RED, hand, hatch, stroke_g
from gen_sketch_xgb import AMBER, FILL, arrow, box, open_svg

# Test-month (May 2024) mean absolute error in minutes, copied from the companion
# project's results/part00.json (also written to results/part01.json).
MAE = [
    ("always guess the overall median", 9.412193166666666, None),
    ("the usual time for this route", 5.592800416666666, "knowing the route"),
    ("LightGBM, default settings", 4.631403654416767, "a model on top"),
    ("the same model, tuned", 4.395326073526299, "25 tuning trials"),
    ("refit on train + validation", 4.303386132872647, "one more month of data"),
]


def station(uid, s, x, y, n, color=INK, r=19):
    s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{FILL}"/>')
    s.append(stroke_g(uid, f'<circle cx="{x}" cy="{y}" r="{r}"/>', color, 2.4))
    s.append(stroke_g(uid, f'<circle cx="{x + 0.8}" cy="{y + 0.6}" r="{r}"/>', color, 1.6, "pen2", 0.4))
    s.append(hand(x, y + 7.5, str(n), color, 23, "middle", 700))


# =========================================================================
#  Figure 1 -- the whole series as one lap of a circuit
# =========================================================================
def map_figure():
    uid, W, H = "ds01a", 880, 590
    TY, BY = 178, 428                       # top row, bottom row
    s = open_svg(uid, W, H, "The whole pipeline as one lap of a circuit, thirteen numbered stops",
                 "A route map shaped like a running track. The top row runs left to right through "
                 "five stops: 1 the map, which hands you your route; 2 framing, which hands on a "
                 "brief; 3 raw data, which hands on one clean table; 4 EDA and preprocessing, which "
                 "hands on the splits and a preprocessing recipe; 5 features, which hands on the "
                 "features. A note above says stops 2 to 5 are the same for everyone, and that up "
                 "there you are finding a model. At the right-hand bend the single line reaches a "
                 "fork marked pick one, and splits into three coloured lanes running back to the "
                 "left: stop 6, regression, where the answer is a number, in purple; stop 7, "
                 "classification, where the answer is a class, in green; stop 8, unsupervised, "
                 "where there is no answer column, in amber. The three lanes merge again into one "
                 "line that continues right to left along the bottom row: 9 final model, handing "
                 "on one model; 10 package, handing on an image; 11 deploy, handing on a service; "
                 "12 automate, handing on a pipeline; 13 monitor, handing on alerts. A note below "
                 "says that from stop 9 onwards the route is the same for every track, and that "
                 "down there you are running a model. Two dashed red arrows leave stop 13: a short "
                 "one back to stop 9, labelled retrain on newer months, and a long one up to stop "
                 "3, labelled new data, or the data itself has changed. So the pipeline is a loop, "
                 "and monitoring is what closes it.")

    top = [(70, 1, "the map", "your route"), (215, 2, "framing", "a brief"),
           (360, 3, "raw data", "a clean table"), (505, 4, "EDA &amp; prep", "splits + recipe"),
           (650, 5, "features", "a feature table")]
    bot = [(430, 9, "final model", "one model"), (340, 10, "package", "an image"),
           (250, 11, "deploy", "a service"), (160, 12, "automate", "a pipeline"),
           (70, 13, "monitor", "alerts")]

    # -- the two notes that say what kind of work each half is -----------------
    s.append(hand(40, 50, "2 to 5 are the same for everyone: up here you are finding a model", INK_2, 22, weight=500))
    s.append(hand(40, 562, "9 onwards is the same for every track: down here you are running one", INK_2, 22, weight=500))

    # -- the shared route: top row ---------------------------------------------
    for (x0, *_), (x1, *_) in zip(top, top[1:]):
        s.append(arrow(uid, f"M {x0 + 21},{TY} L {x1 - 24},{TY}", INK, "i", 3.0))
    # round the bend to the fork
    FX, FY = 846, 290
    s.append(stroke_g(uid, f'<path d="M 671,{TY} L 724,{TY} C 800,{TY} {FX},222 {FX},{FY}"/>', INK, 3.0))

    # -- three lanes -------------------------------------------------------------
    LX0, LX1, JX = 770, 560, 500           # lane straight from LX0 back to LX1, merge at JX
    lanes = [(BY - 60, 6, PURPLE, "regression", "answer: a number", f"C {FX},336 832,{BY - 60}"),
             (BY, 7, GREEN, "classification", "answer: a class", f"C {FX + 4},372 838,{BY}"),
             (BY + 60, 8, AMBER, "unsupervised", "no answer column", f"C {FX + 10},410 850,{BY + 60}")]
    for y, n, col, name, what, bend in lanes:
        d = (f"M {FX},{FY} {bend} {LX0},{y} L {LX1},{y} "
             f"C {LX1 - 34},{y} {JX + 34},{BY} {JX},{BY}")
        s.append(stroke_g(uid, f'<path d="{d}"/>', col, 3.0))
        s.append(stroke_g(uid, f'<path d="{d}" transform="translate(0.9,0.7)"/>', col, 2.0, "pen2", 0.4))
    for y, n, col, name, what, bend in lanes:
        station(uid, s, 740, y, n, col, 18)
        s.append(hand(712, y - 13, name, col, 24, "end"))
        s.append(hand(712, y + 23, what, INK_2, 18, "end", 500))

    # the fork itself
    s.append(f'<path d="M {FX},{FY - 13} L {FX + 11},{FY} L {FX},{FY + 13} L {FX - 11},{FY} Z" fill="{FILL}"/>')
    s.append(stroke_g(uid, f'<path d="M {FX},{FY - 13} L {FX + 11},{FY} L {FX},{FY + 13} L {FX - 11},{FY} Z"/>', INK, 2.2))
    s.append(hand(824, 278, "the fork:", INK, 21, "end"))
    s.append(hand(824, 301, "pick one", INK, 21, "end"))

    # -- the shared route: bottom row --------------------------------------------
    s.append(arrow(uid, f"M {JX},{BY} L {430 + 24},{BY}", INK, "i", 3.0))
    for (x0, *_), (x1, *_) in zip(bot, bot[1:]):
        s.append(arrow(uid, f"M {x0 - 21},{BY} L {x1 + 24},{BY}", INK, "i", 3.0))

    # -- feedback: what monitoring sends back ---------------------------------------
    s.append(stroke_g(uid, f'<path d="M 74,{BY - 22} C 80,310 360,310 360,{TY + 25}" '
                           f'marker-end="url(#{uid}-ar)"/>', RED, 2.2, "pen", 1.0, "10 8"))
    s.append(stroke_g(uid, f'<path d="M 91,{BY - 13} C 150,348 350,348 411,{BY - 19}" '
                           f'marker-end="url(#{uid}-ar)"/>', RED, 2.2, "pen", 1.0, "10 8"))
    s.append(hand(96, 256, "new data, or the data", RED, 21))
    s.append(hand(96, 279, "itself has changed", RED, 21))
    s.append(hand(304, 343, "retrain on newer months", RED, 21, "middle"))

    # -- stations and what each one hands on -----------------------------------------
    for x, n, name, out in top:
        station(uid, s, x, TY, n)
        s.append(hand(x, TY - 34, name, INK, 24, "middle"))
        s.append(hand(x, TY - 62, f"&#8594; {out}", BLUE, 19, "middle", 500))
    for x, n, name, out in bot:
        station(uid, s, x, BY, n)
        s.append(hand(x, BY + 44, name, INK, 22, "middle"))
        s.append(hand(x, BY + 67, f"&#8594; {out}", BLUE, 19, "middle", 500))

    # -- the key, in the quiet middle of the loop -------------------------------------
    s.append(hand(424, 262, "&#8594; blue: what a stage hands on", BLUE, 20, weight=500))
    s.append(stroke_g(uid, '<path d="M 424,284 L 452,284"/>', RED, 2.2, "pen", 1.0, "8 6"))
    s.append(hand(462, 291, "red: what monitoring sends back", RED, 20, weight=500))

    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 2 -- which track am I on?
# =========================================================================
def track_figure():
    uid, W, H = "ds01b", 880, 690
    s = open_svg(uid, W, H, "Three questions that tell you which track you are on",
                 "A decision path read from the top. First question: would a rule, a lookup or a "
                 "query do the job? If yes, a red box says stop, no machine learning needed yet. If "
                 "no, the second question: do you have past cases with the right answer recorded? "
                 "If no, you want structure instead: groups, fewer dimensions, or the odd ones out, "
                 "and the path runs to an amber box, Part 8, unsupervised, which covers clustering, "
                 "dimensionality reduction and anomaly detection; the taxi example is which pickup "
                 "zones behave alike. If yes, the third question: what kind of thing is the answer? "
                 "A number leads to a purple box, Part 6, regression: how much, how many, how long; "
                 "forecasting also starts there; the taxi example is how many minutes this trip will "
                 "take. A category leads to a green box, Part 7, classification: which one, yes or "
                 "no; multiclass, multilabel and ranking also start there; the taxi example is "
                 "whether the trip will run ten or more minutes over the usual.")

    def q(x, y, w, n, text):
        s.append(box(uid, x, y, w, 62, INK, 1.9))
        s.append(hand(x + 18, y + 40, f"{n}.", INK_2, 24))
        s.append(hand(x + 46, y + 40, text, INK, 23))

    # -- question 1 and the stop sign -------------------------------------------------
    q(40, 28, 500, 1, "Would a rule, a lookup or a query do the job?")
    s.append(arrow(uid, "M 544,59 L 628,59", RED, "r", 2.0))
    s.append(hand(586, 49, "yes", RED, 21, "middle"))
    s.append(box(uid, 634, 22, 216, 74, RED, 2.0))
    s.append(hand(742, 53, "stop: no ML", RED, 25, "middle"))
    s.append(hand(742, 79, "needed (yet)", RED, 22, "middle"))
    s.append(arrow(uid, "M 290,94 L 290,146", INK, "i", 2.0))
    s.append(hand(304, 127, "no", INK, 21))

    # -- question 2 -----------------------------------------------------------------------
    q(40, 152, 500, 2, "Are past cases stored with the right answer?")
    s.append(arrow(uid, "M 290,218 L 290,270", INK, "i", 2.0))
    s.append(hand(304, 251, "yes", INK, 21))
    s.append(stroke_g(uid, '<path d="M 544,183 C 690,183 742,200 742,262 L 742,422" '
                           f'marker-end="url(#{uid}-ai)"/>', INK, 2.0))
    s.append(hand(590, 173, "no", INK, 21, "middle"))
    for i, t in enumerate(["then you want structure:", "groups, fewer dimensions,", "or the odd ones out"]):
        s.append(hand(722, 286 + 24 * i, t, INK_2, 19, "end", 500))

    # -- question 3 -----------------------------------------------------------------------
    q(40, 276, 450, 3, "What kind of thing is the answer?")
    s.append(arrow(uid, "M 170,342 C 166,372 160,396 156,422", INK, "i", 2.0))
    s.append(hand(60, 388, "a number", INK, 21))
    s.append(arrow(uid, "M 390,342 C 404,372 420,396 436,422", INK, "i", 2.0))
    s.append(hand(300, 388, "a category", INK, 21))

    # -- the three tracks ----------------------------------------------------------------------
    leaves = [
        (30, PURPLE, "Part 6 · regression", "how much, how many, how long",
         ["forecasting starts here too"], ["how many minutes will", "this trip take?"]),
        (310, GREEN, "Part 7 · classification", "which one, yes or no",
         ["multiclass, multilabel and", "ranking start here too"],
         ["will it run 10+ minutes", "over the usual?"]),
        (590, AMBER, "Part 8 · unsupervised", "no answer column at all",
         ["clustering, fewer dimensions,", "anomaly detection"],
         ["which pickup zones", "behave alike?"]),
    ]
    for x, col, name, what, also, taxi in leaves:
        cx = x + 130
        s.append(box(uid, x, 428, 260, 84, col, 2.2))
        s.append(hand(cx, 462, name, col, 26, "middle"))
        s.append(hand(cx, 492, what, INK_2, 19, "middle", 500))
        for i, t in enumerate(also):
            s.append(hand(cx, 542 + 22 * i, t, INK_2, 19, "middle", 500))
        s.append(hand(cx, 618, "on the taxi data:", BLUE, 19, "middle", 500))
        for i, t in enumerate(taxi):
            s.append(hand(cx, 642 + 23 * i, t, BLUE, 21, "middle"))

    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 3 -- the same error, followed through the series (real numbers)
# =========================================================================
def ladder_figure():
    uid, W, H = "ds01c", 880, 420
    X0, SC, RH, Y0 = 330, 40.0, 54, 70      # bar origin, units per minute, row pitch, first row
    s = open_svg(uid, W, H, "Error on the test month after each step, as five bars",
                 "Five horizontal bars show the mean absolute error, in minutes, of five ways of "
                 "predicting taxi trip duration on the test month, May 2024. "
                 + " ".join(f"{name}: {v:.2f} minutes." for name, v, _ in MAE)
                 + " The first two bars are in pencil because they use no model. The drop from "
                 "the first bar to the second, from knowing the route, is far larger than "
                 "everything a model, tuning and more data add after it.")

    s.append(hand(40, 40, "average miss on the test month (May 2024), in minutes", INK, 24))
    prev = None
    for i, (name, v, why) in enumerate(MAE):
        y = Y0 + RH * i
        x1 = X0 + SC * v
        col = GHOST_2 if i < 2 else GREEN
        s.append(f'<clipPath id="{uid}-b{i}"><rect x="{X0}" y="{y}" width="{SC * v:.1f}" height="30"/></clipPath>')
        s.append(f'<g clip-path="url(#{uid}-b{i})">'
                 + hatch(uid, X0 - 8, y - 4, x1 + 8, y + 34, 8, col, 1.1, 0.6) + "</g>")
        s.append(stroke_g(uid, f'<path d="M {X0},{y} L {x1:.1f},{y} L {x1:.1f},{y + 30} L {X0},{y + 30}"/>', col, 2.0))
        s.append(hand(X0 - 14, y + 22, name, INK if i >= 2 else INK_2, 21, "end"))
        s.append(hand(x1 + 12, y + 23, f"{v:.2f}", BLUE, 23))
        if why:
            s.append(hand(x1 + 70, y + 22, f"&#8722;{prev - v:.1f}: {why}", INK_2, 19, weight=500))
        prev = v

    # the axis
    AY = Y0 + RH * len(MAE) + 6
    s.append(stroke_g(uid, f'<path d="M {X0},{Y0 - 14} L {X0},{AY}"/>', INK, 2.0))
    s.append(stroke_g(uid, f'<path d="M {X0},{AY} L {X0 + SC * 10 + 26},{AY}" marker-end="url(#{uid}-ai)"/>', INK, 2.0))
    ticks = "".join(f'<path d="M {X0 + SC * t},{AY} L {X0 + SC * t},{AY + 9}"/>' for t in range(0, 11, 2))
    s.append(stroke_g(uid, ticks, INK, 1.8))
    for t in range(0, 11, 2):
        s.append(hand(X0 + SC * t, AY + 30, str(t), INK_2, 19, "middle", 500))
    s.append(hand(X0 - 14, AY + 30, "mean absolute error, minutes", INK_2, 19, "end", 500))
    s.append(hand(856, H - 20, "pencil bars use no model at all", GHOST_2, 20, "end", 500))

    s.append("</svg>")
    return "".join(s)


HEADER = """{%- comment -%}
  Hand-drawn sketch for Part 1 of the data science pipeline series. GENERATED by
  tools/gen_sketch_ds01.py, which borrows its pens and paper from gen_sketch.py --
  change the generator and re-run it rather than nudging coordinates in here:

      python3 tools/gen_sketch_ds01.py _includes

  Pens: purple = regression, green = classification, amber = unsupervised,
  blue = what is handed over or measured, red = feedback and stop signs.
{%- endcomment -%}
"""

if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    for name, fn in (("diagram-ds01-map", map_figure),
                     ("diagram-ds01-track", track_figure),
                     ("diagram-ds01-ladder", ladder_figure)):
        with open(f"{out}/{name}.html", "w", encoding="utf-8") as f:
            f.write(HEADER + fn() + "\n")
    print("wrote includes to", out)
