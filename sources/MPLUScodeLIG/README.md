<!-- 1. Eye-catching video -->
<p align="center">
  <img src="https://github.com/user-attachments/assets/9348970e-1cf2-4bc1-94c5-bdf355a3af25"
    width="80%"
    alt="M PLUS Code LIG">
</p>

<p>&nbsp;</p>

<!-- 2. Ligature List - Category 1 -->
<p align="center">
<a href="https://raw.githubusercontent.com/coz-m/MPLUS_FONTS/master/sources/MPLUScodeLIG/images/original/ligature-list-01.svg"
   target="_blank"
   rel="noopener">
    <img src="./images/preview/ligature-list-01.png"
         width="80%"
         alt="M PLUS Code LIG - Ligature List 01">
  </a>
</p>

<p>&nbsp;</p>

<!-- 3. Ligature List - Category 2 -->
<p align="center">
  <a href="https://raw.githubusercontent.com/coz-m/MPLUS_FONTS/master/sources/MPLUScodeLIG/images/original/ligature-list-02.svg"
     target="_blank"
     rel="noopener">
    <img src="./images/preview/ligature-list-02.png"
         width="80%"
         alt="M PLUS Code LIG - Ligature List 02">
  </a>
</p>

<p>&nbsp;</p>

<!-- 4. Code Sample -->
<p align="center">
  <a href="https://raw.githubusercontent.com/coz-m/MPLUS_FONTS/master/sources/MPLUScodeLIG/images/original/LIG_sample.png"
     target="_blank"
     rel="noopener">
    <img src="./images/preview/code-sample.png"
         width="80%"
         alt="M PLUS Code LIG - Code Sample">
  </a>
</p>

<p>&nbsp;</p>

<!-- 5. Font Options -->
<p align="center">
  <a href="https://raw.githubusercontent.com/coz-m/MPLUS_FONTS/master/sources/MPLUScodeLIG/images/original/LIG_option.png"
     target="_blank"
     rel="noopener">
    <img src="./images/preview/font-options.png"
         width="80%"
         alt="M PLUS Code LIG - Font Options">
  </a>
</p>

<p>&nbsp;</p>

---

## About

**M PLUS Code LIG** is a monospaced programming font designed to make coding a little more fun.

With a wide range of programming ligatures and distinctive character designs, it brings a playful touch to your code while maintaining readability.

**Fun with Code.**

## Font Files

M PLUS Code LIG is built as two families:

- **M PLUS 1 Code LIG** — Japanese version (half-width 50 + Kana + Kanji). Variable font (weight Thin–Bold) and static fonts (7 weights).
- **M PLUS Code LIG Latin** — Latin version. Variable font (weight Thin–Bold, width 50–60; the default is Regular, width 60) and static fonts for both widths (`50` and `60`, 7 weights each).

Which one should I use?

- Use **M PLUS 1 Code LIG** if you write Japanese in your editor.
- Use **M PLUS Code LIG Latin** if you only need Latin characters. Choose width **60** for a roomier look, or width **50** for a narrower one.

All fonts are in [`fonts/`](../../fonts) (`otf/`, `ttf/`, `variable/`, `webfonts/`).

## Installation

1. Download the font files.
2. Install the font on your system.
3. Select **M PLUS 1 Code LIG** (Japanese) or **M PLUS Code LIG Latin** (Latin) in your code editor.
4. Enable font ligatures to enjoy the full experience.

### Note for Windows

In some Windows applications that draw text with GDI, the **OpenType (`.otf`)** version of M PLUS 1 Code LIG shows
all characters, half-width and full-width, with the same width. If you see overlapping or widely spaced characters,
install and use the **TrueType (`.ttf`)** version instead. The TrueType fonts show the correct widths in these
applications.

This affects only fonts that contain both half-width and full-width characters (M PLUS 1 Code, M PLUS 1 Code LIG).
M PLUS Code Latin and M PLUS Code LIG Latin are not affected. See [#69](https://github.com/coz-m/MPLUS_FONTS/issues/69).

### Using with Visual Studio Code

1. Install the font on your system.
2. Restart Visual Studio Code if it is already running.
3. Open the Command Palette (`Ctrl+Shift+P` on Windows/Linux or `Cmd+Shift+P` on macOS).
4. Select **Preferences: Open User Settings (JSON)**.
5. Add or update the following settings (use `"M PLUS Code LIG Latin"` for the Latin version):

```json
{
  "editor.fontFamily": "M PLUS 1 Code LIG",
  "editor.fontLigatures": "\"calt\" on"
}
```

The `calt` feature enables contextual substitutions, including programming ligatures.

#### Font Options

You can customize the appearance of certain characters by enabling additional OpenType features. Choose one of the configurations below and replace the value of `editor.fontLigatures` in your settings:

- **Original M, W, w + Vertical-bar Zero**
  ```json
  "editor.fontLigatures": "\"calt\" on"
  ```

- **Conventional M, W, w + Slashed Zero**
  ```json
  "editor.fontLigatures": "\"calt\" on, \"cv02\" on, \"ss01\" on"
  ```

- **Conventional M, W, w + Dotted Zero**
  ```json
  "editor.fontLigatures": "\"calt\" on, \"cv02\" on, \"cv01\" on"
  ```

- **Original M, W, w + Dotted Zero**
  ```json
  "editor.fontLigatures": "\"calt\" on, \"cv01\" on"
  ```

For more details about these options, see [MPLUSCodeLIG-settings.jsonc](MPLUSCodeLIG-settings.jsonc).

**Note:** Use only one of the configurations above at a time. You can switch between them whenever you like.

## Ligature Settings

See the settings example below to enable ligatures and customize character styles.

[Conventional M, W, w + Slashed Zero](./images/cv02ss01.png)<br>
[Conventional M, W, w + Dotted Zero](./images/cv02cv01.png)<br>
[Original M, W, w + Dotted Zero](./images/cv01.png)

## Complete Ligature List

[View the Complete Ligature List 1 (SVG)](./images/original/ligature-list-01.svg)<br>
[View the Complete Ligature List 2 (SVG)](./images/original/ligature-list-02.svg)

## Feedback

Found a bug or have an idea?
We'd love to hear your feedback!

[Report an Issue](https://github.com/coz-m/MPLUS_FONTS/issues)

## License

See [LICENSE](../../OFL.txt) for license information.
