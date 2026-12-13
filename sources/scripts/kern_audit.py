"""
kern_audit.py  -  Kerning audit for a Glyphs 3/4 file (.glyphs). Read-only: nothing is changed.

Usage:  python3 kern_audit.py MPLUS-F.glyphs > kern_report.txt
(Needs gparse.py in the same folder. Only the Python standard library is used.)
Assumes 6 masters: Thin/Medium/Black x F1/F2 (names ending in " F1" / " F2").
"""
import sys, collections
from gparse import parse

path = sys.argv[1]
d = parse(open(path, encoding="utf-8").read())
masters = d["fontMaster"]
names = {m["id"]: m["name"] for m in masters}
ids = [m["id"] for m in masters]
kern = {i: {} for i in ids}
for mid in ids:
    for L, rs in d["kerningLTR"].get(mid, {}).items():
        for R, v in rs.items():
            kern[mid][(L, R)] = int(round(float(v)))
glyphs = {g["glyphname"]: g for g in d["glyphs"]}
allp = set().union(*[set(k) for k in kern.values()])

def sec(t): print("\n=== %s ===" % t)

sec("1. 概要")
print("マスター:", ", ".join(names[i] for i in ids))
print("ペア数(マスターごと):", {names[i]: len(kern[i]) for i in ids}, " 全体:", len(allp))
for i in ids:
    miss = [p for p in allp if p not in kern[i]]
    if miss:
        print("  %s に無いペア: %d 件" % (names[i], len(miss)))
        for p in miss[:20]: print("    ", p)

# --- groups
Lg, Rg = collections.defaultdict(list), collections.defaultdict(list)
for n, g in glyphs.items():
    if g.get("kernRight"): Lg["@MMK_L_" + g["kernRight"]].append(n)
    if g.get("kernLeft"): Rg["@MMK_R_" + g["kernLeft"]].append(n)
Ls = {p[0] for p in allp}; Rs = {p[1] for p in allp}
def has_left(n):
    g = glyphs[n]; return n in Ls or ("@MMK_L_" + (g.get("kernRight") or "\0")) in Ls
def has_right(n):
    g = glyphs[n]; return n in Rs or ("@MMK_R_" + (g.get("kernLeft") or "\0")) in Rs

sec("2. カーニングが全く無いグリフ(左側も右側も)")
none_both = [n for n in glyphs if not has_left(n) and not has_right(n)]
print(len(none_both), "個"); print(" ".join(none_both))
sec("3. 片側だけカーニングが無いグリフ")
only_l = [n for n in glyphs if has_left(n) and not has_right(n)]
only_r = [n for n in glyphs if has_right(n) and not has_left(n)]
print("左側(=右隣との間)だけ有り:", " ".join(only_l) or "なし")
print("右側(=左隣との間)だけ有り:", " ".join(only_r) or "なし")

sec("4. グループ未設定なのに、元の文字にはグループがあるグリフ(設定漏れの可能性)")
def master_layer(g, mid):
    for l in g.get("layers", []):
        if l.get("layerId") == mid and "associatedMasterId" not in l: return l
found = False
for n, g in glyphs.items():
    l = master_layer(g, ids[1])
    if not l: continue
    comps = [s_["ref"] for s_ in l.get("shapes", []) if "ref" in s_]
    if not comps: continue
    base = comps[0]
    if base == n or base not in glyphs or base.endswith("comb") or "_" in base: continue
    for side in ("kernLeft", "kernRight"):
        if not g.get(side) and glyphs[base].get(side):
            print("  %-24s %-9s 未設定   元:%-12s のグループ: %s" % (n, side, base, glyphs[base].get(side))); found = True
if not found: print("なし")

sec("5. 値が10の倍数でないペア(入力の揺れの可能性)")
odd = collections.defaultdict(list)
for i in ids:
    for p, v in kern[i].items():
        if v % 10: odd[p].append("%s:%d" % (names[i], v))
for p, l in odd.items(): print("  ", p, " ".join(l))
if not odd: print("なし")

sec("6. F1 と F2 で、同じウェイトの符号が逆のペア")
def get(p, mid): return kern[mid].get(p, 0)
f1 = [i for i in ids if names[i].endswith(" F1")]; f2 = [i for i in ids if names[i].endswith(" F2")]
cnt = 0
for p in sorted(allp):
    bad = []
    for a, b in zip(f1, f2):
        va, vb = get(p, a), get(p, b)
        if va * vb < 0 and abs(va - vb) >= 20: bad.append((names[a].split()[0], va, vb))
    if bad: print("  ", p, bad); cnt += 1
print("(符号が逆で差が20以上: %d 件)" % cnt)

sec("7. ウェイト方向に値が行き来するペア(Thin→Medium→Blackで単調でない)")
for p in sorted(allp):
    for grp in (f1, f2):
        v = [get(p, i) for i in grp]
        if len(v) == 3 and (v[1] - v[0]) * (v[2] - v[1]) < 0:
            print("  ", p, [names[i] for i in grp][0][-2:], v)

sec("8. マスター間で値の差が100以上のペア")
rows = []
for p in allp:
    v = [get(p, i) for i in ids]
    if max(v) - min(v) >= 100: rows.append((max(v) - min(v), p, v))
for r, p, v in sorted(rows, reverse=True)[:30]: print("  ", r, p, v)
print("(全 %d 件。上位30件を表示)" % len(rows))

sec("9. 括弧の左右対称(Medium F1): (X, 閉じ括弧) と (開き括弧, X)")
mid = f1[1]
def sym(lg, rg, label):
    print(label)
    xs = sorted(k[7:] for k in Lg if ("@MMK_R_" + k[7:]) in Rg)
    for x in xs:
        a = kern[mid].get(("@MMK_L_" + x, "@MMK_R_" + rg)); b = kern[mid].get(("@MMK_L_" + lg, "@MMK_R_" + x))
        if a is None and b is None: continue
        flag = "" if (a is not None and b is not None and abs(a - b) <= 10) else "   <-- 差/片方のみ"
        print("   %-12s %5s %5s%s" % (x, a, b, flag))
sym("parenleft", "parenright", " ()")
sym("bracketleft", "bracketright", " []")
