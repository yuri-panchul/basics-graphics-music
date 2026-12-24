#!/usr/bin/env python3
"""Run the real ASIC launchers with recording tools; no PDK or GUI required."""
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import tempfile
import time
import unittest


REPO = Path(__file__).resolve().parents[2]
LAB = Path('labs/1_basics/1_01_and_or_not_xor_de_morgan')
SYNTH = '07_synthesize_for_asic.bash'
VIEWERS = {
    '08_visualize_asic_synthesis_results_1.bash': 'OpenInOpenROAD',
    '09_visualize_asic_synthesis_results_2.bash': 'OpenInKLayout',
}
TOOL = '''#!/usr/bin/env python3
import json, os, sys
if sys.argv[1:] == ['true']:
    with open(os.environ['TEST_PROBES'], 'a') as stream:
        stream.write(json.dumps(sys.argv) + '\\n')
    sys.exit(0)
with open(os.environ['TEST_CALLS'], 'a') as stream:
    stream.write(json.dumps({'executable': sys.argv[0], 'args': sys.argv[1:],
                             'cwd': os.getcwd()}) + '\\n')
sys.exit(int(os.environ.get('TEST_EXIT', '0')))
'''

MOUNT_TOOL = '''#!/usr/bin/env python3
import json, os, signal, sys, time
def event(kind):
    with open(os.environ['TEST_EVENTS'], 'a') as stream:
        stream.write(json.dumps(dict(kind=kind, pid=os.getpid())) + '\\n')
if sys.argv[1:] == ['true']:
    print('cannot unshare: Operation not permitted', file=sys.stderr)
    sys.exit(127)
if sys.argv[1:] != ['--appimage-mount']:
    sys.exit(99)
event('mount_started')
def stop(*args):
    event('mount_stopped')
    sys.exit(0)
signal.signal(signal.SIGTERM, stop)
mode = os.environ.get('TEST_MOUNT_MODE', '')
if mode == 'failure':
    print('fixture FUSE failure', flush=True)
    sys.exit(9)
if mode != 'timeout':
    print(os.environ['TEST_MOUNT'], flush=True)
while True:
    time.sleep(1)
'''

BWRAP_TOOL = '''#!/usr/bin/env python3
import json, os, signal, sys, time
args = sys.argv[1:]
entry = args.index('/nix/store/test-entrypoint')
command = args[entry + 1:]
with open(os.environ['TEST_EVENTS'], 'a') as stream:
    stream.write(json.dumps(dict(kind='bwrap', pid=os.getpid(), parent=os.getppid(),
                                args=args, command=command)) + '\\n')
if command == ['true']:
    print('fixture bwrap probe', file=sys.stderr)
    sys.exit(int(os.environ.get('TEST_BWRAP_PROBE_EXIT', '0')))
with open(os.environ['TEST_CALLS'], 'a') as stream:
    stream.write(json.dumps(dict(executable=sys.argv[0], args=command,
                                cwd=os.getcwd())) + '\\n')
if os.environ.get('TEST_BWRAP_WAIT'):
    while True:
        time.sleep(1)
sys.exit(int(os.environ.get('TEST_EXIT', '0')))
'''


class LibreLaneLaunchers(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='librelane-test-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        # No .git directory: the same launchers must work in source archives.
        self.root = self.base / 'checkout with spaces'
        shutil.copytree(REPO / 'scripts', self.root / 'scripts')
        shutil.copytree(REPO / 'labs/common', self.root / 'labs/common')
        shutil.copytree(REPO / LAB, self.root / LAB, ignore=shutil.ignore_patterns('run'))
        self.lab = self.root / LAB
        self.design = self.root / 'librelane_designs' / LAB.name
        self.calls = self.base / 'calls.jsonl'
        self.appimage = self.base / 'tools with spaces' / 'LibreLane;touch SHOULD_NOT_EXIST.AppImage'
        self.tool(self.appimage)
        self.env = dict(os.environ)
        for name in list(self.env):
            if name.startswith('TEST_') or name in ('LIBRELANE_APPIMAGE', 'LIBRELANE_PATH'):
                self.env.pop(name)
        self.probes = self.base / 'probes.jsonl'
        self.events = self.base / 'events.jsonl'
        self.env.update(LIBRELANE_APPIMAGE=str(self.appimage), TEST_CALLS=str(self.calls),
                        TEST_PROBES=str(self.probes), TEST_EVENTS=str(self.events))

    def tool(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(TOOL)
        path.chmod(0o755)

    def launch(self, entry=SYNTH, *args, expected=0):
        self.calls.unlink(missing_ok=True)
        result = subprocess.run(['bash', str(self.lab / entry), *args], cwd=self.lab,
                                env=self.env, input='', text=True, capture_output=True,
                                timeout=20)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        calls = [json.loads(line) for line in self.calls.read_text().splitlines()] if self.calls.exists() else []
        return result, calls

    def use_bwrap(self):
        self.appimage.write_text(MOUNT_TOOL)
        self.mount = self.base / 'mounted image with spaces'
        (self.mount / 'nix').mkdir(parents=True)
        (self.mount / 'entrypoint').symlink_to('/nix/store/test-entrypoint')
        self.bwrap = self.base / 'fake tools' / 'bwrap'
        self.tool(self.bwrap)
        self.bwrap.write_text(BWRAP_TOOL)
        self.mount_logs = self.base / 'mount logs'
        self.mount_logs.mkdir()
        self.env.update(TEST_MOUNT=str(self.mount),
                        TMPDIR=str(self.mount_logs),
                        PATH=str(self.bwrap.parent) + os.pathsep + self.env['PATH'])

    def read_events(self):
        return [json.loads(line) for line in self.events.read_text().splitlines()]

    def assert_mounts_cleaned(self):
        events = self.read_events()
        started = {e['pid'] for e in events if e['kind'] == 'mount_started'}
        stopped = {e['pid'] for e in events if e['kind'] == 'mount_stopped'}
        self.assertTrue(started)
        self.assertEqual(started, stopped)
        self.assertEqual(list(self.mount_logs.iterdir()), [])
        for pid in started:
            with self.assertRaises(ProcessLookupError):
                os.kill(pid, 0)

    def test_bwrap_synthesis_preserves_arguments_and_cleans_both_mounts(self):
        self.use_bwrap()
        tag = 'run with spaces;$(touch SHOULD_NOT_EXIST)'
        result, calls = self.launch(SYNTH, '--run-tag', tag)
        self.assertIn('through bwrap', result.stderr)
        self.assertEqual(calls, [dict(executable=str(self.bwrap), cwd=str(self.design),
                                     args=['librelane', '--flow', 'Classic', '--run-tag', tag,
                                           str(self.design / 'config.tcl')])])
        events = [e for e in self.read_events() if e['kind'] == 'bwrap']
        self.assertEqual(len(events), 2)
        for event in events:
            args = event['args']
            bind = args.index('--ro-bind')
            self.assertEqual(args[bind + 1:bind + 3], [str(self.mount / 'nix'), '/nix'])
            self.assertIn('--die-with-parent', args)
            self.assertIn('--unshare-pid', args)
        self.assertFalse(any(self.root.rglob('SHOULD_NOT_EXIST*')))
        self.assert_mounts_cleaned()

    def test_bwrap_failure_is_not_retried_and_preserves_status(self):
        self.use_bwrap()
        self.env['TEST_EXIT'] = '23'
        result, calls = self.launch(expected=23)
        self.assertEqual(len(calls), 1)
        self.assertNotIn('Done running', result.stdout + result.stderr)
        self.assert_mounts_cleaned()

    def test_bwrap_viewers_use_requested_run(self):
        self.use_bwrap()
        self.launch()
        for entry, flow in VIEWERS.items():
            with self.subTest(viewer=flow):
                _, calls = self.launch(entry, '--run-tag', 'selected run')
                self.assertEqual(calls[0]['args'], ['librelane', '--flow', flow,
                                                   '--run-tag', 'selected run', './config.tcl'])
        self.assert_mounts_cleaned()

    def test_failed_bwrap_probe_reports_both_errors_before_staging(self):
        self.use_bwrap()
        self.env['TEST_BWRAP_PROBE_EXIT'] = '17'
        result, calls = self.launch(expected=1)
        self.assertEqual(calls, [])
        self.assertIn('cannot unshare', result.stderr)
        self.assertIn('fixture bwrap probe', result.stderr)
        self.assertFalse(self.design.exists())
        self.assert_mounts_cleaned()

    def test_failed_mount_is_reported_before_staging(self):
        self.use_bwrap()
        self.env['TEST_MOUNT_MODE'] = 'failure'
        result, calls = self.launch(expected=1)
        self.assertIn('fixture FUSE failure', result.stderr)
        self.assertEqual(calls, [])
        self.assertFalse(self.design.exists())

    def test_mount_timeout_cleans_background_process(self):
        self.use_bwrap()
        self.env['TEST_MOUNT_MODE'] = 'timeout'
        result, calls = self.launch(expected=1)
        self.assertIn('Cannot mount', result.stderr)
        self.assertEqual(calls, [])
        self.assert_mounts_cleaned()

    def test_invalid_entrypoint_cleans_mount(self):
        self.use_bwrap()
        (self.mount / 'entrypoint').unlink()
        (self.mount / 'entrypoint').symlink_to('/wrong/entrypoint')
        result, _ = self.launch(expected=1)
        self.assertIn('Unexpected LibreLane AppImage entrypoint', result.stderr)
        self.assert_mounts_cleaned()

    def test_bwrap_signals_stop_child_and_mount(self):
        self.use_bwrap()
        self.env['TEST_BWRAP_WAIT'] = '1'
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            with self.subTest(signal=sig):
                self.events.unlink(missing_ok=True)
                process = subprocess.Popen(['bash', str(self.lab / SYNTH)], cwd=self.lab,
                                           env=self.env, stdin=subprocess.DEVNULL,
                                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                try:
                    deadline = time.monotonic() + 10
                    child = None
                    while time.monotonic() < deadline:
                        if self.events.exists():
                            child = next((e for e in self.read_events() if e['kind'] == 'bwrap'
                                          and e['command'][0] == 'librelane'), None)
                            if child:
                                break
                        time.sleep(.05)
                    self.assertIsNotNone(child, 'bwrap command did not start')
                    os.kill(child['parent'], sig)
                    output, errors = process.communicate(timeout=10)
                    self.assertEqual(process.returncode, 128 + sig, output + errors)
                    with self.assertRaises(ProcessLookupError):
                        os.kill(child['pid'], 0)
                    self.assert_mounts_cleaned()
                finally:
                    if process.poll() is None:
                        process.kill()
                        process.communicate()

    def test_bwrap_keeps_callers_traps(self):
        self.use_bwrap()
        harness = self.base / '00_setup.source_bash'
        harness.write_text('''set -Eeuo pipefail
info () { printf '%s\\n' "$*" >&2; }
source "$1"
trap ':' EXIT
trap ':' INT TERM HUP
before=$(trap -p)
librelane_run_with_bwrap "$LIBRELANE_APPIMAGE" true
test "$before" = "$(trap -p)"
''')
        result = subprocess.run(['bash', str(harness), str(self.root / 'scripts/steps/00_setup_libre_lane.source_bash')],
                                env=self.env, text=True, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assert_mounts_cleaned()

    def test_unavailable_bwrap_reports_direct_failure(self):
        self.use_bwrap()
        harness = self.base / '00_setup.source_bash'
        harness.write_text('''set -Eeuo pipefail
info () { printf '%s\\n' "$*" >&2; }
is_command_available () { return 1; }
source "$1"
librelane_setup_appimage "$LIBRELANE_APPIMAGE"
''')
        result = subprocess.run(['bash', str(harness), str(self.root / 'scripts/steps/00_setup_libre_lane.source_bash')],
                                env=self.env, text=True, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 1)
        self.assertIn('cannot unshare', result.stderr)
        self.assertIn('bwrap is not installed or is not on PATH', result.stderr)
        self.assertFalse(self.events.exists())

    def test_appimage_synthesis_preserves_arguments_and_working_directory(self):
        tag = 'run with spaces;$(touch SHOULD_NOT_EXIST)'
        _, calls = self.launch(SYNTH, '--run-tag', tag, '--to', 'Checker.NetlistAssignStatements')
        self.assertEqual(len(calls), 1)
        self.assertEqual([json.loads(line) for line in self.probes.read_text().splitlines()],
                         [[str(self.appimage), 'true']])
        self.assertEqual(calls[0], {
            'executable': str(self.appimage), 'cwd': str(self.design),
            'args': ['librelane', '--flow', 'Classic', '--run-tag', tag,
                     '--to', 'Checker.NetlistAssignStatements', str(self.design / 'config.tcl')],
        })
        self.assertFalse(any(self.root.rglob('SHOULD_NOT_EXIST*')))

    def test_explicit_appimage_precedes_native_and_legacy_override(self):
        native = self.base / 'native' / 'librelane'
        self.tool(native)
        self.env['PATH'] = str(native.parent) + os.pathsep + self.env['PATH']
        self.env['LIBRELANE_PATH'] = str(native.parent)
        _, calls = self.launch()
        self.assertEqual(calls[0]['executable'], str(self.appimage))

    def test_native_shell_is_reused(self):
        native = self.base / 'native' / 'librelane'
        self.tool(native)
        del self.env['LIBRELANE_APPIMAGE']
        self.env['PATH'] = str(native.parent) + os.pathsep + self.env['PATH']
        _, calls = self.launch()
        self.assertEqual(calls[0]['executable'], str(native))
        self.assertEqual(calls[0]['args'][:2], ['--flow', 'Classic'])

    def test_legacy_directory_override_precedes_path(self):
        legacy = self.base / 'legacy tools' / 'librelane'
        other = self.base / 'other' / 'librelane'
        self.tool(legacy)
        self.tool(other)
        del self.env['LIBRELANE_APPIMAGE']
        self.env['LIBRELANE_PATH'] = str(legacy.parent)
        self.env['PATH'] = str(other.parent) + os.pathsep + self.env['PATH']
        _, calls = self.launch()
        self.assertEqual(calls[0]['executable'], str(legacy))

    def test_invalid_appimage_fails_without_fallback_or_staging(self):
        native = self.base / 'native' / 'librelane'
        self.tool(native)
        self.env['PATH'] = str(native.parent) + os.pathsep + self.env['PATH']
        for value in ('', str(self.base / 'missing'), str(self.base)):
            with self.subTest(value=value):
                self.env['LIBRELANE_APPIMAGE'] = value
                result, calls = self.launch(expected=1)
                self.assertIn('LIBRELANE_APPIMAGE must name an executable', result.stderr)
                self.assertEqual(calls, [])
                self.assertFalse(self.design.exists())

    def test_non_executable_appimage_is_rejected(self):
        self.appimage.chmod(0o644)
        result, calls = self.launch(expected=1)
        self.assertIn('LIBRELANE_APPIMAGE', result.stderr)
        self.assertEqual(calls, [])

    def test_invalid_legacy_path_is_rejected(self):
        del self.env['LIBRELANE_APPIMAGE']
        for value in ('', str(self.appimage), str(self.base / 'missing')):
            with self.subTest(value=value):
                self.env['LIBRELANE_PATH'] = value
                result, calls = self.launch(expected=1)
                self.assertIn('LIBRELANE_PATH must name a directory', result.stderr)
                self.assertEqual(calls, [])

    def test_synthesis_failure_propagates_without_success_banner(self):
        self.env['TEST_EXIT'] = '23'
        result, calls = self.launch(expected=23)
        self.assertEqual(len(calls), 1)
        self.assertNotIn('Done running', result.stdout + result.stderr)

    def test_staging_failure_prevents_tool_launch(self):
        (self.root / 'labs/common/config.svh').unlink()
        _, calls = self.launch(expected=1)
        self.assertEqual(calls, [])

    def test_staging_handles_unusual_filenames_and_lab_config(self):
        name = "quoted ' header\nwith spaces.svh"
        (self.lab / name).write_text('// fixture\n')
        config = (self.root / 'scripts/asic/config.tcl').read_text() + '\n# lab override\n'
        (self.lab / 'asic_config.tcl').write_text(config)
        self.launch()
        self.assertEqual((self.design / 'src' / name).read_text(), '// fixture\n')
        self.assertEqual((self.design / 'config.tcl').read_text(), config)
        self.assertTrue((self.design / 'src/define_gowin_or_nothing.svh').exists())
        self.assertFalse((self.design / 'src/tb.sv').exists())

    def test_viewers_default_to_last_run(self):
        self.launch()
        for entry, flow in VIEWERS.items():
            with self.subTest(viewer=flow):
                _, calls = self.launch(entry)
                self.assertEqual(calls, [{
                    'executable': str(self.appimage), 'cwd': str(self.design),
                    'args': ['librelane', '--flow', flow, '--last-run', './config.tcl'],
                }])

    def test_viewers_forward_explicit_run_and_state(self):
        self.launch()
        for entry, flow in VIEWERS.items():
            for selection in (['--run-tag', 'old run'], ['--run-tag=old run'], ['--last-run']):
                with self.subTest(viewer=flow, selection=selection):
                    args = [*selection, '--with-initial-state', 'runs/old run/state.json']
                    _, calls = self.launch(entry, *args)
                    self.assertEqual(calls[0]['args'], ['librelane', '--flow', flow, *args, './config.tcl'])

    def test_viewers_explain_missing_configuration(self):
        for entry in VIEWERS:
            with self.subTest(entry=entry):
                result, calls = self.launch(entry, expected=1)
                self.assertIn('Run 07_synthesize_for_asic.bash', result.stderr)
                self.assertEqual(calls, [])

    def test_viewer_failures_propagate(self):
        self.launch()
        self.env['TEST_EXIT'] = '23'
        for entry in VIEWERS:
            with self.subTest(entry=entry):
                _, calls = self.launch(entry, expected=23)
                self.assertEqual(len(calls), 1)

    @unittest.skipUnless(shutil.which('iverilog'), 'Icarus Verilog is not installed')
    def test_basic_staged_sources_elaborate_with_real_icarus(self):
        self.launch()
        stage = self.design / 'src'
        result = subprocess.run(['iverilog', '-g2012', '-s', 'asic_top', '-I', str(stage),
                                 '-o', str(self.base / 'probe.vvp'),
                                 *map(str, sorted(stage.glob('*.sv')))],
                                cwd=stage, text=True, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
