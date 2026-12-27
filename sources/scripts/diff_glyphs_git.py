import re,sys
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


# ---------------------------------------------------------------------------------------------
# Usage (in the repository folder):
#   python3 diff_glyphs_git.py sources/MPLUSF/MPLUS-F-Italic.glyphs            # last commit  <->  file on disk
#   python3 diff_glyphs_git.py sources/MPLUSF/MPLUS-F-Italic.glyphs HEAD~1 HEAD  # two commits
#   add --detail=GLYPHNAME (several times allowed) to see the old / new widths and component positions
# Lists the glyphs that really differ (by content) and what kind of difference it is.
import subprocess, sys, collections, tempfile, os


def load(path, rev):
    if rev is None:
        return parse(path)
    data = subprocess.run(["git", "show", "%s:%s" % (rev, path)], capture_output=True, check=True).stdout
    with tempfile.NamedTemporaryFile(suffix=".glyphs", delete=False) as f:
        f.write(data)
    try:
        return parse(f.name)
    finally:
        os.unlink(f.name)


def layer_sig(L):
    d = dict(L)
    d.pop("name", None)
    return d


def diff_kinds(a, b):
    kinds = []
    la = {L.get("layerId"): L for L in a.get("layers", [])}
    lb = {L.get("layerId"): L for L in b.get("layers", [])}
    if set(la) != set(lb):
        kinds.append("layers added/removed (%d -> %d)" % (len(la), len(lb)))
    for k in la.keys() & lb.keys():
        x, y = la[k], lb[k]
        if x == y:
            continue
        name = y.get("name") or y.get("layerId")[:6]
        br = "bracket " if (y.get("attr") or {}).get("axisRules") else ""
        for key in sorted(set(x) | set(y)):
            if x.get(key) != y.get(key):
                kinds.append("%slayer %s: %s" % (br, name, key))
    for key in sorted(set(a) | set(b)):
        if key != "layers" and a.get(key) != b.get(key):
            kinds.append("glyph: " + key)
    return kinds


def describe(sh):
    out = []
    for s in sh or []:
        if "ref" in s:
            out.append("comp %s pos=%s scale=%s" % (s["ref"], s.get("pos"), s.get("scale")))
        else:
            out.append("path(%d nodes) first=%s" % (len(s["nodes"]), s["nodes"][0][:2] if s["nodes"] else None))
    return out


def detail(a, b, name):
    la = {L.get("layerId"): L for L in a["layers"]}
    lb = {L.get("layerId"): L for L in b["layers"]}
    print("== %s" % name)
    for k in la.keys() & lb.keys():
        x, y = la[k], lb[k]
        if x == y:
            continue
        print("  layer %s %s" % (k[:6], y.get("name") or ""))
        for key in ("width", "metricLeft", "metricRight"):
            if x.get(key) != y.get(key):
                print("     %s: %s -> %s" % (key, x.get(key), y.get(key)))
        if describe(x.get("shapes")) != describe(y.get("shapes")):
            print("     shapes old:", describe(x.get("shapes")))
            print("     shapes new:", describe(y.get("shapes")))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--detail=")]
    details = [a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--detail=")]
    path = args[0]
    old_rev = args[1] if len(args) > 1 else "HEAD"
    new_rev = args[2] if len(args) > 2 else None
    old, new = load(path, old_rev), load(path, new_rev)
    ga = {g["glyphname"]: g for g in old["glyphs"]}
    gb = {g["glyphname"]: g for g in new["glyphs"]}
    print("old %s / new %s: %d / %d glyphs" % (old_rev, new_rev or "file on disk", len(ga), len(gb)))
    print("only in old:", sorted(set(ga) - set(gb)))
    print("only in new:", sorted(set(gb) - set(ga)))
    changed = {}
    for n in ga.keys() & gb.keys():
        if ga[n] != gb[n]:
            changed[n] = diff_kinds(ga[n], gb[n])
    print("glyphs that differ: %d" % len(changed))
    kinds = collections.Counter(k.split(": ")[-1] if ": " in k else k for ks in changed.values() for k in ks)
    print("kinds of difference:", dict(kinds.most_common(12)))
    for n in sorted(changed)[:80]:
        print("  %-22s %s" % (n, "; ".join(changed[n][:4]) + (" ..." if len(changed[n]) > 4 else "")))
    for n in details:
        detail(ga[n], gb[n], n)
    other = [k for k in set(old) | set(new) if k != "glyphs" and old.get(k) != new.get(k)]
    print("other top-level keys that differ:", other)


if __name__ == "__main__":
    main()
