"""Every screen size in xorg.conf is one that X keeps, and the common small ones are there.

X drops a size it can't use and says so only in its log. The rules below are X's own.
"""
from pathlib import Path
import re
import unittest

CONF = Path(__file__).resolve().parents[1] / 'images/base/rootfs/etc/uremot/xorg.conf'
# The dummy driver refused 312.25 MHz and kept 277.36.
MAX_CLOCK_MHZ = 300.0
PANE_SIZES = ('1280x1024', '1024x1024', '768x1024')


def modelines(text):
    """Each Modeline's name and its timings: clock, then h and v display, sync start, sync end and total."""
    found = {}
    for name, fields in re.findall(r'^\s*Modeline\s+"([^"]+)"\s+([\d.\s]+)', text, re.M):
        values = fields.split()
        found[name] = (float(values[0]), *map(int, values[1:9]))
    return found


def modes(text):
    line = re.search(r'^\s*Modes\s+(.*)$', text, re.M).group(1)
    return re.findall(r'"([^"]+)"', line)


def refused(timings):
    """Why X would drop a mode with these timings, or None when it keeps it."""
    clock, hdisplay, hsync_start, hsync_end, htotal, vdisplay, vsync_start, vsync_end, vtotal = timings
    if not hdisplay <= hsync_start <= hsync_end <= htotal:
        return 'illegal horizontal timings'
    if not vdisplay <= vsync_start <= vsync_end <= vtotal:
        return 'illegal vertical timings'
    if clock > MAX_CLOCK_MHZ:
        return 'bad mode clock'
    return None


class XorgModesTests(unittest.TestCase):
    def setUp(self):
        text = CONF.read_text()
        self.modelines = modelines(text)
        self.modes = modes(text)

    def test_every_modeline_is_one_x_keeps(self):
        dropped = {name: refused(t) for name, t in self.modelines.items() if refused(t)}
        self.assertEqual(dropped, {})

    def test_every_mode_fits_the_virtual_screen(self):
        width, height = map(int, re.search(r'^\s*Virtual\s+(\d+)\s+(\d+)', CONF.read_text(), re.M).groups())
        self.assertEqual({n for n, t in self.modelines.items() if t[1] > width or t[5] > height}, set())

    def test_the_desk_boots_at_1280x1024_at_30(self):
        self.assertEqual(self.modes[0], '1280x1024_30.00')

    def test_the_side_panes_sizes_are_offered_at_30_and_60(self):
        for size in PANE_SIZES:
            for rate in ('30.00', '60.00'):
                self.assertIn(f'{size}_{rate}', self.modelines)


if __name__ == '__main__':
    unittest.main()
