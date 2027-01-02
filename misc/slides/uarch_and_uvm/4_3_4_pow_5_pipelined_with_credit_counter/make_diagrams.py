#!/usr/bin/env python3

# Draws the slide diagrams of the lab
# labs/4_microarchitecture/4_3_pipelines_2/4_3_4_pow_5_pipelined_with_credit_counter:
#
#   uvm_testbench.svg      a UVM testbench that could verify the design
#   microarchitecture.svg  the design itself
#   current_testbench.svg  the lab's tb.sv
#
#   microarchitecture_variant_1_fifo_6.svg    the design with 6 FIFO entries
#   microarchitecture_variant_2_no_r4.svg     without r4
#   microarchitecture_variant_3_squaring.svg  with x⁵ = (x²)² · x
#
# and exports each one to PNG with Inkscape, at twice the size of the SVG.
# The shared drawing code is in ../slide_lib.py.
# Run it from any directory: python3 make_diagrams.py

import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from slide_lib import *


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

# The lab's design and three variants of it. regs are the x positions of the
# pipeline registers and muls of the multipliers: multiplier i follows
# register i. Without a register after the last multiplier, the multiplier
# writes x⁵ into the FIFO. square is the multiplier that squares its input,
# no_reg the place of the removed r4. The rates and latencies are from
# simulations of the four designs with the lab's tb.sv and a back-to-back test.

VARIANTS = [
    dict(name="microarchitecture",
         title="Microarchitecture", title_2="of pow_5 pipelined with credit counter",
         subtitle="Data falls through 5 stages without stalls; credits keep the 5-entry"
                  " output FIFO from overflowing",
         regs=[440, 660, 880, 1100, 1320], muls=[550, 770, 990, 1210],
         powers=["x²", "x³", "x⁴", "x⁵"], square=None, no_reg=None,
         depth=5, fifo_changed=False,
         stages="5 stages: the valid bit falls through, nothing stalls",
         rate="5 transfers per 6 cycles", latency=6, changed=False),

    dict(name="microarchitecture_variant_1_fifo_6",
         title="Variant 1", title_2="6 FIFO entries, 6 credits",
         subtitle="A credit comes back 6 cycles after accept, so 6 credits and 6 entries"
                  " keep up every cycle",
         regs=[440, 660, 880, 1100, 1320], muls=[550, 770, 990, 1210],
         powers=["x²", "x³", "x⁴", "x⁵"], square=None, no_reg=None,
         depth=6, fifo_changed=True,
         stages="5 stages: the valid bit falls through, nothing stalls",
         rate="1 transfer per cycle", latency=6, changed=True),

    dict(name="microarchitecture_variant_2_no_r4",
         title="Variant 2", title_2="no r4: x⁵ goes to the FIFO",
         subtitle="The FIFO entry replaces r4: a credit comes back after 5 cycles,"
                  " so 5 credits are enough",
         regs=[440, 660, 880, 1100], muls=[550, 770, 990, 1210],
         powers=["x²", "x³", "x⁴", "x⁵"], square=None, no_reg=1320,
         depth=5, fifo_changed=False,
         stages="4 stages, then the FIFO entry: nothing stalls",
         rate="1 transfer per cycle", latency=5, changed=True),

    dict(name="microarchitecture_variant_3_squaring",
         title="Variant 3", title_2="x⁵ = (x²)² · x in 3 stages",
         subtitle="Squaring saves a multiplier: a credit comes back after 4 cycles,"
                  " so 4 credits and 4 entries are enough",
         regs=[440, 740, 1040], muls=[590, 890, 1190],
         powers=["x²", "x⁴", "x⁵"], square=1, no_reg=None,
         depth=4, fifo_changed=True,
         stages="3 stages, then the FIFO entry: nothing stalls",
         rate="1 transfer per cycle", latency=4, changed=True)]


def microarchitecture(v):
    s = new_slide(v["title"], v["title_2"])
    s.text(80, 140, v["subtitle"], size=26, fill=MUTED)

    x_lane, p_lane, v_lane = 330, 460, 580
    regs, muls, powers, depth = v["regs"], v["muls"], v["powers"], v["depth"]
    last = len(muls) - 1
    fifo_x = 1440
    ctrl = 3.5

    badge(s, v["rate"], v["latency"])

    # Argument lane: x goes through the registers up to the last multiplier

    s.text(70, x_lane - 14, "up_data", size=22, weight="bold")
    s.path([(60, x_lane), (regs[0] - 20, x_lane)], INK, 6)

    for i in range(last):
        s.path([(regs[i] + 20, x_lane), (regs[i + 1] - 20, x_lane)], INK, 6, end=False)

    s.path([(regs[last] + 20, x_lane), (muls[last], x_lane), (muls[last], p_lane - 30)],
           INK, 6)

    # Multipliers: x from above, the previous power from the left.
    # The first one multiplies x by x, the squaring one x² by x².

    s.dot(regs[0] + 50, x_lane)
    s.path([(regs[0] + 50, x_lane), (regs[0] + 50, p_lane), (muls[0] - 30, p_lane)], INK, 6)

    for i, m in enumerate(muls):
        if i < last and i != v["square"]:
            s.dot(m, x_lane)
            s.path([(m, x_lane), (m, p_lane - 30)], INK, 6)

        if i > 0:
            s.path([(regs[i] + 20, p_lane), (m - 30, p_lane)], INK, 6)

        if i == v["square"]:
            s.dot(regs[i] + 50, p_lane)
            s.path([(regs[i] + 50, p_lane), (regs[i] + 50, 530), (m, 530), (m, p_lane + 30)],
                   INK, 6)

        if i + 1 < len(regs):
            s.path([(m + 30, p_lane), (regs[i + 1] - 20, p_lane)], INK, 6)
        else:
            s.path([(m + 30, p_lane), (fifo_x, p_lane)], INK, 6)

        s.text(m + 60, p_lane - 16, powers[i], size=26, weight="bold", anchor="middle")

    for i, m in enumerate(muls):
        stroke = ROSE if i == v["square"] else INK
        s.add('<circle cx="%g" cy="%g" r="30" fill="%s" stroke="%s" stroke-width="5"/>'
              % (m, p_lane, WHITE, stroke))
        s.text(m, p_lane + 13, "×", size=40, weight="bold", fill=stroke, anchor="middle")

    if len(regs) > len(muls):
        s.path([(regs[-1] + 20, p_lane), (fifo_x, p_lane)], INK, 6)

    # Valid lane, from the accept gate to the FIFO push

    s.text(70, 553, "up_vld", size=22, weight="bold", fill=CONTROL)
    s.path([(60, 565), (250, 565)], CONTROL, ctrl)
    and_gate(s, 250, v_lane)
    s.path([(310, v_lane), (regs[0] - 20, v_lane)], CONTROL, ctrl)
    s.text(375, v_lane - 12, "accept", size=20, fill=CONTROL, anchor="middle")

    for i in range(len(regs) - 1):
        s.path([(regs[i] + 20, v_lane), (regs[i + 1] - 20, v_lane)], CONTROL, ctrl, end=False)

    s.text((regs[0] + regs[1]) / 2, v_lane - 12, "valid", size=20, fill=CONTROL,
           anchor="middle")
    s.path([(regs[-1] + 20, v_lane), (fifo_x, v_lane)], CONTROL, ctrl)
    s.text(1390, v_lane - 12, "push", size=20, fill=CONTROL, anchor="middle")

    # Pipeline registers, drawn over the lanes

    for i, r in enumerate(regs):
        s.rect(r - 20, 290, 40, 330, DUT, rx=6)
        s.text(r, 275, "r%d" % i, size=24, weight="bold", anchor="middle")

    if v["no_reg"]:
        s.rect(v["no_reg"] - 20, 290, 40, 330, "none", ROSE, sw=3, rx=6, dash="10 8")
        s.text(v["no_reg"], 275, "no r4", size=24, weight="bold", fill=ROSE, anchor="middle")

    left, right = regs[0] - 20, regs[-1] + 20
    s.path([(left, 650), (right, 650)], MUTED, 2, end=False)
    s.path([(left, 638), (left, 650)], MUTED, 2, end=False)
    s.path([(right, 638), (right, 650)], MUTED, 2, end=False)
    s.text((left + right) / 2, 678, v["stages"], size=22, fill=MUTED, anchor="middle")

    # Output FIFO. A FIFO with more entries than the lab's shows the new ones in rose.

    s.text(1530, 275, "Output FIFO, %d entries" % depth, size=24, weight="bold",
           fill=ROSE if v["fifo_changed"] else TEAL, anchor="middle")
    s.rect(fifo_x, 290, 180, 330, TEAL_FILL, TEAL, sw=4, rx=14)
    step = 296.0 / depth

    for i in range(depth):
        new = v["fifo_changed"] and i >= 5
        s.rect(1462, 312 + i * step, 136, step - 10, ROSE_FILL if new else WHITE,
               ROSE if new else TEAL, sw=2.5, rx=6)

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
    s.text(890, 790, [("%d" % depth, 22, "bold" if v["fifo_changed"] else "normal",
                       ROSE if v["fifo_changed"] else INK),
                      (" at reset · −1 on accept · +1 on pop", 22, "normal", INK)],
           anchor="middle")
    s.text(890, 828, "up_rdy = credits ≠ 0 or pop", size=22, anchor="middle")
    s.text(890, 905, "credits + in flight + in FIFO = %d" % depth, size=24, weight="bold",
           fill=AMBER, anchor="middle")

    s.path([(600, 820), (60, 820)], CONTROL, ctrl)
    s.text(70, 808, "up_rdy", size=22, weight="bold", fill=CONTROL)
    s.dot(200, 820, CONTROL, 6)
    s.path([(200, 820), (200, 595), (250, 595)], CONTROL, ctrl)

    # Legend

    s.path([(80, 1045), (150, 1045)], INK, 6, end=False)
    s.text(165, 1052, "data", size=20, fill=MUTED)
    s.path([(260, 1045), (330, 1045)], CONTROL, ctrl, end=False)
    s.text(345, 1052, "valid and handshake", size=20, fill=MUTED)

    if v["changed"]:
        s.rect(580, 1035, 70, 20, ROSE_FILL, ROSE, sw=3, rx=4)
        s.text(665, 1052, "changed from the lab's design", size=20, fill=MUTED)

    s.save(v["name"])


#-----------------------------------------------------------------------------

CURRENT_TESTBENCH = dict(
    subtitle="One module: directed and random handshakes, a queue model of x⁵, a log and counters",
    stimulus=[
        "Reset · 3 cycles",
        "Back-to-back · 20 cycles",
        "Fill: down_rdy = 0 · 10 cycles",
        "Drain: down_rdy = 1, then up_vld = 0",
        "Random up_vld and down_rdy · 50 cycles",
        "Drain and $finish"],
    data="random 0…9 after each accepted transfer",
    dut=["pow_5 pipelined", "with credit counter"],
    to_dut="up_vld, up_data",
    from_dut="up_rdy",
    down_ready="down_rdy",
    down="down_vld, down_data",
    tap="up transfers",
    checker=[
        "Start after the first reset",
        "Push up_data on each up transfer",
        "Pop on each down transfer",
        "Expect down_data = x⁵",
        "ERROR on mismatch or unexpected data",
        "final: the queue must be empty"],
    model="a queue of the accepted inputs",
    boxes=[
        ("Clock and timeout", "period 10 time units", "$finish after 10,000 cycles"),
        ("Log", "a line per cycle:", "rst, vld, rdy, data"),
        ("Waveform", "$dumpvars under Icarus,", "marks of each comparison"),
        ("Performance counters", "cycles, up and down transfers,", "printed at the end")])


#-----------------------------------------------------------------------------

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    uvm_testbench()
    current_testbench(CURRENT_TESTBENCH)

    for v in VARIANTS:
        microarchitecture(v)

    export_png(["uvm_testbench", "current_testbench"] + [v["name"] for v in VARIANTS])


main()
