# MenuTitle: Decompose components in chosen glyphs (all layers)
# -*- coding: utf-8 -*-
# glyphsLib cannot handle a glyph whose bracket layers differ from the bracket layers of the components it uses
# ("different alternate layers to components that it uses"); the bracket layers are then dropped.
# This macro decomposes the components of the listed glyphs in ALL their layers (masters and bracket layers).
# DRY_RUN = True only prints what is there. Nothing is saved.

DRY_RUN = True
GLYPHS = ["baht", "peso"]

font = Glyphs.font
total = 0
for name in GLYPHS:
    g = font.glyphs[name]
    if g is None:
        print("no such glyph: " + name)
        continue
    print("== " + name)
    for l in g.layers:
        comps = [c.componentName for c in l.components]
        if not comps:
            continue
        before = len(l.paths)
        line = "  %-36s components %s  paths %d" % (l.name, comps, before)
        total += 1
        if not DRY_RUN:
            l.decomposeComponents()
            line += "  ->  paths %d, components %d" % (len(l.paths), len(l.components))
        print(line)
print("layers with components: %d" % total)
print("DRY_RUN = True: nothing changed." if DRY_RUN else "done. Compare the shapes visually. Not saved.")
