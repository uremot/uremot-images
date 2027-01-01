"""The home folder is the person's: a start of UremotOS needs nothing there, and changes one old line of its own."""
from pathlib import Path
import subprocess
import tempfile
import unittest

SESSION = Path(__file__).resolve().parents[1] / 'images/uremot-os/rootfs/usr/bin/uremot-os-session'
OLD_LINE = rb'''trap 'if [ -t 1 ]; then printf "\033]0;%s\007" "$BASH_COMMAND"; fi' DEBUG'''


class HomeFolderTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name) / 'home'
        self.programs = Path(directory.name) / 'bin'
        self.home.mkdir()
        self.programs.mkdir()
        # xrdb fails for a file that isn't there. The system's is in the image only.
        for name, does in {'xset': 'true', 'xsetroot': 'true', 'xrdb': '[[ $2 = /etc/* || -f $2 ]]',
                           'dbus-run-session': 'echo started'}.items():
            (self.programs / name).write_text(f'#!/bin/bash\n{does}\n')
            (self.programs / name).chmod(0o755)

    def start(self):
        env = {'HOME': str(self.home), 'PATH': f'{self.programs}:/usr/bin:/bin', 'LC_ALL': 'C.UTF-8'}
        run = subprocess.run(['bash', '-e', SESSION], env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual((run.returncode, run.stdout), (0, 'started\n'), run.stderr)

    def test_a_start_needs_nothing_there_and_leaves_nothing(self):
        self.start()
        self.assertEqual(list(self.home.iterdir()), [])

    def test_a_start_puts_a_colon_for_our_old_title_line_and_changes_nothing_else(self):
        # A person has changed our file, has it in twice, has lines much like ours, and keeps it among their dotfiles.
        # NUL bytes, as a power cut leaves them, don't trouble bash, but grep takes the file for a binary one.
        own = [b'# caf\xe9', b'  ' + OLD_LINE, OLD_LINE + b' # mine', OLD_LINE, b'alias k=kubectl', b'# \0\0', OLD_LINE]
        dotfile = self.home / 'dotfiles-bashrc'
        dotfile.write_bytes(b'\n'.join(own))
        dotfile.chmod(0o600)
        (self.home / '.bashrc').symlink_to(dotfile.name)
        self.start()
        self.assertEqual(dotfile.read_bytes(), b'\n'.join([*own[:3], b':', *own[4:6], b':']))
        self.assertEqual(dotfile.stat().st_mode & 0o777, 0o600)
        self.assertTrue((self.home / '.bashrc').is_symlink())

    def test_a_bashrc_with_our_old_title_line_alone_in_an_if_still_works(self):
        bashrc = self.home / '.bashrc'
        bashrc.write_bytes(b'if true; then\n' + OLD_LINE + b'\nfi\necho the rest\n')
        self.start()
        run = subprocess.run(['bash', bashrc], capture_output=True, text=True, timeout=10)
        self.assertEqual((run.stdout, run.stderr), ('the rest\n', ''))


if __name__ == '__main__':
    unittest.main()
