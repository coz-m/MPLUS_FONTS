# MenuTitle: List ccmp substitutions for mark ligature glyphs
# -*- coding: utf-8 -*-
# Finds glyphs named like "iogonek_acutecomb" (parts joined by "_", at least one part ending in "comb") and prints
# the matching "sub ... by ...;" lines for a ccmp feature. Also prints the current ccmp code and says which of the
# lines are already in it. Changes nothing.
font = Glyphs.font

existing = ""
for f in font.features:
    if f.name == "ccmp":
        existing = f.code or ""
        print("ccmp feature found (automatic: %s)" % f.automatic)
        break
else:
    print("no ccmp feature in the font yet")

lines = []
for g in font.glyphs:
    if "_" not in g.name or g.name.startswith("_"):
        continue
    base, _, suffix = g.name.partition(".")
    parts = base.split("_")
    if not all(p in font.glyphs for p in parts):
        continue
    if not any(p.endswith("comb") for p in parts):
        continue
    lines.append((len(parts), "sub %s by %s;" % (" ".join(parts), g.name)))

lines.sort(key=lambda t: (-t[0], t[1]))      # longest sequences first
print("")
for n, line in lines:
    flag = "  (already in ccmp)" if line in existing else ""
    print(line + flag)
print("")
print("%d candidate lines. Longest sequences come first; keep that order inside the feature." % len(lines))
