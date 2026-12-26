#!/usr/bin/env python3
"""Tune the chws / halt spacing that chws_tool (add-chws) made, weight by weight.

What add-chws does: it removes (chws) or always removes (halt) the empty HALF of the em of full-width brackets and
punctuation, a flat 500 units.  That is only right when the ink stays inside the other half.  In the heavy weights the
ink of 」 ） 〕 ｠ ... grows past 500, so the half-width glyphs overlap their neighbours.  add-chws also leaves out every
bracket whose ink crosses the middle of the em in the lightest master (《 》 ｛ ｝).

What this script does (all values change with the weight, stored as variable-font deltas in GDEF):
  1. completes the chws / halt sets so that 《 》 ｛ ｝ are handled like the other brackets and so that static fonts
     (which add-chws classifies from their own outlines) get the same sets as the variable font;
  2. chws: a closing bracket gives back only as much of its right half as keeps  MARGIN_CHWS  units of space behind its
     ink; an opening bracket moves left only as far as keeps MARGIN_CHWS units of space in front of its ink.
     「closing bracket + 、/。」 keeps a minimum ink gap of GAP units (default 200);
     「closing bracket + opening bracket」 keeps a minimum ink gap of GAP_OPEN units (default 290), exactly, for every pair and weight;
     「closing bracket + closing bracket」 keeps GAP_CLOSE units (default 180); opening + opening: about MARGIN_OPEN + 30 (default 140);
  3. halt: the same rule with MARGIN_HALT units (default 130): never more than 500 is removed, never so much that
     the ink of two halved brackets would get closer than 2 x MARGIN_HALT.
Vertical lookups (vchw, vhal) are not touched.

Usage (inside the venv):
    python3 adjust_chws.py FONT_chws.ttf -o OUT.ttf
    python3 adjust_chws.py FONT_chws.ttf -o OUT.ttf --gap 200 --margin-chws 100 --margin-halt 130 --gap-open 290 --gap-close 180 --margin-open 140
    python3 adjust_chws.py FONT.ttf --verify      # prints the smallest ink gaps of the finished font
Without -o the font is overwritten.
"""
import argparse, os, sys

from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib.tables import otTables as ot

MARKS = (0x3001, 0x3002)          # 、 。

# The sets of add-chws for the variable fonts (lightest master) plus 《 》 ｛ ｝, which add-chws leaves out
# because their ink crosses the middle of the em.
CLOSING = [0x3009, 0x300B, 0x300D, 0x300F, 0x3011, 0x3015, 0x3017, 0x3019, 0x301B, 0x301E, 0x301F,
           0xFF09, 0xFF3D, 0xFF5D, 0xFF60]
OPENING = [0x3008, 0x300A, 0x300C, 0x300E, 0x3010, 0x3014, 0x3016, 0x3018, 0x301A, 0x301D,
           0xFF08, 0xFF3B, 0xFF5B, 0xFF5F]
MIDDLE_PUNCT = [0x3000, 0x30FB, 0xFF0C, 0xFF0E, 0xFF1A, 0xFF1B, 0x29, 0x5D]
PUNCT = sorted(set(CLOSING + OPENING + list(MARKS) + MIDDLE_PUNCT))
BACKTRACK = sorted(set(OPENING + [0x28, 0x5B, 0x3000, 0x30FB, 0xFF0C, 0xFF0E, 0xFF1A, 0xFF1B]))


# --------------------------------------------------------------------------------------------- lookups
def feature_lookups(font, tag):
    gpos = font["GPOS"].table
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag == tag:
            return [(li, gpos.LookupList.Lookup[li]) for li in fr.Feature.LookupListIndex]
    return []


def sub(st):
    return getattr(st, "ExtSubTable", st)


def find_pair_lookup(font):
    for li, lk in feature_lookups(font, "chws"):
        for st in lk.SubTable:
            st = sub(st)
            if lk.LookupType in (2, 9) and getattr(st, "Format", None) == 2:
                return li, st
    sys.exit("chws pair lookup not found (was add-chws run on this font?)")


def find_chain(font):
    """(chain subtable, single-position lookup it calls)"""
    gpos = font["GPOS"].table
    for li, lk in feature_lookups(font, "chws"):
        for st in lk.SubTable:
            st = sub(st)
            if lk.LookupType in (8, 9) and getattr(st, "Format", None) == 3:
                return st, gpos.LookupList.Lookup[st.PosLookupRecord[0].LookupListIndex]
    sys.exit("chws chain lookup not found")


def find_halt(font):
    ls = feature_lookups(font, "halt")
    return ls[0][1] if ls else None


def weights_of(font):
    if "fvar" not in font:
        return [None]
    ax = [a for a in font["fvar"].axes if a.axisTag == "wght"]
    if not ax:
        return [None]
    lo, hi = int(ax[0].minValue), int(ax[0].maxValue)
    return sorted(set(list(range(lo, hi + 1, 100)) + [int(ax[0].defaultValue), hi]))


def default_weight(font):
    if "fvar" not in font:
        return None
    return [a for a in font["fvar"].axes if a.axisTag == "wght"][0].defaultValue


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


# ------------------------------------------------------------------------------------- complete the sets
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
    added += union(st.Coverage, CLOSING + list(MARKS))
    c2 = st.ClassDef2.classDefs
    for n in names(PUNCT):
        if n not in c2:
            c2[n] = 1
            added.append(n)
    chain, single = find_chain(font)
    added += union(chain.BacktrackCoverage[0], BACKTRACK)
    added += union(chain.InputCoverage[0], OPENING)
    return added


# --------------------------------------------------------------------------------------- variation data
def norm_loc(font, w):
    from fontTools.varLib.models import normalizeValue, piecewiseLinearMap
    ax = [a for a in font["fvar"].axes if a.axisTag == "wght"][0]
    v = normalizeValue(w, (ax.minValue, ax.defaultValue, ax.maxValue))
    if "avar" in font and "wght" in font["avar"].segments:
        v = piecewiseLinearMap(v, font["avar"].segments["wght"])
    return v


class Rows:
    """collects delta rows ({weight: delta vs default}); one VarData for all of them"""

    def __init__(self, font):
        self.font = font
        self.static = "fvar" not in font
        self.keys = {}
        self.outer = None
        self.inner = {}

    def key(self, per):
        """per = {weight: value}; returns a hashable key (None when constant or static font)"""
        if self.static:
            return None
        d = default_weight(self.font)
        base = per[d]
        delta = tuple(sorted((w, int(v - base)) for w, v in per.items() if w != d))
        if not any(x for _, x in delta):
            return None
        self.keys[delta] = None
        return delta

    def build(self):
        if self.static or not self.keys:
            return
        font = self.font
        vs = font["GDEF"].table.VarStore
        weights = sorted(w for w, _ in next(iter(self.keys)))
        pos = {w: norm_loc(font, w) for w in weights}
        ordered = sorted(weights, key=lambda w: pos[w])
        pts = [0.0] + [pos[w] for w in ordered]
        ridx = {}
        for k, w in enumerate(ordered):
            r = ot.VarRegion()
            ra = ot.VarRegionAxis()
            ra.StartCoord, ra.PeakCoord = pts[k], pts[k + 1]
            ra.EndCoord = pts[k + 2] if k + 2 < len(pts) else pts[k + 1]
            r.VarRegionAxis = [ra]
            vs.VarRegionList.Region.append(r)
            ridx[w] = len(vs.VarRegionList.Region) - 1
        vs.VarRegionList.RegionCount = len(vs.VarRegionList.Region)
        vd = ot.VarData()
        vd.VarRegionIndex = [ridx[w] for w in ordered]
        vd.VarRegionCount = len(ordered)
        vd.Item = []
        for key in self.keys:
            dd = dict(key)
            self.inner[key] = len(vd.Item)
            vd.Item.append([dd[w] for w in ordered])
        vd.ItemCount = len(vd.Item)
        vd.NumShorts = len(ordered)
        vs.VarData.append(vd)
        vs.VarDataCount = len(vs.VarData)
        self.outer = len(vs.VarData) - 1

    def device(self, key):
        if key is None or self.static:
            return None
        dv = ot.Device()
        dv.StartSize = self.outer
        dv.EndSize = self.inner[key]
        dv.DeltaFormat = 0x8000
        return dv


def r5(x, lo=0, hi=500):
    return int(max(lo, min(hi, int(x // 5 * 5))))


# ------------------------------------------------------------------------------------------- the plan
def plan(font, gap, m_chws, m_halt, gap_open, gap_close, m_open):
    cmap = font.getBestCmap()
    weights = weights_of(font)
    closing = [cmap[c] for c in CLOSING if c in cmap]
    opening = [cmap[c] for c in OPENING if c in cmap]
    marks = [cmap[c] for c in MARKS if c in cmap]
    meas = measure(font, closing + opening + marks, weights)
    oprof = sorted(set(tuple((w, meas[w][g][1]) for w in weights) for g in opening))
    P = {"oprof": oprof, "ocls": dict((g, 4 + oprof.index(tuple((w, meas[w][g][1]) for w in weights))) for g in opening),
         "closing": {}, "opening": {}, "halt_closing": {}, "halt_opening": {}, "mark": {}}
    for b in closing:
        c1, c2, c4, h = {}, {}, {}, {}
        for w in weights:
            adv, _, xmax = meas[w][b]
            c1[w] = r5(adv - xmax - m_chws)
            tight = [adv - xmax + meas[w][mk][1] - gap for mk in marks]
            c2[w] = r5(min([c1[w]] + tight))
            cmin = min(meas[w][g][1] for g in closing)
            c4[w] = r5(adv - xmax + cmin - gap_close, hi=900)     # closing bracket > closing bracket
            h[w] = r5(adv - xmax - m_halt)
        c3 = tuple(tuple(sorted((w, r5(meas[w][b][0] - meas[w][b][2] + xm - gap_open, hi=900))
                                for w, xm in prof)) for prof in oprof)       # closing > opening, one per opening profile
        P["closing"][b] = (c1, c2, c3, c4)
        P["halt_closing"][b] = h
    for g in opening:
        s, h = {}, {}
        for w in weights:
            _, xmin, _ = meas[w][g]
            s[w] = r5(xmin - m_open)
            h[w] = r5(xmin - m_halt)
        P["opening"][g] = s
        P["halt_opening"][g] = h
    return weights, meas, P


# ------------------------------------------------------------------------------------------- applying
def vrec(fmt_adv=None, fmt_pla=None, rows=None, adv_key=None, pla_key=None):
    v = ot.ValueRecord()
    if fmt_adv is not None:
        v.XAdvance = fmt_adv
        v.XAdvDevice = rows.device(adv_key) if rows else None
    if fmt_pla is not None:
        v.XPlacement = fmt_pla
        v.XPlaDevice = rows.device(pla_key) if rows else None
    return v


def apply(font, gap, m_chws, m_halt, gap_open, gap_close, m_open):
    weights, meas, P = plan(font, gap, m_chws, m_halt, gap_open, gap_close, m_open)
    static = "fvar" not in font
    d = default_weight(font)
    rows = Rows(font)

    def val(per):                          # default value and row key for "minus per[w]"
        neg = dict((w, -v) for w, v in per.items())
        return neg[d], rows.key(neg)

    # collect all keys first
    pair_profiles = {}
    for b, (c1, c2, c3, c4) in P["closing"].items():
        k = (tuple(sorted(c1.items())), tuple(sorted(c2.items())), c3, tuple(sorted(c4.items())))
        pair_profiles.setdefault(k, []).append(b)
    prep = {}
    for k in pair_profiles:
        c1, c2, c4 = dict(k[0]), dict(k[1]), dict(k[3])
        prep[k] = (val(c1), val(c2), val(c4), [val(dict(x)) for x in k[2]])
    open_prep = {g: val(s) for g, s in P["opening"].items()}
    halt_c_prep = {b: val(h) for b, h in P["halt_closing"].items()}
    halt_o_prep = {g: val(h) for g, h in P["halt_opening"].items()}
    rows.build()

    # --- chws pair lookup (closing bracket -> punctuation)
    li, st = find_pair_lookup(font)
    cmap = font.getBestCmap()
    order = font.getGlyphID
    marks = [cmap[c] for c in MARKS if c in cmap]
    first = set(st.Coverage.glyphs)
    punct = [g for g, c in st.ClassDef2.classDefs.items() if c == 1]
    profiles = list(pair_profiles)
    cls1 = {}
    for i, k in enumerate(profiles):
        for b in pair_profiles[k]:
            cls1[b] = i + 1
    st.Coverage.glyphs = sorted(first | set(cls1) | set(marks), key=order)
    st.ClassDef1 = ot.ClassDef()
    st.ClassDef1.classDefs = dict(cls1)
    st.ClassDef2 = ot.ClassDef()
    closing_names = set(cmap[c] for c in CLOSING if c in cmap)
    opening_names = set(cmap[c] for c in OPENING if c in cmap)
    st.ClassDef2.classDefs = dict((g, 2 if g in marks else P["ocls"][g] if g in opening_names else 3 if g in closing_names else 1) for g in punct)
    st.ValueFormat1 = 0x0004 if static else (0x0004 | 0x0040)
    st.ValueFormat2 = 0
    recs = []
    for i in range(len(profiles) + 1):
        rec = ot.Class1Record()
        rec.Class2Record = []
        for j in range(4 + len(P["oprof"])):
            r2 = ot.Class2Record()
            r2.Value2 = None
            if j == 0:
                v = vrec(0, rows=None)
            elif i == 0:                      # marks as first glyph: flat -500 as made by add-chws
                v = vrec(-500, rows=None)
            else:
                pr = prep[profiles[i - 1]]
                b, k = pr[3][j - 4] if j >= 4 else pr[j - 1]
                v = vrec(b, rows=rows, adv_key=k)
            if static:
                if hasattr(v, "XAdvDevice"):
                    del v.XAdvDevice
            r2.Value1 = v
            rec.Class2Record.append(r2)
        recs.append(rec)
    st.Class1Record = recs
    st.Class1Count = len(recs)
    st.Class2Count = 4 + len(P["oprof"])

    # --- chws: opening bracket moves left (single positioning, one value per glyph)
    chain, single = find_chain(font)
    glyphs = sorted(open_prep, key=order)
    ss = ot.SinglePos()
    ss.Format = 2
    ss.Coverage = ot.Coverage()
    ss.Coverage.glyphs = glyphs
    ss.ValueFormat = 0x0001 | 0x0004 if static else (0x0001 | 0x0004 | 0x0010 | 0x0040)
    ss.Value = []
    for g in glyphs:
        base, key = open_prep[g]
        v = ot.ValueRecord()
        v.XPlacement, v.XAdvance = base, base
        if not static:
            v.XPlaDevice = rows.device(key)
            v.XAdvDevice = rows.device(key)
        ss.Value.append(v)
    ss.ValueCount = len(ss.Value)
    single.SubTable = [ss]
    single.SubTableCount = 1

    # --- halt
    halt = find_halt(font)
    if halt is not None:
        keep = []
        for s_ in halt.SubTable:
            s2 = sub(s_)
            gl = set(s2.Coverage.glyphs)
            if not (gl & (set(halt_c_prep) | set(halt_o_prep))):
                keep.append(s_)               # the middle dots / commas: left as add-chws made them
        # closing brackets and 、。 (-500 as before)
        cl = sorted(list(halt_c_prep) + marks, key=order)
        sc = ot.SinglePos()
        sc.Format = 2
        sc.Coverage = ot.Coverage()
        sc.Coverage.glyphs = cl
        sc.ValueFormat = 0x0004 if static else (0x0004 | 0x0040)
        sc.Value = []
        for g in cl:
            v = ot.ValueRecord()
            if g in halt_c_prep:
                base, key = halt_c_prep[g]
                v.XAdvance = base
                if not static:
                    v.XAdvDevice = rows.device(key)
            else:
                v.XAdvance = -500
                if not static:
                    v.XAdvDevice = None
            sc.Value.append(v)
        sc.ValueCount = len(sc.Value)
        og = sorted(halt_o_prep, key=order)
        so = ot.SinglePos()
        so.Format = 2
        so.Coverage = ot.Coverage()
        so.Coverage.glyphs = og
        so.ValueFormat = 0x0001 | 0x0004 if static else (0x0001 | 0x0004 | 0x0010 | 0x0040)
        so.Value = []
        for g in og:
            base, key = halt_o_prep[g]
            v = ot.ValueRecord()
            v.XPlacement, v.XAdvance = base, base
            if not static:
                v.XPlaDevice = rows.device(key)
                v.XAdvDevice = rows.device(key)
            so.Value.append(v)
        so.ValueCount = len(so.Value)
        halt.SubTable = [sc, so] + keep
        halt.SubTableCount = len(halt.SubTable)
    return P


# ------------------------------------------------------------------------------------------- verify
def verify(path):
    from fontTools.varLib import instancer
    base = TTFont(path)
    cm = base.getBestCmap()
    ws = ((None,) if "fvar" not in base else (100, 400, 900))
    print("smallest ink gap in units (tell the pair that is smallest)")
    for w in ws:
        f = base if w is None else instancer.instantiateVariableFont(TTFont(path), {"wght": w}, inplace=False)
        gs = f.getGlyphSet()
        cm = f.getBestCmap()

        def ink(cp):
            n = cm[cp]
            bp = BoundsPen(gs)
            gs[n].draw(bp)
            return gs[n].width, bp.bounds[0], bp.bounds[2]

        li, st = find_pair_lookup(f)
        chain, single = find_chain(f)
        sv = {}
        s_ = sub(single.SubTable[0])
        for g, v in zip(s_.Coverage.glyphs, s_.Value):
            sv[g] = (getattr(v, "XPlacement", 0), getattr(v, "XAdvance", 0))
        halt = find_halt(f)
        hv = {}
        if halt is not None:
            for s2 in halt.SubTable:
                s2 = sub(s2)
                if s2.Format == 1:
                    for g in s2.Coverage.glyphs:
                        hv[g] = (getattr(s2.Value, "XPlacement", 0) or 0, getattr(s2.Value, "XAdvance", 0) or 0)
                else:
                    for g, v in zip(s2.Coverage.glyphs, s2.Value):
                        hv[g] = (getattr(v, "XPlacement", 0) or 0, getattr(v, "XAdvance", 0) or 0)

        def pair_adv(a, b):
            if a not in st.Coverage.glyphs:
                return 0
            c1 = st.ClassDef1.classDefs.get(a, 0) if st.ClassDef1 else 0
            c2 = st.ClassDef2.classDefs.get(b, 0)
            v = st.Class1Record[c1].Class2Record[c2].Value1
            return getattr(v, "XAdvance", 0) if v else 0

        closing_names = set(cm[c] for c in CLOSING if c in cm)

        def gap_chws(a_cp, b_cp):
            a, b = cm[a_cp], cm[b_cp]
            aw, _, ax1 = ink(a_cp)
            _, bx0, _ = ink(b_cp)
            if a in closing_names or a in set(cm[c] for c in MARKS if c in cm):
                # closing bracket first: only its advance changes, an opening bracket after it is not moved
                return aw + pair_adv(a, b) - ax1 + bx0
            pa, ada = sv.get(a, (0, 0))            # opening bracket first: it was moved itself (run of brackets)
            pb = sv.get(b, (0, 0))[0]
            return aw + ada - ax1 - pa + pb + bx0

        def gap_halt(a_cp, b_cp):
            a, b = cm[a_cp], cm[b_cp]
            aw, _, ax1 = ink(a_cp)
            _, bx0, _ = ink(b_cp)
            pa, ada = hv.get(a, (0, 0))
            pb = hv.get(b, (0, 0))[0]
            return aw + ada - ax1 - pa + pb + bx0

        cl = [c for c in CLOSING if c in cm and c not in MARKS]
        op = [c for c in OPENING if c in cm]
        mk = [c for c in MARKS if c in cm]
        lab = "static" if w is None else "wght %d" % w
        groups = [("chws closing>、。", gap_chws, cl, mk), ("chws closing>opening", gap_chws, cl, op),
                  ("chws closing>closing", gap_chws, cl, cl), ("chws opening>opening", gap_chws, op, op),
                  ("halt closing>opening", gap_halt, cl, op),
                  ("halt closing>closing", gap_halt, cl, cl), ("halt opening>opening", gap_halt, op, op),
                  ("halt opening>closing", gap_halt, op, cl)]
        print("  %s" % lab)
        for name, fn, A, B in groups:
            best = min(((fn(a, b), a, b) for a in A for b in B), key=lambda t: t[0])
            print("    %-24s min %5d   at U+%04X > U+%04X" % (name, best[0], best[1], best[2]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("font")
    ap.add_argument("-o", "--output")
    ap.add_argument("--gap", type=float, default=200, help="smallest ink gap closing bracket > 、/。 (default 200)")
    ap.add_argument("--gap-open", type=float, default=290, help="ink gap closing bracket > opening bracket in chws, same for every pair (default 290)")
    ap.add_argument("--gap-close", type=float, default=180, help="smallest ink gap closing bracket > closing bracket in chws (default 180)")
    ap.add_argument("--margin-open", type=float, default=140, help="space kept in front of an opening bracket that follows an opening bracket / space in chws (default 140)")
    ap.add_argument("--margin-chws", type=float, default=100, help="space kept behind / in front of a bracket in chws (default 100)")
    ap.add_argument("--margin-halt", type=float, default=130, help="space kept behind / in front of a bracket in halt (default 130)")
    ap.add_argument("--verify", action="store_true", help="measure a finished font")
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
        print("sets completed (%d glyph entries added, e.g. %s)" % (len(added), ", ".join(sorted(set(added))[:6])))
    apply(font, args.gap, args.margin_chws, args.margin_halt, args.gap_open, args.gap_close, args.margin_open)
    out = args.output or args.font
    font.save(out)
    print("saved:", out)


if __name__ == "__main__":
    main()
