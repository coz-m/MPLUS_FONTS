# MenuTitle: Create dotted circle (U+25CC) with anchors
# -*- coding: utf-8 -*-
# Creates the glyph uni25CC in every master: DOTS round dots on a ring of the same outer diameter in all masters.
# Dot sizes: DOT_DIAMETER per weight name (None = as large as possible, leaving GAP_AT_MAX between dots).
# Adds the base anchors that the combining marks of the font need (copied from O / other letters, measured from
# the centre of that letter). Side bearings are =O, kerning groups are copied from O.
# DRY_RUN = True only prints the plan. Nothing is saved.
from Foundation import NSPoint
from GlyphsApp import *
import math

DRY_RUN = True
NAME = "uni25CC"
DOTS = 12
RING_OUTER_DIAMETER = 770
DOT_DIAMETER = {"Thin": 40, "Medium": 120, "Black": None}     # None = largest possible
GAP_AT_MAX = 8
DELETE_EXISTING = True
BASE_CANDIDATES = ["O", "o", "A", "a", "I", "i", "U", "u", "E", "e", "C", "c", "S", "s", "T", "t"]
K = 0.5522847498

font = Glyphs.font

existing = font.glyphs[NAME]
if existing is not None:
    if DELETE_EXISTING:
        print("%s exists and will be deleted first." % NAME)
    else:
        raise Exception(NAME + " already exists.")
for g in font.glyphs:
    if g.unicode == "25CC" and g.name != NAME:
        raise Exception("another glyph has U+25CC: " + g.name)

def mark_anchor_names():
    names = set()
    for g in font.glyphs:
        if g.category == "Mark" or g.name.endswith("comb"):
            for m in font.masters:
                for a in g.layers[m.id].anchors:
                    if a.name.startswith("_"):
                        names.add(a.name[1:])
    return sorted(names)

needed = mark_anchor_names()
print("anchors needed by the combining marks: %s" % needed)

def circle(cx, cy, r):
    p = GSPath()
    k = K * r
    pts = [
        ((cx + r, cy + k), GSOFFCURVE), ((cx + k, cy + r), GSOFFCURVE), ((cx, cy + r), GSCURVE),
        ((cx - k, cy + r), GSOFFCURVE), ((cx - r, cy + k), GSOFFCURVE), ((cx - r, cy), GSCURVE),
        ((cx - r, cy - k), GSOFFCURVE), ((cx - k, cy - r), GSOFFCURVE), ((cx, cy - r), GSCURVE),
        ((cx + k, cy - r), GSOFFCURVE), ((cx + r, cy - k), GSOFFCURVE), ((cx + r, cy), GSCURVE),
    ]
    for (x, y), t in pts:
        n = GSNode(NSPoint(x, y), t)
        if t == GSCURVE:
            n.smooth = True
        p.nodes.append(n)
    p.closed = True
    return p

R_OUT = RING_OUTER_DIAMETER / 2.0
c = 2 * math.sin(math.pi / DOTS)
plan = []
for m in font.masters:
    o = font.glyphs["O"].layers[m.id]
    weight = m.name.split()[0]
    d = DOT_DIAMETER.get(weight)
    r = (c * R_OUT - GAP_AT_MAX) / (c + 2) if d is None else d / 2.0
    ring = R_OUT - r
    chord = c * ring
    lsb = o.bounds.origin.x
    rsb = o.width - (o.bounds.origin.x + o.bounds.size.width)
    width = lsb + RING_OUTER_DIAMETER + rsb
    cx = lsb + R_OUT
    cy = o.bounds.origin.y + o.bounds.size.height / 2.0
    anchors = {}
    for name in needed:
        for cand in BASE_CANDIDATES:
            gl = font.glyphs[cand]
            if gl is not None and gl.layers[m.id].anchors[name] is not None:
                a = gl.layers[m.id].anchors[name]
                gb = gl.layers[m.id].bounds
                anchors[name] = (cx + (a.position.x - (gb.origin.x + gb.size.width / 2.0)), a.position.y)
                break
    plan.append((m, r, cx, cy, ring, width, anchors))
    missing = [n for n in needed if n not in anchors]
    print("%-12s dot diameter %.0f  ring R %.0f  gap between dots %.1f  LSB %.0f RSB %.0f width %.0f  anchors %d/%d %s" % (
        m.name, 2 * r, ring, chord - 2 * r, lsb, rsb, width, len(anchors), len(needed),
        ("MISSING: %s" % missing) if missing else ""))

if not DRY_RUN:
    if existing is not None:
        del font.glyphs[NAME]
    g = GSGlyph(NAME)
    font.glyphs.append(g)
    g.unicode = "25CC"
    for m, r, cx, cy, ring, width, anchors in plan:
        layer = g.layers[m.id]
        layer.width = width
        for i in range(DOTS):
            ang = 2 * math.pi * i / DOTS + math.pi / 2
            layer.shapes.append(circle(cx + ring * math.cos(ang), cy + ring * math.sin(ang), r))
        for name, (x, y) in anchors.items():
            layer.anchors[name] = GSAnchor(name, NSPoint(x, y))
    o_glyph = font.glyphs["O"]
    g.leftMetricsKey = "=O"
    g.rightMetricsKey = "=O"
    g.leftKerningGroup = o_glyph.leftKerningGroup
    g.rightKerningGroup = o_glyph.rightKerningGroup
    for l in g.layers:
        try:
            l.syncMetrics()
        except Exception:
            pass
    print("created %s: %d dots, %d masters, kerning groups L=%s R=%s. Not saved." % (
        NAME, DOTS, len(plan), g.leftKerningGroup, g.rightKerningGroup))
else:
    print("DRY_RUN = True: nothing changed.")
