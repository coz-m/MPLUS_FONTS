#!/usr/bin/env python3
"""Adds the chws / halt / vchw / vhal features to every .ttf and .otf under the given folders or files
and loosens the 「closing bracket + 、/。」 pairs (see adjust_chws.py).

    python3 sources/scripts/add_chws.py fonts/MPLUS1 fonts/MPLUS2

For each font: 1) 'add-chws' (package chws-tool) writes a copy with the features into a temporary folder,
2) adjust_chws.py widens the gap between closing brackets and 、 / 。 (default 140 units at every weight),
3) the result replaces the original file.  Fonts that already went through this are left alone.
The .woff2 files in the sibling 'webfonts' folder are made again from the patched .ttf.
With --woff2-only nothing else is done: only the .woff2 are rebuilt from the .ttf that are already patched.
Options after '--' go to adjust_chws.py, e.g.:  add_chws.py fonts/MPLUSU -- --gap-regular 120 --gap-black 160
"""
import os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def fonts_in(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
        else:
            for root, _, files in os.walk(p):
                for f in sorted(files):
                    if f.lower().endswith((".ttf", ".otf")):
                        yield os.path.join(root, f)


def rebuild_woff2(path):
    """fonts/X/ttf/X-Black.ttf or fonts/X/variable/X[wght].ttf -> fonts/X/webfonts/<same name>.woff2"""
    if not path.lower().endswith(".ttf"):
        return False
    web = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(path))), "webfonts")
    if not os.path.isdir(web):
        return False
    out = os.path.join(web, os.path.splitext(os.path.basename(path))[0] + ".woff2")
    if not os.path.exists(out):
        return False
    from fontTools.ttLib import TTFont
    f = TTFont(path)
    f.flavor = "woff2"
    f.save(out)
    print("  woff2:", out)
    return True


def main():
    args = sys.argv[1:]
    woff2_only = "--woff2-only" in args
    args = [a for a in args if a != "--woff2-only"]
    extra = []
    if "--" in args:
        i = args.index("--")
        args, extra = args[:i], args[i + 1:]
    if not args:
        sys.exit(__doc__)
    exe = shutil.which("add-chws")
    if not exe:
        sys.exit("add-chws not found: run 'make venv' (needs 'chws-tool' in requirements.txt)")
    todo = list(fonts_in(args))
    if not todo:
        sys.exit("no .ttf or .otf found in: %s" % " ".join(args))
    if woff2_only:
        for path in todo:
            rebuild_woff2(path)
        return
    for path in todo:
        print("chws:", path)
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([exe, "-p", "-o", tmp, path], check=True)
            made = os.path.join(tmp, os.path.basename(path))
            if not os.path.exists(made):
                cand = [f for f in os.listdir(tmp) if f.lower().endswith((".ttf", ".otf"))]
                if len(cand) != 1:
                    sys.exit("add-chws did not write a font for %s" % path)
                made = os.path.join(tmp, cand[0])
            subprocess.run([sys.executable, os.path.join(HERE, "adjust_chws.py"), made, "-o", made] + extra, check=True,
                           stdout=subprocess.DEVNULL)
            shutil.copyfile(made, path)
        rebuild_woff2(path)
    print("chws done: %d font(s)" % len(todo))


if __name__ == "__main__":
    main()
