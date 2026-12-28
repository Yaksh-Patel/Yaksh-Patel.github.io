#!/usr/bin/env python3
"""
Sketches for Part 12 (CI/CD and automation) of the data science pipeline series.

    python3 tools/gen_sketch_ds12.py _includes

The numbers in the second and third sheets are copied from results/part12.json in
the companion project (parts/part12_mutants.py and parts/part12_gate.py).
"""
import os
import sys

from gen_sketch import (BLUE, GHOST, GREEN, INK, INK_2, PURPLE, RED, hand,
                        stroke_g)
from gen_sketch_xgb import arrow, box, open_svg


def lines(x, y, rows, color=INK, size=21, gap=26, anchor="start", weight=600):
    return "".join(hand(x, y + gap * i, t, color, size, anchor, weight) for i, t in enumerate(rows))


def diamond(uid, cx, cy, w, h, color):
    p = f"M {cx},{cy-h/2} L {cx+w/2},{cy} L {cx},{cy+h/2} L {cx-w/2},{cy} Z"
    return f'<path d="{p}" fill="#fbf7ec"/>' + stroke_g(uid, f'<path d="{p}"/>', color, 2.2)


# =========================================================================
#  Figure 1 -- three automations, two gates
# =========================================================================
def loops():
    uid, W, H = "ds12a", 880, 900
    s = open_svg(uid, W, H, "Three automations that meet at one gate",
                 "A flow with two starting points at the top. On the left, in green, a pull request "
                 "starts continuous integration: lint and tests; when they pass it is merged. On the "
                 "right, in purple, a schedule, new data or an alert starts continuous training: check "
                 "the data, then train a candidate. Merged code that changes the model also goes "
                 "to training; merged code that changes only the service goes straight down to the build. "
                 "The candidate reaches a diamond, gate 1: is it better than the model in service? No, in "
                 "red: keep the current model. Yes: it goes to the registry as a versioned bundle. Then, in blue, "
                 "continuous delivery builds one image and sends it 5 percent of traffic. Gate 2 asks if the "
                 "canary is healthy. No, in red: roll back to the previous version. Yes: all traffic. A dashed "
                 "line runs from production, through monitoring, back up to the training trigger.")
    # starts
    s.append(hand(200, 44, "CI: someone changes the code", GREEN, 25, "middle"))
    s.append(hand(600, 44, "CT: the world changes the data", PURPLE, 25, "middle"))
    s.append(box(uid, 70, 62, 260, 52, GREEN))
    s.append(hand(200, 96, "pull request", INK, 24, "middle"))
    s.append(box(uid, 450, 62, 300, 52, PURPLE))
    s.append(hand(600, 96, "schedule, new data or an alert", INK, 23, "middle"))
    s.append(arrow(uid, "M 200,118 L 200,146", GREEN, "g"))
    s.append(arrow(uid, "M 600,118 L 600,146", PURPLE, "p"))
    s.append(box(uid, 70, 150, 260, 84, GREEN))
    s.append(lines(200, 184, ["lint, code tests,", "data and feature tests"], INK, 22, 28, "middle"))
    s.append(box(uid, 450, 150, 300, 84, PURPLE))
    s.append(lines(600, 184, ["check the new data,", "then train a candidate"], INK, 22, 28, "middle"))
    s.append(arrow(uid, "M 200,238 L 200,276", GREEN, "g"))
    s.append(box(uid, 70, 280, 260, 52, GREEN))
    s.append(hand(200, 314, "merge to main", INK, 24, "middle"))
    s.append(arrow(uid, "M 334,296 C 400,290 396,212 446,200", GREEN, "g"))
    s.append(lines(346, 340, ["changes", "the model"], GREEN, 20, 22))
    # gate 1
    s.append(arrow(uid, "M 600,238 L 600,284", PURPLE, "p"))
    s.append(diamond(uid, 600, 356, 290, 140, INK))
    s.append(lines(600, 340, ["gate 1", "better than the", "model in service?"], INK, 21, 24, "middle"))
    s.append(arrow(uid, "M 748,356 L 780,356 L 780,440", RED, "r"))
    s.append(hand(764, 344, "no", RED, 23))
    s.append(lines(784, 462, ["keep the", "current one"], RED, 21, 24, "middle"))
    s.append(arrow(uid, "M 600,430 L 600,478", INK, "i"))
    s.append(hand(612, 460, "yes", INK, 23))
    s.append(box(uid, 480, 482, 240, 58, PURPLE))
    s.append(hand(600, 519, "registry: bundle v1.1.0", INK, 23, "middle"))
    # CD
    s.append(hand(60, 566, "CD: ship it, a little at a time", BLUE, 25))
    s.append(arrow(uid, "M 130,336 L 130,532", GREEN, "g"))
    s.append(lines(142, 440, ["changes only", "the service"], GREEN, 20, 22))
    s.append(box(uid, 60, 590, 300, 84, BLUE))
    s.append(lines(210, 624, ["build one image,", "code + model inside"], INK, 22, 28, "middle"))
    s.append(arrow(uid, "M 520,544 C 500,600 430,622 366,630", INK, "i"))
    s.append(arrow(uid, "M 210,678 L 210,716", BLUE, "b"))
    s.append(box(uid, 60, 720, 300, 84, BLUE))
    s.append(lines(210, 754, ["smoke test, then", "5% of real traffic"], INK, 22, 28, "middle"))
    s.append(arrow(uid, "M 364,762 L 404,762", BLUE, "b"))
    s.append(diamond(uid, 520, 762, 226, 130, INK))
    s.append(lines(520, 758, ["gate 2", "still healthy?"], INK, 21, 26, "middle"))
    s.append(arrow(uid, "M 636,762 L 686,762", INK, "i"))
    s.append(hand(642, 750, "yes", INK, 23))
    s.append(box(uid, 690, 732, 150, 60, BLUE))
    s.append(hand(765, 769, "100%", INK, 25, "middle"))
    s.append(arrow(uid, "M 520,830 L 520,860 L 366,860", RED, "r"))
    s.append(hand(532, 852, "no", RED, 23))
    s.append(hand(352, 867, "roll back to the last version", RED, 22, "end"))
    # monitoring loop
    s.append(stroke_g(uid, f'<path d="M 832,728 C 858,560 868,240 846,130 C 838,96 800,86 756,88" '
                      f'marker-end="url(#{uid}-ap)"/>', PURPLE, 2.0, dash="9 8"))
    s.append(lines(822, 600, ["monitoring", "starts it", "again"], PURPLE, 21, 24, "end"))
    s.append("</svg>")
    return "\n".join(s)


# =========================================================================
#  Figure 2 -- which test caught which bug (results/part12.json, "mutants_first_run")
# =========================================================================
def mutants():
    uid, W, H = "ds12b", 880, 640
    rows = [("refunds kept in the data", 1, 0, 0), ("stray dates kept", 1, 0, 0),
            ("weekday numbers off by one", 0, 0, 0), ("mean instead of median", 0, 1, 0),
            ("trip distance leaked in", 0, 3, 0), ("no fallback for new routes", 0, 2, 3),
            ("miles turned into kilometres", 0, 1, 0), ("late means 10+, not over 10", 0, 1, 0)]
    s = open_svg(uid, W, H, "Eight planted bugs against three test files",
                 "A hand-drawn grid. Each row is a bug planted in the code on purpose; the three columns are "
                 "the data tests, the feature tests and the model tests; each cell says how many tests failed. "
                 "Data tests caught refunds and stray dates, one failure each. Feature tests caught mean instead "
                 "of median with 1, trip distance leaked in with 3, no fallback for new routes with 2, miles turned "
                 "into kilometres with 1, and the late boundary with 1. Model tests caught only the missing "
                 "fallback, with 3. One row, weekday numbers off by one, is empty and marked in red: nobody noticed.")
    X = [500, 630, 760]
    s.append(hand(40, 66, "the bug I planted", INK_2, 23))
    for x, t in zip(X, ["data", "feature", "model"]):
        s.append(lines(x, 48, [t, "tests"], INK, 24, 26, "middle"))
    s.append(stroke_g(uid, '<path d="M 36,92 L 842,92"/>', INK, 2.0))
    for i, (name, *hits) in enumerate(rows):
        y = 134 + 56 * i
        missed = not any(hits)
        s.append(hand(40, y, name, RED if missed else INK, 25))
        if i:
            s.append(stroke_g(uid, f'<path d="M 36,{y-36} L 842,{y-36}"/>', GHOST, 1.0, "pen2", 0.6))
        for x, n in zip(X, hits):
            if n:
                s.append(stroke_g(uid, f'<path d="M {x-26},{y-9} l 8,10 l 16,-24"/>', GREEN, 3.0))
                s.append(hand(x + 12, y, str(n), GREEN, 25))
            elif not missed:
                s.append(hand(x, y - 2, "·", GHOST, 26, "middle"))
        if missed:
            s.append(box(uid, 452, y - 28, 380, 38, RED, 2.0, None, None, 14))
            s.append(hand(642, y - 2, "nobody noticed", RED, 24, "middle"))
    s.append(stroke_g(uid, '<path d="M 36,558 L 842,558"/>', INK, 2.0))
    s.append(hand(40, 594, "the number beside a tick is how many tests failed", BLUE, 21, weight=500))
    s.append(hand(40, 620, "the model tests saw one bug in eight: a good score hides a lot", BLUE, 21, weight=500))
    s.append("</svg>")
    return "\n".join(s)


# =========================================================================
#  Figure 3 -- the gate, on a ruler (results/part12.json, "gate")
# =========================================================================
def gate():
    uid, W, H = "ds12c", 880, 560
    X0, SC = 300.0, 1900.0                       # zero difference, units per minute

    def px(v):
        return X0 + SC * v
    s = open_svg(uid, W, H, "Three candidates measured against the model in service",
                 "A ruler of the change in mean absolute error, in minutes, from minus 0.12 on the left, better, to plus "
                 "0.12 on the right, worse. A solid vertical line marks zero, no change, and a dashed red line marks the "
                 "agreed margin at plus 0.05. Candidate one, April added, has its whole 95 percent interval between "
                 "minus 0.104 and minus 0.080: promote. Candidate two, only a new random seed, sits on zero, from minus 0.006 to "
                 "plus 0.004: no real change. Candidate three, April added but Brooklyn pickups lost, runs from plus 0.063 "
                 "to plus 0.108, past the margin, and its Brooklyn error is up 116 percent: rejected.")
    top, base = 92, 440
    s.append(f'<rect x="{px(0.05):.0f}" y="{top}" width="{px(0.125)-px(0.05):.0f}" height="{base-top}" fill="{RED}" opacity="0.07"/>')
    s.append(stroke_g(uid, f'<path d="M {px(-0.125):.0f},{base} L {px(0.125):.0f},{base}"/>', INK, 2.2))
    for v in (-0.10, -0.05, 0, 0.05, 0.10):
        s.append(stroke_g(uid, f'<path d="M {px(v):.0f},{base} l 0,9"/>', INK, 2.0))
        s.append(hand(px(v), base + 34, "0" if v == 0 else f"{v:+.2f}".replace("-", "−"), INK, 21, "middle"))
    s.append(stroke_g(uid, f'<path d="M {px(0)},{top} L {px(0)},{base}"/>', INK, 2.0))
    s.append(stroke_g(uid, f'<path d="M {px(0.05):.0f},{top} L {px(0.05):.0f},{base}"/>', RED, 2.2, dash="8 7"))
    s.append(lines(px(0), 52, ["the model", "in service"], INK, 21, 24, "middle"))
    s.append(lines(px(0.05) + 4, 52, ["the most", "we allow"], RED, 21, 24, "middle"))
    rows = [("April added", -0.104, -0.092, -0.080, GREEN, ["promote:", "clearly better"], 160),
            ("only a new seed", -0.006, -0.001, 0.004, INK_2, ["passes, but", "nothing gained"], 270),
            ("April added, Brooklyn lost", 0.063, 0.086, 0.108, RED, ["rejected:", "Brooklyn +116%"], 380)]
    for name, lo, mid, hi, c, verdict, y in rows:
        s.append(stroke_g(uid, f'<path d="M {px(lo):.1f},{y} L {px(hi):.1f},{y} M {px(lo):.1f},{y-9} l 0,18 '
                          f'M {px(hi):.1f},{y-9} l 0,18"/>', c, 3.0))
        s.append(f'<circle cx="{px(mid):.1f}" cy="{y}" r="6.5" fill="{c}"/>')
        s.append(lines(590, y - 6, verdict, c, 24, 27))
    s.append(hand(64, 134, "April added", GREEN, 24))
    s.append(hand(272, 278, "only a new seed", INK_2, 24, "end"))
    s.append(hand(282, 388, "April added, Brooklyn lost", RED, 24, "end"))
    s.append(arrow(uid, "M 230,510 L 84,510", GREEN, "g"))
    s.append(hand(244, 517, "better", GREEN, 23))
    s.append(hand(372, 517, "worse", RED, 23, "end"))
    s.append(arrow(uid, "M 386,510 L 530,510", RED, "r"))
    s.append(hand(560, 512, "change in error on May 2024, minutes", BLUE, 21, weight=500))
    s.append(hand(560, 538, "bars: 95% interval, resampling days", BLUE, 21, weight=500))
    s.append("</svg>")
    return "\n".join(s)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "_includes"
    for name, fn in (("loops", loops), ("mutants", mutants), ("gate", gate)):
        with open(os.path.join(out, f"diagram-ds12-{name}.html"), "w", encoding="utf-8") as f:
            f.write(fn() + "\n")
        print("wrote", f"diagram-ds12-{name}.html")
