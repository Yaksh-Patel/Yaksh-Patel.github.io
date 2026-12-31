#!/usr/bin/env python3
"""
Generates the hand-drawn sketches for the XGBoost-in-matrix-notation post.

    python3 tools/gen_sketch_xgb.py _includes

Same paper, pens and wobble filters as the statistical-power sketches: every
helper is imported from gen_sketch.py, so the two posts cannot drift apart in
look. Read that file's docstring before touching the filters.

Text uses a tiny markup for maths: ^{..} is a superscript and _{..} a
subscript, shifted with dy (baseline-shift is still uneven across browsers).
"""
import re

from gen_sketch import (BLUE, GHOST, GHOST_2, GREEN, INK, INK_2, PURPLE, RED,
                        defs, double_stroke, hand, hatch, paper, stroke_g)

AMBER = "#b8741a"    # a third leaf colour; never used for arrows, so no marker
FILL = "#fbf7ec"     # the lighter paper inside a drawn box


def rich(x, y, txt, color=INK, size=21, anchor="start", weight=600):
    """hand() with ^{sup} and _{sub}: dy moves down and back, no baseline-shift."""
    out, shift = [], 0.0
    for part in re.split(r"(\^\{[^}]*\}|_\{[^}]*\})", txt):
        if not part:
            continue
        if part[:2] in ("^{", "_{"):
            target = -0.36 * size if part[0] == "^" else 0.24 * size
            fs, body = f' font-size="{0.68 * size:.1f}"', part[2:-1]
        else:
            target, fs, body = 0.0, "", part
        dy = target - shift
        shift = target
        d = f' dy="{dy:.1f}"' if abs(dy) > 0.01 else ""
        body = re.sub(r" {2,}", lambda m: "&#160;" * len(m.group(0)), body)
        out.append(f"<tspan{d}{fs}>{body}</tspan>")
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" font-family="Caveat, \'Bradley Hand\', cursive">'
            + "".join(out) + "</text>")


def rbox_path(x, y, w, h, r=10):
    return (f"M {x+r},{y} L {x+w-r},{y} Q {x+w},{y} {x+w},{y+r} L {x+w},{y+h-r} "
            f"Q {x+w},{y+h} {x+w-r},{y+h} L {x+r},{y+h} Q {x},{y+h} {x},{y+h-r} "
            f"L {x},{y+r} Q {x},{y} {x+r},{y} Z")


def box(uid, x, y, w, h, color=INK, width=2.0, dash=None, fill=FILL, r=10):
    """A pen box: flat fill underneath, a wobbled outline on top."""
    p = rbox_path(x, y, w, h, r)
    under = f'<path d="{p}" fill="{fill}" stroke="none"/>' if fill else ""
    if dash:
        return under + stroke_g(uid, f'<path d="{p}"/>', color, width, "pen", 1.0, dash)
    return under + double_stroke(uid, p, color, width)


def arrow(uid, d, color, mk, width=1.8):
    return stroke_g(uid, f'<path d="{d}" marker-end="url(#{uid}-a{mk})"/>', color, width)


def open_svg(uid, W, H, title, desc):
    # defs() sizes the pen filters for sheets up to 960 units tall; a taller
    # sheet needs a taller region, or its lower strokes are silently clipped.
    d = defs(uid).replace('height="1200"', f'height="{max(1200, H + 480)}"')
    return [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="{uid}-t {uid}-d" class="sketch-svg">',
            f'<title id="{uid}-t">{title}</title>', f'<desc id="{uid}-d">{desc}</desc>',
            d, paper(uid, W, H)]


# =========================================================================
#  Figure 1 -- the whole pipeline, loops inside loops, shapes in the margin
# =========================================================================
def pipeline_figure():
    uid, W, H = "xp", 880, 1012
    CX, BX, BW = 395, 165, 460          # centre line, box left edge, box width
    NX = 652                            # the blue margin column for shapes
    s = open_svg(uid, W, H, "The whole XGBoost training loop, as one page of matrix shapes",
                 "A top-to-bottom flow. The data, a feature matrix X with m rows of features and "
                 "n columns of samples and a label vector y of length n, feeds Step 1: the "
                 "log-odds vector z starts at zero and the probability vector p at 0.5. A purple "
                 "dashed frame is the outer boosting loop, t from 1 to T. Inside it, step 2A turns "
                 "p and y into the gradient vector g and the Hessian vector h, both n by 1; the "
                 "full Hessian is n by n but diagonal. A green dashed frame inside that is the "
                 "inner tree-growing loop, depth d from 0 to D max minus 1: each node keeps two "
                 "scalars G and H, every feature and threshold is scored by Gain, and a positive "
                 "Gain splits the node while anything else makes it a leaf. Step 2C solves each "
                 "leaf weight as minus G over H plus lambda, a vector of length L t. Step 2D routes "
                 "samples through the n by L t matrix M to get the tree's output f t, and adds eta "
                 "times it to z. A purple arrow loops from 2D back to 2A. Step 3, below the frame, "
                 "sums every tree's routed leaf weights for new data, applies the sigmoid, and "
                 "thresholds at 0.5.")

    def margin(y, lines):
        for i, t in enumerate(lines):
            s.append(rich(NX, y + 22 * i, t, BLUE, 19, weight=500))

    # -- the data -------------------------------------------------------------
    s.append(box(uid, BX, 24, BW, 56, INK, 1.8))
    s.append(rich(CX, 61, "the data:  X ∈ ℝ^{m × n},    y ∈ {0, 1}^{n × 1}", INK, 24, "middle"))
    margin(44, ["m features down the rows,", "n samples across the columns"])
    s.append(arrow(uid, f"M {CX},84 L {CX},108", INK, "i"))

    # -- step 1 ---------------------------------------------------------------
    s.append(box(uid, BX, 112, BW, 56, INK, 1.8))
    s.append(rich(CX, 149, "Step 1 · z^{(0)} = 0  →  p^{(0)} = σ(z^{(0)}) = 0.5", INK, 24, "middle"))
    margin(134, ["z, p : n × 1", "everyone starts at a coin flip"])
    s.append(arrow(uid, f"M {CX},172 L {CX},250", INK, "i"))

    # -- the outer loop -------------------------------------------------------
    s.append(box(uid, 40, 200, 808, 640, PURPLE, 2.2, "12 9", None, 16))
    s.append(rich(64, 232, "Step 2 · for t = 1 … T   (one tree per round)", PURPLE, 25))

    # 2A
    s.append(box(uid, BX, 254, BW, 80, INK, 1.8))
    s.append(rich(BX + 20, 284, "2A · a compass and a road report for every row", INK_2, 20, weight=500))
    s.append(rich(CX, 318, "g = p^{(t−1)} − y,     h = p^{(t−1)} ⊙ (1 − p^{(t−1)})", INK, 23, "middle"))
    margin(276, ["g, h : n × 1", "H = diag(h) : n × n,", "but only n numbers in it"])
    s.append(arrow(uid, f"M {CX},338 L {CX},362", INK, "i"))

    # 2B -- the inner loop
    s.append(box(uid, 140, 366, 510, 236, GREEN, 2.0, "10 8", FILL, 14))
    s.append(rich(162, 396, "2B · grow tree t:  for d = 0 … D_{max} − 1", GREEN, 23))
    rows = [
        "each node keeps two scalars:  G = Σ g_{i},  H = Σ h_{i}",
        "try every feature k and threshold τ  →  split into L, R",
        "Gain = ½[G_{L}²/(H_{L}+λ) + G_{R}²/(H_{R}+λ) − G²/(H+λ)] − γ",
        "Gain > 0 ?  split, one level deeper  :  stop, it's a leaf",
    ]
    for i, t in enumerate(rows):
        s.append(rich(166, 436 + 38 * i, t, INK, 20, weight=500))
    s.append(arrow(uid, "M 652,566 C 690,540 690,430 656,404", GREEN, "g", 1.7))
    s.append(rich(704, 470, "d ← d + 1", GREEN, 21))
    for i, t in enumerate(["no vectors in here:", "one G and one H", "per node"]):
        s.append(rich(704, 516 + 22 * i, t, BLUE, 19, weight=500))
    s.append(arrow(uid, f"M {CX},606 L {CX},630", INK, "i"))

    # 2C
    s.append(box(uid, BX, 634, BW, 80, INK, 1.8))
    s.append(rich(BX + 20, 664, "2C · freeze the tree, solve its L_{t} leaves at once", INK_2, 20, weight=500))
    s.append(rich(CX, 698, "w_{l} = −G_{l} / (H_{l} + λ)", INK, 25, "middle"))
    margin(656, ["w : L_{t} × 1", "an L_{t} × L_{t} diagonal solve", "= L_{t} divisions"])
    s.append(arrow(uid, f"M {CX},718 L {CX},742", INK, "i"))

    # 2D
    s.append(box(uid, BX, 746, BW, 80, INK, 1.8))
    s.append(rich(BX + 20, 776, "2D · route every row to its leaf, take a small step", INK_2, 20, weight=500))
    s.append(rich(CX, 810, "f_{t} = M^{(t)} w^{(t)},     z^{(t)} = z^{(t−1)} + η f_{t}", INK, 23, "middle"))
    margin(768, ["M : n × L_{t}", "f_{t}, z : n × 1"])

    # the outer loop-back
    s.append(arrow(uid, f"M {BX-2},786 C 112,786 100,772 100,730 L 100,340 "
                        f"C 100,300 112,294 {BX-4},294", PURPLE, "p", 2.0))
    s.append(f'<g transform="rotate(-90 82 560)">'
             + rich(82, 560, "t ← t + 1,  until t = T", PURPLE, 22, "middle") + "</g>")

    s.append(arrow(uid, f"M {CX},830 L {CX},872", INK, "i"))

    # -- step 3 ---------------------------------------------------------------
    s.append(box(uid, BX - 40, 876, BW + 80, 118, INK, 1.8))
    s.append(rich(BX - 20, 906, "Step 3 · new data X_{test} : m × n_{test}", INK_2, 20, weight=500))
    s.append(rich(CX, 942, "z_{test} = z^{(0)}_{test} + η Σ_{t} M^{(t)}_{test} w^{(t)}", INK, 24, "middle"))
    s.append(rich(CX, 978, "p_{test} = σ(z_{test}),     ŷ = 𝟙(p_{test} ≥ 0.5)", INK, 24, "middle"))
    # this box is 40 wider than the others, so its notes start further right
    for i, t in enumerate(["everything : n_{test} × 1", "only M changes"]):
        s.append(rich(684, 936 + 22 * i, t, BLUE, 19, weight=500))

    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 2 -- the dense Hessian and the diagonal one
# =========================================================================
def hessian_figure():
    uid, W, H = "xh", 880, 500
    N, C = 6, 38
    s = open_svg(uid, W, H, "A dense Hessian next to a diagonal one",
                 "Two six-by-six grids. On the left, logistic regression: the Hessian with "
                 "respect to the weights is X times diag(h) times X transpose, p by p, and every "
                 "cell is hatched because every weight touches every row, so every pair of weights "
                 "is coupled and a Newton step needs a real matrix solve. On the right, binary "
                 "XGBoost: the Hessian with respect to the predictions z is the Jacobian of the "
                 "gradient, n by n, and only the diagonal cells are hatched; every off-diagonal cell "
                 "reads zero, because row i's loss only sees z i. An arrow collapses the diagonal "
                 "into a single column vector h, n by 1, so inverting it means dividing by each "
                 "entry. A note underneath says the same diagonal sits inside both: logistic "
                 "regression's X folds it back into a dense matrix.")

    def grid(x0, y0, cols=N, rows=N):
        p = "".join(f'<path d="M {x0 + C*i},{y0} L {x0 + C*i},{y0 + C*rows}"/>' for i in range(cols + 1))
        p += "".join(f'<path d="M {x0},{y0 + C*j} L {x0 + C*cols},{y0 + C*j}"/>' for j in range(rows + 1))
        return stroke_g(uid, p, INK, 1.4)

    # -- left: logistic regression -------------------------------------------
    LX, GY = 64, 132
    s.append(hand(40, 50, "logistic regression", PURPLE, 29))
    s.append(hand(40, 76, "differentiate with respect to the weights w", INK_2, 19, weight=500))
    s.append(rich(40, 108, "H_{w} = X diag(h) X^{T}", PURPLE, 23))
    s.append(f'<clipPath id="{uid}-cl"><rect x="{LX}" y="{GY}" width="{C*N}" height="{C*N}"/></clipPath>')
    s.append(f'<g clip-path="url(#{uid}-cl)">'
             + hatch(uid, LX - 10, GY - 10, LX + C*N + 10, GY + C*N + 10, 7, PURPLE, 1.1, 0.55) + "</g>")
    s.append(grid(LX, GY))
    for i, t in enumerate(["every weight", "touches every", "row, so every", "pair of weights", "is coupled"]):
        s.append(hand(LX + C*N + 18, GY + 40 + 24 * i, t, PURPLE, 19, weight=500))
    s.append(hand(LX + C*N/2, GY + C*N + 32, "m × m, and nothing in it is zero", BLUE, 21, "middle"))
    s.append(hand(LX + C*N/2, GY + C*N + 58, "a Newton step needs a real matrix solve", INK_2, 18, "middle", 500))

    # the crease between the two halves
    s.append(stroke_g(uid, f'<path d="M 440,26 L 440,{H-70}"/>', "#cfc5aa", 1.2, "pen2", 0.9))

    # -- right: XGBoost --------------------------------------------------------
    RX, VX = 472, 786
    s.append(hand(464, 50, "binary XGBoost", GREEN, 29))
    s.append(hand(464, 76, "differentiate with respect to the predictions z", INK_2, 19, weight=500))
    s.append(rich(464, 108, "H = J_{z}(g) = diag(h)", GREEN, 23))
    diag = "".join(f'<rect x="{RX + C*i}" y="{GY + C*i}" width="{C}" height="{C}"/>' for i in range(N))
    s.append(f'<clipPath id="{uid}-cd">{diag}</clipPath>'
             f'<clipPath id="{uid}-cv"><rect x="{VX}" y="{GY}" width="{C}" height="{C*N}"/></clipPath>')
    s.append(f'<g clip-path="url(#{uid}-cd)">'
             + hatch(uid, RX - 10, GY - 10, RX + C*N + 10, GY + C*N + 10, 6, GREEN, 1.15, 0.6) + "</g>")
    for i in range(N):
        for j in range(N):
            if i != j:
                s.append(hand(RX + C*j + C/2, GY + C*i + 26, "0", GHOST_2, 17, "middle", 500))
    s.append(grid(RX, GY))

    # collapse arrow and the vector it becomes
    s.append(arrow(uid, f"M {RX + C*N + 10},{GY + C*N/2} L {VX - 10},{GY + C*N/2}", BLUE, "b", 1.7))
    s.append(hand((RX + C*N + VX) / 2, GY + C*N/2 + 28, "keep the", BLUE, 18, "middle", 500))
    s.append(hand((RX + C*N + VX) / 2, GY + C*N/2 + 48, "diagonal", BLUE, 18, "middle", 500))
    s.append(f'<g clip-path="url(#{uid}-cv)">'
             + hatch(uid, VX - 10, GY - 10, VX + C + 10, GY + C*N + 10, 6, GREEN, 1.15, 0.6) + "</g>")
    s.append(grid(VX, GY, 1, N))
    s.append(hand(VX + C/2, GY - 10, "h", GREEN, 26, "middle"))
    s.append(hand(VX + C/2, GY + C*N + 32, "n × 1", BLUE, 21, "middle"))

    s.append(hand(RX + C*N/2, GY + C*N + 32, "n × n, but only n numbers live in it", BLUE, 21, "middle"))
    s.append(rich(RX + C*N/2, GY + C*N + 58, "row i's loss sees only z_{i}, so ∂g_{i}/∂z_{j} = 0", INK_2, 18, "middle", 500))

    # -- underneath: the same diagonal is in both ------------------------------
    s.append(rich(W/2, H - 30, "the same diag(h) sits inside both: in logistic regression, X folds it back into a dense m × m",
                  INK_2, 20, "middle", 500))
    s.append(stroke_g(uid, f'<path d="M 150,{H-18} C 300,{H-12} 560,{H-22} 730,{H-15}"/>', INK_2, 1.2, "pen2", 0.7))

    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 3 -- M w: one-hot rows pick out leaf weights
# =========================================================================
def routing_figure():
    uid, W, H = "xr", 880, 556
    LEAF = [PURPLE, GREEN, AMBER]
    s = open_svg(uid, W, H, "How the routing matrix M turns leaf weights into one prediction per row",
                 "A small tree splits four samples into three leaves. Leaf 1 holds sample 1 and has "
                 "weight minus 0.40; leaf 2 holds sample 3 and has weight plus 0.40; leaf 3 holds "
                 "samples 2 and 4 and has weight plus 0.67. The numbers come from round one, where "
                 "every probability is 0.5, so each gradient is 0.5 minus the label and each Hessian "
                 "is 0.25, with labels 0, 1, 1, 1 and lambda equal to 1. Below, the four-by-three "
                 "routing matrix M has a single 1 in each row, in the column of the leaf that sample "
                 "landed in. Multiplying M by the three leaf weights gives the four-row output "
                 "minus 0.40, plus 0.67, plus 0.40, plus 0.67: each row simply copies its leaf's "
                 "weight. Run backwards, M transpose times g adds up each leaf's G.")

    # -- the tree -------------------------------------------------------------
    def node(cx, y, w, txt, color=INK):
        s.append(box(uid, cx - w/2, y, w, 40, color, 1.7))
        s.append(rich(cx, y + 27, txt, color, 21, "middle"))

    def leaf(cx, y, k, members, wt):
        col = LEAF[k]
        s.append(box(uid, cx - 84, y, 168, 58, col, 2.0))
        s.append(rich(cx, y + 24, f"leaf {k+1} · samples {members}", col, 19, "middle", 500))
        s.append(rich(cx, y + 48, f"w_{{{k+1}}} = {wt}", col, 22, "middle"))

    edge = lambda d: s.append(stroke_g(uid, f'<path d="{d}"/>', INK, 1.6))
    edge("M 228,72 C 200,100 160,118 132,142")
    edge("M 300,72 C 330,90 360,94 380,98")
    edge("M 360,140 C 340,158 320,168 304,178")
    edge("M 440,140 C 460,158 476,168 488,178")
    s.append(hand(166, 104, "yes", INK_2, 17, "middle", 500))
    s.append(hand(350, 78, "no", INK_2, 17, "middle", 500))
    s.append(hand(310, 160, "yes", INK_2, 17, "middle", 500))
    s.append(hand(484, 154, "no", INK_2, 17, "middle", 500))
    node(262, 32, 150, "X_{1,i} ≤ τ_{1} ?")
    node(400, 100, 150, "X_{2,i} ≤ τ_{2} ?")
    leaf(118, 144, 0, "{1}", "−0.40")
    leaf(300, 180, 1, "{3}", "+0.40")
    leaf(490, 180, 2, "{2, 4}", "+0.67")

    for i, (t, c, z) in enumerate([
            ("round 1, so p = 0.5 everywhere:", INK, 20),
            ("g_{i} = 0.5 − y_{i},   h_{i} = 0.25", INK_2, 19),
            ("y = (0, 1, 1, 1),   λ = 1", INK_2, 19),
            ("w_{l} = −G_{l} / (H_{l} + 1)", INK_2, 19),
            ("leaf 3: G = −1, H = 0.5 → +0.67", INK_2, 19)]):
        s.append(rich(600, 56 + 28 * i, t, c, z, weight=600 if i == 0 else 500))

    # -- the product M w = f -------------------------------------------------------
    MX, GY, CW, RH = 150, 326, 50, 42
    WX, WW = 350, 74
    FX, FW = 500, 80
    route = [0, 2, 1, 2]                        # sample -> leaf
    wts = ["−0.40", "+0.40", "+0.67"]

    s.append(rich(MX + 1.5*CW, 286, "M^{(t)}", INK, 26, "middle"))
    s.append(rich(WX + WW/2, 286, "w^{(t)}", INK, 26, "middle"))
    s.append(rich(FX + FW/2, 286, "f_{t}", INK, 26, "middle"))
    for k in range(3):
        s.append(hand(MX + CW*k + CW/2, GY - 8, str(k + 1), LEAF[k], 17, "middle", 500))

    clips = []
    for i, k in enumerate(route):
        clips.append((f"m{i}", MX + CW*k, GY + RH*i, CW, RH, LEAF[k]))
        clips.append((f"f{i}", FX, GY + RH*i, FW, RH, LEAF[k]))
    wy = GY + RH/2
    for k in range(3):
        clips.append((f"w{k}", WX, wy + RH*k, WW, RH, LEAF[k]))
    for cid, x, y, w, h, col in clips:
        s.append(f'<clipPath id="{uid}-{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>'
                 f'<g clip-path="url(#{uid}-{cid})">'
                 + hatch(uid, x - 6, y - 6, x + w + 6, y + h + 6, 7, col, 1.0, 0.32) + "</g>")

    def cells(x0, y0, cols, rows, cw):
        p = "".join(f'<path d="M {x0 + cw*i},{y0} L {x0 + cw*i},{y0 + RH*rows}"/>' for i in range(cols + 1))
        p += "".join(f'<path d="M {x0},{y0 + RH*j} L {x0 + cw*cols},{y0 + RH*j}"/>' for j in range(rows + 1))
        return stroke_g(uid, p, INK, 1.4)

    s.append(cells(MX, GY, 3, 4, CW))
    s.append(cells(WX, wy, 1, 3, WW))
    s.append(cells(FX, GY, 1, 4, FW))
    for i, k in enumerate(route):
        s.append(hand(MX - 12, GY + RH*i + 28, f"sample {i+1}", INK_2, 18, "end", 500))
        for j in range(3):
            if j == k:
                s.append(hand(MX + CW*j + CW/2, GY + RH*i + 30, "1", LEAF[k], 25, "middle", 700))
            else:
                s.append(hand(MX + CW*j + CW/2, GY + RH*i + 29, "0", GHOST_2, 20, "middle", 500))
        s.append(hand(FX + FW/2, GY + RH*i + 29, wts[k], LEAF[k], 22, "middle"))
    for k in range(3):
        s.append(hand(WX + WW/2, wy + RH*k + 29, wts[k], LEAF[k], 22, "middle"))
    s.append(hand(452, GY + 2*RH + 12, "=", INK, 34, "middle"))

    s.append(rich(MX + 1.5*CW, 530, "4 × 3  =  n × L_{t}", BLUE, 20, "middle"))
    s.append(rich(WX + WW/2, 530, "L_{t} × 1", BLUE, 20, "middle"))
    s.append(rich(FX + FW/2, 530, "n × 1", BLUE, 20, "middle"))

    for i, (t, c, z) in enumerate([
            ("each row of M has exactly one 1:", INK, 20),
            ("the leaf that sample landed in", INK_2, 19),
            ("so M w just copies that leaf's", INK_2, 19),
            ("weight into the sample's row", INK_2, 19),
            ("", INK_2, 19),
            ("run it backwards and M^{T} g", BLUE, 19),
            ("adds up each leaf's G", BLUE, 19)]):
        if t:
            s.append(rich(620, 354 + 26 * i, t, c, z, weight=600 if i == 0 else 500))

    s.append("</svg>")
    return "".join(s)


HEADER = """{%- comment -%}
  Hand-drawn sketch for the XGBoost-in-matrix-notation post. GENERATED by
  tools/gen_sketch_xgb.py, which borrows its pens and paper from gen_sketch.py --
  change the generator and re-run it rather than nudging coordinates in here:

      python3 tools/gen_sketch_xgb.py _includes

  Shapes (m × n, n × 1, ...) are always in the blue pen.
{%- endcomment -%}
"""

if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    for name, fn in (("diagram-xgb-pipeline", pipeline_figure),
                     ("diagram-xgb-hessian", hessian_figure),
                     ("diagram-xgb-routing", routing_figure)):
        with open(f"{out}/{name}.html", "w", encoding="utf-8") as f:
            f.write(HEADER + fn() + "\n")
    print("wrote includes to", out)
