"""What scripts/build.sh and scripts/release.sh would do, without Docker and without a key."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
APPS = ('uremot-os', 'xfce', 'kde', 'chromium', 'firefox')


class PlanTests(unittest.TestCase):
    def run_script(self, script, *args, repo=REPO, machine='x86_64', success=True, tools=(), **env):
        with tempfile.TemporaryDirectory() as home:
            for tool, text in {'docker': 'exit 1', 'curl': 'exit 1', 'uname': f'echo {machine}', **dict(tools)}.items():
                path = Path(home) / tool
                path.write_text(f'#!/bin/sh\n{text}\n')
                path.chmod(0o755)
            run = subprocess.run([repo / 'scripts' / script, *args], capture_output=True, text=True, timeout=30,
                                 env={'HOME': home, 'PATH': f'{home}:{os.environ["PATH"]}', **env})
        self.assertEqual(run.returncode == 0, success, run.stdout + run.stderr)
        return run.stdout + run.stderr

    def copy(self):
        """The repository, for a test that changes it, with its images set to version 1.2.3."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        repo = Path(directory.name)
        for folder in ('images', 'shared', 'scripts', 'examples'):
            shutil.copytree(REPO / folder, repo / folder, symlinks=True)
        shutil.copy(REPO / 'README.md', repo)
        self.run_script('set-version.sh', '1.2.3', repo=repo)
        return repo

    def test_a_build_makes_every_parent_first_and_leaves_out_what_the_machine_cannot_run(self):
        plan = self.run_script('build.sh', '--dry-run')
        order = [plan.index(f'uremot/{name}:latest') for name in ('base', 'desktop-base', 'uremot-os', 'android-development')]
        self.assertEqual(order, sorted(order))
        plan = self.run_script('build.sh', '--dry-run', machine='aarch64')
        self.assertIn('uremot/uremot-os:latest', plan)
        self.assertNotIn('uremot/android-development:latest', plan)
        plan = self.run_script('build.sh', '--dry-run', '--app', 'android-development', machine='aarch64', success=False)
        self.assertIn('android-development does not support arm64', plan)
        self.assertNotIn('desktop-base', self.run_script('build.sh', '--dry-run', '--app', 'chromium'))

    def test_a_release_publishes_every_image_after_its_parent(self):
        repo = self.copy()
        plan = self.run_script('release.sh', '--dry-run', '--version', '1.2.3', repo=repo)
        where = {name: plan.index(f'publish {name} 1.2.3 for amd64') for name in ('base', 'desktop-base', *APPS, 'android-development')}
        self.assertEqual(min(where, key=where.get), 'base')
        for name in ('uremot-os', 'xfce', 'kde'):
            self.assertLess(where['desktop-base'], where[name])
        self.assertLess(where['uremot-os'], where['android-development'])
        plan = self.run_script('release.sh', '--dry-run', '--version', '1.2.3', repo=repo, machine='aarch64')
        self.assertIn('skip android-development', plan)

    def test_a_release_that_would_build_on_something_else_is_refused(self):
        repo = self.copy()
        plan = self.run_script('release.sh', '--dry-run', '--version', '1.2.4', repo=repo, success=False)
        self.assertIn('Run scripts/set-version.sh 1.2.4', plan)
        args = ('--dry-run', '--version', '1.2.3', '--app')
        plan = self.run_script('release.sh', *args, 'base,uremot-os', repo=repo, success=False)
        self.assertIn('uremot-os needs desktop-base too', plan)
        self.run_script('release.sh', *args, 'base,desktop-base,uremot-os', repo=repo)
        # one App alone, at a new version, on the parent that is already out
        self.run_script('release.sh', '--dry-run', '--version', '1.2.4', '--app', 'xfce', repo=repo)

    def test_a_release_with_an_unusable_catalog_text_is_refused(self):
        repo = self.copy()
        path = repo / 'images/xfce/catalog.json'
        catalog = json.loads(path.read_text())
        for change in ({'description': ''}, {'display_name': 'two\nlines'}, {'optional_variables': [{'env_key': 'A B', 'description': 'x'}]},
                       {'optional_variables': [{'env_key': 'A'}]}):
            with self.subTest(change=change):
                path.write_text(json.dumps({**catalog, **change}))
                plan = self.run_script('release.sh', '--dry-run', '--version', '1.2.3', repo=repo, success=False)
                self.assertIn('images/xfce/catalog.json is not valid', plan)

    def test_a_release_is_complete_only_with_the_package_list_of_every_image(self):
        repo = self.copy()
        lists = repo / 'lists'
        args = ('--version', '1.2.3', '--packages', str(lists))
        docker = '''case $1 in
            image) echo registry.uremot.com/uremot/any:1.2.3 ;;
            run) echo "bash 5.2" ;;
        esac'''
        publish = {'UREMOT_AGENT_KEY': 'none', 'UREMOT_BIN': 'uremot'}

        for machine in ('x86_64', 'aarch64'):
            self.run_script('release.sh', *args, repo=repo, machine=machine, tools={'docker': docker, 'uremot': 'exit 0'}, **publish)
        self.assertEqual(len(list(lists.iterdir())), 15)
        self.run_script('release.sh', *args, '--check-lists', repo=repo)

        # An image that an earlier run published gets no list from this one, which may have newer packages
        (lists / 'packages-xfce-1.2.3-amd64.txt').unlink()
        exists = {'docker': docker, 'uremot': 'echo "refused (artifact_exists)"; exit 1'}
        self.run_script('release.sh', *args, '--app', 'xfce', repo=repo, tools=exists, **publish)
        run = self.run_script('release.sh', *args, '--check-lists', repo=repo, success=False)
        self.assertIn('missing: packages-xfce-1.2.3-amd64.txt.', run)

        # An unreadable list fails the run that published the image, and leaves no empty file behind
        broken = {'docker': docker.replace('echo "bash 5.2"', 'exit 1'), 'uremot': 'exit 0', 'sleep': 'exit 0'}
        run = self.run_script('release.sh', *args, '--app', 'xfce', repo=repo, success=False, tools=broken, **publish)
        self.assertIn('its package list could not be read', run)
        self.assertFalse((lists / 'packages-xfce-1.2.3-amd64.txt').exists())


if __name__ == '__main__':
    unittest.main()
