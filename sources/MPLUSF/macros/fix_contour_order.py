# MenuTitle: Fix contour order across masters
# -*- coding: utf-8 -*-
# Font Bakery "Contour order differs in glyph ...": the paths of a glyph must be in the same order in every master.
# For every glyph, each layer is compared with the reference layer (the Variable Font Origin master; for bracket
# layers: the bracket layer of that master). The contours are matched by position and size; if a layer's contours
# are in a different order, they are put into the reference order.
# DRY_RUN = True only lists. Set DRY_RUN = False to reorder. Nothing is saved.
import re
from itertools import permutations

DRY_RUN = True
GLYPHS = []          # empty = all glyphs, or e.g. ["quotedblbase", "quotedblleft", "dollar"]

font = Glyphs.font

def find_origin():
    try:
        v = font.customParameters["Variable Font Origin"]
        if v:
            for m in font.masters:
                if m.id == v or m.name == v:
                    return m
    except Exception:
        pass
    for m in font.masters:
        if m.name == "Medium F1":
            return m
    return font.masters[0]

origin = find_origin()
print("reference master: " + origin.name)

def is_bracket(l):
    if re.search(r"\[[^\]]*\]", l.name or ""):
        return True
    try:
        return bool(l.attributes and l.attributes.get("axisRules"))
    except Exception:
        return False

def is_brace(l):
    if re.search(r"\{[^}]*\}", l.name or ""):
        return True
    try:
        return bool(l.attributes and l.attributes.get("coordinates"))
    except Exception:
        return False

def path_positions(layer):
    return [i for i, s in enumerate(layer.shapes) if "GSPath" in s.__class__.__name__]

def feature(p):
    b = p.bounds
    return (b.origin.x + b.size.width / 2.0, b.origin.y + b.size.height / 2.0, b.size.width, b.size.height)

def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + 0.5 * abs(a[2] - b[2]) + 0.5 * abs(a[3] - b[3])

def rule_key(l):
    m = re.findall(r"\[[^\]]*\]", l.name or "")
    return "".join(m).replace(" ", "") if m else None

def reference_for(g, layer):
    # master layer -> origin master layer; bracket layer -> origin master's bracket layer with the SAME rule
    # anything else (backup layers such as "Jul 27, 26 at 20:11", brace layers) -> skipped
    if layer.layerId == layer.associatedMasterId:
        return g.layers[origin.id]
    if is_bracket(layer) and not is_brace(layer):
        key = rule_key(layer)
        if not key:
            return None
        for l in g.layers:
            if l.associatedMasterId == origin.id and l.layerId != origin.id and rule_key(l) == key and not is_brace(l):
                return l
    return None

changed, mismatched = 0, 0
names = GLYPHS or [g.name for g in font.glyphs]
for name in names:
    g = font.glyphs[name]
    if g is None:
        print("no such glyph: " + name); continue
    for layer in g.layers:
        if layer.layerId == origin.id:
            continue
        ref = reference_for(g, layer)
        if ref is None:
            if is_bracket(layer) and not is_brace(layer):
                print("NO reference with the same rule: %s  %s" % (name, layer.name))
            continue
        if ref.layerId == layer.layerId:
            continue
        rpos, lpos = path_positions(ref), path_positions(layer)
        if len(rpos) != len(lpos):
            mismatched += 1
            print("PATH COUNT differs: %s  %s (%d) vs %s (%d)" % (name, layer.name, len(lpos), ref.name, len(rpos)))
            continue
        n = len(rpos)
        if n < 2 or n > 7:
            continue
        rf = [feature(ref.shapes[i]) for i in rpos]
        lf = [feature(layer.shapes[i]) for i in lpos]
        ident = sum(dist(rf[i], lf[i]) for i in range(n))
        best, best_cost = tuple(range(n)), ident
        for perm in permutations(range(n)):
            cost = sum(dist(rf[i], lf[perm[i]]) for i in range(n))
            if cost < best_cost - 1e-6:
                best, best_cost = perm, cost
        if best != tuple(range(n)) and best_cost < ident * 0.8:
            changed += 1
            print("reorder: %-28s %-34s new order %s" % (name, layer.name or "(master)", list(best)))
            if not DRY_RUN:
                shapes = list(layer.shapes)
                copies = [s.copy() for s in shapes]
                for k, pos in enumerate(lpos):
                    copies[pos] = shapes[lpos[best[k]]].copy()
                while len(layer.shapes) > 0:
                    del layer.shapes[0]
                for s in copies:
                    layer.shapes.append(s)

print("layers to reorder: %d, layers with different path counts: %d" % (changed, mismatched))
print("DRY_RUN = True: nothing changed." if DRY_RUN else "done. Not saved.")
