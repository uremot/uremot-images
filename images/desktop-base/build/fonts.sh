#!/bin/sh
# The Uremot look's fonts, one licence-safe set for every desk that wears it (UremotOS, XFCE, KDE), run once at image
# build after fonts.conf is in /etc/fonts/conf.d: Geist (OFL), the UI's face, from the `geist` npm package, pinned by
# version and sha256 and checked before anything is unpacked; JetBrains Mono (OFL), the terminals'; FreeMono (GPL
# with the font exception) for the symbols JetBrains Mono lacks. Noto Color Emoji (OFL) and Liberation come with the
# base. The build fails unless each generic family resolves to its face.
set -eux
GEIST_VERSION=1.9.0
GEIST_SHA256=80c7cd136d43444d26a3d6aa425e0b957d1962993e76d97716731e7dc32f14c6

tmp=$(mktemp -d)

curl -fsSL "https://registry.npmjs.org/geist/-/geist-$GEIST_VERSION.tgz" -o "$tmp/geist.tgz"
echo "$GEIST_SHA256  $tmp/geist.tgz" | sha256sum -c -
tar -xzf "$tmp/geist.tgz" -C "$tmp" package/LICENSE.txt \
    package/dist/fonts/geist-sans/Geist-Regular.ttf \
    package/dist/fonts/geist-sans/Geist-Medium.ttf \
    package/dist/fonts/geist-sans/Geist-SemiBold.ttf
install -d /usr/share/fonts/truetype/geist
install -m 0644 "$tmp"/package/dist/fonts/geist-sans/*.ttf "$tmp/package/LICENSE.txt" /usr/share/fonts/truetype/geist/
fc-cache -f

fc-match -f '%{family[0]}\n' sans-serif | grep -qx 'Geist'
fc-match -f '%{family[0]}\n' monospace | grep -qx 'JetBrains Mono'
fc-match -f '%{family[0]}\n' emoji | grep -qx 'Noto Color Emoji'
fc-list | grep -q 'FreeMono'
fc-list | grep -q 'Liberation'

rm -rf "$tmp"
