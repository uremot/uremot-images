"""What root runs when a desk starts belongs to root alone, in every image.

A restart keeps the container's files, so whoever can write a file that root runs controls the next start.
"""
from importlib.machinery import SourceFileLoader
import importlib.util
import os
from pathlib import Path
import shlex
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
ROOTFS = REPO / 'images/base/rootfs'
CHECK = ROOTFS / 'usr/local/lib/uremot/check-boot-paths'
DESK_PATH_PROFILE = ROOTFS / 'etc/profile.d/uremot-desk-path.sh'
BASE = REPO / 'images/base/Dockerfile'
DOCKERFILES = sorted((REPO / 'images').glob('*/Dockerfile'))
INSTALLED = '/usr/local/lib/uremot/check-boot-paths'


def final_stage(dockerfile):
    """The final stage's instructions, continuation lines joined, comments dropped."""
    instructions, current = [], ''
    for line in dockerfile.read_text().splitlines():
        stripped = line.strip()
        if not current and (not stripped or stripped.startswith('#')):
            continue
        if current and stripped.startswith('#'):
            continue
        current += ' ' + stripped.rstrip('\\').strip()
        if not stripped.endswith('\\'):
            instructions.append(current.strip())
            current = ''
    starts = [i for i, instruction in enumerate(instructions) if instruction.split()[0].upper() == 'FROM']
    return instructions[starts[-1] + 1:] if starts else instructions


def copies(dockerfile):
    """(flags, sources, destination) for each context COPY/ADD of the final stage."""
    found = []
    for instruction in final_stage(dockerfile):
        words = shlex.split(instruction)
        if words[0].upper() not in ('COPY', 'ADD'):
            continue
        flags = [word for word in words[1:] if word.startswith('--')]
        paths = [word for word in words[1:] if not word.startswith('--')]
        if not any(flag.startswith('--from=') for flag in flags):
            found.append((flags, paths[:-1], paths[-1]))
    return found


def load_check():
    sys.dont_write_bytecode = True  # no cache file among the image's files
    spec = importlib.util.spec_from_loader('check_boot_paths', SourceFileLoader('check_boot_paths', str(CHECK)))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DockerfileTests(unittest.TestCase):
    def test_every_copy_names_its_owner(self):
        for dockerfile in DOCKERFILES:
            for flags, _, destination in copies(dockerfile):
                with self.subTest(image=dockerfile.parent.name, destination=destination):
                    owner = 'uremot:uremot' if destination == '/home/uremot/' else 'root:root'
                    self.assertEqual(flags, ['--chown=' + owner])

    def test_programs_are_executable_and_settings_are_not(self):
        programs = ('usr/bin/', 'usr/local/bin/', 'usr/local/lib/uremot/')
        for folder in (*REPO.glob('images/*/rootfs'), *REPO.glob('images/*/home'), *REPO.glob('shared/*')):
            for path in folder.rglob('*'):
                if path.is_file():
                    name = str(path.relative_to(folder))
                    with self.subTest(path=str(path.relative_to(REPO))):
                        self.assertEqual(os.access(path, os.X_OK), name.startswith(programs))

    def test_root_runs_its_boot_with_its_own_path_and_the_desk_programs_get_theirs(self):
        # supervisord hands its PATH to every program, so root's is fixed before it starts.
        entrypoint = (ROOTFS / 'usr/bin/entrypoint.sh').read_text()
        startup = entrypoint[entrypoint.index('# Container startup mode'):]
        pinned = 'export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin\n'
        self.assertLess(startup.index('export UREMOT_DESK_PATH="${UREMOT_DESK_PATH:-$PATH}"\n'), startup.index(pinned))
        self.assertLess(startup.index(pinned), startup.index('/usr/bin/open-devices '))
        for script in ('usr/bin/clear-runtime-dir', 'usr/bin/clear-x-display', 'usr/local/lib/uremot/updater'):
            lines = (ROOTFS / script).read_text().splitlines()
            first = next(line for line in lines[1:] if line and not line.startswith('#'))
            self.assertTrue(first.startswith('PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'), script)
        healthcheck = ' '.join(i for i in final_stage(BASE) if i.startswith('HEALTHCHECK'))
        self.assertIn('PATH=/usr/sbin:/usr/bin:/sbin:/bin /usr/bin/supervisorctl', healthcheck)
        self.assertIn('| /usr/bin/grep -q RUNNING', healthcheck)
        confs = [ROOTFS / 'etc/uremot/supervisord.conf', *REPO.glob('*/*/rootfs/etc/uremot/supervisord/*.conf'),
                 *REPO.glob('shared/*/etc/uremot/supervisord/*.conf')]
        self.assertGreater(len(confs), 8)
        for conf in confs:
            for block in conf.read_text().split('\n['):
                if 'user=%(ENV_USER)s' in block:
                    with self.subTest(conf=conf.name, program=block.split(']')[0]):
                        self.assertIn('PATH="%(ENV_UREMOT_DESK_PATH)s"', block)

    def test_every_image_ends_its_filesystem_changes_with_the_boot_path_check(self):
        for dockerfile in DOCKERFILES:
            with self.subTest(image=dockerfile.parent.name):
                changes = [i for i in final_stage(dockerfile) if i.split()[0].upper() in ('COPY', 'ADD', 'RUN')]
                self.assertEqual(changes[-1], 'RUN ' + INSTALLED)

    def test_an_image_lists_its_packages_after_the_last_one(self):
        for dockerfile in DOCKERFILES:
            with self.subTest(image=dockerfile.parent.name):
                steps = final_stage(dockerfile)
                installs = [n for n, step in enumerate(steps) if 'apt-get install' in step]
                lists = [n for n, step in enumerate(steps) if step == 'RUN /usr/local/lib/uremot/list-packages']
                self.assertTrue(not installs or lists and lists[-1] > installs[-1])


class LoginPathTests(unittest.TestCase):
    def test_login_restores_only_the_unprivileged_desks_path(self):
        # Model Debian's PATH reset and substitute only the absolute uid
        # command, so an unprivileged test worker can exercise root too.
        system_path = '/usr/bin:/bin'
        desk_path = '/runtime/bin:/app/toolchain/bin:/usr/bin:/bin'
        with tempfile.TemporaryDirectory() as directory:
            identity = Path(directory) / 'id'
            identity.write_text('#!/bin/sh\nprintf "%s\\n" "$TEST_UID"\n')
            identity.chmod(0o755)
            profile = Path(directory) / 'profile.sh'
            profile.write_text(DESK_PATH_PROFILE.read_text().replace('/usr/bin/id', shlex.quote(str(identity))))
            for uid, configured, expected in (('1000', desk_path, desk_path),
                                              ('0', desk_path, system_path),
                                              ('1000', '', system_path)):
                with self.subTest(uid=uid, configured=configured):
                    result = subprocess.run(
                        ['/bin/sh', '-c', '. "$1"; /bin/sh -c \'printf "%s" "$PATH"\'',
                         'profile', str(profile)],
                        env={'PATH': system_path, 'UREMOT_DESK_PATH': configured, 'TEST_UID': uid},
                        capture_output=True, text=True, check=True, timeout=5,
                    )
                    self.assertEqual(result.stdout, expected)


class CheckTests(unittest.TestCase):
    """The build-time check on a fixture tree: `root` is this test's uid, the desk is another one."""

    def setUp(self):
        self.check = load_check()
        self.root = Path(tempfile.mkdtemp(prefix='boot-paths-'))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.owner = os.getuid()
        self.desk = self.owner + 4242
        for directory in ('usr/bin', 'usr/local', 'etc/uremot/supervisord', 'home/uremot', 'var/lib/uremot', 'tmp',
                          'usr/local/lib/uremot/programs'):
            (self.root / directory).mkdir(parents=True)
        for path in (self.root, *self.root.rglob('*')):path.chmod(0o755)
        (self.root / 'tmp').chmod(0o1777)
        self.write('usr/bin/entrypoint.sh', '#!/usr/bin/bash\nexec /usr/bin/supervisord -c /etc/uremot/supervisord.conf\n', 0o755)
        self.write('usr/bin/clear-runtime-dir', '#!/usr/bin/bash\n', 0o755)
        self.write('usr/bin/clear-x-display', '#!/usr/bin/bash\n', 0o755)
        self.write('usr/bin/dbus', '#!/usr/bin/sh\n', 0o755)
        self.write('usr/bin/bash', '', 0o755);self.write('usr/bin/sh', '', 0o755);self.write('usr/bin/python3', '', 0o755)
        for name in ('updater', 'runtime'):self.write('usr/local/lib/uremot/' + name, '#!/usr/bin/sh\n', 0o755)
        self.write('usr/bin/supervisord', '#!/usr/bin/python3\n', 0o755)
        self.write('usr/bin/supervisorctl', '#!/usr/bin/python3\n', 0o755)
        self.write('etc/uremot/supervisord.conf', '[supervisord]\nuser=root\n[include]\nfiles=/etc/uremot/supervisord/*.conf\n'
                   '[program:x-server]\ncommand=/usr/bin/X :1\nuser=%(ENV_USER)s\n', 0o644)
        self.write('etc/uremot/supervisord/dbus.conf', '[program:dbus]\ncommand=/usr/bin/dbus\nuser=root\n', 0o644)

    def write(self, relative, text, mode):
        path = self.root / relative;path.write_text(text);path.chmod(mode)
        return path

    def violations(self, environ=None):
        return self.check.violations(self.root, desk_uid=self.desk, desk_gids={self.desk}, root_uid=self.owner,
                                     desk_home='/home/uremot', environ=environ)

    def test_a_root_owned_read_only_boot_passes(self):
        self.assertEqual(self.violations(), [])

    def test_the_version_the_desk_updater_goes_by_is_roots_when_the_image_names_one(self):
        path = self.write('usr/local/lib/uremot/version', 'none\n', 0o664)
        found = [{'path': '/usr/local/lib/uremot/version', 'reason': 'writable by group or others'}]
        self.assertEqual(self.violations(), found)
        path.chmod(0o644)
        self.assertEqual(self.violations(), [])

    def test_root_must_own_the_desk_login_profile_when_installed(self):
        (self.root / 'etc/profile.d').mkdir()
        (self.root / 'etc/profile.d').chmod(0o755)
        self.write('usr/bin/id', '', 0o755)
        path = self.write('etc/profile.d/uremot-desk-path.sh', '', 0o644)
        self.assertEqual(self.violations(), [])
        path.chmod(0o664)
        self.assertEqual(
            self.violations(),
            [{'path': '/etc/profile.d/uremot-desk-path.sh', 'reason': 'writable by group or others'}],
        )

    def test_root_run_paths_writable_by_group_or_others_fail(self):
        for relative, mode in (('usr/bin/entrypoint.sh', 0o775), ('etc/uremot/supervisord.conf', 0o664),
                               ('usr/bin/supervisorctl', 0o775), ('usr/local/lib/uremot/programs', 0o775),
                               ('etc/uremot/supervisord', 0o777), ('usr/bin/dbus', 0o757), ('usr/bin', 0o775)):
            with self.subTest(relative):
                path = self.root / relative;before = stat.S_IMODE(path.stat().st_mode);path.chmod(mode)
                try:self.assertIn('/' + relative, [v['path'] for v in self.violations()])
                finally:path.chmod(before)

    def test_what_a_root_program_runs_and_its_interpreter_are_root_run_paths(self):
        self.write('usr/local/helper', '#!/usr/bin/perl\n', 0o755);self.write('usr/bin/perl', '', 0o775)
        self.write('etc/uremot/supervisord/extra.conf', '[program:extra]\ncommand=/usr/local/helper --flag\n', 0o644)
        self.assertEqual({v['path'] for v in self.violations()}, {'/usr/bin/perl'})
        (self.root / 'usr/bin/perl').chmod(0o755)
        self.write('etc/uremot/supervisord/extra.conf', '[program:extra]\ncommand=/usr/local/helper\nuser=%(ENV_USER)s\n', 0o644)
        self.assertNotIn('/usr/local/helper', self.check.root_run_paths(self.root))

    def test_a_symlinked_root_run_path_is_checked_where_it_resolves(self):
        target = self.write('usr/bin/real-dbus', '#!/usr/bin/sh\n', 0o775)
        (self.root / 'usr/bin/dbus').unlink(); (self.root / 'usr/bin/dbus').symlink_to('real-dbus')
        self.assertIn('/usr/bin/real-dbus', [v['path'] for v in self.violations()])
        target.chmod(0o755)
        self.assertEqual(self.violations(), [])

    def test_anything_the_desk_owns_outside_its_own_places_fails_the_sweep(self):
        # The fixture cannot chown to another uid, so the desk is this test's uid here and root is uid 0.
        found = self.check.violations(self.root, desk_uid=self.owner, desk_gids=set(), root_uid=0,
                                      desk_home='/home/uremot', sweep_only=True)
        paths = {v['path'] for v in found}
        self.assertIn('/usr/bin/dbus', paths);self.assertIn('/etc/uremot/supervisord.conf', paths)
        self.assertFalse({p for p in paths if p.startswith(('/home/uremot', '/var/lib/uremot', '/tmp'))})

    def test_root_run_paths_owned_by_anyone_but_root_fail(self):
        # The fixture cannot chown, so root is taken to be a uid that owns nothing here.
        found = self.check.violations(self.root, desk_uid=self.desk, desk_gids={self.desk}, root_uid=self.owner + 1,
                                      desk_home='/home/uremot')
        reasons = {v['path']: v['reason'] for v in found}
        for path in ('/usr/bin/entrypoint.sh', '/etc/uremot/supervisord/dbus.conf', '/usr/bin/supervisord', '/usr/bin'):
            self.assertEqual(reasons.get(path), 'not owned by root')

    def test_a_file_outside_the_boot_path_that_a_desk_group_can_write_fails_the_sweep(self):
        other = self.write('etc/motd', 'hello\n', 0o664)
        found = self.check.violations(self.root, desk_uid=self.desk, desk_gids={other.stat().st_gid},
                                      root_uid=self.owner, desk_home='/home/uremot')
        self.assertEqual(found, [{'path': '/etc/motd', 'reason': 'writable by a desk user group'}])
        other.chmod(0o644)
        self.assertEqual(self.check.violations(self.root, desk_uid=self.desk, desk_gids={other.stat().st_gid},
                                               root_uid=self.owner, desk_home='/home/uremot'), [])

    def test_a_path_or_loader_entry_root_inherits_must_be_roots_alone(self):
        # S2301-1: root's `docker exec` and the healthcheck run with the image's PATH.
        (self.root / 'home/uremot/.cargo/bin').mkdir(parents=True)
        (self.root / 'home/uremot/.cargo/bin').chmod(0o777)
        self.write('home/uremot/preload.so', '', 0o666)
        self.write('home/uremot/.bashenv', '', 0o666)
        cases = {'desk directory first on PATH': ({'PATH': '/home/uremot/.cargo/bin:/usr/bin'}, '/home/uremot/.cargo/bin'),
                 'relative PATH entry': ({'PATH': '.:/usr/bin'}, "PATH entry '.'"),
                 'writable preload': ({'LD_PRELOAD': '/usr/bin/sh /home/uremot/preload.so'}, '/home/uremot/preload.so'),
                 'writable library directory': ({'LD_LIBRARY_PATH': '/usr/lib:/home/uremot/.cargo/bin'},
                                                '/home/uremot/.cargo/bin'),
                 'writable BASH_ENV': ({'BASH_ENV': '/home/uremot/.bashenv'}, '/home/uremot/.bashenv')}
        for label, (environ, path) in cases.items():
            with self.subTest(label):
                self.assertIn(path, [v['path'] for v in self.violations(environ)])
        # An entry that does not exist is safe while the directory above it is root's alone.
        self.assertEqual(self.violations({'PATH': '/usr/local/sbin:/usr/bin'}), [])

    def test_a_root_program_run_through_path_fails(self):
        self.write('etc/uremot/supervisord/extra.conf', '[program:extra]\ncommand=helper --flag\n', 0o644)
        self.assertEqual(self.violations(), [{'path': '/etc/uremot/supervisord/extra.conf',
                                              'reason': "runs 'helper' as root through PATH"}])

    def test_world_writable_paths_outside_the_desk_places_fail_unless_sticky_directories(self):
        self.write('etc/shared.conf', '', 0o666)
        (self.root / 'var/cache').mkdir(parents=True); (self.root / 'var/cache').chmod(0o777)
        (self.root / 'var/spool').mkdir(parents=True); (self.root / 'var/spool').chmod(0o1777)
        (self.root / 'var').chmod(0o755)
        (self.root / 'run').mkdir(); (self.root / 'run').chmod(0o755)
        server = socket.socket(socket.AF_UNIX);self.addCleanup(server.close)
        server.bind(str(self.root / 'run/bus')); (self.root / 'run/bus').chmod(0o777)
        found = {v['path']: v['reason'] for v in self.violations()}
        self.assertEqual(found, {'/etc/shared.conf': 'writable by others', '/var/cache': 'writable by others'})

    def test_a_desk_group_with_write_access_counts_as_the_desk(self):
        path = self.root / 'etc/uremot/supervisord/dbus.conf';path.chmod(0o664)
        found = self.check.violations(self.root, desk_uid=self.desk, desk_gids={path.stat().st_gid},
                                      root_uid=self.owner, desk_home='/home/uremot')
        self.assertIn('/etc/uremot/supervisord/dbus.conf', [v['path'] for v in found])


if __name__ == '__main__':
    unittest.main()
