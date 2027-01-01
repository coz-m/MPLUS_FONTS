#!/usr/bin/env python3
"""輪郭が空のグリフ（文字として割り当てられているのに、何も描かれないもの）を探す。

使い方:
  $ python sources/scripts/check_empty_glyphs.py fonts/MPLUS1Code
  $ python sources/scripts/check_empty_glyphs.py path/to/font.ttf path/to/folder

フォルダを渡すと、中の .ttf と .otf を全部調べる（サブフォルダも）。
空白・制御文字・異体字セレクタなど、本来空のものは除く。
オプション --all: cmap に無いグリフも表示する。
"""
import os
import sys
import unicodedata

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

# 本来、空で正しい文字
def legit_empty(cp):
    if 0xFE00 <= cp <= 0xFE0F or 0xE0100 <= cp <= 0xE01EF:
        return True
    return unicodedata.category(chr(cp)) in ("Zs", "Zl", "Zp", "Cc", "Cf")

def collect(args):
    files = []
    for a in args:
        if os.path.isdir(a):
            for root, _dirs, names in os.walk(a):
                for n in sorted(names):
                    if n.lower().endswith((".ttf", ".otf")):
                        files.append(os.path.join(root, n))
        else:
            files.append(a)
    return files

def check(path, show_all):
    font = TTFont(path)
    gs = font.getGlyphSet()
    hmtx = font["hmtx"]
    cmap = font.getBestCmap()
    name_to_cps = {}
    for cp, gn in cmap.items():
        name_to_cps.setdefault(gn, []).append(cp)
    problems = []
    for gn in font.getGlyphOrder():
        if gn == ".notdef":
            continue
        bp = BoundsPen(gs)
        gs[gn].draw(bp)
        if bp.bounds is not None:
            continue
        cps = name_to_cps.get(gn, [])
        if cps and all(legit_empty(c) for c in cps):
            continue
        if not cps and not show_all:
            continue
        adv = hmtx[gn][0]
        label = " ".join("U+%04X" % c for c in sorted(cps)) or "(cmapなし)"
        problems.append((gn, label, adv))
    return problems

def main():
    args = [a for a in sys.argv[1:] if a != "--all"]
    show_all = "--all" in sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    files = collect(args)
    total = 0
    for f in files:
        ps = check(f, show_all)
        if ps:
            print("\n%s  空のグリフ %d 個" % (f, len(ps)))
            for gn, label, adv in ps:
                print("   %-28s %-18s 字幅 %d" % (gn, label, adv))
            total += len(ps)
    print("\n調べたフォント %d 個、空のグリフ（延べ）%d 個" % (len(files), total))
    return 1 if total else 0

if __name__ == "__main__":
    sys.exit(main())
