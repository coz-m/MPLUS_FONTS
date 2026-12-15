# MenuTitle: Swap two paths in selected layers of a glyph
# -*- coding: utf-8 -*-
# Swaps path number I and path number J (0-based, counting only paths, not components)
# in every layer of GLYPH whose name contains LAYER_NAME_CONTAINS.
# DRY_RUN = True only prints the path centres before and after. Nothing is saved.

DRY_RUN = True
GLYPH = "dollar"
LAYER_NAME_CONTAINS = "499"
I, J = 1, 2

font = Glyphs.font
g = font.glyphs[GLYPH]

def centres(layer):
    return [(int(p.bounds.origin.x + p.bounds.size.width / 2), int(p.bounds.origin.y + p.bounds.size.height / 2)) for p in layer.paths]

def is_path(s):
    return "GSPath" in s.__class__.__name__

count = 0
for l in g.layers:
    if l.layerId == l.associatedMasterId or LAYER_NAME_CONTAINS not in (l.name or ""):
        continue
    pos = [k for k, s in enumerate(l.shapes) if is_path(s)]
    if len(pos) <= max(I, J):
        print("skip (too few paths): " + l.name)
        continue
    print("%-34s before %s" % (l.name, centres(l)))
    count += 1
    if not DRY_RUN:
        shapes = list(l.shapes)
        copies = [s.copy() for s in shapes]
        copies[pos[I]] = shapes[pos[J]].copy()
        copies[pos[J]] = shapes[pos[I]].copy()
        while len(l.shapes) > 0:
            del l.shapes[0]
        for s in copies:
            l.shapes.append(s)
        print("%-34s after  %s" % ("", centres(l)))
print("layers touched: %d" % count)
print("DRY_RUN = True: nothing changed." if DRY_RUN else "done. Not saved.")
