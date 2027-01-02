# Shared drawing code of the slide diagrams in misc/slides/uarch_and_uvm.
# Each lab directory has a make_diagrams.py that imports this file, draws
# 1920 x 1080 SVG files and exports them to PNG with Inkscape.

import os
import subprocess

W, H = 1920, 1080
PNG_WIDTH = 2 * W

FONT = "Arial, Helvetica, 'Liberation Sans', sans-serif"

INK = "#14213d"
MUTED = "#5c677d"
WHITE = "#ffffff"

BLUE, BLUE_FILL = "#1d4ed8", "#dbeafe"
AMBER, AMBER_FILL = "#b45309", "#fef3c7"
GREEN, GREEN_FILL = "#15803d", "#dcfce7"
TEAL, TEAL_FILL = "#0f766e", "#ccfbf1"
INDIGO, INDIGO_FILL = "#4338ca", "#eef2ff"
SLATE, SLATE_FILL = "#475569", "#f8fafc"
VIOLET = "#7c3aed"
ROSE, ROSE_FILL = "#be185d", "#fce7f3"
CONTROL = "#2563eb"
DUT, DUT_TEXT = "#1f2937", "#cbd5e1"

CREDIT = ("Image created by Claude Opus 5.5 xHigh"
          " from the prompt and code by Yuri Panchul")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self):
        self.items = []
        self.markers = set()

    def add(self, s):
        self.items.append(s)

    def rect(self, x, y, w, h, fill, stroke=None, sw=4, rx=16, dash=None):
        a = 'x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s"' % (x, y, w, h, rx, fill)

        if stroke:
            a += ' stroke="%s" stroke-width="%g"' % (stroke, sw)

        if dash:
            a += ' stroke-dasharray="%s"' % dash

        self.add("<rect %s/>" % a)

    def text(self, x, y, spans, size=24, weight="normal", fill=INK, anchor="start"):
        # spans is a string or a list of (text, size, weight, fill).
        # Leading spaces of a span become a gap before it.

        if isinstance(spans, str):
            spans = [(spans, size, weight, fill)]

        body = ""

        for t, sz, wt, fl in spans:
            gap = len(t) - len(t.lstrip(" "))
            dx = ' dx="%g"' % (gap * 0.28 * sz) if gap else ""
            body += ('<tspan%s font-size="%g" font-weight="%s" fill="%s">%s</tspan>'
                     % (dx, sz, wt, fl, esc(t.lstrip(" "))))

        self.add('<text x="%g" y="%g" font-family="%s" text-anchor="%s">%s</text>'
                 % (x, y, FONT, anchor, body))

    def path(self, points, color=INK, sw=6, end=True, start=False, dash=None):
        d = "M" + " L".join("%g,%g" % p for p in points)
        a = 'd="%s" fill="none" stroke="%s" stroke-width="%g"' % (d, color, sw)
        a += ' stroke-linejoin="round"'

        if dash:
            a += ' stroke-dasharray="%s"' % dash

        marker = "arrow_" + color.lstrip("#")

        if end or start:
            self.markers.add(color)

        if end:
            a += ' marker-end="url(#%s)"' % marker

        if start:
            a += ' marker-start="url(#%s)"' % marker

        self.add("<path %s/>" % a)

    def dot(self, x, y, color=INK, r=8):
        self.add('<circle cx="%g" cy="%g" r="%g" fill="%s"/>' % (x, y, r, color))

    def save(self, name):
        defs = "".join(
            '<marker id="arrow_%s" viewBox="0 0 10 10" refX="9" refY="5"'
            ' markerWidth="3.6" markerHeight="3.6" orient="auto-start-reverse">'
            '<path d="M0,0 L10,5 L0,10 z" fill="%s"/></marker>' % (c.lstrip("#"), c)
            for c in sorted(self.markers))

        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d"'
               ' viewBox="0 0 %d %d">\n<defs>%s</defs>\n%s\n</svg>\n'
               % (W, H, W, H, defs, "\n".join(self.items)))

        with open(name + ".svg", "w") as f:
            f.write(svg)


def new_slide(title, subtitle):
    s = Svg()
    s.rect(0, 0, W, H, WHITE, rx=0)
    s.text(80, 95, [(title, 52, "bold", INK), ("   " + subtitle, 32, "normal", MUTED)])
    s.text(W - 60, H - 28, CREDIT, size=16, fill=MUTED, anchor="end")
    return s


def badge(s, rate, latency):
    # The back-to-back rate and latency in the top right corner:
    # green for one transfer per cycle, amber for less

    if rate.startswith("1 "):
        color, fill = GREEN, GREEN_FILL
    else:
        color, fill = AMBER, AMBER_FILL

    s.rect(1480, 36, 380, 84, fill, color, sw=3, rx=14)
    s.text(1670, 72, rate, size=26, weight="bold", fill=color, anchor="middle")
    s.text(1670, 104, "back-to-back · latency %d cycles" % latency, size=20, fill=MUTED,
           anchor="middle")


def block(s, x, y, w, h, title, sub, stroke, fill=WHITE, title_size=28, sub_size=20):
    # A box with a bold title and a smaller line under it, both centered

    s.rect(x, y, w, h, fill, stroke, sw=4, rx=14)
    cx = x + w / 2
    s.text(cx, y + h / 2 - 4, title, size=title_size, weight="bold", fill=INK, anchor="middle")

    if sub:
        s.text(cx, y + h / 2 + 30, sub, size=sub_size, fill=MUTED, anchor="middle")


def and_gate(s, x, y, facing_right=True):
    # An AND gate 60 high, centered on y. x is its flat side.

    if facing_right:
        d = "M%g,%g H%g A30,30 0 0 1 %g,%g H%g Z" % (x, y - 30, x + 30, x + 30, y + 30, x)
    else:
        d = "M%g,%g H%g A30,30 0 0 0 %g,%g H%g Z" % (x, y - 30, x - 30, x - 30, y + 30, x)

    s.add('<path d="%s" fill="%s" stroke="%s" stroke-width="4"/>' % (d, WHITE, CONTROL))


def chips(s, x, y, w, color, lines):
    # Numbered steps, one per line

    for i, line in enumerate(lines):
        top = y + i * 54
        s.rect(x, top, w, 44, WHITE, color, sw=2.5, rx=10)
        s.text(x + 18, top + 30, [("%d" % (i + 1), 22, "bold", color),
                                  ("   " + line, 22, "normal", INK)])


#-----------------------------------------------------------------------------

def current_testbench(c):
    # A lab's tb.sv: stimulus on the left, the DUT in the middle, the checker
    # on the right and four boxes of infrastructure under them. c holds the
    # texts, see the make_diagrams.py of a lab.

    s = new_slide("Current testbench", "tb.sv of the lab")
    s.text(80, 140, c["subtitle"], size=26, fill=MUTED)

    # The boxes grow with the number of steps, 450 high for 6

    n = max(len(c["stimulus"]), len(c["checker"]))
    box_h = 126 + n * 54
    row_2 = 240 + box_h + 40
    row_2_h = 950 - row_2

    s.rect(60, 170, 1800, 820, SLATE_FILL, SLATE, sw=4, rx=24)
    s.text(90, 212, "module tb", size=28, weight="bold", fill=SLATE)

    # Stimulus

    s.rect(100, 240, 540, box_h, BLUE_FILL, BLUE, sw=4, rx=20)
    s.text(125, 285, [("Stimulus", 30, "bold", BLUE),
                      ("   initial and always blocks", 22, "normal", MUTED)])
    chips(s, 125, 310, 490, BLUE, c["stimulus"])
    s.text(125, 240 + box_h - 25, [("Data", 22, "bold", BLUE),
                                   ("   " + c["data"], 22, "normal", INK)])

    # DUT

    s.rect(830, 340, 260, 220, DUT, rx=18)
    s.text(960, 430, "DUT", size=48, weight="bold", fill=WHITE, anchor="middle")
    s.text(960, 475, c["dut"][0], size=22, fill=DUT_TEXT, anchor="middle")
    s.text(960, 505, c["dut"][1], size=22, fill=DUT_TEXT, anchor="middle")

    # Signals

    s.path([(640, 410), (830, 410)], INK, 6)
    s.text(750, 395, c["to_dut"], size=18, anchor="middle")
    s.path([(830, 470), (640, 470)], INK, 6)
    s.text(735, 497, c["from_dut"], size=18, anchor="middle")

    s.path([(640, 610), (1190, 610), (1190, 530), (1090, 530)], INK, 6)
    s.text(960, 598, c["down_ready"], size=18, anchor="middle")

    s.path([(1090, 410), (1280, 410)], INK, 6)
    s.text(1185, 395, c["down"], size=18, anchor="middle")

    s.dot(658, 410)
    s.path([(658, 410), (658, 300), (1280, 300)], INK, 6)
    s.text(960, 288, c["tap"], size=18, anchor="middle")

    # Checker

    s.rect(1280, 240, 540, box_h, AMBER_FILL, AMBER, sw=4, rx=20)
    s.text(1305, 285, [("Checker", 30, "bold", AMBER),
                       ("   always and final blocks", 22, "normal", MUTED)])
    chips(s, 1305, 310, 490, AMBER, c["checker"])
    s.text(1305, 240 + box_h - 25, [("Model", 22, "bold", AMBER),
                                    ("   " + c["model"], 22, "normal", INK)])

    # Infrastructure and observation, the last box in green

    for i, (title, line_1, line_2) in enumerate(c["boxes"]):
        x = 100 + i * 440
        color = GREEN if i == 3 else SLATE
        s.rect(x, row_2, 400, row_2_h, GREEN_FILL if color == GREEN else WHITE, color, sw=4,
               rx=18)
        s.text(x + 200, row_2 + round(row_2_h * 70 / 220.0), title, size=28, weight="bold",
               fill=color, anchor="middle")
        s.text(x + 200, row_2 + round(row_2_h * 120 / 220.0), line_1, size=22, fill=MUTED,
               anchor="middle")
        s.text(x + 200, row_2 + round(row_2_h * 120 / 220.0) + 34, line_2, size=22,
               fill=MUTED, anchor="middle")

    s.save("current_testbench")


#-----------------------------------------------------------------------------

def export_png(names):
    # Inkscape exports without a window when DISPLAY is unset

    env = dict(os.environ)
    env.pop("DISPLAY", None)
    env.pop("WAYLAND_DISPLAY", None)

    for name in names:
        subprocess.run(["inkscape", "--export-type=png", "--export-filename=" + name + ".png",
                        "--export-width=%d" % PNG_WIDTH, name + ".svg"],
                       check=True, env=env, stderr=subprocess.DEVNULL)

        print(name + ".svg", name + ".png")
