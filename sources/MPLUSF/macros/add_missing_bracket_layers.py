# MenuTitle: Add missing bracket layers (copy from nearest master)
# -*- coding: utf-8 -*-
# If a bracket rule has layers in some masters but not in all, glyphsLib fills the gap with the plain master
# layer, whose paths may be in another order ("Contour order differs"). This macro copies the existing bracket
# layer of the nearest master (same Morph value, closest weight) into every master that lacks it.
# DRY_RUN = True only prints. Nothing is saved.

DRY_RUN = True
GLYPHS = ["dollar"]
WEIGHT_ID, MORF_ID = "a01", "a02"

font = Glyphs.font

def axis_index(axis_id):
    for i, a in enumerate(font.axes):
        if a.axisId == axis_id:
            return i
    raise Exception("axis id not found: " + axis_id)

iw, im = axis_index(WEIGHT_ID), axis_index(MORF_ID)
masters = list(font.masters)

def rules_of(l):
    try:
        r = l.attributes.get("axisRules")
    except Exception:
        return None
    if not r:
        return None
    return dict((k, dict((kk, r[k][kk]) for kk in r[k].keys())) for k in r.keys())

for name in GLYPHS:
    g = font.glyphs[name]
    if g is None:
        print("no such glyph: " + name); continue
    print("== " + name)
    groups = []          # list of (rules, {masterId: layer})
    for l in g.layers:
        if l.layerId == l.associatedMasterId:
            continue
        r = rules_of(l)
        if not r:
            continue
        for rules, d in groups:
            if rules == r:
                d[l.associatedMasterId] = l
                break
        else:
            groups.append((r, {l.associatedMasterId: l}))
    for rules, have in groups:
        for m in masters:
            if m.id in have:
                continue
            same_morf = [x for x in masters if x.id in have and x.axes[im] == m.axes[im]]
            pool = same_morf or [x for x in masters if x.id in have]
            src_master = min(pool, key=lambda x: abs(x.axes[iw] - m.axes[iw]))
            src = have[src_master.id]
            print("  rule %s: %s has no layer -> copy from %s" % (rules, m.name, src_master.name))
            if not DRY_RUN:
                new = src.copy()
                new.associatedMasterId = m.id
                new.attributes["axisRules"] = rules
                new.width = g.layers[m.id].width
                g.layers.append(new)
print("DRY_RUN = True: nothing changed." if DRY_RUN else "done. Check the layer panel. Not saved.")
