"""UremotOS's shell settings come before a person's own ~/.bashrc, which must work as if they weren't there."""
from pathlib import Path
import os
import pty
import re
import subprocess
import tempfile
import unittest

OURS = Path(__file__).resolve().parents[1] / 'images/uremot-os/rootfs/etc/uremot/bashrc'


class ShellSettingsTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)

    def type(self, *commands, own=''):
        """What the terminal gets when these are typed into an interactive bash. `own` is the person's ~/.bashrc."""
        both = self.home / 'both'
        both.write_text(f'. {OURS}\n{own}\n')
        ours, theirs = pty.openpty()
        shell = subprocess.Popen(['bash', '--noprofile', '--rcfile', both, '-i'], stdin=subprocess.PIPE, stdout=theirs,
                                 stderr=subprocess.DEVNULL, cwd=self.home, start_new_session=True,
                                 env={'PATH': os.environ['PATH'], 'HOME': str(self.home), 'TERM': 'xterm'})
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
        return output.decode()

    def titles(self, *commands, own=''):
        """The window's titles while these commands run, without the folder's."""
        titles = re.findall(r'\x1b]0;(.*?)\x07', self.type(*commands, own=own))
        return [title for title in titles if title not in ('~', 'exit')]

    def test_the_title_is_the_programs_name(self):
        self.assertEqual(self.titles('ls -a /', '/usr/bin/env true'), ['ls', 'env'])

    def test_a_secret_in_a_command_stays_out_of_the_title(self):
        titles = self.titles('echo s3cret', 'TOKEN=s3cret true', "TOKEN='s3cret two' true", 'TOKEN=s3cret', 's3cret',
                             ': "$(echo s3cret)"')
        self.assertEqual(titles, ['echo', ':'])

    def test_a_prompt_of_the_persons_own_has_no_titles(self):
        # Only our prompt puts the folder back, so a name would stay: the last program's, or that of a line before PS1.
        self.assertEqual(self.titles('ls -a /', own="f() { true; }\nf\nalias k=kubectl\nPS1='$ '"), [])

    def test_a_trap_of_the_persons_own_may_call_ours(self):
        # As bash-preexec does, which takes over the trap that is there.
        own = 'theirs() { __uremot_title_program "$1"; }\ntrap \'theirs "$_"\' DEBUG'
        self.assertEqual(self.titles('ls -a /', own=own), ['ls'])

    def test_functions_of_the_persons_own_may_have_the_names_of_ours(self):
        own = 'ls() { echo "my ls"; }\ngrep() { echo "my grep"; }\nAFTER=it'
        self.assertEqual(re.findall('my ls|my grep|after it', self.type('ls', 'grep', 'echo after $AFTER', own=own)),
                         ['my ls', 'my grep', 'after it'])

    def test_our_file_may_be_read_again_after_an_alias_of_the_persons_own(self):
        self.type('true', own=f"alias ls='ls -l' grep='grep -n'\n. {OURS} 2>errors")
        self.assertNotIn('syntax error', (self.home / 'errors').read_text())

    def test_the_last_argument_of_a_command_is_there_for_the_next(self):
        self.assertIn('now in a/b.', self.type('mkdir -p a/b; cd "$_"; echo "now in ${PWD#"$HOME/"}."'))

    def test_a_long_history_stays_whole(self):
        history = self.home / '.bash_history'
        lines = [f'echo {n}' for n in range(30000)]
        history.write_text('\n'.join([*lines, '']))
        self.type('true', own='HISTSIZE=-1\nHISTFILESIZE=-1')
        self.assertEqual(history.read_text().splitlines()[:30000], lines)


if __name__ == '__main__':
    unittest.main()
