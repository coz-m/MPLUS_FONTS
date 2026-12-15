# MenuTitle: Remove kerning for listed characters
# -*- coding: utf-8 -*-
# Deletes kerning pairs that involve the glyphs of CHARS (as first or second glyph), in all masters.
#  - Pairs named by glyph name: deleted.
#  - Pairs named by a kerning group:
#      * group whose members are all target glyphs: deleted
#      * group with other glyphs too ("mixed"): NOT touched, reported
#      * EMPTY group (nobody uses it any more): deleted if its name is a target glyph name, a target
#        character itself ("<", "+" ...), a name before a dot ("plus.case"), or listed in EXTRA_GROUP_NAMES.
#        Other empty groups are listed with their pair counts. DELETE_ALL_EMPTY_GROUPS = True deletes all of them
#        (safe for the output: nothing references an empty group, but it may be data you still want).
# DRY_RUN = True only prints. Set DRY_RUN = False to delete. After deleting, the macro checks again and reports what is left.
# Nothing is saved.

CHARS = "+=¬±÷−≠×≈<>≤≥"
EXTRA_GLYPHS = []          # more glyph names, e.g. ["plus.case"]
EXTRA_GROUP_NAMES = []     # more empty kerning group names to delete (name without @MMK_L_ / @MMK_R_)
DELETE_ALL_EMPTY_GROUPS = False
CLEAR_GROUPS = False       # also remove the target glyphs from their kerning groups
DRY_RUN = True

font = Glyphs.font

# ---- target glyphs
by_uni = {}
for g in font.glyphs:
    for u in (g.unicodes or []):
        by_uni[int(u, 16)] = g.name
targets = []
for ch in CHARS:
    n = by_uni.get(ord(ch))
    if n is None:
        print("not in font: " + ch)
    elif n not in targets:
        targets.append(n)
for n in EXTRA_GLYPHS:
    if n in font.glyphs and n not in targets:
        targets.append(n)
tset = set(targets)
print("target glyphs (%d): %s" % (len(targets), " ".join(targets)))

# ---- group membership
first_members, second_members = {}, {}
for g in font.glyphs:
    if g.rightKerningGroup:
        first_members.setdefault("@MMK_L_" + g.rightKerningGroup, set()).add(g.name)
    if g.leftKerningGroup:
        second_members.setdefault("@MMK_R_" + g.leftKerningGroup, set()).add(g.name)

id_to_name = {}
for g in font.glyphs:
    try:
        id_to_name[g.id] = g.name
    except Exception:
        pass
unresolved = set()

def resolve(key):
    """kerning key -> glyph name, or the group key as it is. Glyph keys may be names or internal glyph ids."""
    if key.startswith("@"):
        return key
    if key in id_to_name:
        return id_to_name[key]
    g = font.glyphs[key]
    if g is not None:
        return g.name
    unresolved.add(key)
    return key

def name_matches(base):
    return (base in tset or base in EXTRA_GROUP_NAMES or (len(base) == 1 and base in CHARS)
            or base.split(".")[0] in tset)

def decide(key):
    """returns (verdict, label); verdict: delete | keep | mixed | empty"""
    key = resolve(key)
    if key.startswith("@MMK_L_"):
        mem = first_members.get(key, set())
    elif key.startswith("@MMK_R_"):
        mem = second_members.get(key, set())
    else:
        return ("delete" if key in tset else "keep"), key
    if not mem:
        if DELETE_ALL_EMPTY_GROUPS or name_matches(key[7:]):
            return "delete", key
        return "empty", key
    if mem <= tset:
        return "delete", key
    if mem & tset:
        return "mixed", key
    return "keep", key

def scan(master):
    """-> (pairs to delete, mixed groups, kept-empty group pair counts, deleted empty groups)"""
    pairs, mixed, empty_count, deleted_empty = [], set(), {}, set()
    kern = font.kerning.get(master.id, {}) if hasattr(font.kerning, "get") else font.kerning[master.id]
    for left, rights in list(kern.items()):
        for right, value in list(rights.items()):
            dl, ll = decide(left)
            dr, lr = decide(right)
            if "delete" in (dl, dr):
                pairs.append((left, right, ll, lr, value))
                for v, l in ((dl, ll), (dr, lr)):
                    if v == "delete" and l.startswith("@") and not (first_members.get(l) or second_members.get(l)):
                        deleted_empty.add(l)
            else:
                for v, l in ((dl, ll), (dr, lr)):
                    if v == "mixed":
                        mixed.add(l)
                    elif v == "empty":
                        empty_count[l] = empty_count.get(l, 0) + 1
    return pairs, mixed, empty_count, deleted_empty

all_mixed, all_empty, all_deleted_empty = set(), {}, set()
failed = []
total = 0
first_labels = None
for m in font.masters:
    pairs, mixed, empty_count, deleted_empty = scan(m)
    all_mixed |= mixed
    all_deleted_empty |= deleted_empty
    for k, c in empty_count.items():
        all_empty[k] = max(all_empty.get(k, 0), c)
    labels = sorted(set((ll, lr) for left, right, ll, lr, value in pairs))
    print("%s: %d pairs to delete" % (m.name, len(pairs)))
    if first_labels is None:
        first_labels = set(labels)
        for ll, lr in labels:
            print("    %s  %s" % (ll, lr))
        by_item = {}
        for ll, lr in labels:
            for lab in (ll, lr):
                if lab in tset or lab.startswith("@MMK_") and lab in [x for x in all_deleted_empty]:
                    by_item[lab] = by_item.get(lab, 0) + 1
        print("  pairs per target glyph / empty group (this master):")
        for lab in sorted(by_item):
            print("    %-18s %d" % (lab, by_item[lab]))
    else:
        cur = set(labels)
        extra, missing = sorted(cur - first_labels), sorted(first_labels - cur)
        if not extra and not missing:
            print("    same pairs as %s" % font.masters[0].name)
        for ll, lr in extra:
            print("    + only here: %s  %s" % (ll, lr))
        for ll, lr in missing:
            print("    - missing here: %s  %s" % (ll, lr))
    total += len(pairs)
    if not DRY_RUN:
        for left, right, ll, lr, value in pairs:
            try:
                font.removeKerningForPair(m.id, ll, lr)   # glyph names / group keys, not internal ids
            except Exception as e:
                failed.append("%s: %s  %s  (%s)" % (m.name, ll, lr, e))

if unresolved:
    print("kerning keys that are neither a glyph nor a group (sample): " + " ".join(sorted(unresolved)[:5]))
if all_deleted_empty:
    print("empty groups that %s: %s" % ("will be deleted" if DRY_RUN else "were deleted", " ".join(sorted(all_deleted_empty))))
if all_mixed:
    print("groups shared with other glyphs (NOT removed):")
    for k in sorted(all_mixed):
        mem = first_members.get(k) or second_members.get(k)
        print("    %s : %s" % (k, " ".join(sorted(mem))))
if all_empty:
    print("OTHER empty groups (left alone). Pairs per master: ")
    for k in sorted(all_empty):
        print("    %-24s %d" % (k, all_empty[k]))
    print("  -> if one of these belongs to a target character, add its name to EXTRA_GROUP_NAMES.")

if CLEAR_GROUPS:
    print("removing target glyphs from kerning groups")
    if not DRY_RUN:
        for n in targets:
            font.glyphs[n].leftKerningGroup = None
            font.glyphs[n].rightKerningGroup = None

print("total pairs %s: %d" % ("to delete" if DRY_RUN else "deleted", total))

if failed:
    print("FAILED to delete %d pairs:" % len(failed))
    for f in failed[:20]:
        print("    " + f)
if not DRY_RUN:
    left_over = 0
    for m in font.masters:
        left_over += len(scan(m)[0])
    print("CHECK after deleting: %d pairs involving target glyphs / matching groups remain (should be 0)" % left_over)
print("DRY_RUN = True: nothing changed." if DRY_RUN else "done. Not saved.")
