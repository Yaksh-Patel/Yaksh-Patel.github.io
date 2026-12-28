#!/usr/bin/env python3
"""
Generates the hand-drawn sketches for Part 3 of the data science pipeline series.

    python3 tools/gen_sketch_ds03.py _includes

Paper, pens and helpers come from gen_sketch.py and gen_sketch_xgb.py. Every number
below was measured by parts/part03_*.py in the companion project (results/part03.json).
"""
from gen_sketch import (BLUE, GHOST, GHOST_2, GREEN, INK, INK_2, PURPLE, RED,
                        hand, hatch, stroke_g)
from gen_sketch_xgb import FILL, arrow, box, open_svg

CREASE = "#cfc5aa"


def hatched(uid, cid, x, y, w, h, color, step=6, opacity=0.6, width=1.1):
    return (f'<clipPath id="{uid}-{cid}"><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}"/></clipPath>'
            f'<g clip-path="url(#{uid}-{cid})">'
            + hatch(uid, x - 6, y - 6, x + w + 6, y + h + 6, step, color, width, opacity) + "</g>")


def rect_outline(uid, x, y, w, h, color, width=1.6):
    return stroke_g(uid, f'<path d="M {x:.1f},{y:.1f} L {x+w:.1f},{y:.1f} L {x+w:.1f},{y+h:.1f} '
                         f'L {x:.1f},{y+h:.1f} Z"/>', color, width)


# =========================================================================
#  a -- where the data lives and what moves it
# =========================================================================
def architecture():
    uid, W, H = "ds03a", 880, 700
    s = open_svg(uid, W, H, "One data platform: sources, three layers of tables, and the people who read them",
                 "A left-to-right flow. On the left, three kinds of source: files and APIs, application "
                 "databases, and event streams. They reach object storage by three routes: a scheduled batch "
                 "load, change data capture, and a stream consumer. In the middle sits one lake, drawn as three stacked "
                 "layers. Bronze is the raw copy, never edited. An arrow labelled clean and check leads down to "
                 "silver, which holds one tidy row per trip, and a red arrow leaves that step for a "
                 "quarantine table of rejected rows with the reason. An arrow labelled join and aggregate "
                 "leads to gold, one table per use, such as the training table. On the right, "
                 "SQL dashboards, model training and batch scoring read silver and gold through a query engine. "
                 "Under everything are three services that touch every layer: the orchestrator that runs the "
                 "steps in order, the catalogue that says what each table is and who may read it, and "
                 "the checks that stop a bad batch.")
    # sources
    s.append(hand(112, 46, "sources", INK, 27, "middle"))
    src = [(84, "files, APIs", "a new file each month"), (232, "app databases", "rows get updated"),
           (380, "event streams", "one message per event")]
    for y, a, b in src:
        s.append(box(uid, 24, y, 176, 76, INK, 1.8))
        s.append(hand(112, y + 33, a, INK, 24, "middle"))
        s.append(hand(112, y + 58, b, INK_2, 18, "middle", 500))
    # the lake
    s.append(hand(458, 46, "object storage + a table format", PURPLE, 27, "middle"))
    s.append(box(uid, 332, 62, 252, 440, PURPLE, 2.0, "12 9", None, 16))
    layers = [(82, "bronze", "raw copy, never edited"), (242, "silver", "typed, cleaned, one row per trip"),
              (402, "gold", "one table per use")]
    for y, a, b in layers:
        s.append(box(uid, 346, y, 224, 80, PURPLE, 1.9))
        s.append(hand(458, y + 35, a, PURPLE, 27, "middle"))
        s.append(hand(458, y + 62, b, INK_2, 18, "middle", 500))
    s.append(arrow(uid, "M 400,166 L 400,238", PURPLE, "p", 2.0))
    s.append(hand(414, 209, "clean and check", PURPLE, 20))
    s.append(arrow(uid, "M 400,326 L 400,398", PURPLE, "p", 2.0))
    s.append(hand(414, 369, "join, aggregate", PURPLE, 20))
    # routes in
    s.append(arrow(uid, "M 204,122 L 340,122", BLUE, "b", 2.0))
    s.append(hand(266, 110, "batch load", BLUE, 20, "middle"))
    s.append(arrow(uid, "M 204,262 C 262,252 288,200 340,146", BLUE, "b", 2.0))
    s.append(hand(210, 294, "change data", BLUE, 19))
    s.append(hand(210, 315, "capture", BLUE, 19))
    s.append(arrow(uid, "M 204,418 C 322,414 324,270 348,160", BLUE, "b", 2.0))
    s.append(hand(214, 446, "stream", BLUE, 20))
    s.append(hand(214, 467, "consumer", BLUE, 20))
    # quarantine
    s.append(box(uid, 652, 84, 204, 76, RED, 1.9))
    s.append(hand(754, 117, "quarantine", RED, 25, "middle"))
    s.append(hand(754, 143, "rejected rows + the reason", RED, 18, "middle", 500))
    s.append(arrow(uid, "M 548,202 C 600,200 628,176 650,146", RED, "r", 2.0))
    # readers
    s.append(box(uid, 652, 236, 204, 246, GREEN, 1.9))
    s.append(hand(754, 270, "readers", GREEN, 27, "middle"))
    for i, t in enumerate(["SQL and dashboards", "notebooks", "model training", "batch scoring"]):
        s.append(hand(754, 310 + 34 * i, t, INK, 22, "middle"))
    s.append(hand(754, 462, "same tables, any engine", INK_2, 18, "middle", 500))
    s.append(arrow(uid, "M 574,282 L 646,282", GREEN, "g", 2.0))
    s.append(arrow(uid, "M 574,442 L 646,442", GREEN, "g", 2.0))
    # cross-cutting
    under = [("orchestrator", "runs the steps in order,", "retries, fills in the past"),
             ("catalogue", "what each table is, who", "owns it, who may read it"),
             ("checks", "stop a bad batch before", "anyone reads it")]
    s.append(hand(440, 544, "three services that touch every layer", INK_2, 21, "middle", 500))
    for i, (a, b, c) in enumerate(under):
        x = 24 + 284 * i
        s.append(box(uid, x, 560, 264, 112, INK, 1.8))
        s.append(hand(x + 132, 594, a, INK, 25, "middle"))
        s.append(hand(x + 132, 624, b, INK_2, 19, "middle", 500))
        s.append(hand(x + 132, 648, c, INK_2, 19, "middle", 500))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  b -- row files and column files, asked for two columns
# =========================================================================
def columns():
    uid, W, H = "ds03b", 880, 560
    s = open_svg(uid, W, H, "What gets read when you ask for two columns: a CSV against a Parquet file",
                 "Two grids of the same table, twelve rows by eight columns. On the left, a CSV file is "
                 "stored row by row, so reading two columns still means passing over every cell, and the whole grid is "
                 "hatched red. On the right, a Parquet file is stored in row groups, and inside each group column "
                 "by column. The first and third row groups are crossed out because their saved minimum and maximum "
                 "dates show they cannot hold the day asked for. In the middle group only the two "
                 "wanted columns are hatched green. Measured on one million taxi trips, reading two of nineteen "
                 "columns took 0.20 seconds from a 101 megabyte CSV and 0.014 seconds from a 17 megabyte "
                 "Parquet file, before any row group was skipped.")
    C, R, N, M = 40, 24, 8, 12
    LX, RX, GY = 56, 470, 126
    want = (1, 4)
    s.append(hand(LX, 48, "CSV: stored row by row", RED, 28))
    s.append(hand(LX, 76, "to find column 2 you walk past everything", INK_2, 19, weight=500))
    s.append(hand(RX, 48, "Parquet: stored column by column", GREEN, 28))
    s.append(hand(RX, 76, "inside row groups that know their min and max", INK_2, 19, weight=500))
    # left grid
    s.append(hatched(uid, "l", LX, GY, C * N, R * M, RED, 8, 0.5))
    p = "".join(f'<path d="M {LX},{GY+R*j} L {LX+C*N},{GY+R*j}"/>' for j in range(M + 1))
    s.append(stroke_g(uid, p, INK, 1.5))
    p = "".join(f'<path d="M {LX+C*i},{GY} L {LX+C*i},{GY+R*M}"/>' for i in range(N + 1))
    s.append(stroke_g(uid, p, GHOST, 1.0, "pen2"))
    for i in want:
        s.append(hand(LX + C * i + C / 2, GY - 12, "&#8595;", BLUE, 24, "middle"))
        s.append(hand(RX + C * i + C / 2, GY - 12, "&#8595;", BLUE, 24, "middle"))
    s.append(hand(LX + C * 3, GY - 14, "wanted", BLUE, 19, "middle", 500))
    s.append(hand(RX + C * 3, GY - 14, "wanted", BLUE, 19, "middle", 500))
    # right: three row groups
    gh, gap = 84, 18
    for g in range(3):
        y = GY + g * (gh + gap)
        live = g == 1
        for i in range(N):
            if live and i in want:
                s.append(hatched(uid, f"r{i}", RX + C * i, y, C, gh, GREEN, 6, 0.75))
            s.append(rect_outline(uid, RX + C * i + 2, y, C - 4, gh, INK if live else GHOST, 1.5))
        if not live:
            s.append(stroke_g(uid, f'<path d="M {RX},{y+8} L {RX+C*N},{y+gh-8}"/>', GHOST_2, 2.0))
    for g, t in enumerate(["days 1-10", "11-20", "21-31"]):
        s.append(hand(RX + C * N + 8, GY + g * (gh + gap) + gh / 2 + 6, t, GREEN if g == 1 else GHOST_2, 18, weight=500))
    y = GY + 3 * (gh + gap) + 12
    s.append(hand(LX, y + 12, "2 of 19 columns, a million trips:", INK_2, 20, weight=500))
    s.append(hand(LX, y + 46, "101 MB on disk, 0.20 s", BLUE, 28))
    s.append(hand(RX, y + 12, "same question, before skipping groups:", INK_2, 20, weight=500))
    s.append(hand(RX, y + 46, "17 MB on disk, 0.014 s", BLUE, 28))
    s.append(hand(W / 2, H - 22, "asking for the 17th?  the min and max of groups 1 and 3 say no, so they are never opened",
                  INK_2, 20, "middle", 500))
    s.append(stroke_g(uid, f'<path d="M 424,30 L 424,{H-56}"/>', CREASE, 1.2, "pen2", 0.9))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  c -- the reject pile, month against month
# =========================================================================
REJ = {  # per cent of the raw rows, first rule failed; results/part03.json -> cleaning
    "Jan 2024": (PURPLE, [1.18, 1.22, 1.09]),
    "May 2024": (GHOST_2, [1.17, 0.53, 1.47]),
    "Jan 2025": (RED, [1.15, 1.85, 3.67]),
}


def rejects():
    uid, W, H = "ds03c", 880, 560
    s = open_svg(uid, W, H, "Which rule rejects how many rows, in three months",
                 "Grouped bars, as a percentage of each month's raw rows, for January 2024, May 2024 and "
                 "January 2025. Trips under a minute: 1.18, 1.17 and 1.15 per cent, flat. Zero distance: 1.22, "
                 "0.53 and 1.85 per cent. Fare or total not positive: 1.09, 1.47 and 3.67 per cent, more than "
                 "three times as many by January 2025. A note on that last bar says most of it is "
                 "Flex Fare trips with a negative meter fare and a positive total, which look like real trips and not "
                 "refunds. The other three rules together remove under 0.1 per cent in every month.")
    BASE, SC = 440, 88
    s.append(hand(36, 46, "rows each rule rejects, % of the raw month", INK, 28))
    for i, (m, (c, _)) in enumerate(REJ.items()):
        x = 40 + 150 * i
        s.append(hatched(uid, f"k{i}", x, 66, 24, 20, c, 5, 0.8))
        s.append(rect_outline(uid, x, 66, 24, 20, c))
        s.append(hand(x + 34, 84, m, c, 22))
    for t in (1, 2, 3):
        s.append(stroke_g(uid, f'<path d="M 66,{BASE-SC*t} L 846,{BASE-SC*t}"/>', CREASE, 1.1, "pen2", 0.9))
        s.append(hand(54, BASE - SC * t + 6, f"{t}%", INK_2, 19, "end", 500))
    names = [("under a minute", "flat"), ("zero distance", "swings about"),
             ("fare or total not positive", "tripled in a year")]
    for k, (a, b) in enumerate(names):
        gx = 92 + 262 * k
        for i, (c, v) in enumerate(REJ.values()):
            x, h = gx + 70 * i, v[k] * SC
            s.append(hatched(uid, f"b{k}{i}", x, BASE - h, 54, h, c, 6, 0.6))
            s.append(rect_outline(uid, x, BASE - h, 54, h, c, 1.8))
            s.append(hand(x + 27, BASE - h - 9, f"{v[k]:.2f}", c, 21, "middle"))
        s.append(hand(gx + 97, BASE + 32, a, INK, 24, "middle"))
        s.append(hand(gx + 97, BASE + 56, b, INK_2, 19, "middle", 500))
    s.append(stroke_g(uid, f'<path d="M 66,{BASE} L 846,{BASE}"/>', INK, 2.0))
    for i, t in enumerate(["most of this bar is not refunds:", "it is Flex Fare trips with a", "negative meter fare and a",
                           "positive total. They look real."]):
        s.append(hand(480, 98 + 22 * i, t, BLUE, 20))
    s.append(arrow(uid, "M 700,132 C 716,136 730,144 748,158", BLUE, "b", 1.8))
    s.append(hand(W / 2, H - 20, "outside the month, over three hours, 100+ miles: under 0.1% together, every month",
                  INK_2, 20, "middle", 500))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  d -- point in time: what had finished when the prediction was made
# =========================================================================
def point_in_time():
    uid, W, H = "ds03d", 880, 640
    s = open_svg(uid, W, H, "Which trips may feed a feature, judged at the moment of pickup",
                 "A timeline of one route over two days, with each trip drawn as a bar from pickup to drop-off. A "
                 "vertical red line marks now, the pickup we are predicting for, during the second day. Three "
                 "green bars on the first day and one early on the second end before the line: their durations are "
                 "known. One red dashed bar starts before the line and ends after it: it has begun but its duration "
                 "is not known yet. The trip being predicted starts at the line, and one more starts later; both "
                 "are red. A blue bracket over the first day marks what the safe daily feature uses: "
                 "finished days only. A red bracket over the whole second day marks what a same-day average "
                 "wrongly uses. Below, the measured result on March 2024 trips: the same-day average scores a mean "
                 "absolute error of 3.88 minutes against 4.69 for the honest one, and on routes with at most five trips "
                 "that day 3.18 against 9.53.")
    AX, MID, NOW = 452, 432, 640
    s.append(hand(36, 44, "one route, two days: each bar is a trip, pickup to drop-off", INK, 27))
    s.append(hand(236, 86, "yesterday", INK, 23, "middle"))
    s.append(hand(538, 86, "today", INK, 23, "middle"))
    s.append(stroke_g(uid, f'<path d="M {MID},66 L {MID},{AX}"/>', GHOST, 1.8, "pen2", 1, "6 7"))
    done = [(70, 150, 132), (176, 262, 172), (300, 382, 212), (470, 548, 252)]
    for i, (a, b, y) in enumerate(done):
        s.append(hatched(uid, f"g{i}", a, y - 11, b - a, 22, GREEN, 6, 0.7))
        s.append(rect_outline(uid, a, y - 11, b - a, 22, GREEN, 2.0))
    s.append(hand(70, 262, "finished: duration known", GREEN, 22))
    bad = [(588, 706, 292, "still running"), (NOW, 742, 332, "the trip we predict"), (778, 832, 372, "not started")]
    for a, b, y, t in bad:
        s.append(stroke_g(uid, f'<path d="M {a},{y-11} L {b},{y-11} L {b},{y+11} L {a},{y+11} Z"/>', RED, 2.0, "pen", 1, "8 6"))
    s.append(hand(576, 299, "still running", RED, 20, "end"))
    s.append(hand(752, 339, "the one", RED, 20))
    s.append(hand(NOW + 16, 379, "not started yet", RED, 20))
    s.append(stroke_g(uid, f'<path d="M {NOW},104 L {NOW},{AX+6}"/>', RED, 2.8, "pen", 1, "12 8"))
    s.append(hand(NOW + 14, 120, "now: the pickup", RED, 25))
    s.append(hand(NOW + 14, 146, "right of here does not", RED, 19, weight=500))
    s.append(hand(NOW + 14, 168, "exist yet", RED, 19, weight=500))
    s.append(stroke_g(uid, f'<path d="M 44,{AX} L 844,{AX}" marker-end="url(#{uid}-ai)"/>', INK, 2.0))
    # brackets
    by = AX + 26
    s.append(stroke_g(uid, f'<path d="M 50,{by-8} L 50,{by} L {MID-10},{by} L {MID-10},{by-8}"/>', BLUE, 2.0))
    s.append(hand(236, by + 28, "safe: finished days only", BLUE, 23, "middle"))
    s.append(stroke_g(uid, f'<path d="M {MID+10},{by-8} L {MID+10},{by} L 832,{by} L 832,{by-8}"/>', RED, 2.0))
    s.append(hand(636, by + 28, "leak: &#8220;today&#8217;s average&#8221; holds the answer", RED, 23, "middle"))
    # results
    y = 556
    s.append(hand(40, y, "error of the feature alone:", INK, 21))
    s.append(hand(40, y + 40, "routes with 5 trips or fewer:", INK, 21))
    s.append(hand(300, y, "4.69 min", BLUE, 26))
    s.append(hand(300, y + 40, "9.53 min", BLUE, 26))
    s.append(hand(480, y, "3.88 min", RED, 26))
    s.append(hand(480, y + 40, "3.18 min", RED, 26))
    s.append(hand(600, y, "looks better, and is", INK_2, 20, weight=500))
    s.append(hand(600, y + 40, "impossible to have in real life", INK_2, 20, weight=500))
    s.append("</svg>")
    return "".join(s)


HEADER = """{%- comment -%}
  Hand-drawn sketch for Part 3 of the data science pipeline series. GENERATED by
  tools/gen_sketch_ds03.py: change the generator and re-run it, not this file:

      python3 tools/gen_sketch_ds03.py _includes
{%- endcomment -%}
"""

if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    for name, fn in (("diagram-ds03-architecture", architecture), ("diagram-ds03-columns", columns),
                     ("diagram-ds03-rejects", rejects), ("diagram-ds03-point-in-time", point_in_time)):
        with open(f"{out}/{name}.html", "w", encoding="utf-8") as f:
            f.write(HEADER + fn() + "\n")
    print("wrote includes to", out)
