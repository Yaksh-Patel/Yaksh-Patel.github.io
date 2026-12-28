#!/usr/bin/env python3
"""
Hand-drawn sketches for Part 11 (cloud and deployment) of the pipeline series.

    python3 tools/gen_sketch_ds11.py _includes

Pens and paper come from gen_sketch.py and gen_sketch_xgb.py. The curve in the
batch-size figure is measured: the numbers are copied from
results/part11.json (throughput_one_core) in the companion project.
"""
import math

from gen_sketch import BLUE, GHOST, GHOST_2, GREEN, INK, INK_2, PURPLE, RED, double_stroke, hand, hatch, polyline, stroke_g
from gen_sketch_xgb import AMBER, arrow, box, open_svg

AWS, GCP, AZ = AMBER, BLUE, PURPLE


# =========================================================================
#  Figure 1 -- one architecture, three sets of names
# =========================================================================
def architecture_figure():
    uid, W, H = "ds11a", 880, 850
    s = open_svg(uid, W, H, "One machine-learning architecture with the AWS, Google Cloud and Azure names on it",
                 "Three rows of boxes joined by arrows. Top row, left to right: the data lake and warehouse "
                 "feeds training pipelines, which feed the model registry. Middle row: the registry sends one "
                 "pinned model version both to a batch job and to an online service. The batch job also reads "
                 "rows to score from the lake and writes a predictions table. Bottom row: whoever acts on the "
                 "prediction gets it from the table or from the online service, and monitoring collects what "
                 "was predicted and what happened. A green arrow runs from monitoring back to the data lake, "
                 "because real outcomes become new training data. Each box lists the AWS name in amber, the "
                 "Google Cloud name in blue and the Azure name in purple. A red dashed frame around everything "
                 "is identity, secrets and private networking, with each cloud's names for those along the bottom.")
    X, BW, BH = [58, 326, 594], 236, 122
    Y = [92, 292, 492]

    s.append(box(uid, 14, 66, 852, 768, RED, 2.0, "12 9", None, 16))
    s.append(hand(30, 40, "the same drawing in every cloud", INK, 28))
    for x, t, c in ((470, "AWS", AWS), (560, "Google Cloud", GCP), (720, "Azure", AZ)):
        s.append(hand(x, 40, t, c, 25))

    def node(c, r, head, names):
        x, y = X[c], Y[r]
        s.append(box(uid, x, y, BW, BH, INK, 1.8))
        s.append(hand(x + 14, y + 30, head, INK, 23))
        for i, (t, col) in enumerate(names):
            s.append(hand(x + 14, y + 57 + 24 * i, t, col, 19, weight=600))

    three = lambda a, g, z: [(a, AWS), (g, GCP), (z, AZ)]
    node(0, 0, "lake and warehouse", three("S3, Redshift", "Cloud Storage, BigQuery", "Data Lake Storage, Fabric"))
    node(1, 0, "training pipeline", three("SageMaker Pipelines", "Agent Platform Pipelines", "Azure ML pipelines"))
    node(2, 0, "model registry", three("SageMaker Model Registry", "Model Registry", "Azure ML registry"))
    node(0, 1, "predictions table", [("one partition per day", INK_2), ("and model version,", INK_2), ("replaced, never appended", INK_2)])
    node(1, 1, "batch job", three("Batch Transform, AWS Batch", "Cloud Run jobs, Batch", "Azure ML batch endpoint"))
    node(2, 1, "online service", three("ECS Express Mode", "Cloud Run", "Container Apps"))
    node(1, 2, "whoever acts on it", [("an app, a dispatcher,", INK_2), ("a dashboard, another", INK_2), ("service", INK_2)])
    node(2, 2, "logs and monitoring", three("CloudWatch", "Cloud Monitoring", "Azure Monitor"))

    m0, m1, m2 = (Y[r] + BH / 2 for r in range(3))
    s.append(arrow(uid, f"M {X[0]+BW+4},{m0} L {X[1]-5},{m0}", INK, "i"))
    s.append(arrow(uid, f"M {X[1]+BW+4},{m0} L {X[2]-5},{m0}", INK, "i"))
    # registry -> online, registry -> batch, lake -> batch
    s.append(arrow(uid, f"M 740,{Y[0]+BH+4} L 740,{Y[1]-6}", INK, "i"))
    s.append(arrow(uid, f"M 640,{Y[0]+BH+4} C 620,258 540,252 512,{Y[1]-6}", INK, "i"))
    s.append(arrow(uid, f"M 200,{Y[0]+BH+4} C 220,258 340,252 372,{Y[1]-6}", INK, "i"))
    s.append(hand(752, 250, "one pinned", INK_2, 19, weight=500))
    s.append(hand(752, 270, "version", INK_2, 19, weight=500))
    s.append(hand(186, 268, "rows to score", INK_2, 19, "middle", 500))
    # batch -> table -> person <- online ; -> monitoring
    s.append(arrow(uid, f"M {X[1]-4},{m1} L {X[0]+BW+5},{m1}", INK, "i"))
    s.append(arrow(uid, f"M 176,{Y[1]+BH+4} C 176,520 210,{m2} {X[1]-6},{m2}", INK, "i"))
    s.append(hand(72, 474, "looked up", INK_2, 19, weight=500))
    s.append(arrow(uid, f"M 650,{Y[1]+BH+4} C 640,456 540,446 512,{Y[2]-6}", INK, "i"))
    s.append(hand(486, 446, "asked for live", INK_2, 19, "middle", 500))
    s.append(arrow(uid, f"M 740,{Y[1]+BH+4} L 740,{Y[2]-6}", INK, "i"))
    s.append(hand(752, 460, "every request", INK_2, 19, weight=500))
    s.append(arrow(uid, f"M {X[1]+BW+4},{m2} L {X[2]-5},{m2}", INK, "i"))
    # the loop home
    s.append(arrow(uid, f"M 712,{Y[2]+BH+4} C 712,646 700,652 660,652 L 80,652 C 44,652 36,640 36,600 "
                        f"L 36,190 C 36,166 40,{m0} {X[0]-5},{m0}", GREEN, "g", 2.2))
    s.append(hand(370, 682, "what really happened comes back as training data", GREEN, 23, "middle"))
    # the frame's own names
    s.append(hand(34, 728, "around all of it: who may call what, where secrets live, which network", RED, 23))
    for x, c, rows in ((34, AWS, ("IAM roles", "Secrets Manager", "PrivateLink")),
                       (312, GCP, ("service accounts, IAM", "Secret Manager", "Private Service Connect")),
                       (590, AZ, ("managed identities, Entra ID", "Key Vault", "Private Link"))):
        for i, t in enumerate(rows):
            s.append(hand(x, 758 + 25 * i, t, c, 20))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 2 -- measured: what grouping requests buys, and what it costs
# =========================================================================
SIZES = [1, 10, 100, 1_000, 10_000, 100_000]
MS_PER_CALL = [2.9, 3.4, 6.0, 32.5, 295.8, 3165.6]  # filled from results/part11.json


def batch_figure():
    uid, W, H = "ds11b", 880, 560
    L, R, T, B = 130, 640, 92, 460
    x = lambda n: L + (R - L) * math.log10(n) / 5
    y = lambda ms: B - (B - T) * (math.log10(ms) + 2) / 6        # 0.01 ms .. 10,000 ms
    call = list(zip(SIZES, MS_PER_CALL))
    each = [(n, m / n) for n, m in call]
    s = open_svg(uid, W, H, "Time per call and time per trip as the batch grows, measured",
                 "A chart with logarithmic axes, measured on one core with the final model. Along the bottom is "
                 "the number of trips sent in one call, from 1 to 100,000. Both curves start together at about "
                 f"{MS_PER_CALL[0]:.1f} milliseconds for a single trip. The blue curve, how long the caller waits, "
                 f"climbs to about {MS_PER_CALL[-1]/1000:.0f} seconds for 100,000 trips. The green curve, the "
                 f"computing time per trip, falls to about {each[3][1]:.2f} milliseconds at 1,000 trips and then "
                 "stays flat. The widening gap between them is the trade between online and batch.")
    s.append(hand(40, 44, "bigger batches: cheaper per trip, slower per call", INK, 28))
    for v, t in ((0.01, "0.01 ms"), (0.1, "0.1 ms"), (1, "1 ms"), (10, "10 ms"), (100, "0.1 s"), (1000, "1 s"), (10000, "10 s")):
        s.append(stroke_g(uid, f'<path d="M {L},{y(v):.1f} L {R},{y(v):.1f}"/>', "#d5ccb3", 1.0, "pen2"))
        s.append(hand(L - 12, y(v) + 6, t, INK_2, 19, "end", 500))
    s.append(stroke_g(uid, f'<path d="M {L},{B} L {R+22},{B}" marker-end="url(#{uid}-ai)"/><path d="M {L},{B} L {L},{T-12}"/>', INK, 2.0))
    for n, t in zip(SIZES, ("1", "10", "100", "1,000", "10,000", "100,000")):
        s.append(stroke_g(uid, f'<path d="M {x(n):.1f},{B} L {x(n):.1f},{B+9}"/>', INK, 1.6))
        s.append(hand(x(n), B + 31, t, INK, 20, "middle", 500))
    s.append(hand((L + R) / 2, B + 62, "trips in one call (each step is ten times more)", INK_2, 21, "middle", 500))
    for pts, c in ((call, BLUE), (each, GREEN)):
        p = [(x(n), y(m)) for n, m in pts]
        s.append(double_stroke(uid, polyline(p), c, 2.8))
        s.append("".join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="5" fill="{c}"/>' for a, b in p))
    s.append(hand(R + 18, y(call[-1][1]) + 22, "how long the", BLUE, 23))
    s.append(hand(R + 18, y(call[-1][1]) + 46, "caller waits", BLUE, 23))
    s.append(hand(R + 18, y(each[-1][1]) - 18, "computing time", GREEN, 23))
    s.append(hand(R + 18, y(each[-1][1]) + 6, "for each trip", GREEN, 23))
    s.append(hand(x(1) + 16, y(MS_PER_CALL[0]) - 42, f"one trip: {MS_PER_CALL[0]:.1f} ms", INK, 21))
    s.append(hand(x(3200), y(0.17), f"about {each[3][1]:.2f} ms each: past 1,000 it stays flat", GREEN, 21, "middle"))
    s.append("</svg>")
    return "".join(s)


# =========================================================================
#  Figure 3 -- four ways to release, as traffic share over time
# =========================================================================
def release_figure():
    uid, W, H = "ds11c", 880, 850
    s = open_svg(uid, W, H, "Four release strategies drawn as share of live traffic over time",
                 "Four small charts, each with time along the bottom and the share of users' requests from zero "
                 "to one hundred per cent up the side. Grey hatching is traffic answered by the current model and "
                 "green hatching is traffic answered by the new one. Shadow: the current model answers everything "
                 "throughout, while a dashed green line shows the new model scoring a copy whose answers are only "
                 "logged. Canary: the new model's share climbs in steps, for example 5, 25, then 100 per cent, "
                 "with a red check before each step. Blue-green: the new model answers nothing, then everything, "
                 "in one switch, and the old one stays warm for a while so the switch can be reversed. A/B test: "
                 "a fixed half and half split held until a planned sample size, then a decision.")
    PW, PH = 330, 190

    def panel(px, py, name, sub, share, check=()):
        x = lambda t: px + PW * t
        y = lambda v: py + PH * (1 - v)
        steps = [(x(t), y(v)) for t, v in share]
        top = [(px, py), (px + PW, py)]
        s.append(hand(px, py - 44, name, INK, 27))
        s.append(hand(px, py - 18, sub, INK_2, 20, weight=500))
        cid = name.replace("/", "").replace(" ", "").replace("-", "")
        s.append(f'<clipPath id="{uid}-{cid}n"><path d="{polyline(steps)} L {px+PW},{py+PH} L {px},{py+PH} Z"/></clipPath>'
                 f'<clipPath id="{uid}-{cid}o"><path d="{polyline(steps)} L {px+PW},{py} L {px},{py} Z"/></clipPath>')
        s.append(f'<g clip-path="url(#{uid}-{cid}o)">' + hatch(uid, px, py, px + PW, py + PH, 13, GHOST_2, 1.1, 0.5) + "</g>")
        s.append(f'<g clip-path="url(#{uid}-{cid}n)">' + hatch(uid, px, py, px + PW, py + PH, 9, GREEN, 1.3, 0.65) + "</g>")
        s.append(stroke_g(uid, f'<path d="{polyline(top)}"/>', GHOST, 1.4))
        if max(v for _, v in share) > 0:
            s.append(double_stroke(uid, polyline(steps), GREEN, 2.5))
        s.append(stroke_g(uid, f'<path d="M {px},{py-4} L {px},{py+PH} L {px+PW+14},{py+PH}" marker-end="url(#{uid}-ai)"/>', INK, 1.9))
        s.append(hand(px - 8, py + 9, "100%", INK_2, 18, "end", 500))
        s.append(hand(px - 8, py + PH + 4, "0", INK_2, 18, "end", 500))
        s.append(hand(px + PW, py + PH + 24, "time", INK_2, 18, "end", 500))
        for t in check:
            s.append(stroke_g(uid, f'<path d="M {x(t):.1f},{py-2} L {x(t):.1f},{py+PH+8}"/>', RED, 2.2, "pen", 1, "8 7"))
        return x, y

    def tag(tx, ty, t, c, size=21):
        w = 0.40 * size * len(t) + 18
        s.append(f'<rect x="{tx-w/2:.1f}" y="{ty-size+1:.1f}" width="{w:.1f}" height="{size+7}" rx="6" fill="#f5efdf"/>')
        s.append(hand(tx, ty, t, c, size, "middle"))

    A, C, Y0, Y1 = 78, 508, 150, 510
    # shadow
    x, y = panel(A, Y0, "shadow", "the new model answers nobody", [(0, 0), (1, 0)])
    s.append(stroke_g(uid, f'<path d="M {x(0.12):.1f},{y(0.5):.1f} L {x(0.97):.1f},{y(0.5):.1f}"/>', GREEN, 2.6, "pen", 1, "10 8"))
    tag(x(0.5), y(0.80), "current model answers all", INK)
    tag(x(0.53), y(0.24), "new model scores a copy, logged", GREEN, 20)
    # canary
    x, y = panel(C, Y0, "canary", "a few real users first", [(0, 0), (.18, 0), (.18, .05), (.5, .05), (.5, .25), (.78, .25), (.78, 1), (1, 1)], (.5, .78))
    tag(x(0.33), y(0.60), "current", INK)
    tag(x(0.34), y(0.13), "5%", GREEN, 20)
    tag(x(0.64), y(0.33), "25%", GREEN, 20)
    tag(x(0.89), y(0.50), "new", GREEN)
    s.append(hand(x(0), Y0 + PH + 26, "red = check, or go back", RED, 20))
    # blue-green
    x, y = panel(A, Y1, "blue-green", "two full copies, one switch", [(0, 0), (.5, 0), (.5, 1), (1, 1)], (.5,))
    tag(x(0.25), y(0.5), "blue: current", INK)
    tag(x(0.75), y(0.5), "green: new", GREEN)
    s.append(hand(A, Y1 + PH + 26, "blue stays warm: undo = switch back", RED, 20))
    # A/B
    x, y = panel(C, Y1, "A/B test", "a split held until the planned sample", [(0, .5), (.8, .5), (.8, 1), (1, 1)], (.8,))
    tag(x(0.4), y(0.74), "current", INK)
    tag(x(0.4), y(0.22), "new", GREEN)
    s.append(hand(C, Y1 + PH + 26, "red = decide once, not daily", RED, 20))

    s.append(hand(W / 2, 776, "shadow and canary ask: is it safe?   A/B asks: is it better for people?", INK, 25, "middle"))
    s.append(hand(W / 2, 808, "blue-green asks nothing. It makes going back quick. (The percentages are examples.)", INK_2, 21, "middle", 500))
    s.append("</svg>")
    return "".join(s)


HEADER = """{%- comment -%}
  Hand-drawn sketch for Part 11 of the data science pipeline series. GENERATED by
  tools/gen_sketch_ds11.py: change the generator and re-run it.
{%- endcomment -%}
"""

if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    for name, fn in (("diagram-ds11-architecture", architecture_figure),
                     ("diagram-ds11-batch-size", batch_figure),
                     ("diagram-ds11-release", release_figure)):
        with open(f"{out}/{name}.html", "w", encoding="utf-8") as f:
            f.write(HEADER + fn() + "\n")
    print("wrote includes to", out)
