# M PLUS F Latin – sources

This folder holds the sources of **M PLUS F Latin**, a variable Latin typeface with a Weight axis and a Morph axis
(F1 ⇄ F2), in Roman and Italic. For the font files and how to use them, see
[fonts/MPLUSF/README.md](../../fonts/MPLUSF/README.md).

| File | Content |
|---|---|
| `MPLUS-F.glyphs` | the Roman source (Glyphs 4) |
| `MPLUS-F-Italic.glyphs` | the Italic source (Glyphs 4) |

Build scripts are in [`sources/scripts/`](../scripts).

## Building

```
$ make build_MPLUSF
```

This builds the variable fonts (`fonts/MPLUSF/variable/`) and the static fonts (`ttf/`, `otf/`, `webfonts/`), Roman
and Italic. It does not need Glyphs. See [BUILDING.md](../../BUILDING.md) for the setup of the build environment
(virtual environment, fontmake; `brotli` is needed for WOFF2).

The four steps of `make build_MPLUSF`:

1. `sources/scripts/build_mplusf.py --rules-last --roman-ital --out fonts/MPLUSF/variable` – the Roman variable font.
2. `sources/scripts/build_mplusf.py --italic --rules-last --out fonts/MPLUSF/variable` – the Italic variable font.
3. `sources/scripts/build_mplusf_static.py` – the Roman static fonts (9 weights × F1/F2, TTF, OTF and WOFF2).
4. `sources/scripts/build_mplusf_static.py --italic` – the Italic static fonts.

Why a custom script instead of plain `fontmake`:

- **Morph axis direction.** In Glyphs, F2 = 100 and F1 = 200. The font should start at F1, so the script reverses the
  axis in the designspace (built font: F1 = 0, F2 = 60).
- **`.f1` glyph swap.** See below. The script adds one designspace rule for all glyphs named `X.f1`.
- **`--rules-last`.** The axis-dependent substitutions (`rvrn`) are renamed to `rclt`, so that they run after `ccmp`.
  Otherwise glyphs made by `ccmp` (for example `jacute`) would not be switched.
- **`--italic`.** Names and flags of the Italic: style names (`Italic`), the italic bits of `OS/2` and `head`, and
  `ital` = 1 in the STAT table.
- **`--roman-ital`.** Writes `ital` = 0 to the STAT table of the Roman. The Roman and the Italic need this pair of
  values to be recognized as one family.
- Names, STAT table, `gasp`/`prep` and the OFL URL are set after the build.

The static fonts are made from the built variable fonts with `fontTools.varLib.instancer`. Unused glyphs are pruned,
the names are set (families `M PLUS F1 Latin` and `M PLUS F2 Latin`), and the OTFs are converted to CFF outlines.
For the Italic, the names follow the usual four-style linking: `Regular` becomes `Italic` (`MPLUSF1Latin-Italic`),
`Bold` becomes `Bold Italic`, and the other weights are `Thin Italic`, `Light Italic`, … of the typographic family.

## The sources

### Masters

Six masters: Thin / Medium / Black × F1 / F2 (`Thin F1`, `Thin F2`, …). Master names must end with ` F1` / ` F2`
(some scripts rely on it). The Italic source has the same six masters with the same master IDs.

### Glyphs that are different in F1 and F2

Most glyphs morph smoothly between the F1 and F2 masters. Three techniques are used where the two designs are too
different to blend:

**1. Bracket layers (axis rules).** The glyph switches to another design inside a box of the Weight/Morph space
(for example `baht`, `peso`, `dollar`, `bitcoin`, `J`, `K`, `y`). A bracket layer is a switch, not an interpolation,
so:

- Only the **first** matching rule counts. Rules of one glyph must not overlap (make them mutually exclusive).
- Every master that is inside a rule needs its own bracket layer, with the same number, order and start points of
  paths as the master layer. Anchors must be copied to the bracket layers too (otherwise accents do not attach).
- If a glyph and one of its components both have alternate layers that differ, glyphsLib ignores some of them
  (warning "different alternate layers to components"). Decompose the components in such a glyph.
- Components also pass their rules on to the glyph. In the Italic, `baht` and `peso` used `B` and `P` as components.
  `B` and `P` have a bracket layer for the whole F2 half (Morph only), so the build added this rule to `baht` and
  `peso`, too. It took priority over their own weight-dependent rules, and in F2 the bars inside the counters of ฿
  and ₱ were not removed. After the components of `baht` and `peso` were decomposed, the Italic switches like the
  Roman. (The Roman has no such component.)

**2. Separate `.f1` glyphs** (`a`, `ampersand` and the accented letters built from `a`). These shapes are so different
that they also need independent kerning, so they are two glyphs:

- `X` has the F2 design, `X.f1` has the F1 design.
- Each glyph still has all six masters, so each one can change along Morph (for example in width), but they do not
  change the design.
- The build script finds all glyphs named `X.f1` (`X` must exist) and swaps `X` → `X.f1` in the F1 half of the Morph
  axis (Morph < 30 in the built font).
- `X.f1` has its own kerning groups (the name of the group of `X` plus `_f1`), so the kerning of `X` and `X.f1` is
  independent. Composite glyphs (`aacute`, …) need an `.f1` twin that uses `a.f1` as a component.
- To split another glyph, create `X.f1` and the `.f1` twins of the composites, put them in the new kerning groups,
  and copy the kerning pairs.

**3. Brace layers.** A few glyphs have sparse masters (for example at weight 200) to correct the stroke weight.

### The Italic source

`MPLUS-F-Italic.glyphs` was made from `MPLUS-F.glyphs` (slant about 8°), and then every glyph was checked and adjusted
by hand. The structure is the same as the Roman: the same masters, the same bracket layers (with the same axis
rules) and the same `.f1` glyphs, so that both fonts switch in the same way.

- Box Drawing (U+2500–257F), Block Elements (U+2580–259F) and the logo ligature are not slanted.
- When a glyph is changed in the Roman, check whether the Italic needs the same change.
  [`check_italic_vs_roman.py`](../scripts/check_italic_vs_roman.py) compares the two sources layer by layer. It lists
  (A) glyphs that are identical in all layers (expected: the upright glyphs above), (B) glyphs with some identical
  layers, (C) glyphs with an unusual slant (a layer that is not slanted like the others, for example because of a
  component that was slanted twice), and (D) layers that exist in only one file. A normal result has no B and D, and
  only the upright glyphs in A and C.
- Keep the axis rules of the bracket layers identical to the Roman, and watch out for components (see above).

### Other points

- Do not use *Remove Overlap* on glyphs that interpolate (it can break the compatibility of the masters).
- Vertical metrics: typo = hhea = 1160 / −288 / 0, `USE_TYPO_METRICS` on, `winAscent` 1160, `winDescent` 300
  (custom parameters of every master). Win descent must cover the deepest glyph of the Black masters.
- The dotted circle (`uni25CC`) is drawn in the source.
- Glyphs that are not exported (for example backups like `baht.001`) can cause harmless glyphsLib warnings.
- Glyphs macros that were used to edit the source are in [`macros/`](macros).

## Scripts

| Script | Purpose |
|---|---|
| `build_mplusf.py` | builds the variable font from `MPLUS-F.glyphs` (`--italic`: from `MPLUS-F-Italic.glyphs`) |
| `build_mplusf_static.py` | makes the static fonts from the variable font (`--italic`: the Italic) |
| `check_vf.py` | prints the metrics and the tables of a built font |
| `check_rvrn.py` | tests the glyph swaps of a variable font at given Weight and Morph values |
| `dump_featurevars.py` | lists the conditional substitutions (`FeatureVariations`) of a glyph |
| `check_italic_vs_roman.py` | compares `MPLUS-F-Italic.glyphs` with `MPLUS-F.glyphs` (see above) |
| `kern_audit.py`, `gparse.py` | checks the kerning of a `.glyphs` file |

## Checking the fonts

All fonts are checked with [Font Bakery](https://github.com/fonttools/fontbakery) (profile `googlefonts`). Check the
Roman and the Italic together, so that Font Bakery can find the pair:

```
$ fontbakery check-googlefonts "fonts/MPLUSF/variable/MPLUSFLatin[MORF,wght].ttf" "fonts/MPLUSF/variable/MPLUSFLatin-Italic[MORF,wght].ttf"
```

The variable fonts have no FAIL. The static fonts have one FAIL: `no-stat` (the static fonts have no STAT table, the
variable fonts have one). The remaining warnings are expected (ligature carets, overlapping paths in some glyphs, long
names of the bracket glyphs, and the items for Google Fonts submission).

To check the glyph switching, use `dump_featurevars.py` for `uni0E3F` and `uni20B1` (฿ and ₱) in both variable
fonts: the F2 rules should be the same in the Roman and the Italic.

## License

See [OFL.txt](../../OFL.txt).
