#!/usr/bin/env python3
"""Cut the static fonts of M PLUS F Latin out of the variable font.

For every weight (Thin .. Black) and both ends of the Morph axis (F1 = 0, F2 = 60) it writes
  <out>/ttf/MPLUSF1Latin-Thin.ttf ...       (static TrueType)
  <out>/otf/MPLUSF1Latin-Thin.otf ...       (static CFF, converted from the TrueType outlines)
  <out>/webfonts/MPLUSF1Latin-Thin.woff2 .. (static) and MPLUSFLatin[MORF,wght].woff2 (variable)
F1 and F2 are two families: "M PLUS F1 Latin" and "M PLUS F2 Latin".

With --italic the same is done for the italic variable font; the files are called
  MPLUSF1Latin-Italic.ttf (Regular Italic), MPLUSF1Latin-ThinItalic.ttf, MPLUSF1Latin-BoldItalic.ttf ...
and the italic styles are named the way the RIBBI rule asks (Italic / Bold Italic in name IDs 1-2, all the others
in name IDs 16-17).

Usage:
  python3 sources/scripts/build_mplusf_static.py [--src VF.ttf] [--out fonts/MPLUSF] [--only ttf,otf,woff2] [--italic]
The glyph substitutions that depend on the axes (bracket layers) are kept as a plain 'rvrn' feature.
"""
import argparse, os, sys
from fontTools.ttLib import TTFont, newTable
from fontTools.varLib import instancer
from fontTools import subset
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.qu2cuPen import Qu2CuPen

FAMILY = "M PLUS F Latin"
WEIGHTS = [("Thin", 100), ("ExtraLight", 200), ("Light", 300), ("Regular", 400), ("Medium", 500),
           ("SemiBold", 600), ("Bold", 700), ("ExtraBold", 800), ("Black", 900)]
MORPHS = [("F1", 0), ("F2", 60)]


def set_names(font, family, style, weight, italic=False):
    """style is the upright style name (Thin ... Black); with italic=True the font becomes <style> Italic."""
    ribbi = style in ("Regular", "Bold")
    name = font["name"]
    if italic:
        sub = "Italic" if style == "Regular" else style + " Italic"          # name ID 2 / 17: "Italic", "Bold Italic", "Thin Italic" ...
        ps = family.replace(" ", "") + "-" + ("Italic" if style == "Regular" else style + "Italic")
    else:
        sub = style
        ps = family.replace(" ", "") + "-" + style
    full = "%s %s" % (family, sub)
    version = name.getDebugName(5) or "Version 1.000"
    vendor = font["OS/2"].achVendID.strip() or "NONE"
    for rec in list(name.names):                      # drop axis names, variations prefix, old style names
        if rec.nameID >= 256 or rec.nameID in (1, 2, 3, 4, 6, 16, 17, 21, 22, 25):
            name.removeNames(nameID=rec.nameID)
    def put(i, s):
        name.setName(s, i, 3, 1, 0x409)
    put(1, family if ribbi else "%s %s" % (family, style))
    if italic:
        put(2, "Bold Italic" if style == "Bold" else "Italic")
    else:
        put(2, style if ribbi else "Regular")
    put(3, "%s;%s;%s" % (version.replace("Version ", ""), vendor, ps))
    put(4, full)
    put(6, ps)
    if not ribbi:
        put(16, family)
        put(17, sub)
    os2, head = font["OS/2"], font["head"]
    os2.usWeightClass = weight
    sel = os2.fsSelection & ~(1 | 32 | 64)
    if italic:
        sel |= 1                                   # ITALIC
        if style == "Bold":
            sel |= 32                              # BOLD
        # REGULAR (bit 6) stays off for italics
    else:
        sel |= 32 if style == "Bold" else 64
    os2.fsSelection = sel
    head.macStyle = (1 if style == "Bold" else 0) | (2 if italic else 0)
    return ps, full


def prune_unused_glyphs(font):
    """Drop glyphs that cannot be reached any more (e.g. the F2-only bracket alternates in an F1 font)."""
    before = len(font.getGlyphOrder())
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    opts.glyph_names = True
    opts.hinting = True
    opts.legacy_kern = True
    opts.drop_tables = []
    s = subset.Subsetter(opts)
    s.populate(unicodes=list(font.getBestCmap().keys()))
    s.subset(font)
    return before - len(font.getGlyphOrder())


def make_static(vf_path, family, style, weight, morf, prune=True, italic=False):
    vf = TTFont(vf_path)
    font = instancer.instantiateVariableFont(vf, {"wght": weight, "MORF": morf}, inplace=False)
    for t in ("STAT", "fvar", "avar", "gvar", "HVAR", "MVAR", "cvar"):
        if t in font:
            del font[t]
    if prune:
        n = prune_unused_glyphs(font)
        print("  %s %s: removed %d unreachable glyphs" % (family, style, n))
    ps, full = set_names(font, family, style, weight, italic)
    font["OS/2"].recalcAvgCharWidth(font)
    return font, ps, full


def to_cff(font, ps, full, family):
    """Replace the glyf outlines by CFF outlines (quadratic -> cubic, lossless within 1 unit)."""
    gs = font.getGlyphSet()
    order = font.getGlyphOrder()
    charstrings = {}
    for gname in order:
        rec = DecomposingRecordingPen(gs)
        gs[gname].draw(rec)
        t2 = T2CharStringPen(font["hmtx"][gname][0], None)
        rec.replay(Qu2CuPen(t2, max_err=1.0, all_cubic=True, reverse_direction=True))
        charstrings[gname] = t2.getCharString()
    fb = FontBuilder(font["head"].unitsPerEm, isTTF=False)
    fb.setupGlyphOrder(order)
    fb.setupCFF(ps, {"FullName": full, "FamilyName": family}, charstrings, {})
    for t in ("glyf", "loca", "gasp", "prep", "fpgm", "cvt "):
        if t in font:
            del font[t]
    font["CFF "] = fb.font["CFF "]
    font.sfntVersion = "OTTO"
    font["maxp"] = newTable("maxp")
    font["maxp"].tableVersion = 0x00005000
    font["maxp"].numGlyphs = len(order)
    font["post"].formatType = 3.0
    return font


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default=None, help="default: fonts/MPLUSF/variable/MPLUSFLatin[MORF,wght].ttf "
                    "(MPLUSFLatin-Italic[MORF,wght].ttf with --italic)")
    ap.add_argument("--italic", action="store_true", help="build the italic styles from the italic variable font")
    ap.add_argument("--out", default="fonts/MPLUSF")
    ap.add_argument("--only", default="ttf,otf,woff2")
    ap.add_argument("--keep-unused", action="store_true", help="do not remove unreachable glyphs")
    args = ap.parse_args()
    if args.src is None:
        args.src = "fonts/MPLUSF/variable/MPLUSFLatin%s[MORF,wght].ttf" % ("-Italic" if args.italic else "")
    kinds = set(args.only.split(","))
    if "woff2" in kinds:
        try:
            import brotli  # noqa
        except ImportError:
            print("woff2 needs the 'brotli' package (pip install brotli); skipping woff2.")
            kinds.discard("woff2")
    for k in sorted(kinds):
        os.makedirs(os.path.join(args.out, {"ttf": "ttf", "otf": "otf", "woff2": "webfonts"}[k]), exist_ok=True)

    if "woff2" in kinds:
        vf = TTFont(args.src)
        vf.flavor = "woff2"
        p = os.path.join(args.out, "webfonts", "MPLUSFLatin%s[MORF,wght].woff2" % ("-Italic" if args.italic else ""))
        vf.save(p); print("wrote", p)

    for mname, morf in MORPHS:
        family = "M PLUS %s Latin" % mname
        for style, weight in WEIGHTS:
            font, ps, full = make_static(args.src, family, style, weight, morf, prune=not args.keep_unused, italic=args.italic)
            if "ttf" in kinds or "woff2" in kinds:
                if "ttf" in kinds:
                    p = os.path.join(args.out, "ttf", ps + ".ttf")
                    font.save(p); print("wrote", p)
                if "woff2" in kinds:
                    f2 = TTFont(os.path.join(args.out, "ttf", ps + ".ttf")) if "ttf" in kinds else font
                    f2.flavor = "woff2"
                    p = os.path.join(args.out, "webfonts", ps + ".woff2")
                    f2.save(p); print("wrote", p)
            if "otf" in kinds:
                src_font = TTFont(os.path.join(args.out, "ttf", ps + ".ttf")) if "ttf" in kinds else font
                otf = to_cff(src_font, ps, full, family)
                p = os.path.join(args.out, "otf", ps + ".otf")
                otf.save(p); print("wrote", p)


if __name__ == "__main__":
    main()
