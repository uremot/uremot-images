"""A start of the container clears what the last one left behind: the runtime folder and the X display's lock.

A restart keeps the container's /tmp. Without this a new terminal can't create its socket, and X refuses to start.
"""
from pathlib import Path
import os
import shutil
import socket
import stat
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'images/base/rootfs/usr/bin/clear-runtime-dir'


class RuntimeDirTests(unittest.TestCase):
    def runtime(self):
        path = Path(tempfile.mkdtemp(prefix='runtime-', dir='/tmp'))
        self.addCleanup(shutil.rmtree, path, True)
        return path

    def clear(self, path):
        env = {k: v for k, v in os.environ.items() if k != 'XDG_RUNTIME_DIR'}
        return subprocess.run(['bash', str(SCRIPT), str(path)], capture_output=True, text=True, timeout=30, env=env)

    def test_the_last_boots_sockets_and_state_are_gone_and_the_directory_stays(self):
        runtime = self.runtime()
        os.chmod(runtime, 0o700)
        stale = socket.socket(socket.AF_UNIX)
        stale.bind(str(runtime / 'Alacritty-:99.0-112.sock'))
        stale.close()
        (runtime / 'dbus-1' / 'services').mkdir(parents=True)
        (runtime / 'i3').mkdir()
        (runtime / 'i3' / 'ipc-socket.1').write_text('')
        (runtime / '.hidden').write_text('')
        run = self.clear(runtime)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(runtime.is_dir())
        self.assertEqual(list(runtime.iterdir()), [])
        self.assertEqual(stat.S_IMODE(runtime.stat().st_mode), 0o700)
        # and the name a new terminal of the same pid binds is free again
        fresh = socket.socket(socket.AF_UNIX)
        fresh.bind(str(runtime / 'Alacritty-:99.0-112.sock'))
        fresh.close()

    def outside(self, dir=None):
        """A directory the helper must never empty, with its marker."""
        other = Path(tempfile.mkdtemp(prefix='outside-', dir=dir))
        self.addCleanup(shutil.rmtree, other, True)
        (other / 'keep').write_text('')
        return other

    def link(self, target):
        path = Path(tempfile.mktemp(prefix='runtime-', dir='/tmp'))
        path.symlink_to(target)
        self.addCleanup(path.unlink)
        return path

    def assertLeft(self, path, other):
        run = self.clear(path)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue((other / 'keep').exists(), f'{path} emptied {other}')

    def test_nothing_outside_a_tmp_runtime_directory_is_touched(self):
        other = self.outside()
        self.assertLeft(other, other)
        # a runtime path that is a symlink is never followed
        self.assertLeft(self.link(other), other)

    # A1750-1 (architect-1 reproduced both): the guard was a prefix, so these passed it as root and `find` emptied a
    # directory outside the runtime one
    def test_a_parent_traversal_out_of_a_runtime_directory_is_refused(self):
        runtime = self.runtime()
        other = self.outside('/tmp')
        self.assertLeft(f'{runtime}/../{other.name}', other)
        self.assertLeft(f'{runtime}/..', other)
        self.assertTrue(runtime.is_dir())

    def test_a_symlinked_runtime_path_with_a_trailing_slash_is_refused(self):
        other = self.outside()
        link = self.link(other)
        self.assertLeft(f'{link}/', other)
        self.assertLeft(f'{link}/.', other)

    def test_a_path_under_a_symlinked_parent_is_refused(self):
        other = self.outside()
        (other / 'inner').mkdir()
        (other / 'inner' / 'keep').write_text('')
        self.assertLeft(self.link(other) / 'inner', other / 'inner')

    def test_a_deeper_or_odd_spelling_is_refused(self):
        runtime = self.runtime()
        (runtime / 'sub').mkdir()
        (runtime / 'sub' / 'keep').write_text('')
        for path in (runtime / 'sub', f'{runtime}/sub/', f'/tmp//{runtime.name}/sub', f'/tmp/./{runtime.name}/sub'):
            with self.subTest(path=str(path)):
                self.assertLeft(path, runtime / 'sub')
        for path in (f'{runtime}/', f'/tmp//{runtime.name}', f'/tmp/./{runtime.name}', '', '/tmp', '/'):
            with self.subTest(path=path):
                self.assertLeft(path, runtime / 'sub')

    def test_an_entry_that_is_a_symlink_goes_without_being_followed(self):
        runtime = self.runtime()
        other = self.outside()
        (runtime / 'to-outside').symlink_to(other)
        (runtime / 'to-keep').symlink_to(other / 'keep')
        run = self.clear(runtime)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(list(runtime.iterdir()), [])
        self.assertTrue((other / 'keep').exists())

    def test_the_session_variable_names_the_directory_when_no_argument_does(self):
        runtime = self.runtime()
        (runtime / 'stale.sock').write_text('')
        run = subprocess.run(['bash', str(SCRIPT)], capture_output=True, text=True, timeout=30,
                             env={**os.environ, 'XDG_RUNTIME_DIR': str(runtime)})
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(list(runtime.iterdir()), [])


X_SCRIPT = Path(__file__).resolve().parents[1] / 'images/base/rootfs/usr/bin/clear-x-display'


class XDisplayTests(unittest.TestCase):
    """X refuses the last start's lock when a program of this start has the old X server's process id.

    Each test has a /tmp of its own, passed as the script's second argument.
    """

    def tmp(self):
        path = Path(tempfile.mkdtemp(prefix='x-display-'))
        self.addCleanup(shutil.rmtree, path, True)
        (path / '.X11-unix').mkdir()
        os.chmod(path / '.X11-unix', 0o1777)
        return path

    def clear(self, tmp, display=':99.0', env=None):
        args = ['bash', str(X_SCRIPT)] + ([display, str(tmp)] if display is not None else [])
        return subprocess.run(args, capture_output=True, text=True, timeout=30, env=env)

    def test_a_stale_lock_held_by_a_live_pid_and_its_socket_go_and_the_display_is_free_again(self):
        tmp = self.tmp()
        live = subprocess.Popen(['sleep', '60'])
        self.addCleanup(live.kill)
        (tmp / '.X99-lock').write_text('%10d\n' % live.pid)  # Xorg's own format
        stale = socket.socket(socket.AF_UNIX)
        stale.bind(str(tmp / '.X11-unix' / 'X99'))
        stale.close()
        (tmp / '.X98-lock').write_text('%10d\n' % live.pid)
        (tmp / '.X11-unix' / 'X98').write_text('')
        run = self.clear(tmp)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertFalse((tmp / '.X99-lock').exists())
        self.assertFalse((tmp / '.X11-unix' / 'X99').exists())
        # another display's files, the socket directory and the live process are left as they were
        self.assertTrue((tmp / '.X98-lock').exists() and (tmp / '.X11-unix' / 'X98').exists())
        self.assertEqual(stat.S_IMODE((tmp / '.X11-unix').stat().st_mode), 0o1777)
        self.assertIsNone(live.poll())
        # Xorg takes the display by creating the lock exclusively: the name is free for it again
        os.close(os.open(tmp / '.X99-lock', os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o444))

    def test_the_entrypoint_clears_the_display_before_supervisord(self):
        entrypoint = (X_SCRIPT.parent / 'entrypoint.sh').read_text()
        call = entrypoint.index('\n/usr/bin/clear-x-display "$DISPLAY"\n')
        self.assertLess(call, entrypoint.index('\nexec /usr/bin/supervisord '))

    def test_a_symlink_goes_as_the_link_and_is_never_followed(self):
        tmp = self.tmp()
        other = Path(tempfile.mkdtemp(prefix='outside-'))
        self.addCleanup(shutil.rmtree, other, True)
        (other / 'keep').write_text('')
        (other / 'X99').write_text('')
        (tmp / '.X99-lock').symlink_to(other / 'keep')
        run = self.clear(tmp)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertFalse((tmp / '.X99-lock').is_symlink())
        self.assertTrue((other / 'keep').exists())
        # a link to a directory goes too, or that desk's Xorg could never take its display
        (other / 'dir').mkdir()
        (tmp / '.X99-lock').symlink_to(other / 'dir')
        (tmp / '.X11-unix' / 'X99').symlink_to(other / 'dir')
        run = self.clear(tmp)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertFalse((tmp / '.X99-lock').is_symlink() or (tmp / '.X11-unix' / 'X99').is_symlink())
        self.assertTrue((other / 'dir').is_dir())
        # a socket directory that is a symlink is not entered: the file it points at stays
        shutil.rmtree(tmp / '.X11-unix')
        (tmp / '.X11-unix').symlink_to(other)
        run = self.clear(tmp)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue((other / 'X99').exists())

    def test_a_display_it_cannot_read_leaves_everything_and_the_variable_is_the_default(self):
        tmp = self.tmp()
        unset = {k: v for k, v in os.environ.items() if k != 'DISPLAY'}  # '' would fall back to it
        for display in ('', ':', 'x', ':99/..', ':99;true', '../:99', 'host:99'):
            with self.subTest(display=display):
                (tmp / '.X99-lock').write_text('')
                run = self.clear(tmp, display, env=unset)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertTrue((tmp / '.X99-lock').exists())
        # with no argument the script reads $DISPLAY and works on /tmp itself, so a display no test owns
        number = str(int.from_bytes(os.urandom(2), 'big') + 70000)
        lock = Path('/tmp') / f'.X{number}-lock'
        lock.write_text('')
        self.addCleanup(lambda: lock.unlink(missing_ok=True))
        run = self.clear(None, None, env={**os.environ, 'DISPLAY': f':{number}.0'})
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertFalse(lock.exists())


if __name__ == '__main__':
    unittest.main()
