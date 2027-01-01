"""The terminals of XFCE and KDE have UremotOS's colours and font, so the same output looks the same on every desk.
"""
from configparser import RawConfigParser
from pathlib import Path
import tomllib
import unittest
from xml.etree import ElementTree

IMAGES = Path(__file__).resolve().parents[1] / 'images'
NAMES = ['black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white']


def ini(path):
    parser = RawConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    parser.read(path, encoding='utf-8')
    return parser


def rgb(hex_colour):
    return ','.join(str(int(hex_colour[i:i + 2], 16)) for i in (1, 3, 5))


class DeskTerminals(unittest.TestCase):
    def setUp(self):
        colours = tomllib.loads((IMAGES / 'uremot-os/rootfs/etc/xdg/alacritty/alacritty.toml').read_text())['colors']
        self.normal = [colours['normal'][name] for name in NAMES]
        self.bright = [colours['bright'][name] for name in NAMES]
        self.background = colours['primary']['background']
        self.foreground = colours['primary']['foreground']
        self.cursor = colours['cursor']['cursor']

    def test_xfce4_terminal_is_uremotos_terminal(self):
        channel = IMAGES / 'xfce/rootfs/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-terminal.xml'
        config = {value.get('name'): value.get('value') for value in ElementTree.parse(channel).iter('property')}
        self.assertEqual(config['color-palette'].split(';'), self.normal + self.bright)
        self.assertEqual((config['color-background'], config['color-foreground'], config['color-cursor']),
                         (self.background, self.foreground, self.cursor))
        self.assertTrue(config['font-name'].startswith('JetBrains Mono '))

    def test_konsole_is_uremotos_terminal_by_default(self):
        scheme = ini(IMAGES / 'kde/home/.local/share/konsole/Uremot.colorscheme')
        for index in range(8):
            self.assertEqual(scheme[f'Color{index}']['Color'], rgb(self.normal[index]), index)
            self.assertEqual(scheme[f'Color{index}Intense']['Color'], rgb(self.bright[index]), index)
        self.assertEqual(scheme['Background']['Color'], rgb(self.background))
        self.assertEqual(scheme['Foreground']['Color'], rgb(self.foreground))
        profile = ini(IMAGES / 'kde/home/.local/share/konsole/Uremot.profile')
        self.assertEqual(profile['Appearance']['ColorScheme'], 'Uremot')
        self.assertTrue(profile['Appearance']['Font'].startswith('JetBrains Mono,'))
        self.assertEqual(ini(IMAGES / 'kde/home/.config/konsolerc')['Desktop Entry']['DefaultProfile'], 'Uremot.profile')


if __name__ == '__main__':
    unittest.main()
