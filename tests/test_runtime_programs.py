"""Which `uremot` and `uremot-webrtc` run on a desk, what starts with them, and what the desk's updater starts.

The scripts run as the base installs them, with their fixed paths pointed into a temporary folder.
"""
from pathlib import Path
import hashlib
import re
import os
import shutil
import signal
import subprocess
import tempfile
import time
import unittest

BASE = Path(__file__).resolve().parents[1] / 'images/base'
ROOTFS = BASE / 'rootfs'
VIRTUALGL_RECIPE = (BASE / 'Dockerfile').read_text()


class Desk:
    """A desk's filesystem in a temporary directory: the versions the desk updater copied, the machine's mailbox, and the
    scripts as the base installs them."""

    def __init__(self, test: unittest.TestCase):
        self.dir = Path(tempfile.mkdtemp(prefix='desk-'))
        test.addCleanup(shutil.rmtree, self.dir, True)
        self.volume = self.dir / 'opt/uremot'
        self.volume.mkdir(parents=True)
        self.lib = self.dir / 'lib/uremot'
        self.wrapper = self.dir / 'bin/uremot'
        self.stream = self.dir / 'bin/uremot-webrtc'
        self.resolver = self.lib / 'runtime'
        self.updater = self.lib / 'updater'
        self.programs = self.lib / 'programs'
        self.programs.mkdir(parents=True)
        self.hook = self.dir / 'bin/uremot-agent'
        self.log = self.dir / 'calls.log'
        self.paths = {
            '/opt/uremot': str(self.volume),
            '/usr/local/lib/uremot': str(self.lib),
            '/usr/local/bin/uremot': str(self.wrapper),
            'sleep 60': 'sleep 0.2',
            'sleep 10': 'sleep 0.2',
            'sleep 5': 'sleep 0.2',
            'sleep 1\n': 'sleep 0.02\n',
            '-k 1 9': '-k 1 1',
        }
        for source, target in (('usr/local/lib/uremot/runtime', self.resolver), ('usr/local/bin/uremot', self.wrapper),
                               ('usr/local/bin/uremot-webrtc', self.stream), ('usr/local/lib/uremot/updater', self.updater),
                               ('usr/local/bin/uremot-agent', self.hook)):
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(self.placed((ROOTFS / source).read_text()))
            target.chmod(0o755)

    def placed(self, script: str) -> str:
        """`script` with its fixed paths in this desk, and its waits short."""
        for real, fake in self.paths.items():
            script = script.replace(real, fake)
        return script

    def uremot(self, path: Path, name: str, agent_start: int = 0, *, native: bool = False, updater: str = 'exit 0'):
        """A fake `uremot` that logs the call and the start's two paths."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'''#!/bin/sh
echo "{name} $*" >> "{self.log}"
case "$*" in
    --version) echo "uremot {name}" ;;
    "agent start --help") exit 0 ;;
    "agent start --native --help"|"agent start --native-codex --help") exit {0 if native else 2} ;;
    "agent start --native"|"agent start --native-codex") exit {agent_start if native else 2} ;;
    "agent start") printf '%s\\n' "PATH=$PATH" "UREMOT_DESK_PATH=$UREMOT_DESK_PATH" >> "{self.log}"; exit {agent_start} ;;
    "desk-updater"*) {updater} ;;
esac
''')
        path.chmod(0o755)
        return path

    def version(self, version: str, agent_start: int = 0, **more):
        """A version the desk updater copied, both programs of it."""
        exe = self.uremot(self.programs / version / 'bin/uremot', version, agent_start, **more)
        self.uremot(exe.with_name('uremot-webrtc'), 'stream ' + version)
        return exe

    def select(self, version: str):
        (self.programs / 'selected').write_text(version + '\n')

    def machine(self, version: str, **more):
        """The version this desk's machine has, and its link names."""
        exe = self.uremot(self.volume / version / 'bin/uremot', 'machine ' + version, **more)
        self.uremot(exe.with_name('uremot-webrtc'), 'machine stream ' + version)
        link = self.volume / 'current'
        link.unlink(missing_ok=True)
        link.symlink_to(version)

    def takes(self, version: str) -> str:
        """What the machine's updater does at a first start: it copies its version and selects it."""
        bin_dir = self.programs / version / 'bin'
        return f'mkdir -p "{bin_dir}"; cp "${{0%/*}}"/* "{bin_dir}"; echo {version} > "{self.programs}/selected"'

    def run(self, script: Path, *args: str, path: str = '/usr/bin:/bin', native: bool = False):
        env = {'PATH': path, 'HOME': str(self.dir),
               # what an older Compute still sets
               'UREMOT_RUNTIME_VERSION': '0.1.0'}
        if native:
            env['UREMOT_AGENT_NATIVE'] = 'true'
        return subprocess.run([str(script), *args], capture_output=True, text=True, env=env, timeout=30)

    def calls(self) -> list[str]:
        return self.log.read_text().splitlines() if self.log.exists() else []


class ResolverTests(unittest.TestCase):
    def resolved(self, desk, *args):
        run = desk.run(desk.resolver, *args)
        self.assertEqual((run.returncode, run.stderr), (0, ''))
        return run.stdout.rstrip('\n')

    def test_both_programs_are_of_the_selected_version(self):
        desk = Desk(self)
        exe = desk.version('1.3.42')
        # what older images read, and what the machine has, names nothing here
        desk.uremot(desk.volume / '0.1.0/bin/uremot', '0.1.0')
        desk.machine('1.3.43')
        both = ((), ('uremot-webrtc',))
        self.assert_none(desk, *both)
        desk.select('1.3.42')
        self.assertEqual([self.resolved(desk, *args) for args in both], [str(exe), str(exe.with_name('uremot-webrtc'))])
        # the wrapper and the stream's launcher run them, arguments and all
        self.assertEqual(desk.run(desk.wrapper, 'var', 'list').returncode, 0)
        self.assertEqual(desk.run(desk.stream).returncode, 0)
        self.assertEqual(desk.calls(), ['1.3.42 var list', 'stream 1.3.42 '])
        # half a version is none, for both programs
        exe.with_name('uremot-webrtc').unlink()
        self.assert_none(desk, *both)

    def assert_none(self, desk, *calls):
        for args in calls:
            run = desk.run(desk.resolver, *args)
            self.assertEqual((run.returncode, run.stdout, run.stderr), (2, '', ''))

    def test_a_selection_that_names_no_version_is_none(self):
        desk = Desk(self)
        desk.version('1.3.42')
        # where a name would lead if it became a path unchecked
        for beside in ('elsewhere', 'programs'):
            desk.version('../' + beside)
        for text in ('', '\n', 'image\n', '../elsewhere\n', '1.3.42/../../elsewhere\n', '..\n', '.\n', '1.3.43\n',
                     ' 1.3.42\n', '1.3.42;id\n'):
            with self.subTest(text=text):
                (desk.programs / 'selected').write_text(text)
                self.assert_none(desk, ())

    def test_the_launchers_of_a_desk_without_a_version_say_so(self):
        desk = Desk(self)
        for launcher in (desk.wrapper, desk.stream):
            run = desk.run(launcher, '--version')
            self.assertEqual(run.returncode, 127)
            self.assertIn('no uremot runtime', run.stderr)

    def test_the_streams_launcher_becomes_the_program(self):
        """The desk updater signals supervisord's process, which must be the program itself."""
        desk = Desk(self)
        stream = desk.version('1.3.42').with_name('uremot-webrtc')
        desk.select('1.3.42')
        stream.write_text('#!/bin/sh\necho $$\n')
        started = subprocess.Popen([str(desk.stream)], stdout=subprocess.PIPE, text=True)
        out, _ = started.communicate(timeout=10)
        self.assertEqual(int(out), started.pid)


class UpdaterLauncherTests(unittest.TestCase):
    def desk(self, **more):
        """A desk that runs 1.3.42 on a machine that has 1.3.43."""
        desk = Desk(self)
        (desk.lib / 'version').write_text('none\n')
        desk.version('1.3.42', **more)
        desk.select('1.3.42')
        desk.machine('1.3.43')
        return desk

    def mailbox(self, desk):
        (desk.volume / 'desk-programs.json').write_text('{}')

    def test_a_first_start_waits_for_the_machines_version_and_takes_it(self):
        desk = Desk(self)
        (desk.lib / 'version').write_text('none\n')
        starting = subprocess.Popen([str(desk.updater), '--at-start'], stdout=subprocess.PIPE, text=True)
        time.sleep(0.5)
        self.assertEqual((starting.poll(), desk.calls()), (None, []))
        # one that is replaced during the copy is tried again
        replaced = desk.dir / 'replaced'
        desk.machine('1.3.43', updater=f'[ -e "{replaced}" ] || {{ touch "{replaced}"; exit 1; }}; ' + desk.takes('1.3.43'))
        out, _ = starting.communicate(timeout=10)
        self.assertEqual(starting.returncode, 0, out)
        self.assertEqual(desk.calls(), ['machine 1.3.43 desk-updater --at-start'] * 2)
        self.assertIn('first start with 1.3.43 ended with an error', out)
        self.assertTrue(desk.run(desk.resolver).stdout.endswith('/1.3.43/bin/uremot\n'))
        # and the next start is a later one
        self.assertEqual(desk.run(desk.updater, '--at-start').returncode, 0)
        self.assertEqual(len(desk.calls()), 2)

    def test_a_first_start_ends_without_a_version_that_runs(self):
        desk = Desk(self)
        (desk.lib / 'version').write_text('none\n')
        self.assertEqual(desk.run(desk.updater, '--at-start').returncode, 1)
        desk.machine('1.3.43', updater='exit 2')
        self.assertEqual(desk.run(desk.updater, '--at-start').returncode, 1)
        self.assertEqual(desk.calls(), ['machine 1.3.43 desk-updater --at-start'] * 3)

    def test_nothing_runs_on_a_desk_that_is_offered_none(self):
        desk = self.desk()
        self.assertEqual(desk.run(desk.updater, '--at-start').returncode, 0)
        waiting = subprocess.Popen([str(desk.updater)], start_new_session=True)
        time.sleep(1)
        self.assertEqual((waiting.poll(), desk.calls()), (None, []))
        # and it is there once the machine offers one
        self.mailbox(desk)
        self.assertEqual(waiting.wait(10), 0)
        self.assertEqual(desk.calls(), ['1.3.42 desk-updater'])

    def test_an_image_that_opted_out_has_no_updater(self):
        desk = self.desk()
        self.mailbox(desk)
        (desk.lib / 'version').unlink()
        for args in ((), ('--at-start',)):
            self.assertEqual(desk.run(desk.updater, *args).returncode, 0)
        self.assertEqual(desk.calls(), [])

    def test_the_selected_versions_updater_runs_but_the_old_ones_judges_a_move(self):
        desk = self.desk()
        self.mailbox(desk)
        desk.version('1.3.43')
        desk.run(desk.updater, '--at-start')
        desk.select('1.3.43')
        (desk.programs / 'trial').write_text('1.3.42\nto 1.3.43\n')
        desk.run(desk.updater)
        # and the machine's one where the desk's root deleted the old
        shutil.rmtree(desk.programs / '1.3.42')
        desk.run(desk.updater)
        self.assertEqual(desk.calls(), ['1.3.42 desk-updater --at-start', '1.3.42 desk-updater',
                                        'machine 1.3.43 desk-updater'])

    def test_the_machines_updater_follows_one_that_does_not_run(self):
        desk = self.desk(updater='exit 134')
        self.mailbox(desk)
        self.assertEqual(desk.run(desk.updater).returncode, 0)
        self.assertEqual(desk.calls(), ['1.3.42 desk-updater', 'machine 1.3.43 desk-updater'])
        # a machine without one, or with one that fails too: tried again later, never in a loop here
        desk.machine('1.3.43', updater='exit 2')
        self.assertEqual(desk.run(desk.updater).returncode, 1)
        (desk.volume / 'current').unlink()
        self.assertEqual(desk.run(desk.updater).returncode, 1)

    def test_the_machines_updater_follows_one_that_hangs_at_a_desk_start(self):
        desk = self.desk()
        self.mailbox(desk)
        hangs = desk.programs / '1.3.42/bin/uremot'
        hangs.write_text(f'#!/bin/sh\necho hangs >> "{desk.log}"\nexec sleep 30\n')
        began = time.monotonic()
        self.assertEqual(desk.run(desk.updater, '--at-start').returncode, 0)
        self.assertLess(time.monotonic() - began, 5)
        self.assertEqual(desk.calls(), ['hangs', 'machine 1.3.43 desk-updater --at-start'])

    def test_a_stop_reaches_the_updater_and_is_waited_for(self):
        desk = self.desk()
        self.mailbox(desk)
        (desk.programs / '1.3.42/bin/uremot').write_text(f"""#!/bin/sh
trap 'sleep 0.5; echo saved >> "{desk.log}"; exit 0' TERM
echo up >> "{desk.log}"
while :; do sleep 0.1; done
""")
        running = subprocess.Popen([str(desk.updater)], start_new_session=True)
        for _ in range(100):
            if desk.calls():
                break
            time.sleep(0.05)
        os.killpg(running.pid, signal.SIGTERM)
        self.assertEqual(running.wait(10), 0)
        self.assertEqual(desk.calls(), ['up', 'saved'])


class HookTests(unittest.TestCase):
    def test_chat_and_terminal_agree_on_first_launch_and_after_an_upgrade(self):
        """Exercise the last steps before supervisord, the real resolver, the updater's launcher and the agent hook."""
        entrypoint = (ROOTFS / 'usr/bin/entrypoint.sh').read_text()
        handoff = entrypoint.split('/usr/bin/clear-runtime-dir "$XDG_RUNTIME_DIR"\n', 1)[1]
        handoff = handoff.split('exec /usr/bin/supervisord ', 1)[0]
        for client, state, override, expected in [
            ('first', 'empty', None, 'native'), ('first', 'pane', None, 'pane'),
            ('new', 'empty', {'UREMOT_AGENT_NATIVE': 'false'}, 'pane'),
            ('new', 'pane', {'UREMOT_AGENT_NATIVE': 'true'}, 'native'),
            ('new', 'empty', {'UREMOT_AGENT_NATIVE_CODEX': 'false'}, 'pane'),
            ('new', 'empty', {'UREMOT_AGENT_NATIVE_CODEX': 'true'}, 'codex'),
            ('old', 'empty', {'UREMOT_AGENT_NATIVE_CODEX': 'true'}, 'refused'),
            ('new', 'empty', None, 'native'), ('new', 'pane', None, 'pane'),
            ('new', 'missing', None, 'native'), ('new', 'partial', None, 'native'),
            ('old', 'pane', None, 'pane'), ('old', 'volume', None, 'refused'),
            ('old', 'local', None, 'refused'), ('old', 'lock', None, 'refused'),
            ('old', 'damaged', None, 'refused'), ('old', 'empty', {'UREMOT_AGENT_NATIVE': 'true'}, 'refused'),
        ]:
            with self.subTest(client=client, state=state, override=override):
                desk = Desk(self)
                (desk.lib / 'version').write_text('none\n')
                env = {'HOME': str(desk.dir), 'USER': 'uremot', 'PATH': '/usr/bin:/bin'}
                if client == 'first':
                    # the boot takes the machine's version, and the hook runs that
                    client = 'machine 1.0.0'
                    desk.machine('1.0.0', native=True, updater=desk.takes('1.0.0'))
                else:
                    desk.version('1.0.0')
                    desk.uremot(desk.programs / '1.0.0/bin/uremot', client, native=client == 'new')
                    desk.select('1.0.0')
                env.update(override or {})
                agent = desk.dir / '.local/share/uremot/agent'
                if state != 'missing':
                    agent.mkdir(parents=True)
                if state == 'pane':
                    (agent / 'start.json').touch()
                elif state == 'partial':
                    (agent / 'work').mkdir()
                elif state in ('volume', 'local', 'lock'):
                    root = desk.dir / '.local/state/uremot/agent' if state == 'local' else agent
                    (root / 'supervise').mkdir(parents=True)
                    (root / 'supervise' / ('native.lock' if state == 'lock' else 'native.json')).touch()
                elif state == 'damaged':
                    (agent / 'supervise').symlink_to('missing')
                # Already running as the owner of the temporary home.
                script = desk.placed(handoff.replace('/usr/sbin/runuser -u "$USER" -- ', ''))
                run = subprocess.run(
                    ['bash', '-ec', script + '\necho "${UREMOT_AGENT_NATIVE-false}"\nexec "$1"', 'boot', str(desk.hook)],
                    env=env, text=True, capture_output=True, timeout=10)
                self.assertEqual(run.returncode, 3 if expected == 'refused' else 0, run.stdout + run.stderr)
                multi = expected != 'pane' and 'UREMOT_AGENT_NATIVE_CODEX' not in env
                self.assertEqual(run.stdout.splitlines()[0], 'true' if multi else 'false')
                starts = [s for s in desk.calls() if 'agent start' in s and '--help' not in s]
                self.assertEqual(starts, {'pane': [client + ' agent start'], 'native': [client + ' agent start --native'],
                                          'codex': [client + ' agent start --native-codex'], 'refused': []}[expected])

    def test_a_boot_without_programs_ends_and_says_what_to_do(self):
        desk = Desk(self)
        (desk.lib / 'version').write_text('none\n')
        boot = (ROOTFS / 'usr/bin/entrypoint.sh').read_text().split('# This image has neither', 1)[1].split('\n', 1)[1]
        boot = desk.placed(boot.replace('exec /usr/bin/supervisord ', 'echo started ')).replace('sleep 1\n', 'sleep 0\n')
        for has, started in ((False, False), (True, True)):
            if has:
                desk.machine('1.3.43', updater=desk.takes('1.3.43'))
            run = subprocess.run(['bash', '-ec', boot], text=True, capture_output=True, timeout=20)
            self.assertEqual((run.returncode, 'started' in run.stdout), (0 if started else 1, started), run.stderr)
            self.assertEqual('Update Uremot on the machine' in run.stdout, not started)

    def test_a_desk_with_no_runtime_stays_a_plain_desktop(self):
        desk = Desk(self)
        run = desk.run(desk.hook)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn('a plain desktop', run.stdout)
        self.assertEqual(desk.calls(), [])

    def test_the_selected_version_starts_the_agent_and_heads_the_harness_path(self):
        desk = Desk(self)
        exe = desk.version('1.3.42')
        desk.select('1.3.42')
        app_path = '/app/toolchain/bin:/usr/bin:/bin'
        run = desk.run(desk.hook, path=app_path)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(desk.calls(), [
            '1.3.42 agent start --help', '1.3.42 agent start',
            f'PATH={exe.parent}:{app_path}', f'UREMOT_DESK_PATH={exe.parent}:{app_path}',
        ])

    def test_a_start_ends_the_hook_with_0_or_3(self):
        # 0 is a desk with no agent spec, 3 a start that refused
        for code in (0, 3):
            desk = Desk(self)
            desk.version('1.3.42', agent_start=code)
            desk.select('1.3.42')
            self.assertEqual(desk.run(desk.hook).returncode, code)
            self.assertEqual(desk.calls().count('1.3.42 agent start'), 1)


class VirtualGLInstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.libs = [self.root / name for name in ('libdlfaker.so', 'libvglfaker.so')]
        for path in self.libs:
            path.write_bytes(b'installed-library-stand-in')
            path.chmod(0o755)
        stub = self.root / 'dpkg'
        stub.write_text('#!/bin/sh\n[ "$*" = "-L virtualgl" ] || exit 9\nprintf \'%s\\n\' "$VGL_TEST_FILES"\n')
        stub.chmod(0o755)

    def run_guard(self, paths=None):
        install = VIRTUALGL_RECIPE.split('# VirtualGL lets a program', 1)[1]
        guard = install.split('    rm -f "virtualgl_${VIRTUALGL_VERSION}_${TARGETARCH:-amd64}.deb"; \\\n', 1)[1]
        guard = guard.split('    apt-get clean -y;', 1)[0]
        # The previous guard hard-coded /usr/lib; redirect that path in the red
        # control too. The package inventory and file modes are the test inputs.
        guard = guard.replace('/usr/lib/', str(self.root) + '/')
        env = os.environ | {'PATH': str(self.root) + ':' + os.environ['PATH'],
                            'VGL_TEST_FILES': '\n'.join(map(str, self.libs if paths is None else paths))}
        return subprocess.run(['sh', '-ec', guard + '\n:'], env=env, capture_output=True).returncode

    def test_both_regular_non_setuid_fakers_pass(self):
        self.assertEqual(self.run_guard(), 0)

    def test_each_setuid_faker_refuses(self):
        for path in self.libs:
            path.chmod(0o4755)
            self.assertNotEqual(self.run_guard(), 0)
            path.chmod(0o755)

    def test_missing_unlisted_and_duplicate_fakers_refuse(self):
        for path in self.libs:
            path.unlink()
            self.assertNotEqual(self.run_guard(), 0)
            path.mkdir()
            self.assertNotEqual(self.run_guard(), 0)
            path.rmdir()
            path.write_bytes(b'library'); path.chmod(0o755)
            self.assertNotEqual(self.run_guard([p for p in self.libs if p != path]), 0)
        duplicate = self.root / 'other' / self.libs[0].name
        duplicate.parent.mkdir(); duplicate.write_bytes(b'library'); duplicate.chmod(0o755)
        self.assertNotEqual(self.run_guard(self.libs + [duplicate]), 0)

    def run_download(self, arch='amd64', version='3.1.4', tampered=False):
        install = VIRTUALGL_RECIPE.split('# VirtualGL lets a program', 1)[1]
        commands = install.split('    apt-get install -y', 1)[0]
        commands = commands.split('    apt-get update; \\\n', 1)[1]
        # Exercise the actual download/checksum shell with a tiny package stand-in.
        # Actual upstream pins are independently checked against retained packages.
        expected = hashlib.sha256(b'package fixture').hexdigest()
        commands = re.sub(r'virtualgl_sha=[0-9a-f]{64}', 'virtualgl_sha=' + expected, commands)
        stub = self.root / 'wget'
        stub.write_text('#!/bin/sh\nprintf \'%s\' "$VGL_TEST_BYTES" > "${1##*/}"\n')
        stub.chmod(0o755)
        env = os.environ | {'PATH': str(self.root) + ':' + os.environ['PATH'],
                            'TARGETARCH': arch, 'VIRTUALGL_VERSION': version,
                            'VGL_TEST_BYTES': 'changed bytes' if tampered else 'package fixture'}
        return subprocess.run(['sh', '-ec', commands + '\n:'], cwd=self.root, env=env,
                              capture_output=True).returncode

    def test_download_bytes_must_match_the_pin_for_each_architecture(self):
        for arch in ('amd64', 'arm64'):
            self.assertEqual(self.run_download(arch), 0)
            self.assertNotEqual(self.run_download(arch, tampered=True), 0)

    def test_unpinned_architecture_or_version_refuses_before_download(self):
        self.assertNotEqual(self.run_download('other'), 0)
        self.assertNotEqual(self.run_download(version='3.1.5'), 0)
        self.assertFalse(list(self.root.glob('*.deb')))


if __name__ == '__main__':
    unittest.main()
