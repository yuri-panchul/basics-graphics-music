# Notes on Bash scripts

## ASIC synthesis with LibreLane

The ASIC scripts can start the LibreLane AppImage directly from an ordinary
terminal. See [the AppImage workflow](README_librelane.md) for installation,
automatic discovery, synthesis and viewer commands, runtime overrides, and
troubleshooting.

## Choosing an FPGA board

The board menu in `steps/00_setup.source_bash` first lists board names or
families, then lists their configurations using complete directory names.
A trailing ` *` marks a group with multiple visible configurations; a short
legend explains it. A board with only one configuration is selected immediately.
The second menu has numbered `back` and `exit` entries. Type `e` or `E` to exit
at either level, or `b` or `B` to return from the variant menu. At the first
level, `b/B` is invalid because there is no parent menu. Other invalid input
retries the current menu. Exiting or closing
standard input leaves an existing selection file untouched. Numbers with leading
zeros are decimal: `08`, `09`, and `010` select items 8, 9, and 10.

`fpga_board_base_name` groups names by removing a complete trailing sequence of
known configuration suffixes. For example,
`tang_nano_9k_50mhz_hdmi_no_tm1638` belongs to `tang_nano_9k`. Matching the whole
sequence handles overlapping suffixes such as `_no_hdmi` and `_hdmi_tm1638`
without leaving a bogus board name ending in `_no`.

`_ecp5` is part of the board name, so `colorlight75b_ecp5_tm1638_yosys`
belongs to `colorlight75b_ecp5`, and `karnix_ecp5_yosys` to `karnix_ecp5`.
Only specific PMOD compounds such as `_pmod_hdmi` and
`_pmod_hub75e_led_matrix` are suffixes; an unknown ending such as `_pmod`
is retained. `_hackathon` is not a configuration suffix for grouping.

Explicit family rules group `nexys_a7`, `nexys_a7_50`, and `nexys_a7_100`
under `nexys_a7`, and the `arty_a7_35` and `arty_a7_100` configurations
under `arty_a7`. These chip variants keep their original directories and
board files. The legacy `nexys_a7` entry is displayed as
`nexys_a7 (alias of nexys_a7_100)`; selecting it still saves `nexys_a7`.
`nexys4` and `nexys4_ddr` remain separate, as do `de0`, `de0_nano`,
`de0_nano_soc`, `de1`/`de1_soc`, `de2`/`de2_115`, and `omdazz`/`omdazz_epm570`.

The retired container `zzz_postponed_and_retired` is ignored. Directories
ending in `_hackathon` are hidden from the menu; the existing
`hackathon_top.sv` override can still select them before menu discovery.
Saved valid selections retain their existing role.

`fpga_board_sort_discovery` checks `/usr/bin/sort`, `/bin/sort`, then PATH's
`sort` for correct C ordering. Every directory sort uses `LC_ALL=C` with the
verified command. The probe rejects failing or incompatible utilities, including
Windows sort with different ordering. No `sort -u` support is required; Bash
deduplicates board names. If no compatible sorter exists, setup reports the
missing dependency. The caller's locale and menu prompt variables are preserved.
The first menu is sorted by the derived board names, so `de0_nano` precedes
`de0_nano_soc`. Variants retain directory-name order. Names alone build the menu,
without reading pin constraints or requiring installed EDA tools.

The current 113 eligible directory choices appear in 53 board/family groups.
`fpga_board_selection` retains its flat format: the selected configuration's
original name is uncommented and other eligible choices are commented. Display
annotations and first-level markers never enter the saved name or toolchain
dispatch.

Run the menu tests without installing EDA tools:

```sh
python3 -B scripts/tests/test_board_menu.py
```

The tests run the actual setup script in temporary repositories with empty board
directories and stubbed EDA setup functions. Independent expected results come
from the board catalog plus explicit family and ECP5 naming rules. They check
all retained configurations, exact saved files, toolchains, menu traversal,
aliases, filtering, decimal input, locale independence, sort discovery, caller
state, retries, cancellation, saved choices, and file-driven hackathon overrides.
Platform-branch tests on Linux emulate `OSTYPE`; they are not native Windows or
macOS verification.

To compare retained selections with the original flat menu:

```sh
git show c055dfe3:scripts/steps/00_setup.source_bash > /tmp/bgm-flat-board-setup.source_bash
python3 -B scripts/tests/test_board_menu.py --baseline /tmp/bgm-flat-board-setup.source_bash
```

The baseline check accounts for the intentionally hidden entries in the new
selection file while requiring the same selected identifier and toolchain.

## Choosing Quartus

`steps/00_setup_altera.source_bash` reads the selected board's literal
`DEVICE` assignment from `board_specific.qsf`. It checks release/edition
compatibility and asks each candidate's installed device database about that
exact part. A release without the necessary device package is skipped. This
does not check license availability or guarantee that every lab will compile.

Search priority is:

1. `QUARTUS_ROOTDIR`, pointing directly to the `quartus` directory.
2. The incoming PATH's `quartus` executable (before modifying PATH).
3. `INTEL_FPGA_HOME`, then `ALTERA_HOME`, then `QUARTUS_HOME`. These are parents
   of the vendor directories, not the vendor directories themselves.
4. All default parents together: `$HOME`, `/opt`, `/tools` on Linux, or `/c`,
   `/d`, `/e` on Cygwin/MSYS (Windows drives C:, D:, E:).

An incompatible or incomplete override produces a warning and falls through.
Within each parent tier, all `altera`, `altera_lite`, `altera_std`, `altera_pro`,
`intelFPGA`, `intelFPGA_lite`, `intelFPGA_pro`, and `intelFPGA_std` directories
participate. Installations use `<parent>/<vendor>/<version>/quartus`.
Metadata or `quartus_sh --version` determines edition and numeric version;
directory names do not determine either. For example, `25.1std` can be Lite.

Among compatible candidates in the winning tier, choose the newest Lite/Web
installation if one exists. Otherwise choose the newest Standard/Subscription
or Pro installation, preferring Standard/Subscription on a version tie.
Build numbers participate in the comparison. Remaining ties use stable
collection order: parent order above, vendor order above, then version-directory
glob order. Symlink aliases are deduplicated. No external `sort` is needed.

Cyclone II stops at 13.0 SP1; Cyclone III stops at 13.1. First-generation Cyclone
has different Web and Subscription ceilings. MAX 10 rejects 13.x; its exact
part must exist in the candidate database. DE23-Lite uses Agilex 3 and requires
Pro 25.1 or newer with its device package. DE25-Nano uses Agilex 5 and requires
Pro with the exact `A5EB013BB23BE4SCS` part in the installed device database;
the database determines release compatibility. The specially named EPM570 legacy
wrapper retains its 13.1 ceiling; other MAX II wrappers do not inherit it.
See the [official device support matrix](https://www.altera.com/design/guidance/software/device-support).

The selected GUI, shell, and programmer come from the same directory, which
is placed first on PATH. Windows discovery tries `bin64` then `bin`.
The selected version directory is still passed to the existing Questa helper;
separating simulator setup is deferred.

Project preparation stages standalone board `.ip` parameter files in the run
folder and registers them as `IP_FILE` assignments. Generated IP output stays
out of board sources and is excluded from ordinary RTL discovery. IP with
external source or MIF dependencies needs those dependencies staged as well.

Discovery warns about spaces, non-ASCII characters, and special characters
in installation paths, including `! $ % @ ^ & * < > ,`, quotes, and parentheses.
The warning recommends relocating the installation. Quoting keeps discovery
safe, but cannot make Quartus support a path that its own tools reject.
See [Altera's installation-path requirements](https://docs.altera.com/r/docs/683472/26.1/altera-fpga-software-installation-and-licensing/selecting-the-installation-path).

Run the isolated regression suite without Quartus installed:

```sh
python3 scripts/tests/test_quartus_discovery.py
```

## Icarus Verilog source lists

When `02_simulate_rtl.bash` selects Icarus Verilog, it checks for
`sv_file_list.f` beside the lab's script (one directory above `run/`). If
present, this file replaces **all** automatic source discovery, including
the shared sources in `labs/common` and `peripherals`. Include the `tb`
testbench, `lab_top.sv` when used, and every required dependency. For example:

```text
# Put packages before the modules that use them.
rtl/types_pkg.sv
rtl/core.sv
lab_top.sv
tb.sv
```

Paths are relative to the lab directory, not `run/`; absolute paths also work.
Shared sources must be listed explicitly when needed. For a lab under
`labs/1_basics/<lab>`, their paths start with `../../common/` and
`../../../peripherals/`. The existing APS list in `labs/5_cpu/5_5_aps` is
incomplete for standalone simulation: it omits `tb.sv` and `lab_top.sv`.

The script passes the list directly to `iverilog -f`, preserving its order
and using the native [Icarus command-file format](https://steveicarus.github.io/iverilog/usage/command_files.html).
Use one source path per line, without shell quotes or wildcards. Blank lines,
comments, `+incdir+`, `+define+`, and nested `-f` lists are supported by Icarus.
Paths inside nested lists also resolve from the lab directory. A path containing
spaces stays on one unquoted line.

Compilation runs in the lab directory and writes `run/a.out`. The existing
language-version selection and `-s tb` remain in use. Include search paths
cover the lab, its `cpu` and `run` directories, `labs/common`, and
`peripherals`; include paths do not automatically compile their source files.
Assembly, `vvp`, memory files, and waveforms continue to use `run/`.
A missing listed source, malformed list, or incomplete design fails compilation
without falling back to discovery or running an old `a.out`.

Without `sv_file_list.f`, the script retains its original source globs:
lab `*.sv`, `labs/common/*.sv`, `peripherals/*.sv`, then lab `*.v`.
The existing Questa selection is unchanged.

Run the regression tests with Bash, Python 3, `iverilog`, and `vvp` installed:

```sh
python3 -B scripts/tests/test_icarus_file_list.py
```

## Strict Bash settings

[The article about these settings.](https://vaneyckt.io/posts/safer_bash_scripts_with_set_euxo_pipefail)
[Arguments
against.](https://www.reddit.com/r/commandline/comments/g1vsxk/comment/fniifmk)
[Another idea.](http://redsymbol.net/articles/unofficial-bash-strict-mode)

```
#  set -e           - Exit immediately if a command exits with a non-zero
#                     status.  Note that failing commands in a conditional
#                     statement will not cause an immediate exit.
#
#  set -o pipefail  - Sets the pipeline exit code to zero only if all
#                     commands of the pipeline exit successfully.
#
#  set -u           - Causes the bash shell to treat unset variables as an
#                     error and exit immediately.
#
#  set -x           - Causes bash to print each command before executing it.
#
#  set -E           - Improves handling ERR signals

set -Eeuxo pipefail
```
