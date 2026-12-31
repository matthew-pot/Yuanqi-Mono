# 源气等宽 · 源灯等宽 Yuanqi Mono · Yuandeng Mono

[简体中文](README.md) | **粵語** | [日本語](README.ja.md) | [한국어](README.ko.md) | [Tiếng Việt](README.vi.md) | [ไทย](README.th.md) | [ខ្មែរ](README.km.md) | [ລາວ](README.lo.md) | [မြန်မာ](README.my.md) | [English (UK)](README.en.md)

源气等宽（Yuanqi Mono）同源灯等宽（Yuandeng Mono）係寫程式用嘅等寬字型，將 Noto Sans Mono CJK SC 嘅中文同 Monaspace 嘅拉丁字母、符號合埋一齊，仲加埋泰文、寮文、高棉文同緬甸文。源气等宽用 Monaspace Argon，源灯等宽用 Monaspace Neon，其餘部分完全一樣。授權係 SIL Open Font License 1.1。

```
源气等宽 Yuanqi Mono  mill != ->  “引号”……——  ※①Ⅻ ┼─│  ǎ ấ 가 あ
สวัสดี ສະບາຍດີ ខ្ញុំ မင်္ဂလာပါ
```

**[下載（Releases）](https://github.com/matthew-pot/Yuanqi-Mono/releases/latest)**：`YuanqiMono-1.000.zip` 同 `YuandengMono-1.000.zip` 各自有一個字族（8 個檔案）。全部 16 個檔案喺 [`fonts`](fonts) 資料夾都搵到。

個名嚟自 Monaspace 嘅兩款字型：Argon（氬）係一種惰性氣體，所以叫「气」；Neon（氖）最出名係霓虹燈，所以叫「灯」。「源」就係取自 Noto CJK 嘅中文名「思源」。

呢套字型係根據日文寫程式字型 [Genspace](https://github.com/matthew-pot/Genspace-font) 2.000 嘅製作方法，將基礎字型換成簡體中文版，再加入中文標點切換同東南亞文字。

## 特點

### 以中文等寬字型做基礎

基礎字型係 Adobe 同 Google 按等寬設計嘅 **Noto Sans Mono CJK SC**。漢字預設用中國內地嘅規範字形。漢字、假名、諺文保留為全形方格設計嘅字形同字距，再用半形（啱啱係全形一半）加入 Monaspace 嘅拉丁字母。

一款字型就可以喺等寬方格入面顯示：

- 簡體同繁體中文、漢語拼音（包括 ǎ ǐ ǒ ǔ ǖ ǘ ǚ ǜ 同 ê̄ ê̌）、注音符號
- 日文（假名、漢字）同韓文（諺文音節同字母）
- 越南文等有附加符號嘅拉丁字母、希臘字母、西里爾字母
- **泰文、寮文、高棉文、緬甸文**（見下面）

跟住語言標記（例如 HTML 嘅 `lang` 屬性），漢字會轉做中國內地（`zh-Hans`）、日本（`ja`）、韓國（`ko`）、香港（`zh-HK`）嘅地區字形。字寬跟 Unicode 東亞字元寬度（UAX #11）：全形同闊字元係 1000，其他係 500，組合符號係 0。喺終端機入面，游標位置同矩形選取都唔會錯位。

### 中文標點預設半形，可以轉做全形

“ ” ‘ ’ — … · 喺 Unicode 屬於寬度唔確定（Ambiguous）嘅字元，大部分終端機當佢哋係 1 格。為咗同終端機嘅字寬計算一致，又唔會整亂英文字串入面嘅引號，兩個字族預設都將佢哋做成**半形**。

| 標點 | 預設（半形） | 開咗功能之後（全形，符合 GB/T 15834-2011） |
| --- | --- | --- |
| 引號 “ ” ‘ ’ | Monaspace 嘅字形 | `cv96`：基礎字型嘅全形字形 |
| 省略號 … | Monaspace 嘅字形（點喺基線） | `cv97`：基礎字型嘅全形字形（點喺上下中間）。…… 係 6 粒等距嘅點 |
| 破折號 — | Monaspace 嘅字形。連續兩個或以上，條線會駁埋 | `cv98`：基礎字型嘅全形字形（上下中間）。—— 係一條闊 2000、冇斷開嘅直線 |
| 間隔號 · | 將基礎字型粒點搬去半形方格正中（點嘅中心同漢字中心一樣高） | — |

- 半形嘅 —— 由兩個闊 500 嘅字形組成，每個都可以放游標，條線中間唔會斷。冇連字版（NL）都一樣。
- 語言標記（`lang`）唔會改變呢啲標點嘅寬度。
- 直排嘅時候，會同基礎字型一樣轉做直排字形。

### 東南亞文字

收錄咗以下四種文字，連埋排版需要嘅 OpenType 功能（GSUB、GPOS）。字形嚟自 Noto Sans Thai／Lao／Khmer／Myanmar 嘅 ExtraCondensed，打橫打直都縮到 0.85 倍，基線同拉丁字母對齊。

| 文字 | 範圍 | 字元數 | 字寬 |
| --- | --- | --- | --- |
| 泰文 | U+0E00–0E7F | 87 | 有字寬嘅字形一律 500（ฤๅ ฦๅ 係 1000），組合符號 0 |
| 寮文 | U+0E80–0EFF | 83 | 同泰文一樣 |
| 高棉文（包括高棉符號） | U+1780–17FF、U+19E0–19FF | 146 | 按原本寬度係 500、1000 或 1500；組合符號同大部分下加子音係 0 |
| 緬甸文（包括擴展 A、B） | U+1000–109F、U+AA60–AA7F、U+A9E0–A9FF | 223 | 同高棉文一樣 |

- 泰文同寮文：一個非組合字元啱啱 1 格，組合符號 0 格，同終端機嘅字寬計算（wcwidth）一致。比較闊嘅字（ฌ ญ ฒ ณ、ໜ ໝ 等）打橫收窄咗少少。
- 高棉文同緬甸文：原本按兩倍闊度設計嘅字（ឃ ញ ល、က တ သ 等）做成 2 格，字形唔會變形。
- 緬甸文嘅 ြ 同高棉文嘅 ្រ（寫喺子音前面、包住子音嘅形狀）佔 1 格，靠埋後面個子音擺。
- 高棉文同緬甸文入面有字寬嘅附屬字形（部分下加子音、ျ、ា、း、េ、ေ 等）佔 1 格，但唔係擺喺格中間，而係同原本字型一樣貼住所屬嘅子音，音節入面嘅位置關係同原本字型一樣（`dist` 功能會按前後嘅字調整位置，字寬唔變）。格入面多出嚟嘅空位會集中喺音節兩頭。
- 每個字形佔幾多格由 Regular 嘅字寬決定，Regular 同 Bold 嘅字寬完全一樣，轉做粗體都唔會錯欄。
- 另外收錄咗零寬空格、ZWNJ、ZWJ（U+200B–200D，寬度 0，冇輪廓）。

### 台灣字形用香港字形顯示

為咗唔超過一個字型 65,535 個字形嘅上限，刪除咗只喺台灣用嘅地區字形。標記做台灣中文（`zh-TW`）嘅文字會用香港字形顯示（兩者字形唔同嘅大約有 2,477 字）。

### 連字

冇後綴嘅字族預設開咗 Monaspace 嘅連字（`!=`、`->`、`=>`、`<=` 等）。連字放咗喺 rlig 功能，編輯器嘅連字設定可能閂唔到。唔想要連字，請用有 **NL** 嘅字族。

Monaspace 嘅 Texture Healing（按隔籬字母嘅闊度重新揀字形）只收錄咗 ASCII 英文字母、符號、數字，同英文常用嘅有附加符號字母。

### 睇得見嘅全形空格（U+3000）

冇後綴嘅字族會將全形空格（U+3000）顯示做虛線框，混咗入去嘅全形空格一眼就睇到。字形嚟自 UDEV Gothic。想顯示做普通空白，請用有 **HS**（Hidden Space）嘅字族。

## 同 Genspace 嘅分別

| 項目 | Genspace 2.000 | 源气等宽 · 源灯等宽 1.000 |
| --- | --- | --- |
| 基礎字型 | Noto Sans Mono CJK JP（預設日本字形） | Noto Sans Mono CJK SC（預設中國內地字形） |
| 刪除咗嘅地區字形 | 香港（`zh-HK` 用台灣字形顯示） | 台灣（`zh-TW` 用香港字形顯示） |
| IVS | 14,787 組（日本異體字） | 25 組（基礎字型 SC 版本身有嘅） |
| “ ” ‘ ’ — … · | 半形，冇得轉 | 半形，可以用 cv96–cv98 轉做全形 |
| 東南亞文字 | 冇收錄 | 泰文、寮文、高棉文、緬甸文 |

## 字族同檔案

| 字族 | 拉丁字母 | 連字 | 全形空格 | 檔案（Regular / Bold） |
| --- | --- | --- | --- | --- |
| 源气等宽 Yuanqi Mono | Monaspace Argon | 有 | 睇得見 | YuanqiMono.otf / YuanqiMono-Bold.otf |
| 源气等宽 NL | Monaspace Argon | 冇 | 睇得見 | YuanqiMonoNL.otf / YuanqiMonoNL-Bold.otf |
| 源气等宽 HS | Monaspace Argon | 有 | 空白 | YuanqiMonoHS.otf / YuanqiMonoHS-Bold.otf |
| 源气等宽 NL HS | Monaspace Argon | 冇 | 空白 | YuanqiMonoNLHS.otf / YuanqiMonoNLHS-Bold.otf |
| 源灯等宽 Yuandeng Mono | Monaspace Neon | 有 | 睇得見 | YuandengMono.otf / YuandengMono-Bold.otf |
| 源灯等宽 NL | Monaspace Neon | 冇 | 睇得見 | YuandengMonoNL.otf / YuandengMonoNL-Bold.otf |
| 源灯等宽 HS | Monaspace Neon | 有 | 空白 | YuandengMonoHS.otf / YuandengMonoHS-Bold.otf |
| 源灯等宽 NL HS | Monaspace Neon | 冇 | 空白 | YuandengMonoNLHS.otf / YuandengMonoNLHS-Bold.otf |

- **NL**（No Ligatures）：冇連字
- **HS**（Hidden Space）：唔顯示全形空格

字型選單喺簡體中文環境顯示「源气等宽」「源灯等宽」，其他環境顯示「Yuanqi Mono」「Yuandeng Mono」。字族名用簡體字登記，繁體中文環境都會見到英文名。Monaspace Argon 係人文主義無襯線體，Monaspace Neon 係新怪誕無襯線體。

## 安裝

喺 [Releases](https://github.com/matthew-pot/Yuanqi-Mono/releases/latest) 下載 zip 檔，用入面嘅 OTF 檔案。

- **macOS**：雙擊檔案，喺「字體簿」撳「安裝」。
- **Windows**：右撳檔案，揀「為所有使用者安裝」。
- **Linux**：複製去 `~/.local/share/fonts/`，再執行 `fc-cache -f`。

## 終端機同編輯器嘅建議設定

- **將寬度唔確定嘅字元當半形。** “ ” — … ○ × ① 等字元用嘅係半形字形。如果當全形，字嘅右邊會有空隙，游標位置都會錯。
  - iTerm2：Settings → Profiles → Text，剔走「Ambiguous characters are double-width」。
  - Vim：`set ambiwidth=single`
- **行高。** 字型本身嘅行高係字號嘅 1.448 倍（同基礎字型一樣）。用呢個行高，框線喺上下行之間會駁得埋。VS Code 請設定 `"editor.lineHeight": 1.448`。
- **睇高棉文、緬甸文嘅時候，建議將行距設做字型行高嘅 1.2 倍或以上。** 呢兩種文字嘅下加子音會超出行底（見「已知限制」）。
- **寫中文文章用全形標點。** 喺支援 OpenType 功能嘅環境開 cv96–cv98：
  - CSS：`font-feature-settings: "cv96", "cv97", "cv98";`
  - VS Code：`"editor.fontLigatures": "'cv96', 'cv97', 'cv98'"`
  - kitty：`font_features YuanqiMono +cv96 +cv97 +cv98` (Regular), `font_features YuanqiMono-Bold +cv96 +cv97 +cv98` (Bold)
  - WezTerm：`harfbuzz_features = { 'cv96', 'cv97', 'cv98' }`
- **用後備字型補 Nerd Fonts 圖示。** 呢套字型冇 Nerd Fonts 圖示。請將 Symbols Nerd Font Mono 等設做後備字型，例如 VS Code：`"editor.fontFamily": "'Yuanqi Mono', 'Symbols Nerd Font Mono'"`。

## 已知限制

- **中文標點預設係半形：** “ ” ‘ ’ — … 係半形，喺中文文章入面睇落會擠，—— 同 …… 加埋得 2 格。— 同 … 係拉丁字母嘅字形，比中文字形（上下中間）低。符合 GB/T 15834-2011 嘅全形字形可以用 cv96、cv97、cv98 揀。咁做係優先同終端機嘅字寬計算一致，同埋唔整亂英文字串入面嘅引號。
- **全形標點同終端機：** 開咗 cv96–cv98 之後，呢啲字元會比終端機計嘅（1 格）闊多 1 格。唔可以指定 OpenType 功能嘅終端機同編輯器揀唔到全形字形。
- **間隔號嘅高度：** · 同漢字中心一樣高，所以喺拉丁文入面（例如加泰隆尼亞文嘅 l·l）比細楷字母睇落高咗。
- **台灣字形：** 標記做台灣中文（zh-TW）嘅文字用香港字形顯示。冇語言標記嘅繁體中文文章用中國內地規範字形顯示。
- **標點位置：** 。，、：；！？． 無論標記咩語言（包括 zh-HK、zh-TW），都同基礎字型一樣喺中國內地嘅位置（句號、逗號、頓號喺左下）。所以簡繁混排嘅時候，唔會有啲標點喺中間、有啲喺左下。如果要港台慣用、擺喺中間嘅標點，就喺標點後面加異體字選擇符 U+FE01（標準化異體序列，以上 8 個字元用得；U+FE00 係左下）。
- **冇日本 IVS：** 基礎字型 SC 版冇日本異體字（Adobe-Japan1、汎用電子）嘅 IVS。主要處理日文嘅話，請用 [Genspace](https://github.com/matthew-pot/Genspace-font)。
- **東南亞文字同終端機：** 高棉文同緬甸文將闊字做成 2 格、下加子音做成 0 格，所以同終端機嘅字寬計算唔一致。唔支援字形重排嘅終端機，用邊款字型都顯示唔到呢啲文字。主要預咗喺編輯器同支援複雜排版嘅終端機用。泰文同寮文同終端機嘅計算一致。
- **東南亞文字嘅字距同字形：** 為咗對齊方格，字距比原本字型闊，部分闊字打橫收窄咗（Bold 收得更多）。高棉文同緬甸文嘅音節入面好緊湊，但音節之間嘅空位闊窄唔一，有時超過 1 格。唔可以代替內文字型。
- **行底：** 高棉文同緬甸文嘅下加子音會超出行底（每 1000 單位，常用詞大約 170，最多大約 300）。行距 1.0 嘅時候可能同下一行重疊，喺會剪走超出部分嘅程式入面會俾人剪咗。
- **冇收錄嘅文字：** 天城文、泰米爾文、阿拉伯文（包括爪夷文）、藏文、蒙古文等冇收錄，會由作業系統嘅後備字型顯示。
- **GB 18030：** 基礎字型收錄嘅漢字，係 CJK 統一漢字（U+4E00–9FFF）20,992 字入面嘅 20,976 字、擴展 A（U+3400–4DBF）6,592 字入面嘅 6,582 字，同第 2 平面或以上嘅 2,365 字。未確認係咪符合 GB 18030-2022，亦唔會咁聲稱。
- Texture Healing 只對 ASCII 英文字母、英文常用嘅有附加符號字母同部分符號、數字有效。冇收錄 Monaspace 嘅 ss06 同 cv 系列替代字形。
- 部分只係 Monaspace 先有嘅符號同 Nerd Fonts 圖示冇收錄，會由後備字型顯示。
- 零寬空格、BOM、書寫方向控制字元通常唔會顯示。防範濫用呢啲字元嘅攻擊（Trojan Source）交俾編輯器設定處理。
- Ģ ķ ļ ņ ŗ ș ț 等下面有符號嘅部分拉丁字母會超出行底少少（最多大約 28 單位；源灯等宽嘅 ỵ 大約 85 單位）。
- 喺 macOS，CFF 格式（.otf）嘅字型就算字寬一致都唔會當係等寬字型，所以可能唔會喺淨係列出等寬字型嘅清單出現。直接打字型名就用得。
- 未喺 Windows 確認過顯示效果。
- 冇斜體。斜體由作業系統或者終端機機械咁打斜。呢套係靜態字型，只有 Regular 同 Bold 兩種粗幼。

## 建置

`scripts/build_all.sh` 會建置 16 個檔案，再做品質檢查（25 項）。所有來源字型都係喺 GitHub 攞，來源、版本同 sha256 記錄喺 `sources/SOURCES.txt`。請將來源字型放喺 `sources/`（或者用環境變數 `SOURCES_DIR` 指定）。建置需要 Python 3.13，同埋 fontTools 4.68.0、skia-pathops、cffsubr、afdko（otfautohint）、opentype-sanitizer、uharfbuzz。可以用 `PY=/path/to/python scripts/build_all.sh` 指定用邊個 Python。

## 授權同鳴謝

作者係 Matthew (matthew-pot)。儲存庫：https://github.com/matthew-pot/Yuanqi-Mono

SIL Open Font License 1.1。全文同各來源字型嘅版權聲明喺 [OFL.txt](OFL.txt)，詳細改動清單喺 [FONTLOG.txt](FONTLOG.txt)。

源气等宽同源灯等宽係用以下字型製作，衷心多謝各位作者。

- [Noto Sans Mono CJK SC](https://github.com/notofonts/noto-cjk)（Adobe、Google）2.004
- [Monaspace](https://github.com/githubnext/monaspace) Argon、Neon（GitHub Next）1.400
- [Noto Sans Thai、Lao、Khmer、Myanmar](https://github.com/notofonts)（The Noto Project Authors）：東南亞文字
- [UDEV Gothic](https://github.com/yuru7/udev-gothic)（Yuko OTAWARA）2.2.0：全形空格字形
- [Noto Sans Mono、Noto Sans Bengali](https://github.com/notofonts)（The Noto Project Authors）：貨幣符號 ₨ ₭ ₼ ₾ ৳

Noto 係 Google LLC 嘅商標。Monaspace 係 GitHub 嘅保留字型名稱，UDEV Gothic 係 Yuko OTAWARA 嘅保留字型名稱；呢套字型冇用呢啲名。

源气等宽同源灯等宽係個人獨立項目，同任何同名嘅公司、團體或者項目都冇關係，亦冇得到佢哋認可或者合作。
