# ASIC synthesis with LibreLane

[LibreLane](https://github.com/librelane/librelane) is an open-source RTL-to-GDSII flow: it turns
the Verilog of a lab into the layout of a chip for an open PDK, the SkyWater 130 nm process by
default. It is the successor of OpenLane. Each lab directory has three scripts for it:

| Script | What it does |
|---|---|
| `07_synthesize_for_asic.bash` | Copies the lab into `librelane_designs/<lab>` in the root of the package and runs the whole flow: synthesis, floorplan, placement, clock tree, routing, timing, DRC and LVS. |
| `08_visualize_asic_synthesis_results_1.bash` | Opens the last run in the OpenROAD GUI. |
| `09_visualize_asic_synthesis_results_2.bash` | Opens the last run in KLayout. |

**On Linux, the scripts install and start LibreLane themselves.** The first run offers to
download the LibreLane AppImage, a single file with LibreLane and all its tools. After that,
the scripts start it for every run; you do not need to open an AppImage shell first.
On Windows, the scripts do the same inside WSL2. On macOS, you install LibreLane with Nix once.

## Requirements

* One of:
  * Linux on x86-64 or ARM64;
  * Windows 10 version 2004 or newer, or Windows 11, with WSL2 (see [On Windows](#on-windows));
  * macOS 15 or newer with Nix (see [On macOS](#on-macos)).
* 8 GB of memory and 4 processor cores, which LibreLane's documentation gives as the minimum.
* FUSE on Linux, as for any AppImage: the `fuse3` or `fuse` package, which most desktop Linux
  systems already have. If it is missing, the scripts say how to install it.
* Disk space, measured with LibreLane 3.0.17:

  | What | Download | On disk |
  |---|---|---|
  | The AppImage, in your home directory | 1.4 GB | 1.4 GB |
  | The SkyWater 130 nm PDK in `~/.ciel`, downloaded by the first run | 0.34 GB | 2.2 GB |
  | One run of `1_06_binary_counter` | | about 0.3 GB |

  A run is large because a lab gets a 0.5 mm × 0.5 mm die, unless its own
  `asic_config_amendment.tcl` sets another size (see [The die size](#the-die-size)), and the
  filler cells of the empty area take most of the space.

## On Linux

1. Run the ASIC synthesis of a small lab:

   ```bash
   cd labs/1_basics/1_06_binary_counter
   ./07_synthesize_for_asic.bash
   ```

   The first time, the script says that LibreLane is not installed and asks
   `Download LibreLane now? [Y/n]`. Press Enter. The script downloads the LibreLane 3.0.17
   AppImage into your home directory, checks its SHA-256 sum and continues. If the download
   stops, run the script again: it continues the download from where it stopped.

   Then LibreLane downloads the PDK into `~/.ciel`. Later runs use both. For
   `1_06_binary_counter`, the whole flow takes about 6.5 minutes on a 4-core computer. About
   half of that time goes to the design rule checks of the 0.5 mm × 0.5 mm die in Magic and
   KLayout. At the end, the flow reports the checks it ran: no DRC, LVS or antenna errors and
   no timing violations.

2. Look at the result:

   ```bash
   ./08_visualize_asic_synthesis_results_1.bash   # OpenROAD GUI
   ./09_visualize_asic_synthesis_results_2.bash   # KLayout
   ```

   The viewers need a graphical desktop. Over `ssh`, connect with `ssh -X`.

To download the AppImage yourself instead, put `librelane-devshell-x86_64.AppImage` (or
`librelane-devshell-aarch64.AppImage` on ARM) from the
[LibreLane releases](https://github.com/librelane/librelane/releases) into your home directory
or into `~/Downloads`:

```bash
cd ~
curl -L -O https://github.com/librelane/librelane/releases/download/3.0.17/librelane-devshell-x86_64.AppImage
chmod a+x librelane-devshell-x86_64.AppImage
```

The SHA-256 sum of the 3.0.17 file is
`c8ef5ae26b1fc53dd1dd30fe2f1a1da6ab0fdf471dd5a94c2b85d2b3db36833c` for x86-64 and
`902311ed81828b8b5c64a8759b718c1df62f64c2936bee7e6c800b99c25a5b34` for ARM64.

## On Windows

LibreLane runs on Linux. On Windows, it runs in WSL2, the Linux inside Windows.

1. Install WSL2 once:
   1. Open PowerShell as Administrator and run `wsl --install -d Ubuntu`.
   2. Restart Windows.
   3. Open Ubuntu from the Start menu and choose a user name and a password.

2. Run `07_synthesize_for_asic.bash` in Git Bash as usual. The script says
   `LibreLane runs on Linux, so "07_synthesize_for_asic.bash" continues in WSL2` and runs
   itself again in Ubuntu. From there, everything goes as [on Linux](#on-linux): the first
   time, the script offers to download LibreLane into the home directory of Ubuntu.

Notes:

* The results go to the same `librelane_designs` directory of the repository, so you can find
  them in Windows too.
* The viewers 08 and 09 need the graphics of WSL, which Windows 11 has. On Windows 10, run
  `wsl --update` in PowerShell to get them.
* Linux reads and writes the files on drive C: more slowly than its own files. For faster
  runs, clone the repository inside Ubuntu and run the scripts in the Ubuntu terminal.
* The scripts need Unix line endings. Git for Windows changes them to Windows ones when its
  `core.autocrlf` setting is `true`, and then the script says so. To get a copy that works,
  clone the repository again with
  `git clone --config core.autocrlf=input https://github.com/yuri-panchul/basics-graphics-music.git`.

## On macOS

macOS has no AppImage. Install LibreLane with Nix, as the
[LibreLane installation guide](https://librelane.readthedocs.io/en/latest/installation/nix_installation/installation_macos.html)
describes. The script prints these steps when it does not find LibreLane:

1. Install Nix. It asks for your password and takes about 5 minutes:

   ```bash
   curl --proto '=https' --tlsv1.2 -fsSL https://artifacts.nixos.org/nix-installer | sh -s -- install --no-confirm --extra-conf "
       extra-substituters = https://nix-cache.fossi-foundation.org
       extra-trusted-public-keys = nix-cache.fossi-foundation.org:3+K59iFwXqKsL7BNu6Guy0v+uTlwsxYQxjspXzqLYQs=
       extra-experimental-features = nix-command flakes
   "
   ```

2. Close all terminals, open a new one and get LibreLane:

   ```bash
   git clone --branch 3.0.17 https://github.com/librelane/librelane ~/librelane
   ```

3. Each time, start the LibreLane shell first, then run the scripts in it. The first time takes
   about 10 minutes:

   ```bash
   cd ~/librelane && nix-shell
   ```

LibreLane's first version in 2027 drops Intel Macs, because Nix stops supporting them. On an
Intel Mac, use a Linux virtual machine, for example [lima](https://lima-vm.io), and the Linux
steps.

## Where the results are

After each run, also one that stops with an error, `07_synthesize_for_asic.bash` writes a
report for the front-end RTL designer into the lab's `run` directory, so you do not need to search
the run directory. The directory gets six files:

* `asic_summary_report_for_front_end_rtl_designer.txt`, which also goes into the lab's
  `log.txt`, has only what you need to act on:
  * the run directory;
  * the first error to fix: the step where the flow stops and why, with the messages, or a file
    of the run that explains it. Errors that do not depend on one another, such as all the lint
    errors, or the checks after the layout, are listed together, to fix them in one rerun.
    Latches are errors too: LibreLane does not stop on them, but the script then fails;
  * the numbers of the warnings by stage, such as `8 warnings at lint`;
  * the area: the die, the chip core, the cells of the design without the fill and tap cells,
    with their share of the core, and their number. A flow that stops before the layout gives
    the area after synthesis;
  * the timing: the target clock period, `CLOCK_PERIOD`, and the shortest clock period that
    the paths from flip-flop to flip-flop allow, for each clock, from OpenSTA's
    `report_clock_min_period` at the worst corner, and the worst
    setup slack before placement and after routing. The inputs and the outputs have a delay of
    20% of the clock period each, so a path from a pin is often the worst, while the pipeline
    has time to spare. Hold violations, if any, with the report that shows them;
  * the critical path from flip-flop to flip-flop, with the names of its start and end
    registers in the RTL. Synthesis names the cells `_1037_` and so on, so the script takes the
    names from the nets on the `Q` outputs of the flip-flops in the netlists;
  * the logic depth after routing: the deepest path, with and without the buffers and inverters,
    one such path, and histograms of the number of the timing endpoints by their depth.
    LibreLane does not report it, so the script runs OpenROAD's `report_logic_depth_histogram`
    on the final layout;
  * the list of the six files, then the reports of OpenSTA with the top critical paths, `max.rpt`,
    of each corner before placement and after routing, with the worst setup slack of the
    corner, and at the end the warnings themselves: of the lint, of
    synthesis, the waived problems of the synthesis checks, and of the timing after routing.
* `asic_summary_report_for_front_end_rtl_designer.html` has the same, with the histograms as
  bars and the picture of the layout. Click the picture to open it in a new tab and zoom into it.
* `asic_top.vh`, the chip as an empty module with its ports.
* `asic_top.nl.v`, the netlist of the final layout, without the power pins.
* `odb-cellfrequencytables.log`, the numbers of the cells by type, by function and by library.
* `asic_top.png`, the picture of the layout.

A run that stops before the layout has only the two reports. OpenROAD writes them, with the
script `scripts/asic/asic_report.py`, and its own messages go to `asic_report.log` in the run
directory. The files are deleted at the start of each run, and `01_clean.bash` deletes them with
the rest of `run`.

Each run of `07_synthesize_for_asic.bash` also makes a new directory
`librelane_designs/<lab>/runs/RUN_<date>_<time>`:

* `final/` has the results: `gds/` (the layout), `nl/` and `pnl/` (the netlists, without and with
  power pins), `sdf/`, `spef/`, `lib/`, and `metrics.csv` and `metrics.json` with area, cell
  counts, timing, power and the DRC and LVS checks.
* One numbered directory per step, with its logs and reports. For example,
  `06-yosys-synthesis` has the synthesized netlist, `55-openroad-stapostpnr/summary.rpt` the
  timing after routing, and `59-klayout-render/asic_top.png` a picture of the layout,
  named after the top module of the chip.
  The numbers can change between LibreLane versions.
* `flow.log` has the messages of the whole run; `warning.log` and `error.log` have the warnings
  and the errors.

Old runs are not deleted. Delete the `runs` directories you no longer need. `01_clean.bash`
deletes `librelane_designs/<lab>` of its lab, with all the runs, and `clean_all.bash` in the
root of the package deletes the whole `librelane_designs` directory.

## The die size

`scripts/asic/asic_config.tcl` gives every lab a die of 0.5 mm × 0.5 mm. A lab can change this
and other LibreLane settings in its own `asic_config_amendment.tcl`, next to its scripts.
`07_synthesize_for_asic.bash` copies the file into `librelane_designs/<lab>`, next to the copy of
`scripts/asic/asic_config.tcl`, which sources it at its end, so the file holds only what differs.
For example, `labs/1_basics/1_01_and_or_not_xor_de_morgan/asic_config_amendment.tcl` has:

```
set ::env(DIE_AREA) {0 0 50 50}
```

LibreLane fills the whole die with filler and tap cells, so the larger the die, the longer the
design rule checks at the end of the flow, whatever the size of the design. For 1_01, with 29
cells, the whole flow takes about 1.5 minutes on a 50 µm × 50 µm die, instead of about 6 minutes
on the default 0.5 mm × 0.5 mm and about 21 minutes on 1 mm × 1 mm.

The die must leave room for the placement: the placer aims at a density of 45%, so keep the core
area at least about three times the area of the design after synthesis. When the die is too small,
the report gives both areas.
It must also leave room for the power grid: on 40 µm × 40 µm, the flow stops in
`OpenROAD.GeneratePDN` with `PDN-0185 Insufficient width ... to add straps`, because the first
power straps of sky130 are about 16 µm inside the core.

## Checking the sources only

To check the sources of a lab for syntax errors and similar problems without the whole flow, run:

```bash
ASIC_LINT_ONLY=1 ./07_synthesize_for_asic.bash
```

The script prepares the sources as for a whole run, and LibreLane stops after the Verilator lint
and the slang front end of Yosys, steps 1–5, in about 10 seconds, and writes the two reports
into `run`, with the errors and the warnings of the lint and of slang. Each such run replaces the
previous one, `librelane_designs/<lab>/runs/LINT`.

To check every lab of the repository, or the labs under the given directories:

```bash
scripts/asic/check_all_labs.bash
scripts/asic/check_all_labs.bash labs/1_basics labs/2_graphics
```

The script checks three labs at a time, `JOBS` changes it, and prints a table: whether each lab
passes, the numbers of the errors and warnings of the lint and of slang, and the first error of
each lab that fails. The messages of each check are in the lab's `run/check_sources.log`. All the
labs take about 7 minutes on a 4-core computer.

## The top module of the chip

By default, the top module of the chip is `asic_top` from `scripts/asic/asic_top.sv`. It has
the parameters and ports of `lab_top`, so every port of `lab_top` is a pin of the chip, with 8
GPIO pins, `w_gpio = 8`. A lab can have its own top module instead, also named `asic_top`, in
its own `asic_top.sv` next to the lab's scripts. The script then synthesizes it instead of the
default one. For example, the top module of a lab that uses only one key and the LEDs can give
the chip only these pins.

The simulation and the FPGA synthesis read this file as well, as they read the other `.sv`
files of the lab, but do not use the module, since their top modules are `tb` and
`board_specific_top`.

## The clocks

The chip has two clocks: `clk`, and `slow_clk` if `asic_top` has this input, as the default
one does. `scripts/asic/asic_config.tcl` sets `CLOCK_PORT` to both, and the timing constraints,
`scripts/asic/asic_top.sdc`, give each a clock with the period below, so the flip-flops on
`slow_clk` get a clock tree and timing checks too. The default constraints of LibreLane,
`base.sdc`, give a clock only to the first port in `CLOCK_PORT`.

On the FPGA boards, `slow_clk` comes from `clk` through a divider, but on the chip it is a pin
of its own, and its edges have no known relation to those of `clk`. So the two clocks are
asynchronous: the checks time the paths inside each clock, but not the paths from one clock to
the other. The inputs and the outputs are timed against `clk`, so the paths from the inputs to
the flip-flops on `slow_clk` and from them to the outputs are not timed either.

## The clock period

The timing checks use the clock frequency that the design assumes:
`scripts/asic/asic_config.tcl` takes the parameter `clk_mhz` of `asic_top`, which it passes to
`lab_top`, and sets the clock period, `CLOCK_PERIOD`, to 1000 / `clk_mhz` ns, 20 ns for the
default 50 MHz. Both clocks get this period. A lab can set another `CLOCK_PERIOD` in its own
`asic_config_amendment.tcl`.

## The order of the source files

`07_synthesize_for_asic.bash` copies the sources of the lab, its subdirectories included, into one
`src` directory. If the lab has `sv_file_list.f`, as the simulation and Vivado use, the script
copies it too, and `scripts/asic/asic_config.tcl` passes the files it lists to LibreLane first,
in its order and without `tb.sv`, so that a package comes before the files that use it. The other
files follow in sorted order, as the simulation of a lab without the list reads them.

The script also copies the `.sv` and `.svh` files of `labs/common` and `peripherals`, which the
simulation and the FPGA synthesis read as well, except those that a file of the lab with the same
name replaces, and lists them in `library_files.txt`. Of these `.sv` files,
`scripts/asic/asic_config.tcl` passes to LibreLane only those that define a module the lab
instantiates or a package it names, directly or through other such files, so that the lint does
not warn about the files the lab does not use.

An include file is searched for in `src` first, then, as in the simulation
(`iverilog -I .. -I ../cpu`) and in Quartus (`SEARCH_PATH ../cpu`), in the lab's directory and
its `cpu` subdirectory: `scripts/asic/asic_config.tcl` sets `VERILOG_INCLUDE_DIRS` to these
three, with the lab's directory from `lab_dir.txt`, which the script writes. So an include with
the name of a subdirectory, such as `` `include "cpu/yrv_mcu.vh" `` of `5_4_yrv`, works although
`src` is flat.

## Waiving problems of the synthesis checks

After synthesis, LibreLane stops the flow on problems such as wires without a driver, logic loops
and conflicting drivers. A lab that has such a problem on purpose, for example LEDs that only the
exercises drive, can list it in `asic_waivers.txt` next to its scripts. LibreLane cannot waive
single problems, so `07_synthesize_for_asic.bash` does it:

* The flow stops at the checks as before.
* If the file waives every problem they found, the script continues the same run after the
  checks, and the report lists the waived problems among the warnings.
* If any problem is not waived, the run stays stopped and the script prints the problems that
  are not waived.

Each line of the file is a part of one problem's message from the report, matched
as a fixed string. Empty lines and lines that start with `#` are ignored. For example, from
`labs/1_basics/1_01_and_or_not_xor_de_morgan/asic_waivers.txt`:

```
led [7] is used but has no driver
```

Leave out the hierarchical name of the wire, such as `lab_top$asic_top.i_lab_top.\` in
`Wire lab_top$asic_top.i_lab_top.\led [7] is used but has no driver`: it depends on the front
end of Yosys and on the parameters of the modules.

## If the AppImage cannot start

The AppImage needs FUSE and unprivileged user namespaces. When it cannot start, the scripts
find the reason and print the commands that fix it. They do not run these commands
themselves, because the commands need root:

* **FUSE is not installed:** the script prints the command that installs `fuse3`, for example
  `sudo apt-get install -y fuse3`.

* **Ubuntu 24.04 and newer, and the systems based on them, such as Lubuntu, Kubuntu, Xubuntu
  and Linux Mint 22,** restrict the namespaces with AppArmor. LibreLane's guide gives these
  commands:

  ```bash
  sudo apt-get install -y uidmap
  echo "kernel.apparmor_restrict_unprivileged_userns = 0" | sudo tee /etc/sysctl.d/99-userns.conf && sudo sysctl --system
  ```

* **ALT Linux** disables the namespaces, so the AppImage stops with
  `cannot unshare: Operation not permitted`. ALT Linux installs `bwrap` setuid root, so the
  scripts run the AppImage under `bwrap` instead and print
  "Unprivileged user namespaces are disabled, so the LibreLane AppImage runs under bwrap".
  Nothing needs to be changed. To start the AppImage by hand as well, enable the namespaces:

  ```bash
  echo "kernel.unprivileged_userns_clone = 1" | sudo tee /etc/sysctl.d/99-userns.conf && sudo sysctl --system
  ```

  Some Debian setups disable the namespaces the same way, and the script prints the same
  command there.

If LibreLane prints `warning: setlocale: cannot change locale (en_US.UTF-8)`, see
[LibreLane's note on it](https://librelane.readthedocs.io/en/latest/installation/appimage_installation/index.html).
Often `export LOCALE_ARCHIVE=/usr/lib/locale/locale-archive` before the script is enough.

## How the scripts find LibreLane

1. If `LIBRELANE_PATH` is set, it is added to `PATH`.
2. If `librelane` is in `PATH`, the scripts run it directly. This is the case inside a Nix shell,
   or inside the AppImage's own shell, which opens when you run the AppImage without arguments.
3. In Git Bash on Windows, the scripts run themselves again in WSL2. On macOS, they print the
   Nix steps.
4. Otherwise, the scripts use the AppImage named by `LIBRELANE_APPIMAGE`, or the newest
   `librelane*<machine>*.AppImage` in your home directory or in `~/Downloads`. If there is
   none, they offer to download it. They run `<AppImage> librelane <arguments>`, or the same
   under `bwrap` when the AppImage cannot start by itself.

To use an AppImage kept elsewhere:

```bash
export LIBRELANE_APPIMAGE=/opt/librelane/librelane-devshell-x86_64.AppImage
```

The details are in [scripts/steps/README.md](../scripts/steps/README.md#librelane).

## The AppImage shell

Run the AppImage without arguments to get a shell with `librelane`, `yosys`, `openroad`,
`klayout`, `magic`, `netgen` and `verilator` in `PATH`:

```bash
~/librelane-devshell-x86_64.AppImage
```

The scripts also work inside this shell. With LibreLane's own example:

```bash
librelane --smoke-test
```

## Preparing computers for a class

The first run needs the Internet to download the AppImage and the PDK. To prepare computers
that will be offline, run one lab once on each computer, or copy the AppImage and the `~/.ciel`
directory from a computer where a run has worked.

## Other installations

LibreLane's [installation guide](https://librelane.readthedocs.io/en/latest/installation/index.html)
also describes Nix, the best option for regular use, and Docker. Any installation that puts the
`librelane` command in `PATH` works with the scripts.

## Known limitations

* The flow reads the sources with slang (`USE_SLANG` in `scripts/asic/asic_config.tcl`), which
  reads the whole SystemVerilog language. It is stricter than the built-in front end of Yosys:
  for example, it rejects an identifier used before its declaration and an index outside a
  vector, such as `gpio [38]` when `asic_top.sv` gives `lab_top` 8 GPIO bits.
* By default, slang puts all the modules into one, and it cannot do it with a connection of
  `inout` ports, such as `gpio` of `lab_top` in `asic_top.sv`
  ([yosys-slang issue #143](https://github.com/povik/yosys-slang/issues/143)). So the flow
  passes slang `--best-effort-hierarchy` (`SLANG_ARGUMENTS` in `scripts/asic/asic_config.tcl`):
  slang keeps the modules, and Yosys puts them into one later in the synthesis. The first
  synthesis checks, those of `pre_synth_chk.rpt` in the synthesis step, come before that and see each
  module on its own.
