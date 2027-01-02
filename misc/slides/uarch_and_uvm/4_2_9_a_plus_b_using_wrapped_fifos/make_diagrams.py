#!/usr/bin/env python3

# Draws the slide diagrams of the lab
# labs/4_microarchitecture/4_2_fifo/4_2_9_a_plus_b_using_wrapped_fifos:
#
#   microarchitecture.svg  the design
#   current_testbench.svg  the lab's tb.sv
#   uvm_testbench.svg      a UVM testbench that could verify the design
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

def fifo(s, x, y_c, title):
    # A FIFO 260 wide, 130 high, centered on y_c, with its 4 entries.
    # Its pins are valid at y_c - 38, data at y_c, ready at y_c + 38.

    s.text(x + 130, y_c - 78, title, size=24, weight="bold", fill=TEAL, anchor="middle")
    s.rect(x, y_c - 65, 260, 130, TEAL_FILL, TEAL, sw=4, rx=14)

    for i in range(4):
        s.rect(x + 18 + i * 58.5, y_c - 49, 48.5, 98, WHITE, TEAL, sw=2.5, rx=6)


def handshake(s, x_from, x_to, y_c, ready_label=None, valid_label=None):
    # valid and data from x_from to x_to, ready back, with the wrapper's
    # "not full" at the ready input and "not empty" at the valid output

    ctrl = 3.5
    s.path([(x_from, y_c - 38), (x_to, y_c - 38)], CONTROL, ctrl)
    s.path([(x_from, y_c), (x_to, y_c)], INK, 6)
    s.path([(x_to, y_c + 38), (x_from, y_c + 38)], CONTROL, ctrl)

    if valid_label:
        s.text(x_from + 10, y_c - 50, valid_label, size=18, fill=TEAL)

    if ready_label:
        s.text(x_to - 8, y_c + 60, ready_label, size=18, fill=TEAL, anchor="end")


def microarchitecture():
    s = new_slide("Microarchitecture", "of a_plus_b_using_wrapped_fifos")
    s.text(80, 140, "a and b wait in their own FIFOs; a sum moves on only when both are there"
           " and the sum FIFO has room", size=26, fill=MUTED)
    badge(s, "1 sum per cycle", 2)

    # Inputs a and b

    for y_c, name in ((300, "a"), (760, "b")):
        handshake(s, 195, 470, y_c, ready_label="not full")
        s.text(180, y_c - 31, name + "_valid", size=20, weight="bold", fill=CONTROL,
               anchor="end")
        s.text(180, y_c + 7, name + "_data", size=20, weight="bold", anchor="end")
        s.text(180, y_c + 45, name + "_ready", size=20, weight="bold", fill=CONTROL,
               anchor="end")

        fifo(s, 470, y_c, "FIFO " + name)
        handshake(s, 730, 860, y_c, valid_label="not empty")

    # Join

    s.rect(860, 215, 380, 630, AMBER_FILL, AMBER, sw=4, rx=20)
    s.text(1050, 440, "Join", size=32, weight="bold", fill=AMBER, anchor="middle")
    s.text(1050, 470, "combinational", size=20, fill=MUTED, anchor="middle")
    s.text(1050, 555, "a + b", size=60, weight="bold", anchor="middle")

    rules = ["sum valid = a valid and b valid",
             "a ready = b valid and sum ready",
             "b ready = a valid and sum ready"]

    for i, rule in enumerate(rules):
        s.text(1050, 630 + i * 35, rule, size=20, anchor="middle")

    # Sum

    handshake(s, 1240, 1370, 530, ready_label="not full")
    fifo(s, 1370, 530, "FIFO sum")
    handshake(s, 1630, 1735, 530, valid_label="not empty")

    s.text(1750, 499, "sum_valid", size=20, weight="bold", fill=CONTROL)
    s.text(1750, 537, "sum_data", size=20, weight="bold")
    s.text(1750, 575, "sum_ready", size=20, weight="bold", fill=CONTROL)

    # The wrapper of each FIFO

    s.rect(470, 893, 1160, 96, SLATE_FILL, SLATE, sw=2.5, rx=14)
    s.text(1050, 932, [("Each FIFO", 22, "bold", INK),
                       (" is flip_flop_fifo wrapped in valid/ready:"
                        " ready = not full, valid = not empty", 22, "normal", INK)],
           anchor="middle")
    s.text(1050, 966, "push and pop on valid and ready · 4 entries in tb.sv and lab_top.sv,"
           " 10 by default", size=20, fill=MUTED, anchor="middle")

    # Legend

    s.path([(80, 1045), (150, 1045)], INK, 6, end=False)
    s.text(165, 1052, "data", size=20, fill=MUTED)
    s.path([(260, 1045), (330, 1045)], CONTROL, 3.5, end=False)
    s.text(345, 1052, "valid and ready", size=20, fill=MUTED)

    s.save("microarchitecture")


#-----------------------------------------------------------------------------

CURRENT_TESTBENCH = dict(
    subtitle="One module: directed and random handshakes on a, b and sum, two queues as the"
             " model, a log and counters",
    stimulus=[
        "Reset · 3 cycles",
        "Back-to-back · 20 cycles",
        "Only a: b_valid = 0 · 20 cycles",
        "Only b: a_valid = 0 · 20 cycles",
        "Back-pressure: sum_ready = 0 · 20 cycles",
        "Random until 100 sums",
        "Drain · 2 × depth + 3 cycles"],
    data="random after each accepted transfer",
    dut=["a + b using", "wrapped FIFOs"],
    to_dut="a, b: valid, data",
    from_dut="a_ready, b_ready",
    down_ready="sum_ready",
    down="sum_valid, sum_data",
    tap="a and b transfers",
    checker=[
        "Start after the first reset",
        "Push a_data and b_data into two queues",
        "Pop both on each sum transfer",
        "Expect sum_data = a + b",
        "ERROR on mismatch or unexpected sum",
        "final: both queues must be empty",
        "final: a, b and sum counts must match"],
    model="a queue for a and a queue for b",
    boxes=[
        ("Clock and timeout", "period 10 time units", "$finish after 10,000 cycles"),
        ("Log", "a line per cycle: rst and", "valid, ready, data of a, b, sum"),
        ("Waveform", "$dumpvars under Icarus,", "all the signals"),
        ("Performance counters", "cycles and transfers,", "the sums printed at the end")])


#-----------------------------------------------------------------------------

def agent(s, x, title, sub, upstream):
    # An agent 440 wide with a sequencer, a driver and a monitor in a row.
    # An upstream agent has the monitor on the right, the downstream one on
    # the left, next to the DUT. Returns the x of the driver and the monitor.

    s.rect(x, 500, 440, 240, BLUE_FILL, BLUE, sw=4, rx=20)

    if upstream:
        s.text(x + 20, 538, [(title, 26, "bold", BLUE), ("   " + sub, 20, "normal", MUTED)])
        seq, drv, mon = x + 15, x + 165, x + 305
    else:
        s.text(x + 420, 538, [(title, 26, "bold", BLUE), ("   " + sub, 20, "normal", MUTED)],
               anchor="end")
        mon, drv, seq = x + 15, x + 165, x + 305

    for bx, name in ((seq, "Sequencer"), (drv, "Driver"), (mon, "Monitor")):
        s.rect(bx, 560, 120, 110, WHITE, BLUE, sw=4, rx=14)
        s.text(bx + 60, 622, name, size=20, weight="bold", anchor="middle")

    if upstream:
        s.path([(seq + 120, 615), (drv, 615)], INK, 6)
    else:
        s.path([(seq, 615), (drv + 120, 615)], INK, 6)

    return drv + 60, mon + 60


def interface(s, x, w, title):
    s.rect(x, 820, w, 80, TEAL_FILL, TEAL, sw=4, rx=16)
    s.text(x + w / 2, 852, title, size=22, weight="bold", fill=TEAL, anchor="middle")
    s.text(x + w / 2, 882, "valid · ready · data", size=18, fill=MUTED, anchor="middle")


def uvm_testbench():
    s = new_slide("UVM testbench", "for a_plus_b_using_wrapped_fifos")

    # The test contains the environment, the environment contains the rest

    s.rect(60, 140, 1800, 650, INDIGO_FILL, INDIGO, sw=4, rx=24)
    s.text(90, 185, [("Test", 30, "bold", INDIGO),
                     ("   starts sequences, configures the environment", 24, "normal", MUTED)])

    s.rect(90, 205, 1740, 555, WHITE, SLATE, sw=4, rx=22)
    s.text(120, 247, "Environment", size=28, weight="bold", fill=SLATE)

    # Scoreboard and coverage

    s.rect(120, 265, 940, 160, AMBER_FILL, AMBER, sw=4, rx=20)
    s.text(145, 355, "Scoreboard", size=28, weight="bold", fill=AMBER)

    s.rect(420, 290, 240, 110, WHITE, AMBER, sw=4, rx=14)
    s.text(540, 333, "Model", size=26, weight="bold", anchor="middle")
    s.text(540, 380, "a + b", size=34, weight="bold", fill=AMBER, anchor="middle")

    s.rect(780, 290, 240, 110, WHITE, AMBER, sw=4, rx=14)
    s.text(900, 340, "Compare", size=26, weight="bold", anchor="middle")
    s.text(900, 372, "in order", size=20, fill=MUTED, anchor="middle")

    s.path([(660, 345), (780, 345)], AMBER, 6)

    s.rect(1100, 265, 700, 160, GREEN_FILL, GREEN, sw=4, rx=20)
    s.text(1450, 337, "Coverage", size=30, weight="bold", fill=GREEN, anchor="middle")
    s.text(1450, 377, "a only · b only · both · back-pressure", size=22, fill=MUTED,
           anchor="middle")

    # Agents

    drv_a, mon_a = agent(s, 120, "Agent a", "random a, gaps", True)
    drv_b, mon_b = agent(s, 600, "Agent b", "random b, gaps", True)
    drv_s, mon_s = agent(s, 1360, "Sum agent", "back-pressure", False)

    # Transactions from the monitors to the scoreboard and the coverage

    dash = "14 10"

    for x, name in ((mon_a, "a"), (mon_b, "b"), (mon_s, "sum")):
        s.path([(x, 560), (x, 462)], VIOLET, 5, end=False, dash=dash)
        s.text(x + 10, 490, name, size=20, weight="bold", fill=VIOLET)

    s.path([(mon_a, 462), (mon_s, 462)], VIOLET, 5, end=False, dash=dash)
    s.path([(720, 462), (720, 425)], VIOLET, 5, dash=None)
    s.path([(1300, 462), (1300, 425)], VIOLET, 5, dash=None)

    # Interfaces and the DUT

    interface(s, drv_a - 60, 260, "Interface a")
    interface(s, drv_b - 60, 260, "Interface b")
    interface(s, mon_s - 60, 270, "Interface sum")

    s.rect(1080, 810, 240, 190, DUT, rx=20)
    s.text(1200, 885, "DUT", size=44, weight="bold", fill=WHITE, anchor="middle")
    s.text(1200, 925, "a + b with", size=20, fill=DUT_TEXT, anchor="middle")
    s.text(1200, 952, "wrapped FIFOs", size=20, fill=DUT_TEXT, anchor="middle")

    # Pin-level signals

    for drv, mon in ((drv_a, mon_a), (drv_b, mon_b), (drv_s, mon_s)):
        s.path([(drv, 670), (drv, 820)], INK, 6)
        s.path([(mon, 820), (mon, 670)], INK, 6)

    s.path([(drv_b + 200, 860), (1080, 860)], INK, 6)
    s.path([(drv_a + 100, 900), (drv_a + 100, 965), (1080, 965)], INK, 6)
    s.path([(1320, 860), (mon_s - 60, 860)], INK, 6)

    # Legend

    s.path([(80, 1045), (150, 1045)], INK, 6, end=False)
    s.text(165, 1052, "pin-level signals", size=20, fill=MUTED)
    s.path([(360, 1045), (430, 1045)], VIOLET, 5, end=False, dash=dash)
    s.text(445, 1052, "transactions", size=20, fill=MUTED)

    s.save("uvm_testbench")


#-----------------------------------------------------------------------------

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    microarchitecture()
    current_testbench(CURRENT_TESTBENCH)
    uvm_testbench()

    export_png(["microarchitecture", "current_testbench", "uvm_testbench"])


main()
