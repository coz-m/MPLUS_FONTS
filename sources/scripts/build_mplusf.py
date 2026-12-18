#!/usr/bin/env python3
"""Build M PLUS F Latin variable font for Google Fonts (fontmake + small fixes).
Upright and Italic are built with the same script.

Usage (inside the venv, from the repository folder):
    python3 sources/scripts/build_mplusf.py                    # upright, output to build_test/
    python3 sources/scripts/build_mplusf.py --out fonts/MPLUSF/variable
    python3 sources/scripts/build_mplusf.py --italic           # italic, output to build_test/
    python3 sources/scripts/build_mplusf.py --italic --out fonts/MPLUSF/variable

Steps:
 1. fontmake builds master UFOs + designspace from the .glyphs file.
 2. The Morph axis is reversed in the designspace (F1 = user value 0 = default, F2 = 60), because the Glyphs file
    keeps F2 at the low end for its bracket layers. The .glyphs file itself is not changed.
 3. fontmake builds the variable font from the changed designspace.
 4. name table (nameID 25 for italics) / license URL, STAT axis values, gasp + prep (unhinted-font settings), canonical file name.
 5. (--italic only) italic flags: OS/2 fsSelection, head.macStyle, post.italicAngle, hhea caret slope,
    "Italic" in the names, and the ital axis in STAT (Italic = 1).
"""
import argparse, glob, math, os, shutil, subprocess, sys, tempfile

from fontTools.designspaceLib import DesignSpaceDocument

FAMILY = "M PLUS F Latin"
PS_PREFIX = "MPLUSFLatin"
DEFAULT_STYLE = "Medium"          # the default master (wght 500)
FINAL_NAME = "MPLUSFLatin[MORF,wght].ttf"
FINAL_NAME_ITALIC = "MPLUSFLatin-Italic[MORF,wght].ttf"
SRC_UPRIGHT = "sources/MPLUSF/MPLUS-F.glyphs"
SRC_ITALIC = "sources/MPLUSF/MPLUS-F-Italic.glyphs"
ITALIC_ANGLE = 8.0                # degrees, leaning to the right
AXIS = "Morph"                    # axis name in the designspace (tag MORF)


def flip_axis(ds, axis_name=AXIS):
    """Reverse one axis of a DesignSpaceDocument: design values x -> (lo+hi) - x, user default -> user minimum."""
    axis = next(a for a in ds.axes if a.name == axis_name)
    values = [s.designLocation[axis_name] for s in ds.sources if axis_name in s.designLocation]
    lo, hi = min(values), max(values)
    total = lo + hi

    def f(x):
        return total - x

    for src in ds.sources:
        loc = dict(src.designLocation)
        if axis_name in loc:
            loc[axis_name] = f(loc[axis_name])
            src.designLocation = loc
    for inst in ds.instances:
        loc = dict(inst.designLocation)
        if axis_name in loc:
            loc[axis_name] = f(loc[axis_name])
            inst.designLocation = loc
        uloc = dict(inst.userLocation) if inst.userLocation else {}
        if axis_name in uloc:
            uloc[axis_name] = (axis.minimum + axis.maximum) - uloc[axis_name]
            inst.userLocation = uloc
    for rule in ds.rules:
        for cs in rule.conditionSets:
            for cond in cs:
                if cond["name"] == axis_name:
                    mn, mx = cond.get("minimum"), cond.get("maximum")
                    new_min = f(mx) if mx is not None else None
                    new_max = f(mn) if mn is not None else None
                    cond["minimum"], cond["maximum"] = new_min, new_max
    axis.default = axis.minimum
    return ds


def add_swap_rules(ds, axis_name=AXIS, suffix=".f1"):
    """For every glyph pair "X" / "X.f1" in the masters, add a designspace rule that swaps X -> X.f1 in the F1 half of the
    Morph axis (call AFTER flip_axis: F1 = the low end). X.f1 holds the F1 design in all masters, X the F2 design."""
    from fontTools.designspaceLib import RuleDescriptor
    from fontTools.ufoLib import UFOReader
    names = set(UFOReader(ds.sources[0].path).getGlyphSet().keys())
    pairs = sorted((n[:-len(suffix)], n) for n in names if n.endswith(suffix) and n[:-len(suffix)] in names)
    if not pairs:
        return 0
    axis = next(a for a in ds.axes if a.name == axis_name)
    values = [s.designLocation[axis_name] for s in ds.sources if axis_name in s.designLocation]
    lo, hi = min(values), max(values)
    rule = RuleDescriptor(name="morph_f1_swap")
    rule.conditionSets = [[dict(name=axis_name, minimum=lo, maximum=(lo + hi) / 2.0)]]
    rule.subs = pairs
    ds.addRule(rule)
    print("swap rule (F1 half of %s): %d glyphs, e.g. %s" % (axis_name, len(pairs), ", ".join("%s->%s" % p for p in pairs[:4])))
    return len(pairs)


def add_gasp_prep(font):
    """Unhinted-font settings that Google Fonts expects (same as gftools fix-nonhinting):
    gasp: all four flags on for every size; prep: smart dropout control."""
    from fontTools.ttLib import newTable
    from fontTools.ttLib.tables import ttProgram
    gasp = newTable("gasp")
    gasp.version = 1
    gasp.gaspRange = {0xFFFF: 0x000F}
    font["gasp"] = gasp
    prep = newTable("prep")
    prep.program = ttProgram.Program()
    prep.program.fromBytecode(bytes([0xB8, 0x01, 0xFF, 0x85, 0xB0, 0x04, 0x8D]))   # PUSHW 0x01FF SCANCTRL, PUSHB 4 SCANTYPE
    font["prep"] = prep


def rename_feature_tag(font, old="rvrn", new="rclt"):
    """Rename a GSUB feature (used by FeatureVariations) and keep the feature list sorted and all indices valid."""
    gsub = font["GSUB"].table
    fl = gsub.FeatureList.FeatureRecord
    n = 0
    for r in fl:
        if r.FeatureTag == old:
            r.FeatureTag = new
            n += 1
    order = sorted(range(len(fl)), key=lambda i: (fl[i].FeatureTag, i))
    remap = {o: k for k, o in enumerate(order)}
    gsub.FeatureList.FeatureRecord = [fl[i] for i in order]

    def fix(ls):
        if ls is None:
            return
        ls.FeatureIndex = sorted(remap[i] for i in ls.FeatureIndex)
        ls.FeatureCount = len(ls.FeatureIndex)
        if ls.ReqFeatureIndex != 0xFFFF:
            ls.ReqFeatureIndex = remap[ls.ReqFeatureIndex]
    for sr in gsub.ScriptList.ScriptRecord:
        fix(sr.Script.DefaultLangSys)
        for lr in sr.Script.LangSysRecord:
            fix(lr.LangSys)
    fv = getattr(gsub, "FeatureVariations", None)
    if fv is not None:
        for rec in fv.FeatureVariationRecord:
            for sub in rec.FeatureTableSubstitution.SubstitutionRecord:
                sub.FeatureIndex = remap[sub.FeatureIndex]
    return n


def set_italic_flags(font, angle=ITALIC_ANGLE):
    """Mark the font as italic: OS/2 fsSelection bit 0 (ITALIC) on and bit 6 (REGULAR) off, head.macStyle bit 1,
    post.italicAngle (negative = leaning right) and the hhea caret slope."""
    os2 = font["OS/2"]
    os2.fsSelection = (os2.fsSelection | 0x01) & ~0x40
    font["head"].macStyle |= 0x02
    font["post"].italicAngle = -float(angle)
    font["hhea"].caretSlopeRise = 1000
    font["hhea"].caretSlopeRun = int(round(math.tan(math.radians(angle)) * 1000))


def italicize_instance_names(font):
    """Make sure every named instance of fvar says "Italic" ("Regular" becomes just "Italic")."""
    if "fvar" not in font:
        return 0
    name = font["name"]
    n = 0
    for inst in font["fvar"].instances:
        old = name.getDebugName(inst.subfamilyNameID)
        if not old or "Italic" in old:
            continue
        new = "Italic" if old == "Regular" else old + " Italic"
        inst.subfamilyNameID = name.addName(new)
        n += 1
    return n


def run(cmd):
    print(">>", " ".join(cmd))
    subprocess.run(cmd, check=True)


def finish_font(font, italic=False, angle=ITALIC_ANGLE, rules_last=False, roman_ital=False):
    """All the fixes applied after fontmake (name table, STAT, gasp/prep, italic flags). Works on a TTFont in place."""
    from fontTools.otlLib.builder import buildStatTable

    style_full = DEFAULT_STYLE + (" Italic" if italic else "")
    # ---- name table
    name = font["name"]

    def setn(i, text):
        for plat, enc, lang in ((3, 1, 0x409), (1, 0, 0)):
            name.setName(text, i, plat, enc, lang)
    setn(1, "%s %s" % (FAMILY, DEFAULT_STYLE))
    setn(2, "Italic" if italic else "Regular")
    setn(4, "%s %s" % (FAMILY, style_full))
    setn(6, "%s-%s" % (PS_PREFIX, style_full.replace(" ", "")))
    setn(16, FAMILY)
    setn(17, style_full)
    if italic:
        setn(25, PS_PREFIX + "Italic")    # variations PostScript name prefix: must end with "Italic" for italics
    for rec in name.names:
        if rec.nameID in (13, 14):
            rec.string = rec.toUnicode().replace("https://scripts.sil.org/OFL", "https://openfontlicense.org")

    # ---- STAT
    if "STAT" in font:
        del font["STAT"]
    weights = [("Thin", 100), ("ExtraLight", 200), ("Light", 300), ("Regular", 400), ("Medium", 500),
               ("SemiBold", 600), ("Bold", 700), ("ExtraBold", 800), ("Black", 900)]
    wvals = []
    for n, v in weights:
        d = {"name": n, "value": v}
        if v == 400:
            d["flags"] = 2            # elidable
            d["linkedValue"] = 700
        wvals.append(d)
    axes = [
        {"tag": "wght", "name": "Weight", "ordering": 0, "values": wvals},
        {"tag": "MORF", "name": "Morph", "ordering": 1, "values": [{"name": "Default", "value": 0, "flags": 2}]},
    ]
    if italic:
        # ital axis (not in fvar): Italic = 1
        axes.append({"tag": "ital", "name": "Italic", "ordering": 2, "values": [{"name": "Italic", "value": 1}]})
    elif roman_ital:
        # upright font: Roman = 0 (elidable, linked to Italic = 1). Off by default so the upright output stays as submitted.
        axes.append({"tag": "ital", "name": "Italic", "ordering": 2,
                     "values": [{"name": "Roman", "value": 0, "flags": 2, "linkedValue": 1}]})
    buildStatTable(font, axes, elidedFallbackName="Regular")

    # ---- gasp / prep
    add_gasp_prep(font)
    if rules_last:
        print("renamed %d rvrn feature(s) to rclt" % rename_feature_tag(font))
    if italic:
        set_italic_flags(font, angle)
        print("italic flags set (angle %s); %d instance name(s) got 'Italic'" % (angle, italicize_instance_names(font)))
    return font


def main():
    from fontTools.ttLib import TTFont

    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=None, help="default: %s (or %s with --italic)" % (SRC_UPRIGHT, SRC_ITALIC))
    ap.add_argument("--out", default="build_test")
    ap.add_argument("--italic", action="store_true", help="build the italic: flags, names and STAT for Italic")
    ap.add_argument("--italic-angle", type=float, default=ITALIC_ANGLE, help="italic angle in degrees (default %s)" % ITALIC_ANGLE)
    ap.add_argument("--roman-ital", action="store_true",
                    help="upright only: also write the ital axis (Roman = 0) to STAT")
    ap.add_argument("--rules-last", action="store_true",
                    help="apply the axis-dependent glyph substitutions after ccmp: rename the GSUB feature rvrn to rclt")
    ap.add_argument("--dotted-circle", action="store_true",
                    help="add a dotted circle glyph (U+25CC) with fontmake's DottedCircleFilter")
    args = ap.parse_args()
    if args.src is None:
        args.src = SRC_ITALIC if args.italic else SRC_UPRIGHT

    tmp = tempfile.mkdtemp(prefix="mplusf_")
    master_dir = os.path.join(tmp, "master_ufo")
    run(["fontmake", "-g", args.src, "-o", "ufo", "--master-dir", master_dir])
    dsfiles = glob.glob(os.path.join(master_dir, "*.designspace"))
    if len(dsfiles) != 1:
        sys.exit("expected one designspace in %s, found %s" % (master_dir, dsfiles))
    ds = DesignSpaceDocument.fromfile(dsfiles[0])
    flip_axis(ds)
    add_swap_rules(ds)
    flipped = os.path.join(master_dir, "flipped.designspace")
    ds.write(flipped)

    outdir = os.path.join(tmp, "out")
    cmd = ["fontmake", "-m", flipped, "-o", "variable", "--output-dir", outdir,
           "--flatten-components", "--filter", "DecomposeTransformedComponentsFilter"]
    if args.dotted_circle:
        cmd += ["--filter", "DottedCircleFilter(pre=True)"]
    run(cmd)
    built = glob.glob(os.path.join(outdir, "*.ttf"))
    if len(built) != 1:
        sys.exit("expected exactly one ttf in %s, found %s" % (outdir, built))
    path = built[0]

    font = TTFont(path)
    finish_font(font, italic=args.italic, angle=args.italic_angle, rules_last=args.rules_last, roman_ital=args.roman_ital)
    font.save(path)

    os.makedirs(args.out, exist_ok=True)
    final = os.path.join(args.out, FINAL_NAME_ITALIC if args.italic else FINAL_NAME)
    shutil.move(path, final)
    shutil.rmtree(tmp, ignore_errors=True)
    print("done:", final)


if __name__ == "__main__":
    main()
