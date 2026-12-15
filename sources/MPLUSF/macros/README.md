# Glyphs macros for M PLUS F Latin

Macros for editing `../MPLUS-F.glyphs` in Glyphs. They are not used by the build. To use one, copy it into the Glyphs
macro folder (Script > Open Scripts Folder), or paste its text into the Macro Panel (Window > Macro Panel).

Nothing is saved by any of these macros: check the result, then save yourself. Commit before you run one. Most macros
have `DRY_RUN = True` at the top: they only print what they would do. Set it to `False` to apply the change.

## Splitting glyphs into F2 / `.f1`

| Macro | Purpose |
|---|---|
| `make_f1_glyphs.py` | splits glyphs (`a`, `ampersand`, and the letters built from them) into `X` (F2 design) and `X.f1` (F1 design), with independent kerning groups and a copy of the kerning |

## Bracket layers and axis rules

| Macro | Purpose |
|---|---|
| `make_bracket_rules_exclusive.py` | makes overlapping bracket rules of a glyph mutually exclusive (only the first matching rule counts in a variable font) |
| `add_missing_bracket_layers.py` | copies a bracket rule's layer to the masters that do not have it |
| `fix_bracket_layer_anchors.py` | lists / copies anchors that are missing in bracket layers (marks do not attach otherwise) |
| `decompose_components_in_glyphs.py` | decomposes components in chosen glyphs (avoids "different alternate layers to components") |
| `remove_brace_bracket_layers.py` | removes layers that are both brace and bracket layers |
| `remove_brace_layers_for_glyphs.py` | removes all brace layers of listed glyphs |

## Compatibility of the masters

| Macro | Purpose |
|---|---|
| `fix_contour_order.py` | finds / fixes glyphs whose paths are in another order in some masters (Font Bakery "Contour order differs") |
| `swap_paths_in_layers.py` | swaps two paths in selected layers of one glyph |
| `sort_components_by_x.py` | puts the components of listed glyphs in the same order (by x) in every master |

## Other

| Macro | Purpose |
|---|---|
| `create_dotted_circle.py` | draws the dotted circle `uni25CC` in all masters, with the anchors the marks need |
| `copy_F1_to_F2.py` | copies the F1 layers to the F2 masters (box drawing characters etc.) |
| `remove_kerning_for_glyphs.py` | deletes the kerning pairs of the listed characters in all masters |
| `list_ccmp_lines.py` | lists the `ccmp` lines for mark ligature glyphs such as `iogonek_acutecomb` |
