# MenuTitle: Add Gacute / gacute (U+01F4 / U+01F5) to all open fonts
# -*- coding: utf-8 -*-
# Glyphs macro (Window > Macro Panel). Open the .glyphs files first (File > Open, several at once is fine), then run.
# For EVERY open font it creates Gacute and gacute, built like the font's own Aacute / aacute: the base component
# A is replaced by G (a by g), the accent component and its variant are kept, the components are aligned automatically,
# kerning groups are taken from Gbreve/G and gbreve/g.
# A glyph that already exists is skipped. Nothing is saved: check each font, then save it yourself.
# DRY_RUN = True only prints the plan.
from GlyphsApp import *

DRY_RUN = True

# new glyph name, unicode, template glyph (same accent), old base, new base, kerning-group reference candidates
PLAN = [
    ("Gacute", "01F4", "Aacute", "A", "G", ["Gbreve", "G"]),
    ("gacute", "01F5", "aacute", "a", "g", ["gbreve", "g"]),
]

def process(font):
    def first_existing(names):
        for n in names:
            if font.glyphs[n] is not None:
                return font.glyphs[n]
        return None

    problems = []
    todo = []
    for new, uni, tmpl, old_base, new_base, refs in PLAN:
        if font.glyphs[new] is not None:
            print("  %s: already exists, skipped" % new)
            continue
        t = font.glyphs[tmpl]
        if t is None:
            problems.append("template glyph %s not found" % tmpl)
            continue
        if font.glyphs[new_base] is None:
            problems.append("base glyph %s not found" % new_base)
            continue
        for g in font.glyphs:
            if g.unicode == uni:
                problems.append("U+%s is already used by %s" % (uni, g.name))
        ref = first_existing(refs)
        todo.append((new, uni, t, old_base, new_base, ref))
        comps = [c.componentName for c in t.layers[font.masters[0].id].components]
        print("  %s (U+%s): copy of %s with %s -> %s; components %s; kerning groups from %s" % (
            new, uni, tmpl, old_base, new_base, comps, ref.name if ref else "-"))

    if problems:
        print("  PROBLEMS: " + "; ".join(problems))
        return
    if DRY_RUN:
        return
    for new, uni, t, old_base, new_base, ref in todo:
        g = GSGlyph(new)
        font.glyphs.append(g)
        g.unicode = uni
        for m in font.masters:
            src = t.layers[m.id]
            dst = g.layers[m.id]
            while len(dst.shapes) > 0:
                del dst.shapes[0]
            for s in src.shapes:
                c = s.copy()
                if c.__class__.__name__ == "GSComponent" and c.componentName == old_base:
                    c.componentName = new_base
                dst.shapes.append(c)
            dst.alignComponents()
            dst.syncMetrics()
        if ref is not None:
            g.leftKerningGroup = ref.leftKerningGroup
            g.rightKerningGroup = ref.rightKerningGroup
        g.export = True
        print("  created %s" % new)

fonts = list(Glyphs.fonts)
print("open fonts: %d" % len(fonts))
for f in fonts:
    print("font: %s  (%s)" % (f.familyName, f.filepath if f.filepath else "unsaved"))
    process(f)

if DRY_RUN:
    print("\nDRY_RUN = True: nothing changed. Set DRY_RUN = False to create the glyphs.")
else:
    print("\nDone. NOT saved. Check Gacute / gacute in every master of every font (accent position, width), then save each font.")
