"""Commits made on UremotOS have the bot's name, the launch's or the person's own, and no start changes the last."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


IMAGES = Path(__file__).resolve().parents[1] / 'images'
SESSION = IMAGES / 'uremot-os/rootfs/usr/bin/uremot-os-session'
BOT = ['Uremot Bot', 'bot@noreply.uremot.com']
DESK = ['UremotOS', 'instance+12345678@noreply.uremot.com']
# A real commit, and who made it
COMMIT = '''#!/bin/bash -e
git init -q "$REPO"; cd "$REPO"
git -c commit.gpgsign=false commit -q --allow-empty -m test
git log -1 --format="%an%n%ae%n%cn%n%ce"
'''


class GitIdentityTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.home = root / 'home'
        self.home.mkdir()
        bin_dir = root / 'bin'
        bin_dir.mkdir()
        for command in ('xset', 'xrdb', 'xsetroot'):
            (bin_dir / command).write_text('#!/bin/bash\nexit 0\n')
        (bin_dir / 'dbus-run-session').write_text(COMMIT)
        for command in bin_dir.iterdir():
            command.chmod(0o755)
        # What the image's build writes into /etc/gitconfig
        system = root / 'gitconfig'
        build = (IMAGES / 'uremot-os/Dockerfile').read_text()
        for name, value in re.findall(r'git config --system (\S+) "?([^";\n]+)', build):
            subprocess.run(['git', 'config', '--file', system, name, value], check=True)
        self.env = {'HOME': str(self.home), 'PATH': f'{bin_dir}:/usr/bin:/bin', 'GIT_CONFIG_SYSTEM': str(system),
                    'REPO': str(root / 'repo'), 'U_CODE': '12345678-abcd'}

    def commit(self, launch, where):
        entrypoint = (IMAGES / 'base/rootfs/usr/bin/entrypoint.sh').read_text()
        start = entrypoint[entrypoint.index('# The author of commits'):entrypoint.index('# Start all services')]
        run = subprocess.run(['bash', '-ec', start + where], env=self.env | launch, capture_output=True, text=True,
                             timeout=10)
        self.assertEqual(run.returncode, 0, run.stderr)
        return run.stdout.splitlines()

    def commit_on_the_desktop(self, launch):
        return self.commit(launch, f'exec bash -e "{SESSION}"')

    def test_the_default_author_is_the_bot(self):
        self.assertEqual(self.commit_on_the_desktop({}), BOT + DESK)

    def test_launch_override_changes_author_and_keeps_instance_committer(self):
        self.assertEqual(self.commit_on_the_desktop({
            'GIT_AUTHOR_NAME': 'uremot[bot]',
            'GIT_AUTHOR_EMAIL': '329723128+uremot[bot]@users.noreply.github.com',
        }), ['uremot[bot]', '329723128+uremot[bot]@users.noreply.github.com'] + DESK)

    def test_empty_and_partial_overrides_fall_back_per_field(self):
        for launch, author in [
            ({'GIT_AUTHOR_NAME': '', 'GIT_AUTHOR_EMAIL': ''}, BOT),
            ({'GIT_AUTHOR_NAME': 'Custom Bot'}, ['Custom Bot', BOT[1]]),
            ({'GIT_AUTHOR_EMAIL': 'bot@example.com'}, [BOT[0], 'bot@example.com']),
        ]:
            with self.subTest(launch=launch):
                self.assertEqual(self.commit_on_the_desktop(launch), author + DESK)

    def test_a_start_leaves_the_persons_own_name_alone(self):
        settings = self.home / '.gitconfig'
        own = '[user]\n\tname = Ada Person\n\temail = ada@example.com\n'
        settings.write_text(own)
        self.assertEqual(self.commit_on_the_desktop({}), ['Ada Person', 'ada@example.com'] + DESK)
        self.assertEqual(settings.read_text(), own)

    def test_the_launchs_author_is_the_committer_outside_the_desktop(self):
        # An agent's own terminal doesn't come from the desktop, and git refuses a commit without a committer.
        launch = {'GIT_AUTHOR_NAME': 'Custom Bot', 'GIT_AUTHOR_EMAIL': 'bot@example.com'}
        xfce = {'GIT_CONFIG_SYSTEM': '/dev/null'}  # it has no default author
        self.assertEqual(self.commit(launch | xfce, COMMIT), list(launch.values()) * 2)
        self.assertEqual(self.commit({}, COMMIT), BOT * 2)
        self.assertEqual(self.commit({'GIT_AUTHOR_NAME': '', 'GIT_AUTHOR_EMAIL': ''}, COMMIT), BOT * 2)


if __name__ == '__main__':
    unittest.main()
