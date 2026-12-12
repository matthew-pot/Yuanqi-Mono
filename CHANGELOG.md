# 变更记录 / 変更履歴 / Changelog

## 1.000（2026-12-12）

源气等宽・源灯等宽 仕様書 v1.0 に基づく最初の版。2ファミリー（源气等宽 Yuanqi Mono、源灯等宽 Yuandeng Mono）× Regular／Bold × 全角空白の可視化あり／なし（HS）× 合字あり／なし（NL）の16ファイル。

First release, based on specification v1.0: 2 families (Yuanqi Mono, Yuandeng Mono) × Regular/Bold × visible/hidden ideographic space (HS) × with/without ligatures (NL), 16 files.

首个版本：2 个字族 × Regular／Bold × 全角空格可见／不可见（HS）× 有／无连字（NL），共 16 个文件。

- 基础字体由 Genspace 的 Noto Sans Mono CJK JP 改为 Noto Sans Mono CJK SC。移除台湾专用的地区字形，`zh-TW` 以香港字形显示。
- “ ” ‘ ’ — … · 默认为半角；用 cv96（引号）、cv97（省略号）、cv98（破折号）切换为基础字体的全角字形。半角的 — 连续时线条相连（ccmp）。
- 收录泰文、老挝文、高棉文、缅甸文（Noto Sans Thai／Lao／Khmer／Myanmar ExtraCondensed，0.85 倍），以及 U+200B–200D。
- 高棉文和缅甸文中有字宽的附属字形（下加辅音、ျ、ា、េ 等）紧贴所属的辅音放置；Regular 与 Bold 的字宽完全相同。
- 质量检查由 Genspace 的 18 项改为 25 项（新增东南亚文字的排版、簇宽度、上下范围、点线圆、不可见字符、中文标点、Regular 与 Bold 的字宽一致）。
