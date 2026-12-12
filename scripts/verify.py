#!/usr/bin/env python3
"""源气等宽・源灯等宽 品質検証（仕様書 8 節。Genspace 2.000 の 18 項目を読み替え、6 項目を追加）

使い方: fpython verify.py FONT.otf [...]
各フォントについて検証し、結果を FONT.verify.json と標準出力に書く。1つでも不合格なら終了コード 1。
"""
import io
import json
import os
import sys
import unicodedata as ud
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uharfbuzz as hb  # noqa: E402
import ots  # noqa: E402
import pathops  # noqa: E402
from fontTools.pens.areaPen import AreaPen  # noqa: E402
from fontTools.pens.boundsPen import BoundsPen  # noqa: E402
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen  # noqa: E402
from fontTools.pens.transformPen import TransformPen  # noqa: E402
from fontTools.ttLib import TTFont  # noqa: E402
from fontTools.varLib import instancer  # noqa: E402

# 移植元のフォントは、リポジトリの sources/ か、その1つ上の sources/ に置く。SOURCES_DIR でも指定できる
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = HERE if os.path.isdir(os.path.join(HERE, 'sources', 'noto-cjk-sc')) else os.path.dirname(HERE)
SRC = os.environ.get('SOURCES_DIR') or os.path.join(ROOT, 'sources')
NOTO = os.path.join(SRC, 'noto-cjk-sc', 'NotoSansMonoCJKsc-{w}.otf')
REPO_URL = 'https://github.com/matthew-pot/Yuanqi-Mono'
MONA = {
    'argon': os.path.join(SRC, 'monaspace', 'Variable Fonts', 'Monaspace Argon', 'Monaspace Argon Var.ttf'),
    'neon': os.path.join(SRC, 'monaspace', 'Variable Fonts', 'Monaspace Neon', 'Monaspace Neon Var.ttf'),
}
MSCALE = 500 / 1240

_cache = {}


def load_base(weight):
    if weight not in _cache:
        f = TTFont(NOTO.format(w=weight))
        _cache[weight] = f
    return _cache[weight]


def load_mona(family, weight):
    k = (family, weight)
    if k not in _cache:
        vf = TTFont(MONA[family])
        inst = instancer.instantiateVariableFont(vf, {'wght': 700 if weight == 'Bold' else 400, 'wdth': 100, 'slnt': 0})
        b = io.BytesIO()
        inst.save(b)
        _cache[k] = TTFont(io.BytesIO(b.getvalue()))
    return _cache[k]


def rec(gs, g):
    r = RecordingPen()
    gs[g].draw(r)
    return r.value


def area_of(gs, g, decompose=False):
    if decompose:
        r = DecomposingRecordingPen(gs)
        gs[g].draw(r)
        p = pathops.Path()
        r.replay(p.getPen())
        p.simplify(fix_winding=True)
        return abs(p.area)
    p = pathops.Path()
    gs[g].draw(p.getPen())
    p.simplify(fix_winding=True)
    return abs(p.area)


def same_outline(gs1, g1, gs2, g2, dx):
    r1 = RecordingPen()
    gs1[g1].draw(r1)
    r2 = RecordingPen()
    gs2[g2].draw(TransformPen(r2, (1, 0, 0, 1, dx, 0)))
    def norm(v):
        return [(o, tuple((round(x), round(y)) for x, y in a)) for o, a in v]
    return norm(r1.value) == norm(r2.value)


def bounds(gs, g):
    bp = BoundsPen(gs)
    gs[g].draw(bp)
    return bp.bounds


def shape(path_or_blob, text, lang=None, features=None, direction=None, script=None):
    face = hb.Face(path_or_blob)
    font = hb.Font(face)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    if lang:
        buf.language = lang
    if script:
        buf.script = script
    if direction:
        buf.direction = direction
    hb.shape(font, buf, features or {})
    return [(i.codepoint, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def is_hangul_jamo(u):
    return 0x1100 <= u <= 0x11FF or 0xA960 <= u <= 0xA97F or 0xD7B0 <= u <= 0xD7FF


def verify(path):
    res = {}
    rep_path = path.replace('.otf', '.build.json')
    report = json.load(open(rep_path)) if os.path.exists(rep_path) else {}
    f = TTFont(path)
    ps = f['name'].getDebugName(6)
    family = 'neon' if ps.startswith('Yuandeng') else 'argon'
    weight = 'Bold' if ps.endswith('-Bold') else 'Regular'
    nl = 'NL' in ps.replace('-Bold', '')[len('YuandengMono' if family == 'neon' else 'YuanqiMono'):]
    hs = ps.replace('-Bold', '').endswith('HS')
    base = load_base(weight)
    mona = load_mona(family, weight)
    gs = f.getGlyphSet()
    bgs = base.getGlyphSet()
    cmap = f.getBestCmap()
    bcmap = base.getBestCmap()
    hm = f['hmtx'].metrics
    vm = f['vmtx'].metrics
    bhm = base['hmtx'].metrics
    bvm = base['vmtx'].metrics
    blob = hb.Blob.from_file_path(path)
    bblob = hb.Blob.from_file_path(NOTO.format(w=weight))
    order = f.getGlyphOrder()
    border = base.getGlyphOrder()
    mcmap = mona.getBestCmap()
    mgs = mona.getGlyphSet()
    td = f['CFF '].cff.topDictIndex[0]
    fd_names = [fd.FontName.split('-')[-1] for fd in td.FDArray]
    fd_latin = fd_names.index('Latin')
    gidmap = f.getReverseGlyphMap()
    latin_fd = {g for g in order if td.FDSelect[gidmap[g]] == fd_latin}
    sea_fd_ids = {i for i, n_ in enumerate(fd_names) if n_ in ('Thai', 'Lao', 'Khmer', 'Myanmar')}
    sea_fd = {g for g in order if td.FDSelect[gidmap[g]] in sea_fd_ids}

    # 1 構造チェック
    try:
        r = ots.sanitize(path, os.devnull, capture_output=True)
        ok = r.returncode == 0
        msg = (r.stderr or b'').decode('utf-8', 'replace').strip()[-300:]
    except Exception as e:  # noqa: BLE001
        ok, msg = False, repr(e)
    res['01_structure_OTS'] = {'pass': ok, 'detail': msg or 'OK'}

    # 2 グリフ数
    n = len(order)
    res['02_glyph_count'] = {'pass': n <= 65535, 'detail': '%d（余り %d）' % (n, 65535 - n)}

    # 3 土台の字の同一性：Monaspace 由来でも、幅を直した字でもない字
    same = diff = 0
    bad = []
    for u, bg in bcmap.items():
        g = cmap.get(u)
        if g is None or g in latin_fd or u in mcmap:
            continue
        if u == 0x3000:
            continue
        if hm[g][0] != bhm[bg][0]:
            continue   # 字幅を直した字（ハングル・拡張注音など。11 で別に確認）
        if (rec(gs, g) == rec(bgs, bg) and vm[g][0] == bvm[bg][0]
                and f['VORG'].VOriginRecords.get(g, 880) == base['VORG'].VOriginRecords.get(bg, 880)):
            same += 1
        else:
            diff += 1
            bad.append('U+%04X' % u)
    # 字幅を直した字は、輪郭が横にずれただけであることを確かめる
    shifted_ok = shifted_bad = 0
    for u, bg in bcmap.items():
        g = cmap.get(u)
        if g is None or g in latin_fd or u in mcmap or hm[g][0] == bhm[bg][0]:
            continue
        dx = (hm[g][1] - bhm[bg][1])
        r1 = RecordingPen()
        gs[g].draw(r1)
        r2 = RecordingPen()
        bgs[bg].draw(TransformPen(r2, (1, 0, 0, 1, dx, 0)))
        if [(o, tuple((round(x), round(y)) for x, y in a)) for o, a in r1.value] == \
           [(o, tuple((round(x), round(y)) for x, y in a)) for o, a in r2.value]:
            shifted_ok += 1
        else:
            shifted_bad += 1
    res['03_base_identity'] = {'pass': diff == 0 and shifted_bad == 0,
                               'detail': '一致 %d字、不一致 %d字 %s／字幅だけ直した字 %d字（輪郭のずれ違反 %d）' % (
                                   same, diff, bad[:10], shifted_ok, shifted_bad)}

    # 4 地域別字形
    t = base['GSUB'].table
    locl_inputs = set()
    for fr in t.FeatureList.FeatureRecord:
        if fr.FeatureTag == 'locl':
            for li in fr.Feature.LookupListIndex:
                for st in t.LookupList.Lookup[li].SubTable:
                    st = getattr(st, 'ExtSubTable', st)
                    if hasattr(st, 'mapping'):
                        locl_inputs |= set(st.mapping)
    brev = {}
    for u, g in bcmap.items():
        brev.setdefault(g, u)
    chars = sorted(brev[g] for g in locl_inputs if g in brev)
    chars = [u for u in chars if cmap.get(u) and cmap[u] not in latin_fd and u not in mcmap]
    text = ''.join(chr(u) for u in chars)
    loc_bad = []
    hfont = hb.Font(hb.Face(blob))
    bfont = hb.Font(hb.Face(bblob))
    # 台湾の指定（zh-TW・zh-Hant）は、土台の香港の字形になる（仕様書 4.2）
    langs = ((None, None), ('zh-Hans', 'zh-Hans'), ('ja', 'ja'), ('ko', 'ko'), ('zh-HK', 'zh-HK'),
             ('zh-TW', 'zh-HK'), ('zh-Hant', 'zh-HK'))
    for lang, ref in langs:
        for u in chars:
            a = shape(blob, chr(u), lang)
            b = shape(bblob, chr(u), ref)
            ga = order[a[0][0]]
            gb = border[b[0][0]]
            if not same_outline(gs, ga, bgs, gb, hm[ga][1] - bhm[gb][1]):
                loc_bad.append('%s U+%04X' % (lang, u))
    res['04_locl'] = {'pass': not loc_bad, 'detail': '%d字 × %d通り（指定なし・簡体字・日本・韓国・香港・台湾→香港 2種）、不一致 %d %s' % (
        len(chars), len(langs), len(loc_bad), loc_bad[:10])}

    # 5 移植した字の字形（面積の差）
    worst = 0
    worst_u = None
    cnt = 0
    for u, mg in mcmap.items():
        g = cmap.get(u)
        if g is None or g not in latin_fd or u == 0xB7:
            continue   # · は土台の点を移した字形（仕様書 4.5。24 で確認）
        if 0x2500 <= u <= 0x259F or 0xE0A0 <= u <= 0xE0D7 or 0x1FB00 <= u <= 0x1FBEF:
            continue   # 縦に伸縮した字は 12 で確認
        am = area_of(mgs, mg, True) * MSCALE * MSCALE
        fs = report.get('fit_scale', {}).get('U+%04X' % u)
        if fs:
            am *= fs[0] * fs[1]    # 升に収めるために縮めた字は、その倍率を見込む
        ag = area_of(gs, g)
        if am < 1:
            continue
        d = abs(ag - am) / am
        cnt += 1
        if d > worst:
            worst, worst_u = d, u
    res['05_ported_shapes'] = {'pass': worst <= 0.015,
                               'detail': '%d字、最大の差 %.2f%%（U+%04X）' % (cnt, worst * 100, worst_u or 0)}

    # 6 字幅
    wc = Counter(w for w, _ in hm.values())
    mism = []
    for u, g in cmap.items():
        w = hm[g][0]
        e = ud.east_asian_width(chr(u))
        if ud.category(chr(u)) in ('Mn', 'Me') and w == 0:
            continue
        if is_hangul_jamo(u) and w == 1000:
            continue   # 仕様書 4.1：ハングル字母は 1000
        if g in sea_fd or u in (0x200B, 0x200C, 0x200D, 0x25CC) and g not in latin_fd and w in (0, 500):
            continue   # 東南アジアの文字は升目の規則（5.2）で決まる。21〜23 で確認
        want = 1000 if e in 'WF' else 500
        if w != want:
            mism.append('U+%04X(%s,%d)' % (u, e, w))
    cv98_full = set(report.get('dash_full', {}).values())
    odd = {w: c for w, c in wc.items() if w not in (0, 500, 1000, 1500)}
    for g, (w, _) in hm.items():
        if w in (2000, 3000) and g in cv98_full:
            odd.pop(w, None)     # cv98 で使う全角の破折号をまとめた字形
    res['06_widths'] = {'pass': not mism and not odd,
                        'detail': '字幅の分布 %s、規則違反 %d %s' % (dict(wc), len(mism), mism[:15])}

    # 7 曖昧幅
    amb = [u for u in cmap if ud.east_asian_width(chr(u)) == 'A']
    amb_bad = [u for u in amb if hm[cmap[u]][0] not in (500, 0)]
    res['07_ambiguous'] = {'pass': not amb_bad,
                           'detail': '曖昧幅 %d字、半角でないもの %d %s' % (len(amb), len(amb_bad), ['U+%04X' % u for u in amb_bad[:10]])}

    # 8 IVS
    def uvs(font):
        for st in font['cmap'].tables:
            if st.format == 14:
                return {(sel, u): g for sel, lst in st.uvsDict.items() for u, g in lst}
        return None
    nu, bu = uvs(f), uvs(base)
    if nu is None:
        res['08_ivs'] = {'pass': False, 'detail': '対応表がない'}
    else:
        # 組の集合が同じで、各組の字形が土台と同じ輪郭・字幅であること（重複統合で名前は変わりうる）
        keys_ok = set(nu) == set(bu)
        shape_bad = [k for k, v in nu.items()
                     if (v is None) != (bu[k] is None)
                     or (v is not None and (rec(gs, v) != rec(bgs, bu[k]) or hm[v][0] != bhm[bu[k]][0]))] if keys_ok else []
        ok = keys_ok and not shape_bad
        res['08_ivs'] = {'pass': ok, 'detail': '%d組（土台 %d）、字形の不一致 %d' % (len(nu), len(bu), len(shape_bad))}

    # 9 Texture Healing と合字
    def gnames(text, feats=None):
        return [order[x[0]] for x in shape(blob, text, 'en', feats)]
    heal_test = gnames('mill imim Willi')
    plain = [cmap[ord(c)] for c in 'mill imim Willi']
    healed = heal_test != plain
    # Texture Healing が入っていない字（r や n）は変わらないこと
    others = 'rnrnr nnn rrr unununu horn'
    non_heal = gnames(others) == [cmap[ord(c)] for c in others]
    lig_test = gnames('a != b -> c')
    lig_plain = [cmap[ord(c)] for c in 'a != b -> c']
    has_lig = lig_test != lig_plain
    ok = healed and non_heal and (has_lig == (not nl))
    res['09_healing_ligatures'] = {'pass': ok, 'detail': 'Healing %s、対象外の字は不変 %s、合字 %s（%s 版）' % (
        healed, non_heal, has_lig, 'NL' if nl else '合字あり')}

    # 10 ベトナム語：分解形と合成済みの形が同じ位置に来る
    def ink(text):
        out = []
        x = 0
        for gid, xa, ya, xo, yo in shape(blob, text, 'vi'):
            name = order[gid]
            b = bounds(gs, name)
            if b:
                out.append((round(b[0] + x + xo), round(b[1] + yo), round(b[2] + x + xo), round(b[3] + yo)))
            x += xa
        return out

    def ink_area(text):
        p = pathops.Path()
        x = 0
        for gid, xa, ya, xo, yo in shape(blob, text, 'vi'):
            name = order[gid]
            rp = RecordingPen()
            gs[name].draw(TransformPen(rp, (1, 0, 0, 1, x + xo, yo)))
            q = pathops.Path()
            rp.replay(q.getPen())
            p = pathops.op(p, q, pathops.PathOp.UNION)
            x += xa
        return p
    vi_bad = []
    vi_words = 'ấầẩẫậắằẳẵặếềểễệốồổỗộớờởỡợứừửữựẤẦẨẪẬẮẰẲẴẶẾỀỂỄỆỐỒỔỖỘỚỜỞỠỢỨỪỬỮỰ'
    for ch in vi_words:
        nfd = ud.normalize('NFD', ch)
        a, b = ink_area(ch), ink_area(nfd)
        diff_p = pathops.op(a, b, pathops.PathOp.XOR)
        tot = max(abs(a.area), 1)
        if abs(diff_p.area) / tot > 0.02:
            vi_bad.append('%s(%.0f%%)' % (ch, abs(diff_p.area) / tot * 100))
    # 記号が重ならないこと（分解形で、記号どうしの外接矩形が重ならない）
    overlap = []
    for ch in vi_words:
        nfd = ud.normalize('NFD', ch)
        boxes = ink(nfd)[1:]
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                A, B = boxes[i], boxes[j]
                if A[0] < B[2] - 5 and B[0] < A[2] - 5 and A[1] < B[3] - 5 and B[1] < A[3] - 5:
                    overlap.append(ch)
    res['10_vietnamese'] = {'pass': not vi_bad and not overlap,
                            'detail': '%d字、位置の不一致 %s、記号の重なり %s' % (len(vi_words), vi_bad[:10], sorted(set(overlap))[:10])}

    # 11 縦書き
    vt = shape(blob, '「あ」…ー', 'ja', direction='ttb')
    bt = shape(bblob, '「あ」…ー', 'ja', direction='ttb')
    names_v = [order[x[0]] for x in vt]
    names_b = [border[x[0]] for x in bt]
    adv_ok = all(x[2] == -1000 for x in vt)
    same_v = all(same_outline(gs, a_, bgs, b_, 0) for a_, b_ in zip(names_v, names_b)) and len(names_v) == len(names_b)
    res['11_vertical'] = {'pass': adv_ok and same_v,
                          'detail': '縦書きの字形 %s（土台と同じ %s）、字送り %s' % (names_v, same_v, [x[2] for x in vt])}

    # 12 ターミナル：罫線とブロック要素
    tb = []
    for u in list(range(0x2500, 0x25A0)) + list(range(0xE0B0, 0xE0B4)):
        g = cmap.get(u)
        if not g:
            continue
        b = bounds(gs, g)
        if not b:
            continue
        tb.append((u, b))
    full_h = [u for u, b in tb if u in (0x2502, 0x253C, 0x2588, 0x2551, 0xE0B0)]
    vbad = [('U+%04X' % u, b) for u, b in tb if u in full_h and (round(b[1]) != -288 or round(b[3]) != 1160)]
    hbad = [('U+%04X' % u, b) for u, b in tb if u in (0x2500, 0x253C, 0x2550, 0x2588)
            and not (-5 <= b[0] <= 0 and 500 <= b[2] <= 505)]
    res['12_terminal'] = {'pass': not vbad and not hbad,
                          'detail': '罫線 %d字、縦の範囲の違反 %s、左右の端の違反 %s。Nerd Fonts は収録しない（代替フォント）' % (
                              len(tb), vbad[:5], hbad[:5])}

    # 13 全角空白
    g3 = cmap.get(0x3000)
    b3 = bounds(gs, g3)
    ok = (b3 is not None) == (not hs) and hm[g3][0] == 1000
    res['13_ideographic_space'] = {'pass': ok, 'detail': '%s版、字形の外接矩形 %s' % ('可視化なし' if hs else '可視化あり', b3)}

    # 14 名前と等幅の印
    nmt = f['name']
    os2 = f['OS/2']
    exp_bold = weight == 'Bold'
    checks = {
        'isFixedPitch': f['post'].isFixedPitch == 1,
        'bProportion': os2.panose.bProportion == 9,
        'xAvgCharWidth': os2.xAvgCharWidth == 500,
        'achVendID': os2.achVendID not in ('GOOG', '') and len(os2.achVendID) == 4,
        'usWeightClass': os2.usWeightClass == (700 if exp_bold else 400),
        'fsSelection': bool(os2.fsSelection & 0x20) == exp_bold and bool(os2.fsSelection & 0x40) == (not exp_bold),
        'macStyle': bool(f['head'].macStyle & 1) == exp_bold,
        'nameID2': nmt.getDebugName(2) == ('Bold' if exp_bold else 'Regular'),
        'nameID7_empty': nmt.getName(7, 3, 1, 0x409) is None,
        'nameID13': 'Open Font License' in (nmt.getDebugName(13) or ''),
        'nameID0_author': (nmt.getDebugName(0) or '').startswith('Copyright 2026 Matthew (matthew-pot) ' + REPO_URL),
        'nameID0_sea': all(('Noto Sans %s:' % x) in (nmt.getDebugName(0) or '') for x in ('Thai', 'Lao', 'Khmer', 'Myanmar')),
        'nameID1_zh': (nmt.getName(1, 3, 1, 0x0804) is not None
                       and str(nmt.getName(1, 3, 1, 0x0804)).startswith('源气等宽' if family == 'argon' else '源灯等宽')),
        'nameID4_zh': nmt.getName(4, 3, 1, 0x0804) is not None,
        'nameID8_9': nmt.getDebugName(8) == nmt.getDebugName(9) == 'Matthew (matthew-pot)',
        'nameID11': nmt.getDebugName(11) == REPO_URL,
        'version': nmt.getDebugName(5) == 'Version 1.000' and abs(f['head'].fontRevision - 1.0) < 1e-6,
        'nameID12': nmt.getDebugName(12) == 'https://github.com/matthew-pot',
        'nameID14': nmt.getDebugName(14) == 'https://openfontlicense.org',
        'no_reserved_names': not any(w in ' '.join(nmt.getDebugName(i) or '' for i in (1, 4, 6)) for w in
                                     ('Monaspace', 'Argon', 'Neon', 'Xenon', 'Radon', 'Krypton', 'UDEV', 'Noto')),
        'filename': os.path.basename(path) == nmt.getDebugName(6) + '.otf',
        'unicodeRange': not ({16} & os2.getUnicodeRanges()) and {24, 25, 74, 80} <= os2.getUnicodeRanges(),
        'codePage_thai': bool(os2.ulCodePageRange1 & (1 << 16)) and bool(os2.ulCodePageRange1 & (1 << 18)),
    }
    res['14_names_flags'] = {'pass': all(checks.values()),
                             'detail': '名前 %s／%s／%s／%s、不合格 %s' % (
                                 nmt.getDebugName(1), nmt.getDebugName(2), nmt.getDebugName(4), nmt.getDebugName(6),
                                 [k for k, v in checks.items() if not v])}
    # 15 結合記号：合成済みの字がない組み合わせでも、記号が前の字の升の上に来る
    def placed(fontblob, text, lang=None):
        out = []
        x = 0
        for gid, xa, ya, xo, yo in shape(fontblob, text, lang):
            out.append((gid, x + xo, yo))
            x += xa
        return out
    mark_bad = []
    mark_n = 0
    for u in sorted(cmap):
        g = cmap[u]
        if ud.category(chr(u)) != 'Mn' or g not in latin_fd:
            continue
        for basech in 'xM':
            r = placed(blob, basech + chr(u))
            if len(r) != 2:
                continue
            gid, x, y = r[1]
            b = bounds(gs, order[gid])
            if not b:
                continue
            mark_n += 1
            c = x + (b[0] + b[2]) / 2
            if not (60 <= c <= 440):
                mark_bad.append('%s+U+%04X(%d)' % (basech, u, c))
    # 注音符号の声調記号は、土台と同じ字形・同じ位置
    bopo_bad = []
    for txt in ('ㄚ̀', 'ㄚ́', 'ㄚ̌', 'ㄨ̇', 'ㄓ́', 'ㄚ̇́'):
        r1, r2 = placed(blob, txt), placed(bblob, txt)
        if len(r1) != len(r2) or any(
                (round(a[1]), round(a[2])) != (round(b_[1]), round(b_[2]))
                or not same_outline(gs, order[a[0]], bgs, border[b_[0]], 0) for a, b_ in zip(r1, r2)):
            bopo_bad.append(txt)
    res['15_combining_marks'] = {'pass': not mark_bad and not bopo_bad and mark_n > 0,
                                 'detail': '%d組、升から外れる記号 %s／注音符号の声調記号の不一致 %s' % (
                                     mark_n, mark_bad[:10], bopo_bad)}

    # 16 升からのはみ出し：文字に割り当てた移植字は、升の左右 10 単位以内に収まる
    over = []
    for u, g in cmap.items():
        if g not in latin_fd or hm[g][0] == 0:
            continue
        if 0x2500 <= u <= 0x259F or 0xE0A0 <= u <= 0xE0D7 or 0x1FB00 <= u <= 0x1FBEF:
            continue
        b = bounds(gs, g)
        if b and (b[0] < -10.5 or b[2] > hm[g][0] + 10.5):
            over.append('U+%04X(%d..%d)' % (u, b[0], b[2]))
    res['16_overhang'] = {'pass': not over, 'detail': 'はみ出す字 %d %s' % (len(over), over[:10])}

    # 17 ピンイン：Monaspace の字形で作った字と、記号を重ねる字の合成
    py_bad = []
    for ch in 'ǎǐǒǔǖǘǚǜǍǏǑǓǕǗǙǛǸǹḾḿ':
        g = cmap.get(ord(ch))
        if g is None or g not in latin_fd or hm[g][0] != 500:
            py_bad.append(ch)
    for seq in ('ê̄', 'ê̌', 'Ê̄', 'Ê̌'):
        r = placed(blob, seq)
        if len(r) != 1 or order[r[0][0]] not in latin_fd:
            py_bad.append(seq)
    # 点のない i で作っていること（ǐ の輪郭の数は ı + 記号）
    if cmap.get(0x1D0) and cmap.get(0x131):
        n_i = len([1 for op, _ in rec(gs, cmap[0x1D0]) if op == 'closePath'])
        n_dotless = len([1 for op, _ in rec(gs, cmap[0x131]) if op == 'closePath'])
        if n_i != n_dotless + 1:
            py_bad.append('ǐ の点')
    res['17_pinyin'] = {'pass': not py_bad, 'detail': '不合格 %s' % py_bad}

    # 18 私用領域：Monaspace の内部用の字形（U+E120〜E13F）を入れない
    pua = [u for u in cmap if 0xE120 <= u <= 0xE13F]
    res['18_no_internal_pua'] = {'pass': not pua, 'detail': '残っている字 %s' % ['U+%04X' % u for u in pua]}

    # 19〜23 東南アジアの文字
    res.update(verify_sea(path, f, report, weight, blob, cmap, hm, gs, order, latin_fd))

    # 24 中国語の約物
    res['24_chinese_punctuation'] = verify_cp(f, report, blob, bblob, cmap, hm, gs, bgs, order, border, bhm)
    res['25_weight_consistency'] = verify_weights(path, report, cmap, hm)

    # 参考：ヒンティング
    hinted = 0
    for g in latin_fd:
        c = td.CharStrings[g]
        c.decompile()
        if any(isinstance(x, str) and 'stem' in x for x in c.program):
            hinted += 1
    sea_hinted = 0
    for g in sea_fd:
        c = td.CharStrings[g]
        c.decompile()
        if any(isinstance(x, str) and 'stem' in x for x in c.program):
            sea_hinted += 1
    res['info_hinting'] = {'pass': True, 'detail': '移植した欧文の FD %d字のうちヒントあり %d字／東南アジアの FD %d字のうちヒントあり %d字' % (
        len(latin_fd), hinted, len(sea_fd), sea_hinted)}
    res['info_build'] = {'pass': True, 'detail': report}
    return res


_hbfonts = {}


def hb_font(path):
    if path not in _hbfonts:
        _hbfonts[path] = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
    return _hbfonts[path]


def shape_full(path, text, features=None, lang=None, direction=None):
    """(gid, cluster, x_advance, y_advance, x_offset, y_offset)。cluster は text の何文字目か"""
    buf = hb.Buffer()
    buf.add_codepoints([ord(c) for c in text])
    buf.guess_segment_properties()
    if lang:
        buf.language = lang
    if direction:
        buf.direction = direction
    hb.shape(hb_font(path), buf, features or {})
    return [(i.codepoint, i.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


SEA_SCRIPTS = (('thai', 'Thai'), ('lao', 'Lao'), ('khmer', 'Khmer'), ('myanmar', 'Myanmar'))
ZW = (0x200B, 0x200C, 0x200D)
POS_TOL = 2
SEA_TOP, SEA_BOTTOM_COMMON, SEA_BOTTOM_ALL = 1160, -470, -600


def verify_sea(path, f, report, weight, blob, cmap, hm, gs, order, latin_fd):
    import sea_words
    res = {}
    srep = report.get('sea')
    if not srep:
        for k in ('19_sea_shaping', '20_sea_cluster_widths', '21_sea_vertical_extent', '22_dotted_circle',
                  '23_invisible_chars'):
            res[k] = {'pass': False, 'detail': 'build.json に東南アジアの文字の記録がない'}
        return res
    bcache = {}

    def gb(gs_, name):
        k = (id(gs_), name)
        if k not in bcache:
            bcache[k] = bounds(gs_, name)
        return bcache[k]

    seq_bad, pos_bad, width_bad, ext_bad = [], [], [], []
    n_words = {}
    n_pos = 0
    n_pen = [0]
    n_att = [0, 0]   # 隣の字に寄せる字形：隣の字との位置関係を確かめた数、文脈が決まらず確かめなかった数
    ext = {}
    dotted_bad = []
    n_dotted = 0
    dotted = cmap.get(0x25CC)
    for key, nm_ in SEA_SCRIPTS:
        spath = os.path.join(SRC, 'noto-sea', 'NotoSans%s-ExtraCondensed%s.otf' % (nm_, 'Bold' if weight == 'Bold' else ''))
        sf = TTFont(spath)
        sorder = sf.getGlyphOrder()
        sgs = sf.getGlyphSet()
        shm = sf['hmtx'].metrics
        smap = srep[key]['map']
        att = srep[key].get('attach', {})
        scls = sf['GDEF'].table.GlyphClassDef.classDefs if 'GDEF' in sf else {}
        scm = sf.getBestCmap()
        s_hidden = {scm.get(u) for u in (0x20,) + ZW} - {None}
        o_hidden = {cmap.get(u) for u in (0x20,) + ZW} - {None}
        # 移植元の結合記号のアンカー（字形ごと）
        s_anchor = {}
        for lk in sf['GPOS'].table.LookupList.Lookup:
            for st in lk.SubTable:
                st = getattr(st, 'ExtSubTable', st)
                if st.LookupType in (4, 5):
                    cov, arr = st.MarkCoverage.glyphs, st.MarkArray.MarkRecord
                elif st.LookupType == 6:
                    cov, arr = st.Mark1Coverage.glyphs, st.Mark1Array.MarkRecord
                else:
                    continue
                for g_, r_ in zip(cov, arr):
                    s_anchor.setdefault(g_, set()).add((r_.MarkAnchor.XCoordinate, r_.MarkAnchor.YCoordinate))
        common, gen = sea_words.words(key)
        n_words[key] = len(common) + len(gen)
        lo_c, lo_a, hi_a = 0, 0, 0

        def compare(text, label):
            nonlocal n_pos
            s_ = shape_full(spath, text)
            o_ = shape_full(path, text)
            # 見えない文字（描画エンジンが隠す字）は並びの比較から外す。その前後の字は「隣の字」を持たない
            brk_b, brk_a, h_ = [], [], False
            for x in s_:
                if sorder[x[0]] in s_hidden:
                    h_ = True
                    if brk_a:
                        brk_a[-1] = True
                else:
                    brk_b.append(h_)
                    brk_a.append(False)
                    h_ = False
            s_ = [x for x in s_ if sorder[x[0]] not in s_hidden]
            o_f = [x for x in o_ if order[x[0]] not in o_hidden]
            sn = [smap.get(sorder[x[0]], [None])[0] for x in s_]
            on = [order[x[0]] for x in o_f]
            if sn != on:
                seq_bad.append('%s「%s」' % (label, text))
                return o_
            # 位置
            def origins(sh):
                out, x = [], 0
                for g_, c_, xa, ya, xo, yo in sh:
                    out.append((x + xo, yo))
                    x += xa
                return out
            so, oo = origins(s_), origins(o_f)
            # 升目を取る字形。移植元で送り幅があっても、字幅 0 にした空きの字形（sp*）は数えない
            spacing = [shm[sorder[x[0]]][0] > 0 and hm[smap[sorder[x[0]]][0]][0] > 0 for x in s_]
            # 輪郭も字幅もなく結合記号でもない字形（目印や空き）は、文脈の中で読み飛ばされない。
            # 前の字に寄せる字形の直前に1つある場合だけ、補正が働く
            zf = [not spacing[j_] and gb(sgs, sorder[x_[0]]) is None and scls.get(sorder[x_[0]]) != 3
                  for j_, x_ in enumerate(s_)]

            def back(i_, first):
                ok_ = True
                for j_ in range(i_ - 1, -1, -1):
                    if spacing[j_]:
                        return j_, ok_
                    if zf[j_] and not (first and j_ == i_ - 1):
                        ok_ = False
                return None, ok_

            def fwd(i_):
                ok_ = True
                for j_ in range(i_ + 1, len(s_)):
                    if spacing[j_]:
                        return j_, ok_
                    if zf[j_]:
                        ok_ = False
                return None, ok_

            def nm(k_):
                return sorder[s_[k_][0]]
            for i, x in enumerate(s_):
                sname = sorder[x[0]]
                tM = smap[sname][1:]
                if spacing[i]:
                    # 親の字に寄せる字形：移植元と同じく、送りの箱が隣の字の箱に接していること。
                    # 親の字（寄せない字形）までの間に挟まる字形が多すぎるときは、補正が近似なので確かめない
                    kind = att.get(sname)
                    nb = None
                    exact = False
                    if kind == 'L' and not brk_b[i]:
                        nb, exact = back(i, True)
                        k, steps = nb, 0
                        while exact and k is not None and att.get(nm(k)) == 'L':
                            if brk_b[k]:
                                exact = False
                                break
                            k, ok2 = back(k, False)
                            exact = ok2
                            steps += 1
                        exact = exact and k is not None and nm(k) in smap and nm(k) not in att and steps <= ATTACH_DEPTH
                    elif kind in ('RV', 'RO', 'RA') and not brk_a[i]:
                        nb, exact = fwd(i)
                        k = nb
                        if exact and kind == 'RV' and k is not None and att.get(nm(k)) in ('RO', 'RA'):
                            if brk_a[k]:
                                exact = False
                            else:
                                k, exact = fwd(k)
                        exact = exact and k is not None and nm(k) in smap and nm(k) not in att
                    if nb is not None and sorder[s_[nb][0]] in smap:
                        tN = smap[sorder[s_[nb][0]]][1:]
                        if kind == 'L':
                            ex = tN[0] * (so[i][0] - so[nb][0])
                            ax = (oo[i][0] + tM[4]) - (oo[nb][0] + tN[4])
                        else:
                            ex = tM[0] * (so[nb][0] - so[i][0])
                            ax = (oo[nb][0] + tN[4]) - (oo[i][0] + tM[4])
                        if abs(o_f[i][5] - x[5] * tM[3]) > POS_TOL or (exact and abs(ax - ex) > POS_TOL):
                            pos_bad.append('%s「%s」#%d(%s %+d)' % (label, text, i, sname, round(ax - ex)))
                        n_att[0 if exact else 1] += 1
                        continue
                    if abs(o_f[i][4] - x[4] * tM[0]) > POS_TOL or abs(o_f[i][5] - x[5] * tM[3]) > POS_TOL:
                        pos_bad.append('%s「%s」#%d' % (label, text, i))
                    continue
                b_ = gb(sgs, sname)
                if b_ is None:
                    continue   # 輪郭のない字形（ミャンマー文字の dummymark など）
                n_pos += 1
                if (x[4], x[5]) == (0, 0) and (o_f[i][4], o_f[i][5]) == (0, 0):
                    n_pen[0] += 1
                    continue   # 位置合わせのない結合記号：どちらも送り位置のまま（升目に合わせて字形を動かしてある）
                cands = [j for j in range(len(s_)) if spacing[j] and s_[j][1] == x[1]]
                prev = [j for j in range(i) if spacing[j]]
                if prev:
                    cands.append(prev[-1])
                # 結合記号どうしの位置合わせ（mkmk）：同じクラスタの前の結合記号に対する位置も候補にする
                cands += [j for j in range(i) if not spacing[j] and s_[j][1] == x[1]
                          and gb(sgs, sorder[s_[j][0]]) is not None]
                pts = [((b_[0] + b_[2]) / 2, (b_[1] + b_[3]) / 2)] + sorted(s_anchor.get(sname, ()))
                ok_ = not cands
                for j in cands:
                    tB = smap[sorder[s_[j][0]]][1:]
                    rx, ry = so[i][0] - so[j][0], so[i][1] - so[j][1]
                    ax, ay = oo[i][0] - oo[j][0], oo[i][1] - oo[j][1]
                    for c in pts:
                        ex = tB[0] * (rx + c[0]) + tB[4] - (tM[0] * c[0] + tM[4])
                        ey = tB[3] * (ry + c[1]) + tB[5] - (tM[3] * c[1] + tM[5])
                        if abs(ax - ex) <= POS_TOL and abs(ay - ey) <= POS_TOL:
                            ok_ = True
                            break
                    if ok_:
                        break
                if not ok_:
                    pos_bad.append('%s「%s」#%d(%s)' % (label, text, i, sname))
            return o_

        for kind, lst in (('common', common), ('generated', gen)):
            for w in lst:
                o_ = compare(w, key)
                # 20 クラスタの幅
                cl = {}
                for g_, c_, xa, ya, xo, yo in o_:
                    cl[c_] = cl.get(c_, 0) + xa
                if any(v % 500 for v in cl.values()):
                    width_bad.append('%s「%s」%s' % (key, w, sorted(cl.values())))
                if key in ('thai', 'lao'):
                    want = 500 * sum(1 for ch in w if ud.category(ch) not in ('Mn', 'Me', 'Cf'))
                    if sum(cl.values()) != want:
                        width_bad.append('%s「%s」%d≠%d' % (key, w, sum(cl.values()), want))
                # 21 上下の範囲
                x = 0
                top, bot = -10 ** 9, 10 ** 9
                for g_, c_, xa, ya, xo, yo in o_:
                    b_ = gb(gs, order[g_])
                    if b_:
                        top = max(top, b_[3] + yo)
                        bot = min(bot, b_[1] + yo)
                    x += xa
                if top > hi_a:
                    hi_a = top
                if kind == 'common' and bot < lo_c:
                    lo_c = bot
                if bot < lo_a:
                    lo_a = bot
                if top > SEA_TOP or bot < SEA_BOTTOM_ALL or (kind == 'common' and bot < SEA_BOTTOM_COMMON):
                    ext_bad.append('%s「%s」(%d..%d)' % (key, w, bot, top))
        ext[key] = dict(top=round(hi_a), bottom_common=round(lo_c), bottom_all=round(lo_a))

        # 22 点線の丸：基底のない結合記号を ◌ の上に置く
        marks = sorted(u for u in cmap if ud.category(chr(u)) == 'Mn'
                       and any(u in rng for rng in SEA_RANGES[key]))
        for u in marks:
            n_dotted += 1
            before = len(seq_bad) + len(pos_bad)
            o_ = compare('◌' + chr(u), key + '◌')
            if not o_ or order[o_[0][0]] != dotted or len(seq_bad) + len(pos_bad) != before:
                dotted_bad.append('U+%04X' % u)

    res['19_sea_shaping'] = {
        'pass': not seq_bad and not pos_bad and min(n_words.values()) >= 200,
        'detail': '語の数 %s、結合記号の位置 %d 個（うち位置合わせなし %d）、隣の字に寄せる字形 %d 個（ほかに文脈が決まらないもの %d）、'
                  '並びの不一致 %d %s、位置の不一致 %d %s' % (
            n_words, n_pos, n_pen[0], n_att[0], n_att[1], len(seq_bad), seq_bad[:8], len(pos_bad), pos_bad[:8])}
    res['20_sea_cluster_widths'] = {'pass': not width_bad,
                                    'detail': '違反 %d %s' % (len(width_bad), width_bad[:8])}
    res['21_sea_vertical_extent'] = {'pass': not ext_bad,
                                     'detail': '実測 %s、違反 %d %s' % (ext, len(ext_bad), ext_bad[:8])}
    res['22_dotted_circle'] = {'pass': not dotted_bad and n_dotted > 0,
                               'detail': '結合記号 %d 字、不合格 %s' % (n_dotted, dotted_bad[:10])}
    # 23 見えない文字
    zw_bad = []
    for u in ZW:
        g = cmap.get(u)
        if g is None or hm[g][0] != 0 or gb(gs, g) is not None:
            zw_bad.append('U+%04X' % u)
    # 前後の置き換えを妨げない：見えない文字を挟んでも、両側の字形の並びが変わらない
    for w in ('สวัสดี', 'ສະບາຍດີ', 'ខ្ញុំ', 'ကျွန်တော်', '->', 'fi'):
        for z in ZW[:1]:
            a_ = [order[x[0]] for x in shape_full(path, w + chr(z) + w) if (w + chr(z) + w)[x[1]] != chr(z)]
            b_ = [order[x[0]] for x in shape_full(path, w)] * 2
            if a_ != b_:
                zw_bad.append('「%s」+U+%04X' % (w, z))
    res['23_invisible_chars'] = {'pass': not zw_bad, 'detail': '不合格 %s' % zw_bad}
    return res


ATTACH_DEPTH = 3   # sea.py と同じ値


SEA_RANGES = {
    'thai': [range(0x0E00, 0x0E80)],
    'lao': [range(0x0E80, 0x0F00)],
    'khmer': [range(0x1780, 0x1800), range(0x19E0, 0x1A00)],
    'myanmar': [range(0x1000, 0x10A0), range(0xAA60, 0xAA80), range(0xA9E0, 0xAA00)],
}


def verify_weights(path, report, cmap, hm):
    """Regular と Bold で、すべての文字と東南アジアの字形の字幅が同じこと（太字に切り替えても列がずれない）"""
    other = path.replace('-Bold.otf', '.otf') if path.endswith('-Bold.otf') else path.replace('.otf', '-Bold.otf')
    orep = other.replace('.otf', '.build.json')
    if not os.path.exists(other) or not os.path.exists(orep):
        return {'pass': False, 'detail': '比べる相手（%s）がない' % os.path.basename(other)}
    of = TTFont(other, lazy=True)
    ocm = of.getBestCmap()
    ohm = of['hmtx'].metrics
    bad = []
    if set(ocm) != set(cmap):
        bad.append('文字の集合が違う（%d 字）' % len(set(ocm) ^ set(cmap)))
    n = 0
    for u in set(ocm) & set(cmap):
        n += 1
        if hm[cmap[u]][0] != ohm[ocm[u]][0]:
            bad.append('U+%04X %d≠%d' % (u, hm[cmap[u]][0], ohm[ocm[u]][0]))
    osea = json.load(open(orep)).get('sea', {})
    ng = 0
    for key, v_ in report.get('sea', {}).items():
        om = osea.get(key, {}).get('map', {})
        if set(om) != set(v_['map']):
            bad.append('%s：字形の集合が違う' % key)
        for g, t in v_['map'].items():
            if g in om:
                ng += 1
                if hm[t[0]][0] != ohm[om[g][0]][0]:
                    bad.append('%s %s %d≠%d' % (key, g, hm[t[0]][0], ohm[om[g][0]][0]))
    return {'pass': not bad, 'detail': '相手 %s、文字 %d、東南アジアの字形 %d、不一致 %d %s' % (
        os.path.basename(other), n, ng, len(bad), bad[:10])}


def verify_cp(f, report, blob, bblob, cmap, hm, gs, bgs, order, border, bhm):
    """中国語の約物（仕様書 4.5・8 節）"""
    bad = []
    path = blob_path(f)
    bpath = blob_path_base(f)
    cps = '“”‘’—…·'

    def names(text, feats=None, lang=None, direction=None, p=None):
        return shape_full(p or path, text, feats, lang, direction)

    # 既定・言語の指定：すべて 500
    for lang in (None, 'zh-Hans', 'zh-Hant', 'zh-TW', 'zh-HK', 'ja', 'en'):
        for ch in cps:
            r = names(ch, None, lang)
            if len(r) != 1 or r[0][2] != 500:
                bad.append('%s %s=%s' % (lang, ch, [x[2] for x in r]))
    # · の点の中心
    b = bounds(gs, cmap[0xB7])
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    if abs(cx - 250) > 2 or abs(cy - 380) > 2:
        bad.append('· の中心 (%d, %d)' % (cx, cy))
    # —— は 500 の字形2つで、インクが切れない
    for txt in ('——', '———', '————'):
        r = names(txt)
        x = 0
        segs = []
        for g_, c_, xa, ya, xo, yo in r:
            bb = bounds(gs, order[g_])
            segs.append((x + bb[0], x + bb[2], bb[1], bb[3]))
            x += xa
        if any(xa != 500 for _, _, xa, _, _, _ in r) or len(r) != len(txt):
            bad.append('%s の字幅 %s' % (txt, [x_[2] for x_ in r]))
        for s1, s2 in zip(segs, segs[1:]):
            if s2[0] > s1[1] + 0.5 or (s1[2], s1[3]) != (s2[2], s2[3]):
                bad.append('%s の切れ目 %s' % (txt, segs))
                break
    # cv96〜cv98：土台の全角の字形
    bdefault = {}
    for ch in cps[:6]:
        bg = border[shape_full(bpath, ch, None, 'zh-Hans')[0][0]]
        bdefault[ch] = bg
    for feat, chs in (('cv96', '“”‘’'), ('cv97', '…'), ('cv98', '—')):
        for ch in chs:
            r = names(ch, {feat: True})
            g = order[r[0][0]]
            bg = bdefault[ch]
            if len(r) != 1 or r[0][2] != 1000 or not same_outline(gs, g, bgs, bg, hm[g][1] - bhm[bg][1]):
                bad.append('%s %s' % (feat, ch))
    for txt, w in (('——', 2000), ('———', 3000), ('⸺', 2000)):
        r = names(txt, {'cv98': True})
        if len(r) != 1 or r[0][2] != w:
            bad.append('cv98 %s=%s' % (txt, [x[2] for x in r]))
    # 縦書き：土台と同じ字形（土台の縦書き用の字形。— は土台の字形で、—— ——— は1つにまとめた字形）
    for txt in ('“', '”', '‘', '’', '—', '…', '——', '———', '“——”'):
        a_ = names(txt, None, 'zh-Hans', 'ttb')
        b_ = shape_full(bpath, txt, None, 'zh-Hans', 'ttb')
        if len(a_) != len(b_):
            bad.append('縦書き %s（字形の数 %d≠%d）' % (txt, len(a_), len(b_)))
            continue
        for x, y in zip(a_, b_):
            ga, gb_ = order[x[0]], border[y[0]]
            dx = (hm[ga][0] - bhm[gb_][0]) / 2
            if not (same_outline(gs, ga, bgs, gb_, 0) or same_outline(gs, ga, bgs, gb_, round(dx))) or x[3] != y[3]:
                bad.append('縦書き %s' % txt)
                break
    return {'pass': not bad, 'detail': '不合格 %s' % bad[:12]}


def blob_path(f):
    return f.reader.file.name


def blob_path_base(f):
    ps = f['name'].getDebugName(6)
    return NOTO.format(w='Bold' if ps.endswith('-Bold') else 'Regular')


def main():
    allok = True
    for p in sys.argv[1:]:
        r = verify(p)
        ok = all(v['pass'] for v in r.values())
        allok &= ok
        print('==', os.path.basename(p), 'PASS' if ok else 'FAIL')
        for k, v in r.items():
            if k == 'info_build':
                continue
            print('  %-24s %s  %s' % (k, '合格' if v['pass'] else '不合格', v['detail']))
        with open(p.replace('.otf', '.verify.json'), 'w') as fh:
            json.dump(r, fh, ensure_ascii=False, indent=1, default=str)
    sys.exit(0 if allok else 1)


if __name__ == '__main__':
    main()
