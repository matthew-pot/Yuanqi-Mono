# Yuanqi Mono · Yuandeng Mono

[简体中文](README.md) | [粵語](README.yue.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Tiếng Việt](README.vi.md) | [ไทย](README.th.md) | [ខ្មែរ](README.km.md) | [ລາວ](README.lo.md) | [မြန်မာ](README.my.md) | **English (UK)**

Yuanqi Mono (源气等宽) and Yuandeng Mono (源灯等宽) are monospaced coding fonts that combine the Chinese of Noto Sans Mono CJK SC with the Latin letters and symbols of Monaspace, and add the Thai, Lao, Khmer and Myanmar scripts. Yuanqi Mono uses Monaspace Argon and Yuandeng Mono uses Monaspace Neon; everything else is shared. The licence is the SIL Open Font License 1.1.

```
源气等宽 Yuanqi Mono  mill != ->  “引号”……——  ※①Ⅻ ┼─│  ǎ ấ 가 あ
สวัสดี ສະບາຍດີ ខ្ញុំ မင်္ဂလာပါ
```

**[Download (Releases)](https://github.com/matthew-pot/Yuanqi-Mono/releases/latest)**: `YuanqiMono-1.000.zip` and `YuandengMono-1.000.zip` each contain one family (8 files). All 16 files are also in the [`fonts`](fonts) folder.

The names follow the two Monaspace styles: Argon is a noble gas (气, “gas”), and Neon is best known from neon lamps (灯, “lamp”). 源 (“source”) comes from 思源, the Chinese name of the Noto CJK fonts.

The fonts are built with the method of the Japanese coding font [Genspace](https://github.com/matthew-pot/Genspace-font) 2.000, with the base font switched to the Simplified Chinese version, switchable Chinese punctuation, and Southeast Asian scripts added.

## Features

### Built on a Chinese monospaced font

The base font is **Noto Sans Mono CJK SC**, designed as a monospaced font by Adobe and Google. Han characters default to the mainland China standard forms. Han characters, kana and Hangul keep the shapes and spacing designed for the full-width cell; Monaspace's Latin letters are added at half width (exactly half of the full-width cell).

One font shows all of the following in the monospaced grid:

- Simplified and Traditional Chinese, Hanyu Pinyin (including ǎ ǐ ǒ ǔ ǖ ǘ ǚ ǜ and ê̄ ê̌), Bopomofo
- Japanese (kana and kanji) and Korean (Hangul syllables and jamo)
- Latin letters with diacritics such as Vietnamese, Greek, Cyrillic
- **Thai, Lao, Khmer and Myanmar** (see below)

With a language tag (such as the HTML `lang` attribute), Han characters switch to the regional forms of mainland China (`zh-Hans`), Japan (`ja`), Korea (`ko`) and Hong Kong (`zh-HK`). Character widths follow Unicode East Asian Width (UAX #11): 1000 for full-width and wide characters, 500 for the rest, 0 for combining marks. Cursor positions and rectangular selections in terminals stay aligned.

### Chinese punctuation: half width by default, full width on request

“ ” ‘ ’ — … · are East Asian Ambiguous in Unicode, and most terminals count them as one cell. To match the terminal's width calculation and to keep quotation marks in English strings intact, both families make them **half width** by default.

| Punctuation | Default (half width) | With the feature (full width, as in GB/T 15834-2011) |
| --- | --- | --- |
| Quotation marks “ ” ‘ ’ | Monaspace glyphs | `cv96`: full-width glyphs of the base font |
| Ellipsis … | Monaspace glyph (dots on the baseline) | `cv97`: full-width glyph of the base font (dots vertically centred). …… is six evenly spaced dots |
| Dash — | Monaspace glyph. Two or more in a row join into one line | `cv98`: full-width glyph of the base font (vertically centred). —— is one unbroken line, 2000 wide |
| Middle dot · | The base font's dot moved to the centre of a half-width cell (at the height of the centre of Han characters) | — |

- A half-width —— is two glyphs, 500 wide each; the cursor can sit on each, and the line does not break in the middle. This works in the NL versions too.
- Language tags (`lang`) do not change the width of these marks.
- In vertical text they switch to the vertical forms, as in the base font.

### Southeast Asian scripts

The following four scripts are included, together with the OpenType features (GSUB, GPOS) needed to shape them. The glyphs come from the ExtraCondensed styles of Noto Sans Thai / Lao / Khmer / Myanmar, scaled to 0.85 in both directions, with the baseline aligned to the Latin letters.

| Script | Ranges | Characters | Widths |
| --- | --- | --- | --- |
| Thai | U+0E00–0E7F | 87 | Every spacing glyph is 500 (ฤๅ ฦๅ are 1000); combining marks are 0 |
| Lao | U+0E80–0EFF | 83 | Same as Thai |
| Khmer (with Khmer Symbols) | U+1780–17FF, U+19E0–19FF | 146 | 500, 1000 or 1500 depending on the original width; combining marks and most subscript consonants are 0 |
| Myanmar (with Extended-A, B) | U+1000–109F, U+AA60–AA7F, U+A9E0–A9FF | 223 | Same as Khmer |

- Thai and Lao: each non-combining character takes exactly one cell and combining marks take none, matching the terminal width calculation (wcwidth). Wide letters (ฌ ญ ฒ ณ, ໜ ໝ, etc.) are slightly condensed horizontally.
- Khmer and Myanmar: letters originally designed twice as wide (ឃ ញ ល, က တ သ, etc.) take two cells, so their shapes are not distorted.
- Myanmar ြ and Khmer ្រ (written before the consonant and wrapping around it) take one cell and sit close to the following consonant.
- In Khmer and Myanmar, dependent glyphs that have a width (some subscript consonants, ျ, ា, း, េ, ေ, etc.) take one cell, but they are not centred in it. They sit against their consonant as in the original fonts, so positions inside a syllable match the original (the `dist` feature adjusts positions according to the neighbouring glyphs; advance widths do not change). The spare room in the cells collects at the ends of the syllable.
- The number of cells for each glyph is decided from the Regular weight. Regular and Bold have identical advance widths, so columns do not shift when text turns bold.
- Zero width space, ZWNJ and ZWJ (U+200B–200D, width 0, no outline) are also included.

### Taiwan forms are shown with Hong Kong forms

To stay within the limit of 65,535 glyphs per font, the regional forms used only in Taiwan were removed. Text tagged as Taiwanese Chinese (`zh-TW`) is shown with the Hong Kong forms (about 2,477 characters differ between the two).

### Ligatures

The families without a suffix enable Monaspace's ligatures (`!=`, `->`, `=>`, `<=`, etc.) by default. The ligatures are in the rlig feature, so editor ligature settings may not turn them off. If you do not want ligatures, use the families with **NL**.

Monaspace's Texture Healing (choosing glyphs by the width of neighbouring letters) is included only for ASCII letters, symbols and digits, and for accented letters common in English.

### Visible ideographic space (U+3000)

The families without a suffix show the ideographic space (U+3000) as a dashed box, so stray full-width spaces are easy to spot. The glyph comes from UDEV Gothic. To show it as a plain blank, use the families with **HS** (Hidden Space).

## Differences from Genspace

| Item | Genspace 2.000 | Yuanqi Mono · Yuandeng Mono 1.000 |
| --- | --- | --- |
| Base font | Noto Sans Mono CJK JP (Japanese forms by default) | Noto Sans Mono CJK SC (mainland China forms by default) |
| Removed regional forms | Hong Kong (`zh-HK` shown with Taiwan forms) | Taiwan (`zh-TW` shown with Hong Kong forms) |
| IVS | 14,787 pairs (Japanese variants) | 25 pairs (those in the SC base font) |
| “ ” ‘ ’ — … · | Half width, no switch | Half width, full width with cv96–cv98 |
| Southeast Asian scripts | Not included | Thai, Lao, Khmer, Myanmar |

## Families and files

| Family | Latin | Ligatures | U+3000 | Files (Regular / Bold) |
| --- | --- | --- | --- | --- |
| Yuanqi Mono 源气等宽 | Monaspace Argon | Yes | Visible | YuanqiMono.otf / YuanqiMono-Bold.otf |
| Yuanqi Mono NL | Monaspace Argon | No | Visible | YuanqiMonoNL.otf / YuanqiMonoNL-Bold.otf |
| Yuanqi Mono HS | Monaspace Argon | Yes | Blank | YuanqiMonoHS.otf / YuanqiMonoHS-Bold.otf |
| Yuanqi Mono NL HS | Monaspace Argon | No | Blank | YuanqiMonoNLHS.otf / YuanqiMonoNLHS-Bold.otf |
| Yuandeng Mono 源灯等宽 | Monaspace Neon | Yes | Visible | YuandengMono.otf / YuandengMono-Bold.otf |
| Yuandeng Mono NL | Monaspace Neon | No | Visible | YuandengMonoNL.otf / YuandengMonoNL-Bold.otf |
| Yuandeng Mono HS | Monaspace Neon | Yes | Blank | YuandengMonoHS.otf / YuandengMonoHS-Bold.otf |
| Yuandeng Mono NL HS | Monaspace Neon | No | Blank | YuandengMonoNLHS.otf / YuandengMonoNLHS-Bold.otf |

- **NL** (No Ligatures): no ligatures
- **HS** (Hidden Space): the ideographic space is not made visible

Font menus show “源气等宽” and “源灯等宽” in Simplified Chinese environments and “Yuanqi Mono” and “Yuandeng Mono” elsewhere. Monaspace Argon is a humanist sans; Monaspace Neon is a neo-grotesque sans.

## Installation

Download a zip file from [Releases](https://github.com/matthew-pot/Yuanqi-Mono/releases/latest) and use the OTF files inside.

- **macOS**: double-click a file and click “Install” in Font Book.
- **Windows**: right-click a file and choose “Install for all users”.
- **Linux**: copy the files to `~/.local/share/fonts/` and run `fc-cache -f`.

## Recommended terminal and editor settings

- **Treat ambiguous-width characters as half width.** “ ” — … ○ × ① etc. have half-width glyphs. If they are treated as full width, a gap appears to their right and the cursor drifts.
  - iTerm2: Settings → Profiles → Text, untick “Ambiguous characters are double-width”.
  - Vim: `set ambiwidth=single`
- **Line height.** The font's own line height is 1.448 times the font size (the same as the base font). At this height, box-drawing lines connect between lines. In VS Code, set `"editor.lineHeight": 1.448`.
- **For reading Khmer and Burmese, set the line spacing to at least 1.2 times the font's line height.** Subscript consonants in these scripts go below the bottom of the line (see “Known limitations”).
- **Full-width punctuation for Chinese prose.** Turn on cv96–cv98 where OpenType features can be set:
  - CSS: `font-feature-settings: "cv96", "cv97", "cv98";`
  - VS Code: `"editor.fontLigatures": "'cv96', 'cv97', 'cv98'"`
  - kitty: `font_features YuanqiMono +cv96 +cv97 +cv98` (Regular), `font_features YuanqiMono-Bold +cv96 +cv97 +cv98` (Bold)
  - WezTerm: `harfbuzz_features = { 'cv96', 'cv97', 'cv98' }`
- **Use a fallback font for Nerd Fonts icons.** These fonts do not include Nerd Fonts icons. Set Symbols Nerd Font Mono or similar as a fallback, for example in VS Code: `"editor.fontFamily": "'Yuanqi Mono', 'Symbols Nerd Font Mono'"`.

## Known limitations

- **Chinese punctuation is half width by default:** “ ” ‘ ’ — … are half width, so they look cramped in Chinese prose, and —— and …… take two cells in total. — and … are Latin glyphs and sit lower than the Chinese forms (vertically centred). The full-width forms of GB/T 15834-2011 can be chosen with cv96, cv97 and cv98. This puts matching the terminal's width calculation and keeping quotation marks in English strings intact first.
- **Full-width punctuation and terminals:** with cv96–cv98 on, these characters are one cell wider than the terminal calculates (one cell). Terminals and editors that cannot set OpenType features cannot choose the full-width forms.
- **Height of the middle dot:** · sits at the height of the centre of Han characters, so in Latin text (such as Catalan l·l) it looks high relative to lowercase letters.
- **Taiwan forms:** text tagged as Taiwanese Chinese (zh-TW) is shown with the Hong Kong forms. Traditional Chinese text without a language tag is shown with the mainland China standard forms.
- **Punctuation position:** 。，、：；！？． sit in the mainland China position (full stop and commas at the lower left) under every language tag, including zh-HK and zh-TW, as in the base font. Mixed Simplified and Traditional text therefore never shows some punctuation centred and some at the lower left. For the centred punctuation customary in Hong Kong and Taiwan, add the variation selector U+FE01 after the mark (standardised variation sequences, available for these 8 characters; U+FE00 gives the lower-left form).
- **No Japanese IVS:** the SC base font has no IVS for Japanese variants (Adobe-Japan1, Hanyo-Denshi). For mainly Japanese text, use [Genspace](https://github.com/matthew-pot/Genspace-font).
- **Southeast Asian scripts and terminals:** Khmer and Myanmar make wide letters two cells and subscript consonants zero cells, which does not match terminal width calculations. Terminals that do not reorder glyphs cannot show these scripts correctly with any font. They are meant for editors and terminals that support complex shaping. Thai and Lao match the terminal calculation.
- **Spacing and shapes of Southeast Asian scripts:** to fit the grid, letter spacing is wider than in the original fonts, and some wide letters are condensed horizontally (more so in Bold). Khmer and Myanmar syllables are compact inside, while the gaps between syllables vary and can exceed one cell. This is not a replacement for a text font.
- **Bottom of the line:** Khmer and Myanmar subscript consonants go below the bottom of the line (about 170 units in common words, up to about 300, per 1000 units). With line spacing 1.0 they may overlap the next line, and applications that clip at the line are likely to cut them off.
- **Scripts not included:** Devanagari, Tamil, Arabic (including Jawi), Tibetan, Mongolian and others are not included and are shown by the operating system's fallback fonts.
- **GB 18030:** the base font has 20,976 of the 20,992 CJK Unified Ideographs (U+4E00–9FFF), 6,582 of the 6,592 in Extension A (U+3400–4DBF), and 2,365 in plane 2 and above. Conformance to GB 18030-2022 has not been checked and is not claimed.
- Texture Healing applies only to ASCII letters, accented letters common in English, and some symbols and digits. Monaspace's ss06 and cv alternates are not included.
- Some symbols found only in Monaspace and the Nerd Fonts icons are not included and are shown by fallback fonts.
- Zero width spaces, BOMs and bidirectional control characters are usually not shown. Protection against attacks that abuse them (Trojan Source) is left to editor settings.
- Some Latin letters with marks below (Ģ ķ ļ ņ ŗ ș ț, etc.) go slightly below the bottom of the line (up to about 28 units; ỵ in Yuandeng Mono about 85 units).
- On macOS, CFF-based fonts (.otf) are not treated as monospaced even when all widths agree, so the fonts may not appear in lists that show only monospaced fonts. You can still use them by typing the name.
- The rendering on Windows has not been checked yet.
- There is no italic; italics are slanted mechanically by the operating system or terminal. The fonts are static and come in Regular and Bold only.

## Building

`scripts/build_all.sh` builds the 16 files and runs the quality checks (25 items). All source fonts come from GitHub; their sources, versions and sha256 are recorded in `sources/SOURCES.txt`. Put the source fonts in `sources/` (or point to them with the `SOURCES_DIR` environment variable). Building needs Python 3.13 with fontTools 4.68.0, skia-pathops, cffsubr, afdko (otfautohint), opentype-sanitizer and uharfbuzz. Choose the Python with `PY=/path/to/python scripts/build_all.sh`.

## Licence and acknowledgements

Author: Matthew (matthew-pot). Repository: https://github.com/matthew-pot/Yuanqi-Mono

SIL Open Font License 1.1. See [OFL.txt](OFL.txt) for the full text and the copyright notices of each source font, and [FONTLOG.txt](FONTLOG.txt) for the detailed list of changes.

Yuanqi Mono and Yuandeng Mono are made from the following fonts. Many thanks to their authors.

- [Noto Sans Mono CJK SC](https://github.com/notofonts/noto-cjk) (Adobe, Google) 2.004
- [Monaspace](https://github.com/githubnext/monaspace) Argon, Neon (GitHub Next) 1.400
- [Noto Sans Thai, Lao, Khmer, Myanmar](https://github.com/notofonts) (The Noto Project Authors): Southeast Asian scripts
- [UDEV Gothic](https://github.com/yuru7/udev-gothic) (Yuko OTAWARA) 2.2.0: ideographic space glyph
- [Noto Sans Mono, Noto Sans Bengali](https://github.com/notofonts) (The Noto Project Authors): currency signs ₨ ₭ ₼ ₾ ৳

Noto is a trademark of Google LLC. Monaspace is a Reserved Font Name of GitHub, and UDEV Gothic is a Reserved Font Name of Yuko OTAWARA; these fonts do not use those names.

Yuanqi Mono and Yuandeng Mono are an independent personal project. They have no relationship with, endorsement from, or partnership with any company, organisation or project of the same name.
