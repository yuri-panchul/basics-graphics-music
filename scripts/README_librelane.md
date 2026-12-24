# ASIC synthesis with the LibreLane AppImage

Run the lab's ASIC scripts from an ordinary Bash terminal. Each script starts
the LibreLane AppImage with its command, waits for it to finish, and returns
its exit status. You do not need to open an AppImage shell first.

## Install once

Use Linux, or a Linux environment such as WSL on Windows. Download
`librelane-devshell-x86_64.AppImage` for x86-64 or
`librelane-devshell-aarch64.AppImage` for ARM64 from the
[LibreLane 3.0.17 release](https://github.com/librelane/librelane/releases/tag/3.0.17).
This is the release whose command interface was reviewed for these scripts;
the scripts do not enforce its version or download/update the image themselves.
See the [official Linux prerequisites](https://librelane.readthedocs.io/en/stable/installation/appimage_installation/installation_linux.html).

Leave the file in `~/Downloads` or move it to your home directory, keeping its
original filename. Give it execution permission, for example:

```bash
chmod +x "$HOME/Downloads/librelane-devshell-$(uname -m).AppImage"
```

For an image in another location, set its **absolute filename**:

```bash
export LIBRELANE_APPIMAGE="/absolute/path/to/librelane-devshell-x86_64.AppImage"
```

Set this in the terminal where you run the labs, or in your Bash startup file
if you want it for future terminals. A path containing spaces must be quoted.
`LIBRELANE_APPIMAGE` names a file; the older `LIBRELANE_PATH` names a directory
containing a native `librelane` executable.

An optional check of **direct** AppImage startup can run without entering a shell:

```bash
"$LIBRELANE_APPIMAGE" librelane --version
"$LIBRELANE_APPIMAGE" librelane --smoke-test
```

These examples assume you set `LIBRELANE_APPIMAGE` above; otherwise substitute
the downloaded image's filename. They bypass BGM's automatic `bwrap` fallback;
if direct startup is refused, use the lab scripts below. The smoke test exercises the real tool flow
and may need network access and PDK storage. A full lab run also needs the PDK
selected by LibreLane; see [PDK management](https://librelane.readthedocs.io/en/stable/usage/about_pdks.html).

## Run a lab

Starting at the repository root:

```bash
cd labs/1_basics/1_06_binary_counter
./07_synthesize_for_asic.bash --run-tag first-layout
./08_visualize_asic_synthesis_results_1.bash --run-tag first-layout
./09_visualize_asic_synthesis_results_2.bash --run-tag first-layout
```

Step 07 runs the full `Classic` flow by default. Step 08 opens OpenROAD;
step 09 opens KLayout. Each viewer waits until its application closes.
Without `--run-tag`, synthesis uses LibreLane's generated run name and viewers
use `--last-run`. Viewer scripts need a graphical Linux session and an
existing run with the appropriate layout state.

The binary counter is a complete sequential example. The default
`1_01_and_or_not_xor_de_morgan` exercise drives only `led[1:0]`; its remaining
six LEDs fail Yosys's undriven-output check with the eight-LED ASIC wrapper.
Complete that exercise or explicitly drive its unused outputs before asking
LibreLane to implement it. The launcher preserves that failure.

All three scripts forward extra arguments to LibreLane. For a shorter
synthesis checkpoint:

```bash
./07_synthesize_for_asic.bash --run-tag synthesis-only \
    --to Checker.NetlistAssignStatements
```

That checkpoint does not create a placed/routed layout. Use a full flow before
the usual layout-viewer commands. To open an intermediate saved state, pass
`--with-initial-state /absolute/path/to/state_out.json` to step 08 or 09 along
with the run tag. The state must contain the database needed by that viewer.
Relative paths in forwarded options are resolved from the staged design
directory, so absolute filenames are simplest.

Sources and configuration are staged at
`<repository>/librelane_designs/<lab-directory-name>/`; run outputs are under
its `runs/<run-tag>/` directory. Running step 07 again refreshes staged sources
and Tcl files but retains previous run directories. Use distinct run tags
when comparing results. A lab's `asic_config.tcl`, when present, replaces the
shared `config.tcl`.

To resume an interrupted run, keep its sources and configuration unchanged
and pass the next step and the last completed `state_out.json`. For example,
after Magic DRC completes and KLayout DRC is interrupted:

```bash
./07_synthesize_for_asic.bash --run-tag first-layout --from KLayout.DRC \
    --with-initial-state /absolute/path/to/runs/first-layout/64-magic-drc/state_out.json
```

Use the actual step-directory name in your run; numbering can differ. Reuse
the original PDK options. Step 07 refreshes staging, so changing lab RTL or
configuration requires a new run instead of resuming an old saved state.

## Runtime selection and implementation

The selection order is:

1. Explicit `LIBRELANE_APPIMAGE` executable filename.
2. Native `librelane` in the explicit `LIBRELANE_PATH` directory.
3. `librelane` already on `PATH`, including an active Nix/AppImage shell.
4. `~/librelane-devshell-$(uname -m).AppImage`, then the same name in
   `~/Downloads`.

An explicitly set but empty, missing, or nonexecutable override is an error.
Use `unset LIBRELANE_APPIMAGE LIBRELANE_PATH` to return to automatic discovery.
If a native `librelane` is on `PATH` and you want the AppImage instead, set
`LIBRELANE_APPIMAGE` explicitly. Runtime selection applies only to ASIC scripts.

`steps/00_setup_libre_lane.source_bash` owns runtime discovery,
`run_librelane`, `synthesize_for_asic_librelane`, and viewer dispatch.
`steps/07_synthesize_for_asic.source_bash` sources common setup and calls
`synthesize_for_asic_librelane "$@"`. Both viewer steps use the same runtime.
When direct AppImage startup works, the executed command has this shape:

```text
/absolute/path/to/LibreLane.AppImage librelane --flow Classic ... config.tcl
```

The shell passes an argument array directly, preserving spaces and literal
characters. It does not send commands through an interactive shell or `eval`.
LibreLane's [3.0.17 AppImage CI smoke test](https://github.com/librelane/librelane/blob/64ef80802d3d189b476636d2a6b17888c03304ee/.github/workflows/ci.yml#L367)
uses this same command-passing interface. The caller's environment, including
PDK and display settings, is inherited by the image.

### Automatic `bwrap` fallback

Setup first runs `AppImage true` to check the environment. If that fails, it
checks `bwrap` on `PATH` and probes the same image through it. A working
fallback prints `Using LibreLane AppImage through bwrap`. This applies to
synthesis and both viewers. Runtime selection happens before staging;
a failed synthesis is returned to the caller without an automatic retry.

The fallback mounts the image with `--appimage-mount`, binds its `nix`
directory read-only at `/nix`, and calls its `/nix/store/...` entrypoint with
the original argument array and working directory. Host directories remain
available for designs, PDK caches and graphical display sockets. This provides
the tool environment; it does not isolate the tools from the user's files.

FUSE must work, and the installed `bwrap` must have permission to create the
required namespaces. On this ALT Linux host, the distribution's existing
root-owned setuid `bwrap` works even with unprivileged user namespaces disabled.
That is a host-specific capability; a non-setuid build on another restricted
host may fail too. The launcher changes no sysctls, permissions or packages.
If both routes fail, it prints the direct and fallback diagnostics.

Each probe/run owns its mount in a subshell. Exit, Ctrl-C, termination and
hangup trigger cleanup; a mount that never becomes ready times out after
about ten seconds. `bwrap` uses a private PID namespace and
`--die-with-parent`, and the launcher stops its child before releasing the
mount. Caller traps stay intact. Ordinary command failures retain their
exit code; handled INT, TERM and HUP use 130, 143 and 129 respectively.

Source preparation runs on the host before LibreLane starts. CPU labs still
need the repository's existing host-side RARS/Java or RISC-V software tools.
The AppImage does not install those lab-specific dependencies.

## Troubleshooting and validation limits

- `LIBRELANE_APPIMAGE must name an executable AppImage file`: check the
  absolute filename and execution permission. Do not put extra command
  arguments in the variable.
- `Cannot find a LibreLane runtime`: install the image in a searched location
  or set the explicit filename above.
- A FUSE mount/device error happens before LibreLane starts. Check FUSE support
  in the host or container where you launch the image.
- `cannot unshare: Operation not permitted` or a `uid_map` error means the
  AppImage's namespace setup was refused. Consult the
  [upstream namespace troubleshooting](https://librelane.readthedocs.io/en/stable/installation/appimage_installation/installation_linux.html#troubleshooting)
  and the host/container policy if automatic `bwrap` startup also fails.
  The scripts do not change system security settings.
- A missing staged configuration means step 07 has not prepared this lab yet.
  A missing run or layout state is subsequently diagnosed by LibreLane. A
  failed flow's exit status is preserved and no success message is printed.

### Simply Linux / ALT Linux: `cannot unshare`

On 5 December 2026, a check outside Codex's sandbox reproduced this failure on
Simply Linux 10.4, kernel `6.1.182-un-def-alt1`. The host reported:

```text
kernel.unprivileged_userns_clone = 0
kernel.userns_restrict = 1
user.max_user_namespaces = 46961
```

Both of the first two settings restrict unprivileged user namespaces. The
ordinary-user probe `unshare --user --map-root-user true` failed with
`Operation not permitted`, and the AppImage's `librelane --version` command
failed identically. `/dev/fuse` exists on the real host; the earlier missing
FUSE device was a separate sandbox limitation. The Ubuntu AppArmor sysctl
mentioned in upstream troubleshooting is absent on this host.

**Update, 13 December 2026:** Claude's checkout implements another route:
after direct AppImage startup fails, it mounts the image with
`--appimage-mount` and invokes the image's entrypoint through `bwrap`, binding
the mounted `nix` directory at `/nix`. On this host `/usr/bin/bwrap` is owned by
`root:root` and has mode `4511` (setuid). Its existing privileges allow it to
create the required mount environment while the unprivileged-user namespace
restrictions remain enabled.

An outside-sandbox test of Claude's actual `librelane_setup` and
`run_librelane --version` selected `bwrap`, exited successfully, and printed
`LibreLane v3.0.17` with the two restrictive sysctls unchanged. This version
check did not establish a successful synthesis or viewer run. On 24 December,
the `codex_libre_lane` launcher gained its own probed fallback, including mount
cleanup and signal handling. The global sysctl changes below are an optional
administrator remedy for direct AppImage execution; the working fallback
does not require them.

For direct AppImage execution, an administrator can temporarily enable user
namespaces with:

```bash
sudo sysctl -w kernel.userns_restrict=0
sudo sysctl -w kernel.unprivileged_userns_clone=1
```

These are host-wide security-policy changes for all users, lasting until
reboot or another change. The BGM scripts do not apply them. The settings and
their enabling values are also documented in the
[glibc container-test diagnostics](https://sources.debian.org/src/glibc/2.31-9/support/test-container.c/).

Then check the runtime as the ordinary user:

```bash
unshare --user --map-root-user true
"$HOME/librelane-devshell-x86_64.AppImage" librelane --version
```

If both succeed, retry `./07_synthesize_for_asic.bash` in the lab directory.
Only the sysctl commands need administrator privileges. If either check
still fails, retain that output for the next diagnosis. These changes address
the namespace gate; they do not establish a successful physical flow.

To restore the observed restrictions without rebooting:

```bash
sudo sysctl -w kernel.userns_restrict=1
sudo sysctl -w kernel.unprivileged_userns_clone=0
```

No host settings were changed. The proposed sysctl enablement and direct
AppImage execution after that change remain untested. Evidence is saved beside
the support review as `namespace_diagnosis_20261205.json` and
`bwrap_comparison_20261213.json`.

Run the wrapper regression tests without a PDK or GUI:

```bash
python3 -B scripts/tests/test_librelane.py
```

They execute the actual lab launchers with recording AppImage/native commands
and cover argument boundaries, runtime precedence, source archives and paths
with spaces, staging, failures, and viewer run selection. Fallback tests also
cover probe/mount failures, timeout, argument forwarding, exit status,
termination cleanup and preservation of caller traps. If Icarus Verilog is
installed, they also elaborate the real basic lab's staged sources. These
checks exercise wrapper behavior; real PDK-backed validation is recorded
separately in the support review.

### Recorded real-flow validation — 24 December 2026

The `1_06_binary_counter` lab completed Classic with the new fallback on this
host, using LibreLane 3.0.17, Sky130A / `sky130_fd_sc_hd`, and PDK revision
`8afc8346a57fe1ab7934ba5a6056ea8b43078e71`. The original RTL and ASIC
configuration were retained: a 14 ns clock constraint and 1000 × 1000 µm die.
The run tag is `codex-bwrap-20261224`.

- Synthesis retained 134 cells, including all 26 counter flip-flops.
- Routing, Magic DRC, KLayout DRC, LVS, antenna and GDS comparison checks passed.
- Setup and hold violation counts were zero; worst slacks were 8.313753 ns
  and 0.108730 ns respectively.
- Both shipped viewer scripts opened the same completed state and exited 0
  after their windows were closed.
- The 25 launcher regression tests passed, including INT/TERM/HUP cleanup.

The initial foreground command session was terminated after about twenty
minutes. The same run was resumed from `KLayout.DRC` using
`64-magic-drc/state_out.json`; the remaining flow completed in 559.47 seconds.
The final state is `77-misc-reportmanufacturability/state_out.json`; exported
views are in `final/`. No design checks were disabled to complete the run.

This is validation of one lab and this runtime/PDK combination. The existing
configuration permits lint warnings, and this run reported 464, together with
one max-fanout violation and 13 disconnected pins (zero critical).
The existing wrapper and clock-policy questions still need review. Tool
versions, commands, logs, metrics, artifact hashes and viewer screenshots are
saved in
[`bwrap_validation_20261224`](../misc/ai_sessions/20261120_libre_lane_support/codex/bwrap_validation_20261224/README.md).

The basic lab's required neutral ASIC header is now staged. The wider source
manifest, multi-program ROM, wrapper-interface, and timing findings in the
[support review](../misc/ai_sessions/20261120_libre_lane_support/codex/libre_lane_support_review.html)
still need separate work; the presence of an ASIC launcher does not certify
every lab for physical implementation.
