#!/usr/bin/env python3
"""
Generates the flow chart on the "LLM app on one sheet" page.

    python3 tools/gen_sketch_llm_sheet.py _includes

Every word in the boxes comes from _data/llm_sheet.json, which also feeds the two
tables and the pop-up details on the page, so edit the text there. Paper, pens and
wobble filters come from gen_sketch.py and gen_sketch_xgb.py, as on the pipeline sheet.

Pens: blue = what a step hands on, amber = the cloud service, red = going back.
"""
import json
from pathlib import Path

from gen_sketch import BLUE, GHOST_2, INK, INK_2, RED, hand, stroke_g
from gen_sketch_xgb import AMBER, arrow, box, open_svg

DATA = json.loads((Path(__file__).resolve().parent.parent / "_data/llm_sheet.json").read_text("utf-8"))
STEPS = {s["n"]: s for s in DATA["steps"]}
NEEDS = {d["id"]: d for d in DATA["needs"]}

W, BW, BH, GAP, X0, Y0, ROW = 880, 184, 200, 26, 18, 112, 268
COL = [X0 + i * (BW + GAP) for i in range(4)]
# (step, column, row); the steps in WIDE are two columns wide. Rows snake: right, left, right ...
PLACE = [(1, 0, 0), (2, 1, 0), (3, 2, 0), (4, 3, 0), (5, 3, 1), (6, 1, 1), (7, 0, 1),
         (8, 0, 2), (9, 1, 2), (10, 2, 2), (11, 3, 2), (12, 3, 3), (13, 1, 3), (14, 0, 3),
         (15, 0, 4), (16, 1, 4), (17, 2, 4), (18, 3, 4)]
# The right half of a wide box: what the step is made of.
WIDE = {6: (("by keywords", "(the same words)"), ("by meaning", "(embeddings)"),
            ("by both", "(combine the two ranks)")),
        13: (("correct?", "(says what it should)"), ("supported?", "(the sources say so)"),
             ("refused when it should?", "(no answer in the docs)"))}


def node(uid, s, n, x, y, w):
    d = STEPS[n]
    parts = d["parts"]
    where = f"Part {parts[0]}" if len(parts) == 1 else f"Parts {parts[0]}, {parts[1]}"
    s.append(f'<a href="#step-{n}" class="ps-node" data-step="{n}" aria-label="Step {n}: {d["title"]}. Details below.">')
    s.append(box(uid, x, y, w, BH, INK, 1.9))
    s.append(hand(x + 12, y + 27, str(n), INK, 24, weight=700))
    s.append(hand(x + w - 12, y + 26, where, INK_2, 18, "end", 500))
    s.append(hand(x + 12, y + 53, d["title"], INK, 23, weight=700))
    s.append(hand(x + 12, y + 76, "&#8594; " + d["makes"], BLUE, 19, weight=500))
    for i, (a, b) in enumerate(WIDE.get(n, ())):
        s.append(hand(x + 206, y + 53 + 48 * i, a, INK, 21))
        s.append(hand(x + 218, y + 74 + 48 * i, b, INK_2, 18, weight=500))
    for i, t in enumerate(d["tool_lines"]):
        s.append(hand(x + 12, y + 99 + 20 * i, t, INK_2, 18, weight=500))
    if d["cloud"]:
        for i, (who, name) in enumerate(zip(("AWS", "Google", "Azure"), NEEDS[d["cloud"]]["short"])):
            s.append(hand(x + 12, y + 145 + 20 * i, f"{who}: {name}", AMBER, 18, weight=500))
    else:
        s.append(hand(x + 12, y + 145, "no cloud needed", GHOST_2, 18, weight=500))
    s.append("</a>")


def sheet():
    uid, H = "lsheet", Y0 + 4 * ROW + BH + 34
    walk = " ".join(f'{n}, {STEPS[n]["title"]}, which hands on {STEPS[n]["makes"]}.' for n in STEPS)
    s = open_svg(uid, W, H, "Building an LLM app as eighteen numbered steps",
                 "A flow chart that snakes down the sheet in five rows. " + walk + " Step 6 can search by "
                 "keywords, by meaning or by both. Step 13 marks whether an answer is correct, whether the "
                 "sources support it, and whether the app refused when it should. Two red arrows go back: from "
                 "step 13 to step 6, because a wrong answer often starts with a search that missed, and from "
                 "step 18 to step 3, where each new failure becomes a test question. The tables below hold the "
                 "tools and the AWS, Google and Azure service for each step. No cloud service was run.")
    s[0] = s[0].replace('role="img"', 'role="group"')     # it contains links

    s.append(hand(X0 + 2, 40, "blue: what you end up with", BLUE, 21))
    s.append(hand(248, 40, "(in brackets: what I used)", INK_2, 21))
    s.append(hand(478, 40, "amber: cloud service, not run", AMBER, 21))
    s.append(hand(850, 40, "red: going back", RED, 21, "end"))

    at = {}
    for n, c, r in PLACE:
        w = 2 * BW + GAP if n in WIDE else BW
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

    # -- going back: both run up the right margin, in the gaps between the rows ---
    def back(d):
        s.append(stroke_g(uid, f'<path d="{d}" marker-end="url(#{uid}-ar)"/>', RED, 2.1, "pen", 1.0, "9 7"))
    right = COL[3] + BW
    foot13, foot6 = at[13][1] + BH, at[6][1] + BH
    x13, x6, x3 = at[13][0] + at[13][2] / 2, at[6][0] + 90, at[3][0] + BW / 2
    low, mid, top, y18 = foot13 + 34, foot6 + 38, Y0 - 26, at[18][1] + 100
    back(f"M {x13},{foot13 + 4} L {x13},{low - 8} Q {x13},{low} {x13 + 8},{low} L 840,{low} Q 848,{low} 848,{low - 8} "
         f"L 848,{mid + 8} Q 848,{mid} 840,{mid} L {x6 + 8},{mid} Q {x6},{mid} {x6},{mid - 8} L {x6},{foot6 + 6}")
    back(f"M {right + 3},{y18} L 856,{y18} Q 864,{y18} 864,{y18 - 8} L 864,{top + 8} Q 864,{top} 856,{top} "
         f"L {x3 + 8},{top} Q {x3},{top} {x3},{top + 8} L {x3},{Y0 - 6}")
    s.append(hand(right, mid - 11, "wrong answer at 13? check the search first", RED, 20, "end"))
    s.append(hand(x3 - 14, top + 6, "a new failure at 18 becomes a test question", RED, 20, "end"))
    s.append("</svg>")
    return "".join(s)


HEADER = """{%- comment -%}
  Hand-drawn flow chart for /blog/llm-sheet/. GENERATED by
  tools/gen_sketch_llm_sheet.py from _data/llm_sheet.json -- edit those and
  re-run rather than changing this file:

      python3 tools/gen_sketch_llm_sheet.py _includes
{%- endcomment -%}
"""

if __name__ == "__main__":
    import sys
    with open(f"{sys.argv[1]}/diagram-llm-sheet.html", "w", encoding="utf-8") as f:
        f.write(HEADER + sheet() + "\n")
    print("wrote the sheet to", sys.argv[1])
