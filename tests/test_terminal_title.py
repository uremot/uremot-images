"""UremotOS's terminal shows a running program's name in the title, and nothing else of the command."""
from pathlib import Path
import os
import pty
import re
import subprocess
import tempfile
import unittest

BASHRC = Path(__file__).resolve().parents[1] / 'images/uremot-os/home/.bashrc'


class TerminalTitleTests(unittest.TestCase):
    def titles(self, *commands):
        """The titles that an interactive bash sets while it runs these commands, without the folder's."""
        with tempfile.TemporaryDirectory() as home:
            ours, theirs = pty.openpty()
            shell = subprocess.Popen(['bash', '--noprofile', '--rcfile', BASHRC, '-i'], stdin=subprocess.PIPE, stdout=theirs,
                                     stderr=subprocess.DEVNULL, cwd=home, start_new_session=True,
                                     env={'PATH': os.environ['PATH'], 'HOME': home, 'TERM': 'xterm'})
            os.close(theirs)
            shell.stdin.write('\n'.join([*commands, 'exit', '']).encode())
            shell.stdin.close()
            output = b''
            try:
                while chunk := os.read(ours, 4096):
                    output += chunk
            except OSError:  # the shell has ended
                pass
            os.close(ours)
            shell.wait(timeout=30)
        titles = re.findall(r'\x1b]0;(.*?)\x07', output.decode())
        return [title for title in titles if title not in ('~', 'exit')]

    def test_the_title_is_the_programs_name(self):
        self.assertEqual(self.titles('ls -a /', '/usr/bin/env true'), ['ls', 'env'])

    def test_a_secret_in_a_command_stays_out_of_the_title(self):
        titles = self.titles('echo s3cret', 'TOKEN=s3cret true', "TOKEN='s3cret two' true", 'TOKEN=s3cret', 's3cret',
                             ': "$(echo s3cret)"')
        self.assertEqual(titles, ['echo', ':'])


if __name__ == '__main__':
    unittest.main()
