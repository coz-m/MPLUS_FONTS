# MenuTitle: Make bracket rules exclusive
# -*- coding: utf-8 -*-
# In a variable font only the FIRST matching bracket rule is applied. If a glyph has
#   A: a weight-only rule      e.g. [699<wg]
#   B: a Morph-only rule       e.g. [100<MORF<150]
#   C: a rule with both        e.g. [699<wg, 100<MORF<150]
# then in the overlap (heavy + F2) A or B wins and C is never used.
# Only glyphs where C really belongs to A and B (same weight range as A, same Morph range as B) are touched.
# This macro narrows A and B so that the three rules do not overlap:
#   A  ->  A and Morph in (MORF_SPLIT .. Morph max)
#   B  ->  B and weight in (weight min .. A's min weight)
# DRY_RUN = True only prints what would change. Nothing is saved.

DRY_RUN = True
GLYPHS = []                 # empty = all glyphs, or e.g. ["baht", "uni20B1"]
WEIGHT_ID, MORF_ID = "a01", "a02"

font = Glyphs.font

def axis_range(axis_id):
    idx = None
    for i, a in enumerate(font.axes):
        if a.axisId == axis_id:
            idx = i
    if idx is None:
        raise Exception("axis id not found: " + axis_id)
    vals = [m.axes[idx] for m in font.masters]
    return min(vals), max(vals)

w_lo, w_hi = axis_range(WEIGHT_ID)
m_lo, m_hi = axis_range(MORF_ID)
print("weight range %s..%s   Morph range %s..%s" % (w_lo, w_hi, m_lo, m_hi))

def rules_of(layer):
    try:
        r = layer.attributes.get("axisRules")
    except Exception:
        return None
    if not r:
        return None
    out = {}
    for k in r.keys():
        d = {}
        for kk in r[k].keys():
            d[kk] = r[k][kk]
        out[k] = d
    return out

def kind(r):
    ks = set(r.keys())
    if ks == {WEIGHT_ID}: return "W"
    if ks == {MORF_ID}: return "M"
    if ks == {WEIGHT_ID, MORF_ID}: return "WM"
    return "other"

def fmt(r):
    return str(dict((k, dict(v)) for k, v in r.items()))

names = GLYPHS or [g.name for g in font.glyphs]
n_layers = 0
for name in names:
    g = font.glyphs[name]
    if g is None:
        continue
    info = {}
    for l in g.layers:
        r = rules_of(l)
        if r:
            info.setdefault(kind(r), []).append((l, r))
    if not ("WM" in info and ("W" in info or "M" in info)):
        continue
    wms = info["WM"]
    print("")
    print("== " + name)
    for l, r in info.get("W", []):
        match = [x for _, x in wms if x[WEIGHT_ID] == r[WEIGHT_ID]]
        if not match:
            continue
        new = {WEIGHT_ID: dict(r[WEIGHT_ID]), MORF_ID: {"min": match[0][MORF_ID].get("max"), "max": m_hi}}
        print("  %-30s %s\n      -> %s" % (l.name, fmt(r), fmt(new)))
        n_layers += 1
        if not DRY_RUN:
            l.attributes["axisRules"] = new
    for l, r in info.get("M", []):
        match = [x for _, x in wms if x[MORF_ID] == r[MORF_ID]]
        if not match:
            continue
        new = {MORF_ID: dict(r[MORF_ID]), WEIGHT_ID: {"min": w_lo, "max": match[0][WEIGHT_ID].get("min")}}
        print("  %-30s %s\n      -> %s" % (l.name, fmt(r), fmt(new)))
        n_layers += 1
        if not DRY_RUN:
            l.attributes["axisRules"] = new

print("")
print("layers to change: %d" % n_layers)
print("DRY_RUN = True: nothing changed." if DRY_RUN else "done. Check the layer names in the panel. Not saved.")
