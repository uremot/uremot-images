#!/bin/sh
# The bar's icon font, the Uremot mark as a font, and a shorter list of programs in the launcher. Runs once, when the
# image is built. The download is pinned by version and sha256.
#
# Usage: desktop-assets.sh <mark-font.py>
set -eux
LUCIDE_VERSION=1.65.0
LUCIDE_SHA256=d775e4778eb625d20335c38dffc9fedb9c47b03f1c9893c685087c9f592ba630

tmp=$(mktemp -d)
apt-get update
apt-get install -y --no-install-recommends python3-fonttools

curl -fsSL "https://registry.npmjs.org/lucide-static/-/lucide-static-$LUCIDE_VERSION.tgz" -o "$tmp/lucide.tgz"
echo "$LUCIDE_SHA256  $tmp/lucide.tgz" | sha256sum -c -
tar -xzf "$tmp/lucide.tgz" -C "$tmp" package/LICENSE package/font/lucide.ttf
install -d /usr/share/fonts/truetype/lucide
install -m 0644 "$tmp/package/font/lucide.ttf" "$tmp/package/LICENSE" /usr/share/fonts/truetype/lucide/
fc-cache -f

install -d /usr/share/fonts/opentype/uremot
python3 "$1" /usr/share/fonts/opentype/uremot/uremot-mark.otf
fc-cache -f
fc-list | grep -q UremotMark

# rofi's own entries are tools for configuring rofi, not apps; an override with the same desktop-file ID wins
install -d /usr/local/share/applications
for entry in rofi rofi-theme-selector; do
    printf '[Desktop Entry]\nType=Application\nName=%s\nNoDisplay=true\n' "$entry" > "/usr/local/share/applications/$entry.desktop"
done

# Thunar is Files: its main entry renamed, with its Exec, Icon and MimeType kept, and every other entry it ships
# (Bulk Rename, its settings, any a later version adds) hidden the same way
for entry in $(dpkg -L thunar | sed -n 's|^/usr/share/applications/\(.*\)\.desktop$|\1|p'); do
    [ "$entry" = thunar ] && continue
    printf '[Desktop Entry]\nType=Application\nName=%s\nNoDisplay=true\n' "$entry" > "/usr/local/share/applications/$entry.desktop"
done
awk '/^\[/ { main = ($0 == "[Desktop Entry]") }
     main && /^Name(\[[^]]*\])?=/ { if (!named) print "Name=Files"; named = 1; next }
     { print }' /usr/share/applications/thunar.desktop > /usr/local/share/applications/thunar.desktop

# fails the build unless rofi's drun list, as rofi reads it (the first data directory with a desktop-file ID wins;
# NoDisplay and Hidden entries are not listed), holds exactly one Thunar entry: Files, launching Thunar as before
python3 - <<'CHECK'
import configparser, os, sys

def entry(path):
    parser = configparser.RawConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    parser.read(path, encoding='utf-8')
    return dict(parser['Desktop Entry']) if parser.has_section('Desktop Entry') else {}

listed = {}
for data in ('/usr/local/share', '/usr/share'):
    root = os.path.join(data, 'applications')
    for dirpath, _, names in os.walk(root):
        for name in names:
            if name.endswith('.desktop'):
                path = os.path.join(dirpath, name)
                listed.setdefault(os.path.relpath(path, root).replace('/', '-'), path)
visible = {}
for desktop_id, path in listed.items():
    fields = entry(path)
    if fields.get('NoDisplay') != 'true' and fields.get('Hidden') != 'true':
        visible[desktop_id] = fields
thunar = {i: f for i, f in visible.items() if 'thunar' in i.lower() or 'thunar' in f.get('Exec', '').lower()}
names = sorted(f.get('Name', '') for f in thunar.values())
original = entry('/usr/share/applications/thunar.desktop')
files = thunar.get('thunar.desktop', {})
kept = all(files.get(key) == original.get(key) for key in ('Exec', 'Icon', 'MimeType'))
if list(thunar) != ['thunar.desktop'] or names != ['Files'] or not kept:
    sys.exit(f'the launcher lists these Thunar entries: {sorted(thunar)} named {names}, Exec/Icon/MimeType kept: {kept}')
CHECK

rm -rf "$tmp"
apt-get purge -y python3-fonttools
apt-get autoremove -y
apt-get clean -y
rm -rf /var/lib/apt/lists/* /var/cache/apt/*
