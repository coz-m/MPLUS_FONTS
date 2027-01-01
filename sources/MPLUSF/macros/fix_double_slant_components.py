# MenuTitle: Fix double slant in components (M PLUS F Italic)
# -*- coding: utf-8 -*-
"""Removes the extra slant that Slanter added to the TRANSFORM of components.

Why: Slanter was applied to every glyph, including composite glyphs (Hcaron = H + caroncomb).
The base glyphs (H, caroncomb ...) were slanted by their outlines, and the components inside the composites got
a slant in their transform on top of that, so the letters are slanted twice.

What this does: for every component whose transform has a slant of about ANGLE degrees (and no rotation),
the slant is taken out of the linear part of the transform (a, c). The offset (tx, ty) is NOT changed: it already
is the correct position of the (already slanted) mark over the (already slanted) base.

Safe to run twice: after the fix no component has a slant of ANGLE degrees any more.
DRY_RUN = True only lists what would change.  The macro never saves: commit the file in git first,
run with DRY_RUN = True, then False, look at the result, then save (or revert with git).
Works on all layers of all glyphs (masters, bracket and brace layers).
"""
import math

ANGLE = 8.0        # slant that was applied, in degrees
TOL = 0.3          # a component counts as "double slanted" when its slant is within ANGLE +- TOL
DRY_RUN = True

font = Glyphs.font
t = math.tan(math.radians(ANGLE))


def slant_of(a, b, c, d):
    """slant angle in degrees of a transform without rotation; None if it has rotation / mirroring"""
    if abs(b) > 1e-4 or d <= 0 or a <= 0:
        return None
    return math.degrees(math.atan2(c, d))


changed_glyphs = {}
other_skew = {}
n_layers = n_comps = 0

for glyph in font.glyphs:
    for layer in glyph.layers:
        layer_changed = False
        for comp in layer.components:
            m = comp.transform
            a, b, c, d, tx, ty = [float(x) for x in (m[0], m[1], m[2], m[3], m[4], m[5])]
            s = slant_of(a, b, c, d)
            if s is None:
                continue
            if abs(s - ANGLE) <= TOL:
                new_c = c - t * d
                new_a = a - t * b          # b is ~0, kept for completeness
                if not DRY_RUN:
                    try:
                        comp.transform = (new_a, b, new_c, d, tx, ty)
                    except Exception as e:
                        print("  could not set the transform of %s in %s: %s" % (comp.componentName, glyph.name, e))
                        continue
                n_comps += 1
                layer_changed = True
                changed_glyphs.setdefault(glyph.name, set()).add(layer.name)
            elif abs(s) > 0.05:
                other_skew.setdefault(glyph.name, []).append("%s %.2f deg (%s)" % (comp.componentName, s, layer.name))
        if layer_changed:
            n_layers += 1

print("=" * 60)
print("%s: %d component(s) in %d layer(s) of %d glyph(s)" % (
    "WOULD FIX" if DRY_RUN else "FIXED", n_comps, n_layers, len(changed_glyphs)))
names = sorted(changed_glyphs)
print("glyphs (first 60): %s" % ", ".join(names[:60]) + (" ..." if len(names) > 60 else ""))
if other_skew:
    print("-" * 60)
    print("components with some OTHER slant (not touched):")
    for g in sorted(other_skew)[:40]:
        print("  %s: %s" % (g, "; ".join(other_skew[g][:3])))
if DRY_RUN:
    print("-" * 60)
    print("Nothing was changed. Set DRY_RUN = False and run again to fix.")
