# MenuTitle: Check / copy missing anchors into bracket layers
# -*- coding: utf-8 -*-
# A bracket layer becomes its own glyph (e.g. J.BRACKET.varAlt01) in the exported font. If it lacks the anchors
# of the master layer (top, bottom ...), marks do not attach to it. This macro lists the bracket layers whose
# anchors differ from their master layer, and (FIX = True) copies the missing anchors from the master layer.
# DRY_RUN = True only prints. Check the anchor positions afterwards: they are copied as they are.
# Nothing is saved.
from Foundation import NSPoint
from GlyphsApp import *

DRY_RUN = True
GLYPHS = []                 # empty = all glyphs, or e.g. ["J", "j"]

font = Glyphs.font

def is_bracket(l):
    try:
        return bool(l.attributes and l.attributes.get("axisRules"))
    except Exception:
        return False

names = GLYPHS or [g.name for g in font.glyphs]
n_layers = n_added = 0
for name in names:
    g = font.glyphs[name]
    if g is None:
        print("no such glyph: " + name); continue
    for l in g.layers:
        if l.layerId == l.associatedMasterId or not is_bracket(l):
            continue
        master = g.layers[l.associatedMasterId]
        have = set(a.name for a in l.anchors)
        want = set(a.name for a in master.anchors)
        missing = sorted(want - have)
        if not missing:
            continue
        n_layers += 1
        print("%-26s %-34s missing anchors: %s" % (name, l.name, missing))
        if not DRY_RUN:
            for an in missing:
                p = master.anchors[an].position
                l.anchors[an] = GSAnchor(an, NSPoint(p.x, p.y))
                n_added += 1
print("bracket layers with missing anchors: %d" % n_layers)
print("DRY_RUN = True: nothing changed." if DRY_RUN else "added %d anchors. Check their positions. Not saved." % n_added)
