#!/usr/bin/env python3
"""
Generates the hand-drawn sketches for Part 6 (regression) of the pipeline series.

    python3 tools/gen_sketch_ds06.py _includes

Pens and paper come from gen_sketch.py and gen_sketch_xgb.py. Every number below was
computed by parts/part06_*.py in the companion project and copied from
results/part06.json; the 300 dots in the collinearity sketch are in CLOUD.
"""
import math

from gen_sketch import (BLUE, GHOST, GHOST_2, GREEN, INK, INK_2, PURPLE, RED,
                        double_stroke, hand, hatch, polyline, stroke_g)
from gen_sketch_xgb import open_svg

# ---- results/part06.json, assumptions ------------------------------------
DECILE_MILES = [0.6691, 0.9102, 1.0795, 1.3198, 1.5677, 1.861, 2.2687, 3.0259, 4.7084, 13.3884]
DECILE_MEAN = [-4.2518, -3.1287, -2.5355, -0.9945, 2.6485, 1.1421, 1.8009, 3.3943, 4.1824, -2.0268]
DECILE_SD = [5.4086, 4.6229, 5.0654, 6.9958, 11.6946, 7.4815, 7.1294, 7.8085, 11.0867, 13.4198]
QQ_Z = [-3.0902, -2.3263, -1.6449, -0.6745, 0.0, 0.6745, 1.6449, 2.3263, 3.0902]
QQ_R = [-3.1295, -1.8205, -1.0429, -0.5499, -0.1743, 0.3247, 1.6399, 3.5082, 8.6122]
MILES_B = 2.3485
MILES_SE = [("textbook", 0.0164), ("robust (HC3)", 0.0265), ("clustered by hour", 0.0375), ("clustered by zone", 0.1145)]


# =========================================================================
#  Figure 1 -- four broken assumptions, each drawn from the taxi residuals
# =========================================================================
def residuals_figure():
    uid, W, H = "ds06a", 880, 800
    s = open_svg(uid, W, H, "Four broken assumptions, drawn from the taxi model's own residuals",
                 "Four panels. One, linearity: average residual in ten bands of trip distance runs from minus 4.3 "
                 "minutes on the shortest routes up to plus 4.2 near five miles and back to minus 2.0 on the longest, "
                 "a bend, where it should be flat at zero. Two, constant variance: the spread of residuals in the same bands "
                 "grows from about 5 minutes to about 13, a fan. Three, normal errors: a quantile plot follows no "
                 "straight line; the largest one in a thousand residuals is 8.6 standard deviations above zero where a normal "
                 "curve expects 3.1. Four, independence: the 95 percent interval for minutes per mile, centred on "
                 "2.35, is seven times wider once trips are clustered by pickup zone than the textbook one.")
    lx = lambda m: math.log(m / 0.55) / math.log(16 / 0.55)

    def frame(ox, oy, n, title, note):
        s.append(hand(ox + 22, oy + 42, f"{n}. {title}", INK, 27))
        s.append(hand(ox + 22, oy + 66, note, INK_2, 19, weight=500))

    def milesaxis(ox, base):
        s.append(stroke_g(uid, f'<path d="M {ox+52},{base} L {ox+410},{base}"/>', INK, 1.8))
        for m in (1, 2, 5, 10):
            x = ox + 60 + 340 * lx(m)
            s.append(stroke_g(uid, f'<path d="M {x:.1f},{base-1} L {x:.1f},{base+7}"/>', INK, 1.5))
            s.append(hand(round(x, 1), base + 27, str(m), INK_2, 18, "middle", 500))
        s.append(hand(ox + 230, base + 50, "usual miles of the route (log scale)", INK_2, 18, "middle", 500))

    # 1 -- linearity
    ox, oy, zero, k = 8, 6, 216, 15.5
    frame(ox, oy, 1, "linearity: a bend", "average residual, minutes")
    s.append(stroke_g(uid, f'<path d="M {ox+52},{zero} L {ox+410},{zero}"/>', GHOST, 2.0, "pen", 1, "9 7"))
    s.append(hand(ox + 200, zero + 24, "0 = what we want", GHOST_2, 18, weight=500))
    pts = [(ox + 60 + 340 * lx(m), zero - k * r) for m, r in zip(DECILE_MILES, DECILE_MEAN)]
    s.append(double_stroke(uid, polyline(pts), PURPLE, 2.4))
    s.append("".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.6" fill="{PURPLE}"/>' for x, y in pts))
    s.append(hand(pts[0][0] + 14, pts[0][1] + 10, "&#8722;4.3", PURPLE, 21))
    s.append(hand(pts[8][0], pts[8][1] - 14, "+4.2", PURPLE, 21, "middle"))
    s.append(hand(pts[9][0] - 6, pts[9][1] + 28, "&#8722;2.0", PURPLE, 21, "middle"))
    milesaxis(ox, 312)

    # 2 -- constant variance
    ox, zero, k = 440, 206, 6.0
    frame(ox, oy, 2, "constant variance: a fan", "&#177;1 standard deviation of the residuals")
    s.append(stroke_g(uid, f'<path d="M {ox+52},{zero} L {ox+410},{zero}"/>', GHOST, 2.0, "pen", 1, "9 7"))
    bars = ""
    for m, sd in zip(DECILE_MILES, DECILE_SD):
        x = ox + 60 + 340 * lx(m)
        bars += f'<path d="M {x:.1f},{zero-k*sd:.1f} L {x:.1f},{zero+k*sd:.1f}"/>'
        bars += "".join(f'<path d="M {x-6:.1f},{zero+q*k*sd:.1f} L {x+6:.1f},{zero+q*k*sd:.1f}"/>' for q in (-1, 1))
    s.append(stroke_g(uid, bars, PURPLE, 2.4))
    s.append(hand(ox + 76, zero - 46, "&#177;5.4", PURPLE, 21, "middle"))
    s.append(hand(ox + 382, zero - 90, "&#177;13.4", PURPLE, 21, "middle"))
    s.append(hand(ox + 176, zero - 104, "&#177;11.7, swollen by routes", RED, 18, "middle", 500))
    milesaxis(ox, 312)

    # 3 -- normality
    ox, oy, base = 8, 396, 716
    frame(ox, oy, 3, "normal errors: a long right tail", "residual quantiles against a normal curve")
    X, Y = (lambda z: ox + 210 + 50 * z), (lambda r: base - 74 - 21 * r)
    s.append(stroke_g(uid, f'<path d="M {ox+42},{base} L {ox+410},{base}"/>', INK, 1.8))
    s.append(stroke_g(uid, f'<path d="M {X(-3.1)},{Y(-3.1)} L {X(3.3)},{Y(3.3)}"/>', GHOST, 2.0, "pen", 1, "9 7"))
    pts = [(X(z), Y(r)) for z, r in zip(QQ_Z, QQ_R)]
    s.append(double_stroke(uid, polyline(pts), PURPLE, 2.4))
    s.append("".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.6" fill="{PURPLE}"/>' for x, y in pts))
    s.append(hand(pts[-1][0] - 16, pts[-1][1] + 26, "8.6 SDs out", PURPLE, 21, "end"))
    s.append(hand(X(3.3) - 4, Y(3.3) + 34, "normal: 3.1", GHOST_2, 19, "middle", 500))
    s.append(hand(ox + 226, base + 27, "where a normal curve would put them", INK_2, 18, "middle", 500))
    s.append(hand(ox + 226, base + 50, "(last dot: the top 1 in 1,000)", INK_2, 18, "middle", 500))

    # 4 -- independence
    ox = 440
    frame(ox, oy, 4, "independence: false precision", "95% interval for minutes per mile")
    X = lambda b: ox + 285 + 480 * (b - MILES_B)
    s.append(stroke_g(uid, f'<path d="M {X(MILES_B)},{oy+96} L {X(MILES_B)},{base}"/>', GHOST, 1.8, "pen", 1, "7 7"))
    for i, (name, se) in enumerate(MILES_SE):
        y = oy + 122 + 52 * i
        c = RED if i == 3 else PURPLE
        a, b = X(MILES_B - 1.96 * se), X(MILES_B + 1.96 * se)
        s.append(stroke_g(uid, f'<path d="M {a:.1f},{y} L {b:.1f},{y}"/><path d="M {a:.1f},{y-8} L {a:.1f},{y+8}"/>'
                               f'<path d="M {b:.1f},{y-8} L {b:.1f},{y+8}"/>', c, 2.6))
        s.append(hand(ox + 22, y + 6, name, c, 20, weight=500))
    s.append(stroke_g(uid, f'<path d="M {ox+165},{base} L {ox+412},{base}"/>', INK, 1.8))
    for b in (2.15, 2.35, 2.55):
        s.append(stroke_g(uid, f'<path d="M {X(b):.1f},{base-1} L {X(b):.1f},{base+7}"/>', INK, 1.5))
        s.append(hand(round(X(b), 1), base + 27, f"{b:.2f}", INK_2, 18, "middle", 500))
    s.append(hand(ox + 220, base + 50, "same trips, same slope, 7&#215; the uncertainty", RED, 19, "middle"))

    s.append(stroke_g(uid, f'<path d="M 440,26 L 440,{H-24}"/><path d="M 30,388 L {W-30},388"/>', "#cfc5aa", 1.2, "pen2", 0.9))
    s.append(hand(440 + 176, 206 - 82, "missing from the history", RED, 18, "middle", 500))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 2 -- multicollinearity: the cloud, and what it does to one slope
# =========================================================================
CLOUD = [
    (0.424, 0.933), (0.512, 0.937), (0.554, 0.734), (0.726, 0.762), (0.86, 0.741), (0.006, 1.059),
    (0.326, 0.942), (0.497, 0.783), (-0.034, 1.111), (-0.177, 1.179), (0.401, 0.884), (0.392, 0.815),
    (0.409, 0.952), (0.68, 0.789), (-0.061, 1.143), (0.336, 0.928), (0.43, 0.915), (0.343, 1.0),
    (0.045, 1.062), (0.306, 0.964), (0.589, 0.755), (0.346, 0.932), (-0.069, 1.128), (0.429, 0.905),
    (0.871, 0.77), (-0.08, 1.044), (0.122, 1.116), (0.33, 1.031), (0.216, 1.038), (0.231, 1.008),
    (0.289, 0.993), (0.475, 0.925), (0.306, 0.937), (-0.119, 1.1), (0.513, 0.957), (0.098, 1.019),
    (0.264, 1.069), (-0.143, 1.129), (0.862, 0.747), (0.194, 1.022), (0.035, 1.094), (0.38, 0.948),
    (0.067, 1.057), (0.973, 0.744), (0.151, 1.106), (0.065, 1.055), (0.527, 0.862), (0.477, 0.918),
    (0.786, 0.823), (0.477, 0.936), (0.883, 0.779), (-0.086, 1.12), (1.174, 0.569), (0.327, 0.916),
    (0.407, 0.941), (0.527, 0.85), (0.148, 1.039), (0.497, 0.759), (0.165, 1.033), (0.327, 1.055),
    (0.429, 0.902), (0.682, 0.872), (0.811, 0.716), (0.335, 0.891), (0.397, 0.883), (0.132, 0.941),
    (0.202, 1.021), (0.434, 0.953), (0.494, 0.836), (0.634, 0.791), (1.072, 0.676), (0.305, 1.049),
    (0.079, 1.038), (1.172, 0.561), (0.344, 0.884), (0.209, 1.022), (0.014, 1.105), (0.658, 0.69),
    (0.399, 0.971), (0.662, 0.848), (0.424, 0.857), (-0.321, 1.191), (0.684, 0.787), (0.268, 1.02),
    (0.393, 0.949), (0.48, 0.841), (0.57, 0.847), (0.413, 0.912), (0.211, 0.952), (0.337, 0.927),
    (0.374, 0.914), (0.116, 0.975), (0.183, 1.018), (0.356, 0.958), (0.667, 0.771), (0.206, 0.997),
    (0.74, 0.781), (0.503, 0.877), (0.434, 0.909), (0.034, 1.083), (0.559, 0.908), (0.298, 0.92),
    (0.175, 1.024), (0.519, 0.858), (0.686, 0.854), (0.309, 0.917), (0.479, 0.881), (0.187, 1.059),
    (0.633, 0.822), (0.382, 0.836), (0.888, 0.658), (0.702, 0.901), (0.588, 0.954), (0.198, 1.052),
    (0.283, 0.971), (0.284, 0.953), (-0.054, 1.16), (0.221, 0.969), (0.103, 1.008), (0.365, 1.004),
    (-0.08, 1.217), (0.346, 0.879), (0.28, 0.919), (0.157, 1.061), (0.342, 0.955), (0.306, 0.912),
    (0.578, 0.877), (0.19, 0.881), (0.583, 0.856), (0.576, 0.901), (0.414, 0.872), (0.013, 1.04),
    (0.189, 1.008), (1.348, 0.558), (0.369, 0.884), (0.641, 0.774), (0.332, 0.883), (0.424, 0.872),
    (0.74, 0.848), (0.824, 0.713), (0.625, 0.783), (0.14, 1.073), (0.282, 0.986), (0.419, 0.882),
    (0.348, 0.941), (0.402, 0.952), (0.387, 0.933), (0.188, 0.968), (0.052, 0.988), (0.027, 1.03),
    (0.261, 1.024), (1.081, 0.58), (0.716, 0.716), (-0.267, 1.185), (0.509, 0.883), (0.076, 1.059),
    (0.253, 0.969), (0.055, 1.046), (0.497, 0.901), (0.303, 0.896), (0.59, 0.847), (0.383, 0.95),
    (0.312, 0.844), (0.054, 1.034), (0.177, 1.038), (0.8, 0.663), (0.462, 0.889), (-0.054, 1.185),
    (0.825, 0.78), (0.331, 0.947), (0.447, 0.835), (0.309, 0.953), (0.403, 0.87), (0.819, 0.827),
    (0.048, 1.07), (0.426, 0.909), (0.25, 0.985), (0.265, 0.94), (0.428, 0.916), (0.586, 0.893),
    (0.494, 0.915), (0.432, 0.929), (0.942, 0.7), (0.734, 0.706), (0.554, 0.926), (0.55, 0.888),
    (0.37, 0.858), (0.414, 0.887), (0.464, 0.923), (0.361, 0.92), (0.227, 0.913), (0.944, 0.673),
    (0.05, 1.097), (0.448, 0.802), (0.286, 0.921), (0.707, 0.725), (0.008, 1.042), (0.486, 0.773),
    (0.785, 0.811), (0.371, 0.85), (-0.258, 1.197), (0.236, 0.987), (0.417, 0.929), (0.187, 1.022),
    (0.205, 1.065), (0.923, 0.687), (0.474, 0.868), (0.017, 1.049), (0.551, 0.842), (0.421, 0.968),
    (0.14, 1.014), (0.169, 0.912), (-0.141, 1.147), (1.111, 0.558), (0.557, 0.81), (0.341, 0.833),
    (-0.305, 1.208), (0.551, 0.87), (0.53, 0.853), (0.26, 0.955), (0.426, 0.918), (0.491, 0.961),
    (0.149, 0.981), (0.55, 0.773), (-0.146, 1.12), (0.361, 0.979), (0.605, 0.853), (0.207, 0.943),
    (0.434, 0.968), (0.532, 0.803), (0.851, 0.704), (0.422, 0.895), (0.555, 0.828), (0.018, 1.135),
    (0.414, 0.896), (-0.015, 1.002), (0.028, 1.003), (0.426, 0.857), (0.131, 0.969), (0.739, 0.855),
    (0.369, 0.915), (0.169, 0.956), (0.489, 0.848), (0.805, 0.808), (0.058, 1.039), (0.021, 1.104),
    (0.418, 0.954), (0.571, 0.971), (0.385, 0.889), (0.222, 0.912), (0.383, 0.883), (0.788, 0.821),
    (0.634, 0.882), (0.503, 0.895), (0.422, 0.926), (0.06, 0.981), (0.107, 1.002), (0.704, 0.879),
    (0.02, 1.153), (0.724, 0.753), (0.459, 0.865), (0.321, 0.879), (0.764, 0.765), (0.472, 0.85),
    (-0.171, 1.128), (0.272, 1.04), (1.147, 0.592), (0.427, 0.909), (0.713, 0.688), (0.102, 1.113),
    (1.021, 0.668), (0.745, 0.791), (0.076, 1.066), (0.482, 0.888), (0.763, 0.824), (0.117, 1.071),
    (-0.238, 1.18), (1.209, 0.714), (0.5, 0.971), (0.335, 0.945), (0.057, 1.019), (0.059, 1.065),
    (0.352, 0.915), (0.462, 0.943), (0.333, 0.89), (0.542, 0.831), (0.389, 0.919), (0.451, 0.904),
    (0.231, 1.02), (0.4, 0.872), (0.272, 1.05), (0.285, 0.996), (-0.075, 1.161), (0.144, 1.142),
    (0.313, 0.995), (-0.109, 1.137), (0.662, 0.896), (0.618, 0.91), (0.155, 1.005), (0.403, 0.935),
]


def collinear_figure():
    uid, W, H = "ds06b", 880, 560
    s = open_svg(uid, W, H, "What multicollinearity does to two coefficients",
                 "Left: 300 dots. Each is one regression on a fresh sample of 1,000 trips, with the usual miles and the usual "
                 "minutes of the route both in the model. The dots form a thin tilted cloud: when the miles coefficient comes out "
                 "high, the minutes coefficient comes out low, correlation minus 0.92, and 7 percent of samples even give "
                 "miles a negative sign. Right: the miles coefficient with its 95 percent interval in three models. Alone it is "
                 "2.35, plus or minus 0.03. With usual minutes and zone medians added it is 0.18, plus or minus 0.08. With rounded "
                 "kilometres added as well it is minus 0.42, plus or minus 0.63. The April error of the last two models is the "
                 "same, 5.03 minutes.")
    # left: the cloud
    s.append(hand(30, 46, "300 samples, 300 answers", INK, 27))
    s.append(hand(30, 71, "each dot: one fit on 1,000 trips", INK_2, 19, weight=500))
    X, Y = (lambda b: 160 + 215 * b), (lambda b: 440 - 300 * (b - 0.35))
    s.append(stroke_g(uid, f'<path d="M 70,450 L 440,450"/><path d="M 70,450 L 70,100"/>', INK, 1.9))
    for v in (0, 0.5, 1):
        s.append(stroke_g(uid, f'<path d="M {X(v):.1f},449 L {X(v):.1f},457"/>', INK, 1.5))
        s.append(hand(round(X(v), 1), 477, f"{v:g}", INK_2, 18, "middle", 500))
    for v in (0.5, 1.0):
        s.append(stroke_g(uid, f'<path d="M 63,{Y(v):.1f} L 71,{Y(v):.1f}"/>', INK, 1.5))
        s.append(hand(56, round(Y(v) + 6, 1), f"{v:.1f}", INK_2, 18, "end", 500))
    s.append(stroke_g(uid, f'<path d="M {X(0):.1f},450 L {X(0):.1f},110"/>', RED, 1.8, "pen", 1, "8 7"))
    s.append("".join(f'<circle cx="{X(a):.1f}" cy="{Y(b):.1f}" r="3.4" fill="{PURPLE}" opacity="0.5"/>' for a, b in CLOUD))
    s.append(hand(255, 502, "minutes added per usual mile", INK_2, 20, "middle", 500))
    s.append(f'<g transform="rotate(-90 26 270)">{hand(26, 270, "per usual minute", INK_2, 20, "middle", 500)}</g>')
    s.append(hand(262, 130, "one up, the other down:", BLUE, 21))
    s.append(hand(262, 154, "correlation &#8722;0.92", BLUE, 21))
    s.append(hand(X(0) - 8, 420, "wrong sign", RED, 19, "end"))
    s.append(hand(X(0) - 8, 440, "7% of fits", RED, 18, "end", 500))

    s.append(stroke_g(uid, f'<path d="M 468,30 L 468,{H-30}"/>', "#cfc5aa", 1.2, "pen2", 0.9))

    # right: one slope, three models
    s.append(hand(492, 46, "the same slope in three models", INK, 27))
    s.append(hand(492, 71, "miles coefficient, 95% interval, 20,000 trips", INK_2, 19, weight=500))
    X = lambda b: 590 + 95 * b
    s.append(stroke_g(uid, f'<path d="M {X(0):.1f},100 L {X(0):.1f},450"/>', RED, 1.8, "pen", 1, "8 7"))
    s.append(stroke_g(uid, '<path d="M 484,450 L 850,450"/>', INK, 1.9))
    for v in (-1, 0, 1, 2):
        s.append(stroke_g(uid, f'<path d="M {X(v):.1f},449 L {X(v):.1f},457"/>', INK, 1.5))
        s.append(hand(X(v), 477, str(v).replace("-", "&#8722;"), INK_2, 18, "middle", 500))
    rows = [("miles alone", "VIF 1.0", 2.3485, 0.0164, 150),
            ("+ usual minutes, zone medians", "VIF 7.1", 0.1836, 0.0393, 250),
            ("+ kilometres, rounded", "VIF 471", -0.4235, 0.3207, 350)]
    for name, vif, b, se, y in rows:
        s.append(hand(850, y - 22, name, INK, 21, "end"))
        lo, hi = X(b - 1.96 * se), X(b + 1.96 * se)
        s.append(stroke_g(uid, f'<path d="M {lo:.1f},{y} L {hi:.1f},{y}"/><path d="M {lo:.1f},{y-8} L {lo:.1f},{y+8}"/>'
                               f'<path d="M {hi:.1f},{y-8} L {hi:.1f},{y+8}"/>', PURPLE, 2.6))
        s.append(f'<circle cx="{X(b):.1f}" cy="{y}" r="5" fill="{PURPLE}"/>')
        s.append(hand(850, y + 34, vif, BLUE, 21, "end"))
    s.append(hand(670, 502, "minutes added per usual mile", INK_2, 20, "middle", 500))
    s.append(hand(440, 540, "April error of the last two models: 5.03 minutes each. Prediction never noticed.", GREEN, 23, "middle"))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 3 -- one route, four "best" answers
# =========================================================================
ROUTE = {'n': 633,
 'hist_edges': [20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100, 105, 110, 115, 120, 125,
                130, 135, 140, 145, 150],
 'hist': [0, 10, 37, 65, 60, 98, 99, 68, 72, 55, 23, 18, 9, 6, 3, 2, 3, 1, 0, 1, 1, 1, 1, 0, 0, 0],
 'MAE': 52.2,
 'RMSE': 53.8,
 'MAPE': 48.8,
 'pinball 0.9': 71.1,
 'median': 52.2,
 'mean': 53.8,
 'p90': 71.1}


def target_figure():
    uid, W, H = "ds06c", 880, 520
    r = ROUTE
    s = open_svg(uid, W, H, "One route, and the single number each metric would have you predict",
                 f"A histogram of {r['n']} real trips from JFK airport to Times Square, from 20 to about 150 minutes, with a long "
                 f"right tail. Four vertical lines mark the constant prediction that minimises each metric: MAPE picks {r['MAPE']:.0f} "
                 f"minutes, MAE picks the median, {r['MAE']:.0f}, RMSE picks the mean, {r['RMSE']:.0f}, and pinball loss at 0.9 picks "
                 f"the 90th percentile, {r['pinball 0.9']:.0f}.")
    X = lambda m: 70 + (m - 20) * 6.0
    base, k = 420, 250 / max(r["hist"])
    s.append(hand(30, 46, f"JFK to Times Square, {r['n']} trips", INK, 28))
    s.append(hand(30, 72, "the same trips, four different &#8220;best&#8221; predictions", INK_2, 20, weight=500))
    bars = ""
    for e, n in zip(r["hist_edges"], r["hist"]):
        if n:
            h = k * n
            cid = f"{uid}-b{e}"
            s.append(f'<clipPath id="{cid}"><rect x="{X(e)+1.5:.1f}" y="{base-h:.1f}" width="27" height="{h:.1f}"/></clipPath>'
                     f'<g clip-path="url(#{cid})">{hatch(uid, X(e)-6, base-h-6, X(e)+36, base+6, 8, INK_2, 1.0, 0.4)}</g>')
            bars += f'<path d="M {X(e)+1.5:.1f},{base} L {X(e)+1.5:.1f},{base-h:.1f} L {X(e)+28.5:.1f},{base-h:.1f} L {X(e)+28.5:.1f},{base}"/>'
    s.append(stroke_g(uid, bars, INK_2, 1.5, "pen2"))
    s.append(stroke_g(uid, f'<path d="M 56,{base} L 846,{base}"/>', INK, 2.0))
    for m in range(20, 141, 20):
        s.append(stroke_g(uid, f'<path d="M {X(m)},{base-1} L {X(m)},{base+8}"/>', INK, 1.5))
        s.append(hand(X(m), base + 29, str(m), INK_2, 19, "middle", 500))
    s.append(hand(450, base + 56, "minutes the trip took", INK_2, 20, "middle", 500))
    pens = [("MAPE", RED, 118), ("MAE", GREEN, 118), ("RMSE", PURPLE, 118), ("pinball 0.9", BLUE, 176)]
    for key, c, top in pens:
        s.append(stroke_g(uid, f'<path d="M {X(r[key]):.1f},{base+4} L {X(r[key]):.1f},{top}"/>', c, 2.6, "pen", 1, "10 7"))
    # labels sit clear of the lines, each with a short leader
    s.append(hand(226, 128, f"MAPE says {r['MAPE']:.0f}", RED, 25, "end"))
    s.append(hand(226, 151, "pulled to the short trips", RED, 19, "end", 500))
    s.append(hand(376, 94, f"MAE says {r['MAE']:.0f}: the median", GREEN, 25))
    s.append(stroke_g(uid, f'<path d="M 370,88 C 340,86 {X(r["MAE"])+4:.1f},92 {X(r["MAE"])+1:.1f},112"/>', GREEN, 1.6))
    s.append(hand(400, 134, f"RMSE says {r['RMSE']:.0f}: the mean", PURPLE, 25))
    s.append(stroke_g(uid, f'<path d="M 394,128 L {X(r["RMSE"])+4:.1f},128"/>', PURPLE, 1.6))
    s.append(hand(X(r["pinball 0.9"]) + 22, 206, f"pinball loss at 0.9 says {r['pinball 0.9']:.0f}", BLUE, 25))
    s.append(hand(X(r["pinball 0.9"]) + 22, 230, "nine trips in ten are quicker than this", BLUE, 19, weight=500))
    s.append(hand(600, 330, "a few very slow trips pull the mean", INK_2, 19, weight=500))
    s.append(hand(600, 352, "to the right of the median", INK_2, 19, weight=500))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 4 -- one width for everybody, or a width per trip
# =========================================================================
# results/part06.json, intervals: the five fifths of April trips by predicted length
PRED = [5.8, 8.6, 11.9, 16.5, 27.0]
ONE = {"lo": [0.0, 0.370, 3.396, 8.184, 22.179], "hi": [14.224, 17.125, 20.474, 25.262, 39.257],
       "cov": [97, 95, 92, 88, 72], "all": 88.8}
CQR = {"lo": [2.212, 4.017, 6.670, 10.489, 20.523], "hi": [11.815, 16.017, 20.441, 26.537, 46.227],
       "cov": [92, 90, 90, 88, 86], "all": 89.1}


def interval_figure():
    uid, W, H = "ds06d", 880, 560
    s = open_svg(uid, W, H, "Two ways to build a 90 percent interval, checked by trip length",
                 "Two panels, each with five vertical bars, one for each fifth of the April trips from shortest predicted to longest. "
                 "Left, one width for everybody: bars reach about 8.5 minutes either side of the prediction. Overall coverage is "
                 "88.8 percent, but it runs from 97 percent on the shortest trips down to 72 percent on the longest. Right, a width "
                 "learned for each trip: bars are about 10 minutes tall for short trips and 26 for long ones. Overall coverage is "
                 "89.1 percent and runs only from 92 to 86.")
    base, k = 440, 6.4
    for ox, d, title, note, c in ((30, ONE, "one width for every trip", "split conformal around the median", PURPLE),
                                  (460, CQR, "a width learned per trip", "conformalised quantile regression", GREEN)):
        s.append(hand(ox + 4, 46, title, c, 28))
        s.append(hand(ox + 4, 71, note, INK_2, 19, weight=500))
        s.append(stroke_g(uid, f'<path d="M {ox+34},{base} L {ox+390},{base}"/><path d="M {ox+34},{base} L {ox+34},130"/>', INK, 1.9))
        for m in (0, 20, 40):
            s.append(stroke_g(uid, f'<path d="M {ox+27},{base-k*m} L {ox+35},{base-k*m}"/>', INK, 1.5))
            s.append(hand(ox + 22, base - k * m + 6, str(m), INK_2, 18, "end", 500))
        s.append(hand(ox + 44, 134, "minutes", INK_2, 18, weight=500))
        for i in range(5):
            x = ox + 76 + 68 * i
            lo, hi = base - k * d["lo"][i], base - k * d["hi"][i]
            cid = f"{uid}-{ox}{i}"
            s.append(f'<clipPath id="{cid}"><rect x="{x-14}" y="{hi:.1f}" width="28" height="{lo-hi:.1f}"/></clipPath>'
                     f'<g clip-path="url(#{cid})">{hatch(uid, x-20, hi-6, x+20, lo+6, 8, c, 1.0, 0.4)}</g>')
            s.append(stroke_g(uid, f'<path d="M {x-14},{lo:.1f} L {x-14},{hi:.1f} L {x+14},{hi:.1f} L {x+14},{lo:.1f} Z"/>', c, 2.0))
            y = base - k * PRED[i]
            s.append(stroke_g(uid, f'<path d="M {x-17},{y:.1f} L {x+17},{y:.1f}"/>', INK, 2.6))
            bad = d["cov"][i] < 80
            s.append(hand(x, base + 32, f'{d["cov"][i]}%', RED if bad else BLUE, 24, "middle"))
        s.append(hand(ox + 76, base + 56, "shortest", INK_2, 18, "middle", 500))
        s.append(hand(ox + 348, base + 56, "longest", INK_2, 18, "middle", 500))
        s.append(hand(ox + 212, base + 56, "share caught", BLUE, 19, "middle", 500))
        s.append(hand(ox + 212, base + 92, f'all April trips: {d["all"]}%', BLUE, 24, "middle"))
    s.append(hand(256, 172, "long trips miss", RED, 20, "middle"))
    s.append(hand(256, 194, "far too often", RED, 20, "middle"))
    s.append(hand(690, 172, "wide only where", GREEN, 20, "middle"))
    s.append(hand(690, 194, "it needs to be", GREEN, 20, "middle"))
    s.append(stroke_g(uid, f'<path d="M 440,30 L 440,{H-30}"/>', "#cfc5aa", 1.2, "pen2", 0.9))
    s.append("</svg>")
    return "".join(s)


HEADER = """{%- comment -%}
  Hand-drawn sketch for Part 6 of the data science pipeline series. GENERATED by
  tools/gen_sketch_ds06.py; the numbers come from the companion project's
  results/part06.json. Change the generator and re-run it:

      python3 tools/gen_sketch_ds06.py _includes
{%- endcomment -%}
"""

if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    for name, fn in (("residuals", residuals_figure), ("collinear", collinear_figure),
                     ("target", target_figure), ("intervals", interval_figure)):
        with open(f"{out}/diagram-ds06-{name}.html", "w", encoding="utf-8") as f:
            f.write(HEADER + fn() + "\n")
    print("wrote includes to", out)
