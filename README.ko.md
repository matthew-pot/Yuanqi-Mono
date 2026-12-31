# 源气等宽 · 源灯等宽 Yuanqi Mono · Yuandeng Mono

[简体中文](README.md) | [粵語](README.yue.md) | [日本語](README.ja.md) | **한국어** | [Tiếng Việt](README.vi.md) | [ไทย](README.th.md) | [ខ្មែរ](README.km.md) | [ລາວ](README.lo.md) | [မြန်မာ](README.my.md) | [English (UK)](README.en.md)

源气等宽(Yuanqi Mono)과 源灯等宽(Yuandeng Mono)은 Noto Sans Mono CJK SC의 중국어에 Monaspace의 라틴 문자와 기호를 합성하고, 태국 문자·라오 문자·크메르 문자·미얀마 문자를 더한 코딩용 고정폭 글꼴입니다. 源气等宽은 Monaspace Argon을, 源灯等宽은 Monaspace Neon을 쓰며, 그 밖에는 모두 같습니다. 라이선스는 SIL Open Font License 1.1입니다.

```
源气等宽 Yuanqi Mono  mill != ->  “引号”……——  ※①Ⅻ ┼─│  ǎ ấ 가 あ
สวัสดี ສະບາຍດີ ខ្ញុំ မင်္ဂလာပါ
```

**[내려받기(Releases)](https://github.com/matthew-pot/Yuanqi-Mono/releases/latest)**: `YuanqiMono-1.000.zip`과 `YuandengMono-1.000.zip`에 각각 한 패밀리(파일 8개)가 들어 있습니다. 16개 파일 모두 [`fonts`](fonts) 폴더에도 있습니다.

이름은 Monaspace의 두 서체에서 따왔습니다. Argon(아르곤)은 기체이므로 「气」(기체), Neon(네온)은 네온등으로 알려져 있으므로 「灯」(등)으로 했습니다. 「源」(근원)은 Noto CJK의 중국어 이름 「思源」에서 가져왔습니다.

일본어 코딩용 글꼴 [Genspace](https://github.com/matthew-pot/Genspace-font) 2.000의 제작 방법을 바탕으로, 바탕 글꼴을 간체 중국어판으로 바꾸고 중국어 문장 부호 전환과 동남아시아 문자를 더했습니다.

## 특징

### 중국어 고정폭 글꼴을 바탕으로 합니다

바탕 글꼴은 Adobe와 Google이 고정폭으로 설계한 **Noto Sans Mono CJK SC**입니다. 한자의 기본 자형은 중국 대륙의 규범 자형입니다. 한자·가나·한글은 전각 칸에 맞춰 만든 자형과 자간을 그대로 쓰고, Monaspace의 라틴 문자를 반각(전각의 정확히 절반)으로 합성했습니다.

글꼴 하나로 다음 문자를 고정폭 칸에 맞춰 표시합니다.

- 중국어 간체와 번체, 한어 병음(ǎ ǐ ǒ ǔ ǖ ǘ ǚ ǜ와 ê̄ ê̌ 포함), 주음 부호
- 일본어(가나, 한자)와 한국어(한글 음절과 자모)
- 베트남어 등의 발음 구별 기호가 붙은 라틴 문자, 그리스 문자, 키릴 문자
- **태국 문자, 라오 문자, 크메르 문자, 미얀마 문자**(아래 참고)

언어 지정(HTML의 `lang` 속성 등)에 따라 한자는 중국 대륙(`zh-Hans`)·일본(`ja`)·한국(`ko`)·홍콩(`zh-HK`)의 지역별 자형으로 바뀝니다. 글자 폭은 Unicode 동아시아 문자 폭(UAX #11)을 따릅니다. 전각·넓은 문자는 1000, 그 밖은 500, 결합 부호는 0입니다. 터미널의 커서 위치와 사각형 선택이 어긋나지 않습니다.

### 중국어 문장 부호는 기본이 반각이며, 전각으로도 바꿀 수 있습니다

“ ” ‘ ’ — … · 는 Unicode에서 폭이 모호한(Ambiguous) 문자로 분류되며, 대부분의 터미널은 1칸으로 셉니다. 터미널의 글자 폭 계산과 맞추고 영어 문자열 속 따옴표가 망가지지 않도록, 두 패밀리 모두 기본값은 **반각**입니다.

| 문장 부호 | 기본(반각) | 기능을 켰을 때(전각, GB/T 15834-2011 기준) |
| --- | --- | --- |
| 따옴표 “ ” ‘ ’ | Monaspace 자형 | `cv96`: 바탕 글꼴의 전각 자형 |
| 줄임표 … | Monaspace 자형(점이 기준선에 있음) | `cv97`: 바탕 글꼴의 전각 자형(점이 위아래 가운데). …… 는 같은 간격의 점 6개 |
| 대시 — | Monaspace 자형. 두 개 이상 이어지면 선이 연결됨 | `cv98`: 바탕 글꼴의 전각 자형(위아래 가운데). —— 는 폭 2000의 끊김 없는 선 하나 |
| 가운뎃점 · | 바탕 글꼴의 점을 반각 칸 가운데로 옮긴 자형(한자 중심 높이) | — |

- 반각 —— 는 폭 500인 자형 두 개로, 각각에 커서를 둘 수 있으며 선이 중간에 끊기지 않습니다. 합자 없는 판(NL)에서도 같습니다.
- 언어 지정(`lang`)으로는 이 문장 부호들의 폭이 바뀌지 않습니다.
- 세로쓰기에서는 바탕 글꼴과 마찬가지로 세로쓰기용 자형으로 바뀝니다.

### 동남아시아 문자

다음 네 문자 체계를 조판에 필요한 OpenType 기능(GSUB, GPOS)과 함께 수록했습니다. 자형은 Noto Sans Thai／Lao／Khmer／Myanmar의 ExtraCondensed에서 가져와 가로세로 0.85배로 줄이고, 기준선을 라틴 문자와 맞췄습니다.

| 문자 체계 | 범위 | 문자 수 | 글자 폭 |
| --- | --- | --- | --- |
| 태국 문자 | U+0E00–0E7F | 87 | 폭이 있는 자형은 모두 500(ฤๅ ฦๅ 는 1000), 결합 부호는 0 |
| 라오 문자 | U+0E80–0EFF | 83 | 태국 문자와 같음 |
| 크메르 문자(크메르 기호 포함) | U+1780–17FF, U+19E0–19FF | 146 | 원래 폭에 따라 500·1000·1500. 결합 부호와 대부분의 아래 붙는 자음은 0 |
| 미얀마 문자(확장 A·B 포함) | U+1000–109F, U+AA60–AA7F, U+A9E0–A9FF | 223 | 크메르 문자와 같음 |

- 태국 문자와 라오 문자: 결합 부호가 아닌 문자 하나가 정확히 1칸, 결합 부호는 0칸으로, 터미널의 글자 폭 계산(wcwidth)과 일치합니다. 폭이 넓은 글자(ฌ ญ ฒ ณ, ໜ ໝ 등)는 가로로 조금 줄였습니다.
- 크메르 문자와 미얀마 문자: 원래 두 배 폭으로 설계된 글자(ឃ ញ ល, က တ သ 등)는 2칸으로 해서 모양이 찌그러지지 않습니다.
- 미얀마 문자 ြ 와 크메르 문자 ្រ(자음 앞에 써서 자음을 감싸는 모양)는 1칸이며, 뒤따르는 자음 쪽으로 붙여 둡니다.
- 크메르 문자와 미얀마 문자에서 폭이 있는 종속 자형(일부 아래 붙는 자음, ျ, ា, း, េ, ေ 등)은 1칸을 차지하지만 칸 가운데에 두지 않고, 원래 글꼴처럼 해당 자음에 붙여 둡니다. 음절 안의 위치 관계는 원래 글꼴과 같습니다(`dist` 기능이 앞뒤 글자에 따라 위치를 조정하며, 글자 폭은 바꾸지 않습니다). 칸의 남는 공간은 음절 양 끝에 모입니다.
- 각 자형의 칸 수는 Regular의 글자 폭으로 정했으며, Regular와 Bold의 글자 폭은 완전히 같습니다. 굵게 바꿔도 열이 어긋나지 않습니다.
- 폭 없는 공백, ZWNJ, ZWJ(U+200B–200D, 폭 0, 윤곽 없음)도 수록했습니다.

### 타이완 자형은 홍콩 자형으로 표시합니다

글꼴 하나의 글리프 수 상한(65,535)에 맞추기 위해 타이완에서만 쓰는 지역별 자형을 뺐습니다. 타이완 중국어(`zh-TW`)로 지정한 글자는 홍콩 자형으로 표시됩니다(두 지역의 자형이 다른 글자는 약 2,477자).

### 합자

접미사가 없는 패밀리는 Monaspace의 합자(`!=`, `->`, `=>`, `<=` 등)를 처음부터 켜 두었습니다. 합자는 rlig 기능에 들어 있어서 편집기의 합자 설정으로 끄지 못할 수도 있습니다. 합자를 쓰지 않으려면 **NL**이 붙은 패밀리를 쓰세요.

Monaspace의 Texture Healing(옆 글자의 폭에 따라 자형을 다시 고르는 기능)은 ASCII 영문자·기호·숫자와 영어에서 자주 쓰는 발음 구별 기호 붙은 글자에만 넣었습니다.

### 전각 공백(U+3000)이 보입니다

접미사가 없는 패밀리는 전각 공백(U+3000)을 점선 사각형으로 표시하여, 섞여 들어간 전각 공백을 쉽게 찾을 수 있습니다. 자형은 UDEV Gothic의 것입니다. 보통 공백으로 표시하려면 **HS**(Hidden Space)가 붙은 패밀리를 쓰세요.

## Genspace와의 차이

| 항목 | Genspace 2.000 | 源气等宽 · 源灯等宽 1.000 |
| --- | --- | --- |
| 바탕 글꼴 | Noto Sans Mono CJK JP(기본은 일본 자형) | Noto Sans Mono CJK SC(기본은 중국 대륙 자형) |
| 뺀 지역별 자형 | 홍콩(`zh-HK`는 타이완 자형으로 표시) | 타이완(`zh-TW`는 홍콩 자형으로 표시) |
| IVS | 14,787쌍(일본 이체자) | 25쌍(바탕 SC판에 있는 것) |
| “ ” ‘ ’ — … · | 반각, 전환 없음 | 반각, cv96–cv98로 전각 |
| 동남아시아 문자 | 수록하지 않음 | 태국, 라오, 크메르, 미얀마 |

## 패밀리와 파일

| 패밀리 | 라틴 문자 | 합자 | 전각 공백 | 파일(Regular / Bold) |
| --- | --- | --- | --- | --- |
| 源气等宽 Yuanqi Mono | Monaspace Argon | 있음 | 보임 | YuanqiMono.otf / YuanqiMono-Bold.otf |
| 源气等宽 NL | Monaspace Argon | 없음 | 보임 | YuanqiMonoNL.otf / YuanqiMonoNL-Bold.otf |
| 源气等宽 HS | Monaspace Argon | 있음 | 공백 | YuanqiMonoHS.otf / YuanqiMonoHS-Bold.otf |
| 源气等宽 NL HS | Monaspace Argon | 없음 | 공백 | YuanqiMonoNLHS.otf / YuanqiMonoNLHS-Bold.otf |
| 源灯等宽 Yuandeng Mono | Monaspace Neon | 있음 | 보임 | YuandengMono.otf / YuandengMono-Bold.otf |
| 源灯等宽 NL | Monaspace Neon | 없음 | 보임 | YuandengMonoNL.otf / YuandengMonoNL-Bold.otf |
| 源灯等宽 HS | Monaspace Neon | 있음 | 공백 | YuandengMonoHS.otf / YuandengMonoHS-Bold.otf |
| 源灯等宽 NL HS | Monaspace Neon | 없음 | 공백 | YuandengMonoNLHS.otf / YuandengMonoNLHS-Bold.otf |

- **NL**(No Ligatures): 합자 없음
- **HS**(Hidden Space): 전각 공백을 표시하지 않음

글꼴 메뉴에는 간체 중국어 환경에서 「源气等宽」「源灯等宽」, 그 밖의 환경에서 「Yuanqi Mono」「Yuandeng Mono」로 표시됩니다. Monaspace Argon은 휴머니스트 계열, Monaspace Neon은 네오그로테스크 계열의 산세리프입니다.

## 설치

[Releases](https://github.com/matthew-pot/Yuanqi-Mono/releases/latest)에서 zip 파일을 내려받아 안의 OTF 파일을 씁니다.

- **macOS**: 파일을 두 번 클릭하고 서체 관리자에서 「설치」를 누릅니다.
- **Windows**: 파일을 마우스 오른쪽 단추로 클릭하고 「모든 사용자용으로 설치」를 고릅니다.
- **Linux**: `~/.local/share/fonts/`에 복사한 뒤 `fc-cache -f`를 실행합니다.

## 권장하는 터미널·편집기 설정

- **폭이 모호한 문자를 반각으로 다룹니다.** “ ” — … ○ × ① 등은 반각 자형입니다. 전각으로 다루면 글자 오른쪽에 틈이 생기고 커서도 어긋납니다.
  - iTerm2: Settings → Profiles → Text에서 「Ambiguous characters are double-width」의 체크를 해제합니다.
  - Vim: `set ambiwidth=single`
- **줄 높이.** 글꼴 자체의 줄 높이는 글자 크기의 1.448배입니다(바탕 글꼴과 같음). 이 높이에서 괘선이 위아래 줄로 이어집니다. VS Code에서는 `"editor.lineHeight": 1.448`로 설정합니다.
- **크메르어와 미얀마어를 읽을 때는 줄 간격을 글꼴 줄 높이의 1.2배 이상으로 하세요.** 아래 붙는 자음이 줄 아래 끝을 넘어갑니다(「알려진 제약」 참고).
- **중국어 문장에는 전각 문장 부호를 씁니다.** OpenType 기능을 지정할 수 있는 환경에서 cv96–cv98을 켭니다.
  - CSS: `font-feature-settings: "cv96", "cv97", "cv98";`
  - VS Code: `"editor.fontLigatures": "'cv96', 'cv97', 'cv98'"`
  - kitty: `font_features YuanqiMono +cv96 +cv97 +cv98` (Regular), `font_features YuanqiMono-Bold +cv96 +cv97 +cv98` (Bold)
  - WezTerm: `harfbuzz_features = { 'cv96', 'cv97', 'cv98' }`
- **Nerd Fonts 아이콘은 대체 글꼴로 보충합니다.** 이 글꼴에는 Nerd Fonts 아이콘이 없습니다. Symbols Nerd Font Mono 등을 대체 글꼴로 지정하세요. 예를 들어 VS Code에서는 `"editor.fontFamily": "'Yuanqi Mono', 'Symbols Nerd Font Mono'"`입니다.

## 알려진 제약

- **중국어 문장 부호는 기본이 반각입니다:** “ ” ‘ ’ — … 가 반각이라 중국어 문장에서는 빽빽해 보이며, —— 와 …… 는 합쳐서 2칸입니다. — 와 … 는 라틴 자형이라 중국어 자형(위아래 가운데)보다 낮게 있습니다. GB/T 15834-2011에 따른 전각 자형은 cv96, cv97, cv98로 고를 수 있습니다. 터미널의 글자 폭 계산과 일치시키는 것, 영어 문자열 속 따옴표를 망가뜨리지 않는 것을 우선한 결과입니다.
- **전각 문장 부호와 터미널:** cv96–cv98을 켜면 이 글자들은 터미널의 계산(1칸)보다 1칸 넓어집니다. OpenType 기능을 지정할 수 없는 터미널과 편집기에서는 전각 자형을 고를 수 없습니다.
- **가운뎃점의 높이:** · 는 한자 중심 높이에 있으므로, 라틴 문장 속(카탈루냐어의 l·l 등)에서는 소문자에 비해 높아 보입니다.
- **타이완 자형:** 타이완 중국어(zh-TW)로 지정한 글자는 홍콩 자형으로 표시됩니다. 언어 지정이 없는 번체 문장은 중국 대륙 규범 자형으로 표시됩니다.
- **문장 부호의 위치:** 。，、：；！？． 는 zh-HK와 zh-TW를 포함한 어떤 언어 지정에서도 바탕 글꼴과 같이 중국 대륙 위치(마침표·쉼표는 왼쪽 아래)에 있습니다. 그래서 간체와 번체를 섞어도 일부 문장 부호만 가운데에 오는 일은 없습니다. 홍콩·타이완에서 흔한 가운데 문장 부호가 필요하면 부호 뒤에 이체자 선택자 U+FE01을 붙입니다(표준화된 이체자 시퀀스로, 위 8자에서 쓸 수 있습니다. U+FE00은 왼쪽 아래).
- **일본용 IVS가 없습니다:** 바탕 SC판에는 일본 이체자(Adobe-Japan1, 한요덴시)의 IVS가 없습니다. 주로 일본어를 다룬다면 [Genspace](https://github.com/matthew-pot/Genspace-font)를 쓰세요.
- **동남아시아 문자와 터미널:** 크메르 문자와 미얀마 문자는 넓은 글자를 2칸, 아래 붙는 자음을 0칸으로 하므로 터미널의 글자 폭 계산과 맞지 않습니다. 자형 재배열을 지원하지 않는 터미널에서는 어떤 글꼴로도 이 문자들을 바르게 표시할 수 없습니다. 편집기와 복잡한 조판을 지원하는 터미널에서 쓰는 것을 전제로 합니다. 태국 문자와 라오 문자는 터미널의 계산과 일치합니다.
- **동남아시아 문자의 자간과 자형:** 칸에 맞추기 위해 자간이 원래 글꼴보다 넓고, 폭이 넓은 일부 글자는 가로로 줄였습니다(Bold에서 더 많이 줄임). 크메르 문자와 미얀마 문자는 음절 안은 촘촘하지만 음절 사이 간격은 고르지 않고 1칸을 넘기도 합니다. 본문용 서체를 대신하지는 못합니다.
- **줄 아래 끝:** 크메르 문자와 미얀마 문자의 아래 붙는 자음은 줄 아래 끝을 넘어갑니다(1000 단위당 흔한 낱말에서 약 170, 최대 약 300). 줄 간격 1.0에서는 다음 줄과 겹칠 수 있고, 넘친 부분을 잘라 내는 앱에서는 잘립니다.
- **수록하지 않은 문자:** 데바나가리, 타밀 문자, 아랍 문자(자위 포함), 티베트 문자, 몽골 문자 등은 수록하지 않았으며 운영 체제의 대체 글꼴로 표시됩니다.
- **GB 18030:** 바탕 글꼴의 한자는 CJK 통합 한자(U+4E00–9FFF) 20,992자 중 20,976자, 확장 A(U+3400–4DBF) 6,592자 중 6,582자, 제2평면 이후 2,365자입니다. GB 18030-2022 적합성은 확인하지 않았으며 주장하지도 않습니다.
- Texture Healing은 ASCII 영문자, 영어에서 자주 쓰는 발음 구별 기호 붙은 글자, 일부 기호와 숫자에만 작동합니다. Monaspace의 ss06과 cv 계열 대체 자형은 수록하지 않았습니다.
- Monaspace에만 있는 일부 기호와 Nerd Fonts 아이콘은 수록하지 않았으며 대체 글꼴로 표시됩니다.
- 폭 없는 공백, BOM, 쓰기 방향 제어 문자는 보통 표시되지 않습니다. 이를 악용하는 공격(Trojan Source)에 대한 대책은 편집기 설정에 맡깁니다.
- 아래에 부호가 붙는 일부 라틴 문자(Ģ ķ ļ ņ ŗ ș ț 등)는 줄 아래 끝을 조금 넘어갑니다(최대 약 28 단위, 源灯等宽의 ỵ 는 약 85 단위).
- macOS에서는 CFF 형식(.otf) 글꼴을 글자 폭이 모두 같아도 고정폭으로 보지 않으므로, 고정폭 글꼴만 나열하는 목록에는 나오지 않을 수 있습니다. 글꼴 이름을 직접 입력하면 쓸 수 있습니다.
- Windows에서의 표시는 아직 확인하지 않았습니다.
- 이탤릭체는 없습니다. 이탤릭은 운영 체제나 터미널이 기계적으로 기울여 만듭니다. 가변 글꼴이 아니며 굵기는 Regular와 Bold 두 가지뿐입니다.

## 빌드

`scripts/build_all.sh`로 16개 파일을 빌드하고 품질 검사(25개 항목)를 합니다. 원본 글꼴은 모두 GitHub에서 받았으며, 출처·버전·sha256을 `sources/SOURCES.txt`에 기록했습니다. 원본 글꼴은 `sources/`에 두세요(환경 변수 `SOURCES_DIR`로도 지정할 수 있습니다). 빌드에는 Python 3.13과 fontTools 4.68.0, skia-pathops, cffsubr, afdko(otfautohint), opentype-sanitizer, uharfbuzz가 필요합니다. 쓸 Python은 `PY=/path/to/python scripts/build_all.sh`로 지정합니다.

## 라이선스와 감사의 말

만든 사람: Matthew (matthew-pot). 저장소: https://github.com/matthew-pot/Yuanqi-Mono

SIL Open Font License 1.1. 전문과 각 원본 글꼴의 저작권 표시는 [OFL.txt](OFL.txt)에, 변경 사항의 자세한 목록은 [FONTLOG.txt](FONTLOG.txt)에 있습니다.

源气等宽과 源灯等宽은 다음 글꼴로 만들었습니다. 만든 분들께 깊이 감사드립니다.

- [Noto Sans Mono CJK SC](https://github.com/notofonts/noto-cjk)(Adobe, Google) 2.004
- [Monaspace](https://github.com/githubnext/monaspace) Argon, Neon(GitHub Next) 1.400
- [Noto Sans Thai, Lao, Khmer, Myanmar](https://github.com/notofonts)(The Noto Project Authors): 동남아시아 문자
- [UDEV Gothic](https://github.com/yuru7/udev-gothic)(Yuko OTAWARA) 2.2.0: 전각 공백 자형
- [Noto Sans Mono, Noto Sans Bengali](https://github.com/notofonts)(The Noto Project Authors): 통화 기호 ₨ ₭ ₼ ₾ ৳

Noto는 Google LLC의 상표입니다. Monaspace는 GitHub의, UDEV Gothic은 Yuko OTAWARA의 예약 글꼴 이름이며, 이 글꼴은 그 이름들을 쓰지 않습니다.

源气等宽과 源灯等宽은 개인이 독립적으로 진행하는 프로젝트로, 같은 이름의 기업·단체·프로젝트와 관계가 없으며 그들의 승인이나 협력을 받은 것도 아닙니다.
