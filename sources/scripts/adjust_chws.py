#!/usr/bin/env python3
"""Loosen the 'closing bracket + comma/period' pairs of the chws feature made by chws_tool (add-chws).

Why: chws_tool removes the right half (500 units) of a closing bracket (」 』 ） ...) whenever a punctuation mark
follows.  When the next mark is 、 or 。 and its dot sits close to the left edge of its cell (as in the UD font
M PLUS U), the two touch, most of all in the heavy weights.

What this does: in the chws pair-positioning lookup, 「closing bracket + 、/。」 gets its own value that CHANGES WITH
THE WEIGHT (variable-font deltas stored in GDEF).  The wanted ink gap is a straight line over the weight:
    gap(wght) = GAP_REGULAR + (wght - 400) * (GAP_BLACK - GAP_REGULAR) / 500        (never below 0)
default 140 at Regular(400) and 140 at Black(900), i.e. flat; set the two values apart to make it weight dependent.  For every closing bracket and every weight the script
measures the real ink gap and gives back just enough of the 500 units to reach that line.  Where the natural gap
is already larger, nothing is given back.  All other pairs (」「, 。」, （「 ...) stay as chws_tool made them;
the vertical vchw lookup is not touched.

Usage (inside the venv):
    python3 adjust_chws.py FONT_chws.ttf -o OUT.ttf                         # 140 at 400 and at 900 (default)
    python3 adjust_chws.py FONT_chws.ttf -o OUT.ttf --gap-regular 100 --gap-black 140
    python3 adjust_chws.py FONT_chws.ttf --report                           # only print the gap table
Without -o the font is overwritten.
"""
import argparse, copy, os, sys

from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib.tables import otTables as ot

MARKS = (0x3001, 0x3002)          # 、 。


def chws_lookups(font):
    gpos = font["GPOS"].table
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag == "chws":
            return [(li, gpos.LookupList.Lookup[li]) for li in fr.Feature.LookupListIndex]
    sys.exit("no chws feature found (was add-chws run on this font?)")


def find_pair_lookup(font):
    """(lookup index, subtable) of the chws PairPos format 2 lookup that holds the closing brackets"""
    for li, lk in chws_lookups(font):
        for st in lk.SubTable:
            st = getattr(st, "ExtSubTable", st)
            if lk.LookupType in (2, 9) and getattr(st, "Format", None) == 2:
                return li, st
    sys.exit("chws pair lookup not found (was add-chws run on this font?)")


# The sets that add-chws produced for the variable fonts (decided on the lightest master).  For a static font add-chws
# decides again from that weight's own outlines and drops brackets whose ink crosses the half-em line (typical for
# the heavy weights), so the weights would disagree.  normalize_chws() brings every font to these sets.
CLOSING = [0x3001, 0x3002, 0x3009, 0x300D, 0x300F, 0x3011, 0x3015, 0x3017, 0x3019, 0x301B, 0x301E, 0x301F,
           0xFF09, 0xFF3D, 0xFF60]
PUNCT = [0x29, 0x5D, 0x3000, 0x3001, 0x3002, 0x3008, 0x3009, 0x300C, 0x300D, 0x300E, 0x300F, 0x3010, 0x3011,
         0x3014, 0x3015, 0x3016, 0x3017, 0x3018, 0x3019, 0x301A, 0x301B, 0x301D, 0x301E, 0x301F, 0x30FB,
         0xFF08, 0xFF09, 0xFF0C, 0xFF0E, 0xFF1A, 0xFF1B, 0xFF3B, 0xFF3D, 0xFF5F, 0xFF60]
OPENING = [0x3008, 0x300C, 0x300E, 0x3010, 0x3014, 0x3016, 0x3018, 0x301A, 0x301D, 0xFF08, 0xFF3B, 0xFF5F]
BACKTRACK = [0x28, 0x5B, 0x3000, 0x3008, 0x300C, 0x300E, 0x3010, 0x3014, 0x3016, 0x3018, 0x301A, 0x301D, 0x30FB,
             0xFF08, 0xFF0C, 0xFF0E, 0xFF1A, 0xFF1B, 0xFF3B, 0xFF5F]


def normalize_chws(font):
    cmap = font.getBestCmap()
    order = font.getGlyphID

    def names(cps):
        return [cmap[c] for c in cps if c in cmap]

    def union(cov, cps):
        have = set(cov.glyphs)
        extra = [n for n in names(cps) if n not in have]
        cov.glyphs = sorted(have | set(extra), key=order)
        return extra

    added = []
    li, st = find_pair_lookup(font)
    added += union(st.Coverage, CLOSING)
    c2 = st.ClassDef2.classDefs
    for n in names(PUNCT):
        if n not in c2:
            c2[n] = 1
            added.append(n)
    for lj, lk in chws_lookups(font):
        for sub in lk.SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            if lk.LookupType in (8, 9) and getattr(sub, "Format", None) == 3:
                added += union(sub.BacktrackCoverage[0], BACKTRACK)
                added += union(sub.InputCoverage[0], OPENING)
                gpos = font["GPOS"].table
                for rec in sub.PosLookupRecord:
                    for ss in gpos.LookupList.Lookup[rec.LookupListIndex].SubTable:
                        ss = getattr(ss, "ExtSubTable", ss)
                        if getattr(ss, "Format", None) == 1:
                            added += union(ss.Coverage, OPENING)
                        else:
                            print("warning: SinglePos format 2 in chws, not normalized")
    return added


def weights_of(font):
    if "fvar" not in font:
        return [None]
    ax = [a for a in font["fvar"].axes if a.axisTag == "wght"]
    if not ax:
        return [None]
    lo, hi = int(ax[0].minValue), int(ax[0].maxValue)
    return sorted(set(list(range(lo, hi + 1, 100)) + [int(ax[0].defaultValue), hi]))


def measure(font, names, weights):
    """{weight: {glyph: (advance, xMin, xMax)}}"""
    out = {}
    for w in weights:
        gs = font.getGlyphSet(location={"wght": w}) if w is not None else font.getGlyphSet()
        d = {}
        for n in names:
            bp = BoundsPen(gs)
            gs[n].draw(bp)
            b = bp.bounds or (0, 0, 0, 0)
            d[n] = (gs[n].width, b[0], b[2])
        out[w] = d
    return out


def target_gap(w, g_reg, g_black):
    return max(0.0, g_reg + (w - 400) * (g_black - g_reg) / 500.0)


def plan(font, st, g_reg, g_black):
    cmap = font.getBestCmap()
    marks = [cmap[c] for c in MARKS if c in cmap]
    first = list(st.Coverage.glyphs)
    brackets = [g for g in first if g not in marks]
    weights = weights_of(font)
    m = measure(font, brackets + marks, weights)
    base = st.Class1Record[0].Class2Record[1].Value1.XAdvance          # e.g. -500
    rows = {}                                                         # bracket -> {weight: extra advance}
    for b in brackets:
        per = {}
        for w in weights:
            need = 0
            for mk in marks:
                adv, _, xmax = m[w][b]
                _, xmin, _ = m[w][mk]
                g0 = adv + base + xmin - xmax                         # gap with the standard chws value
                tw = w if w is not None else font["OS/2"].usWeightClass
                need = max(need, target_gap(tw, g_reg, g_black) - g0)
            per[w] = max(0, min(int(round(need / 5.0)) * 5, -base))
        rows[b] = per
    return base, marks, brackets, weights, m, rows


def norm_loc(font, w):
    """user weight -> normalized (after avar) coordinate"""
    from fontTools.varLib.models import normalizeValue
    from fontTools.varLib.models import piecewiseLinearMap
    ax = [a for a in font["fvar"].axes if a.axisTag == "wght"][0]
    v = normalizeValue(w, (ax.minValue, ax.defaultValue, ax.maxValue))
    if "avar" in font and "wght" in font["avar"].segments:
        v = piecewiseLinearMap(v, font["avar"].segments["wght"])
    return v


def add_regions_and_data(font, deltas_by_row):
    """append tent regions + one VarData to GDEF.VarStore; return (outer index, {row key: inner index}).
    deltas_by_row: {key: {weight: delta vs default}}"""
    vs = font["GDEF"].table.VarStore
    weights = sorted(next(iter(deltas_by_row.values())).keys())
    dflt = [a for a in font["fvar"].axes if a.axisTag == "wght"][0].defaultValue
    masters = [w for w in weights if w != dflt]
    pos = {w: norm_loc(font, w) for w in masters}
    ordered = sorted(masters, key=lambda w: pos[w])
    pts = [0.0] + [pos[w] for w in ordered]
    region_index = {}
    for k, w in enumerate(ordered):
        r = ot.VarRegion()
        r.VarRegionAxis = []
        ra = ot.VarRegionAxis()
        ra.StartCoord = pts[k]
        ra.PeakCoord = pts[k + 1]
        ra.EndCoord = pts[k + 2] if k + 2 < len(pts) else pts[k + 1]
        r.VarRegionAxis.append(ra)
        vs.VarRegionList.Region.append(r)
        region_index[w] = len(vs.VarRegionList.Region) - 1
    vs.VarRegionList.RegionCount = len(vs.VarRegionList.Region)
    vd = ot.VarData()
    vd.VarRegionIndex = [region_index[w] for w in ordered]
    vd.VarRegionCount = len(ordered)
    vd.Item = []
    inner = {}
    for key, d in deltas_by_row.items():
        inner[key] = len(vd.Item)
        vd.Item.append([int(d[w]) for w in ordered])
    vd.ItemCount = len(vd.Item)
    vd.NumShorts = 0
    vd.optimize() if hasattr(vd, "optimize") else None
    vs.VarData.append(vd)
    vs.VarDataCount = len(vs.VarData)
    return len(vs.VarData) - 1, inner


def apply(font, st, base, marks, rows, weights):
    """give each group of closing brackets (same weight profile) its own class; 、。 as second glyph get their own class"""
    old_c2 = st.ClassDef2.classDefs
    punct = [g for g, c in old_c2.items() if c == 1]
    static = "fvar" not in font
    dflt = None if static else [a for a in font["fvar"].axes if a.axisTag == "wght"][0].defaultValue
    prof = {g: tuple(sorted(per.items())) for g, per in rows.items()}
    profiles = sorted(set(p for p in prof.values() if any(v for _, v in p)))
    cls_of = {p: i + 1 for i, p in enumerate(profiles)}
    c1 = {g: cls_of[p] for g, p in prof.items() if p in cls_of}
    c2 = {g: (2 if g in marks else 1) for g in punct}
    deltas = {}
    for p in profiles:
        d = dict(p)
        deltas[p] = {w: d[w] - d[dflt] for w in weights}
    outer, inner = (None, None) if static else add_regions_and_data(font, deltas)

    def vr(adv, p=None):
        v = ot.ValueRecord()
        v.XAdvance = adv
        if p is None or static:
            if not static:
                v.XAdvDevice = None
        else:
            dv = ot.Device()
            dv.StartSize = outer
            dv.EndSize = inner[p]
            dv.DeltaFormat = 0x8000
            v.XAdvDevice = dv
        return v

    records = []
    for i in range(len(profiles) + 1):
        rec = ot.Class1Record()
        rec.Class2Record = []
        for j in range(3):
            r2 = ot.Class2Record()
            r2.Value2 = None
            if j == 0:
                r2.Value1 = vr(0)
            elif j == 1:
                r2.Value1 = vr(base)
            elif i == 0:
                r2.Value1 = vr(base)
            else:
                p = profiles[i - 1]
                r2.Value1 = vr(base + dict(p)[dflt], p)
            rec.Class2Record.append(r2)
        records.append(rec)
    st.ValueFormat1 = 0x0004 if static else (0x0004 | 0x0040)
    st.ValueFormat2 = 0
    st.ClassDef1 = ot.ClassDef()
    st.ClassDef1.classDefs = c1
    st.ClassDef2 = ot.ClassDef()
    st.ClassDef2.classDefs = c2
    st.Class1Record = records
    st.Class1Count = len(records)
    st.Class2Count = 3


def advance_for(st, a, b):
    """XAdvance the pair (a, b) gets from this subtable (a small PairPos format 2 evaluator)"""
    if a not in st.Coverage.glyphs:
        return 0
    c1 = st.ClassDef1.classDefs.get(a, 0) if st.ClassDef1 else 0
    c2 = st.ClassDef2.classDefs.get(b, 0)
    v = st.Class1Record[c1].Class2Record[c2].Value1
    return getattr(v, "XAdvance", 0) if v else 0


def report(font, st, marks, brackets, weights, m, label):
    rev = {}
    for cp, n in font.getBestCmap().items():
        rev.setdefault(n, cp)
    ws = [w for w in weights if w in (None, 100, 400, 700, 900)] or weights
    print("   %s  (gap = ink gap in units, after chws; weights %s)" % (label, ws))
    print("   bracket   " + "  ".join("%s>、 %s>。" % (("w%s" % w), ("w%s" % w)) for w in ws))
    for b in brackets:
        cells = []
        for w in ws:
            adv, _, xmax = m[w][b]
            for mk in marks:
                _, xmin, _ = m[w][mk]
                cells.append(adv + advance_for(st, b, mk) + xmin - xmax)
        print("   U+%04X    " % rev.get(b, 0) + "  ".join("%6d" % c for c in cells))


def verify(path):
    from fontTools.varLib import instancer
    print("ink gap (units) between a closing bracket and 、 / 。, font instanced at each weight")
    base_font = TTFont(path)
    for w in ((None,) if "fvar" not in base_font else (100, 400, 900)):
        inst = base_font if w is None else instancer.instantiateVariableFont(TTFont(path), {"wght": w}, inplace=False)
        li, st = find_pair_lookup(inst)
        cmap = inst.getBestCmap()
        gs = inst.getGlyphSet()
        res = []
        for cp in (0x300D, 0x300F, 0xFF09, 0x3009, 0x3011, 0x3015):
            a = cmap[cp]
            bp = BoundsPen(gs); gs[a].draw(bp)
            row = []
            for mk in MARKS:
                n = cmap[mk]
                bm = BoundsPen(gs); gs[n].draw(bm)
                row.append(int(round(gs[a].width + advance_for(st, a, n) + bm.bounds[0] - bp.bounds[2])))
            res.append("U+%04X %s" % (cp, row))
        print("  wght %s: %s" % ("static" if w is None else "%3d" % w, "   ".join(res)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("font")
    ap.add_argument("-o", "--output")
    ap.add_argument("--gap-regular", type=float, default=140, help="ink gap at wght 400 (default 140)")
    ap.add_argument("--gap-black", type=float, default=140, help="ink gap at wght 900 (default 140)")
    ap.add_argument("--report", action="store_true", help="only print the table of the current font")
    ap.add_argument("--verify", action="store_true", help="measure the ink gaps of a finished font at wght 100/400/900 (variations applied)")
    args = ap.parse_args()

    if args.verify:
        verify(args.font)
        return
    font = TTFont(args.font)
    li, st = find_pair_lookup(font)
    if st.Class2Count != 2:
        print("already adjusted, nothing to do:", args.font)
        return
    added = normalize_chws(font)
    if added:
        print("chws sets completed (%d glyph entries added, e.g. %s)" % (len(added), ", ".join(sorted(set(added))[:6])))
    li, st = find_pair_lookup(font)
    base, marks, brackets, weights, m, rows = plan(font, st, 0, 0)
    print("chws pair lookup #%d, standard value %d, weights measured: %s" % (li, base, weights))
    report(font, st, marks, brackets, weights, m, "current font")
    if args.report:
        return
    base, marks, brackets, weights, m, rows = plan(font, st, args.gap_regular, args.gap_black)
    apply(font, st, base, marks, rows, weights)
    print("\n== gap %g at 400, %g at 900 ==  extra advance given back (units) at wght 100 / 400 / 900:" % (args.gap_regular, args.gap_black))
    for b, per in rows.items():
        if None in per:
            print("   %-9s %4d" % (b, per[None]))
        else:
            print("   %-9s %4d %4d %4d" % (b, per[100], per[400], per[900]))
    out = args.output or args.font
    font.save(out)
    print("saved:", out)


if __name__ == "__main__":
    main()
