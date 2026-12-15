# M PLUS F Latin

M PLUS F Latin is a Latin typeface with two variable axes:

- **Weight** (`wght`, 100–900): Thin to Black.
- **Morph** (`MORF`, 0–60): continuously changes the design from **F1** (Morph = 0) to **F2** (Morph = 60).

F1 and F2 are two personalities of the same family. They share proportions, weight and metrics, and differ in the
shapes of some letters and symbols:

- **F1** – a geometric / humanist design: round, open forms with a calligraphic touch.
- **F2** – a neo-grotesque design: the conventional, even forms of a grotesque sans serif.

The difference is easy to see in letters such as `a`, `&`, `K` and `y`. Use F1 or F2 as they are, or any value in
between.

Most shapes change smoothly along the Morph axis. Letters whose shapes are too different to blend (`a`, `&`, `K`, `y` and
the accented letters built from them) do not morph smoothly: they switch from the F2 form to the F1 form at the
middle of the Morph axis (Morph = 30).

## Font files

| Folder | Content |
|---|---|
| `variable/` | `MPLUSFLatin[MORF,wght].ttf` – the variable font with both axes |
| `ttf/`, `otf/` | static fonts: 9 weights × 2 families (18 files each) |
| `webfonts/` | WOFF2 of the variable font and of all static fonts |

Static families:

- **M PLUS F1 Latin** – Thin, ExtraLight, Light, Regular, Medium, SemiBold, Bold, ExtraBold, Black (Morph = 0)
- **M PLUS F2 Latin** – the same nine weights (Morph = 60)

File names: `MPLUSF1Latin-Regular.ttf`, `MPLUSF2Latin-Black.otf`, …

## Using the variable font on the web

```css
@font-face {
  font-family: "M PLUS F Latin";
  src: url("MPLUSFLatin[MORF,wght].woff2") format("woff2");
  font-weight: 100 900;
  font-display: swap;
}

.f1 {
  font-family: "M PLUS F Latin", sans-serif;
  font-variation-settings: "MORF" 0;      /* F1 */
}

.f2 {
  font-family: "M PLUS F Latin", sans-serif;
  font-variation-settings: "MORF" 60;     /* F2 */
}

.between {
  font-family: "M PLUS F Latin", sans-serif;
  font-weight: 700;                       /* weight uses the normal CSS property */
  font-variation-settings: "MORF" 30;
}
```

The default is F1 (Morph = 0). `font-weight` selects the weight axis as usual. Only the Morph axis needs
`font-variation-settings`.

The static fonts can be used like any other font, for example `font-family: "M PLUS F2 Latin"; font-weight: 300;`.

## Building

The fonts are built from [`sources/MPLUSF/MPLUS-F.glyphs`](../../sources/MPLUSF/MPLUS-F.glyphs) with
[fontmake](https://github.com/googlefonts/fontmake):

```
$ make build_MPLUSF
```

See [sources/MPLUSF/README.md](../../sources/MPLUSF/README.md) for the source, the build scripts and
how the F1/F2 switching works. See [BUILDING.md](../../BUILDING.md) for the setup of the build environment.

## License

This Font Software is licensed under the SIL Open Font License, Version 1.1.
See [OFL.txt](../../OFL.txt) for the license text and [OFL-FAQ](https://openfontlicense.org/) for an FAQ.
