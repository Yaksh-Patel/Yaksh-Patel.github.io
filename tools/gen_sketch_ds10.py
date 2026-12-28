#!/usr/bin/env python3
"""
Generates the hand-drawn sketches for Part 10 (packaging) of the data science
pipeline series.

    python3 tools/gen_sketch_ds10.py _includes

Pens, paper and helpers come from gen_sketch.py and gen_sketch_xgb.py. Every
number is copied from results/part10.json in the companion project.
"""
from gen_sketch import (BLUE, GHOST, GHOST_2, GREEN, INK, INK_2, PURPLE, RED,
                        hand, hatch, stroke_g)
from gen_sketch_xgb import AMBER, arrow, box, open_svg


def shade(uid, cid, x, y, w, h, color, step=8, opacity=0.45):
    """Pen hatching clipped to a rectangle."""
    return (f'<clipPath id="{uid}-{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>'
            f'<g clip-path="url(#{uid}-{cid})">'
            + hatch(uid, x - 6, y - 6, x + w + 6, y + h + 6, step, color, 1.1, opacity) + "</g>")


# =========================================================================
#  a -- what the file holds, what it only names, what it never mentions
# =========================================================================
def pickle_figure():
    uid, W, H = "ds10a", 880, 748
    s = open_svg(uid, W, H, "What a pickled model holds, what it only names, and what it leaves out",
                 "On the left, a drawn file called duration_model.joblib, 8.1 megabytes. Inside it, in "
                 "green, is what it really holds: 500 trees, the usual minutes and miles of 4,660 "
                 "routes, the category lists and the settings. In purple at the bottom of the file is "
                 "a list of names. Arrows run from those names to dashed boxes outside the file: "
                 "scikit-learn with 4 names, LightGBM with 2, NumPy with 6, pandas with 8, pyarrow "
                 "with 3, which nobody imports by hand, and, in red, our own class ZonePairHistory, "
                 "which no package index can supply. Those are looked up on whatever machine loads "
                 "the file. A red strip along the bottom lists what the file never mentions: the "
                 "zone to borough table, the input rules and units, the training months, the test "
                 "error, and the package versions it needs.")
    # the file, with a folded corner
    s.append(f'<path d="M 40,96 L 330,96 L 376,142 L 376,548 L 40,548 Z" fill="#fbf7ec"/>')
    s.append(stroke_g(uid, '<path d="M 40,96 L 330,96 L 376,142 L 376,548 L 40,548 Z"/>'
                           '<path d="M 330,96 L 330,142 L 376,142"/>', INK, 2.4))
    s.append(hand(40, 48, "duration_model.joblib", INK, 28))
    s.append(hand(40, 76, "8.1 MB on disk", BLUE, 21, weight=500))
    s.append(hand(62, 136, "really in the file", GREEN, 25))
    for i, (big, small) in enumerate([("500 trees", "nearly all of the 8.1 MB"),
                                      ("4,660 routes", "usual minutes and miles"),
                                      ("category lists", "every zone seen in training"),
                                      ("settings", "learning rate, leaves, seed")]):
        y = 176 + 56 * i
        s.append(stroke_g(uid, f'<path d="M 64,{y-6} l 6,7 l 11,-15"/>', GREEN, 2.4))
        s.append(hand(94, y, big, GREEN, 23))
        s.append(hand(94, y + 22, small, INK_2, 19, weight=500))
    s.append(stroke_g(uid, '<path d="M 56,392 L 360,392"/>', GHOST, 1.4, "pen2", 1, "6 6"))
    s.append(hand(62, 426, "only names in the file", PURPLE, 25))
    s.append(hand(62, 456, "“import this class from", PURPLE, 21, weight=500))
    s.append(hand(62, 480, "that module, then fill it in”", PURPLE, 21, weight=500))
    s.append(hand(62, 520, "no code travels with it", INK_2, 20, weight=500))

    # the packages it points to
    s.append(hand(500, 48, "looked up on the machine that loads it", PURPLE, 25))
    s.append(hand(500, 76, "wrong or missing there = broken here", INK_2, 20, weight=500))
    rows = [("scikit-learn", "4 names", INK, "i"), ("LightGBM", "2 names", INK, "i"),
            ("NumPy", "6 names", INK, "i"), ("pandas", "8 names", INK, "i"),
            ("pyarrow", "3 names: a surprise", AMBER, "i"),
            ("taxi.features", "ZonePairHistory", RED, "r")]
    for i, (name, note, col, mk) in enumerate(rows):
        y = 100 + 76 * i
        s.append(box(uid, 540, y, 304, 58, col, 2.0, "9 7"))
        s.append(hand(560, y + 37, name, col, 24))
        s.append(hand(828, y + 36, note, col if col != INK else INK_2, 19, "end", 500))
        y0, y1 = 452 + 4 * i, y + 29
        s.append(arrow(uid, f"M 380,{y0} C 450,{y0} 456,{y1} 534,{y1}",
                       RED if col == RED else PURPLE, "r" if col == RED else "p", 1.6))
    s.append(hand(844, 566, "our own code: no package index has it", RED, 20, "end", 500))

    # what is nowhere
    s.append(box(uid, 40, 600, 804, 122, RED, 2.0))
    s.append(hand(62, 634, "not in the file at all", RED, 25))
    s.append(hand(62, 668, "the zone-to-borough table  ·  allowed inputs and units  ·  training months", INK, 22, weight=500))
    s.append(hand(62, 700, "test error  ·  the package versions to install  ·  any proof the file is the right one", INK, 22, weight=500))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  b -- where one request's time goes, to scale
# =========================================================================
STEPS = [("build columns", 1.08, INK_2), ("route history", 1.35, PURPLE),
         ("encode", 1.30, AMBER), ("trees", 0.34, GREEN)]   # medians, ms: results/part10.json
ONNX = 0.009


def time_figure():
    uid, W, H = "ds10b", 880, 560
    X0, PX = 60, 148.0
    total = sum(v for _, v, _ in STEPS)
    s = open_svg(uid, W, H, "Where the time goes inside one prediction, drawn to scale",
                 f"Two horizontal bars on the same millisecond scale. The top bar is one request to the "
                 f"service: building the columns takes {STEPS[0][1]:.2f} ms, looking up the route "
                 f"history {STEPS[1][1]:.2f} ms, encoding the categories {STEPS[2][1]:.2f} ms, and the "
                 f"500 LightGBM trees only {STEPS[3][1]:.2f} ms, {total:.1f} ms in all. The second bar "
                 f"replaces the trees with ONNX Runtime, {ONNX:.3f} ms. The bar gets shorter only by "
                 f"the thin green end piece. A note says that a thousand trips in one call take about "
                 f"the same feature time as a single trip.")

    def bar(y, steps, cid):
        x = X0
        for i, (_, v, col) in enumerate(steps):
            w = v * PX
            if w > 4:
                s.append(shade(uid, f"{cid}{i}", x, y, w, 70, col, 8, 0.5))
                s.append(stroke_g(uid, f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="70"/>', col, 2.0))
            else:
                s.append(stroke_g(uid, f'<path d="M {x+3:.1f},{y-4} L {x+3:.1f},{y+74}"/>', GREEN, 3.4))
            x += w
        return x

    s.append(hand(40, 50, "one trip, one request", INK, 28))
    s.append(hand(40, 78, "medians inside the service, one thread, to scale", INK_2, 20, weight=500))
    x = X0
    for name, v, col in STEPS:
        w = v * PX
        s.append(hand(round(x + w / 2, 1), 122, name, col, 23, "middle"))
        s.append(hand(round(x + w / 2, 1), 146, f"{v:.2f} ms", BLUE, 20, "middle", 500))
        x += w
    end = bar(158, STEPS, "p")
    s.append(hand(40, 300, "same request, trees moved to ONNX Runtime", INK, 28))
    end2 = bar(322, STEPS[:3] + [("onnx", ONNX, GREEN)], "o")
    s.append(stroke_g(uid, f'<path d="M {end:.1f},236 L {end:.1f},392"/>', GHOST, 1.5, "pen2", 1, "6 7"))
    s.append(arrow(uid, f"M {end-3:.1f},412 L {end2+8:.1f},412", GREEN, "g", 1.8))
    s.append(hand(844, 444, f"the whole saving: {STEPS[3][1]-ONNX:.2f} of {total:.1f} ms", GREEN, 23, "end"))
    s.append(stroke_g(uid, f'<path d="M {X0},412 L {X0 + PX},412"/><path d="M {X0},404 L {X0},420"/>'
                           f'<path d="M {X0+PX},404 L {X0+PX},420"/>', BLUE, 1.7))
    s.append(hand(X0 + PX / 2, 440, "1 ms", BLUE, 21, "middle"))
    s.append(hand(40, 500, "history and encoding take about 3 ms, for 1 row or for 1,000,", BLUE, 24))
    s.append(hand(40, 530, "so batching trips saves far more than a faster tree engine", BLUE, 24))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  c -- image layers: what each change rebuilds
# =========================================================================
def layers_figure():
    uid, W, H = "ds10c", 880, 706
    s = open_svg(uid, W, H, "Which image layers are rebuilt after four kinds of change",
                 "Four copies of the same stack of six image layers. From the bottom up: base image, "
                 "libgomp1, the unprivileged user, the /venv folder with all packages, the model bundle, "
                 "and the service code. Green layers come from the cache, red ones are rebuilt. "
                 "Changing app.py rebuilds only the top layer. A new model rebuilds the bundle and "
                 "the service code above it. A new package version rebuilds /venv and both layers above it. "
                 "A new base image rebuilds all six. The red area forms a staircase: a change rebuilds "
                 "its own layer and everything stacked above. The lesson is to put what changes least "
                 "at the bottom.")
    names = ["service code", "model bundle", "/venv: 26 packages", "app user", "libgomp1", "base image"]
    changes = [("app.py", 1), ("the model", 2), ("a package", 3), ("base image", 6)]
    LX, LH, Y0 = 212, 62, 148
    CW, GAP = 142, 18
    s.append(hand(40, 48, "you change ...", INK, 28))
    s.append(hand(40, 76, "the layers are listed top to bottom, newest on top", INK_2, 20, weight=500))
    for i, n in enumerate(names):
        s.append(hand(LX - 16, Y0 + LH * i + 38, n, INK, 22, "end"))
    for c, (label, k) in enumerate(changes):
        x = LX + c * (CW + GAP)
        s.append(hand(x + CW / 2, 128, label, INK, 25, "middle"))
        for i in range(6):
            y, red = Y0 + LH * i, i < k
            s.append(f'<rect x="{x}" y="{y+3}" width="{CW}" height="{LH-7}" fill="#fbf7ec"/>')
            s.append(shade(uid, f"c{c}{i}", x, y + 3, CW, LH - 7, RED if red else GREEN, 7 if red else 13,
                           0.42 if red else 0.28))
            s.append(stroke_g(uid, f'<rect x="{x}" y="{y+3}" width="{CW}" height="{LH-7}"/>',
                              RED if red else GREEN, 2.2))
        # one plain label per colour block, on a clean patch
        for lo, hi, word, col in ((0, k, "rebuilt", RED), (k, 6, "cached", GREEN)):
            if hi > lo:
                cy = Y0 + LH * (lo + hi) / 2 if (hi - lo) % 2 else Y0 + LH * ((lo + hi) // 2) - LH / 2
                s.append(f'<rect x="{x+CW/2-37}" y="{cy-15}" width="74" height="29" rx="6" fill="#fbf7ec"/>')
                s.append(hand(x + CW / 2, cy + 7, word, col, 22, "middle"))
    base = Y0 + LH * 6
    s.append(hand(40, base + 46, "a change rebuilds its own layer and every layer stacked on it", RED, 25))
    s.append(hand(40, base + 82, "so put what changes least at the bottom:", INK, 23))
    s.append(hand(40, base + 110, "system, then packages, then model, then code", INK, 23))
    s.append(hand(844, base + 146, "/venv arrives from a separate build stage, which is thrown away", BLUE, 21, "end", 500))
    s.append("</svg>")
    return "".join(s)


HEADER = """{%- comment -%}
  Hand-drawn sketch for Part 10 of the data science pipeline series. GENERATED by
  tools/gen_sketch_ds10.py: change the generator and re-run it, never this file.

      python3 tools/gen_sketch_ds10.py _includes
{%- endcomment -%}
"""

if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    for name, fn in (("diagram-ds10-pickle", pickle_figure),
                     ("diagram-ds10-time", time_figure),
                     ("diagram-ds10-layers", layers_figure)):
        with open(f"{out}/{name}.html", "w", encoding="utf-8") as f:
            f.write(HEADER + fn() + "\n")
    print("wrote includes to", out)
