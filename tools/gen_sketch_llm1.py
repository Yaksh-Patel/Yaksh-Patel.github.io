#!/usr/bin/env python3
"""
Generates the hand-drawn sketches for Part 1 of the LLM app series (search).

    python3 tools/gen_sketch_llm1.py _includes

Sketch a is the flow of one question, with example ranks and real counts.
Sketch b is geometry on an example page. Sketch c is drawn from real results.
Every measured number is copied from results/search_test.json, results/summary.json
and results/facts.json in the companion project (ds-docs-rag).
"""
import sys
from pathlib import Path

from gen_sketch import BLUE, GHOST_2, GREEN, INK, INK_2, PURPLE, RED, hand, polyline, stroke_g
from gen_sketch_xgb import AMBER, arrow, box, open_svg


def line(uid, pts, color, width=2.2, dash=None, f="pen", opacity=1.0):
    return stroke_g(uid, f'<path d="{polyline(pts)}"/>', color, width, f, opacity, dash)


def dot(x, y, color, r=5):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}" stroke="{color}" stroke-width="1.6"/>'


# =========================================================================
#  a -- one question, two searches, one list, and where it goes wrong
# =========================================================================
def flow_figure():
    uid, W, H = "llm1a", 880, 830
    s = open_svg(uid, W, H, "One question, two searches, one list",
                 "A flow from top to bottom. A question in the user's words goes to two searches at once. On the left, "
                 "in purple, keyword search (BM25) scores shared words, and rare words count most. On the right, in green, "
                 "search by meaning finds the nearest of 2,261 chunk vectors. Each returns a ranked list; in the example the "
                 "keyword list is C, A, F, B and the meaning list is A, D, C, E. A box in the middle adds one over 60 plus "
                 "rank from each list, which gives the combined order A, C, D, F, B: the chunks found by both searches rise "
                 "to the top. The top five chunks go into the prompt. Two measured outcomes follow, on 67 test questions "
                 "with an answer in the docs: when the right section was in the top five, 51 questions, the 9B model "
                 "got 44 fully right and none wrong; when it was not, 16 questions, it got 2 fully right, 6 wrong and "
                 "refused 5.")
    s.append(hand(40, 44, "one question, two searches, one list", INK, 27))
    s.append(box(uid, 250, 66, 380, 58, INK))
    s.append(hand(440, 103, "a question, in the user's words", INK, 23, "middle"))
    s.append(arrow(uid, "M 330,128 C 300,150 262,160 236,182", PURPLE, "p", 2.2))
    s.append(arrow(uid, "M 550,128 C 580,150 618,160 644,182", GREEN, "g", 2.2))

    for x0, col, name, sub, rows in (
        (60, PURPLE, "keywords (BM25)", "shared words; rare ones count most", "CAFB"),
        (490, GREEN, "meaning (embeddings)", "nearest of 2,261 chunk vectors", "ADCE")):
        s.append(box(uid, x0, 190, 330, 92, col))
        s.append(hand(x0 + 165, 226, name, col, 26, "middle"))
        s.append(hand(x0 + 165, 258, sub, INK_2, 20, "middle", 500))
        for i, c in enumerate(rows):
            y = 322 + 30 * i
            both = c in "AC"
            s.append(hand(x0 + 96, y, f"{i + 1}.", col, 21, "end", 500))
            s.append(hand(x0 + 108, y, f"chunk {c}", INK if both else col, 22 if both else 21, weight=700 if both else 500))
    s.append(hand(60, 322, "its", PURPLE, 19, weight=500))
    s.append(hand(60, 344, "list:", PURPLE, 19, weight=500))
    s.append(hand(490, 322, "its", GREEN, 19, weight=500))
    s.append(hand(490, 344, "list:", GREEN, 19, weight=500))
    s.append(hand(440, 352, "example", INK_2, 19, "middle", 500))
    s.append(hand(440, 374, "ranks", INK_2, 19, "middle", 500))

    s.append(arrow(uid, "M 215,428 C 250,440 296,446 332,464", PURPLE, "p", 2.0))
    s.append(arrow(uid, "M 665,428 C 630,440 584,446 548,464", GREEN, "g", 2.0))
    s.append(box(uid, 230, 470, 420, 96, AMBER))
    s.append(hand(440, 505, "add 1 / (60 + rank) from each list", AMBER, 24, "middle"))
    s.append(hand(440, 541, "A   C   D   F   B", INK, 26, "middle", 700))
    s.append(hand(668, 508, "A and C were", INK_2, 19, weight=500))
    s.append(hand(668, 530, "in both lists,", INK_2, 19, weight=500))
    s.append(hand(668, 552, "so they rise", INK_2, 19, weight=500))

    s.append(arrow(uid, "M 440,570 L 440,602", INK, "i", 2.0))
    s.append(box(uid, 270, 610, 340, 54, INK))
    s.append(hand(440, 645, "top 5 chunks go into the prompt", INK, 23, "middle"))

    s.append(arrow(uid, "M 330,668 C 300,690 270,696 244,716", INK, "i", 1.8))
    s.append(arrow(uid, "M 550,668 C 580,690 610,696 636,716", INK, "i", 1.8))
    s.append(hand(225, 744, "right section in the top 5: 51 questions", BLUE, 21, "middle"))
    s.append(hand(225, 772, "44 fully right, 0 wrong", BLUE, 24, "middle"))
    s.append(hand(655, 744, "not there: 16 questions", RED, 21, "middle"))
    s.append(hand(655, 772, "2 fully right, 6 wrong, 5 refused", RED, 24, "middle"))
    s.append(hand(W / 2, H - 16, "measured on the 67 test questions the docs can answer, 9B answer model", INK_2, 19, "middle", 500))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  b -- one page, cut three ways
# =========================================================================
def cuts_figure():
    uid, W, H = "llm1b", 880, 700
    s = open_svg(uid, W, H, "One page, cut three ways",
                 "An example page of 760 words drawn as a strip, with five headings: an introduction of 60 words, "
                 "section A of 330 words, section B of 40, section C of 50 and section D of 280. Three rows below show "
                 "where each method cuts. By section, in purple: seven chunks, none crossing a heading; long sections are "
                 "split at paragraph breaks and B and C become tiny chunks of their own. Packed, in green: five chunks; "
                 "the end of A, B and C share one chunk of 220 words. Fixed, in amber: four chunks of 220 words, each "
                 "sharing 40 words with the next, cut without looking at the headings. On the right of each row is the "
                 "measured score on 67 test questions, the share with the right section inside 1,000 words of results: "
                 "by section 76%, packed 73%, fixed 72%. The differences are not clear.")
    X0 = 60
    x = lambda w: X0 + w * 0.8                       # 0.8 units per word: 760 words = 608 units
    s.append(hand(40, 44, "one page, cut three ways", INK, 27))
    s.append(hand(40, 74, "an example page: 760 words under five headings", INK_2, 20, weight=500))
    secs = [("intro", 0, 60), ("section A", 60, 330), ("B", 390, 40), ("C", 430, 50), ("section D", 480, 280)]
    s.append(box(uid, x(0), 120, 608, 40, INK, 1.8))
    for name, a, n in secs:
        if a:
            s.append(line(uid, [(x(a), 120), (x(a), 160)], INK, 1.8))
            for y0, y1 in ((166, 172), (234, 280), (364, 410), (494, 582)):
                s.append(line(uid, [(x(a), y0), (x(a), y1)], GHOST_2, 1.0, "3 7", "pen2", 0.6))
        mid = x(a + n / 2)
        s.append(hand(mid, 110, name, INK, 21, "middle"))
        if n > 60:
            s.append(hand(mid, 147, f"{n} words", INK_2, 19, "middle", 500))
    s.append(hand(x(0) + 24, 147, "60", INK_2, 19, "middle", 500))
    s.append(hand(x(410), 186, "40", INK_2, 19, "middle", 500))
    s.append(hand(x(455), 186, "50", INK_2, 19, "middle", 500))

    def row(y, col, label, note, spans, score):
        s.append(hand(40, y - 12, label, col, 24))
        for a, b in spans:
            s.append(box(uid, x(a) + 3, y, (b - a) * 0.8 - 6, 34, col, 2.0))
        s.append(hand(40, y + 62, note, INK_2, 20, weight=500))
        s.append(hand(840, y + 28, score, BLUE, 27, "end"))

    row(240, PURPLE, "by section", "7 chunks: none crosses a heading, long ones split at paragraphs, B and C are tiny",
        [(0, 60), (60, 260), (260, 390), (390, 430), (430, 480), (480, 690), (690, 760)], "76%")
    row(370, GREEN, "packed", "5 chunks: small neighbours share one until it holds 220 words",
        [(0, 60), (60, 260), (260, 480), (480, 690), (690, 760)], "73%")
    # fixed: staggered on two lines so the 40-word overlap shows
    y = 500
    s.append(hand(40, y - 12, "fixed", AMBER, 24))
    for i, a in enumerate((0, 180, 360, 540)):
        s.append(box(uid, x(a) + 2, y + (i % 2) * 42, 220 * 0.8 - 4, 34, AMBER, 2.0))
    s.append(hand(840, y + 48, "72%", BLUE, 27, "end"))
    s.append(hand(40, y + 106, "4 chunks: 220 words each, 40 shared with the next, headings ignored", INK_2, 20, weight=500))
    s.append(hand(840, 206, "right section", BLUE, 19, "end", 500))
    s.append(hand(840, 226, "in 1,000 words", BLUE, 19, "end", 500))
    s.append(hand(W / 2, H - 46, "scores: 67 test questions with an answer, keywords and meaning combined", BLUE, 21, "middle"))
    s.append(hand(W / 2, H - 18, "no clear difference: each paired interval includes zero", BLUE, 21, "middle"))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  c -- search results with intervals (results/search_test.json, hit@1000w)
# =========================================================================
ROWS = [  # label, colour, share, interval low, high
    ("keywords only", PURPLE, 0.582, 0.463, 0.701),
    ("meaning only", GREEN, 0.701, 0.597, 0.806),
    ("both, combined by rank", INK, 0.716, 0.612, 0.821),
    None,
    ("both", INK, 0.731, 0.627, 0.836),
    ("both + MiniLM reranker", AMBER, 0.687, 0.567, 0.791),
    ("both + BGE reranker", AMBER, 0.701, 0.582, 0.806),
]


def results_figure():
    uid, W, H = "llm1c", 880, 600
    s = open_svg(uid, W, H, "Search results on 67 test questions, with 95% intervals",
                 "A chart of dots with whiskers. Each row is one search setup; the dot is the share of 67 test questions "
                 "where the right section came back inside 1,000 words of results, and the whisker is the 95% interval. "
                 "On fixed chunks: keywords only 58%, interval 46 to 70; meaning only 70%, interval 60 to 81; both combined "
                 "by rank 72%, interval 61 to 82. On packed chunks: both 73%, interval 63 to 84; both plus the MiniLM "
                 "reranker 69%, interval 57 to 79; both plus the BGE reranker 70%, interval 58 to 81. All the whiskers "
                 "overlap. Compared question by question, combining both beats keywords alone by 13 points, interval 3 to "
                 "25; no other gap to the combined search is clear.")
    X = lambda v: 330 + (v - 0.40) * 900
    s.append(hand(40, 44, "right section inside 1,000 words of results", INK, 27))
    s.append(hand(40, 74, "67 test questions with an answer; whiskers are 95% intervals", INK_2, 20, weight=500))
    top, bottom = 100, 452
    for t in (0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        s.append(line(uid, [(X(t), top), (X(t), bottom)], "#cfc5aa", 1.1, None, "pen2", 0.8))
        s.append(hand(X(t), bottom + 26, f"{t:.0%}", INK_2, 20, "middle", 500))
    s.append(hand(40, 126, "fixed chunks", INK_2, 20, weight=500))
    y = 160
    for r in ROWS:
        if r is None:
            y += 16
            s.append(hand(40, y + 6, "packed chunks", INK_2, 20, weight=500))
            y += 40
            continue
        label, col, v, lo, hi = r
        s.append(hand(40, y + 7, label, col, 22))
        s.append(line(uid, [(X(lo), y), (X(hi), y)], col, 2.4))
        for e in (lo, hi):
            s.append(line(uid, [(X(e), y - 8), (X(e), y + 8)], col, 2.0))
        s.append(dot(X(v), y, col, 7))
        s.append(hand(X(hi) + 12, y + 7, f"{v:.0%}", col, 22))
        y += 44
    s.append(hand(W / 2, H - 76, "the whiskers overlap, so compare question by question:", BLUE, 21, "middle"))
    s.append(hand(W / 2, H - 48, "both beats keywords only by 13 points (interval 3 to 25)", BLUE, 23, "middle"))
    s.append(hand(W / 2, H - 20, "no other gap to “both, combined by rank” is clear", BLUE, 21, "middle"))
    s.append("</svg>")
    return "".join(s)


FIGURES = {"flow": flow_figure, "cuts": cuts_figure, "results": results_figure}

if __name__ == "__main__":
    out = Path(sys.argv[1])
    for name, fn in FIGURES.items():
        (out / f"diagram-llm1-{name}.html").write_text(fn() + "\n")
        print("wrote", name)
