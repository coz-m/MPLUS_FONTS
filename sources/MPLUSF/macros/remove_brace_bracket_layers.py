# MenuTitle: Remove combined brace+bracket layers
# -*- coding: utf-8 -*-
# Finds layers that are BOTH an intermediate ("brace", e.g. {200, 200}) and an alternate ("bracket",
# e.g. [100<MORF<150]) layer at the same time, e.g. "[100<MORF<150]{200, 200}".
# fontmake/glyphsLib cannot build these. DRY_RUN = True only lists them. Set DRY_RUN = False to delete them.
# Nothing is saved. Work on a backed-up / committed file.
import re

DRY_RUN = True

font = Glyphs.font
pat = re.compile(r"\[[^\]]*\].*\{[^}]*\}|\{[^}]*\}.*\[[^\]]*\]")

def is_combined(layer):
    name = layer.name or ""
    if pat.search(name):
        return True
    try:
        attrs = layer.attributes
        if attrs and attrs.get("coordinates") and attrs.get("axisRules"):
            return True
    except Exception:
        pass
    return False

found = []
for g in font.glyphs:
    for l in g.layers:
        if l.layerId != l.associatedMasterId and is_combined(l):
            found.append((g, l))

print("combined brace+bracket layers: %d" % len(found))
for g, l in found:
    print("  %s : %s (master %s)" % (g.name, l.name, font.masters[l.associatedMasterId].name if l.associatedMasterId in [m.id for m in font.masters] else l.associatedMasterId))

if not DRY_RUN:
    for g, l in found:
        del g.layers[l.layerId]
    print("deleted %d layers. Not saved." % len(found))
else:
    print("DRY_RUN = True: nothing deleted.")
