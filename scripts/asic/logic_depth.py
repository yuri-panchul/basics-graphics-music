"""The logic depth of the timing paths of a finished LibreLane run.

LibreLane does not report the logic depth, so 07_synthesize_for_asic.bash runs
this script with OpenROAD, which has the Python module openroad:

    openroad -exit -no_splash -no_init -python logic_depth.py <run dir> <report>

The script loads the libraries of the run's default corner, the final layout
and the timing constraints, then writes two histograms of OpenROAD's
report_logic_depth_histogram: with all the cells, and without the buffers and
inverters that the layout steps add. A histogram bin can span several levels,
so the deepest paths at the top of the report come from histograms with one
level per bin.
"""

import fnmatch
import glob
import json
import os
import re
import sys
import tempfile

from openroad import Design, Tech

run_dir, report = sys.argv[1], sys.argv[2]

config = json.load(open(os.path.join(run_dir, "resolved.json")))
corner = config["DEFAULT_CORNER"]

tech = Tech()

for pattern, libs in config["LIB"].items():
    if fnmatch.fnmatch(corner, pattern):
        for lib in libs:
            tech.readLiberty(lib)

design = Design(tech)
design.readDb(glob.glob(os.path.join(run_dir, "final", "odb", "*.odb"))[0])
design.evalTclString("read_sdc " + glob.glob(os.path.join(run_dir, "final", "sdc", "*.sdc"))[0])


def histogram(options, bins):
    """The text of report_logic_depth_histogram with these options"""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "histogram.rpt")
        design.evalTclString(f"tee -quiet -file {path} "
                             f"{{report_logic_depth_histogram -num_bins {bins} {options}}}")
        return open(path).read()


def deepest(options):
    """The deepest level, from a histogram with one level per bin"""
    levels = [int(low) for low, count in re.findall(r"\[\s*(\d+),\s*\d+[)\]]:.*\((\d+)\)",
                                                    histogram(options, 1000))
              if int(count) > 0]
    return max(levels) if levels else None


all_cells = deepest("")
logic_only = deepest("-exclude_buffers -exclude_inverters")

with open(report, "w") as f:
    f.write("The logic depth of the timing paths: OpenROAD's report_logic_depth_histogram\n"
            f"of the final layout, with the libraries of the corner {corner}\n\n")

    if all_cells is None:
        f.write("Deepest path: no timing paths\n")
    else:
        f.write(f"Deepest path: {all_cells} levels, {logic_only} without buffers and inverters\n\n"
                "The number of the timing endpoints by the logic depth of their paths:\n\n"
                + histogram("", 10)
                + "\nWithout buffers and inverters:\n\n"
                + histogram("-exclude_buffers -exclude_inverters", 10))
