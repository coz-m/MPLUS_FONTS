#!/usr/bin/env python3
"""Which glyph does a variable font really use at a given axis position? (reads the GSUB FeatureVariations, read-only)

Usage:
    python3 check_rvrn.py font.ttf GLYPH [GLYPH ...] [--wght 500] [--morf 0,10,20,29,31,45,60]

For every MORF value it prints the glyph that the first matching FeatureVariations record substitutes
(or the glyph itself when nothing matches).  Values are USER coordinates (the numbers in fvar).
"""
import argparse, sys
from fontTools.ttLib import TTFont
from fontTools.varLib.models import normalizeValue, piecewiseLinearMap

ap = argparse.ArgumentParser()
ap.add_argument("font")
ap.add_argument("glyphs", nargs="+")
ap.add_argument("--wght", type=float, default=None, help="weight (default: the font's default)")
ap.add_argument("--morf", default="0,10,20,29,31,45,60")
ap.add_argument("--axes", default="wght,MORF", help="axis tags: weight axis, morph axis")
args = ap.parse_args()

font = TTFont(args.font)
fvar = font["fvar"]
axes = {a.axisTag: a for a in fvar.axes}
order = [a.axisTag for a in fvar.axes]
avar = font["avar"].segments if "avar" in font else {}
wtag, mtag = args.axes.split(",")

def normalize(tag, value):
    a = axes[tag]
    v = normalizeValue(value, (a.minValue, a.defaultValue, a.maxValue))
    if tag in avar:
        v = piecewiseLinearMap(v, avar[tag])
    return v

gsub = font["GSUB"].table
fvars = getattr(gsub, "FeatureVariations", None)
if not fvars:
    sys.exit("no FeatureVariations in GSUB")

def lookups_for(rec):
    """lookup indices substituted by this record (all features)."""
    out = []
    for sub in rec.FeatureTableSubstitution.SubstitutionRecord:
        out.extend(sub.Feature.LookupListIndex)
    return out

def single_map(lookup_index):
    mapping = {}
    lk = gsub.LookupList.Lookup[lookup_index]
    for st in lk.SubTable:
        if hasattr(st, "ExtSubTable"):
            st = st.ExtSubTable
        m = getattr(st, "mapping", None)
        if m:
            mapping.update(m)
    return mapping

def substitute(glyph, loc):
    for rec in fvars.FeatureVariationRecord:
        ok = True
        for c in rec.ConditionSet.ConditionTable:
            tag = order[c.AxisIndex]
            v = loc[tag]
            if not (c.FilterRangeMinValue <= v <= c.FilterRangeMaxValue):
                ok = False
                break
        if ok:
            g = glyph
            for li in lookups_for(rec):
                g = single_map(li).get(g, g)
            return g
    return glyph

w = args.wght if args.wght is not None else axes[wtag].defaultValue
print("weight %s (normalized %.3f)" % (w, normalize(wtag, w)))
print("%-8s %-10s %s" % ("MORF", "normalized", "  ".join(args.glyphs)))
for m in [float(x) for x in args.morf.split(",")]:
    loc = {t: 0.0 for t in order}
    loc[wtag] = normalize(wtag, w)
    loc[mtag] = normalize(mtag, m)
    print("%-8g %-10.3f %s" % (m, loc[mtag], "  ".join(substitute(g, loc) for g in args.glyphs)))
