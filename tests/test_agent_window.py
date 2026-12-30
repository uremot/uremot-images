"""UremotOS's agent window and the mark in its bar: what a click opens, and which colour each state of the agent has.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'images/uremot-os/rootfs/usr/local/bin/uremot-agent-window'
COLORS = {'FG': 'fg', 'MUTED': 'muted', 'BG': 'bg', 'URGENT': 'urgent', 'ACCENT': 'accent', 'WORKING': 'working',
          'STUCK': 'stuck'}


def mark(block):
    """The brand mark in the bar's font 5: its body in fg, its cursor block in the state's colour."""
    return f'%{{O10}}%{{T5}}%{{Ffg}}\ue900%{{F{block}}}\ue901%{{F-}}%{{T-}}%{{O10}}'


def snapshot(availability='ready', chip='working', fresh=True, attention=None):
    return json.dumps({'version': 1, 'availability': availability, 'fresh': fresh,
                       'state': {'chip': chip, 'attention': attention} if chip else None})


class AgentWindowTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ['rm', '-rf', str(self.root)])
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.calls = self.root / 'calls'
        fakes = {
            # `session` answers one snapshot; `--watch` streams the case's lines, then holds
            'uremot': f'if [ -f {self.root}/legacy ] && [[ "$*" == "agent session"* ]]; then\n'
                      f'  [ "$*" != "agent session --local" ] || exit 2\n'
                      f'  [ -z "$UREMOT_AGENT_KEY" ] && [ "$UREMOT_API_ORIGIN" = local-only ] || exit 1\n'
                      f'fi\ncase "$*" in\n'
                      f'"agent session"|"agent session --local") echo "$*" >> {self.root}/reads; cat {self.root}/once ;;\n'
                      f'"agent session --watch") while IFS= read -r l; do echo "$l"; sleep 0.3; done < {self.root}/watch;'
                      f' sleep 30 ;;\n'
                      # attach refuses with its reason when the case asks it to
                      f'"agent attach") [ "$UREMOT_AGENT_WINDOW" = 1 ] || exit 2; [ -f {self.root}/refuse ] || exit 0; echo "The agent is starting." >&2; exit 3 ;;\n'
                      f'esac\n',
            # the agent's window is open while the case's `open` file exists
            'i3-msg': f'case "$*" in *get_tree*) if [ -f {self.root}/open ]; then'
                      f' echo \'{{"nodes": [{{"window_properties": {{"instance": "uremot-agent"}}}}]}}\';'
                      f' else echo \'{{"nodes": []}}\'; fi ;; esac\n',
            'setsid': f'[ "$1" = -f ] && shift; "$@"\n',
            # the window runs its command, with no keyboard: what it leaves on screen goes to window-out
            'alacritty': f'echo "alacritty $*" >> {self.calls}; while [ "$1" != -e ]; do shift; done; shift;'
                         f' "$@" < /dev/null >> {self.root}/window-out 2>&1\n',
            'rofi': f'echo "rofi $*" >> {self.calls}; exit 1\n',
        }
        for name, body in fakes.items():
            (self.bin / name).write_text('#!/bin/bash\n' + body)
            (self.bin / name).chmod(0o755)
        os.symlink('/usr/bin/jq', self.bin / 'jq')
        self.env = dict(os.environ, HOME=str(self.root), PATH=f'{self.bin}:/usr/bin:/bin', UREMOT_AGENT_KEY='desk-key',
                        **COLORS)

    def run_window(self, *args):
        # alacritty by the absolute path the script names: the fake stands in for it through a copy of the script
        script = self.root / 'agent-window.sh'
        script.write_text(SCRIPT.read_text().replace('/usr/bin/alacritty', str(self.bin / 'alacritty')))
        return subprocess.run(['bash', str(script), *args], env=self.env, capture_output=True, text=True, timeout=30)

    def opened(self):
        return self.calls.read_text().splitlines() if self.calls.exists() else []

    def test_alt_g_opens_agent_start_s_attach_where_boot_left_no_window_script(self):
        (self.root / 'once').write_text(snapshot())
        self.assertEqual(self.run_window('toggle').returncode, 0)
        [opened] = self.opened()
        self.assertTrue(opened.endswith(' attach uremot agent attach'), opened)
        self.assertEqual((self.root / 'reads').read_text().splitlines(), ['agent session --local'])

    def test_a_refused_attach_keeps_its_reason_on_screen_and_a_detach_closes(self):
        # "needs you" was a refused start, and the window closed with attach's refusal, so a click flickered
        (self.root / 'once').write_text(snapshot(availability='starting', chip='starting'))
        (self.root / 'refuse').write_text('')
        self.run_window('toggle')
        shown = (self.root / 'window-out').read_text()
        self.assertEqual(shown, 'The agent is starting.\n')

        (self.root / 'refuse').unlink()
        (self.root / 'window-out').unlink()
        self.run_window('toggle')
        self.assertEqual((self.root / 'window-out').read_text(), '')

    def test_alt_g_on_an_older_runtime_suppresses_both_the_key_and_api_origin(self):
        (self.root / 'legacy').touch()
        (self.root / 'once').write_text(snapshot())
        self.assertEqual(self.run_window('toggle').returncode, 0)
        [opened] = self.opened()
        self.assertTrue(opened.endswith(' attach uremot agent attach'), opened)

    def test_alt_g_opens_nothing_on_a_desk_with_no_agent(self):
        (self.root / 'once').write_text(snapshot(availability='absent', chip=None))
        self.assertEqual(self.run_window('toggle').returncode, 0)
        self.assertEqual(self.opened(), [])

    def test_the_mark_opens_the_agent_where_there_is_one_and_the_menu_where_there_is_none(self):
        (self.root / 'once').write_text(snapshot())
        self.assertEqual(self.run_window('click').returncode, 0)
        [opened] = self.opened()
        self.assertTrue(opened.endswith(' attach uremot agent attach'), opened)
        self.assertEqual((self.root / 'reads').read_text().splitlines(), ['agent session --local'])

        self.calls.unlink()
        (self.root / 'once').write_text(snapshot(availability='absent', chip=None))
        self.assertEqual(self.run_window('click').returncode, 0)
        menu = self.opened()  # the theme string spans lines
        self.assertTrue(menu[0].startswith('rofi -dmenu'), menu)
        self.assertNotIn('alacritty', ' '.join(menu))
        self.assertEqual(self.run_window('bar').stdout.strip(), mark('accent'))  # the mark alone, no words

    def test_a_legacy_boot_s_leftover_window_script_is_not_what_opens(self):
        # the copy an older boot left attached to the Python supervisor's session
        window = self.root / 'agent-logs/tools/herdr/window.sh'
        window.parent.mkdir(parents=True)
        window.write_text('echo working\n')
        (self.root / 'once').write_text(snapshot())
        self.run_window('toggle')
        [opened] = self.opened()
        self.assertTrue(opened.endswith(' attach uremot agent attach'), opened)

    def test_the_bar_follows_the_session_stream(self):
        (self.root / 'watch').write_text('\n'.join([snapshot(chip='working'), snapshot(chip='blocked'),
                                                    snapshot(chip='working', fresh=False),
                                                    snapshot(availability='refused', chip=None)]) + '\n')
        script = self.root / 'agent-window.sh'
        script.write_text(SCRIPT.read_text())
        bar = subprocess.Popen(['bash', str(script), 'bar', '--tail'], env=self.env, stdout=subprocess.PIPE,
                               text=True, start_new_session=True)
        labels, deadline = [], time.time() + 10
        while time.time() < deadline and len(set(labels)) < 3:
            labels.append(bar.stdout.readline().strip())
        os.killpg(bar.pid, 9)
        bar.wait()
        bar.stdout.close()
        self.assertEqual(labels[0], mark('working') + 'agent %{Fworking}working%{F-}')  # green, as the Console
        # blocked, and a refused start
        self.assertIn('%{Burgent}%{O10}%{T5}%{Fbg}\ue900\ue901%{T-}%{O10}agent needs you%{O10}%{F-}%{B-}', labels)
        # a stale reading is not shown as current
        self.assertIn(mark('muted') + '%{Fmuted}agent unknown%{F-}', labels)

    def test_a_state_word_reaches_the_bar_only_from_the_known_list(self):
        # polybar runs the command an action tag names, so a state is never written into the bar as it came
        (self.root / 'once').write_text(snapshot(chip='idle'))
        self.assertEqual(self.run_window('bar').stdout.strip(), mark('accent') + 'agent %{Fmuted}idle%{F-}')  # cyan, as the Console
        for chip, word in [('exited', 'stopped'), ('%{A1:touch /tmp/x:}x%{A}', 'unknown')]:
            (self.root / 'once').write_text(snapshot(chip=chip))
            self.assertEqual(self.run_window('bar').stdout.strip(), mark('muted') + f'%{{Fmuted}}agent {word}%{{F-}}')

    def test_held_chat_delivery_is_distinct_from_missing_activity(self):
        for fresh, attention, expected in [(True, None, 'check chat'), (False, None, 'unknown'),
                                           (True, 'stalled_on_call', 'stuck')]:
            report = json.loads(snapshot(chip='unknown', fresh=fresh, attention=attention))
            report['state']['reason'] = 'native_delivery_held'
            (self.root / 'once').write_text(json.dumps(report))
            self.assertIn(expected, self.run_window('bar').stdout)

    def test_only_fresh_attention_takes_precedence_over_the_chip(self):
        for chip, attention, fresh, label in [
            ('working', 'screen_frozen', True, 'agent %{Fstuck}stuck%{F-}'),
            ('starting', 'start_stuck', True, 'agent %{Fstuck}stuck%{F-}'),
            ('working', 'supervisor_deaf', True, 'agent %{Furgent}check chat%{F-}'),
            ('exited', 'harness_exited', True, 'agent %{Furgent}check chat%{F-}'),
            ('blocked', 'blocked_long', True, 'agent needs you'),
            ('starting', None, True, 'agent %{Fworking}starting%{F-}'),
            ('working', 'screen_frozen', False, 'agent unknown'),
            ('working', '%{A1:touch /tmp/x:}x%{A}', True, 'agent unknown'),
        ]:
            with self.subTest(chip=chip, attention=attention, fresh=fresh):
                (self.root / 'once').write_text(snapshot(chip=chip, attention=attention, fresh=fresh))
                bar = self.run_window('bar').stdout.strip()
                self.assertIn(label, bar)
                self.assertNotIn('%{A', bar)

    def test_an_open_window_keeps_the_state_live_and_underlines_it_unbroken(self):
        # The owner's report (1.21.0): with the agent's window open the mark stayed `agent idle · open` while the
        # agent worked. The open label follows the stream like any other, and polybar draws no underline under an
        # offset, so none sits inside it.
        (self.root / 'open').touch()
        (self.root / 'watch').write_text('\n'.join([snapshot(chip='idle'), snapshot(chip='working')]) + '\n')
        script = self.root / 'agent-window.sh'
        script.write_text(SCRIPT.read_text())
        bar = subprocess.Popen(['bash', str(script), 'bar', '--tail'], env=self.env, stdout=subprocess.PIPE,
                               text=True, start_new_session=True)
        labels, deadline = [], time.time() + 10
        while time.time() < deadline and not any('working' in label for label in labels):
            labels.append(bar.stdout.readline().strip())
        os.killpg(bar.pid, 9)
        bar.wait()
        bar.stdout.close()
        mark_open = lambda block: f'%{{O10}}%{{uaccent}}%{{+u}}%{{T5}}%{{Ffg}}\ue900%{{F{block}}}\ue901%{{F-}}%{{T-}}  '
        self.assertEqual(labels[0], mark_open('accent') + 'agent %{Fmuted}idle · open%{F-}%{-u}')
        self.assertEqual(labels[-1], mark_open('working') + 'agent %{Fworking}working · open%{F-}%{-u}')
        for label in labels:
            underlined = label[label.index('%{+u}'):label.index('%{-u}')]
            self.assertNotIn('%{O', underlined, label)


if __name__ == '__main__':
    unittest.main()
