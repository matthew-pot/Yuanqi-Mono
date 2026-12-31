# 源气等宽 · 源灯等宽 Yuanqi Mono · Yuandeng Mono

[简体中文](README.md) | [粵語](README.yue.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | **Tiếng Việt** | [ไทย](README.th.md) | [ខ្មែរ](README.km.md) | [ລາວ](README.lo.md) | [မြန်မာ](README.my.md) | [English (UK)](README.en.md)

源气等宽 (Yuanqi Mono) và 源灯等宽 (Yuandeng Mono) là phông chữ đơn cách (monospace) dùng để lập trình, ghép chữ Hán của Noto Sans Mono CJK SC với chữ Latinh và ký hiệu của Monaspace, đồng thời bổ sung chữ Thái, chữ Lào, chữ Khmer và chữ Myanmar. 源气等宽 dùng Monaspace Argon, 源灯等宽 dùng Monaspace Neon; mọi phần khác đều giống nhau. Giấy phép là SIL Open Font License 1.1.

```
源气等宽 Yuanqi Mono  mill != ->  “引号”……——  ※①Ⅻ ┼─│  ǎ ấ 가 あ
สวัสดี ສະບາຍດີ ខ្ញុំ မင်္ဂလာပါ
```

**[Tải về (Releases)](https://github.com/matthew-pot/Yuanqi-Mono/releases/latest)**: mỗi tệp `YuanqiMono-1.000.zip` và `YuandengMono-1.000.zip` chứa một họ phông (8 tệp). Cả 16 tệp cũng có trong thư mục [`fonts`](fonts).

Tên gọi lấy theo hai kiểu chữ của Monaspace: Argon là một khí trơ nên gọi là 「气」 (khí), còn Neon nổi tiếng nhờ đèn neon nên gọi là 「灯」 (đèn). 「源」 (nguồn) lấy từ 「思源」, tên tiếng Trung của bộ phông Noto CJK.

Phông được làm theo phương pháp của phông lập trình tiếng Nhật [Genspace](https://github.com/matthew-pot/Genspace-font) 2.000, nhưng đổi phông nền sang bản tiếng Trung giản thể, thêm khả năng chuyển đổi dấu câu tiếng Trung và thêm các chữ viết Đông Nam Á.

## Đặc điểm

### Dựa trên một phông đơn cách tiếng Trung

Phông nền là **Noto Sans Mono CJK SC**, do Adobe và Google thiết kế dưới dạng đơn cách. Chữ Hán mặc định dùng tự dạng chuẩn của Trung Quốc đại lục. Chữ Hán, kana và Hangul giữ nguyên tự dạng và khoảng cách được thiết kế cho ô toàn khổ (full-width); chữ Latinh của Monaspace được ghép vào ở nửa khổ (đúng một nửa ô toàn khổ).

Một phông hiển thị được tất cả những chữ sau trong lưới đơn cách:

- Tiếng Trung giản thể và phồn thể, bính âm (kể cả ǎ ǐ ǒ ǔ ǖ ǘ ǚ ǜ và ê̄ ê̌), chú âm phù hiệu
- Tiếng Nhật (kana, kanji) và tiếng Hàn (âm tiết Hangul và chữ cái jamo)
- Chữ Latinh có dấu như tiếng Việt, chữ Hy Lạp, chữ Kirin
- **Chữ Thái, chữ Lào, chữ Khmer và chữ Myanmar** (xem bên dưới)

Khi có thẻ ngôn ngữ (ví dụ thuộc tính `lang` của HTML), chữ Hán chuyển sang tự dạng theo vùng của Trung Quốc đại lục (`zh-Hans`), Nhật Bản (`ja`), Hàn Quốc (`ko`) và Hồng Kông (`zh-HK`). Độ rộng ký tự theo chuẩn độ rộng Đông Á của Unicode (UAX #11): ký tự toàn khổ và ký tự rộng là 1000, ký tự khác là 500, dấu kết hợp là 0. Vị trí con trỏ và vùng chọn hình chữ nhật trong terminal không bị lệch.

### Dấu câu tiếng Trung mặc định là nửa khổ, có thể chuyển sang toàn khổ

“ ” ‘ ’ — … · thuộc nhóm độ rộng không xác định (Ambiguous) trong Unicode, và phần lớn terminal tính chúng là một ô. Để khớp với cách terminal tính độ rộng và để không làm hỏng dấu ngoặc kép trong chuỗi tiếng Anh, cả hai họ phông mặc định để chúng ở **nửa khổ**.

| Dấu câu | Mặc định (nửa khổ) | Khi bật tính năng (toàn khổ, theo GB/T 15834-2011) |
| --- | --- | --- |
| Ngoặc kép “ ” ‘ ’ | Tự dạng của Monaspace | `cv96`: tự dạng toàn khổ của phông nền |
| Dấu ba chấm … | Tự dạng của Monaspace (chấm nằm trên đường cơ sở) | `cv97`: tự dạng toàn khổ của phông nền (chấm ở giữa theo chiều dọc). …… là sáu chấm cách đều |
| Gạch ngang — | Tự dạng của Monaspace. Hai dấu trở lên liền nhau thì nối thành một đường | `cv98`: tự dạng toàn khổ của phông nền (ở giữa theo chiều dọc). —— là một đường liền rộng 2000 |
| Dấu chấm giữa · | Chấm của phông nền dời vào giữa ô nửa khổ (ngang tầm tâm chữ Hán) | — |

- —— nửa khổ gồm hai tự dạng rộng 500, con trỏ có thể đặt vào từng tự dạng, và đường kẻ không bị đứt ở giữa. Bản không có chữ ghép (NL) cũng vậy.
- Thẻ ngôn ngữ (`lang`) không làm thay đổi độ rộng của các dấu này.
- Khi viết dọc, chúng chuyển sang tự dạng viết dọc như phông nền.

### Chữ viết Đông Nam Á

Phông chứa bốn hệ chữ sau, cùng các tính năng OpenType (GSUB, GPOS) cần để dàn chữ. Tự dạng lấy từ kiểu ExtraCondensed của Noto Sans Thai / Lao / Khmer / Myanmar, thu nhỏ còn 0,85 lần theo cả hai chiều, đường cơ sở thẳng hàng với chữ Latinh.

| Hệ chữ | Phạm vi | Số ký tự | Độ rộng |
| --- | --- | --- | --- |
| Chữ Thái | U+0E00–0E7F | 87 | Mọi tự dạng có độ rộng đều là 500 (ฤๅ ฦๅ là 1000); dấu kết hợp là 0 |
| Chữ Lào | U+0E80–0EFF | 83 | Như chữ Thái |
| Chữ Khmer (kể cả Khmer Symbols) | U+1780–17FF, U+19E0–19FF | 146 | 500, 1000 hoặc 1500 tùy độ rộng gốc; dấu kết hợp và phần lớn phụ âm chân là 0 |
| Chữ Myanmar (kể cả Extended-A, B) | U+1000–109F, U+AA60–AA7F, U+A9E0–A9FF | 223 | Như chữ Khmer |

- Chữ Thái và chữ Lào: mỗi ký tự không kết hợp chiếm đúng một ô, dấu kết hợp không chiếm ô nào, khớp với cách terminal tính độ rộng (wcwidth). Các chữ rộng (ฌ ญ ฒ ณ, ໜ ໝ, v.v.) được nén ngang một chút.
- Chữ Khmer và chữ Myanmar: các chữ vốn được thiết kế rộng gấp đôi (ឃ ញ ល, က တ သ, v.v.) chiếm hai ô, nên hình dạng không bị bóp méo.
- ြ của Myanmar và ្រ của Khmer (viết trước phụ âm và bao quanh phụ âm) chiếm một ô và được đặt sát phụ âm theo sau.
- Trong chữ Khmer và Myanmar, các tự dạng phụ thuộc có độ rộng (một số phụ âm chân, ျ, ា, း, េ, ေ, v.v.) chiếm một ô, nhưng không đặt ở giữa ô mà áp sát phụ âm của chúng như trong phông gốc, nên vị trí bên trong âm tiết giống phông gốc (tính năng `dist` điều chỉnh vị trí theo các chữ bên cạnh; độ rộng không đổi). Phần dư của các ô dồn về hai đầu âm tiết.
- Số ô của mỗi tự dạng được quyết định theo độ rộng của Regular. Regular và Bold có độ rộng hoàn toàn giống nhau, nên các cột không bị xê dịch khi chuyển sang chữ đậm.
- Phông cũng có khoảng trắng độ rộng 0, ZWNJ và ZWJ (U+200B–200D, độ rộng 0, không có nét).

### Tự dạng Đài Loan được hiển thị bằng tự dạng Hồng Kông

Để nằm trong giới hạn 65.535 glyph của một phông, các tự dạng theo vùng chỉ dùng ở Đài Loan đã được bỏ đi. Văn bản gắn thẻ tiếng Trung Đài Loan (`zh-TW`) được hiển thị bằng tự dạng Hồng Kông (khoảng 2.477 chữ có tự dạng khác nhau giữa hai nơi).

### Chữ ghép

Các họ phông không có hậu tố bật sẵn chữ ghép của Monaspace (`!=`, `->`, `=>`, `<=`, v.v.). Chữ ghép nằm trong tính năng rlig, nên thiết lập chữ ghép của trình soạn thảo có thể không tắt được. Nếu không muốn dùng chữ ghép, hãy dùng các họ có **NL**.

Texture Healing của Monaspace (chọn lại tự dạng theo độ rộng của chữ bên cạnh) chỉ có cho chữ cái, ký hiệu và chữ số ASCII, cùng các chữ có dấu thường gặp trong tiếng Anh.

### Khoảng trắng toàn khổ (U+3000) được hiển thị

Các họ phông không có hậu tố hiển thị khoảng trắng toàn khổ (U+3000) thành một ô vuông viền nét đứt, giúp dễ nhận ra khoảng trắng toàn khổ lẫn vào văn bản. Tự dạng lấy từ UDEV Gothic. Để hiển thị như khoảng trắng bình thường, hãy dùng các họ có **HS** (Hidden Space).

## Khác biệt so với Genspace

| Mục | Genspace 2.000 | 源气等宽 · 源灯等宽 1.000 |
| --- | --- | --- |
| Phông nền | Noto Sans Mono CJK JP (mặc định tự dạng Nhật Bản) | Noto Sans Mono CJK SC (mặc định tự dạng Trung Quốc đại lục) |
| Tự dạng theo vùng bị bỏ | Hồng Kông (`zh-HK` hiển thị bằng tự dạng Đài Loan) | Đài Loan (`zh-TW` hiển thị bằng tự dạng Hồng Kông) |
| IVS | 14.787 cặp (dị thể chữ Nhật) | 25 cặp (có sẵn trong phông nền SC) |
| “ ” ‘ ’ — … · | Nửa khổ, không chuyển được | Nửa khổ, toàn khổ với cv96–cv98 |
| Chữ viết Đông Nam Á | Không có | Thái, Lào, Khmer, Myanmar |

## Họ phông và tệp

| Họ phông | Chữ Latinh | Chữ ghép | U+3000 | Tệp (Regular / Bold) |
| --- | --- | --- | --- | --- |
| 源气等宽 Yuanqi Mono | Monaspace Argon | Có | Hiển thị | YuanqiMono.otf / YuanqiMono-Bold.otf |
| 源气等宽 NL | Monaspace Argon | Không | Hiển thị | YuanqiMonoNL.otf / YuanqiMonoNL-Bold.otf |
| 源气等宽 HS | Monaspace Argon | Có | Trống | YuanqiMonoHS.otf / YuanqiMonoHS-Bold.otf |
| 源气等宽 NL HS | Monaspace Argon | Không | Trống | YuanqiMonoNLHS.otf / YuanqiMonoNLHS-Bold.otf |
| 源灯等宽 Yuandeng Mono | Monaspace Neon | Có | Hiển thị | YuandengMono.otf / YuandengMono-Bold.otf |
| 源灯等宽 NL | Monaspace Neon | Không | Hiển thị | YuandengMonoNL.otf / YuandengMonoNL-Bold.otf |
| 源灯等宽 HS | Monaspace Neon | Có | Trống | YuandengMonoHS.otf / YuandengMonoHS-Bold.otf |
| 源灯等宽 NL HS | Monaspace Neon | Không | Trống | YuandengMonoNLHS.otf / YuandengMonoNLHS-Bold.otf |

- **NL** (No Ligatures): không có chữ ghép
- **HS** (Hidden Space): không hiển thị khoảng trắng toàn khổ

Trình đơn phông hiển thị 「源气等宽」 và 「源灯等宽」 trong môi trường tiếng Trung giản thể, còn ở môi trường khác là 「Yuanqi Mono」 và 「Yuandeng Mono」. Monaspace Argon là kiểu sans nhân văn (humanist); Monaspace Neon là kiểu sans tân grotesk (neo-grotesque).

## Cài đặt

Tải tệp zip từ [Releases](https://github.com/matthew-pot/Yuanqi-Mono/releases/latest) và dùng các tệp OTF bên trong.

- **macOS**: nhấp đúp vào tệp rồi bấm 「Cài đặt」 trong Font Book.
- **Windows**: nhấp chuột phải vào tệp và chọn 「Cài đặt cho mọi người dùng」.
- **Linux**: sao chép tệp vào `~/.local/share/fonts/` rồi chạy `fc-cache -f`.

## Thiết lập khuyến nghị cho terminal và trình soạn thảo

- **Coi ký tự có độ rộng không xác định là nửa khổ.** “ ” — … ○ × ① v.v. có tự dạng nửa khổ. Nếu coi là toàn khổ, bên phải chữ sẽ có khoảng hở và con trỏ bị lệch.
  - iTerm2: Settings → Profiles → Text, bỏ chọn 「Ambiguous characters are double-width」.
  - Vim: `set ambiwidth=single`
- **Chiều cao dòng.** Chiều cao dòng của phông bằng 1,448 lần cỡ chữ (giống phông nền). Ở chiều cao này, các đường kẻ khung nối liền giữa các dòng. Trong VS Code, đặt `"editor.lineHeight": 1.448`.
- **Khi đọc tiếng Khmer và tiếng Miến Điện, hãy đặt giãn dòng ít nhất 1,2 lần chiều cao dòng của phông.** Phụ âm chân của các chữ này tràn xuống dưới đáy dòng (xem 「Hạn chế đã biết」).
- **Dùng dấu câu toàn khổ cho văn xuôi tiếng Trung.** Bật cv96–cv98 ở nơi có thể đặt tính năng OpenType:
  - CSS: `font-feature-settings: "cv96", "cv97", "cv98";`
  - VS Code: `"editor.fontLigatures": "'cv96', 'cv97', 'cv98'"`
  - kitty: `font_features YuanqiMono +cv96 +cv97 +cv98` (Regular), `font_features YuanqiMono-Bold +cv96 +cv97 +cv98` (Bold)
  - WezTerm: `harfbuzz_features = { 'cv96', 'cv97', 'cv98' }`
- **Dùng phông dự phòng cho biểu tượng Nerd Fonts.** Phông này không có biểu tượng Nerd Fonts. Hãy đặt Symbols Nerd Font Mono hoặc phông tương tự làm phông dự phòng, ví dụ trong VS Code: `"editor.fontFamily": "'Yuanqi Mono', 'Symbols Nerd Font Mono'"`.

## Hạn chế đã biết

- **Dấu câu tiếng Trung mặc định là nửa khổ:** “ ” ‘ ’ — … ở nửa khổ nên trông chật trong văn xuôi tiếng Trung, và —— cùng …… tổng cộng chỉ chiếm hai ô. — và … là tự dạng Latinh nên nằm thấp hơn tự dạng tiếng Trung (ở giữa theo chiều dọc). Có thể chọn tự dạng toàn khổ theo GB/T 15834-2011 bằng cv96, cv97 và cv98. Lựa chọn này ưu tiên khớp với cách terminal tính độ rộng và giữ nguyên dấu ngoặc kép trong chuỗi tiếng Anh.
- **Dấu câu toàn khổ và terminal:** khi bật cv96–cv98, các ký tự này rộng hơn một ô so với cách terminal tính (một ô). Terminal và trình soạn thảo không cho đặt tính năng OpenType thì không chọn được tự dạng toàn khổ.
- **Độ cao của dấu chấm giữa:** · nằm ngang tầm tâm chữ Hán, nên trong văn bản Latinh (như l·l của tiếng Catalan) trông cao hơn so với chữ thường.
- **Tự dạng Đài Loan:** văn bản gắn thẻ tiếng Trung Đài Loan (zh-TW) được hiển thị bằng tự dạng Hồng Kông. Văn bản phồn thể không có thẻ ngôn ngữ được hiển thị bằng tự dạng chuẩn của Trung Quốc đại lục.
- **Vị trí dấu câu:** 。，、：；！？． nằm ở vị trí của Trung Quốc đại lục (dấu chấm và dấu phẩy ở góc dưới bên trái) với mọi thẻ ngôn ngữ, kể cả zh-HK và zh-TW, như phông nền. Vì vậy văn bản trộn giản thể và phồn thể không bao giờ có dấu câu chỗ ở giữa chỗ ở góc dưới. Nếu cần dấu câu ở giữa như thói quen ở Hồng Kông và Đài Loan, hãy thêm bộ chọn biến thể U+FE01 sau dấu câu (chuỗi biến thể chuẩn hóa, dùng được cho 8 ký tự trên; U+FE00 cho dạng góc dưới bên trái).
- **Không có IVS cho tiếng Nhật:** phông nền SC không có IVS cho dị thể chữ Nhật (Adobe-Japan1, Hanyo-Denshi). Nếu chủ yếu dùng tiếng Nhật, hãy dùng [Genspace](https://github.com/matthew-pot/Genspace-font).
- **Chữ Đông Nam Á và terminal:** chữ Khmer và Myanmar cho chữ rộng chiếm hai ô và phụ âm chân chiếm 0 ô, nên không khớp với cách terminal tính độ rộng. Terminal không hỗ trợ sắp xếp lại tự dạng thì không phông nào hiển thị đúng các chữ này. Chúng dành cho trình soạn thảo và terminal hỗ trợ dàn chữ phức tạp. Chữ Thái và chữ Lào khớp với cách terminal tính.
- **Khoảng cách và hình dạng chữ Đông Nam Á:** để vừa lưới, khoảng cách chữ rộng hơn phông gốc, và một số chữ rộng bị nén ngang (Bold nén nhiều hơn). Âm tiết Khmer và Myanmar thì chặt bên trong, còn khoảng trống giữa các âm tiết không đều và có thể vượt quá một ô. Đây không phải là phông thay thế cho phông văn bản.
- **Đáy dòng:** phụ âm chân của chữ Khmer và Myanmar tràn xuống dưới đáy dòng (khoảng 170 đơn vị ở từ thông dụng, tối đa khoảng 300, trên 1000 đơn vị). Với giãn dòng 1,0 chúng có thể đè lên dòng sau, và các ứng dụng cắt theo dòng dễ làm mất phần này.
- **Chữ viết không có trong phông:** Devanagari, Tamil, Ả Rập (kể cả Jawi), Tây Tạng, Mông Cổ và các chữ khác không có trong phông, sẽ được hiển thị bằng phông dự phòng của hệ điều hành.
- **GB 18030:** phông nền có 20.976 trong 20.992 chữ Hán thống nhất CJK (U+4E00–9FFF), 6.582 trong 6.592 chữ của Extension A (U+3400–4DBF), và 2.365 chữ ở mặt phẳng 2 trở lên. Chưa kiểm tra và không khẳng định sự phù hợp với GB 18030-2022.
- Texture Healing chỉ áp dụng cho chữ cái ASCII, các chữ có dấu thường gặp trong tiếng Anh và một số ký hiệu, chữ số. Phông không có ss06 và các tự dạng thay thế cv của Monaspace.
- Một số ký hiệu chỉ có trong Monaspace và các biểu tượng Nerd Fonts không có trong phông, sẽ được hiển thị bằng phông dự phòng.
- Khoảng trắng độ rộng 0, BOM và ký tự điều khiển hướng viết thường không hiển thị. Việc phòng chống tấn công lợi dụng chúng (Trojan Source) được để cho thiết lập của trình soạn thảo.
- Một số chữ Latinh có dấu bên dưới (Ģ ķ ļ ņ ŗ ș ț, v.v.) tràn xuống dưới đáy dòng một chút (tối đa khoảng 28 đơn vị; ỵ trong 源灯等宽 khoảng 85 đơn vị).
- Trên macOS, phông dạng CFF (.otf) không được coi là đơn cách dù mọi độ rộng đều bằng nhau, nên có thể không xuất hiện trong danh sách chỉ hiện phông đơn cách. Bạn vẫn dùng được bằng cách gõ tên phông.
- Chưa kiểm tra cách hiển thị trên Windows.
- Không có chữ nghiêng; chữ nghiêng do hệ điều hành hoặc terminal nghiêng một cách máy móc. Đây là phông tĩnh, chỉ có Regular và Bold.

## Dựng phông

`scripts/build_all.sh` dựng 16 tệp và chạy kiểm tra chất lượng (25 mục). Mọi phông nguồn đều lấy từ GitHub; nguồn, phiên bản và sha256 được ghi trong `sources/SOURCES.txt`. Hãy đặt phông nguồn vào `sources/` (hoặc chỉ đến bằng biến môi trường `SOURCES_DIR`). Cần Python 3.13 với fontTools 4.68.0, skia-pathops, cffsubr, afdko (otfautohint), opentype-sanitizer và uharfbuzz. Chọn Python bằng `PY=/path/to/python scripts/build_all.sh`.

## Giấy phép và lời cảm ơn

Tác giả: Matthew (matthew-pot). Kho mã: https://github.com/matthew-pot/Yuanqi-Mono

SIL Open Font License 1.1. Toàn văn và thông báo bản quyền của từng phông nguồn có trong [OFL.txt](OFL.txt); danh sách thay đổi chi tiết có trong [FONTLOG.txt](FONTLOG.txt).

源气等宽 và 源灯等宽 được làm từ các phông sau. Xin chân thành cảm ơn các tác giả.

- [Noto Sans Mono CJK SC](https://github.com/notofonts/noto-cjk) (Adobe, Google) 2.004
- [Monaspace](https://github.com/githubnext/monaspace) Argon, Neon (GitHub Next) 1.400
- [Noto Sans Thai, Lao, Khmer, Myanmar](https://github.com/notofonts) (The Noto Project Authors): chữ viết Đông Nam Á
- [UDEV Gothic](https://github.com/yuru7/udev-gothic) (Yuko OTAWARA) 2.2.0: tự dạng khoảng trắng toàn khổ
- [Noto Sans Mono, Noto Sans Bengali](https://github.com/notofonts) (The Noto Project Authors): ký hiệu tiền tệ ₨ ₭ ₼ ₾ ৳

Noto là nhãn hiệu của Google LLC. Monaspace là Tên phông dành riêng (Reserved Font Name) của GitHub, UDEV Gothic là Tên phông dành riêng của Yuko OTAWARA; phông này không dùng các tên đó.

源气等宽 và 源灯等宽 là dự án cá nhân độc lập, không liên quan, không được chứng thực và không hợp tác với bất kỳ công ty, tổ chức hay dự án nào trùng tên.
