"""
Sets OS/2 xAvgCharWidth of the built fonts to the width of one cell (= the advance width of `space`).

Why: the compiler averages the advance widths of ALL glyphs. In the Code LIG fonts most of the glyphs are
full-width Kanji (1000), so the average is high (919). Windows GDI (DirectWrite off) uses xAvgCharWidth as the
base character width and then spaces full-width characters too widely. One cell (500 / 600) fixes it.

Usage:  python3 sources/scripts/fix_xavgcharwidth.py fonts/MPLUS1CodeLIG [fonts/MPLUSCodeLIGLatin ...]
Handles .ttf / .otf (also variable) and .woff2 below the given folders. Prints old -> new for every file.
"""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont

def fix(path):
    flavor = None
    font = TTFont(path)
    flavor = font.flavor
    cell = font["hmtx"]["space"][0]
    old = font["OS/2"].xAvgCharWidth
    if old == cell:
        font.close()
        return old, cell, False
    font["OS/2"].xAvgCharWidth = cell
    font.flavor = flavor            # keep woff2
    font.save(path)
    font.close()
    return old, cell, True

if len(sys.argv) < 2:
    sys.exit(__doc__)
n = 0
for folder in sys.argv[1:]:
    for p in sorted(Path(folder).rglob("*")):
        if p.suffix.lower() in (".ttf", ".otf", ".woff2"):
            try:
                old, new, changed = fix(p)
            except Exception as e:
                print("  SKIP %s (%s)" % (p, e)); continue
            print("  %s: xAvgCharWidth %s -> %s%s" % (p, old, new, "" if changed else " (unchanged)"))
            n += 1
print("%d files checked" % n)
