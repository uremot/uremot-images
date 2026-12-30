"""The desk user joins a group for each device that the host lent, and never a group of the image that has the same number.
"""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'images/base/rootfs/usr/bin/open-devices'
# In place of the system's tools: the groups are lines of a file, a node's group is the text in the node.
TOOLS = {
    'stat': 'cat "$3"',
    'getent': 'grep ":$2$" "$GROUPS_FILE" | sed "s/:/:x:/"',
    'groupadd': '''echo "groupadd $*" >>"$CALLS"
        case $1 in
            --gid) echo "$3:$2" >>"$GROUPS_FILE" ;;
            *) grep -q "^$3:" "$GROUPS_FILE" || echo "$3:999" >>"$GROUPS_FILE" ;;
        esac''',
    'chgrp': '[ -z "$READ_ONLY" ] || exit 1; sed -n "s/^$1://p" "$GROUPS_FILE" >"$2"',
    'chmod': 'exit 0',
    'usermod': 'echo "join $3" >>"$CALLS"',
}


class OpenDevicesTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        (self.home / 'groups').write_text('root:0\nvideo:44\nmessagebus:101\n')
        for tool, text in TOOLS.items():
            (self.home / tool).write_text(f'#!/bin/bash\n{text}\n')
            (self.home / tool).chmod(0o755)

    def start(self, *gids, read_only=''):
        """A start of the desk with one node for each group id. Returns the groups that the desk user joined."""
        calls = self.home / 'calls'
        calls.write_text('')
        nodes = []
        for index, gid in enumerate(gids):
            nodes.append(self.home / f'node{index}')
            nodes[-1].write_text(f'{gid}\n')
        run = subprocess.run([SCRIPT, 'uremot', *nodes, self.home / 'not-lent'], capture_output=True, text=True, timeout=30,
                             env={'PATH': f'{self.home}:{os.environ["PATH"]}', 'CALLS': calls, 'READ_ONLY': read_only,
                                  'GROUPS_FILE': self.home / 'groups'})
        self.assertEqual(run.returncode, 0, run.stderr)
        self.warning = run.stderr
        return [line.split()[1] for line in calls.read_text().splitlines() if line.startswith('join ')]

    def test_an_id_that_names_no_group_here_gets_one_and_keeps_it_at_the_next_start(self):
        self.assertEqual(self.start(992), ['host-992'])
        self.assertEqual(self.start(992), ['host-992'])
        self.assertEqual((self.home / 'groups').read_text().count('host-992'), 1)

    def test_a_device_group_of_the_image_is_joined(self):
        self.assertEqual(self.start(44), ['video'])

    def test_root_and_an_unrelated_group_are_never_joined(self):
        self.assertEqual(self.start(0, 101), ['host-devices', 'host-devices'])
        self.assertEqual((self.home / 'node1').read_text(), '999\n')

    def test_a_node_that_cannot_change_stays_closed_and_the_desk_starts(self):
        self.assertEqual(self.start(101, 992, read_only='yes'), ['host-992'])
        self.assertIn('belongs to the group messagebus', self.warning)

    def test_a_desk_without_devices_joins_nothing(self):
        self.assertEqual(self.start(), [])


if __name__ == '__main__':
    unittest.main()
