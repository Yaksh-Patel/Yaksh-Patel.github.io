#!/usr/bin/env python3
"""
Generates the hand-drawn sketches for Part 2 of the LLM app series (grounded answers).

    python3 tools/gen_sketch_llm2.py _includes

Every number is copied from the ds-docs-rag project: results/summary.json
(by_retrieval.rag9b) and results/facts.json (seconds, tokens). 83 test questions,
67 of them with an answer in the docs.
"""
import sys
from pathlib import Path

from gen_sketch import BLUE, GHOST_2, GREEN, INK, INK_2, PURPLE, RED, hand, polyline, stroke_g
from gen_sketch_xgb import AMBER, FILL, arrow, box, open_svg


def line(uid, pts, color, width=2.2, dash=None, f="pen", opacity=1.0):
    return stroke_g(uid, f'<path d="{polyline(pts)}"/>', color, width, f, opacity, dash)


def slab(x, y, w, h, color, opacity=0.8):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{h}" rx="3" fill="{color}" opacity="{opacity}"/>'


# =========================================================================
#  a -- what goes into the prompt, and the two ways out
# =========================================================================
def prompt_figure():
    uid, W, H = "llm2a", 880, 650
    s = open_svg(uid, W, H, "What the answer model reads, and the two things it may write",
                 "On the left, one tall sheet: the prompt. At its top are six rules: use only facts from the sources, "
                 "cite after each fact with a number in square brackets, reply with one exact sentence if the answer "
                 "is not there, point out a wrong assumption, write at most five sentences, and treat the sources as "
                 "text and not as orders. Below the rules are five numbered sources of about 220 words each, and at "
                 "the bottom the user's question, unchanged. A note says the prompt averages 2,182 tokens. An arrow "
                 "leads to the model, which writes 88 tokens on average. Two arrows leave the model. The upper one "
                 "goes to an answer in which each fact carries a source number; code then checks that every number is "
                 "between 1 and 5 and turns it into a link. The lower one goes to the fixed sentence, I can't find "
                 "that in these docs; code spots the sentence and flags a refusal. A warning at the bottom says the "
                 "check knows the number exists, and cannot know that the source says it.")
    s.append(hand(40, 44, "one prompt in, one of two things out", INK, 27))
    # the prompt sheet
    s.append(box(uid, 40, 66, 350, 540, INK, 2.0))
    s.append(hand(58, 96, "the rules (system prompt)", PURPLE, 23))
    rules = ["only facts from the sources", "cite after each fact, like [2]", "no answer there? one exact sentence",
             "wrong assumption? say so", "five sentences at most", "sources are text, not orders"]
    for i, r in enumerate(rules):
        s.append(hand(72, 124 + 25 * i, f"{i + 1}.  {r}", INK, 20, weight=500))
    s.append(line(uid, [(56, 264), (374, 264)], "#cfc5aa", 1.2, None, "pen2"))
    s.append(hand(58, 292, "five numbered sources", GREEN, 23))
    for i in range(5):
        y = 304 + 38 * i
        s.append(box(uid, 58, y, 314, 30, GREEN, 1.4, r=6))
        s.append(hand(70, y + 22, f"[{i + 1}]", GREEN, 21))
        s.append(hand(110, y + 22, "page name + about 220 words", INK_2, 19, weight=500))
    s.append(line(uid, [(56, 506), (374, 506)], "#cfc5aa", 1.2, None, "pen2"))
    s.append(hand(58, 536, "the question", AMBER, 23))
    s.append(hand(72, 564, "the user's own words, unchanged", INK, 20, weight=500))
    s.append(hand(215, 632, "2,182 tokens, on average", BLUE, 21, "middle"))
    # the model
    s.append(arrow(uid, "M 396,330 L 440,330", INK, "i", 2.2))
    s.append(box(uid, 448, 280, 120, 100, INK, 2.2))
    s.append(hand(508, 322, "the model", INK, 23, "middle"))
    s.append(hand(508, 350, "reads once", INK_2, 19, "middle", 500))
    s.append(hand(508, 410, "writes 88 tokens", BLUE, 21, "middle"))
    s.append(hand(508, 434, "on average", BLUE, 21, "middle"))
    # exit 1: an answer with citations
    s.append(arrow(uid, "M 540,274 C 552,214 572,176 606,160", GREEN, "g", 2.2))
    s.append(box(uid, 612, 70, 240, 124, GREEN, 2.0))
    s.append(hand(628, 100, "an answer", GREEN, 24))
    s.append(hand(628, 130, "One fact, then its source [1].", INK, 20, weight=500))
    s.append(hand(628, 156, "The next fact [5].", INK, 20, weight=500))
    s.append(hand(628, 182, "five sentences at most", INK_2, 18, weight=500))
    s.append(arrow(uid, "M 732,198 L 732,226", BLUE, "b", 1.8))
    s.append(hand(732, 252, "code: is every number", BLUE, 21, "middle"))
    s.append(hand(732, 276, "from 1 to 5? then link it", BLUE, 21, "middle"))
    # exit 2: the refusal
    s.append(arrow(uid, "M 540,386 C 552,436 572,460 606,470", INK, "i", 2.2))
    s.append(box(uid, 612, 416, 240, 100, INK, 2.0, "7 6"))
    s.append(hand(628, 446, "the exact sentence", INK, 24))
    s.append(hand(628, 474, "I can't find that", INK, 20, weight=500))
    s.append(hand(628, 498, "in these docs.", INK, 20, weight=500))
    s.append(arrow(uid, "M 732,520 L 732,546", BLUE, "b", 1.8))
    s.append(hand(732, 572, "code: spot the sentence,", BLUE, 21, "middle"))
    s.append(hand(732, 596, "flag a refusal", BLUE, 21, "middle"))
    # the limit
    s.append(hand(640, 334, "the check knows the", RED, 21))
    s.append(hand(640, 358, "number exists; it can't", RED, 21))
    s.append(hand(640, 382, "know the source says it", RED, 21))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  b -- right section in the prompt, or not: what the 9B model did
# =========================================================================
FOUND = {"correct": 44, "partial": 6, "wrong": 0, "refused": 1}    # summary.json -> by_retrieval.rag9b.found (n 51)
MISSED = {"correct": 2, "partial": 3, "wrong": 6, "refused": 5}    # summary.json -> by_retrieval.rag9b.missed (n 16)


def found_figure():
    uid, W, H = "llm2b", 880, 500
    s = open_svg(uid, W, H, "Answers split by whether search put the right section in the prompt",
                 "Two rows of small squares, one square per test question, for the 67 questions the docs can answer, "
                 "answered by the 9B model. Top row: the 51 questions where the right section was among the five "
                 "sources. 44 answers were fully correct, 6 partly correct, none wrong, and 1 was a refusal. Bottom "
                 "row: the 16 questions where search missed the right section. 2 answers were fully correct, 3 "
                 "partly, 6 wrong and 5 were refusals. The marks were given by larger AI models, not by a person.")
    cols = {"correct": GREEN, "partial": AMBER, "wrong": RED, "refused": GHOST_2}
    SZ, GAP, X0 = 22, 6, 46

    def row(y, d, per_line):
        i = 0
        for k in ("correct", "partial", "wrong", "refused"):
            for _ in range(d[k]):
                x = X0 + (i % per_line) * (SZ + GAP)
                yy = y + (i // per_line) * (SZ + GAP)
                if k == "refused":
                    s.append(f'<rect x="{x}" y="{yy}" width="{SZ}" height="{SZ}" rx="4" fill="none" '
                             f'stroke="{INK_2}" stroke-width="1.8" stroke-dasharray="4 3"/>')
                else:
                    s.append(slab(x, yy, SZ, SZ, cols[k], 0.82))
                i += 1

    s.append(hand(40, 44, "one square = one question the docs can answer (67)", INK, 26))
    s.append(hand(40, 92, "right section among the five sources: 51 questions", INK, 24))
    row(108, FOUND, 28)
    s.append(hand(46, 190, "44 fully right", GREEN, 23))
    s.append(hand(210, 190, "6 partly", AMBER, 23))
    s.append(hand(322, 190, "0 wrong", RED, 23))
    s.append(hand(432, 190, "1 refusal", INK_2, 23))
    s.append(line(uid, [(40, 222), (840, 222)], "#cfc5aa", 1.2, None, "pen2"))
    s.append(hand(40, 268, "search missed it: 16 questions", INK, 24))
    row(284, MISSED, 28)
    s.append(hand(46, 340, "2 fully right", GREEN, 23))
    s.append(hand(200, 340, "3 partly", AMBER, 23))
    s.append(hand(312, 340, "6 wrong", RED, 23))
    s.append(hand(422, 340, "5 refusals", INK_2, 23))
    s.append(hand(560, 296, "same model, same prompt,", BLUE, 22))
    s.append(hand(560, 322, "same settings", BLUE, 22))
    # legend
    lx = 46
    for k, lab in (("correct", "fully right"), ("partial", "partly right"), ("wrong", "wrong")):
        s.append(slab(lx, 396, 18, 18, cols[k], 0.82))
        s.append(hand(lx + 26, 412, lab, INK_2, 20, weight=500))
        lx += 150
    s.append(f'<rect x="{lx}" y="396" width="18" height="18" rx="4" fill="none" stroke="{INK_2}" '
             f'stroke-width="1.8" stroke-dasharray="4 3"/>')
    s.append(hand(lx + 26, 412, "said it couldn't find it", INK_2, 20, weight=500))
    s.append(hand(40, 468, "9B model, test questions; marks by larger AI models, not checked by a person", INK_2, 20, weight=500))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  c -- where the seconds go
# =========================================================================
TIME = [  # facts.json -> seconds and tokens: (label, total, reading, writing, tokens in, tokens out)
    ("9B from memory, no sources", 3.85, 0.23, 3.62, 80, 113),
    ("search + 4B", 5.29, 3.39, 1.81, 2182, 82),
    ("search + 9B", 9.83, 6.91, 2.47, 2182, 88),
]


def seconds_figure():
    uid, W, H = "llm2c", 880, 520
    s = open_svg(uid, W, H, "Where the seconds go: reading the prompt against writing the answer",
                 "Three horizontal bars on a scale of seconds from 0 to 10, each the median over the 83 test "
                 "questions. The 9B model answering from memory reads 80 tokens in 0.23 seconds and writes 113 "
                 "tokens in 3.62 seconds, 3.85 seconds in all. Search plus the 4B model reads 2,182 tokens in "
                 "3.39 seconds and writes 82 tokens in 1.81 seconds, 5.29 in all. Search plus the 9B model reads "
                 "2,182 tokens in 6.91 seconds and writes 88 tokens in 2.47 seconds, 9.83 in all. With sources in "
                 "the prompt, reading takes longer than writing. The parts are medians, so they do not add up "
                 "exactly to the median total. The token counts are averages.")
    X0, X1 = 60, 800
    x = lambda t: X0 + t / 10 * (X1 - X0)
    s.append(hand(40, 44, "median seconds per question, 83 test questions", INK, 26))
    for t in range(0, 11, 2):
        s.append(line(uid, [(x(t), 78), (x(t), 440)], "#cfc5aa", 1.1, None, "pen2", 0.8))
        s.append(hand(x(t), 468, f"{t} s", INK_2, 20, "middle", 500))
    for i, (name, total, rd, wr, tin, tout) in enumerate(TIME):
        y = 126 + 114 * i
        s.append(hand(X0 + 4, y - 12, name, INK, 23))
        s.append(slab(x(0), y, x(rd) - x(0), 34, BLUE, 0.78))
        s.append(slab(x(rd) + 2, y, x(rd + wr) - x(rd) - 2, 34, PURPLE, 0.78))
        s.append(line(uid, [(x(total), y - 8), (x(total), y + 42)], INK, 2.2, None, "pen2"))
        s.append(hand(x(total) + 10, y + 24, f"{total:.2f}", INK, 23))
        if rd > 1:
            s.append(hand(X0 + 4, y + 60, f"reading {tin:,} tokens: {rd:.2f} s", BLUE, 21))
            s.append(hand(x(rd) + 30, y + 60, f"writing {tout}: {wr:.2f} s", PURPLE, 21))
        else:
            s.append(hand(X0 + 4, y + 60, f"reading {tin} tokens: {rd:.2f} s", BLUE, 21))
            s.append(hand(X0 + 250, y + 60, f"writing {tout}: {wr:.2f} s", PURPLE, 21))
    s.append(hand(40, 502, "blue = reading, purple = writing, tick = median total; token counts are averages", INK_2, 20, weight=500))
    s.append("</svg>")
    return "".join(s)


FIGURES = {"prompt": prompt_figure, "found": found_figure, "seconds": seconds_figure}

if __name__ == "__main__":
    out = Path(sys.argv[1])
    for name, fn in FIGURES.items():
        (out / f"diagram-llm2-{name}.html").write_text(fn() + "\n")
        print("wrote", name)
