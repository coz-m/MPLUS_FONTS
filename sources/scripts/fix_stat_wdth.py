#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Remove the long wdth labels (SemiExpanded / Expanded ...) from the STAT table of variable fonts.

Why: Font Bakery (googlefonts/name/family_and_style_max_length) combines name ID 1 with every STAT
style combination ("ExtraLight SemiExpanded") and fails when it is longer than 31 characters.
Only the wdth axis values other than the default one are removed; the axis itself, fvar and the
masters are untouched, so the width can still be varied (font-variation-settings / font-stretch).

Usage:
  python3 sources/scripts/fix_stat_wdth.py fonts/MPLUSCodeLatin fonts/MPLUSCodeLIGLatin
  (every *.ttf under <dir>/variable is processed; a single .ttf path also works)
"""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont

AXIS = "wdth"


def used_name_ids(font):
    ids = set()
    if "fvar" in font:
        for a in font["fvar"].axes:
            ids.add(a.axisNameID)
        for i in font["fvar"].instances:
            ids.add(i.subfamilyNameID)
            if i.postscriptNameID != 0xFFFF:
                ids.add(i.postscriptNameID)
    stat = font["STAT"].table
    ids.add(stat.ElidedFallbackNameID)
    for rec in stat.DesignAxisRecord.Axis:
        ids.add(rec.AxisNameID)
    for av in stat.AxisValueArray.AxisValue:
        ids.add(av.ValueNameID)
    return ids


def process(path):
    font = TTFont(path)
    if "STAT" not in font or "fvar" not in font:
        print("skip (no STAT/fvar):", path)
        return
    stat = font["STAT"].table
    axes = [a.AxisTag for a in stat.DesignAxisRecord.Axis]
    if AXIS not in axes:
        print("skip (no %s axis in STAT): %s" % (AXIS, path))
        return
    idx = axes.index(AXIS)
    default = next(a.defaultValue for a in font["fvar"].axes if a.axisTag == AXIS)
    keep, dropped = [], []
    for av in stat.AxisValueArray.AxisValue:
        if av.Format == 4:
            on_axis = [r.AxisIndex for r in av.AxisValueRecord]
            hit = idx in on_axis
        else:
            hit = av.AxisIndex == idx
        if not hit:
            keep.append(av)
            continue
        value = av.NominalValue if av.Format == 2 else av.Value if av.Format in (1, 3) else None
        if value == default:
            keep.append(av)
        else:
            dropped.append(av)
    if not dropped:
        print("nothing to remove:", path)
        return
    names = font["name"]
    dropped_ids = {av.ValueNameID for av in dropped}
    stat.AxisValueArray.AxisValue = keep
    stat.AxisValueCount = len(keep)
    still = used_name_ids(font)
    for nid in sorted(dropped_ids - still):
        names.removeNames(nameID=nid)
    print("%s: removed %d %s label(s), name IDs %s" % (path, len(dropped), AXIS, sorted(dropped_ids)))
    font.save(path)


def main(args):
    if not args:
        sys.exit(__doc__)
    for a in args:
        p = Path(a)
        files = [p] if p.suffix == ".ttf" else sorted((p / "variable").glob("*.ttf"))
        if not files:
            print("no variable fonts found in", p)
        for f in files:
            process(str(f))


if __name__ == "__main__":
    main(sys.argv[1:])
