"""Writes the Uremot mark as a font of two glyphs, UremotMark, because the bar draws text and not images. The name has no
hyphen: fontconfig reads one as the start of a size.

U+E900 is the U's body and U+E901 the cursor block (the mark's SVG has a viewBox of 48x50), so the bar colours
the block on its own, for the agent's state. The body's advance stops where the block begins, and the
block glyph follows it, so `` composes the mark exactly.

Run at image build by desktop-assets.sh: python3 mark-font.py <out.otf>
"""
import sys

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen

S = 20  # font units per SVG unit: the mark is 50 units tall and fills the 1000-unit em
K = 0.5523  # a quarter circle as one cubic


def y(v):
    return (50 - v) * S


def x(v):
    return v * S


def arc_bottom(pen, cx, cy, r, left_to_right):
    """Half circle under (cx, cy) in SVG units, as two quarter cubics."""
    if left_to_right:
        pts = [(cx - r, cy), (cx, cy + r), (cx + r, cy)]
    else:
        pts = [(cx + r, cy), (cx, cy + r), (cx - r, cy)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if y1 > y0:  # going down: leave horizontally... vertically
            c1, c2 = (x0, y0 + K * (y1 - y0)), (x1 - K * (x1 - x0), y1)
        else:  # coming up
            c1, c2 = (x0 + K * (x1 - x0), y0), (x1, y1 - K * (y1 - y0))
        pen.curveTo((x(c1[0]), y(c1[1])), (x(c2[0]), y(c2[1])), (x(x1), y(y1)))


def body():
    # the stroked path M5.5 0 V26 A18.5 18.5 0 0 0 42.5 26 V22 at width 11: outer edge r=24, inner r=13
    pen = T2CharStringPen(x(37), None)
    pen.moveTo((x(0), y(0)))
    pen.lineTo((x(0), y(26)))
    arc_bottom(pen, 24, 26, 24, True)
    pen.lineTo((x(48), y(22)))
    pen.lineTo((x(37), y(22)))
    pen.lineTo((x(37), y(26)))
    arc_bottom(pen, 24, 26, 13, False)
    pen.lineTo((x(11), y(0)))
    pen.closePath()
    return pen.getCharString()


def block():
    pen = T2CharStringPen(x(11) + 2 * S, None)
    pen.moveTo((0, y(0)))
    pen.lineTo((0, y(17)))
    pen.lineTo((x(11), y(17)))
    pen.lineTo((x(11), y(0)))
    pen.closePath()
    return pen.getCharString()


def empty():
    pen = T2CharStringPen(0, None)
    return pen.getCharString()


def main(out):
    fb = FontBuilder(1000, isTTF=False)
    names = ['.notdef', 'mark-body', 'mark-block']
    fb.setupGlyphOrder(names)
    fb.setupCharacterMap({0xE900: 'mark-body', 0xE901: 'mark-block'})
    fb.setupCFF('UremotMark', {'FullName': 'UremotMark'},
                {'.notdef': empty(), 'mark-body': body(), 'mark-block': block()}, {})
    fb.setupHorizontalMetrics({'.notdef': (0, 0), 'mark-body': (x(37), 0), 'mark-block': (x(11) + 2 * S, 0)})
    fb.setupHorizontalHeader(ascent=1000, descent=0)
    fb.setupNameTable({'familyName': 'UremotMark', 'styleName': 'Regular'})
    fb.setupOS2(sTypoAscender=1000, sTypoDescender=0, usWinAscent=1000, usWinDescent=0)
    fb.setupPost()
    fb.save(out)


if __name__ == '__main__':
    main(sys.argv[1])
