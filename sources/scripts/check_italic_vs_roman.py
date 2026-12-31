#!/usr/bin/env python3
"""Find glyphs / layers of the Italic that look as if they were not italicised.

Compares sources/MPLUSF/MPLUS-F-Italic.glyphs with sources/MPLUSF/MPLUS-F.glyphs (the upright), layer by layer:
the master layers and the bracket layers (matched by master + axis rules).

  A. glyphs whose outline layers are ALL identical to the upright  (expected: blocks, box drawing, geometric
     shapes, spaces; everything else is probably forgotten)
  B. glyphs where SOME layers are identical to the upright and others changed  (a master or a bracket layer
     was forgotten)
  C. changed layers that do not look slanted (the fitted shift of x per unit of height is far from the
     slant of the italic): redrawn on purpose, or only moved?
  D. bracket layers that exist only in one of the two files

Usage (from the repository root, inside the venv):
    python3 sources/scripts/check_italic_vs_roman.py
    python3 sources/scripts/check_italic_vs_roman.py ITALIC.glyphs ROMAN.glyphs
Nothing is changed.
"""
import math, sys

ANGLE = 8.0                      # slant of the italic in degrees
EXPECT_UPRIGHT = [(0x2500, 0x259F), (0x25A0, 0x25FF), (0x2190, 0x21FF), (0x2000, 0x200F), (0x00A0, 0x00A0)]
SLOPE_LOW, SLOPE_HIGH = 0.07, 0.21   # tan(8 deg) = 0.14


def parse(path):
    s=open(path,encoding="utf-8").read()
    i=0; n=len(s)
    def ws():
        nonlocal i
        while i<n:
            c=s[i]
            if c in " \t\r\n": i+=1
            elif s.startswith("/*",i): i=s.index("*/",i)+2
            elif s.startswith("//",i): i=s.index("\n",i)
            else: break
    def val():
        nonlocal i
        ws(); c=s[i]
        if c=="{":
            i+=1; d={}
            while True:
                ws()
                if s[i]=="}": i+=1; return d
                k=val(); ws(); assert s[i]=="=",(i,s[i-20:i+20]); i+=1
                v=val(); ws(); assert s[i]==";"; i+=1
                d[k]=v
        if c=="(":
            i+=1; l=[]
            while True:
                ws()
                if s[i]==")": i+=1; return l
                l.append(val()); ws()
                if s[i]==",": i+=1
        if c=='"':
            i+=1; j=i; out=[]
            while s[i]!='"':
                if s[i]=="\\": out.append(s[i+1]); i+=2
                else: out.append(s[i]); i+=1
            i+=1; return "".join(out)
        j=i
        while i<n and s[i] not in " \t\r\n;,=)}(\"{": i+=1
        return s[j:i]
    return val()


def is_named_bracket(layer):
    n = layer.get("name") or ""
    return ("[" in n and "]" in n) and not (layer.get("attr") or {}).get("axisRules")


def rules_key(layer):
    attr = layer.get("attr") or {}
    rules = attr.get("axisRules")
    if is_named_bracket(layer):                       # old style: the range is in the layer name, e.g. "[100<MORF<150]"
        return (layer.get("associatedMasterId") or layer["layerId"], "name:" + layer["name"])
    return (layer.get("associatedMasterId") or layer["layerId"], repr(rules) if rules else "")


def layers_of(glyph):
    out = {}
    for l in glyph.get("layers", []):
        if "associatedMasterId" in l and not (l.get("attr") or {}).get("axisRules") and not is_named_bracket(l):
            continue                      # backup / other layers
        out[rules_key(l)] = l
    return out


def outline(layer):
    paths, comps = [], []
    for s in layer.get("shapes", []):
        if "nodes" in s:
            paths.append([(float(n[0]), float(n[1]), n[2]) for n in s["nodes"]])
        elif "ref" in s:
            comps.append((s["ref"], tuple(s.get("pos", ("0", "0"))), tuple(s.get("scale", ("1", "1"))),
                          tuple(s.get("angle", ("0",)))))
    return paths, comps


def compare(la, lb):
    """la = upright layer, lb = italic layer; returns (kind, fitted slant)"""
    pa, ca = outline(la)
    pb, cb = outline(lb)
    if not pa and not pb and not ca and not cb:
        return "empty", None
    if (ca or cb) and not pa and not pb:
        return "composite", None
    if pa == pb and ca == cb:
        return "same", 0.0
    if len(pa) != len(pb) or any(len(x) != len(y) for x, y in zip(pa, pb)):
        return "shape", None                     # different node structure: redrawn
    ys, dxs = [], []
    for x, y in zip(pa, pb):
        for (x1, y1, _), (x2, y2, _) in zip(x, y):
            ys.append(y1)
            dxs.append(x2 - x1)
    if len(ys) < 3:
        return "changed", None
    my, md = sum(ys) / len(ys), sum(dxs) / len(dxs)
    var = sum((v - my) ** 2 for v in ys)
    if var < 1:
        return "changed", None
    slope = sum((v - my) * (d - md) for v, d in zip(ys, dxs)) / var      # shift of x per unit of height
    return "changed", slope


def codepoints(g):
    u = g.get("unicode")
    if u is None:
        return []
    if not isinstance(u, list):
        u = [u]
    out = []
    for x in u:
        try:
            out.append(int(x, 16))
        except ValueError:
            pass
    return out


def expected_upright(g):
    return any(lo <= c <= hi for c in codepoints(g) for lo, hi in EXPECT_UPRIGHT)


def main():
    it_path = sys.argv[1] if len(sys.argv) > 1 else "sources/MPLUSF/MPLUS-F-Italic.glyphs"
    rm_path = sys.argv[2] if len(sys.argv) > 2 else "sources/MPLUSF/MPLUS-F.glyphs"
    it, rm = parse(it_path), parse(rm_path)
    rg = {g["glyphname"]: g for g in rm["glyphs"]}
    a_list, b_list, c_list, d_list = [], [], [], []
    for g in it["glyphs"]:
        name = g["glyphname"]
        if name not in rg:
            continue
        li, lr = layers_of(g), layers_of(rg[name])
        res = {}
        for k in sorted(set(li) | set(lr)):
            if k in li and k in lr:
                res[k] = compare(lr[k], li[k])         # (upright, italic)
            else:
                d_list.append((name, k, "only in Italic" if k in li else "only in upright"))
        kinds = [r[0] for r in res.values()]
        outline_kinds = [x for x in kinds if x in ("same", "changed", "shape")]
        if not outline_kinds:
            continue
        if all(x == "same" for x in outline_kinds):
            if not expected_upright(g):
                a_list.append(name)
        elif "same" in outline_kinds:
            same = [k for k, r in res.items() if r[0] == "same"]
            b_list.append((name, same, [k for k, r in res.items() if r[0] != "same"]))
        for k, r in res.items():
            if r[0] == "changed" and r[1] is not None and not (SLOPE_LOW <= r[1] <= SLOPE_HIGH):
                c_list.append((name, k, r[1]))

    def kname(k):
        return k[0] + (" " + k[1] if k[1] else "")

    print("Italic: %s   upright: %s" % (it_path, rm_path))
    print("\nA. all layers identical to the upright (not expected to stay upright): %d" % len(a_list))
    for n in a_list:
        print("   ", n)
    print("\nB. some layers identical to the upright, others changed: %d" % len(b_list))
    for n, same, ch in b_list:
        print("   %s   unchanged: %s" % (n, "; ".join(kname(k) for k in same)))
    print("\nC. changed layers whose slant looks unusual (shift of x per unit of height, fitted; tan %.0f deg = %.3f): %d"
          % (ANGLE, math.tan(math.radians(ANGLE)), len(c_list)))
    for n, k, s in c_list[:200]:
        print("    %-24s %-30s %.3f" % (n, kname(k), s))
    if len(c_list) > 200:
        print("    ... (%d more)" % (len(c_list) - 200))
    print("\nD. layers that exist in only one of the two files: %d" % len(d_list))
    for n, k, w in d_list[:100]:
        print("    %-24s %-30s %s" % (n, kname(k), w))


if __name__ == "__main__":
    main()
