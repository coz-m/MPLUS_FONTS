# MenuTitle: Remove ALL brace layers (and brace+bracket layers) for listed glyphs
# -*- coding: utf-8 -*-
# For the glyphs in GLYPHS: deletes every intermediate ("brace", e.g. {200, 200}) layer, including the
# combined brace+bracket ones like "[100<MORF<150] {200, 200}". Plain bracket layers on the masters stay.
# DRY_RUN = True only lists. Set DRY_RUN = False to delete. Nothing is saved.
import re

GLYPHS = ["B", "a", "ordfeminine"]
DRY_RUN = True

font = Glyphs.font
brace = re.compile(r"\{[^}]*\}")
master_ids = [m.id for m in font.masters]

def is_brace(layer):
    if brace.search(layer.name or ""):
        return True
    try:
        attrs = layer.attributes
        if attrs and attrs.get("coordinates"):
            return True
    except Exception:
        pass
    return False

targets = []
for name in GLYPHS:
    g = font.glyphs[name]
    if g is None:
        print("glyph not found: " + name)
        continue
    for l in g.layers:
        if l.layerId not in master_ids and is_brace(l):
            targets.append((g, l))

print("brace layers to delete: %d" % len(targets))
for g, l in targets:
    print("  %s : %s" % (g.name, l.name))

if not DRY_RUN:
    for g, l in targets:
        del g.layers[l.layerId]
    print("deleted %d layers. Not saved." % len(targets))
else:
    print("DRY_RUN = True: nothing deleted.")
