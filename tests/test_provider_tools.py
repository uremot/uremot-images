"""`gh` and `glab` on a desktop run an image's own copy when it has one. Otherwise they fetch theirs through `uremot tool`."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SHIMS = Path(__file__).resolve().parents[1] / 'images/desktop-base/rootfs/usr/local/bin'
ARGUMENTS = ['--version', 'value with spaces', '--json']


class ProviderTools(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()

    def program(self, path, says, status):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'#!/bin/sh\nprintf "%s\\n" "{says}" "$@" "$PWD" "$KEPT"\nexit {status}\n')
        path.chmod(0o755)

    def run_shim(self, tool, installed=False, copied=False):
        """Runs the shim as a desk does, found first on PATH. A loop would never end, so it has 5 seconds."""
        shim = self.root / 'tool shims' / tool
        shim.parent.mkdir(exist_ok=True)
        shutil.copy(SHIMS / tool, shim)
        alias = self.root / 'alias' / tool
        alias.parent.mkdir(exist_ok=True)
        alias.unlink(missing_ok=True)
        alias.symlink_to(shim)
        if copied:
            (self.root / 'copy').mkdir(exist_ok=True)
            shutil.copy(SHIMS / tool, self.root / 'copy' / tool)
        self.program(self.root / 'relative' / tool, 'relative', 99)
        if installed:
            self.program(self.root / 'image tools' / tool, 'image', 23)
            self.program(self.root / 'later' / tool, 'later', 98)
        self.program(self.root / 'client' / 'uremot', 'uremot', 23)
        path = [shim.parent, alias.parent, self.root / 'copy', 'relative', self.root / 'image tools',
                self.root / 'later', self.root / 'client']
        done = subprocess.run([shim, *ARGUMENTS], cwd=self.root, capture_output=True, text=True, timeout=5,
                              env={'PATH': os.pathsep.join(map(str, path)), 'KEPT': 'kept'})
        self.assertEqual(done.returncode, 23, done.stderr)
        return done.stdout.splitlines()

    def test_an_images_own_copy_wins_and_gets_the_arguments_folder_and_environment(self):
        for tool in ('gh', 'glab'):
            with self.subTest(tool):
                self.assertEqual(self.run_shim(tool, installed=True), ['image', *ARGUMENTS, str(self.root), 'kept'])

    def test_without_one_uremot_gets_the_command_and_a_program_in_the_working_folder_never_runs(self):
        for tool in ('gh', 'glab'):
            with self.subTest(tool):
                self.assertEqual(self.run_shim(tool), ['uremot', 'tool', tool, *ARGUMENTS, str(self.root), 'kept'])

    def test_copies_of_the_shim_never_run_each_other_forever(self):
        for tool in ('gh', 'glab'):
            with self.subTest(tool):
                self.assertEqual(self.run_shim(tool, copied=True),
                                 ['uremot', 'tool', tool, *ARGUMENTS, str(self.root), 'kept'])


if __name__ == '__main__':
    unittest.main()
