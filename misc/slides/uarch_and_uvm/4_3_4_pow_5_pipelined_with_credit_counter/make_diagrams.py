#!/usr/bin/env python3

# Draws the slide diagrams of the lab
# labs/4_microarchitecture/4_3_pipelines_2/4_3_4_pow_5_pipelined_with_credit_counter:
#
#   uvm_testbench.svg      a UVM testbench that could verify the design
#   microarchitecture.svg  the design itself
#   current_testbench.svg  the lab's tb.sv
#
# and exports each one to PNG with Inkscape, at twice the size of the SVG.
# Run it from any directory: python3 make_diagrams.py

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


def block(s, x, y, w, h, title, sub, stroke, fill=WHITE, title_size=28, sub_size=20):
    # A box with a bold title and a smaller line under it, both centered

    s.rect(x, y, w, h, fill, stroke, sw=4, rx=14)
    cx = x + w / 2
    s.text(cx, y + h / 2 - 4, title, size=title_size, weight="bold", fill=INK, anchor="middle")

    if sub:
        s.text(cx, y + h / 2 + 30, sub, size=sub_size, fill=MUTED, anchor="middle")


#-----------------------------------------------------------------------------

def uvm_testbench():
    s = new_slide("UVM testbench", "for pow_5 pipelined with credit counter")

    # The test contains the environment, the environment contains the rest

    s.rect(60, 140, 1800, 660, INDIGO_FILL, INDIGO, sw=4, rx=24)
    s.text(90, 185, [("Test", 30, "bold", INDIGO),
                     ("   starts sequences, configures the environment", 24, "normal", MUTED)])

    s.rect(90, 210, 1740, 560, WHITE, SLATE, sw=4, rx=22)
    s.text(120, 252, "Environment", size=28, weight="bold", fill=SLATE)

    # Agents

    for x, name in ((120, "Upstream agent"), (1280, "Downstream agent")):
        s.rect(x, 280, 520, 460, BLUE_FILL, BLUE, sw=4, rx=20)
        s.text(x + 25, 322, name, size=28, weight="bold", fill=BLUE)

    block(s, 145, 350, 230, 110, "Sequencer", "random x and gaps", BLUE)
    block(s, 145, 590, 230, 110, "Driver", "drives vld, data", BLUE)
    block(s, 395, 590, 220, 110, "Monitor", "collects transfers", BLUE)

    block(s, 1545, 350, 230, 110, "Sequencer", "random back-pressure", BLUE)
    block(s, 1545, 590, 230, 110, "Driver", "drives rdy", BLUE)
    block(s, 1305, 590, 220, 110, "Monitor", "collects transfers", BLUE)

    s.path([(260, 460), (260, 590)], INK, 6)
    s.path([(1660, 460), (1660, 590)], INK, 6)

    # Scoreboard and coverage

    s.rect(680, 280, 560, 250, AMBER_FILL, AMBER, sw=4, rx=20)
    s.text(705, 322, "Scoreboard", size=28, weight="bold", fill=AMBER)

    s.rect(705, 350, 220, 150, WHITE, AMBER, sw=4, rx=14)
    s.text(815, 400, "Model", size=28, weight="bold", anchor="middle")
    s.text(815, 470, "x⁵", size=52, weight="bold", fill=AMBER, anchor="middle")

    s.rect(995, 350, 220, 150, WHITE, AMBER, sw=4, rx=14)
    s.text(1105, 415, "Compare", size=28, weight="bold", anchor="middle")
    s.text(1105, 450, "in order", size=22, fill=MUTED, anchor="middle")

    s.path([(925, 425), (995, 425)], AMBER, 6)

    s.rect(680, 570, 560, 170, GREEN_FILL, GREEN, sw=4, rx=20)
    s.text(960, 645, "Coverage", size=30, weight="bold", fill=GREEN, anchor="middle")
    s.text(960, 688, "back-to-back · back-pressure · up_rdy low",
           size=22, fill=MUTED, anchor="middle")

    # Transactions from the monitors

    dash = "14 10"
    s.path([(615, 625), (660, 625), (660, 425), (705, 425)], VIOLET, 5, dash=dash)
    s.path([(615, 665), (680, 665)], VIOLET, 5, dash=dash)
    s.path([(1305, 625), (1260, 625), (1260, 425), (1215, 425)], VIOLET, 5, dash=dash)
    s.path([(1305, 665), (1240, 665)], VIOLET, 5, dash=dash)

    # Interfaces and the DUT

    for x, name in ((145, "Upstream interface"), (1305, "Downstream interface")):
        s.rect(x, 830, 470, 90, TEAL_FILL, TEAL, sw=4, rx=16)
        s.text(x + 235, 866, name, size=26, weight="bold", fill=TEAL, anchor="middle")
        s.text(x + 235, 900, "vld · rdy · data", size=22, fill=MUTED, anchor="middle")

    s.rect(680, 815, 560, 185, DUT, rx=20)
    s.text(960, 898, "DUT", size=52, weight="bold", fill=WHITE, anchor="middle")
    s.text(960, 945, "pow_5 pipelined with credit counter", size=24, fill=DUT_TEXT,
           anchor="middle")

    # Pin-level signals

    s.path([(260, 700), (260, 830)], INK, 6)
    s.path([(505, 830), (505, 700)], INK, 6)
    s.path([(615, 875), (680, 875)], INK, 6)
    s.path([(1240, 875), (1305, 875)], INK, 6)
    s.path([(1660, 700), (1660, 830)], INK, 6)
    s.path([(1415, 830), (1415, 700)], INK, 6)

    # Legend

    s.path([(80, 1045), (150, 1045)], INK, 6, end=False)
    s.text(165, 1052, "pin-level signals", size=20, fill=MUTED)
    s.path([(360, 1045), (430, 1045)], VIOLET, 5, end=False, dash=dash)
    s.text(445, 1052, "transactions", size=20, fill=MUTED)

    s.save("uvm_testbench")


#-----------------------------------------------------------------------------

def and_gate(s, x, y, facing_right=True):
    # An AND gate 60 high, centered on y. x is its flat side.

    if facing_right:
        d = "M%g,%g H%g A30,30 0 0 1 %g,%g H%g Z" % (x, y - 30, x + 30, x + 30, y + 30, x)
    else:
        d = "M%g,%g H%g A30,30 0 0 0 %g,%g H%g Z" % (x, y - 30, x - 30, x - 30, y + 30, x)

    s.add('<path d="%s" fill="%s" stroke="%s" stroke-width="4"/>' % (d, WHITE, CONTROL))


def microarchitecture():
    s = new_slide("Microarchitecture", "of pow_5 pipelined with credit counter")
    s.text(80, 140, "Data falls through 5 stages without stalls; credits keep the 5-entry"
           " output FIFO from overflowing", size=26, fill=MUTED)

    x_lane, p_lane, v_lane = 330, 460, 580
    regs = [440, 660, 880, 1100, 1320]
    muls = [550, 770, 990, 1210]
    powers = ["x²", "x³", "x⁴", "x⁵"]
    ctrl = 3.5

    # Argument lane: x goes through r0 to r3

    s.text(70, x_lane - 14, "up_data", size=22, weight="bold")
    s.path([(60, x_lane), (regs[0] - 20, x_lane)], INK, 6)

    for i in range(3):
        s.path([(regs[i] + 20, x_lane), (regs[i + 1] - 20, x_lane)], INK, 6, end=False)

    s.path([(regs[3] + 20, x_lane), (muls[3], x_lane), (muls[3], p_lane - 30)], INK, 6)

    # Multipliers: x from above, the previous power from the left

    s.dot(490, x_lane)
    s.path([(490, x_lane), (490, p_lane), (muls[0] - 30, p_lane)], INK, 6)

    for i, m in enumerate(muls):
        if i < 3:
            s.dot(m, x_lane)
            s.path([(m, x_lane), (m, p_lane - 30)], INK, 6)

        if i > 0:
            s.path([(regs[i] + 20, p_lane), (m - 30, p_lane)], INK, 6)

        s.path([(m + 30, p_lane), (regs[i + 1] - 20, p_lane)], INK, 6)
        s.text((m + 30 + regs[i + 1] - 20) / 2, p_lane - 16, powers[i],
               size=26, weight="bold", anchor="middle")

    for m in muls:
        s.add('<circle cx="%g" cy="%g" r="30" fill="%s" stroke="%s" stroke-width="5"/>'
              % (m, p_lane, WHITE, INK))
        s.text(m, p_lane + 13, "×", size=40, weight="bold", anchor="middle")

    s.path([(regs[4] + 20, p_lane), (1440, p_lane)], INK, 6)

    # Valid lane, from the accept gate to the FIFO push

    s.text(70, 553, "up_vld", size=22, weight="bold", fill=CONTROL)
    s.path([(60, 565), (250, 565)], CONTROL, ctrl)
    and_gate(s, 250, v_lane)
    s.path([(310, v_lane), (regs[0] - 20, v_lane)], CONTROL, ctrl)
    s.text(375, v_lane - 12, "accept", size=20, fill=CONTROL, anchor="middle")

    for i in range(4):
        s.path([(regs[i] + 20, v_lane), (regs[i + 1] - 20, v_lane)], CONTROL, ctrl, end=False)

    s.text((regs[0] + regs[1]) / 2, v_lane - 12, "valid", size=20, fill=CONTROL,
           anchor="middle")
    s.path([(regs[4] + 20, v_lane), (1440, v_lane)], CONTROL, ctrl)
    s.text(1390, v_lane - 12, "push", size=20, fill=CONTROL, anchor="middle")

    # Pipeline registers, drawn over the lanes

    for i, r in enumerate(regs):
        s.rect(r - 20, 290, 40, 330, DUT, rx=6)
        s.text(r, 275, "r%d" % i, size=24, weight="bold", anchor="middle")

    s.path([(regs[0] - 20, 650), (regs[4] + 20, 650)], MUTED, 2, end=False)
    s.path([(regs[0] - 20, 638), (regs[0] - 20, 650)], MUTED, 2, end=False)
    s.path([(regs[4] + 20, 638), (regs[4] + 20, 650)], MUTED, 2, end=False)
    s.text((regs[0] + regs[4]) / 2, 678, "5 stages: the valid bit falls through, nothing stalls",
           size=22, fill=MUTED, anchor="middle")

    # Output FIFO

    s.text(1530, 275, "Output FIFO, 5 entries", size=24, weight="bold", fill=TEAL,
           anchor="middle")
    s.rect(1440, 290, 180, 330, TEAL_FILL, TEAL, sw=4, rx=14)

    for i in range(5):
        s.rect(1462, 318 + i * 56, 136, 44, WHITE, TEAL, sw=2.5, rx=6)

    s.path([(1620, p_lane), (1860, p_lane)], INK, 6)
    s.text(1860, p_lane - 20, "down_data", size=22, weight="bold", anchor="end")

    s.path([(1620, v_lane), (1860, v_lane)], CONTROL, ctrl)
    s.text(1630, v_lane - 12, "not empty", size=18, fill=TEAL)
    s.text(1860, v_lane - 12, "down_vld", size=22, weight="bold", fill=CONTROL, anchor="end")

    # Pop gate: down_vld and down_rdy

    s.dot(1790, v_lane, CONTROL, 6)
    s.path([(1790, v_lane), (1790, 685), (1720, 685)], CONTROL, ctrl)
    s.path([(1860, 715), (1720, 715)], CONTROL, ctrl)
    s.text(1860, 745, "down_rdy", size=22, weight="bold", fill=CONTROL, anchor="end")
    and_gate(s, 1720, 700, facing_right=False)

    s.path([(1660, 700), (1560, 700), (1560, 620)], CONTROL, ctrl)
    s.dot(1560, 700, CONTROL, 6)
    s.text(1610, 690, "pop", size=20, fill=CONTROL, anchor="middle")
    s.path([(1560, 700), (1560, 790), (1180, 790)], CONTROL, ctrl)
    s.text(1200, 780, "+1", size=22, weight="bold", fill=AMBER)

    # Credit counter

    s.dot(350, v_lane, CONTROL, 6)
    s.path([(350, v_lane), (350, 740), (600, 740)], CONTROL, ctrl)
    s.text(580, 730, "−1", size=22, weight="bold", fill=AMBER, anchor="end")

    s.rect(600, 700, 580, 160, AMBER_FILL, AMBER, sw=4, rx=18)
    s.text(890, 748, "Credit counter", size=30, weight="bold", fill=AMBER, anchor="middle")
    s.text(890, 790, "5 at reset · −1 on accept · +1 on pop", size=22, anchor="middle")
    s.text(890, 828, "up_rdy = credits ≠ 0 or pop", size=22, anchor="middle")
    s.text(890, 905, "credits + in flight + in FIFO = 5", size=24, weight="bold", fill=AMBER,
           anchor="middle")

    s.path([(600, 820), (60, 820)], CONTROL, ctrl)
    s.text(70, 808, "up_rdy", size=22, weight="bold", fill=CONTROL)
    s.dot(200, 820, CONTROL, 6)
    s.path([(200, 820), (200, 595), (250, 595)], CONTROL, ctrl)

    # Legend

    s.path([(80, 1045), (150, 1045)], INK, 6, end=False)
    s.text(165, 1052, "data", size=20, fill=MUTED)
    s.path([(260, 1045), (330, 1045)], CONTROL, ctrl, end=False)
    s.text(345, 1052, "valid and handshake", size=20, fill=MUTED)

    s.save("microarchitecture")


#-----------------------------------------------------------------------------

def chips(s, x, y, w, color, lines):
    # Numbered steps, one per line

    for i, line in enumerate(lines):
        top = y + i * 54
        s.rect(x, top, w, 44, WHITE, color, sw=2.5, rx=10)
        s.text(x + 18, top + 30, [("%d" % (i + 1), 22, "bold", color),
                                  ("   " + line, 22, "normal", INK)])


def current_testbench():
    s = new_slide("Current testbench", "tb.sv of the lab")
    s.text(80, 140, "One module: directed and random handshakes, a queue model of x⁵,"
           " a log and counters", size=26, fill=MUTED)

    s.rect(60, 170, 1800, 820, SLATE_FILL, SLATE, sw=4, rx=24)
    s.text(90, 212, "module tb", size=28, weight="bold", fill=SLATE)

    # Stimulus

    s.rect(100, 240, 540, 450, BLUE_FILL, BLUE, sw=4, rx=20)
    s.text(125, 285, [("Stimulus", 30, "bold", BLUE),
                      ("   initial and always blocks", 22, "normal", MUTED)])
    chips(s, 125, 310, 490, BLUE, [
        "Reset · 3 cycles",
        "Back-to-back · 20 cycles",
        "Fill: down_rdy = 0 · 10 cycles",
        "Drain: down_rdy = 1, then up_vld = 0",
        "Random up_vld and down_rdy · 50 cycles",
        "Drain and $finish"])
    s.text(125, 665, [("Data", 22, "bold", BLUE),
                      ("   random 0…9 after each accepted transfer", 22, "normal", INK)])

    # DUT

    s.rect(830, 340, 260, 220, DUT, rx=18)
    s.text(960, 430, "DUT", size=48, weight="bold", fill=WHITE, anchor="middle")
    s.text(960, 475, "pow_5 pipelined", size=22, fill=DUT_TEXT, anchor="middle")
    s.text(960, 505, "with credit counter", size=22, fill=DUT_TEXT, anchor="middle")

    # Signals

    s.path([(640, 410), (830, 410)], INK, 6)
    s.text(750, 395, "up_vld, up_data", size=18, anchor="middle")
    s.path([(830, 470), (640, 470)], INK, 6)
    s.text(735, 497, "up_rdy", size=18, anchor="middle")

    s.path([(640, 610), (1190, 610), (1190, 530), (1090, 530)], INK, 6)
    s.text(960, 598, "down_rdy", size=18, anchor="middle")

    s.path([(1090, 410), (1280, 410)], INK, 6)
    s.text(1185, 395, "down_vld, down_data", size=18, anchor="middle")

    s.dot(658, 410)
    s.path([(658, 410), (658, 300), (1280, 300)], INK, 6)
    s.text(960, 288, "up transfers", size=18, anchor="middle")

    # Checker

    s.rect(1280, 240, 540, 450, AMBER_FILL, AMBER, sw=4, rx=20)
    s.text(1305, 285, [("Checker", 30, "bold", AMBER),
                       ("   always and final blocks", 22, "normal", MUTED)])
    chips(s, 1305, 310, 490, AMBER, [
        "Start after the first reset",
        "Push up_data on each up transfer",
        "Pop on each down transfer",
        "Expect down_data = x⁵",
        "ERROR on mismatch or unexpected data",
        "final: the queue must be empty"])
    s.text(1305, 665, [("Model", 22, "bold", AMBER),
                       ("   a queue of the accepted inputs", 22, "normal", INK)])

    # Infrastructure and observation

    boxes = [
        ("Clock and timeout", "period 10 time units", "$finish after 10,000 cycles", SLATE),
        ("Log", "a line per cycle:", "rst, vld, rdy, data", SLATE),
        ("Waveform", "$dumpvars under Icarus,", "marks of each comparison", SLATE),
        ("Performance counters", "cycles, up and down transfers,", "printed at the end", GREEN)]

    for i, (title, line_1, line_2, color) in enumerate(boxes):
        x = 100 + i * 440
        s.rect(x, 730, 400, 220, GREEN_FILL if color == GREEN else WHITE, color, sw=4, rx=18)
        s.text(x + 200, 800, title, size=28, weight="bold", fill=color, anchor="middle")
        s.text(x + 200, 850, line_1, size=22, fill=MUTED, anchor="middle")
        s.text(x + 200, 884, line_2, size=22, fill=MUTED, anchor="middle")

    s.save("current_testbench")


#-----------------------------------------------------------------------------

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    names = ["uvm_testbench", "microarchitecture", "current_testbench"]

    uvm_testbench()
    microarchitecture()
    current_testbench()

    # Inkscape exports without a window when DISPLAY is unset

    env = dict(os.environ)
    env.pop("DISPLAY", None)
    env.pop("WAYLAND_DISPLAY", None)

    for name in names:
        subprocess.run(["inkscape", "--export-type=png", "--export-filename=" + name + ".png",
                        "--export-width=%d" % PNG_WIDTH, name + ".svg"],
                       check=True, env=env, stderr=subprocess.DEVNULL)

        print(name + ".svg", name + ".png")


main()
