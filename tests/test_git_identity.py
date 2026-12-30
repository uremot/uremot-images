"""Commits made on UremotOS have the bot's name or the one given at launch, never the person's own.
"""
from pathlib import Path
import subprocess
import tempfile
import unittest


SESSION = Path(__file__).resolve().parents[1] / 'images/uremot-os/rootfs/usr/bin/uremot-os-session'


class GitIdentityTests(unittest.TestCase):
    def commit_from_session(self, overrides, customize=False, locked=False):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            bin_dir = home / 'bin'
            bin_dir.mkdir()
            for command in ('xset', 'xrdb', 'xsetroot'):
                (bin_dir / command).write_text('#!/bin/bash\nexit 0\n')
                (bin_dir / command).chmod(0o755)
            # Run a real git commit in the desktop's inherited environment.
            customization = ('git config --global user.name "Session Bot"\n'
                             'git config --global user.email session@example.com\n') if customize else ''
            desktop = (
                '#!/bin/bash -e\n'
                'git init -q repo\ncd repo\n'
                + customization +
                'git -c commit.gpgsign=false commit -q --allow-empty -m test\n'
                'git log -1 --format="%an%n%ae%n%cn%n%ce"\n'
                'git config --global user.name\ngit config --global user.email\n')
            if locked:
                (home / '.gitconfig.lock').touch()
                desktop = '#!/bin/bash\necho desktop-started\n'
            (bin_dir / 'dbus-run-session').write_text(desktop)
            (bin_dir / 'dbus-run-session').chmod(0o755)
            env = {'HOME': directory, 'PATH': f'{bin_dir}:/usr/bin:/bin',
                   'GIT_CONFIG_NOSYSTEM': '1', 'U_CODE': '12345678-abcd', **overrides}
            result = subprocess.run(['bash', '-e', str(SESSION)], env=env,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            if locked:
                self.assertEqual(result.stderr.count('uremot-os: git author'), 2, result.stderr)
            return result.stdout.splitlines()

    def test_default_author_is_bot_with_or_without_originator(self):
        for originator in ({}, {'UREMOT_AGENT_ORIGINATOR_NAME': 'Person',
                                'UREMOT_AGENT_ORIGINATOR_EMAIL': 'person@example.com'}):
            with self.subTest(originator=bool(originator)):
                self.assertEqual(self.commit_from_session(originator), [
                    'Uremot Bot', 'bot@noreply.uremot.com',
                    'UremotOS', 'instance+12345678@noreply.uremot.com',
                    'Uremot Bot', 'bot@noreply.uremot.com'])

    def test_launch_override_changes_author_and_keeps_instance_committer(self):
        self.assertEqual(self.commit_from_session({
            'GIT_AUTHOR_NAME': 'uremot[bot]',
            'GIT_AUTHOR_EMAIL': '329723128+uremot[bot]@users.noreply.github.com',
            'UREMOT_AGENT_ORIGINATOR_NAME': 'Person',
            'UREMOT_AGENT_ORIGINATOR_EMAIL': 'person@example.com',
        }), ['uremot[bot]', '329723128+uremot[bot]@users.noreply.github.com',
             'UremotOS', 'instance+12345678@noreply.uremot.com',
             'uremot[bot]', '329723128+uremot[bot]@users.noreply.github.com'])

    def test_empty_and_partial_overrides_fall_back_per_field(self):
        for overrides, author in [
            ({'GIT_AUTHOR_NAME': '', 'GIT_AUTHOR_EMAIL': ''},
             ['Uremot Bot', 'bot@noreply.uremot.com']),
            ({'GIT_AUTHOR_NAME': 'Custom Bot'}, ['Custom Bot', 'bot@noreply.uremot.com']),
            ({'GIT_AUTHOR_EMAIL': 'bot@example.com'}, ['Uremot Bot', 'bot@example.com']),
        ]:
            with self.subTest(overrides=overrides):
                self.assertEqual(self.commit_from_session(overrides),
                                 author + ['UremotOS', 'instance+12345678@noreply.uremot.com'] + author)

    def test_default_allows_git_config_customization_during_the_session(self):
        self.assertEqual(self.commit_from_session({}, customize=True), [
            'Session Bot', 'session@example.com',
            'UremotOS', 'instance+12345678@noreply.uremot.com',
            'Session Bot', 'session@example.com'])

    def test_failed_git_config_writes_warn_and_still_start_the_desktop(self):
        self.assertEqual(self.commit_from_session({}, locked=True), ['desktop-started'])


if __name__ == '__main__':
    unittest.main()
