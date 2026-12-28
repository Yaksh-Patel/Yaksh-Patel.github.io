#!/usr/bin/env python3
"""
Generates the hand-drawn sketches for Part 3 of the LLM app series (evaluation and the judge).

    python3 tools/gen_sketch_llm3.py _includes

Every number is copied from the companion project ds-docs-rag: results/summary.json
(scores, intervals, paired differences), results/judge_check.json (judge against the two
markers) and counts of rows in results/marked_*.jsonl and results/judged_*.jsonl.
"""
import sys
from pathlib import Path

from gen_sketch import BLUE, GHOST_2, GREEN, INK, INK_2, PURPLE, RED, hand, polyline, stroke_g
from gen_sketch_xgb import AMBER, open_svg


def line(uid, pts, color, width=2.2, dash=None, f="pen", opacity=1.0):
    return stroke_g(uid, f'<path d="{polyline(pts)}"/>', color, width, f, opacity, dash)


def dot(x, y, color, r=8, fill=True):
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color if fill else "none"}" '
            f'stroke="{color}" stroke-width="1.8"/>')


def sq(x, y, color, s=20, fill=True):
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{s}" height="{s}" rx="3" fill="{color if fill else "none"}" '
            f'stroke="{color}" stroke-width="1.8"/>')


def block(x0, y0, n, rows, step, draw):
    """n marks filled column by column; returns the svg and the block's width."""
    out = [draw(x0 + step * (i // rows), y0 + step * (i % rows)) for i in range(n)]
    return "".join(out), step * ((n - 1) // rows) + step


# =========================================================================
#  a -- the same 83 questions, two models: why the paired interval is narrower
# =========================================================================
def paired_figure():
    uid, W, H = "llm3a", 880, 640
    both, only9, only4, neither = 54, 7, 1, 21          # marked_rag9b / marked_rag4b, 83 test questions
    s = open_svg(uid, W, H, "The same 83 questions answered by two models, and the two ways to put an interval on the gap",
                 "Top: 83 dots, one per test question, in four groups. On 54 questions both the 9B and the 4B model gave a "
                 "good answer. On 21 neither did. On 7 only the 9B model did, and on 1 only the 4B model did. Only those "
                 "8 questions can move the difference between the models. Bottom left: each model's score with its own "
                 "95 percent interval on a scale from 50 to 90 percent. The 4B model is at 66.3 percent, interval 55.4 to "
                 "75.9; the 9B model is at 73.5 percent, interval 63.9 to 81.9. The two intervals overlap for most of "
                 "their length. Bottom right: the difference taken question by question, 7.2 points, with interval 1.2 "
                 "to 13.3 points, which does not reach zero.")
    s.append(hand(40, 46, "83 test questions, one dot each, answered by both models", INK, 27))
    step, rows, y0, x = 26, 6, 96, 70
    groups = ((both, GREEN, True, "both good: 54", "below"), (only9, PURPLE, True, "only the 9B: 7", "below"),
              (only4, AMBER, True, "only the 4B: 1", "above"), (neither, GHOST_2, False, "neither: 21", "below"))
    for n, col, fill, label, where in groups:
        g, w = block(x + 10, y0 + 10, n, rows, step, lambda a, b, c=col, f=fill: dot(a, b, c, 8, f))
        s.append(g)
        cx = x + 10 + (w - step) / 2
        s.append(hand(cx, y0 + rows * step + 30 if where == "below" else y0 - 14, label, col if fill else INK_2, 23, "middle"))
        x += w + 96
    s.append(line(uid, [(396, 296), (396, 316), (572, 316), (572, 296)], BLUE, 1.6, None, "pen2"))
    s.append(hand(484, 344, "only these 8 can move the gap", BLUE, 23, "middle"))

    s.append(line(uid, [(40, 372), (840, 372)], "#cfc5aa", 1.2, None, "pen2"))
    # left: separate intervals
    s.append(hand(40, 408, "each score with its own interval", INK, 25))
    ax = lambda v: 60 + (v - 50) / 40 * 340
    yb = 560
    s.append(line(uid, [(ax(50), yb), (ax(90), yb)], INK_2, 1.6, None, "pen2"))
    for v in (50, 60, 70, 80, 90):
        s.append(line(uid, [(ax(v), yb), (ax(v), yb + 7)], INK_2, 1.4, None, "pen2"))
        s.append(hand(ax(v), yb + 30, f"{v}%", INK_2, 19, "middle", 500))
    for y, col, name, m, lo, hi in ((458, AMBER, "4B", 66.3, 55.4, 75.9), (512, PURPLE, "9B", 73.5, 63.9, 81.9)):
        s.append(line(uid, [(ax(lo), y), (ax(hi), y)], col, 3.2))
        for e in (lo, hi):
            s.append(line(uid, [(ax(e), y - 8), (ax(e), y + 8)], col, 2.4))
        s.append(dot(ax(m), y, col, 7))
        s.append(hand(ax(lo) - 12, y + 7, name, col, 23, "end"))
    s.append(hand(ax(70), yb + 62, "they overlap: looks like a tie", INK_2, 21, "middle", 500))
    # right: the paired difference
    s.append(hand(500, 408, "the gap, question by question", INK, 25))
    dx = lambda v: 540 + (v + 5) / 25 * 290
    s.append(line(uid, [(dx(-5), yb), (dx(20), yb)], INK_2, 1.6, None, "pen2"))
    for v in (-5, 0, 5, 10, 15, 20):
        s.append(line(uid, [(dx(v), yb), (dx(v), yb + 7)], INK_2, 1.4, None, "pen2"))
        s.append(hand(dx(v), yb + 30, f"{v:+d}" if v else "0", INK_2, 19, "middle", 500))
    s.append(line(uid, [(dx(0), 430), (dx(0), yb)], RED, 1.8, "7 7", "pen2"))
    s.append(hand(dx(0) - 8, 446, "no gap", RED, 20, "end"))
    y = 486
    s.append(line(uid, [(dx(1.2), y), (dx(13.3), y)], BLUE, 3.2))
    for e in (1.2, 13.3):
        s.append(line(uid, [(dx(e), y - 8), (dx(e), y + 8)], BLUE, 2.4))
    s.append(dot(dx(7.2), y, BLUE, 7))
    s.append(hand(dx(7.2), y - 18, "+7.2 points", BLUE, 23, "middle"))
    s.append(hand(dx(7.2), y + 36, "1.2 to 13.3", BLUE, 21, "middle", 500))
    s.append(hand(dx(7.5), yb + 62, "clear of zero: a real gap, if a small one", INK_2, 21, "middle", 500))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  b -- the local judge against two blind markers, 72 answers
# =========================================================================
def judge_figure():
    uid, W, H = "llm3b", 880, 600
    yy, yn, ny, nn, split = 36, 10, 1, 21, 4            # results/judge_check.json, "correct"
    s = open_svg(uid, W, H, "The local judge against two blind markers on 72 answers",
                 "A two by two table drawn with one square per answer, for the 68 answers on which the two blind "
                 "markers agreed with each other. Columns: both markers said fully correct, 37 answers; both markers "
                 "said not fully correct, 31 answers. Rows: what the local judge said. The judge said correct on 36 "
                 "of the 37 the markers passed and missed 1. Of the 31 the markers failed, the judge also failed 21 but "
                 "passed 10, drawn in red: these are the generous marks. Underneath: on the 4 remaining answers the two "
                 "markers disagreed with each other, and the judge said correct on all 4. Share marked fully correct: "
                 "judge 69 percent, marker A 56 percent, marker B 53 percent.")
    s.append(hand(40, 44, "72 answers, one square each: the judge against two blind markers", INK, 26))
    X1, X2, Y1, Y2, step = 250, 560, 150, 330, 28
    s.append(hand(X1 + 126, 96, "both markers: correct", GREEN, 24, "middle"))
    s.append(hand(X1 + 126, 122, "37 answers", INK_2, 20, "middle", 500))
    s.append(hand(X2 + 126, 96, "both markers: not correct", INK, 24, "middle"))
    s.append(hand(X2 + 126, 122, "31 answers", INK_2, 20, "middle", 500))
    s.append(hand(40, Y1 + 50, "judge says", INK_2, 21, weight=500))
    s.append(hand(40, Y1 + 78, "correct", INK, 26))
    s.append(hand(40, Y2 + 50, "judge says", INK_2, 21, weight=500))
    s.append(hand(40, Y2 + 78, "not correct", INK, 26))
    s.append(line(uid, [(X2 - 30, 80), (X2 - 30, Y2 + 130)], "#cfc5aa", 1.3, None, "pen2"))
    s.append(line(uid, [(30, Y2 - 26), (850, Y2 - 26)], "#cfc5aa", 1.3, None, "pen2"))
    s.append(block(X1, Y1, yy, 4, step, lambda a, b: sq(a, b, GREEN))[0])
    s.append(hand(X1, Y1 + 4 * step + 22, "36 agree", GREEN, 22))
    s.append(block(X2, Y1, yn, 4, step, lambda a, b: sq(a, b, RED))[0])
    s.append(hand(X2 + 3 * step + 14, Y1 + 34, "10 passed by the judge,", RED, 23))
    s.append(hand(X2 + 3 * step + 14, Y1 + 62, "failed by both markers", RED, 23))
    s.append(block(X1, Y2, ny, 4, step, lambda a, b: sq(a, b, AMBER))[0])
    s.append(hand(X1 + step + 10, Y2 + 17, "1 failed by the judge,", AMBER, 22))
    s.append(hand(X1 + step + 10, Y2 + 43, "passed by both markers", AMBER, 22))
    s.append(block(X2, Y2, nn, 4, step, lambda a, b: sq(a, b, GHOST_2, fill=False))[0])
    s.append(hand(X2, Y2 + 4 * step + 22, "21 agree", INK_2, 22))
    yb = 506
    s.append(block(40, yb - 17, split, 1, step, lambda a, b: sq(a, b, BLUE, fill=False))[0])
    s.append(hand(40 + 4 * step + 10, yb, "4 more: the markers disagreed with each other; the judge said correct on all 4", BLUE, 21, weight=500))
    s.append(hand(W / 2, H - 28, "share marked correct: judge 69%, marker A 56%, marker B 53%", INK, 24, "middle"))
    s.append("</svg>")
    return "".join(s)


FIGURES = {"paired": paired_figure, "judge": judge_figure}

if __name__ == "__main__":
    out = Path(sys.argv[1])
    for name, fn in FIGURES.items():
        (out / f"diagram-llm3-{name}.html").write_text(fn() + "\n")
        print("wrote", name)
