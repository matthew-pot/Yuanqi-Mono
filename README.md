# 源气等宽 · 源灯等宽 Yuanqi Mono · Yuandeng Mono

**简体中文** | [粵語](README.yue.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Tiếng Việt](README.vi.md) | [ไทย](README.th.md) | [ខ្មែរ](README.km.md) | [ລາວ](README.lo.md) | [မြန်မာ](README.my.md) | [English (UK)](README.en.md)

源气等宽（Yuanqi Mono）与源灯等宽（Yuandeng Mono）是编程用等宽字体，由 Noto Sans Mono CJK SC 的中文与 Monaspace 的拉丁字母和符号合成而来，并收录了泰文、老挝文、高棉文、缅甸文。源气等宽使用 Monaspace Argon，源灯等宽使用 Monaspace Neon，其余部分完全相同。许可证为 SIL Open Font License 1.1。

```
源气等宽 Yuanqi Mono  mill != ->  “引号”……——  ※①Ⅻ ┼─│  ǎ ấ 가 あ
สวัสดี ສະບາຍດີ ខ្ញុំ မင်္ဂလာပါ
```

**[下载（Releases）](https://github.com/matthew-pot/Yuanqi-Mono/releases/latest)**：`YuanqiMono-1.000.zip` 与 `YuandengMono-1.000.zip` 各含一个字族（8 个文件）。全部 16 个文件也放在 [`fonts`](fonts) 文件夹中。

名称来自两种 Monaspace 字体：Argon（氩）是一种稀有气体，取“气”；Neon（氖）以霓虹灯闻名，取“灯”。“源”取自 Noto CJK 的中文名“思源”。

本字体以日文编程字体 [Genspace](https://github.com/matthew-pot/Genspace-font) 2.000 的构建方法为基础，把基础字体换成简体中文版，并加入了中文标点的切换和东南亚文字。

## 特点

### 以中文等宽字体为基础

基础字体是 Adobe 与 Google 按等宽设计的 **Noto Sans Mono CJK SC**。汉字的默认字形为中国大陆规范字形。汉字、假名、谚文保留了为全角方格设计的字形与字距，并以半角（正好是全角的一半）合成 Monaspace 的拉丁字母。

一款字体即可在等宽方格中显示：

- 简体中文与繁体中文、汉语拼音（含 ǎ ǐ ǒ ǔ ǖ ǘ ǚ ǜ 及 ê̄ ê̌）、注音符号
- 日文（假名、汉字）与韩文（谚文音节与字母）
- 越南语等带重音符号的拉丁字母、希腊字母、西里尔字母
- **泰文、老挝文、高棉文、缅甸文**（见下文）

根据语言指定（如 HTML 的 `lang` 属性），字形会切换为中国大陆（`zh-Hans`）、日本（`ja`）、韩国（`ko`）、香港（`zh-HK`）的地区字形。字宽遵循 Unicode 东亚字符宽度（UAX #11）：全角和宽字符为 1000，其余为 500，组合符号为 0。终端中的光标位置和矩形选择不会错位。

### 中文标点默认为半角，可切换为全角

“ ” ‘ ’ — … · 在 Unicode 中属于宽度不明确（Ambiguous）的字符，多数终端把它们算作 1 格。为了与终端的字宽计算一致、不破坏英文字符串中的引号，两个字族默认都把它们做成**半角**。

| 标点 | 默认（半角） | 启用功能后（全角，符合 GB/T 15834-2011） |
| --- | --- | --- |
| 引号 “ ” ‘ ’ | Monaspace 的字形 | `cv96`：基础字体的全角字形 |
| 省略号 … | Monaspace 的字形（点在基线上） | `cv97`：基础字体的全角字形（点在上下居中）。…… 为等距的 6 个点 |
| 破折号 — | Monaspace 的字形。连续两个以上时线条相连 | `cv98`：基础字体的全角字形（上下居中）。—— 为宽 2000 的一条连续直线 |
| 间隔号 · | 将基础字体的点移到半角方格中央（点的中心与汉字的中心同高） | — |

- 半角的 —— 由两个宽 500 的字形组成，每个字形都可以放置光标，线条中间不断开。无连字版（NL）也是如此。
- 语言指定（`lang`）不会改变这些标点的宽度。
- 竖排时，与基础字体一样切换为竖排用字形。

### 东南亚文字

收录了以下四种文字，并移植了排版所需的 OpenType 功能（GSUB、GPOS）。字形来自 Noto Sans Thai／Lao／Khmer／Myanmar 的 ExtraCondensed，横纵按 0.85 倍缩小，基线与拉丁字母对齐。

| 文字 | 范围 | 字符数 | 字宽 |
| --- | --- | --- | --- |
| 泰文 | U+0E00–0E7F | 87 | 有字宽的字一律 500（ฤๅ ฦๅ 为 1000），组合符号 0 |
| 老挝文 | U+0E80–0EFF | 83 | 同上 |
| 高棉文（含高棉符号） | U+1780–17FF、U+19E0–19FF | 146 | 按原字宽取 500、1000 或 1500，组合符号和大部分下加辅音为 0 |
| 缅甸文（含扩展 A、B） | U+1000–109F、U+AA60–AA7F、U+A9E0–A9FF | 223 | 同上 |

- 泰文和老挝文：一个非组合字符正好 1 格，组合符号 0 格，与终端的字宽计算（wcwidth）一致。较宽的字（ฌ ญ ฒ ณ、ໜ ໝ 等）在横向略微压缩。
- 高棉文和缅甸文：原本按两倍宽度设计的字（ឃ ញ ល、က တ သ 等）为 2 格，保持字形不变形。
- 缅甸文的 ြ 与高棉文的 ្រ（写在辅音前方、包住辅音的形状）占 1 格，并靠近后面的辅音放置。
- 高棉文和缅甸文中有字宽的附属字形（部分下加辅音、ျ、ា、း、េ、ေ 等）占 1 格，但不放在格子中央，而是和原字体一样紧贴所属的辅音，音节内部的位置关系与原字体相同（用 `dist` 功能按前后的字调整位置，字宽不变）。格子里多出的空白集中在音节的两端。
- 每个字占几格由 Regular 的字宽决定，Regular 与 Bold 的字宽完全相同，切换粗体时列不会错位。
- 另外收录了零宽空格、ZWNJ、ZWJ（U+200B–200D，宽度 0，无轮廓）。

### 台湾字形以香港字形显示

为了不超过单个字体 65,535 个字形的上限，移除了仅在台湾使用的地区字形。指定为台湾中文（`zh-TW`）的文字将以香港字形显示（两者字形不同的约有 2,477 字）。

### 连字

无后缀的字族默认启用 Monaspace 的连字（`!=`、`->`、`=>`、`<=` 等）。连字放在 rlig 功能中，编辑器的连字设置可能无法关闭它们。不需要连字时，请使用带 **NL** 的字族。

Monaspace 的 Texture Healing（根据相邻字母的宽度重新选择字形）仅收录了 ASCII 英文字母、符号、数字，以及英语中常用的带重音字母。

### 可见的全角空格（U+3000）

无后缀的字族将全角空格（U+3000）显示为虚线方框，便于发现混入的全角空格。该字形来自 UDEV Gothic。如希望显示为普通空白，请使用带 **HS**（Hidden Space）的字族。

## 与 Genspace 的区别

| 项目 | Genspace 2.000 | 源气等宽 · 源灯等宽 1.000 |
| --- | --- | --- |
| 基础字体 | Noto Sans Mono CJK JP（默认为日本字形） | Noto Sans Mono CJK SC（默认为中国大陆字形） |
| 移除的地区字形 | 香港（`zh-HK` 以台湾字形显示） | 台湾（`zh-TW` 以香港字形显示） |
| IVS | 14,787 组（日本的异体字） | 25 组（基础字体 SC 版所含） |
| “ ” ‘ ’ — … · | 半角，无切换功能 | 半角，可用 cv96–cv98 切换为全角 |
| 东南亚文字 | 不收录 | 泰文、老挝文、高棉文、缅甸文 |

## 字族与文件

| 字族 | 拉丁字母 | 连字 | 全角空格 | 文件（Regular / Bold） |
| --- | --- | --- | --- | --- |
| 源气等宽 Yuanqi Mono | Monaspace Argon | 有 | 可见 | YuanqiMono.otf / YuanqiMono-Bold.otf |
| 源气等宽 NL | Monaspace Argon | 无 | 可见 | YuanqiMonoNL.otf / YuanqiMonoNL-Bold.otf |
| 源气等宽 HS | Monaspace Argon | 有 | 空白 | YuanqiMonoHS.otf / YuanqiMonoHS-Bold.otf |
| 源气等宽 NL HS | Monaspace Argon | 无 | 空白 | YuanqiMonoNLHS.otf / YuanqiMonoNLHS-Bold.otf |
| 源灯等宽 Yuandeng Mono | Monaspace Neon | 有 | 可见 | YuandengMono.otf / YuandengMono-Bold.otf |
| 源灯等宽 NL | Monaspace Neon | 无 | 可见 | YuandengMonoNL.otf / YuandengMonoNL-Bold.otf |
| 源灯等宽 HS | Monaspace Neon | 有 | 空白 | YuandengMonoHS.otf / YuandengMonoHS-Bold.otf |
| 源灯等宽 NL HS | Monaspace Neon | 无 | 空白 | YuandengMonoNLHS.otf / YuandengMonoNLHS-Bold.otf |

- **NL**（No Ligatures）：无连字
- **HS**（Hidden Space）：不显示全角空格

字体菜单中，简体中文环境显示“源气等宽”“源灯等宽”，其他环境显示“Yuanqi Mono”“Yuandeng Mono”。Monaspace Argon 是人文主义无衬线体，Monaspace Neon 是新怪诞无衬线体。

## 安装

从 [Releases](https://github.com/matthew-pot/Yuanqi-Mono/releases/latest) 下载 zip 文件，使用其中的 OTF 文件。

- **macOS**：双击文件，在“字体册”中点按“安装”。
- **Windows**：右键点击文件，选择“为所有用户安装”。
- **Linux**：复制到 `~/.local/share/fonts/`，然后运行 `fc-cache -f`。

## 终端与编辑器的推荐设置

- **将宽度不明确的字符视为半角。** “ ” — … ○ × ① 等字符采用半角字形。若设为全角，字符右侧会出现空隙，光标位置也会错位。
  - iTerm2：Settings → Profiles → Text，取消勾选“Ambiguous characters are double-width”。
  - Vim：`set ambiwidth=single`
- **行距。** 字体本身的行高为字号的 1.448 倍（与基础字体相同）。按这个行高，框线可在上下行之间相连。VS Code 中请设置 `"editor.lineHeight": 1.448`。
- **阅读高棉文、缅甸文时，建议把行距设为字体行高的 1.2 倍以上。** 这两种文字的下加辅音会超出行的下端（见“已知限制”）。
- **在中文文章中使用全角标点。** 在支持 OpenType 功能的环境中启用 cv96–cv98：
  - CSS：`font-feature-settings: "cv96", "cv97", "cv98";`
  - VS Code：`"editor.fontLigatures": "'cv96', 'cv97', 'cv98'"`
  - kitty：`font_features YuanqiMono +cv96 +cv97 +cv98` (Regular), `font_features YuanqiMono-Bold +cv96 +cv97 +cv98` (Bold)
  - WezTerm：`harfbuzz_features = { 'cv96', 'cv97', 'cv98' }`
- **用后备字体补充 Nerd Fonts 图标。** 本字体不包含 Nerd Fonts 图标。请将 Symbols Nerd Font Mono 等设为后备字体，例如 VS Code：`"editor.fontFamily": "'Yuanqi Mono', 'Symbols Nerd Font Mono'"`。

## 已知限制

- **中文标点默认为半角：** “ ” ‘ ’ — … 为半角，在中文文章中显得紧凑，—— 和 …… 合计 2 格。— 和 … 是拉丁字母的字形，比中文字形（上下居中）低。符合 GB/T 15834-2011 的全角字形可用 cv96、cv97、cv98 选择。这是优先与终端的字宽计算一致、不破坏英文字符串中引号的结果。
- **全角标点与终端：** 启用 cv96–cv98 后，这些字符比终端的计算（1 格）宽 1 格。无法指定 OpenType 功能的终端和编辑器无法选择全角字形。
- **间隔号的高度：** · 与汉字的中心同高，因此在拉丁文中（如加泰罗尼亚语的 l·l）相对小写字母显得偏高。
- **台湾字形：** 指定为台湾中文（zh-TW）的文字以香港字形显示。没有语言指定的繁体中文文章以中国大陆规范的字形显示。
- **标点的位置：** 。，、：；！？． 无论语言指定为何（包括 zh-HK、zh-TW），都是中国大陆规范的位置（句号、逗号、顿号在左下），与基础字体相同，所以简繁混排时标点不会一部分居中、一部分靠左下。需要港台习惯的居中标点时，在标点后加上异体字选择符 U+FE01（标准化异体序列，上述 8 个字符可用；U+FE00 为左下）。
- **没有日本的 IVS：** 基础字体 SC 版不含日本的异体字（Adobe-Japan1、汎用電子）IVS。以日文为主时，请使用 [Genspace](https://github.com/matthew-pot/Genspace-font)。
- **东南亚文字与终端：** 高棉文和缅甸文把宽字做成 2 格、下加辅音做成 0 格，因此与终端的字宽计算不一致。不支持字形重排的终端无论用哪种字体都无法正确显示这些文字。主要设想在编辑器和支持复杂排版的终端中使用。泰文和老挝文与终端的计算一致。
- **东南亚文字的字距与字形：** 为了对齐方格，字距比原字体宽，部分较宽的字在横向有所压缩（Bold 压缩得更多）。高棉文和缅甸文的音节内部紧凑，音节之间的空白则宽窄不一，有时接近 1 格以上。不能代替正文用字体。
- **行的下端：** 高棉文和缅甸文的下加辅音会超出行的下端（常用词约 170 单位，最多约 300 单位，每 1000 单位）。行距为 1.0 时可能与下一行重叠，在会裁掉超出部分的应用中会被截断。
- **未收录的文字：** 天城文、泰米尔文、阿拉伯文（含爪夷文）、藏文、蒙古文等未收录，将由操作系统的后备字体显示。
- **GB 18030：** 基础字体收录的汉字为 CJK 统一汉字（U+4E00–9FFF）20,992 字中的 20,976 字、扩展 A（U+3400–4DBF）6,592 字中的 6,582 字、第 2 平面及以后 2,365 字。未确认是否符合 GB 18030-2022，也不作此主张。
- Texture Healing 仅对 ASCII 英文字母、英语中常用的带重音字母和部分符号与数字起作用。未收录 Monaspace 的 ss06 与 cv 系列替代字形。
- 部分仅 Monaspace 收录的符号和 Nerd Fonts 图标未收录，将由后备字体显示。
- 零宽空格、BOM、书写方向控制字符通常不会显示。针对滥用这些字符的攻击（Trojan Source）的防范交由编辑器设置处理。
- Ģ ķ ļ ņ ŗ ș ț 等下方带符号的部分拉丁字母会超出行底少许（最多约 28 单位；源灯等宽的 ỵ 约 85 单位）。
- 在 macOS 上，CFF 格式（.otf）的字体即使字宽一致也不被视为等宽字体，因此可能不会出现在只列出等宽字体的列表中。直接指定字体名称即可使用。
- 尚未在 Windows 上确认显示效果。
- 没有斜体。斜体由操作系统或终端机械倾斜生成。本字体为静态字体，仅提供 Regular 与 Bold 两种字重。

## 构建

`scripts/build_all.sh` 可构建 16 个文件并执行质量检查（25 项）。源字体均从 GitHub 获取，来源、版本与 sha256 记录在 `sources/SOURCES.txt` 中。请把源字体放在 `sources/` 中（或用环境变量 `SOURCES_DIR` 指定）。构建需要 Python 3.13 以及 fontTools 4.68.0、skia-pathops、cffsubr、afdko（otfautohint）、opentype-sanitizer、uharfbuzz。可用 `PY=/path/to/python scripts/build_all.sh` 指定所用的 Python。

## 许可证与致谢

作者为 Matthew (matthew-pot)。仓库：https://github.com/matthew-pot/Yuanqi-Mono

SIL Open Font License 1.1。全文及各源字体的版权声明见 [OFL.txt](OFL.txt)。详细改动列表见 [FONTLOG.txt](FONTLOG.txt)。

源气等宽与源灯等宽基于以下字体制作，衷心感谢各位作者。

- [Noto Sans Mono CJK SC](https://github.com/notofonts/noto-cjk)（Adobe、Google）2.004
- [Monaspace](https://github.com/githubnext/monaspace) Argon、Neon（GitHub Next）1.400
- [Noto Sans Thai、Lao、Khmer、Myanmar](https://github.com/notofonts)（The Noto Project Authors）：东南亚文字
- [UDEV Gothic](https://github.com/yuru7/udev-gothic)（Yuko OTAWARA）2.2.0：全角空格字形
- [Noto Sans Mono、Noto Sans Bengali](https://github.com/notofonts)（The Noto Project Authors）：货币符号 ₨ ₭ ₼ ₾ ৳

Noto 是 Google LLC 的商标。Monaspace 是 GitHub 的保留字体名称，UDEV Gothic 是 Yuko OTAWARA 的保留字体名称；本字体未使用这些名称。

源气等宽与源灯等宽是个人独立项目，与同名的企业、团体或项目没有任何关系，也未获得它们的官方认可，与它们不存在合作关系。
