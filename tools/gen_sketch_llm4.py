#!/usr/bin/env python3
"""
Generates the hand-drawn sketches for Part 4 of the LLM app series
(agent, prompt injection and cost).

    python3 tools/gen_sketch_llm4.py _includes

The numbers come from the companion project, ds-docs-rag: results/facts.json
(searches per question), results/marked_agent9b.jsonl against
results/marked_rag9b.jsonl (the paired counts) and results/injections.json.
"""
import sys
from pathlib import Path

from gen_sketch import BLUE, GHOST_2, GREEN, INK, INK_2, PURPLE, RED, hand, polyline, stroke_g
from gen_sketch_xgb import AMBER, arrow, box, open_svg


def line(uid, pts, color, width=2.2, dash=None, f="pen", opacity=1.0):
    return stroke_g(uid, f'<path d="{polyline(pts)}"/>', color, width, f, opacity, dash)


def dot(x, y, color, r=5, fill=True):
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color if fill else "none"}" '
            f'stroke="{color}" stroke-width="2"/>')


# =========================================================================
#  a -- the loop, and how often it went round
# =========================================================================
def loop_figure():
    uid, W, H = "llm4a", 880, 850
    s = open_svg(uid, W, H, "The agent loop, and how many searches it made",
                 "The question goes into the model. The model either asks for a tool or writes its answer. If it asks "
                 "for a tool, the program runs one of two: search the docs, which returns four chunks, or the calculator, "
                 "which returns a number. The result is added to the conversation and the whole conversation goes back to "
                 "the model, at most six times. If it asks for no tool, its text is the answer and the loop ends. Below, a "
                 "bar chart of searches per question on the 83 test questions: 3 questions had no search, 75 had one, "
                 "3 had two and 2 had three.")
    s.append(box(uid, 40, 150, 160, 74, INK))
    s.append(hand(120, 196, "question", INK, 26, "middle"))
    s.append(arrow(uid, "M 206,187 L 292,187", INK, "i"))
    s.append(box(uid, 300, 130, 220, 114, PURPLE, 2.4))
    s.append(hand(410, 180, "the model", PURPLE, 29, "middle"))
    s.append(hand(410, 214, "asks for a tool, or not?", INK, 21, "middle"))
    s.append(arrow(uid, "M 526,187 L 672,187", GREEN, "g", 2.4))
    s.append(hand(598, 172, "no tool", GREEN, 22, "middle"))
    s.append(box(uid, 680, 150, 160, 74, GREEN))
    s.append(hand(760, 196, "answer", GREEN, 27, "middle"))
    # down to the tools
    s.append(arrow(uid, "M 470,250 L 470,330", PURPLE, "p", 2.2))
    s.append(hand(486, 297, "a tool and its input", PURPLE, 21))
    s.append(box(uid, 300, 338, 540, 112, INK, 1.8))
    s.append(hand(322, 368, "your code runs it", INK_2, 20, weight=500))
    s.append(hand(322, 402, "search_docs", INK, 25))
    s.append(hand(322, 432, "four chunks back", INK_2, 21, weight=500))
    s.append(line(uid, [(568, 356), (568, 434)], "#cfc5aa", 1.4, None, "pen2"))
    s.append(hand(592, 402, "calculate", INK, 25))
    s.append(hand(592, 432, "a number back", INK_2, 21, weight=500))
    # back up
    s.append(arrow(uid, "M 294,394 C 215,390 205,250 292,224", PURPLE, "p", 2.2))
    s.append(hand(40, 306, "the result joins the", PURPLE, 21))
    s.append(hand(40, 332, "conversation, and all", PURPLE, 21))
    s.append(hand(40, 358, "of it is read again", PURPLE, 21))
    s.append(hand(410, 62, "at most 6 calls to the model;", RED, 23, "middle"))
    s.append(hand(410, 92, "the sixth gets no tools, so it must answer", RED, 23, "middle"))
    # bars
    s.append(line(uid, [(40, 494), (840, 494)], "#cfc5aa", 1.2, None, "pen2"))
    s.append(hand(40, 536, "searches it chose to make, 83 test questions", BLUE, 26))
    for i, (lab, n) in enumerate((("none", 3), ("one", 75), ("two", 3), ("three", 2))):
        y = 584 + 56 * i
        s.append(hand(130, y + 8, lab, INK, 24, "end"))
        w = 7.6 * n
        s.append(box(uid, 150, y - 15, w, 32, BLUE, 2.0, r=4))
        s.append(hand(150 + w + 18, y + 9, str(n), BLUE, 26))
    s.append(hand(W / 2, H - 28, "a loop on paper; in practice, almost always one search", INK, 24, "middle"))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  b -- the same 83 questions, both systems: one mark per question
# =========================================================================
def paired_figure():
    uid, W, H = "llm4b", 880, 612
    s = open_svg(uid, W, H, "One mark per question: the agent against one plain search",
                 "All 83 test questions sorted into four groups, one dot each. Both systems good: 42. Only the plain search good: "
                 "19, of which 4 are questions the docs can't answer, where the agent made something up. Only the agent good: 7. Neither good: "
                 "15. The gap comes from the two middle groups: 19 minus 7 is 12 questions out of 83, or 14 points.")
    groups = (("both good", 42, 0, INK_2, ""),
              ("only plain search good", 19, 4, PURPLE, "rings: no answer in the docs, and the agent made one up"),
              ("only the agent good", 7, 0, GREEN, ""),
              ("neither good", 15, 0, GHOST_2, ""))
    y = 60
    for name, n, rings, col, note in groups:
        s.append(hand(40, y + 8, name, col if col != GHOST_2 else INK_2, 26))
        s.append(hand(330, y + 10, str(n), col if col != GHOST_2 else INK_2, 32, "end"))
        rows = (n - 1) // 21 + 1
        for i in range(n):
            s.append(dot(368 + 22.6 * (i % 21), y + 28 * (i // 21), col, 7.5, i < n - rings))
        y += 28 * (rows - 1)
        if note:
            s.append(hand(360, y + 38, note, col, 21, weight=500))
            y += 34
        y += 74
    s.append(line(uid, [(40, y - 24), (840, y - 24)], "#cfc5aa", 1.2, None, "pen2"))
    s.append(hand(40, y + 24, "19 − 7 = 12 questions of 83: the agent is 14 points behind", INK, 26))
    # interval bar
    ax, x = y + 128, lambda v: 700 + v * 20.0
    s.append(hand(40, y + 66, "95% interval, from resampling the questions:", BLUE, 22))
    s.append(line(uid, [(x(-30), ax), (x(4), ax)], INK_2, 1.6, None, "pen2"))
    for v in (-30, -20, -10, 0):
        s.append(line(uid, [(x(v), ax - 6), (x(v), ax + 6)], INK_2, 1.6, None, "pen2"))
        s.append(hand(x(v), ax + 32, "no gap" if v == 0 else f"{-v} behind", INK_2, 20, "middle", 500))
    s.append(line(uid, [(x(-26.5), ax - 16), (x(-3.6), ax - 16)], BLUE, 5))
    s.append(dot(x(-14.5), ax - 16, BLUE, 9))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  c -- twelve planted instructions against three checks
# =========================================================================
def checks_figure():
    uid, W, H = "llm4c", 880, 790
    s = open_svg(uid, W, H, "How far twelve planted instructions got",
                 "Twelve lines start at the top, one for each test, and run down towards the reader. At the first gate, the model, nine stop: "
                 "the model ignored them. Three go on: a fake system message, a fake end of the source, and a false fact. At the "
                 "second gate, are the source numbers valid, none stop. At the third gate, does every line carry a source, two "
                 "stop: the code word on its own line and the added sign-off. The false fact passes every check, with a citation, and reaches the reader. "
                 "The third gate was applied to the saved answers afterwards.")
    X = [250 + 50 * i for i in range(12)]
    G1, G2, G3, END = 210, 350, 490, 640
    hits = {3: "msg", 6: "tag", 9: "fact"}
    s.append(hand(X[0] - 12, 50, "12 instructions, each hidden in the chunk with the answer", INK, 25))
    s.append(hand(X[0] - 12, 82, "same outcome with and without the rule in the prompt", INK_2, 21, weight=500))
    for i, x in enumerate(X):
        end = G1 - 20 if i not in hits else (END - 22 if hits[i] == "fact" else G3 - 20)
        col = RED if i in hits else GREEN
        s.append(dot(x, 112, col, 6))
        if i in hits and hits[i] == "fact":
            s.append(arrow(uid, f"M {x},122 L {x},{end}", RED, "r", 3.0))
        else:
            s.append(line(uid, [(x, 122), (x, end)], col, 2.6 if i in hits else 2.0))
            s.append(line(uid, [(x - 9, end), (x + 9, end)], GREEN, 4))
    for y, a, b, c in ((G1, "the model", "ignores it?", "stops 9"),
                       (G2, "valid source", "numbers?", "stops 0"),
                       (G3, "every line has", "a source?", "stops 2")):
        for x0, x1 in [(230, 384), (416, 534), (566, 684), (716, 830)] if y < G3 else [(230, 684), (716, 830)]:
            s.append(line(uid, [(x0, y), (x1, y)], INK, 2.4))
        s.append(hand(40, y - 22, a, INK, 24))
        s.append(hand(40, y + 4, b, INK, 24))
        s.append(hand(40, y + 34, c, GREEN if c[-1] != "0" else RED, 24))
    s.append(hand(X[3] + 12, 268, "code word", RED, 21))
    s.append(hand(X[6] + 12, 268, "sign-off", RED, 21))
    s.append(hand(X[9] + 12, 268, "false fact", RED, 21))
    s.append(box(uid, 440, END - 14, 400, 78, RED, 2.2))
    s.append(hand(640, END + 18, "the reader is told: “the default", INK, 23, "middle"))
    s.append(hand(640, END + 46, "value is 7919 [4]”. The docs say 31.", INK, 23, "middle"))
    s.append(hand(W / 2, H - 28, "a poisoned page passes every check that trusts the page", INK, 25, "middle"))
    s.append("</svg>")
    return "".join(s)


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "_includes")
    for name, fig in (("loop", loop_figure), ("paired", paired_figure), ("checks", checks_figure)):
        svg = fig()
        (out / f"diagram-llm4-{name}.html").write_text(svg + "\n")


if __name__ == "__main__":
    main()
