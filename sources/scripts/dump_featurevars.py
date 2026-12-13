#!/usr/bin/env python3
"""Print every GSUB FeatureVariations record that substitutes the given glyph(s):
the condition ranges (user values and normalized values) and what is substituted.
Read-only.   Usage: python3 dump_featurevars.py FONT.ttf uni0E3F [more glyphs]"""
import sys
from fontTools.ttLib import TTFont
from fontTools.varLib.models import piecewiseLinearMap

def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    font = TTFont(sys.argv[1])
    wanted = set(sys.argv[2:])
    axes = font["fvar"].axes
    tags = [a.axisTag for a in axes]
    avar = font["avar"].segments if "avar" in font else {}

    def to_user(tag, n):
        a = [x for x in axes if x.axisTag == tag][0]
        seg = avar.get(tag)
        if seg:
            inv = {v: k for k, v in seg.items()}
            pts = sorted(inv.items())
            n = piecewiseLinearMap(n, dict(pts))
        if n < 0:
            return a.defaultValue + n * (a.defaultValue - a.minValue)
        return a.defaultValue + n * (a.maxValue - a.defaultValue)

    gsub = font["GSUB"].table
    fv = gsub.FeatureVariations
    if fv is None:
        print("no FeatureVariations"); return
    lookups = gsub.LookupList.Lookup
    for i, rec in enumerate(fv.FeatureVariationRecord):
        subs = {}
        for sr in rec.FeatureTableSubstitution.SubstitutionRecord:
            for li in sr.Feature.LookupListIndex:
                for st in lookups[li].SubTable:
                    st = getattr(st, "ExtSubTable", st)
                    for k, v in getattr(st, "mapping", {}).items():
                        if k in wanted:
                            subs[k] = v
        if not subs:
            continue
        conds = []
        for c in rec.ConditionSet.ConditionTable:
            tag = tags[c.AxisIndex]
            conds.append("%s normalized %.3f..%.3f (user about %.0f..%.0f)" % (
                tag, c.FilterRangeMinValue, c.FilterRangeMaxValue,
                to_user(tag, c.FilterRangeMinValue), to_user(tag, c.FilterRangeMaxValue)))
        print("record %d: %s" % (i, " AND ".join(conds) or "(no condition)"))
        for k, v in subs.items():
            print("     %s -> %s" % (k, v))

main()
