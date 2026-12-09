#!/usr/bin/env python3
"""Generate the development (Devel) app icon from the release one.

Adds the yellow-and-black "under construction" band across the bottom of the
icon, limited to the icon's own shape, the way GNOME's icon tools mark
development builds. It uses only a plain vector <mask>, with no filters and no
embedded bitmaps, because many icon renderers outside GTK (Qt's QtSvg among
them) draw a mask built from an embedded image as a solid black square, and
QtSvg ignores <clipPath> entirely.

Usage:
    build-aux/make-devel-icon.py data/com.tecncr.Corer.svg \
        data/com.tecncr.Corer.Devel.svg

Rerun it whenever the release icon changes, and copy the result to
data/icons/hicolor/scalable/apps/ as well.
"""

import copy
import sys
import xml.etree.ElementTree as ET

SVG_NS = 'http://www.w3.org/2000/svg'
SHAPES = {'path', 'rect', 'circle', 'ellipse', 'polygon', 'polyline', 'g', 'use'}
PAINT_ATTRS = ('fill', 'fill-opacity', 'opacity', 'stroke', 'style')

# The band covers the bottom 37% of a 128x128 icon at 80% opacity.
BAND_GRADIENT = (
    '<linearGradient xmlns="{ns}" id="devel-band-gradient"'
    ' gradientTransform="matrix(0 0.37 -0.98462 0 295.38501 -30.360001)"'
    ' gradientUnits="userSpaceOnUse" x1="300" x2="428" y1="235" y2="235">'
    '<stop offset="0" stop-color="#f9f06b"/>'
    '<stop offset="1" stop-color="#f5c211"/>'
    '</linearGradient>'
).format(ns=SVG_NS)
BAND = (
    '<g xmlns="{ns}" opacity="0.8"><g mask="url(#devel-band-mask)">'
    '<path d="m 128 80.640625 v 47.359375 h -128 v -47.359375 z"'
    ' fill="url(#devel-band-gradient)"/>'
    '<path d="m 13.308594 80.640625 l 47.355468 47.359375 h 21.214844'
    ' l -47.359375 -47.359375 z m 42.421875 0 l 47.363281 47.359375'
    ' h 21.214844 l -47.363282 -47.359375 z m 42.429687 0 l 29.839844'
    ' 29.839844 v -21.210938 l -8.628906 -8.628906 z m -98.160156 7.90625'
    ' v 21.214844 l 18.238281 18.238281 h 21.214844 z"/>'
    '</g></g>'
).format(ns=SVG_NS)


def local(tag):
    return tag.rsplit('}', 1)[-1]


def whiten(element):
    """Return a copy of a shape that paints solid white, for use in a mask."""
    shape = copy.deepcopy(element)
    for node in shape.iter():
        for attr in PAINT_ATTRS:
            node.attrib.pop(attr, None)
        if local(node.tag) != 'g':
            node.set('fill', '#ffffff')
    return shape


def main(src, dst):
    ET.register_namespace('', SVG_NS)
    ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
    root = ET.parse(src).getroot()
    if root.get('viewBox', '').split() != ['0', '0', '128', '128']:
        sys.exit('expected a 128x128 viewBox in ' + src)
    for node in root.iter():
        if local(node.tag) in ('mask', 'filter', 'image', 'clipPath'):
            sys.exit(f'{src} contains a <{local(node.tag)}>: export it '
                     'without masks or filters first')

    shapes = [el for el in root if local(el.tag) in SHAPES]

    defs = root.find(f'{{{SVG_NS}}}defs')
    if defs is None:
        defs = ET.Element(f'{{{SVG_NS}}}defs')
        root.insert(0, defs)
    defs.append(ET.fromstring(BAND_GRADIENT))
    mask = ET.SubElement(defs, f'{{{SVG_NS}}}mask', id='devel-band-mask')
    mask.extend(whiten(el) for el in shapes)

    root.append(ET.fromstring(BAND))
    ET.indent(root, space='    ')
    ET.ElementTree(root).write(dst, encoding='UTF-8', xml_declaration=True)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
