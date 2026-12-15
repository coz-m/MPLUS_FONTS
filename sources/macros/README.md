# Glyphs macros for all families

| Macro | Purpose |
|---|---|
| `add_gacute.py` | adds `Gacute` and `gacute` (U+01F4 / U+01F5) to all open fonts, built like the font's own `Aacute` / `aacute` |

Macros for a single family are in `sources/<family>/macros/`, for example [`sources/MPLUSF/macros/`](../MPLUSF/macros).
Nothing is saved by a macro; check the result, then save yourself. `DRY_RUN = True` only prints the plan.
