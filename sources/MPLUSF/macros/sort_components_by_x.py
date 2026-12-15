# MenuTitle: Sort components left to right (all master layers)
# -*- coding: utf-8 -*-
# Puts the components of the listed glyphs in the same order in every master: ascending x position
# (paths stay where they are in the shape list). DRY_RUN = True only prints. Nothing is saved.

DRY_RUN = True
GLYPHS = ["quotedblbase"]

font = Glyphs.font

def is_comp(s):
    return "GSComponent" in s.__class__.__name__

for name in GLYPHS:
    g = font.glyphs[name]
    if g is None:
        print("no such glyph: " + name); continue
    print("== " + name)
    for l in g.layers:
        if l.layerId != l.associatedMasterId:
            continue
        shapes = list(l.shapes)
        cpos = [k for k, s in enumerate(shapes) if is_comp(s)]
        comps = [shapes[k] for k in cpos]
        order = sorted(range(len(comps)), key=lambda i: comps[i].position.x)
        show = lambda cs: [(c.componentName, int(c.position.x), int(c.position.y)) for c in cs]
        if order == list(range(len(comps))):
            print("  %-12s already in order %s" % (l.name, show(comps)))
            continue
        print("  %-12s before %s" % (l.name, show(comps)))
        if not DRY_RUN:
            copies = [s.copy() for s in shapes]
            for slot, i in zip(cpos, order):
                copies[slot] = comps[i].copy()
            while len(l.shapes) > 0:
                del l.shapes[0]
            for s in copies:
                l.shapes.append(s)
            print("  %-12s after  %s" % ("", show(list(c for c in l.shapes if is_comp(c)))))
print("DRY_RUN = True: nothing changed." if DRY_RUN else "done. Not saved.")
