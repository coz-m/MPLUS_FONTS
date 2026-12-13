#!/usr/bin/env python3
"""Read-only summary of a variable font for Google Fonts submission. Usage: python3 check_vf.py font.ttf"""
import sys
from fontTools.ttLib import TTFont

f = TTFont(sys.argv[1])
name = f["name"]
def n(i):
    r = name.getName(i, 3, 1, 0x409) or name.getName(i, 1, 0, 0)
    return r.toUnicode() if r else None

print("== name ==")
for i, label in [(1,"Family"),(2,"Subfamily"),(4,"Full"),(6,"PostScript"),(16,"Typo family"),(17,"Typo subfamily"),(13,"License"),(0,"Copyright")]:
    print(f"  {i:2d} {label:15s}: {n(i)}")

print("== fvar ==")
if "fvar" not in f:
    print("  no fvar (not a variable font)")
else:
    for a in f["fvar"].axes:
        print(f"  axis {a.axisTag}: min {a.minValue} default {a.defaultValue} max {a.maxValue}")
    for inst in f["fvar"].instances:
        print(f"  instance {name.getDebugName(inst.subfamilyNameID)!r:22} {dict(inst.coordinates)}")

print("== OS/2 / hhea ==")
o, h = f["OS/2"], f["hhea"]
print(f"  usWeightClass {o.usWeightClass}  usWidthClass {o.usWidthClass}  fsSelection {o.fsSelection:016b} (USE_TYPO_METRICS={bool(o.fsSelection & 128)})")
print(f"  typo asc/desc/gap {o.sTypoAscender}/{o.sTypoDescender}/{o.sTypoLineGap}  hhea {h.ascent}/{h.descent}/{h.lineGap}  win {o.usWinAscent}/{o.usWinDescent}")
print(f"  xAvgCharWidth {o.xAvgCharWidth}  fsType {o.fsType}  UPM {f['head'].unitsPerEm}")

print("== tables ==")
for t in ["STAT", "gasp", "avar", "HVAR", "MVAR", "GSUB", "GPOS", "gvar"]:
    print(f"  {t:5s}: {'yes' if t in f else 'MISSING'}")

print("== GSUB FeatureVariations ==")
if "GSUB" in f and getattr(f["GSUB"].table, "FeatureVariations", None):
    fv = f["GSUB"].table.FeatureVariations
    print(f"  records: {len(fv.FeatureVariationRecord)}")
    for rec in fv.FeatureVariationRecord[:8]:
        conds = [(c.AxisIndex, round(c.FilterRangeMinValue,3), round(c.FilterRangeMaxValue,3)) for c in rec.ConditionSet.ConditionTable]
        print(f"   conditions (axisIndex, min, max): {conds}")
    if len(fv.FeatureVariationRecord) > 8:
        print("   ...")
else:
    print("  NONE (no rvrn / bracket substitutions)")

print("== glyphs ==")
print(f"  glyph count {len(f.getGlyphOrder())}  cmap entries {len(f.getBestCmap())}")
