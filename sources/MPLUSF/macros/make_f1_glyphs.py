# MenuTitle: Split glyphs into F2 base + F1 ".f1" glyph (independent kerning)
# -*- coding: utf-8 -*-
# Glyphs macro (Window > Macro Panel). For every glyph in GLYPHS (and, if INCLUDE_COMPOSITES, every glyph that is built
# from them, e.g. aacute from a):
#   X      -> keeps the F2 design in ALL masters
#   X.f1   -> new glyph with the F1 design in ALL masters
# so neither glyph changes shape along the Morph axis any more (only along weight). The build script
# (build_mplusf.py) swaps X -> X.f1 in the F1 half of the Morph axis.
#
# Where is the "F1 design" / "F2 design" of a glyph?  The F1 design is the F1 master layer, unless the glyph has a
# Morph bracket layer for the F1 half ([150‹MORF‹200]); then it is that bracket layer. The F2 design is the F2 master
# layer, unless there is a bracket layer for the F2 half ([100‹MORF‹150]). (Typical: "a" has F2-half brackets,
# "ampersand" has F1-half brackets.) Those Morph-only bracket layers are DELETED from the base glyph afterwards,
# because the build script does the switching now.
#
# Kerning: X.f1 gets its own kerning groups (name + "_f1") and a COPY of all kerning pairs of X, in every master.
# From then on X and X.f1 are kerned independently.
#
# DRY_RUN = True only prints the plan. Nothing is saved. Back up / commit first!
# Run it ONCE. A glyph whose ".f1" glyph already exists is skipped.
from GlyphsApp import *
import re

DRY_RUN = True
GLYPHS = ["a", "ampersand"]
INCLUDE_COMPOSITES = True          # also split glyphs that use these as components (aacute, abreve, ...)
SUFFIX = ".f1"
GROUP_SUFFIX = "_f1"
F1 = " F1"
F2 = " F2"
MID = 150                          # design value of the Morph midpoint (F2 = 100 ... F1 = 200)
DELETE_MORPH_BRACKETS = True       # delete Morph-only bracket layers of the base glyphs after copying
BRACKET = re.compile(r"\[\s*(\d+)\s*‹\s*MORF\s*‹\s*(\d+)\s*\]")

font = Glyphs.font

# ---- master pairs (same weight: F1 master, F2 master)
by_name = dict((m.name, m) for m in font.masters)
pairs = []
for m in font.masters:
    if m.name.endswith(F1):
        other = by_name.get(m.name[:-len(F1)] + F2)
        if other is None:
            raise Exception("no F2 master for " + m.name)
        pairs.append((m, other))
print("master pairs: " + ", ".join("%s -> %s" % (a.name, b.name) for a, b in pairs))
if len(pairs) * 2 != len(font.masters):
    raise Exception("master names must end with ' F1' / ' F2'")

# ---- which glyphs
targets = []
for n in GLYPHS:
    if font.glyphs[n] is None:
        raise Exception("glyph not found: " + n)
    targets.append(n)

def component_names(g):
    names = set()
    for l in g.layers:
        for s in l.shapes:
            if s.__class__.__name__ == "GSComponent":
                names.add(s.componentName)
    return names

if INCLUDE_COMPOSITES:
    changed = True
    while changed:
        changed = False
        for g in font.glyphs:
            if g.name in targets or g.name.endswith(SUFFIX) or not g.export:
                continue
            if component_names(g) & set(targets):
                targets.append(g.name)
                changed = True

todo = [n for n in targets if font.glyphs[n + SUFFIX] is None]
skipped = [n for n in targets if font.glyphs[n + SUFFIX] is not None]
print("glyphs to split (%d): %s" % (len(todo), " ".join(todo)))
if skipped:
    print("already have %s, skipped: %s" % (SUFFIX, " ".join(skipped)))
tset = set(todo)

# ---- find the F1 / F2 design layer of every glyph and master
def morph_bracket(glyph, master, half):
    """the Morph-only bracket layer of this master for half 'F1' or 'F2', or None"""
    for l in glyph.layers:
        if l.layerId == l.associatedMasterId or l.associatedMasterId != master.id:
            continue
        mt = BRACKET.search(l.name)
        if not mt or "," in l.name:
            continue
        lo, hi = int(mt.group(1)), int(mt.group(2))
        if hi <= MID and half == "F2":
            return l
        if lo >= MID and half == "F1":
            return l
    return None

design = {}          # (glyph name, half, master id) -> source layer
morph_brackets = {}  # glyph name -> [layer ids to delete]
for n in todo:
    g = font.glyphs[n]
    used = {"F1": set(), "F2": set()}
    for f1m, f2m in pairs:
        for half, m in (("F1", f1m), ("F2", f2m)):
            b = morph_bracket(g, m, half)
            design[(n, half, m.id)] = b if b is not None else g.layers[m.id]
            used[half].add("bracket layer" if b is not None else "master layer")
    mb = []
    for l in g.layers:
        if l.layerId == l.associatedMasterId:
            continue
        if BRACKET.search(l.name) and "," not in l.name:
            mb.append(l.layerId)
        elif "{" in l.name or "[" in l.name:
            print("  %s has the layer '%s'  -> NOT touched, check it" % (n, l.name))
    morph_brackets[n] = mb
    if n in GLYPHS or mb:
        print("  %s: F1 design = %s, F2 design = %s; Morph bracket layers: %d" % (
            n, "/".join(sorted(used["F1"])), "/".join(sorted(used["F2"])), len(mb)))

# ---- kerning group maps
key_map = {}          # kerning key (group key) -> new group key
group_names = {}      # glyph name -> (new left group, new right group)
for n in todo:
    g = font.glyphs[n]
    lg, rg = g.leftKerningGroup, g.rightKerningGroup
    nl = lg + GROUP_SUFFIX if lg else None
    nr = rg + GROUP_SUFFIX if rg else None
    group_names[n] = (nl, nr)
    if lg:
        key_map["@MMK_R_" + lg] = "@MMK_R_" + nl
    if rg:
        key_map["@MMK_L_" + rg] = "@MMK_L_" + nr
print("kerning groups that get an f1 twin: " + " ".join(sorted(key_map.values())))

id_to_name = {}
for g in font.glyphs:
    try:
        id_to_name[g.id] = g.name
    except Exception:
        pass

def resolve(key):
    if key.startswith("@"):
        return key
    if key in id_to_name:
        return id_to_name[key]
    g = font.glyphs[key]
    return g.name if g is not None else key

def key_options(key):
    """[original, mapped] (mapped only if this key belongs to a glyph that gets an .f1 twin)"""
    k = resolve(key)
    if k.startswith("@"):
        m = key_map.get(k, k)
    else:
        m = k + SUFFIX if k in tset else k
    return [k] if m == k else [k, m]

kern_plan = {}
for m in font.masters:
    kern = font.kerning.get(m.id, {}) if hasattr(font.kerning, "get") else font.kerning[m.id]
    new_pairs = []
    for left, rights in list(kern.items()):
        for right, value in list(rights.items()):
            lo, ro = key_options(left), key_options(right)
            for nl in lo:
                for nr in ro:
                    if nl == lo[0] and nr == ro[0]:
                        continue            # the original pair itself
                    new_pairs.append((nl, nr, value))
    kern_plan[m.id] = new_pairs
print("kerning pairs to copy per master: " + ", ".join("%s %d" % (m.name, len(kern_plan[m.id])) for m in font.masters))

if DRY_RUN:
    print("\nDRY_RUN = True: nothing changed. Set DRY_RUN = False to do it.")
else:
    def fill(dst, src, rename, fallback=None):
        # copy first: src and dst may be layers of the same glyph
        shapes = [s.copy() for s in src.shapes]
        anchors = [a.copy() for a in src.anchors]
        if not anchors and fallback is not None:
            anchors = [a.copy() for a in fallback.anchors]
        width = src.width
        while len(dst.shapes) > 0:
            del dst.shapes[0]
        for c in shapes:
            if rename and c.__class__.__name__ == "GSComponent" and c.componentName in tset:
                c.componentName = c.componentName + SUFFIX
            dst.shapes.append(c)
        dst.anchors = anchors
        dst.width = width

    # pass 1: create X.f1 (the F1 design in both masters of a weight)
    for n in todo:
        base = font.glyphs[n]
        new = GSGlyph(n + SUFFIX)
        font.glyphs.append(new)
        for f1m, f2m in pairs:
            src = design[(n, "F1", f1m.id)]
            for m in (f1m, f2m):
                fill(new.layers[m.id], src, True, base.layers[f1m.id])
        new.leftKerningGroup, new.rightKerningGroup = group_names[n]
        new.category, new.subCategory = base.category, base.subCategory
        new.script = base.script
        for attr in ("leftMetricsKey", "rightMetricsKey", "widthMetricsKey"):
            v = getattr(base, attr)
            if v and v.startswith("=") and v[1:] in tset:
                v = v + SUFFIX
            setattr(new, attr, v)
        new.export = True
    # pass 2: the base glyph gets the F2 design in both masters of a weight; Morph brackets are deleted
    for n in todo:
        base = font.glyphs[n]
        for f1m, f2m in pairs:
            src = design[(n, "F2", f2m.id)]
            for m in (f1m, f2m):
                fill(base.layers[m.id], src, False, base.layers[f2m.id])
        if DELETE_MORPH_BRACKETS:
            for lid in morph_brackets[n]:
                del base.layers[lid]
    # kerning
    for m in font.masters:
        for l, r, v in kern_plan[m.id]:
            font.setKerningForPair(m.id, l, r, v)
    print("\nDone: %d glyphs split. NOT saved. Check in Edit View (Morph in the F1/F2 masters), then save." % len(todo))
