#!/usr/bin/env python3
"""
Generates the flow chart on the "pipeline on one sheet" page.

    python3 tools/gen_sketch_sheet.py _includes

Every word in the boxes comes from _data/pipeline_sheet.json, which also feeds the
two tables and the pop-up details on the page, so edit the text there. Paper, pens
and wobble filters come from gen_sketch.py and gen_sketch_xgb.py.

Pens: blue = what a step hands on, amber = the cloud service, red = going back.
"""
import json
from pathlib import Path

from gen_sketch import BLUE, GHOST_2, INK, INK_2, RED, hand, stroke_g
from gen_sketch_xgb import AMBER, arrow, box, open_svg

DATA = json.loads((Path(__file__).resolve().parent.parent / "_data/pipeline_sheet.json").read_text("utf-8"))
STEPS = {s["n"]: s for s in DATA["steps"]}
NEEDS = {d["id"]: d for d in DATA["needs"]}

W, BW, BH, GAP, X0, Y0, ROW = 880, 184, 200, 26, 18, 74, 268
COL = [X0 + i * (BW + GAP) for i in range(4)]
# (step, column, row); step 10 is two columns wide. Rows snake: right, left, right ...
PLACE = [(1, 0, 0), (2, 1, 0), (3, 2, 0), (4, 3, 0), (5, 3, 1), (6, 2, 1), (7, 1, 1), (8, 0, 1),
         (9, 0, 2), (10, 1, 2), (11, 3, 2), (12, 3, 3), (13, 2, 3), (14, 1, 3), (15, 0, 3),
         (16, 0, 4), (17, 1, 4), (18, 2, 4), (19, 3, 4)]


def node(uid, s, n, x, y, w):
    d = STEPS[n]
    parts = d["parts"]
    where = f"Part {parts[0]}" if len(parts) == 1 else "Parts " + (
        f"{parts[0]} to {parts[-1]}" if len(parts) > 2 else f"{parts[0]}, {parts[1]}")
    s.append(f'<a href="#step-{n}" class="ps-node" data-step="{n}" aria-label="Step {n}: {d["title"]}. Details below.">')
    s.append(box(uid, x, y, w, BH, INK, 1.9))
    s.append(hand(x + 12, y + 27, str(n), INK, 24, weight=700))
    s.append(hand(x + w - 12, y + 26, where, INK_2, 18, "end", 500))
    s.append(hand(x + 12, y + 53, d["title"], INK, 23, weight=700))
    s.append(hand(x + 12, y + 76, "&#8594; " + d["makes"], BLUE, 19, weight=500))
    if n == 10:
        for i, (a, b) in enumerate((("6 regression", "(a number)"), ("7 classification", "(a class)"),
                                    ("8 unsupervised", "(no answer column)"))):
            s.append(hand(x + 200, y + 53 + 46 * i, a, INK, 21))
            s.append(hand(x + 212, y + 74 + 46 * i, b, INK_2, 18, weight=500))
        s.append(hand(x + 12, y + 99, "(scikit-learn, LightGBM,", INK_2, 18, weight=500))
        s.append(hand(x + 12, y + 119, "XGBoost, statsmodels)", INK_2, 18, weight=500))
    for i, t in enumerate(d["tool_lines"]):
        s.append(hand(x + 12, y + 99 + 20 * i, t, INK_2, 18, weight=500))
    if d["cloud"]:
        for i, (who, name) in enumerate(zip(("AWS", "Google", "Azure"), NEEDS[d["cloud"]]["short"])):
            s.append(hand(x + 12, y + 145 + 20 * i, f"{who}: {name}", AMBER, 18, weight=500))
    else:
        s.append(hand(x + 12, y + 145, "no cloud needed", GHOST_2, 18, weight=500))
    s.append("</a>")


def sheet():
    uid, H = "psheet", Y0 + 4 * ROW + BH + 50
    walk = " ".join(f'{n}, {STEPS[n]["title"]}, which hands on {STEPS[n]["makes"]}.' for n in STEPS)
    s = open_svg(uid, W, H, "The whole data science pipeline as nineteen numbered steps",
                 "A flow chart that snakes down the sheet in five rows. " + walk + " Step 10 splits into "
                 "regression, classification and unsupervised. Red arrows go back: from step 12 to step 7 "
                 "with a new test month if the model is not good enough, from step 19 to step 11 to retrain, "
                 "and from step 19 to step 5 when the data itself has changed. The tables below hold the "
                 "tools and the AWS, Google and Azure service for each step.")
    s[0] = s[0].replace('role="img"', 'role="group"')     # it contains links

    s.append(hand(X0 + 2, 46, "blue: what you end up with", BLUE, 21))
    s.append(hand(262, 46, "(in brackets: common tools)", INK_2, 21))
    s.append(hand(522, 46, "amber: the cloud service", AMBER, 21))
    s.append(hand(834, 46, "red: going back", RED, 21, "end"))

    at = {}
    for n, c, r in PLACE:
        w = 2 * BW + GAP if n == 10 else BW
        at[n] = (COL[c], Y0 + r * ROW, w)
        node(uid, s, n, *at[n])

    for (a, _, ra), (b, _, rb) in zip(PLACE, PLACE[1:]):
        (xa, ya, wa), (xb, yb, wb) = at[a], at[b]
        if ra != rb:
            x = xa + wa / 2
            s.append(arrow(uid, f"M {x},{ya + BH + 4} L {x},{yb - 6}", INK, "i", 2.4))
        elif xb > xa:
            s.append(arrow(uid, f"M {xa + wa + 2},{ya + 100} L {xb - 4},{yb + 100}", INK, "i", 2.4))
        else:
            s.append(arrow(uid, f"M {xa - 2},{ya + 100} L {xb + wb + 4},{yb + 100}", INK, "i", 2.4))

    # -- going back ------------------------------------------------------------
    right = COL[3] + BW
    y19, y11, y5 = at[19][1], at[11][1], at[5][1]

    def back(x, y0, y1):
        d = f"M {right + 3},{y0} L {x - 8},{y0} Q {x},{y0} {x},{y0 - 8} L {x},{y1 + 8} Q {x},{y1} {x - 8},{y1} L {right + 5},{y1}"
        s.append(stroke_g(uid, f'<path d="{d}" marker-end="url(#{uid}-ar)"/>', RED, 2.1, "pen", 1.0, "9 7"))
    back(848, y19 + 70, y11 + 120)
    back(864, y19 + 120, y5 + 120)
    s.append(hand(right, y19 - 26, "error up or drift: retrain", RED, 20, "end"))
    s.append(hand(right, y11 - 26, "data changed: fix the rules", RED, 20, "end"))
    s.append(hand(COL[3] + BW / 2 - 16, at[12][1] - 26, "not good enough at 12? back to 7, with a new test month",
                  RED, 20, "end"))
    s.append("</svg>")
    return "".join(s)


HEADER = """{%- comment -%}
  Hand-drawn flow chart for /blog/pipeline-sheet/. GENERATED by
  tools/gen_sketch_sheet.py from _data/pipeline_sheet.json -- edit those and
  re-run rather than changing this file:

      python3 tools/gen_sketch_sheet.py _includes
{%- endcomment -%}
"""

if __name__ == "__main__":
    import sys
    with open(f"{sys.argv[1]}/diagram-pipeline-sheet.html", "w", encoding="utf-8") as f:
        f.write(HEADER + sheet() + "\n")
    print("wrote the sheet to", sys.argv[1])
