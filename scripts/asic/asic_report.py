"""The summary report of a LibreLane run for the front-end RTL designer.

After each run, also one that stops with an error, 07_synthesize_for_asic.bash
runs this script with OpenROAD, which has the Python module openroad:

    openroad -exit -no_splash -no_init -python asic_report.py \\
        <run dir> <report dir> <exit status of LibreLane> <waivers> <lint only>

The report directory is the lab's run directory. The script writes there

    asic_summary_report_for_front_end_rtl_designer.txt
    asic_summary_report_for_front_end_rtl_designer.html

and copies from the run, when the run has them, the Verilog header of the chip
asic_top.vh, the final netlist asic_top.nl.v, the table of the cells
odb-cellfrequencytables.log and the picture of the layout asic_top.png.

The report has only what a designer needs to act on: the first error to fix,
the numbers of the warnings, the area, the timing, the critical path and the
logic depth, the files, and at the end the warnings themselves. The RTL names
of the registers come from the nets on the Q outputs of the flip-flops in the
netlists, since synthesis names the cells _1037_ and so on. The logic depth
comes from OpenROAD's report_logic_depth_histogram on the final layout, which
LibreLane does not run.
"""

import fnmatch
import glob
import html
import json
import math
import os
import re
import shutil
import sys
import tempfile
import urllib.parse

REPORT = "asic_summary_report_for_front_end_rtl_designer"

# The banner of a section of the warnings at the end of the text report
RULE = "-" * 78

# The words that start the lines of a netlist other than the instances
KEYWORDS = {"module", "endmodule", "input", "output", "inout", "wire", "reg", "assign", "supply0", "supply1"}

# A slack this large means that the design has no such timing paths
NO_PATHS = 1e29

# The steps that compare a metric with zero after the layout. LibreLane
# defers their errors: the flow goes on to the end, then fails.
DEFERRED_CHECKS = [
    ("Checker.PowerGridViolations", "design__power_grid_violation__count", "power grid violations"),
    ("Checker.TrDRC", "route__drc_errors", "routing DRC errors"),
    ("Checker.XOR", "design__xor_difference__count", "differences between the Magic and KLayout layouts"),
    ("Checker.MagicDRC", "magic__drc_error__count", "Magic DRC errors"),
    ("Checker.KLayoutDRC", "klayout__drc_error__count", "KLayout DRC errors"),
    ("Checker.IllegalOverlap", "magic__illegal_overlap__count", "illegal overlaps"),
    ("Checker.LVS", "design__lvs_error__count", "LVS errors"),
]

# The step directories that have the details of these checks
DEFERRED_DETAILS = {
    "Checker.PowerGridViolations": "openroad-irdropreport",
    "Checker.TrDRC": "openroad-detailedrouting",
    "Checker.XOR": "klayout-xor",
    "Checker.MagicDRC": "magic-drc",
    "Checker.KLayoutDRC": "klayout-drc",
    "Checker.IllegalOverlap": "magic-spiceextraction",
    "Checker.LVS": "netgen-lvs",
}

FILE_TEXT = {
    REPORT + ".txt": "this report",
    REPORT + ".html": "this report with the histograms and the picture of the layout",
    ".vh": "the chip as an empty module with its ports, to instantiate it",
    ".nl.v": "the netlist of the final layout, without the power pins",
    "odb-cellfrequencytables.log": "the numbers of the cells by type, by function and by library",
    ".png": "the picture of the layout",
}


# -----------------------------------------------------------------------------
#   Reading the run
# -----------------------------------------------------------------------------

def read(path):
    """The text of the file, or nothing"""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except (OSError, TypeError):
        return ""


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError, TypeError):
        return {}


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class Run:
    def __init__(self, run_dir, status, waivers, lint_only):
        self.dir = run_dir
        self.status = status
        self.lint_only = lint_only

        # The run is <design dir>/runs/<tag>; the sources are in <design dir>/src
        self.design_dir = os.path.dirname(os.path.dirname(run_dir))
        self.config = read_json(os.path.join(run_dir, "resolved.json"))
        self.design = self.config.get("DESIGN_NAME") or "asic_top"
        self.flow_log = read(os.path.join(run_dir, "flow.log"))
        self.error_log = read(os.path.join(run_dir, "error.log"))

        # The steps that ran, in order, with their ids, such as Yosys.Synthesis
        self.steps = []

        for step, path in re.findall(r"Running '([^']+)' at '([^']+)'", self.flow_log):
            self.steps.append((step, os.path.join(run_dir, os.path.basename(path))))

        self.final = read_json(os.path.join(run_dir, "final", "metrics.json"))

        # LibreLane saves the final views and metrics only after the last step,
        # so a failed run with them failed in a deferred check
        self.deferred = status != 0 and bool(self.final)

        self.waivers = []

        for line in read(waivers).splitlines():
            line = line.strip()

            if line and not line.startswith("#"):
                self.waivers.append(line)

    def step_dir(self, name):
        """The directory of the first step with this name, such as
        yosys-synthesis. The numbers change between LibreLane versions."""
        for path in sorted(glob.glob(os.path.join(self.dir, "[0-9]*-" + name))):
            if os.path.isdir(path) and re.match(r"\d+-" + re.escape(name) + "$", os.path.basename(path)):
                return path
        return None

    def step_log(self, step_dir):
        """The main log of a step, named after the step"""
        if not step_dir:
            return None
        name = re.sub(r"^\d+-", "", os.path.basename(step_dir))
        logs = sorted(glob.glob(os.path.join(step_dir, "*.log")))
        for log in logs:
            if os.path.basename(log) == name + ".log":
                return log
        return logs[0] if logs else step_dir

    def metrics_of(self, name):
        """The metrics after the step with this name"""
        step = self.step_dir(name)
        return read_json(os.path.join(step, "state_out.json")).get("metrics", {}) if step else {}

    def latest_metrics(self):
        """The metrics of the last step that has them"""
        if self.final:
            return self.final
        for path in sorted(glob.glob(os.path.join(self.dir, "[0-9]*-*", "state_out.json")), reverse=True):
            metrics = read_json(path).get("metrics")
            if metrics:
                return metrics
        return {}

    def short(self, text):
        """The messages name the copies of the sources in <design dir>/src;
        the file names are enough"""
        text = text.replace(self.design_dir + "/src/", "")
        return text.replace(self.design_dir + "/", "")

    def synthesis_dir(self):
        """Yosys.Synthesis, or when synthesis did not start, Yosys.JsonHeader,
        the first step that reads the sources with slang"""
        return self.step_dir("yosys-synthesis") or self.step_dir("yosys-jsonheader")


# -----------------------------------------------------------------------------
#   The messages of the lint, of Yosys and of the synthesis checks
# -----------------------------------------------------------------------------

def lint_messages(run):
    """The Verilator errors and the warnings about the design's sources, not
    about LibreLane's models of the standard cells, as lists of lines.
    A message starts with % and goes on until the next one, or until the
    statistics at the end, which start with "- "."""
    step = run.step_dir("verilator-lint")
    text = read(os.path.join(step, "verilator-lint.log")) if step else ""
    src = run.design_dir + "/src/"
    messages, keep = [], False

    for line in text.splitlines():
        if line.startswith("%"):
            keep = (line.startswith("%Error") and "Exiting due to" not in line) or src in line
            if keep:
                messages.append([])
        elif line.startswith("- "):
            keep = False

        # The notes that follow a message are aligned under the long path
        # of the source, the last line of the first message of a kind
        # suggests to turn the warning off, and that of an error points
        # to the manual

        if keep and "verilator lint_off" not in line and "... See the manual" not in line:
            line = run.short(line.rstrip())
            messages[-1].append(re.sub(r"^\s{24,}(?=:)", " " * 23, line))

    errors = [m for m in messages if m[0].startswith("%Error")]
    warnings = [m for m in messages if m[0].startswith("%Warning")]
    return errors, warnings


def synthesis_messages(run):
    """The errors and the warnings of slang and Yosys. Yosys warnings start
    with "Warning:", its errors have "ERROR:"; slang gives "<file>:<line>:
    <column>: error: ..." and "warning: ...", then Yosys stops with
    "ERROR: Compilation failed", which is not an error of its own."""
    step = run.synthesis_dir()
    errors, warnings = [], []

    # The problems of the synthesis checks are also warnings in the log;
    # the report has them among the errors or the waived problems

    waived, kept = check_problems(run)
    checks = set(waived + kept)

    for log in sorted(glob.glob(os.path.join(step, "yosys-*.log"))) if step else []:
        for line in read(log).splitlines():
            if ": error: " in line or ("ERROR:" in line and "Compilation failed" not in line):
                errors.append(run.short(line.strip()))
            elif line.startswith("Warning:") and line[len("Warning:"):].strip() in checks:
                continue
            elif line.startswith("Warning:") or ": warning: " in line:
                warnings.append(run.short(line.strip()))

        # The log of Yosys.Synthesis repeats the slang messages of the header step
        break

    return errors, warnings


def check_problems(run):
    """The problems of the synthesis checks that stop the flow, wires without
    a driver, logic loops and conflicting drivers: the lines that start with
    "Warning:" in the two check reports, split into the waived ones and the
    others. A waiver is a part of the message, matched as a fixed string."""
    step = run.step_dir("yosys-synthesis")
    waived, kept = [], []

    for name in ("pre_synth_chk.rpt", "chk.rpt"):
        for line in read(os.path.join(step, "reports", name) if step else None).splitlines():
            if line.startswith("Warning:"):
                text = line[len("Warning:"):].strip()
                (waived if any(w in line for w in run.waivers) else kept).append(text)

    return waived, kept


def latches(run, names):
    """The latches of the design. The slang front end makes the latch cells
    itself, so LibreLane's latch.rpt, the report of the Yosys pass that
    converts processes, stays empty. The latches are the latch cells of the
    netlist of synthesis, such as sky130_fd_sc_hd__dlxtp_1, with the names
    of their registers in the RTL."""
    step = run.step_dir("yosys-synthesis")
    netlist = os.path.join(step, run.design + ".nl.v") if step else None
    found = []

    for cell_type, cell in re.findall(r"^\s*(\S+__dl[xr]\w*)\s+\\?(\S+)\s*\(", read(netlist), re.M):
        found.append(f"{names.show(cell)}, {cell_type}")

    # The front end of Yosys itself reports the latches as "Latch inferred
    # for signal `\\lab_top.\\y' from process `\\lab_top.$proc$lab_top.sv:20$5'"

    for line in read(os.path.join(step, "reports", "latch.rpt") if step else None).splitlines():
        signal = re.search(r"Latch inferred for signal `([^']*)'", line)
        place = re.search(r"\$proc\$([^$']+:\d+)", line)

        if signal:
            found.append(signal.group(1).replace("\\", "") + (", from " + run.short(place.group(1)) if place else ""))

    return found


def unmapped_cells(run):
    """The cells that Yosys could not map to standard cells, from stat.rpt"""
    step = run.step_dir("yosys-synthesis")
    text = read(os.path.join(step, "reports", "stat.rpt") if step else None)
    types = list(dict.fromkeys(re.findall(r"Area for cell type (\S+) is unknown", text)))
    counts = dict((t, n) for n, t in re.findall(r"^\s+(\d+)\s+-\s+(\$\S+)\s*$", text, re.M))
    return [(counts.get(t, "?"), t) for t in types]


def synthesis_area(run):
    """The area and the number of the cells after synthesis, from stat.rpt"""
    step = run.step_dir("yosys-synthesis")
    text = read(os.path.join(step, "reports", "stat.rpt") if step else None)
    area = re.findall(r"Chip area for module '\\?" + re.escape(run.design) + r"': ([\d.]+)", text)
    cells = re.findall(r"^\s*(\d+)\s+[\d.Ee+-]+\s+cells\s*$", text, re.M)
    return (number(area[-1]) if area else None, int(cells[-1]) if cells else None)


# -----------------------------------------------------------------------------
#   The names of the registers in the RTL
# -----------------------------------------------------------------------------

class Names:
    """The RTL names of the registers. A flip-flop's Q output keeps the name
    of its register in the netlist of synthesis. The netlist of synthesis
    comes first: when a flip-flop drives an output of the chip, the layout
    tools put a buffer there and rename the net on Q to net6 or the like.
    The cells keep their names, and a cell the final netlist adds has its
    name there."""

    def __init__(self, run):
        self.names = {}
        step = run.step_dir("yosys-synthesis")
        netlists = [os.path.join(step, run.design + ".nl.v")] if step else []
        netlists += glob.glob(os.path.join(run.dir, "final", "nl", "*.nl.v"))

        for netlist in netlists:
            cell = None

            # An instance goes from "<type> <name> (" to ");", with one pin
            # per line, such as ".Q(\\i_lab_top.cnt[3] ));". The netlist of
            # synthesis puts the first pin on the next line, the final one
            # on the same line.
            for line in read(netlist).splitlines():
                words = line.split()

                if len(words) >= 2 and not words[0].startswith(".") and words[0] not in KEYWORDS:
                    cell = words[1].lstrip("\\")

                q = re.search(r"\.Q\(\s*\\?(.*?)\s*\)", line)

                if cell and q and cell not in self.names:
                    self.names[cell] = q.group(1)

                if ");" in line:
                    cell = None

    def show(self, cell):
        """The register's name and its cell, or the port's name"""
        name = self.names.get(cell)
        return f"{name} (cell {cell})" if name else (f"cell {cell}" if cell.startswith("_") else cell)


# -----------------------------------------------------------------------------
#   The timing
# -----------------------------------------------------------------------------

def corners(metrics, key):
    """The values of a metric for each corner, such as timing__setup__ws"""
    prefix = key + "__corner:"
    return dict((k[len(prefix):], v) for k, v in metrics.items()
                if k.startswith(prefix) and isinstance(v, (int, float)))


def worst(metrics, key):
    """The worst, the smallest value of a metric of all the corners, and its corner"""
    values = corners(metrics, key)
    if not values:
        return None, None
    corner = min(values, key=lambda c: values[c])
    return values[corner], corner


def slack_text(value):
    if value is None:
        return "unknown"
    if value >= NO_PATHS or math.isinf(value):
        return "no timing paths"
    return f"{value:.3f} ns"


def target_text(run):
    """The target clock period, as "target 20 ns (50 MHz)". asic_top.sdc
    gives every clock the period CLOCK_PERIOD, which asic_config.tcl computes
    from clk_mhz and a lab can set in its asic_config_amendment.tcl."""
    period = number(run.config.get("CLOCK_PERIOD"))

    if not period or period <= 0:
        return ""

    return f"target {round(period, 3):g} ns ({round(1000 / period, 3):g} MHz), "


def clock_periods(step):
    """The shortest clock period of each clock that its paths from flip-flop
    to flip-flop allow, from OpenSTA's report_clock_min_period at the end
    of clock.rpt of each corner, such as "clk period_min = 6.56 fmax = 152.44".
    The largest of the corners limits the clock. A period of 0 means that the
    clock has no such paths."""
    clocks = {}

    for path in sorted(glob.glob(os.path.join(step, "*", "clock.rpt"))) if step else []:
        corner = os.path.basename(os.path.dirname(path))

        for clock, period, fmax in re.findall(r"^(\S+) period_min = (\S+) fmax = (\S+)", read(path), re.M):
            if clock not in clocks or number(period) > number(clocks[clock][0]):
                clocks[clock] = (period, fmax, corner)

    return clocks


def critical_path(report):
    """The first path from flip-flop to flip-flop of max.rpt, sorted by slack:
    its start and end cells, clock and slack"""
    start = end = clock = None
    start_seq = end_seq = False

    for line in read(report).splitlines():
        if line.startswith("Startpoint: "):
            start = line.split()[1]
            start_seq = bool(re.search(r"flip-flop|latch", line))
        elif line.startswith("Endpoint: "):
            end = line.split()[1]
            end_seq = bool(re.search(r"flip-flop|latch", line))
            clock = line.split()[-1].rstrip(")")
        elif re.search(r" slack \((MET|VIOLATED)\)", line) and start_seq and end_seq:
            return start, end, clock, number(line.split()[0])

    return None


def violation_corners(run, kind):
    """The wildcards of the corners where LibreLane stops on these violations,
    such as SETUP_VIOLATION_CORNERS, or else TIMING_VIOLATION_CORNERS"""
    value = run.config.get(kind.upper() + "_VIOLATION_CORNERS")
    if value is None:
        value = run.config.get("TIMING_VIOLATION_CORNERS") or []
    return value


def matches(corner, wildcards):
    return any(fnmatch.fnmatch(corner, w) for w in wildcards if w)


# -----------------------------------------------------------------------------
#   The logic depth, with OpenROAD
# -----------------------------------------------------------------------------

# For each timing endpoint, the instances on its worst path, with those of the
# clock tree in front of the first flip-flop, as report_logic_depth_histogram
# counts them, and the instances that are neither buffers nor inverters

DEPTH_TCL = r'''
proc bgm_kind {inst} {
    global bgm_kinds
    set ref [get_property $inst ref_name]
    if {![info exists bgm_kinds($ref)]} {
        set cell [lindex [get_lib_cells -quiet */$ref] 0]
        if {$cell eq ""} {
            set bgm_kinds($ref) other
        } elseif {[get_property $cell is_buffer] || [get_property $cell is_inverter]} {
            set bgm_kinds($ref) buffer
        } else {
            set bgm_kinds($ref) logic
        }
    }
    return $bgm_kinds($ref)
}

proc bgm_driver {pin} {
    foreach net [get_nets -quiet -of_objects $pin] {
        foreach p [get_pins -quiet -of_objects $net] {
            if {[get_property $p direction] eq "output"} {
                return $p
            }
        }
    }
    return {}
}

proc bgm_clock_levels {inst} {
    set levels 0
    foreach pin [get_pins -quiet -of_objects $inst -filter "is_register_clock==1"] {
        while {1} {
            set driver [bgm_driver $pin]
            if {$driver eq "" || [bgm_kind [$driver instance]] ne "buffer"} {
                break
            }
            incr levels
            set pin [lindex [get_pins -of_objects [$driver instance] -filter "direction==input"] 0]
        }
        break
    }
    return $levels
}

set bgm_out {}
foreach path_end [find_timing_paths -path_delay max -group_path_count 100000000 \
                      -endpoint_path_count 1 -unique_paths_to_endpoint] {
    set names {}
    set all 0
    set logic 0
    set first {}
    foreach point [get_property $path_end points] {
        set inst [[get_property $point pin] instance]
        set name [get_full_name $inst]
        if {$name eq "" || [lsearch -exact $names $name] >= 0} {
            continue
        }
        if {$first eq ""} {
            set first $inst
        }
        lappend names $name
        incr all
        if {[bgm_kind $inst] eq "logic"} {
            incr logic
        }
    }
    if {$first ne ""} {
        incr all [bgm_clock_levels $first]
    }
    lappend bgm_out "$all $logic [get_full_name [get_property $path_end startpoint]] [get_full_name [get_property $path_end endpoint]]"
}
join $bgm_out "\n"
'''


def logic_depth(run):
    """The deepest path, with and without the buffers and inverters, one such
    path, and the histograms of report_logic_depth_histogram, with the
    libraries of the run's default corner"""
    odb = glob.glob(os.path.join(run.dir, "final", "odb", "*.odb"))
    sdc = glob.glob(os.path.join(run.dir, "final", "sdc", "*.sdc"))

    if not odb or not sdc or run.lint_only:
        return None

    from openroad import Design, Tech

    corner = run.config.get("DEFAULT_CORNER", "")
    tech = Tech()

    for pattern, libs in run.config.get("LIB", {}).items():
        if fnmatch.fnmatch(corner, pattern):
            for lib in libs:
                tech.readLiberty(lib)

    design = Design(tech)
    design.readDb(odb[0])
    design.evalTclString("read_sdc " + sdc[0])

    def histogram(options, bins):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "histogram.rpt")
            design.evalTclString(f"tee -quiet -file {path} "
                                 f"{{report_logic_depth_histogram -num_bins {bins} {options}}}")
            return read(path)

    def rows(text):
        """The bins as "[ 0,  1)", their stars and their counts. When all the
        paths have the same depth, OpenROAD gives ten bins such as "[4, 4)",
        all of them but the first empty, which become one bin "[4, 4]"."""
        found = [(b, stars, int(n)) for b, stars, n in
                 re.findall(r"^(\[[^\]\)]*[\)\]]):\s*(\**)\s*\((\d+)\)\s*$", text, re.M)]
        if len(found) > 1 and len(set(b[:-1] for b, _, _ in found)) == 1:
            b, stars, n = found[0]
            return [(b[:-1] + "]", stars, sum(n for _, _, n in found))]
        return found

    def deepest(options):
        """The deepest level, from a histogram with one level per bin"""
        levels = [int(re.match(r"\[\s*(\d+)", b).group(1)) for b, _, n in rows(histogram(options, 1000)) if n]
        return max(levels) if levels else None

    nobuf = "-exclude_buffers -exclude_inverters"
    result = {"corner": corner, "all": deepest(""), "logic": deepest(nobuf)}

    if result["all"] is None:
        return result

    result["histogram"] = rows(histogram("", 10))
    result["histogram_logic"] = rows(histogram(nobuf, 10))

    # The deepest path: the one with the most levels, then with the most
    # levels without buffers and inverters

    paths = []

    for line in design.evalTclString(DEPTH_TCL).splitlines():
        words = line.split()
        if len(words) == 4:
            paths.append((int(words[0]), int(words[1]), words[2], words[3]))

    if paths:
        result["path"] = max(paths, key=lambda p: (p[0], p[1]))

    return result


# -----------------------------------------------------------------------------
#   The errors
# -----------------------------------------------------------------------------

class Error:
    def __init__(self, step, title, lines=(), see=None, stops=True):
        self.step, self.title, self.lines, self.see, self.stops = step, title, list(lines), see, stops

    def heading(self):
        if self.stops:
            return f"Stops at {self.step} with an error: {self.title}"
        return f"Error at {self.step}: {self.title}"


def plural(n, word, words=None):
    return f"{n} {word if n == 1 else (words or word + 's')}"


def stopping_error(run, step, step_dir):
    """The error of the step where the flow stopped"""
    see = run.step_log(step_dir)
    first = next((l.strip() for l in run.error_log.splitlines() if l.strip()), "")

    if step in ("Verilator.Lint", "Checker.LintErrors", "Checker.LintTimingConstructs"):
        errors, _ = lint_messages(run)
        log = os.path.join(run.step_dir("verilator-lint") or "", "verilator-lint.log")
        lines = [l for m in errors for l in m + [""]][:-1]

        if step == "Checker.LintTimingConstructs":
            return Error(step, "timing constructs, such as # delays, which synthesis ignores; "
                               "put them under `ifdef or remove them", lines, log)

        if errors:
            return Error(step, plural(len(errors), "lint error"), lines, log)

        return Error(step, first or "see the log of the lint", [], log)

    if step in ("Yosys.JsonHeader", "Yosys.Synthesis"):
        errors, _ = synthesis_messages(run)
        if errors:
            return Error(step, plural(len(errors), "error"), errors, see)

    if step == "Checker.YosysUnmappedCells":
        cells = unmapped_cells(run)
        lines = [f"{n} {t}" for n, t in cells]

        if any(t == "$pow" for n, t in cells):
            lines.append("")
            lines.append("$pow comes from the ** operator with a variable base, such as x ** 2,")
            lines.append("which Yosys cannot map. x * x maps.")

        stat = os.path.join(run.step_dir("yosys-synthesis") or "", "reports", "stat.rpt")
        return Error(step, "cells that Yosys could not map to standard cells", lines, stat)

    if step == "Checker.YosysSynthChecks":
        _, kept = check_problems(run)
        title = plural(len(kept), "problem") + " of the synthesis checks: wires without a driver, " \
                "logic loops or conflicting drivers"
        if run.waivers:
            title += ", not waived by asic_waivers.txt"
        return Error(step, title, kept)

    if step == "Checker.NetlistAssignStatements":
        lines = []
        for path, line in re.findall(r"(\S+):(\d+): assign statement found", run.error_log):
            path = path if os.path.isabs(path) else os.path.join(run.design_dir, path)
            text = read(path).splitlines()
            if int(line) <= len(text):
                lines.append(text[int(line) - 1].strip())
        return Error(step, "assign statements in the netlist, which some layout tools mishandle; "
                           "they come from outputs driven directly by inputs or by other outputs",
                     lines, os.path.join(run.step_dir("yosys-synthesis") or "", run.design + ".nl.v"))

    if step.startswith("OpenROAD.GlobalPlacement") and ("GPL-0301" in run.error_log or "GPL-0302" in run.error_log):
        area, _ = synthesis_area(run)
        core = run.latest_metrics().get("design__core__area")
        lines = [first]
        if area and core:
            lines.append(f"The cells after synthesis take {area:.0f} square microns, "
                         f"the core has {core:.0f}.")
        lines.append("Give the lab a larger die with DIE_AREA in its asic_config_amendment.tcl, or make the design smaller.")
        return Error(step, "the design is too large for the die", lines, see)

    if step == "Checker.DisconnectedPins":
        step_dir = run.step_dir("odb-reportdisconnectedpins")
        table = os.path.join(step_dir, "full_disconnected_pins_table.txt") if step_dir else see
        return Error(step, first or "critical disconnected pins",
                     ["No input or no output of the chip is connected, often because synthesis",
                      "removed the logic between them, or a cell has an unconnected pin."], table)

    return Error(step, first or "see the log of the step", [], see)


def deferred_errors(run):
    """The errors of the checks after the layout. They are independent of
    one another, so all of them are listed, for one rerun."""
    errors = []
    metrics = run.final

    for step, key, text in DEFERRED_CHECKS:
        value = metrics.get(key)
        if isinstance(value, (int, float)) and value > 0:
            name = DEFERRED_DETAILS.get(step)
            errors.append(Error(step, f"{value:.0f} {text}", [], run.step_log(run.step_dir(name)) if name else None))

    sta = run.step_dir("openroad-stapostpnr")

    for kind, ws in (("setup", "timing__setup__ws"), ("hold", "timing__hold__ws")):
        wildcards = violation_corners(run, kind)
        bad = dict((c, n) for c, n in corners(metrics, f"timing__{kind}_vio__count").items()
                   if n > 0 and matches(c, wildcards))

        if bad:
            slacks = corners(metrics, ws)
            corner = min(bad, key=lambda c: slacks.get(c, 0))
            report = os.path.join(sta, corner, "max.rpt" if kind == "setup" else "min.rpt") if sta else None
            errors.append(Error(f"Checker.{kind.title()}Violations",
                                f"{kind} violations at " + ", ".join(sorted(bad)), [], report))

    if not errors:
        first = next((l.strip() for l in run.error_log.splitlines() if l.strip()), "")
        errors.append(Error("the end of the flow", first or "see the log of the run", [],
                            os.path.join(run.dir, "flow.log")))
    return errors


def find_errors(run, names):
    """The errors to fix first: the latches, which come from synthesis, then
    the error where the flow stopped, or the errors of the checks after the
    layout. The latches and the other errors of synthesis are independent,
    so they are fixed together."""
    errors = []
    found = latches(run, names)

    if found:
        errors.append(Error("Yosys.Synthesis", plural(len(found), "latch", "latches") +
                            ", which this flow treats as errors: assign every variable of a "
                            "combinational block in all its branches, or use a flip-flop", found, stops=False))

    if run.status == 0:
        return errors

    if run.deferred:
        return errors + deferred_errors(run)

    if run.steps:
        step, step_dir = run.steps[-1]
        error = stopping_error(run, step, step_dir)

        # The latches come before any later error, except the other errors
        # of synthesis and its checks

        if errors and step not in ("Yosys.Synthesis", "Checker.YosysUnmappedCells", "Checker.YosysSynthChecks"):
            return errors

        return errors + [error]

    first = next((l.strip() for l in run.error_log.splitlines() if l.strip()), "")
    return errors + [Error("the start of the flow", first or "see the log of the run",
                           [], os.path.join(run.dir, "flow.log"))]


# -----------------------------------------------------------------------------
#   The warnings
# -----------------------------------------------------------------------------

def timing_warnings(run, names):
    """The problems of the timing after routing that do not stop the flow"""
    metrics = run.final or run.metrics_of("openroad-stapostpnr")
    lines = []

    if not metrics or not run.step_dir("openroad-stapostpnr"):
        return lines

    for kind in ("setup", "hold"):
        wildcards = violation_corners(run, kind)
        bad = [(c, n) for c, n in sorted(corners(metrics, f"timing__{kind}_vio__count").items())
               if n > 0 and not matches(c, wildcards)]
        if bad:
            lines.append(f"{kind.title()} violations at " + ", ".join(f"{c} ({n:.0f})" for c, n in bad))

    for key, text in (("design__max_slew_violation__count", "max slew"),
                      ("design__max_cap_violation__count", "max capacitance")):
        bad = [(c, n) for c, n in sorted(corners(metrics, key).items()) if n > 0]
        if bad:
            lines.append(f"{text.capitalize()} violations at " + ", ".join(f"{c} ({n:.0f})" for c, n in bad))

    # OpenSTA's check_setup at the end of checks.rpt, such as "Warning: There
    # are 26 unclocked register/latch pins." with one pin per line after it

    sta = run.step_dir("openroad-stapostpnr")
    reports = sorted(glob.glob(os.path.join(sta, "*", "checks.rpt")))
    text = read(reports[0]) if reports else ""
    match = re.search(r"Warning: There (?:are|is) (\d+) unclocked register/latch pins?\.\n((?:  \S+\n)*)", text)

    if match:
        cells = [p.strip().split("/")[0] for p in match.group(2).splitlines()]
        shown = [names.show(c) for c in cells[:20]]
        what = ("flip-flop or latch without a clock, so its paths are" if match.group(1) == "1"
                else "flip-flops or latches without a clock, so their paths are")
        line = f"{match.group(1)} {what} not timed: " + ", ".join(shown)
        if len(cells) > len(shown):
            line += f" and {len(cells) - len(shown)} more, see {reports[0]}"
        lines.append(line)

    return lines


# -----------------------------------------------------------------------------
#   Collecting the report
# -----------------------------------------------------------------------------

def collect(run):
    names = Names(run)
    r = {"run": run, "names": names}

    r["errors"] = find_errors(run, names)

    lint_errors, lint_warn = lint_messages(run)
    synth_errors, synth_warn = synthesis_messages(run)
    waived, _ = check_problems(run)

    r["warnings"] = [("lint", "Lint warnings", [l for m in lint_warn for l in m + [""]][:-1], len(lint_warn)),
                     ("synthesis", "Synthesis warnings", synth_warn, len(synth_warn)),
                     ("waived problems at the synthesis checks", "Problems of the synthesis checks "
                      "waived by asic_waivers.txt", waived, len(waived))]

    timing = timing_warnings(run, names)
    r["warnings"].append(("timing", "Timing warnings", timing, len(timing)))

    # The area: the die and the core of the floorplan, and the cells of the
    # design itself, without the fill, tap and end cap cells that every layout
    # has. Before the layout, the area of the cells after synthesis.

    metrics = run.latest_metrics()
    area = {"die": number(metrics.get("design__die__area")), "core": number(metrics.get("design__core__area"))}

    if run.final and not run.lint_only and "design__instance__count__stdcell" in run.final:
        cells = cell_area = 0

        for key, value in run.final.items():
            match = re.match(r"design__instance__(count|area)__class:(\w+)$", key)
            if match and match.group(2) not in ("fill_cell", "tap_cell", "endcap_cell"):
                if match.group(1) == "count":
                    cells += value
                else:
                    cell_area += value

        area.update(design=cell_area, cells=int(cells), when="")
    elif not run.lint_only:
        cell_area, cells = synthesis_area(run)
        if cell_area is not None:
            area.update(design=cell_area, cells=cells, when=" after synthesis")

    r["area"] = area

    # The timing

    pre = run.metrics_of("openroad-staprepnr")
    post = run.metrics_of("openroad-stapostpnr")
    sta = run.step_dir("openroad-stapostpnr")
    clocks = clock_periods(sta)
    r["clocks_when"] = ""

    if not clocks and run.step_dir("openroad-staprepnr"):
        clocks = clock_periods(run.step_dir("openroad-staprepnr"))
        r["clocks_when"] = " before placement"

    r["clocks"] = clocks
    r["target"] = target_text(run)
    r["setup_pre"] = worst(pre, "timing__setup__ws") if run.step_dir("openroad-staprepnr") else None
    r["setup_post"] = worst(post, "timing__setup__ws") if sta else None
    r["hold"] = None

    # The reports of OpenSTA with the top critical paths of each corner,
    # max.rpt, before placement and after routing, with the worst setup
    # slack of the corner

    r["path_files"] = []

    for step, metrics, when in (("openroad-staprepnr", pre, "before placement"),
                                ("openroad-stapostpnr", post, "after routing")):
        directory = run.step_dir(step)
        slacks = corners(metrics, "timing__setup__ws")
        found = []

        for path in sorted(glob.glob(os.path.join(directory, "*", "max.rpt"))) if directory else []:
            slack = slacks.get(os.path.basename(os.path.dirname(path)))
            text = slack_text(slack) if slack is not None else ""
            found.append((path, "worst setup slack " + text if text.endswith(" ns") else text))

        if found:
            r["path_files"].append((when, found))

    # The hold violations, when the errors do not have them already

    hold_error = any(error.step == "Checker.HoldViolations" for error in r["errors"])

    if sta and (post.get("timing__hold_vio__count") or 0) > 0 and not hold_error:
        _, corner = worst(post, "timing__hold__ws")
        r["hold"] = os.path.join(sta, corner, "min.rpt")

    r["critical"] = None
    _, corner = worst(post, "timing__setup_r2r__ws") if sta else (None, None)

    if corner:
        report = os.path.join(sta, corner, "max.rpt")
        path = critical_path(report)
        if path:
            r["critical"] = {"corner": corner, "start": names.show(path[0]), "end": names.show(path[1]),
                             "clock": path[2], "slack": path[3], "report": report}

    r["depth"] = logic_depth(run)

    # The files of the report directory, when the run has them

    final = os.path.join(run.dir, "final")
    r["copies"] = []

    for pattern in (os.path.join(final, "vh", "*.vh"), os.path.join(final, "nl", "*.nl.v"),
                    os.path.join(run.step_dir("odb-cellfrequencytables") or "-", "odb-cellfrequencytables.log"),
                    os.path.join(final, "render", "*.png")):
        found = sorted(glob.glob(pattern))
        if found and not run.lint_only:
            r["copies"].append(found[0])

    return r


def file_text(name):
    for suffix, text in FILE_TEXT.items():
        if name.endswith(suffix):
            return text
    return ""


# -----------------------------------------------------------------------------
#   The text report
# -----------------------------------------------------------------------------

def text_report(r, files):
    run = r["run"]
    out = [run.dir, ""]

    if run.lint_only:
        out += ["ASIC_LINT_ONLY stopped the run before synthesis", ""]

    for error in r["errors"]:
        out += [error.heading(), ""]
        if error.lines:
            out += ["    " + l if l else "" for l in error.lines] + [""]
        if error.see:
            out += ["    See " + error.see, ""]

    counts = [f"{n} {'warning' if n == 1 else 'warnings'} at {what}" if not what.startswith("waived")
              else f"{n} {what if n != 1 else what.replace('problems', 'problem')}"
              for what, _, _, n in r["warnings"] if n]

    if counts:
        out += counts + [""]

    area = r["area"]

    if area.get("design") is not None or area.get("die") is not None:
        out += ["Area", ""]
        if area.get("die") is not None:
            out.append(f"    Die       : {area['die']:.0f} square microns")
        if area.get("core") is not None:
            out.append(f"    Chip core : {area['core']:.0f} square microns")
        if area.get("design") is not None:
            share = (f", {100 * area['design'] / area['core']:.1f}% of the chip core area"
                     if area.get("core") else "")
            out.append(f"    Design    : {area['design']:.1f} square microns{share}{area['when']}")
        if area.get("cells") is not None:
            out.append(f"    Std cells : {area['cells']}{area['when']}")
        out.append("")

    timing = []

    for clock, (period, fmax, corner) in r["clocks"].items():
        if number(period) > 0:
            timing.append(f"    Clock : {clock}, {r['target']}shortest {period} ns ({fmax} MHz)"
                          f" at {corner}{r['clocks_when']}")
        else:
            timing.append(f"    Clock : {clock}, {r['target']}no paths from flip-flop to flip-flop")

    for key, when in (("setup_pre", "before placement"), ("setup_post", "after  routing  ")):
        if r[key] and r[key][0] is not None:
            value, corner = r[key]
            at = f" at {corner}" if value < NO_PATHS else ""
            timing.append(f"    Worst setup slack {when} : {slack_text(value)}{at}")

    if timing:
        out += ["Timing", ""] + timing + [""]

    if r["hold"]:
        out += ["Hold violation. See " + r["hold"], ""]

    critical = r["critical"]

    if critical:
        out += [f"Critical path from flip-flop to flip-flop after routing, at {critical['corner']}:", "",
                f"    From    {critical['start']}",
                f"    To      {critical['end']}"]
        if len(r["clocks"]) > 1:
            out.append(f"    Clock   {critical['clock']}")
        out.append(f"    Slack   {slack_text(critical['slack'])}")
        if critical["slack"] is not None and critical["slack"] < 0:
            out.append(f"    Details {critical['report']}")
        out.append("")

    depth = r["depth"]

    if depth and depth["all"] is not None:
        names = r["names"]
        out += [f"Logic depth: {depth['all']} levels, {depth['logic']} without buffers and inverters", ""]

        if depth.get("path"):
            levels, logic, start, end = depth["path"]
            out += [f"    From    {names.show(start.split('/')[0]) if '/' in start else start}",
                    f"    To      {names.show(end.split('/')[0]) if '/' in end else end}"]
            if (levels, logic) != (depth["all"], depth["logic"]):
                out.append(f"    Levels  {levels}, {logic} without buffers and inverters")
            out.append("")

        out += [f"Histogram of the final layout, with the libraries of the corner {depth['corner']}", "",
                "The number of the timing endpoints by the logic depth of their paths:", ""]
        out += histogram_text(depth["histogram"])
        out += ["", "Without buffers and inverters:", ""]
        out += histogram_text(depth["histogram_logic"])
        out.append("")
    elif depth:
        out += ["Logic depth: no timing paths", ""]

    sections = [("Files in run subdirectory", [(path, file_text(path)) for path in files])]
    sections += [(f"Files with top critical paths {when}", found) for when, found in r["path_files"]]

    for title, found in sections:
        width = max(len(path) for path, _ in found)
        out += [title, ""]
        out += [f"    {path:<{width}}  {text}".rstrip() for path, text in found]
        out.append("")

    for _, title, lines, n in r["warnings"]:
        if n:
            out += [RULE, "-", "-  " + title, "-", RULE, ""] + lines + [""]

    return "\n".join(out)


def histogram_text(rows):
    """The bins as OpenROAD draws them, without the colon after the bin"""
    return [f"{b} {stars} ({n})" if stars else f"{b} ({n})" for b, stars, n in rows]


# -----------------------------------------------------------------------------
#   The HTML report
# -----------------------------------------------------------------------------

CSS = """
:root { --fg: #1f2328; --muted: #59636e; --line: #d1d9e0; --bg: #ffffff; --panel: #f6f8fa;
        --error: #b42318; --error-bg: #fef3f2; --warn: #9a6700; --warn-bg: #fff8c5;
        --bar: #3b6fb6; --bar2: #2f8f5b; }
@media (prefers-color-scheme: dark) {
  :root { --fg: #e6edf3; --muted: #9198a1; --line: #3d444d; --bg: #0d1117; --panel: #151b23;
          --error: #ff7b72; --error-bg: #2d1214; --warn: #e3b341; --warn-bg: #2b2111;
          --bar: #6ea8fe; --bar2: #56d364; }
}
body { margin: 0; background: var(--bg); color: var(--fg);
       font: 15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
main { max-width: 62rem; margin: 0 auto; padding: 1.5rem 1rem 3rem; }
h1 { font-size: 1.5rem; margin: 0 0 0.25rem; }
h2 { font-size: 1.15rem; margin: 2rem 0 0.5rem; }
h3 { font-size: 1rem; margin: 1.25rem 0 0.5rem; }
a { color: var(--bar); }
code, pre, .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.85rem; }
.run { color: var(--muted); word-break: break-all; }
.box { border-radius: 6px; padding: 0.75rem 1rem; margin: 1rem 0; overflow-wrap: anywhere; }
.error { background: var(--error-bg); border-left: 4px solid var(--error); }
.error h2 { color: var(--error); margin: 0 0 0.5rem; font-size: 1.05rem; }
.warn { background: var(--warn-bg); border-left: 4px solid var(--warn); }
.warn ul { margin: 0; padding-left: 1.25rem; }
pre { background: var(--panel); border-radius: 6px; padding: 0.75rem;
      overflow-x: auto; white-space: pre; margin: 0.5rem 0; }
.box pre { background: transparent; padding: 0; }
table { border-collapse: collapse; margin: 0.5rem 0 0.5rem 2rem; }
th, td { text-align: left; padding: 0.1rem 0 0.1rem 0; vertical-align: top; overflow-wrap: anywhere; }
th { font-weight: normal; white-space: nowrap; padding-right: 1rem; }
th.colon { padding-right: 0.5rem; }
th.mono { white-space: normal; }
td.nowrap { white-space: nowrap; }
td.colon { padding-right: 0.5rem; }
table.joined { margin-bottom: 0; }
table.joined + table { margin-top: 0; }
.hist { display: grid; grid-template-columns: max-content minmax(0, 36rem); gap: 2px 0.75rem;
        align-items: center; }
.hist .bin { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 0.85rem; color: var(--muted);
             white-space: pre; }
.hist .track { display: flex; align-items: center; gap: 0.5rem; height: 1.1rem; }
.hist .fill { flex: none; height: 0.9rem; background: var(--bar); border-radius: 2px; }
.hist.logic .fill { background: var(--bar2); }
.hist .n { font-variant-numeric: tabular-nums; }
figure { margin: 0.5rem 0; }
figure img { max-width: min(100%, 40rem); border: 1px solid var(--line); background: #000; }
figcaption { color: var(--muted); font-size: 0.9rem; }
"""


def link(path, text=None):
    """A link to a file of the run; the browser opens it from the disk"""
    return f'<a href="file://{html.escape(urllib.parse.quote(path))}">{html.escape(text or path)}</a>'


def kv_table(rows, colon=True, joined=False):
    """The rows of a block of the text report, such as "Die       : 2500
    square microns" or "From    i_lab_top.cnt[4] (cell _172_)", as a table
    of the labels, the colons, and the values, which are HTML already"""
    out = ['<table class="joined">' if joined else "<table>"]

    for label, value in rows:
        out.append(f'<tr><th{" class=colon" if colon else ""}>{html.escape(label)}</th>'
                   + ('<td class="colon">:</td>' if colon else "") + f"<td>{value}</td></tr>")

    out.append("</table>")
    return out


def html_report(r, files):
    run = r["run"]
    e = html.escape
    lab = os.path.basename(run.design_dir)
    out = ["<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           f"<title>ASIC summary report: {e(lab)}</title>", f"<style>{CSS}</style>", "</head>", "<body>", "<main>",
           f"<h1>ASIC summary report: {e(lab)}</h1>", f'<p class="run mono">{link(run.dir)}</p>']

    if run.lint_only:
        out.append("<p>ASIC_LINT_ONLY stopped the run before synthesis</p>")

    for error in r["errors"]:
        out.append('<section class="box error">')
        out.append(f"<h2>{e(error.heading())}</h2>")
        if error.lines:
            out.append("<pre>" + e("\n".join(error.lines)) + "</pre>")
        if error.see:
            out.append(f"<p>See {link(error.see)}</p>")
        out.append("</section>")

    counts = [(what, n) for what, _, _, n in r["warnings"] if n]

    if counts:
        out.append('<section class="box warn"><ul>')
        for what, n in counts:
            text = (f"{n} {'warning' if n == 1 else 'warnings'} at {what}" if not what.startswith("waived")
                    else f"{n} {what if n != 1 else what.replace('problems', 'problem')}")
            out.append(f'<li><a href="#warnings-{e(what.split()[0])}">{e(text)}</a></li>')
        out.append("</ul></section>")

    area = r["area"]

    if area.get("design") is not None or area.get("die") is not None:
        rows = []
        if area.get("die") is not None:
            rows.append(("Die", f"{area['die']:.0f} square microns"))
        if area.get("core") is not None:
            rows.append(("Chip core", f"{area['core']:.0f} square microns"))
        if area.get("design") is not None:
            share = (f", {100 * area['design'] / area['core']:.1f}% of the chip core area"
                     if area.get("core") else "")
            rows.append(("Design", e(f"{area['design']:.1f} square microns{share}{area['when']}")))
        if area.get("cells") is not None:
            rows.append(("Std cells", e(f"{area['cells']}{area['when']}")))
        out += ["<h2>Area</h2>"] + kv_table(rows)

    # The clocks and the slacks are two tables, as in the text report,
    # where the colons of the clocks are not under those of the slacks

    clocks, slacks = [], []

    for clock, (period, fmax, corner) in r["clocks"].items():
        if number(period) > 0:
            clocks.append(("Clock", e(f"{clock}, {r['target']}shortest {period} ns ({fmax} MHz)"
                                      f" at {corner}{r['clocks_when']}")))
        else:
            clocks.append(("Clock", e(f"{clock}, {r['target']}no paths from flip-flop to flip-flop")))

    for key, when in (("setup_pre", "before placement"), ("setup_post", "after routing")):
        if r[key] and r[key][0] is not None:
            value, corner = r[key]
            at = f" at {corner}" if value < NO_PATHS else ""
            slacks.append((f"Worst setup slack {when}", e(slack_text(value) + at)))

    if clocks or slacks or r["hold"]:
        out.append("<h2>Timing</h2>")
        if clocks:
            out += kv_table(clocks, joined=bool(slacks))
        if slacks:
            out += kv_table(slacks)
        if r["hold"]:
            out.append(f'<p class="box error">Hold violation. See {link(r["hold"])}</p>')

    critical = r["critical"]

    if critical:
        rows = [("From", e(critical["start"])), ("To", e(critical["end"]))]
        if len(r["clocks"]) > 1:
            rows.append(("Clock", e(critical["clock"])))
        rows.append(("Slack", e(slack_text(critical["slack"]))))
        if critical["slack"] is not None and critical["slack"] < 0:
            rows.append(("Details", link(critical["report"])))
        out += [f"<h3>Critical path from flip-flop to flip-flop after routing, at {e(critical['corner'])}</h3>"]
        out += kv_table(rows, colon=False)

    depth = r["depth"]

    if depth and depth["all"] is not None:
        names = r["names"]
        out += ["<h2>Logic depth</h2>",
                f"<p>{depth['all']} levels, {depth['logic']} without buffers and inverters</p>"]

        if depth.get("path"):
            levels, logic, start, end = depth["path"]
            rows = [("From", e(names.show(start.split("/")[0]) if "/" in start else start)),
                    ("To", e(names.show(end.split("/")[0]) if "/" in end else end))]
            if (levels, logic) != (depth["all"], depth["logic"]):
                rows.append(("Levels", f"{levels}, {logic} without buffers and inverters"))
            out += kv_table(rows, colon=False)

        out.append(f"<p>Histogram of the final layout, with the libraries of the corner {e(depth['corner'])}. "
                   "The number of the timing endpoints by the logic depth of their paths:</p>")
        out += histogram_html(depth["histogram"], "")
        out.append("<h3>Without buffers and inverters</h3>")
        out += histogram_html(depth["histogram_logic"], " logic")
    elif depth:
        out += ["<h2>Logic depth</h2>", "<p>No timing paths</p>"]

    png = [f for f in files if f.endswith(".png")]

    if png:
        name = os.path.basename(png[0])
        out += ["<h2>Layout</h2>", "<figure>",
                f'<a href="{e(urllib.parse.quote(name))}" target="_blank">'
                f'<img src="{e(urllib.parse.quote(name))}" alt="The layout of the chip"></a>',
                "<figcaption>Click the picture to open it in a new tab and zoom into it</figcaption>",
                "</figure>"]

    out += ["<h2>Files in run subdirectory</h2>", "<table>"]

    for path in files:
        name = os.path.basename(path)
        out.append(f'<tr><th class="mono"><a href="{e(urllib.parse.quote(name))}">{e(path)}</a></th>'
                   f'<td>{e(file_text(name))}</td></tr>')

    out.append("</table>")

    for when, found in r["path_files"]:
        out += [f"<h2>Files with top critical paths {e(when)}</h2>", "<table>"]
        out += [f'<tr><th class="mono">{link(path)}</th><td class="nowrap">{e(text)}</td></tr>'
                for path, text in found]
        out.append("</table>")

    for what, title, lines, n in r["warnings"]:
        if n:
            out += [f'<h2 id="warnings-{e(what.split()[0])}">{e(title)}</h2>', "<pre>" + e("\n".join(lines)) + "</pre>"]

    out += ["</main>", "</body>", "</html>", ""]
    return "\n".join(out)


def histogram_html(rows, kind):
    top = max([n for _, _, n in rows] + [1])
    out = [f'<div class="hist{kind}">']
    for b, _, n in rows:
        out.append(f'<span class="bin">{html.escape(b)}</span>'
                   f'<span class="track"><span class="fill" style="width:{85 * n / top:.1f}%"></span>'
                   f'<span class="n">{n}</span></span>')
    out.append("</div>")
    return out


# -----------------------------------------------------------------------------

def main():
    run_dir, report_dir, status, waivers, lint_only = sys.argv[1:6]
    report_dir = os.path.abspath(report_dir)
    run = Run(os.path.abspath(run_dir), int(status), waivers, lint_only not in ("", "0"))
    r = collect(run)

    os.makedirs(report_dir, exist_ok=True)
    files = [os.path.join(report_dir, REPORT + ".txt"), os.path.join(report_dir, REPORT + ".html")]

    for path in r["copies"]:
        target = os.path.join(report_dir, os.path.basename(path))
        shutil.copyfile(path, target)
        files.append(target)

    with open(files[0], "w", encoding="utf-8") as f:
        f.write(text_report(r, files))

    with open(files[1], "w", encoding="utf-8") as f:
        f.write(html_report(r, files))


main()
