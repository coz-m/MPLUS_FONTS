#!/usr/bin/env python3
"""Makes three renamed test copies of an OTF for the Windows GDI problem (all glyphs drawn with xAvgCharWidth):
   A: panose bProportion 9 -> 0
   B: post.isFixedPitch 1 -> 0
   C: both changed
The copies get another family name ("... GDI-A" etc.) so that they can be installed next to the original.
Usage:  python3 sources/scripts/make_gdi_test_otf.py fonts/MPLUS1CodeLIG/otf/MPLUS1CodeLIG-Regular.otf [outdir]
"""
import os
import sys
from fontTools.ttLib import TTFont

VARIANTS = {"A": dict(prop=0, fixed=None), "B": dict(prop=None, fixed=0), "C": dict(prop=0, fixed=0)}


def rename(font, tag):
    name = font["name"]
    fam_old = name.getDebugName(16) or name.getDebugName(1)
    fam_new = "%s GDI-%s" % (fam_old, tag)
    ps_old = name.getDebugName(6) or (font["CFF "].cff.fontNames[0] if "CFF " in font else fam_old.replace(" ", "") + "-Regular")
    ps_new = ps_old.replace("-", "-GDI%s-" % tag, 1) if "-" in ps_old else ps_old + "GDI" + tag
    for rec in list(name.names):
        s = rec.toUnicode()
        if rec.nameID in (1, 16):
            rec.string = fam_new
        elif rec.nameID in (3, 4, 6):
            rec.string = s.replace(ps_old, ps_new).replace(fam_old, fam_new)
    if "CFF " in font:
        cff = font["CFF "].cff
        cff.fontNames = [ps_new]
        td = cff.topDictIndex[0]
        if hasattr(td, "FullName"):
            td.FullName = td.FullName.replace(fam_old, fam_new)
        if hasattr(td, "FamilyName"):
            td.FamilyName = fam_new
    return ps_new


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = sys.argv[1]
    outdir = sys.argv[2] if len(sys.argv) > 2 else "build_test/gdi_test"
    os.makedirs(outdir, exist_ok=True)
    for tag, v in VARIANTS.items():
        f = TTFont(src)
        if v["prop"] is not None:
            f["OS/2"].panose.bProportion = v["prop"]
        if v["fixed"] is not None:
            f["post"].isFixedPitch = v["fixed"]
        ps = rename(f, tag)
        out = os.path.join(outdir, ps + os.path.splitext(src)[1])
        f.save(out)
        print("%s: bProportion %d isFixedPitch %d -> %s" % (tag, f["OS/2"].panose.bProportion, f["post"].isFixedPitch, out))


if __name__ == "__main__":
    main()
