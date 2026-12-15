# MenuTitle: Copy F1 layers to F2 (box drawing etc.)
# -*- coding: utf-8 -*-
# Glyphs macro (Window > Macro Panel). Copies the outlines, components, anchors and width of the
# F1 masters to the F2 masters of the same weight (Thin F1 -> Thin F2, Medium F1 -> Medium F2, ...)
# for the characters listed in CHARS.
#
# Safe by default: a destination layer that already has content is NOT overwritten (set OVERWRITE = True to change that).
# Components: if a copied glyph uses a component whose F2 layer is still empty, that glyph is copied too.
# Nothing is saved. Check the result, then save yourself (or close without saving to undo).

CHARS = "▁▂▃▄▅▆▇█▀▔▏▎▍▌▋▊▉▐▕▖▗▘▙▚▛▜▝▞▟░▒▓■▲▶▼◀╦╗╔═╩╝╚║╬╣╠╥╖╓╤╕╒╍╏╻╸╾╺╹╿╮╭╯╰╳╲╱╌╎╷┬┐┌─╴╼╶╵╽┴┘└│┼┤├╨╜╙╧╛╘╫╢╟╪╡╞━┃┄┅┆┇┈┉┊┋┍┎┏┑┒┓┕┖┗┙┚┛┝┞┟┠┡┢┣┥┦┧┨┩┪┫┭┮┯┰┱┲┳┵┶┷┸┹┺┻┽┾┿╀╁╂╃╄╅╆╇╈╉╊╋"
SRC_SUFFIX = " F1"
DST_SUFFIX = " F2"
OVERWRITE = False

font = Glyphs.font

def is_empty(layer):
    return len(layer.paths) == 0 and len(layer.components) == 0

# master pairs
pairs = []
by_name = dict((m.name, m) for m in font.masters)
for m in font.masters:
    if m.name.endswith(SRC_SUFFIX):
        dst = by_name.get(m.name[:-len(SRC_SUFFIX)] + DST_SUFFIX)
        if dst is None:
            print("no F2 master for %s" % m.name)
        else:
            pairs.append((m, dst))
print("master pairs: " + ", ".join("%s -> %s" % (a.name, b.name) for a, b in pairs))

# unicode -> glyph
by_uni = {}
for g in font.glyphs:
    for u in (g.unicodes or []):
        by_uni[int(u, 16)] = g

todo = []
missing = []
for ch in CHARS:
    g = by_uni.get(ord(ch))
    if g is None:
        missing.append(ch)
    elif g.name not in todo:
        todo.append(g.name)

copied, skipped, empty_src = [], [], []
i = 0
while i < len(todo):
    name = todo[i]; i += 1
    g = font.glyphs[name]
    for src_m, dst_m in pairs:
        src = g.layers[src_m.id]
        dst = g.layers[dst_m.id]
        if is_empty(src):
            empty_src.append("%s (%s)" % (name, src_m.name))
            continue
        if not is_empty(dst) and not OVERWRITE:
            skipped.append("%s (%s)" % (name, dst_m.name))
            continue
        if OVERWRITE:
            while len(dst.shapes) > 0:
                del dst.shapes[0]
        for sh in src.shapes:
            dst.shapes.append(sh.copy())
            if sh.__class__.__name__ == "GSComponent":
                base = sh.componentName
                if base not in todo and base in font.glyphs:
                    if is_empty(font.glyphs[base].layers[dst_m.id]):
                        todo.append(base)
        dst.anchors = [a.copy() for a in src.anchors]
        dst.width = src.width
        copied.append("%s (%s)" % (name, dst_m.name))

print("copied layers: %d" % len(copied))
print("skipped (destination not empty): %d" % len(skipped))
if skipped: print("   " + ", ".join(skipped[:40]))
print("source empty: %d" % len(empty_src))
if empty_src: print("   " + ", ".join(empty_src[:40]))
if missing: print("characters not in the font: " + " ".join(missing))
extra = [n for n in todo[len(set(by_uni[ord(c)].name for c in CHARS if ord(c) in by_uni)):]]
if extra: print("component glyphs copied as well: " + ", ".join(extra))
print("done. Not saved.")
