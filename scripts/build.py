#!/usr/bin/env python3
"""源气等宽（Yuanqi Mono）・源灯等宽（Yuandeng Mono）ビルドスクリプト（仕様書 v1.0）

Genspace 2.000 の build.py を基にしている。Fontra Pak 内蔵の Python 3.13 と fontTools で実行する（tools/fpython）。
使い方: fpython build.py --family argon|neon --weight Regular|Bold [--nl] [--hs] --out DIR
argon → 源气等宽（Monaspace Argon）、neon → 源灯等宽（Monaspace Neon）
"""
import argparse
import io
import math
import os
import sys
import time
import unicodedata as ud
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from otlutil import lookup_outputs, real, sort_coverages, collect_input_glyphs  # noqa: E402
import sea  # noqa: E402

import pathops  # noqa: E402
import cffsubr  # noqa: E402
from fontTools import subset  # noqa: E402
from fontTools.cffLib import FontDict, PrivateDict  # noqa: E402
from fontTools.pens.areaPen import AreaPen  # noqa: E402
from fontTools.pens.basePen import BasePen  # noqa: E402
from fontTools.pens.boundsPen import BoundsPen  # noqa: E402
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen  # noqa: E402
from fontTools.pens.reverseContourPen import ReverseContourPen  # noqa: E402
from fontTools.pens.t2CharStringPen import T2CharStringPen  # noqa: E402
from fontTools.pens.transformPen import TransformPen  # noqa: E402
from fontTools.ttLib import TTFont, newTable  # noqa: E402
from fontTools.ttLib.tables import otTables as ot  # noqa: E402
from fontTools.varLib import instancer  # noqa: E402

# 移植元のフォントは、リポジトリの sources/ か、その1つ上の sources/ に置く。SOURCES_DIR でも指定できる
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = HERE if os.path.isdir(os.path.join(HERE, 'sources', 'noto-cjk-sc')) else os.path.dirname(HERE)
SRC = os.environ.get('SOURCES_DIR') or os.path.join(ROOT, 'sources')
VERSION = '1.000'
VENDOR = 'GNSP'
AUTHOR = 'Matthew (matthew-pot)'
REPO_URL = 'https://github.com/matthew-pot/Yuanqi-Mono'
AUTHOR_URL = 'https://github.com/matthew-pot'

PATHS = {
    'noto': os.path.join(SRC, 'noto-cjk-sc', 'NotoSansMonoCJKsc-{w}.otf'),
    'argon': os.path.join(SRC, 'monaspace', 'Variable Fonts', 'Monaspace Argon', 'Monaspace Argon Var.ttf'),
    'neon': os.path.join(SRC, 'monaspace', 'Variable Fonts', 'Monaspace Neon', 'Monaspace Neon Var.ttf'),
    'udev': os.path.join(SRC, 'udev', 'UDEVGothic_v2.2.0', 'UDEVGothic-Regular.ttf'),
    'notomono': os.path.join(SRC, 'noto-extra', 'NotoSansMono-{w}.otf'),
    'khmer': os.path.join(SRC, 'noto-extra', 'NotoSansKhmer-{w}.otf'),
    'bengali': os.path.join(SRC, 'noto-extra', 'NotoSansBengali-{w}.otf'),
}

HALF, FULL = 500, 1000
# 中国語の約物（仕様書 4.5）。土台の全角の字形を残し、cv96〜cv98 で切り替える
CP_QUOTES = (0x201C, 0x201D, 0x2018, 0x2019)
CP_ELLIPSIS = 0x2026
CP_DASH = 0x2014
CP_KEEP = set(CP_QUOTES) | {CP_ELLIPSIS, CP_DASH}
MIDDLE_DOT = 0x00B7
MSCALE = 500 / 1240            # Monaspace（UPM 2000、字幅 1240）→ 半角 500。縦横同じ倍率
LINE_TOP, LINE_BOTTOM = 1160, -288
VORG_Y = 880
EM_CENTER_Y = 380              # (880 + -120) / 2
OVERHANG_TOL = 10              # 升からのはみ出しの許容量（文字に割り当てた字形）
FIT_MARGIN = 10                # 升に収まらない字を縮めるときの左右の余白
MARK_GAP = 70                  # 合成した字で、記号どうしの間隔（Monaspace の単位）
NL_STRETCH = 1.5               # ローマ数字を縮めるときに許す縦横比（縦/横）
EMBOLDEN_K = 0.5               # 縮めて細くなった線を太らせる割合
NOTO_CAP = 735                 # Noto Sans Mono CJK の欧文の大文字の高さ（SC も同じ）

# 移植しない Monaspace の記号（仕様書 4.1・4.2）
KEEP_SYMBOLS = set(map(ord, '☐☑☒✔✗✘❯❱➤⚡⚫⚪☰✕✖❮❰'))


# グリフ数の上限に収めるため追加で外す記号（仕様書 4.2「足りない場合は、移植しない記号を増やして調整」）
EXTRA_DROP = set(map(ord, '⏩⏪⏫⏬◽◾⬛⬜⭐⭕'      # 絵文字として表示される全角の記号
                         '⮨⮩⮪⮫⮬⮭⮮⮯'          # 装飾的な矢印
                         '⮽⮾⮿⯀⯁⯂⯃⯄⯆⯈⯊⯋⯌⯍⯎⯏'  # 装飾的な図形
                         '⭑⭒⭓⭔⭖⭗'))           # 小型の星・多角形


def drop_symbol(u):
    if u in EXTRA_DROP:
        return True
    if 0x1F780 <= u <= 0x1F7FF:      # 拡張幾何学図形
        return True
    if 0x1F800 <= u <= 0x1F8FF:      # 補助矢印 C
        return True
    if 0x1F550 <= u <= 0x1F567:      # 時計の絵文字
        return True
    if 0x1F000 <= u <= 0x1F77F:      # その他の絵文字・装飾用の引用符（🙶🙷🙸）
        return True
    if 0x1FBF0 <= u <= 0x1FBF9:      # 7セグメント数字
        return True
    if 0x1D400 <= u <= 0x1D7FF:      # 二重線の数学文字
        return True
    if u == 0x107B2:                 # 小型大文字 Y の修飾文字
        return True
    if 0xE120 <= u <= 0xE13F:        # Monaspace の内部用の字形（版数表示「V1.400」など）
        return True
    if (0x2600 <= u <= 0x26FF or 0x2700 <= u <= 0x27BF) and u not in KEEP_SYMBOLS:
        return True                  # 天体・易の卦・サイコロ・装飾の星など
    return False


def eaw(u):
    return ud.east_asian_width(chr(u))


def is_hangul(u):
    return (0x1100 <= u <= 0x11FF or 0x3130 <= u <= 0x318F or 0xA960 <= u <= 0xA97F
            or 0xAC00 <= u <= 0xD7FF)


def is_zero_width(u):
    return ud.category(chr(u)) in ('Mn', 'Me')


def is_line_char(u):
    """行の高さちょうどに伸縮する字（罫線・ブロック要素・Powerline・レガシーコンピューティング）"""
    return 0x2500 <= u <= 0x259F or 0xE0A0 <= u <= 0xE0D7 or 0x1FB00 <= u <= 0x1FBEF


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


# ---------------------------------------------------------------------------
# 輪郭の処理
# ---------------------------------------------------------------------------

def record(glyphset, name):
    rec = DecomposingRecordingPen(glyphset)
    glyphset[name].draw(rec)
    return rec


def simplify(rec):
    """重なりを除去した pathops.Path を返す"""
    path = pathops.Path()
    rec.replay(path.getPen())
    path.simplify(fix_winding=True)
    return path


def rec_bounds(rec):
    bp = BoundsPen(None)
    rec.replay(bp)
    return bp.bounds


def make_charstring(path_or_rec, transform, width, private, gsubrs):
    """変換して CFF の字形にする。外側の輪郭は反時計回りにそろえる"""
    rp = RecordingPen()
    tp = TransformPen(rp, transform)
    if isinstance(path_or_rec, pathops.Path):
        path_or_rec.draw(tp)
    else:
        path_or_rec.replay(tp)
    # 2次曲線は先に3次曲線へ直す（直した後の制御点も丸めの判定に含めるため）
    cub = _CubicRecorder()
    rp.replay(cub)
    rp = cub
    ap = AreaPen()
    rp.replay(ap)
    exact = abs(ap.value)
    # 整数に丸めたときの面積の誤差。細い字で 1.2% を超えるなら 1/4 単位の座標で書く
    quantum = 1
    if exact > 1:
        ap2 = AreaPen()
        _round_replay(rp, ap2, 1)
        if abs(abs(ap2.value) - exact) / exact > 0.012:
            quantum = 4
    pen = T2CharStringPen(width, None, roundTolerance=0.5 if quantum == 1 else 0)
    target = ReverseContourPen(pen) if ap.value < 0 else pen   # 時計回り（TrueType の向き）なら反転する
    _round_replay(rp, target, quantum)
    cs = pen.getCharString(private=private, globalSubrs=gsubrs)
    return cs


class _CubicRecorder(BasePen):
    """2次曲線を3次曲線に直して記録する（TrueType の全点が制御点の輪郭にも対応）"""

    def __init__(self):
        super().__init__(None)
        self.value = []

    def _moveTo(self, p):
        self.value.append(('moveTo', (p,)))

    def _lineTo(self, p):
        self.value.append(('lineTo', (p,)))

    def _curveToOne(self, p1, p2, p3):
        self.value.append(('curveTo', (p1, p2, p3)))

    def _closePath(self):
        self.value.append(('closePath', ()))

    def _endPath(self):
        self.value.append(('endPath', ()))

    def replay(self, pen):
        for op, args in self.value:
            getattr(pen, op)(*args)


def _round_replay(rp, pen, q):
    def r(v):
        x = round(v * q) / q
        return int(x) if x == int(x) else x
    for op, args in rp.value:
        getattr(pen, op)(*[(r(p_[0]), r(p_[1])) if p_ is not None else None for p_ in args])


def tr_bounds(b, t):
    if b is None:
        return None
    xx, xy, yx, yy, dx, dy = t
    xs = [b[0] * xx + dx, b[2] * xx + dx]
    ys = [b[1] * yy + dy, b[3] * yy + dy]
    return (min(xs), min(ys), max(xs), max(ys))


def shift_program(prog, dx, new_width, nominal, default):
    """ヒントを保ったまま字形を横に dx 動かし、字幅を new_width にする"""
    out, args = [], []
    width_done = seen_v = moved = False
    stem_ops = ('hstem', 'hstemhm', 'vstem', 'vstemhm')
    for tok in prog:
        if isinstance(tok, bytes):
            out.append(tok)
            continue
        if not isinstance(tok, str):
            args.append(tok)
            continue
        op = tok
        if not width_done:
            n = len(args)
            if op in stem_ops or op in ('hintmask', 'cntrmask'):
                has = n % 2 == 1
            elif op == 'rmoveto':
                has = n == 3
            elif op in ('hmoveto', 'vmoveto'):
                has = n == 2
            elif op == 'endchar':
                has = n in (1, 5)
            else:
                has = False
            if has:
                args = args[1:]
        if dx:
            if op in ('vstem', 'vstemhm') and not seen_v and args:
                args[0] += dx
                seen_v = True
            elif op in ('hintmask', 'cntrmask') and args and not seen_v:
                args[0] += dx
                seen_v = True
            elif op in ('vstem', 'vstemhm'):
                seen_v = True
            if not moved and op in ('rmoveto', 'hmoveto', 'vmoveto'):
                if op == 'vmoveto':
                    args = [dx, args[0]]
                    op = 'rmoveto'
                else:
                    args[0] += dx
                moved = True
        if not width_done:
            if new_width != default:
                args = [new_width - nominal] + args
            width_done = True
        out += args + [op]
        args = []
    return out


# ---------------------------------------------------------------------------
# GSUB の補助
# ---------------------------------------------------------------------------

def iter_subtables(L):
    for i, l in enumerate(L):
        for st in l.SubTable:
            yield i, real(st)


def remap_outputs(gsub, mp):
    """置換の出力側のグリフ名を付け替える"""
    for _, st in iter_subtables(gsub.table.LookupList.Lookup):
        tp = st.LookupType
        if tp == 1:
            for k, v in list(st.mapping.items()):
                if v in mp:
                    st.mapping[k] = mp[v]
        elif tp == 2:
            for k, v in list(st.mapping.items()):
                st.mapping[k] = [mp.get(x, x) for x in v]
        elif tp == 3:
            for k, v in list(st.alternates.items()):
                nv = []
                for x in v:
                    x = mp.get(x, x)
                    if x not in nv and x != k:
                        nv.append(x)
                st.alternates[k] = nv
        elif tp == 4:
            for ls in st.ligatures.values():
                for lg in ls:
                    lg.LigGlyph = mp.get(lg.LigGlyph, lg.LigGlyph)


def drop_inputs(gsub, lookup_ids, bad):
    """指定した lookup から、入力が bad に含まれる置換を外す（単純な置換のみ）"""
    n = 0
    L = gsub.table.LookupList.Lookup
    for li in lookup_ids:
        for st in L[li].SubTable:
            st = real(st)
            if st.LookupType in (1, 2, 3):
                d = st.mapping if st.LookupType != 3 else st.alternates
                for k in list(d):
                    if k in bad:
                        del d[k]
                        n += 1
            elif st.LookupType == 4:
                for k in list(st.ligatures):
                    if k in bad:
                        del st.ligatures[k]
                        n += 1
    return n


def feature_lookups(table):
    res = defaultdict(set)
    for fr in table.FeatureList.FeatureRecord:
        res[fr.FeatureTag].update(fr.Feature.LookupListIndex)
    return res


def sort_features(T):
    """FeatureList をタグ順に並べ直す（LangSys の番号も付け替える）"""
    FR = T.FeatureList.FeatureRecord
    idx = sorted(range(len(FR)), key=lambda i: (FR[i].FeatureTag, i))
    remap = {old: new for new, old in enumerate(idx)}
    T.FeatureList.FeatureRecord = [FR[i] for i in idx]
    T.FeatureList.FeatureCount = len(idx)
    for sr in T.ScriptList.ScriptRecord:
        for ls in [sr.Script.DefaultLangSys] + [l.LangSys for l in sr.Script.LangSysRecord]:
            if ls is None:
                continue
            ls.FeatureIndex = sorted(remap[i] for i in ls.FeatureIndex)
            ls.FeatureCount = len(ls.FeatureIndex)
            if ls.ReqFeatureIndex != 0xFFFF:
                ls.ReqFeatureIndex = remap[ls.ReqFeatureIndex]


# ---------------------------------------------------------------------------
# 本体
# ---------------------------------------------------------------------------

def names_for(family, bold, nl, hs):
    fam = 'Yuanqi Mono' if family == 'argon' else 'Yuandeng Mono'
    zh = '源气等宽' if family == 'argon' else '源灯等宽'
    ps = fam.replace(' ', '')
    if nl:
        fam += ' NL'
        zh += ' NL'
        ps += 'NL'
    if hs:
        fam += ' HS'
        zh += ' HS'
        ps += 'HS'
    if bold:
        return dict(family=fam, zh=zh, style='Bold', full=fam + ' Bold', zh_full=zh + ' Bold', ps=ps + '-Bold')
    return dict(family=fam, zh=zh, style='Regular', full=fam, zh_full=zh, ps=ps)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--family', choices=('argon', 'neon'), required=True)
    ap.add_argument('--weight', choices=('Regular', 'Bold'), required=True)
    ap.add_argument('--nl', action='store_true', help='合字なし版')
    ap.add_argument('--hs', action='store_true', help='U+3000 可視化なし版')
    ap.add_argument('--out', required=True)
    ap.add_argument('--no-hint', action='store_true')
    a = ap.parse_args()
    bold = a.weight == 'Bold'
    lig = not a.nl
    nm = names_for(a.family, bold, a.nl, a.hs)
    report = {'name': nm}
    log('build', nm['ps'])

    # ---- 土台 ---------------------------------------------------------------
    base = TTFont(PATHS['noto'].format(w=a.weight))
    for t in list(base.keys()):
        base[t]
    cffsubr.desubroutinize(base)
    for t in list(base.keys()):
        base[t]
    cff = base['CFF '].cff
    td = cff.topDictIndex[0]
    cs_all = td.CharStrings
    bgs = base.getGlyphSet()
    hm = base['hmtx'].metrics
    vm = base['vmtx'].metrics
    vorg = base['VORG']
    bcmap = dict(base.getBestCmap())
    brev = defaultdict(set)
    for u, g in bcmap.items():
        brev[g].add(u)
    uvs_glyphs = set()
    selectors = set()   # 異体字セレクタ。subset で要求しないと IVS の対応表が丸ごと捨てられる
    for st in base['cmap'].tables:
        if st.format == 14:
            selectors |= set(st.uvsDict)
            for sel, lst in st.uvsDict.items():
                for u, g in lst:
                    if g:
                        uvs_glyphs.add(g)
    gsub = base['GSUB']
    L = gsub.table.LookupList.Lookup
    feats = feature_lookups(gsub.table)
    log('base glyphs', len(base.getGlyphOrder()))

    # 元の字形の同一判定用（ヒントを含む命令列と字幅・縦の値）
    def cs_key(g):
        c = cs_all[g]
        c.decompile()
        fdi = td.FDSelect[base.getGlyphID(g)]
        return (fdi, tuple(x if not isinstance(x, bytes) else x.hex() for x in c.program),
                hm[g][0], vm.get(g, (None,))[0], vorg.VOriginRecords.get(g, VORG_Y))

    # ---- Monaspace -----------------------------------------------------------
    vf = TTFont(PATHS[a.family])
    inst = instancer.instantiateVariableFont(vf, {'wght': 700 if bold else 400, 'wdth': 100, 'slnt': 0})
    buf = io.BytesIO()
    inst.save(buf)
    mbytes = buf.getvalue()
    mfull = TTFont(io.BytesIO(mbytes))
    mcmap = mfull.getBestCmap()

    port = set()
    dropped = []
    for u in mcmap:
        if drop_symbol(u) and u not in bcmap:   # Monaspace にしかない記号だけを外す
            dropped.append(u)
            continue
        if u in bcmap and eaw(u) in 'WF':
            continue          # 全角・幅広の文字は土台の字形を残す
        if u == MIDDLE_DOT:
            continue          # · は土台の点を半角の升目に移して作る（仕様書 4.5）
        port.add(u)
    report['monaspace_dropped'] = len(dropped)

    # Texture Healing は calt で使われる一部の文字の分だけ
    heal_bases = ('E F I L M S T W f i j l m t v w underscore percent ampersand at one seven '
                  'Eacute Egrave Ecircumflex Edieresis iacute Iacute icircumflex Icircumflex '
                  'idieresis Idieresis ae AE').split()
    mL = mfull['GSUB'].table.LookupList.Lookup
    mfeats = feature_lookups(mfull['GSUB'].table)
    calt_out = set()
    for li in mfeats['calt']:
        calt_out |= lookup_outputs(mL, li)
    healing = sorted(g for g in calt_out if '.' in g and g.split('.', 1)[0] in heal_bases
                     and g.split('.', 1)[1] in ('left', 'right', 'both'))
    report['healing'] = len(healing)

    lig_feats = ['liga'] + ['ss%02d' % i for i in (1, 2, 3, 4, 5, 7, 8, 9, 10)]
    f1 = ['ccmp', 'case', 'frac', 'numr', 'dnom', 'sups', 'subs', 'ordn', 'sinf'] + (lig_feats if lig else [])

    def msubset(feats_, glyphs, closure):
        f = TTFont(io.BytesIO(mbytes))
        o = subset.Options()
        o.layout_features = feats_
        o.layout_closure = closure
        o.notdef_outline = True
        o.glyph_names = True
        o.name_IDs = []
        o.drop_tables += ['DSIG']
        o.hinting = False
        s = subset.Subsetter(o)
        s.populate(unicodes=sorted(port), glyphs=glyphs)
        s.subset(f)
        return f

    s1 = msubset(f1, [], True)
    gl = set(s1.getGlyphOrder()) | set(healing)
    mono = msubset(f1 + ['calt', 'locl', 'aalt', 'fwid'], sorted(gl), False)
    # 置き換え先として残った字形にも cmap が付くので、取り込む文字だけに絞る
    mcm = {u: g_ for u, g_ in mono.getBestCmap().items() if u in port}
    mgo = mono.getGlyphOrder()
    mgs = mono.getGlyphSet()
    report['monaspace_glyphs'] = len(mgo) - 1
    log('monaspace subset', len(mgo), 'healing', len(healing))

    # ---- Monaspace の字形の行き先（土台の字形を差し替えるか、新しく足すか） ----
    mchars = defaultdict(set)
    for u, g in mcm.items():
        mchars[g].add(u)
    target = {}
    used_bg = set()
    for mg in mgo:
        if mg == '.notdef':
            continue
        chosen = None
        for u in sorted(mchars.get(mg, ())):
            bg = bcmap.get(u)
            if bg is None or bg in used_bg or bg in uvs_glyphs or u in CP_KEEP:
                continue      # 中国語の約物は土台の全角の字形を残すので、枠を再利用しない
            # bg を使う土台の文字がすべてこの字形に置き換わるときだけ再利用する
            if all(c in port and mcm.get(c) == mg for c in brev[bg]):
                chosen = bg
                break
        if chosen:
            target[mg] = chosen
            used_bg.add(chosen)
        else:
            target[mg] = None   # 後で新しい CID を割り当てる
    reused = {v for v in target.values() if v}
    report['reused_base_glyphs'] = len(reused)

    # ---- 土台の字形の整理 ------------------------------------------------------
    # 置き換える文字の cmap を外す（再利用しない分は後で足す）
    new_cmap = dict(bcmap)
    for u in port:
        new_cmap.pop(u, None)
    for u in list(new_cmap):
        if 0xFB00 <= u <= 0xFB06:   # 合字 ﬁ などは削除する
            del new_cmap[u]
    # 置き換え後の土台の字形と同一の別字形（hwid などが指す）を付け替える
    keys = {}
    for bg in reused:
        keys.setdefault(cs_key(bg), bg)
    dup = {}
    allout = set()
    for li in range(len(L)):
        allout |= lookup_outputs(L, li)
    for g in allout:
        if g in reused:
            continue
        k = cs_key(g)
        if k in keys:
            dup[g] = keys[k]
    remap_outputs(gsub, dup)
    report['noto_latin_alternates_remapped'] = len(dup)

    # ピンインの合成用の合字（Ê̄ Ê̌ ê̄ ê̌）。入力の字を置き換えるので、後で Monaspace の字形で作り直す
    pinyin_ligs = []    # (土台の文字, [記号], 合字の字形)
    for li in sorted(feats.get('ccmp', ())):
        for st in L[li].SubTable:
            st = real(st)
            if st.LookupType != 4:
                continue
            for first, ligs in st.ligatures.items():
                for lg in ligs:
                    comps = [first] + list(lg.Component)
                    us = [min(brev[c]) if brev.get(c) else None for c in comps]
                    if None in us or us[0] not in port:
                        continue
                    if not all(ud.category(chr(m)) == 'Mn' and m in port for m in us[1:]):
                        continue
                    if len(ud.normalize('NFD', chr(us[0]))) < 2:
                        continue   # 記号が重なる字（上に記号のある Ê ê）だけ。M̄ などは記号の位置合わせで足りる
                    pinyin_ligs.append((us[0], us[1:], lg.LigGlyph))
    report['pinyin_ligatures'] = [ud.normalize('NFC', chr(b) + ''.join(map(chr, m))) for b, m, _ in pinyin_ligs]

    # 置き換えた字形・縮める字形から、升目を崩す置き換えを外す
    replaced_inputs = set(reused)
    no_touch = set()
    for tag in ('vert', 'vrt2', 'fwid', 'aalt'):
        no_touch |= feats.get(tag, set())
    other = sorted(set(range(len(L))) - no_touch)
    n = drop_inputs(gsub, other, replaced_inputs)
    report['dropped_rules_on_replaced'] = n

    # 台湾の地域別字形は香港の字形に振り替える（Genspace の逆。仕様書 4.2）
    tw_lookups = set()
    for sr in gsub.table.ScriptList.ScriptRecord:
        lss = {l.LangSysTag: l.LangSys for l in sr.Script.LangSysRecord}
        if 'ZHH ' in lss and 'ZHT ' in lss:
            zhh_locl = [gsub.table.FeatureList.FeatureRecord[i] for i in lss['ZHH '].FeatureIndex
                        if gsub.table.FeatureList.FeatureRecord[i].FeatureTag == 'locl']
            for i in lss['ZHT '].FeatureIndex:
                fr = gsub.table.FeatureList.FeatureRecord[i]
                if fr.FeatureTag == 'locl' and zhh_locl:
                    tw_lookups |= set(fr.Feature.LookupListIndex) - set(zhh_locl[0].Feature.LookupListIndex)
            lss['ZHT '].FeatureIndex = list(lss['ZHH '].FeatureIndex)
    report['tw_lookups'] = sorted(tw_lookups)

    # cmap を書き換える
    for st in base['cmap'].tables:
        if st.format == 14:
            continue
        if st.platformID == 1:
            continue
        if st.format == 4:
            st.cmap = {u: g for u, g in new_cmap.items() if u <= 0xFFFF}
        else:
            st.cmap = dict(new_cmap)
    for u, mg in mcm.items():
        if target.get(mg):
            for st in base['cmap'].tables:
                if st.format in (4, 12) and st.platformID != 1 and (st.format == 12 or u <= 0xFFFF):
                    st.cmap[u] = target[mg]
    base['cmap'].tables = [st for st in base['cmap'].tables if st.platformID != 1]

    # 輪郭・字幅・縦書きの値が完全に同じ字形を1つにまとめる（入力側に現れない字形だけ）
    inputs = collect_input_glyphs(base)
    groups = defaultdict(list)
    for g in base.getGlyphOrder()[1:]:
        groups[cs_key(g)].append(g)
    merge = {}
    for k, gl_ in groups.items():
        if len(gl_) < 2:
            continue
        ins = [g for g in gl_ if g in inputs or g in reused]
        canon = ins[0] if ins else gl_[0]
        for g in gl_:
            if g != canon and g not in ins:
                merge[g] = canon
    remap_outputs(gsub, merge)
    for st in base['cmap'].tables:
        if st.format == 14:
            for sel in st.uvsDict:
                st.uvsDict[sel] = [(u, merge.get(g, g) if g else g) for u, g in st.uvsDict[sel]]
        else:
            for u, g in list(st.cmap.items()):
                if g in merge:
                    st.cmap[u] = merge[g]
    report['duplicates_merged'] = len(merge)
    log('duplicates merged', len(merge))

    # 置き換えで新しい字形になった字に、土台の縦書き用の字形を引き継ぐ
    carry = defaultdict(dict)
    keep_extra = set()
    for u in port:
        old = bcmap.get(u)
        mg = mcm.get(u)
        if old is None or mg is None or target.get(mg) == old:
            continue
        for tag in ('vert', 'vrt2'):
            for li in sorted(feats.get(tag, ())):
                hit = None
                for st in L[li].SubTable:
                    st = real(st)
                    if st.LookupType == 1 and old in st.mapping:
                        hit = st.mapping[old]
                        break
                if hit:
                    carry[tag][mg] = hit
                    keep_extra.add(hit)
                    break
    report['vertical_carried'] = {k: len(v) for k, v in carry.items()}
    keep_extra |= {lg for _, _, lg in pinyin_ligs}
    # 中国語の約物の全角の字形（cv96〜cv98 の出力）と、破折号をまとめる合字の出力
    cp_base = {u: bcmap[u] for u in CP_KEEP if u in bcmap}
    keep_extra |= set(cp_base.values())
    dash_ligs = {}      # 部品の数 → 土台の合字の字形（—— → ⸺、——— → ⸻）
    for li in sorted(feats.get('ccmp', ())):
        for st in L[li].SubTable:
            st = real(st)
            if st.LookupType == 4 and cp_base.get(CP_DASH) in st.ligatures:
                for lg in st.ligatures[cp_base[CP_DASH]]:
                    if all(c == cp_base[CP_DASH] for c in lg.Component):
                        dash_ligs[len(lg.Component) + 1] = lg.LigGlyph
    keep_extra |= set(dash_ligs.values())
    report['cp_base'] = {'U+%04X' % u: g for u, g in sorted(cp_base.items())}
    report['dash_ligatures'] = {str(k): v for k, v in sorted(dash_ligs.items())}

    # 到達できる字形を求める（aalt を除く）。aalt から到達不能な字形を外す
    keep_feats = sorted(set(feats) - {'pwid', 'aalt'})
    gpos_drop = {'halt', 'vhal', 'palt', 'vpal', 'kern', 'vkrn'}
    gpos_feats = sorted({fr.FeatureTag for fr in base['GPOS'].table.FeatureList.FeatureRecord} - gpos_drop)

    def closure(feature_list):
        light = TTFont()
        light.setGlyphOrder(base.getGlyphOrder())
        import copy
        light['cmap'] = copy.deepcopy(base['cmap'])
        light['GSUB'] = copy.deepcopy(base['GSUB'])
        o = subset.Options()
        o.layout_features = feature_list
        o.layout_closure = True
        o.notdef_outline = True
        o.glyph_names = True
        o.legacy_cmap = True
        s = subset.Subsetter(o)
        cm = {}
        for st in light['cmap'].tables:
            if st.format != 14:
                cm.update(st.cmap)
        s.populate(unicodes=sorted(set(cm) | selectors))
        s._prune_pre_subset(light)
        s._closure_glyphs(light)
        return set(s.glyphs_retained)

    reach = (closure(keep_feats) | reused | keep_extra | {'.notdef'}) & set(base.getGlyphOrder())
    aalt_ids = feats.get('aalt', set())
    for li in aalt_ids:
        for st in L[li].SubTable:
            st = real(st)
            if st.LookupType == 1:
                for k in list(st.mapping):
                    if k not in reach or st.mapping[k] not in reach:
                        del st.mapping[k]
            elif st.LookupType == 3:
                for k in list(st.alternates):
                    v = [x for x in st.alternates[k] if x in reach]
                    if k not in reach or not v:
                        del st.alternates[k]
                    else:
                        st.alternates[k] = v
    log('reachable', len(reach))

    # 土台を絞り込む
    o = subset.Options()
    o.layout_features = keep_feats + ['aalt']
    o.layout_closure = False
    o.notdef_outline = True
    o.glyph_names = True
    o.legacy_cmap = True
    o.symbol_cmap = True
    o.name_IDs = ['*']
    o.name_languages = ['*']
    o.name_legacy = True
    o.hinting = True
    o.desubroutinize = False
    o.prune_unicode_ranges = False
    o.prune_codepage_ranges = False
    o.drop_tables = [t for t in o.drop_tables if t != 'BASE'] + ['DSIG']
    o.passthrough_tables = True
    o.retain_gids = False
    s = subset.Subsetter(o)
    cm = {}
    for st in base['cmap'].tables:
        if st.format != 14:
            cm.update(st.cmap)
    s.populate(unicodes=sorted(set(cm) | selectors), glyphs=sorted(reach))
    # GPOS の機能は別に指定する（halt・vhal を外す）
    o.layout_features = sorted(set(keep_feats + ['aalt'] + gpos_feats))
    s.subset(base)
    for t in list(base.keys()):
        base[t]
    go = list(base.getGlyphOrder())
    report['base_glyphs_kept'] = len(go)
    log('base after subset', len(go))

    # ---- グリフ数の予算 --------------------------------------------------------
    new_mono = [mg for mg in mgo if mg != '.notdef' and not target[mg]]
    extra_cur = [0x20A8, 0x20AD, 0x20BC, 0x20BE, 0x17DB, 0x09F3]
    total = len(go) + len(new_mono) + len(extra_cur)
    report['glyph_total_planned'] = total
    log('planned total', total, '(new monaspace', len(new_mono), ')')
    if total > 65535:
        raise SystemExit('glyph budget exceeded: %d' % total)

    # ---- CFF の準備 -------------------------------------------------------------
    cff = base['CFF '].cff
    td = cff.topDictIndex[0]
    cs_all = td.CharStrings
    gsubrs = cff.GlobalSubrs
    hm = base['hmtx'].metrics
    vm = base['vmtx'].metrics
    vorg = base['VORG']
    bgs = base.getGlyphSet()
    used = {int(g[3:]) for g in go if g.startswith('cid')}
    free = iter(c for c in range(1, 65535) if c not in used)

    # 移植した字の専用の字形グループ（FD）
    fd = FontDict()
    fd0 = td.FDArray[0]
    if hasattr(fd0, 'FontMatrix'):
        fd.FontMatrix = list(fd0.FontMatrix)
    fd.FontName = nm['ps'] + '-Latin'
    pv = PrivateDict()
    pv.nominalWidthX = 0
    pv.defaultWidthX = HALF
    fd.Private = pv
    td.FDArray.items.append(fd)
    new_fd = len(td.FDArray.items) - 1
    for i, f in enumerate(td.FDArray.items[:-1]):
        f.FontName = nm['ps'] + '-' + f.FontName.split('-')[-1]

    order = list(go)
    gid_of = {g: i for i, g in enumerate(order)}

    def set_glyph(name, cs, width, bounds, fdi, new=False):
        cs.private = td.FDArray[fdi].Private
        if new:
            cs_all.charStringsIndex.items.append(cs)
            cs_all.charStrings[name] = len(cs_all.charStringsIndex.items) - 1
            td.charset.append(name)
            td.FDSelect.gidArray.append(fdi)
            order.append(name)
            gid_of[name] = len(order) - 1
        else:
            idx = cs_all.charStrings[name]
            cs_all.charStringsIndex.items[idx] = cs
            td.FDSelect.gidArray[gid_of[name]] = fdi
        lsb = int(round(bounds[0])) if bounds else 0
        hm[name] = (width, lsb)
        ymax = int(round(bounds[3])) if bounds else VORG_Y
        vm[name] = (FULL, VORG_Y - ymax)
        vorg.VOriginRecords.pop(name, None)

    def alloc():
        return 'cid%05d' % next(free)

    from fontTools.misc.psCharStrings import T2CharString

    # ---- 注音符号の声調記号：位置合わせ（GPOS mark）用に土台の結合記号を複製して残す ------------
    # 土台の mark は注音符号の上に記号を置く。その記号を Monaspace の字形に置き換えると形と位置が
    # 崩れるので、置き換える前の字形を複製し、注音符号の後ろでだけ複製に切り替える（GSUB）。
    gp = base['GPOS'].table
    mark_copy = {}
    bopo_bases = set()
    for fr in gp.FeatureList.FeatureRecord:
        if fr.FeatureTag != 'mark':
            continue
        for li in fr.Feature.LookupListIndex:
            for st in gp.LookupList.Lookup[li].SubTable:
                st = real(st)
                if st.LookupType != 4:
                    continue
                pairs = list(zip(st.MarkCoverage.glyphs, st.MarkArray.MarkRecord))
                if not any(g in reused for g, _ in pairs):
                    continue
                bopo_bases |= set(st.BaseCoverage.glyphs)
                kept = []
                for g, r in pairs:
                    if g in reused:
                        if g not in mark_copy:
                            ng = alloc()
                            src = cs_all[g]
                            src.decompile()
                            c2 = T2CharString(program=list(src.program), private=src.private, globalSubrs=gsubrs)
                            old_h, old_v = hm[g], vm[g]
                            set_glyph(ng, c2, old_h[0], None, td.FDSelect[gid_of[g]], new=True)
                            hm[ng], vm[ng] = old_h, old_v
                            if g in vorg.VOriginRecords:
                                vorg.VOriginRecords[ng] = vorg.VOriginRecords[g]
                            mark_copy[g] = ng
                        g = mark_copy[g]
                    kept.append((g, r))
                kept.sort(key=lambda x: gid_of[x[0]])
                st.MarkCoverage.glyphs = [g for g, _ in kept]
                st.MarkArray.MarkRecord = [r for _, r in kept]
                st.MarkArray.MarkCount = len(kept)
    report['bopomofo_mark_copies'] = len(mark_copy)

    # ---- Monaspace の字形を移す --------------------------------------------------
    mnames = {}
    for mg in mgo:
        if mg == '.notdef':
            mnames[mg] = '.notdef'
        else:
            mnames[mg] = target[mg] or alloc()
    line_mgs = {mcm[u] for u in mcm if is_line_char(u)}
    wide_mgs = {mcm[u] for u in mcm if eaw(u) in 'WF'}
    mhm = mono['hmtx'].metrics
    # 罫線の縦方向：Monaspace の行の範囲を土台の行の上端／下端に合わせる
    lb = rec_bounds(record(mgs, mcm[0x2502]))
    ly0, ly1 = lb[1], lb[3]
    sy_line = (LINE_TOP - LINE_BOTTOM) / (ly1 - ly0)
    dy_line = LINE_BOTTOM - ly0 * sy_line
    report['line_scale_y'] = round(sy_line, 5)
    blue = {}
    # 結合記号の分類と、升からはみ出してよい字形（合字と Texture Healing の字形）
    mclass = mono['GDEF'].table.GlyphClassDef.classDefs if 'GDEF' in mono else {}
    mono_L = mono['GSUB'].table.LookupList.Lookup
    mono_feats = feature_lookups(mono['GSUB'].table)
    overflow_ok = set()
    for tag in ['calt'] + (lig_feats if lig else []):
        for li in mono_feats.get(tag, ()):
            overflow_ok |= lookup_outputs(mono_L, li)
    overflow_ok -= set(mcm.values())
    mrev = defaultdict(list)
    for u, g_ in mcm.items():
        mrev[g_].append(u)
    marks_moved = 0
    fit_shift = {}
    fit_scale = {}
    for mg in mgo:
        if mg == '.notdef':
            continue
        name = mnames[mg]
        rec = record(mgs, mg)
        path = simplify(rec)
        w0 = mhm[mg][0]
        if mg in line_mgs:
            t = (MSCALE, 0, 0, sy_line, 0, dy_line)
        else:
            t = (MSCALE, 0, 0, MSCALE, 0, 0)
        width = 0 if w0 == 0 else HALF
        if mg in wide_mgs and w0:
            t = (t[0], 0, 0, t[3], (FULL - HALF) / 2, t[5])
            width = FULL
        pb = path.bounds if path.contours and len(list(path.contours)) else None
        b0 = tr_bounds(pb, t)
        if w0 == 0 and mclass.get(mg) == 3 and b0 and (b0[0] + b0[2]) / 2 > 0:
            # 結合記号：Monaspace は記号を自分の升（0〜字幅）に描き、位置合わせ（GPOS）で前の字に
            # 重ねる前提。土台の GPOS があると HarfBuzz の自動の位置合わせが働かないので、
            # 字形そのものを前の字の升（−500〜0）に描く
            t = (t[0], 0, 0, t[3], t[4] - HALF, t[5])
            marks_moved += 1
        elif width and b0 and mg not in line_mgs and mg not in overflow_ok:
            lo, hi = -OVERHANG_TOL, width + OVERHANG_TOL
            iw, ih = b0[2] - b0[0], b0[3] - b0[1]
            if iw <= hi - lo:
                dx = lo - b0[0] if b0[0] < lo else (hi - b0[2] if b0[2] > hi else 0)
                if dx:
                    t = (t[0], 0, 0, t[3], t[4] + dx, t[5])
                    for u in mrev.get(mg, ()):
                        fit_shift['U+%04X' % u] = round(dx, 1)
            else:
                # 升に収まらない字は、升の中央に縮める（平たい字は横だけ）
                s_ = (width - 2 * FIT_MARGIN) / iw
                sy_ = 1.0 if ih < 200 else s_
                cx, cy = (b0[0] + b0[2]) / 2, (b0[1] + b0[3]) / 2
                t = (t[0] * s_, 0, 0, t[3] * sy_, (t[4] - cx) * s_ + width / 2, (t[5] - cy) * sy_ + cy)
                for u in mrev.get(mg, ()):
                    fit_scale['U+%04X' % u] = [round(s_, 4), round(sy_, 4)]
        cs = make_charstring(path, t, width, td.FDArray[new_fd].Private, gsubrs)
        b = tr_bounds(pb, t)
        set_glyph(name, cs, width, b, new_fd, new=not target[mg])
        if mg in ('x', 'H', 'o', 'O', 'p', 'bar', 'hyphen', 'zero'):
            blue[mg] = b
    report['marks_moved'] = marks_moved
    report['fit_shift'] = fit_shift
    report['fit_scale'] = fit_scale

    # ---- 半角の — をつなぐ字形（始まり・中間・終わり。仕様書 4.5） ----------------------------
    # Monaspace の — は升目の左右に余白がある。つながる側の端を升目の端まで延ばした長方形を作る
    dash_name = mnames[mcm[CP_DASH]]
    db = tr_bounds(simplify(record(mgs, mcm[CP_DASH])).bounds, (MSCALE, 0, 0, MSCALE, 0, 0))
    dash_var = {}
    for kind, x0, x1 in (('init', db[0], HALF), ('medi', 0, HALF), ('fina', 0, db[2])):
        rp = RecordingPen()
        rp.moveTo((x0, db[1]))
        rp.lineTo((x1, db[1]))
        rp.lineTo((x1, db[3]))
        rp.lineTo((x0, db[3]))
        rp.closePath()
        ng = alloc()
        cs = make_charstring(rp, (1, 0, 0, 1, 0, 0), HALF, td.FDArray[new_fd].Private, gsubrs)
        set_glyph(ng, cs, HALF, (x0, db[1], x1, db[3]), new_fd, new=True)
        dash_var[kind] = ng
    report['dash_variants'] = dash_var

    # ---- 半角の ·：土台の点を升目の中央（点の中心の高さ 380）に移す --------------------------------
    mid_src = base['cmap'].getBestCmap()[MIDDLE_DOT]   # 重複の統合で付け替わっている場合がある
    mrec = record(bgs, mid_src)
    mb_ = rec_bounds(mrec)
    t_mid = (1, 0, 0, 1, HALF / 2 - (mb_[0] + mb_[2]) / 2, EM_CENTER_Y - (mb_[1] + mb_[3]) / 2)
    mid_name = alloc()
    cs = make_charstring(simplify(mrec), t_mid, HALF, td.FDArray[new_fd].Private, gsubrs)
    set_glyph(mid_name, cs, HALF, tr_bounds(mb_, t_mid), new_fd, new=True)
    report['middle_dot'] = dict(src=mid_src, center=[HALF / 2, EM_CENTER_Y])

    # ---- Monaspace の字形と記号を組み合わせて、Monaspace にない欧文の字を作る ------------------
    mgo_set = set(mgo)
    xh_top = rec_bounds(record(mgs, mcm[ord('x')]))[3]

    def composition(u):
        """u を「Monaspace にある字 + Monaspace にある結合記号」に分ける。分けられなければ None"""
        nfd = ud.normalize('NFD', chr(u))
        for k in range(len(nfd), 0, -1):
            c = ud.normalize('NFC', nfd[:k])
            if len(c) == 1 and ord(c) != u and ord(c) in mcm:
                rest = [ord(m) for m in nfd[k:]]
                if all(m in mcm and ud.category(chr(m)) == 'Mn' for m in rest):
                    return ord(c), tuple(rest)
                return None
        return None

    def compose(bu, marks):
        # 上に記号が付く i・j は、点のない ı・ȷ を使う
        if bu in (0x69, 0x6A) and any(rec_bounds(record(mgs, mcm[m]))[1] >= 0 for m in marks):
            alt = 0x131 if bu == 0x69 else 0x237
            if alt in mcm:
                bu = alt
        p = pathops.Path()
        record(mgs, mcm[bu]).replay(p.getPen())
        p.simplify(fix_winding=True)
        bot, top = p.bounds[1], p.bounds[3]
        for m in marks:
            mg = mcm[m]
            if top > xh_top + 150 and mg + '.case' in mgo_set:
                mg = mg + '.case'          # 大文字や記号付きの字の上では高い位置の記号を使う
            r = record(mgs, mg)
            mb = rec_bounds(r)
            if mb[1] >= 0:
                dy = max(0, top + MARK_GAP - mb[1])
            else:
                dy = min(0, bot - MARK_GAP - mb[3])
            q = pathops.Path()
            r.replay(TransformPen(q.getPen(), (1, 0, 0, 1, 0, dy)))
            q.simplify(fix_winding=True)
            p = pathops.op(p, q, pathops.PathOp.UNION, fix_winding=True)
            bot, top = min(bot, mb[1] + dy), max(top, mb[3] + dy)
        return p

    def put_composite(name, bu, marks, new=False):
        p = compose(bu, marks)
        t = (MSCALE, 0, 0, MSCALE, 0, 0)
        cs = make_charstring(p, t, HALF, td.FDArray[new_fd].Private, gsubrs)
        set_glyph(name, cs, HALF, tr_bounds(p.bounds, t), new_fd, new=new)

    for bu, ms, lg in pinyin_ligs:
        put_composite(lg, bu, ms)

    # 縮める記号の縦の中心：Monaspace の丸数字（なければ ○）の中心に合わせる
    for cu in (0x2460, 0x25CB):
        if cu in mcm:
            cb = tr_bounds(rec_bounds(record(mgs, mcm[cu])), (MSCALE, 0, 0, MSCALE, 0, 0))
            sym_center = (cb[1] + cb[3]) / 2
            break
    else:
        sym_center = EM_CENTER_Y
    report['symbol_center_y'] = round(sym_center, 1)
    ib_cap = blue['H'][3]                       # 欧文の大文字の高さ
    lat_stem = blue['bar'][2] - blue['bar'][0]  # 欧文の縦線の太さ

    # ---- cmap を確定する ------------------------------------------------------------
    for st in base['cmap'].tables:
        if st.format == 14:
            continue
        for u, mg in mcm.items():
            if st.format == 4 and u > 0xFFFF:
                continue
            st.cmap[u] = mnames[mg]
        st.cmap[MIDDLE_DOT] = mid_name

    # ---- Monaspace の GSUB と GDEF を統合する ----------------------------------------
    fake = TTFont()
    fake.setGlyphOrder([mnames[g] for g in mgo])
    mg_gsub = newTable('GSUB')
    mg_gsub.decompile(mono['GSUB'].compile(mono), fake)
    off = len(base['GSUB'].table.LookupList.Lookup)
    BT = base['GSUB'].table
    for l in mg_gsub.table.LookupList.Lookup:
        for st in l.SubTable:
            st = real(st)
            if st.LookupType in (5, 6):
                from otlutil import chain_records
                for r in chain_records(st):
                    r.LookupListIndex += off
        BT.LookupList.Lookup.append(l)
    BT.LookupList.LookupCount = len(BT.LookupList.Lookup)
    MT = mg_gsub.table
    rename = {t_: 'rlig' for t_ in lig_feats}
    mdefault = defaultdict(list)
    mlang = defaultdict(lambda: defaultdict(list))
    for sr in MT.ScriptList.ScriptRecord:
        if sr.ScriptTag not in ('DFLT', 'latn', 'cyrl', 'grek'):
            continue
        if sr.Script.DefaultLangSys:
            for i in sr.Script.DefaultLangSys.FeatureIndex:
                fr = MT.FeatureList.FeatureRecord[i]
                tag = rename.get(fr.FeatureTag, fr.FeatureTag)
                for li in fr.Feature.LookupListIndex:
                    if li + off not in mdefault[tag]:
                        mdefault[tag].append(li + off)
        for lr in sr.Script.LangSysRecord:
            for i in lr.LangSys.FeatureIndex:
                fr = MT.FeatureList.FeatureRecord[i]
                if fr.FeatureTag != 'locl':
                    continue
                for li in fr.Feature.LookupListIndex:
                    if li + off not in mlang[(sr.ScriptTag, lr.LangSysTag)]['locl']:
                        mlang[(sr.ScriptTag, lr.LangSysTag)]['locl'].append(li + off)
    # 空の lookup を指す言語は外す
    FR = BT.FeatureList.FeatureRecord
    newfeat = {}
    extended = set()

    def add_to_langsys(ls, tag, lookups):
        for i in ls.FeatureIndex:
            if FR[i].FeatureTag == tag:
                if id(FR[i]) not in extended:
                    FR[i].Feature.LookupListIndex = sorted(set(FR[i].Feature.LookupListIndex) | set(lookups))
                    FR[i].Feature.LookupCount = len(FR[i].Feature.LookupListIndex)
                    extended.add(id(FR[i]))
                return
        key = (tag, tuple(lookups))
        if key not in newfeat:
            fr = ot.FeatureRecord()
            fr.FeatureTag = tag
            fr.Feature = ot.Feature()
            fr.Feature.FeatureParams = None
            fr.Feature.LookupListIndex = sorted(lookups)
            fr.Feature.LookupCount = len(lookups)
            FR.append(fr)
            newfeat[key] = len(FR) - 1
        ls.FeatureIndex.append(newfeat[key])

    import copy
    for sr in BT.ScriptList.ScriptRecord:
        lss = [sr.Script.DefaultLangSys] + [l.LangSys for l in sr.Script.LangSysRecord]
        for ls in lss:
            if ls is None:
                continue
            for tag, lks in mdefault.items():
                if lks:
                    add_to_langsys(ls, tag, lks)
        # Monaspace の言語別の locl（トルコ語など）
        for (stag, ltag), d in mlang.items():
            if stag != sr.ScriptTag or not d['locl']:
                continue
            if any(l.LangSysTag == ltag for l in sr.Script.LangSysRecord):
                continue
            nls = ot.LangSys()
            nls.LookupOrder = None
            nls.ReqFeatureIndex = 0xFFFF
            nls.FeatureIndex = []
            dfl = sr.Script.DefaultLangSys
            base_locl = []
            for i in dfl.FeatureIndex:
                if FR[i].FeatureTag == 'locl':
                    base_locl = list(FR[i].Feature.LookupListIndex)
                else:
                    nls.FeatureIndex.append(i)
            fr = ot.FeatureRecord()
            fr.FeatureTag = 'locl'
            fr.Feature = ot.Feature()
            fr.Feature.FeatureParams = None
            fr.Feature.LookupListIndex = sorted(set(base_locl) | set(d['locl']))
            fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)
            FR.append(fr)
            nls.FeatureIndex.append(len(FR) - 1)
            lr = ot.LangSysRecord()
            lr.LangSysTag = ltag
            lr.LangSys = nls
            sr.Script.LangSysRecord.append(lr)
        sr.Script.LangSysRecord.sort(key=lambda r: r.LangSysTag)
        sr.Script.LangSysCount = len(sr.Script.LangSysRecord)
    # 縦書き用の字形の引き継ぎ（新しい字形 → 土台の縦書き用の字形）
    for tag, mp_ in carry.items():
        if not mp_:
            continue
        lk = ot.Lookup()
        lk.LookupType = 1
        lk.LookupFlag = 0
        sst = ot.SingleSubst()
        sst.Format = 2
        sst.mapping = {mnames[mg]: v for mg, v in mp_.items()}
        if mcm[CP_DASH] in mp_:
            for vg in dash_var.values():      # つなぐ字形も縦書きでは土台の縦書き用の字形にする
                sst.mapping[vg] = mp_[mcm[CP_DASH]]
        lk.SubTable = [sst]
        lk.SubTableCount = 1
        BT.LookupList.Lookup.append(lk)
        BT.LookupList.LookupCount = len(BT.LookupList.Lookup)
        li_new = len(BT.LookupList.Lookup) - 1
        for fr in FR:
            if fr.FeatureTag == tag:
                fr.Feature.LookupListIndex = sorted(set(fr.Feature.LookupListIndex) | {li_new})
                fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)

    def add_lookup(lk, tag=None):
        BT.LookupList.Lookup.append(lk)
        BT.LookupList.LookupCount = len(BT.LookupList.Lookup)
        li_new = len(BT.LookupList.Lookup) - 1
        if tag:
            for fr in FR:
                if fr.FeatureTag == tag:
                    fr.Feature.LookupListIndex = sorted(set(fr.Feature.LookupListIndex) | {li_new})
                    fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)
        return li_new

    def new_lookup(ltype, sub):
        lk = ot.Lookup()
        lk.LookupType = ltype
        lk.LookupFlag = 0
        lk.SubTable = [sub]
        lk.SubTableCount = 1
        return lk

    def coverage(glyphs):
        c = ot.Coverage()
        c.glyphs = sorted(set(glyphs), key=lambda g: gid_of[g])
        return c

    # 注音符号の後ろの結合記号を、位置合わせ用の土台の字形（複製）に切り替える
    if mark_copy:
        s1 = ot.SingleSubst()
        s1.mapping = dict(mark_copy)
        si = add_lookup(new_lookup(1, s1))
        cx_ = ot.ChainContextSubst()
        cx_.Format = 3
        cx_.BacktrackGlyphCount = 1
        cx_.BacktrackCoverage = [coverage(bopo_bases | set(mark_copy.values()))]
        cx_.InputGlyphCount = 1
        cx_.InputCoverage = [coverage(mark_copy)]
        cx_.LookAheadGlyphCount = 0
        cx_.LookAheadCoverage = []
        rr = ot.SubstLookupRecord()
        rr.SequenceIndex = 0
        rr.LookupListIndex = si
        cx_.SubstCount = 1
        cx_.SubstLookupRecord = [rr]
        add_lookup(new_lookup(6, cx_), 'ccmp')

    # ピンインの Ê̄ Ê̌ ê̄ ê̌ を合成済みの字形にする（Monaspace の ccmp が記号を .case に替えた後でも働くように両方を登録）
    if pinyin_ligs:
        import itertools
        lsub = ot.LigatureSubst()
        lsub.ligatures = {}
        for bu, ms, lg in pinyin_ligs:
            variants = []
            for m in ms:
                v = [mnames[mcm[m]]]
                if mcm[m] + '.case' in mnames:
                    v.append(mnames[mcm[m] + '.case'])
                variants.append(v)
            for combo in itertools.product(*variants):
                lig_ = ot.Ligature()
                lig_.LigGlyph = lg
                lig_.Component = list(combo)
                lig_.CompCount = len(combo) + 1
                lsub.ligatures.setdefault(mnames[mcm[bu]], []).append(lig_)
        add_lookup(new_lookup(4, lsub), 'ccmp')

    # ---- 中国語の約物（仕様書 4.5） ------------------------------------------------------------
    from fontTools.misc.psCharStrings import T2CharString as _T2

    def clone_glyph(src):
        c = cs_all[src]
        c.decompile()
        ng = alloc()
        c2 = _T2(program=list(c.program), private=c.private, globalSubrs=gsubrs)
        old_h, old_v = hm[src], vm[src]
        set_glyph(ng, c2, old_h[0], None, td.FDSelect[gid_of[src]], new=True)
        hm[ng], vm[ng] = old_h, old_v
        if src in vorg.VOriginRecords:
            vorg.VOriginRecords[ng] = vorg.VOriginRecords[src]
        return ng

    # 全角の破折号をまとめた字形の複製（cv98 用。字幅 2000・3000）。元の字形は ⸺ ⸻ として半角に縮める
    width_override = {}
    dash_full = {}
    for n_, lg in dash_ligs.items():
        ng = clone_glyph(lg)
        dash_full[n_] = ng
        width_override[ng] = FULL * n_

    # — が2つ以上続くとき、つながる側を延ばした字形にする（ccmp。合字なし版でも働く）
    def single(mp):
        s_ = ot.SingleSubst()
        s_.mapping = dict(mp)
        return add_lookup(new_lookup(1, s_))

    li_init = single({dash_name: dash_var['init']})
    li_medi = single({dash_name: dash_var['medi']})
    li_fina = single({dash_name: dash_var['fina']})
    chain_subs = []
    prev = {dash_name, dash_var['init'], dash_var['medi']}
    for bt, la, li_ in (([prev], [{dash_name}], li_medi), ([prev], [], li_fina), ([], [{dash_name}], li_init)):
        cx_ = ot.ChainContextSubst()
        cx_.Format = 3
        cx_.BacktrackGlyphCount = len(bt)
        cx_.BacktrackCoverage = [coverage(x) for x in bt]
        cx_.InputGlyphCount = 1
        cx_.InputCoverage = [coverage({dash_name})]
        cx_.LookAheadGlyphCount = len(la)
        cx_.LookAheadCoverage = [coverage(x) for x in la]
        rr = ot.SubstLookupRecord()
        rr.SequenceIndex = 0
        rr.LookupListIndex = li_
        cx_.SubstCount = 1
        cx_.SubstLookupRecord = [rr]
        chain_subs.append(cx_)
    lk = ot.Lookup()
    lk.LookupType = 6
    lk.LookupFlag = 0
    lk.SubTable = chain_subs
    lk.SubTableCount = len(chain_subs)
    add_lookup(lk, 'ccmp')
    report['dash_join_lookups'] = [li_init, li_medi, li_fina, len(BT.LookupList.Lookup) - 1]

    def add_feature_all(tag, lookups):
        for sr in BT.ScriptList.ScriptRecord:
            for ls in [sr.Script.DefaultLangSys] + [l.LangSys for l in sr.Script.LangSysRecord]:
                if ls is not None:
                    add_to_langsys(ls, tag, lookups)

    cm_cp = base['cmap'].getBestCmap()
    cv = {}
    # cv96：引用符
    cv['cv96'] = [single({cm_cp[u]: cp_base[u] for u in CP_QUOTES})]
    # cv97：省略号
    cv['cv97'] = [single({cm_cp[CP_ELLIPSIS]: cp_base[CP_ELLIPSIS]})]
    # cv98：破折号。半角の —（つなぐ字形を含む）を土台の全角の — にし、続く2つ・3つを1つの字形にまとめる
    m98 = {g: cp_base[CP_DASH] for g in [dash_name] + list(dash_var.values())}
    for n_, u in ((2, 0x2E3A), (3, 0x2E3B)):
        if n_ in dash_full and u in cm_cp:
            m98[cm_cp[u]] = dash_full[n_]
    lsub = ot.LigatureSubst()
    lsub.ligatures = {cp_base[CP_DASH]: []}
    for n_ in sorted(dash_full, reverse=True):
        lig_ = ot.Ligature()
        lig_.LigGlyph = dash_full[n_]
        lig_.Component = [cp_base[CP_DASH]] * (n_ - 1)
        lig_.CompCount = n_
        lsub.ligatures[cp_base[CP_DASH]].append(lig_)
    cv['cv98'] = [single(m98), add_lookup(new_lookup(4, lsub))]
    for tag, lks in cv.items():
        add_feature_all(tag, lks)
    # 縦書き：土台には — の縦書き用の字形がなく、アプリが土台の — を回転して表示する。
    # 半角の —（つなぐ字形を含む）を土台の — に戻し、2つ・3つ続くときは土台と同じく1つの字形にまとめる
    for fr in FR:
        if fr.FeatureTag in ('vert', 'vrt2'):
            fr.Feature.LookupListIndex = sorted(set(fr.Feature.LookupListIndex) | set(cv['cv98']))
            fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)
    report['cv'] = {k: v for k, v in cv.items()}
    report['dash_full'] = {str(k): v for k, v in dash_full.items()}


    # GDEF：Monaspace の字形の分類を足す
    if 'GDEF' in mono:
        mg_gdef = newTable('GDEF')
        mg_gdef.decompile(mono['GDEF'].compile(mono), fake)
        bgd = base['GDEF'].table
        mcd = getattr(mg_gdef.table, 'GlyphClassDef', None)
        if mcd:
            if getattr(bgd, 'GlyphClassDef', None) is None:
                bgd.GlyphClassDef = ot.GlyphClassDef()
                bgd.GlyphClassDef.classDefs = {}
            for g, c in mcd.classDefs.items():
                if g != '.notdef':
                    bgd.GlyphClassDef.classDefs[g] = c
        for ng in mark_copy.values():
            bgd.GlyphClassDef.classDefs[ng] = 3
        mac = getattr(mg_gdef.table, 'MarkAttachClassDef', None)
        if mac and mac.classDefs:
            raise SystemExit('MarkAttachClassDef の統合は未対応')
        mgs_def = getattr(mg_gdef.table, 'MarkGlyphSetsDef', None)
        if mgs_def and mgs_def.Coverage:
            # 土台には絞り込み集合がないので、番号を変えずにそのまま移す
            if getattr(bgd, 'MarkGlyphSetsDef', None) and bgd.MarkGlyphSetsDef.Coverage:
                raise SystemExit('MarkGlyphSetsDef の統合は未対応')
            bgd.MarkGlyphSetsDef = mgs_def
            bgd.Version = max(bgd.Version, 0x00010002)
            if not hasattr(bgd, 'MarkAttachClassDef'):
                bgd.MarkAttachClassDef = None
            if not hasattr(bgd, 'AttachList'):
                bgd.AttachList = None
            if not hasattr(bgd, 'LigCaretList'):
                bgd.LigCaretList = None

    # ---- 字幅を 0・500・1000 にそろえる --------------------------------------------
    cm_now = {}
    for st in base['cmap'].tables:
        if st.format != 14:
            cm_now.update(st.cmap)
    rev = defaultdict(set)
    for u, g in cm_now.items():
        rev[g].add(u)
    mono_names = set(mnames.values())
    jmo_vt = set()
    gt = base['GSUB'].table
    gfeats = feature_lookups(gt)
    for tag in ('vjmo', 'tjmo'):
        for li in gfeats.get(tag, ()):
            jmo_vt |= lookup_outputs(gt.LookupList.Lookup, li)

    def desired(g):
        if g in width_override:
            return width_override[g]
        us = rev.get(g)
        w = hm[g][0]
        if not us:
            if w in (0, HALF, FULL):
                return w
            if w == 920:
                return FULL
            return HALF if w < 750 else FULL
        ws = set()
        for u in us:
            if is_hangul(u) and w == 920:
                ws.add(FULL)
            elif is_zero_width(u) and w == 0:
                ws.add(0)
            elif eaw(u) in 'WF':
                ws.add(FULL)
            else:
                ws.add(HALF)
        return ws

    shifted = scaled = cloned = 0
    scaled_names = []
    composed = []
    emboldened = {}
    for g in list(order):
        if g in mono_names or g == '.notdef':
            continue
        w = hm[g][0]
        want = desired(g)
        if isinstance(want, set):
            if len(want) > 1:
                # 幅の違う文字が1つの字形を共有している：半角側の文字に複製を割り当てる
                half_us = [u for u in rev[g] if eaw(u) not in 'WF']
                ng = alloc()
                src = cs_all[g]
                src.decompile()
                from fontTools.misc.psCharStrings import T2CharString
                c2 = T2CharString(program=list(src.program), private=src.private, globalSubrs=gsubrs)
                fdi = td.FDSelect[gid_of[g]]
                set_glyph(ng, c2, w, (hm[g][1], 0, 0, VORG_Y - vm[g][1]), fdi, new=True)
                vorg.VOriginRecords[ng] = vorg.VOriginRecords.get(g, VORG_Y)
                for st in base['cmap'].tables:
                    if st.format == 14:
                        continue
                    for u in half_us:
                        if u in st.cmap:
                            st.cmap[u] = ng
                rev[ng] = set(half_us)
                rev[g] -= set(half_us)
                cloned += 1
                for gg, ww in ((g, FULL), (ng, HALF)):
                    pass
                want_list = [(g, FULL), (ng, HALF)]
            else:
                want_list = [(g, next(iter(want)))]
        else:
            want_list = [(g, want)]
        for gg, ww in want_list:
            w = hm[gg][0]
            if w == 0 and ww == 0 and gg in jmo_vt:
                # 字母の母音・終声は、初声の升目が 920→1000 に広がった分だけ左へ戻す
                c = cs_all[gg]
                c.decompile()
                priv = td.FDArray[td.FDSelect[gid_of[gg]]].Private
                c.program = shift_program(c.program, -40, 0, getattr(priv, 'nominalWidthX', 0),
                                          getattr(priv, 'defaultWidthX', 0))
                hm[gg] = (0, hm[gg][1] - 40)
                shifted += 1
                continue
            us_ = rev.get(gg, set())
            if ww == HALF and us_:
                comps_ = {composition(u) for u in us_}
                if len(comps_) == 1 and None not in comps_:
                    # Monaspace にない欧文（ǒ Ǖ Ǹ Ḿ など）は、Noto の字形を縮めずに Monaspace の字形と記号で作る
                    bu, ms = next(iter(comps_))
                    put_composite(gg, bu, ms)
                    composed.extend(sorted(us_))
                    continue
            if w == ww:
                continue
            gid = gid_of[gg]
            fdi = td.FDSelect[gid]
            priv = td.FDArray[fdi].Private
            nominal = getattr(priv, 'nominalWidthX', 0)
            default = getattr(priv, 'defaultWidthX', 0)
            c = cs_all[gg]
            c.decompile()
            if w == 920 and ww == FULL:
                dx = 40
            elif w == 0 and gg in jmo_vt:
                dx = -40
            elif w < ww:
                dx = (ww - w) // 2
            else:
                dx = None
            if dx is not None:
                c.program = shift_program(c.program, dx, ww, nominal, default)
                hm[gg] = (ww, hm[gg][1] + dx)
                shifted += 1
                continue
            # 縮める：升目に収め、横は中央に置く
            rec = record(bgs, gg)
            b = rec_bounds(rec)
            if b is None:
                cs = make_charstring(rec, (1, 0, 0, 1, 0, 0), ww, td.FDArray[new_fd].Private, gsubrs)
                set_glyph(gg, cs, ww, None, new_fd)
                continue
            iw, ih = b[2] - b[0], b[3] - b[1]
            sx = min(1.0, (ww * 0.9) / iw) if iw else 1.0
            cx = (b[0] + b[2]) / 2
            cy = (b[1] + b[3]) / 2
            cat = ud.category(chr(min(us_))) if us_ else 'So'
            if ih < 200:
                # 線状の字（‥ ⸺ など）：横だけ縮める
                sy = 1.0
                t = (sx, 0, 0, sy, ww / 2 - cx * sx, 0)
            elif cat == 'Nl':
                # ローマ数字：ベースラインに置き、高さは欧文の大文字に近づける（縦長になりすぎない範囲で）
                sy = min(1.0, max(sx, min(sx * NL_STRETCH, ib_cap / b[3])))
                t = (sx, 0, 0, sy, ww / 2 - cx * sx, 0)
            elif cat in ('Lu', 'Ll', 'Lt', 'Lm'):
                # 欧文の字（ℏ ℊ など）：Monaspace の欧文と同じ大きさにしてベースラインに置く
                sx = min(sx, ib_cap / NOTO_CAP)
                sy = sx
                t = (sx, 0, 0, sy, ww / 2 - cx * sx, 0)
            elif cat.startswith('L'):
                # 半角のハングルなど：元の中心を保つ
                sy = sx
                t = (sx, 0, 0, sy, ww / 2 - cx * sx, cy - cy * sy)
            else:
                # 記号：大きく縮めた字ほど、縦の中心を欧文の記号の中心に寄せる
                sy = sx
                wgt = min(1.0, (1 - sy) / 0.5)
                cy_new = EM_CENTER_Y + (sym_center - EM_CENTER_Y) * wgt
                t = (sx, 0, 0, sy, ww / 2 - cx * sx, cy_new - EM_CENTER_Y * sy)
            # 縮めて細くなった線を、元の太さに近づける（字の中の空きがつぶれない範囲で）
            p = pathops.Path()
            rec.replay(TransformPen(p.getPen(), t))
            p.simplify(fix_winding=True)
            s_eff = math.sqrt(sx * sy) if ih >= 200 else 1.0
            stem0 = getattr(td.FDArray[fdi].Private, 'StdVW', 0) or 0
            if stem0 < 55:
                stem0 = 91 if bold else 69     # Generic などの FD は Dingbats の値で代える
            d = min(stem0, lat_stem) * (1 - s_eff) / 2 * EMBOLDEN_K if s_eff < 0.98 else 0
            if cat == 'Nl':
                d *= 0.6      # ローマ数字は線の間が狭いので控えめにする
            n0 = len(list(p.contours))
            used_d = 0
            while d >= 2:
                o_ = pathops.Path()
                p.draw(o_.getPen())
                o_.stroke(d * 2, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 4)
                q = pathops.op(p, o_, pathops.PathOp.UNION, fix_winding=True)
                if len(list(q.contours)) == n0:
                    p, used_d = q, d
                    break
                d *= 0.66
            if used_d:
                emboldened['U+%04X' % min(us_) if us_ else gg] = round(used_d, 1)
            cs = make_charstring(p, (1, 0, 0, 1, 0, 0), ww, td.FDArray[new_fd].Private, gsubrs)
            nb = p.bounds
            old_v = vm[gg]
            set_glyph(gg, cs, ww, nb, new_fd)
            vm[gg] = (old_v[0], VORG_Y - int(round(nb[3])))
            scaled += 1
            scaled_names.append(gg)
    report['width_shifted'] = shifted
    report['width_scaled'] = scaled
    report['composed_from_monaspace'] = ''.join(map(chr, composed))
    report['emboldened'] = emboldened
    report['width_cloned'] = cloned
    log('widths: shifted', shifted, 'scaled', scaled, 'cloned', cloned)

    # ---- 東南アジアの文字（仕様書 4.3・5.2・6.2） ------------------------------------------
    def cs_bounds(name):
        bp = BoundsPen(None)
        c = cs_all[name]
        c.decompile()
        c.draw(bp)
        return bp.bounds

    sea_fds = sea.port(base, dict(
        weight=a.weight, src=SRC, ps=nm['ps'], set_glyph=set_glyph, alloc=alloc, td=td, gsubrs=gsubrs,
        make_charstring=make_charstring, simplify=simplify, record=record, tr_bounds=tr_bounds,
        dotted=base['cmap'].getBestCmap()[0x25CC], cs_bounds=cs_bounds), report)
    log('sea ported', {k: v['glyphs'] for k, v in report['sea'].items()})

    # ---- 通貨記号 ------------------------------------------------------------------
    def port_extra(path, u, mode):
        f = TTFont(path.format(w=a.weight))
        gname = f.getBestCmap()[u]
        rec = record(f.getGlyphSet(), gname)
        p = simplify(rec)
        b = p.bounds
        adv = f['hmtx'][gname][0]
        if mode == 'mono':
            s_ = min(HALF / adv, (HALF * 0.9) / (b[2] - b[0]))
        elif mode == 'bengali':
            s_ = min(0.85, (HALF * 0.9) / (b[2] - b[0]))
        else:
            s_ = min(1.0, (HALF * 0.9) / (b[2] - b[0]))
        cx = (b[0] + b[2]) / 2
        t = (s_, 0, 0, s_, HALF / 2 - cx * s_, 0)
        name = alloc()
        cs = make_charstring(p, t, HALF, td.FDArray[new_fd].Private, gsubrs)
        set_glyph(name, cs, HALF, tr_bounds(b, t), new_fd, new=True)
        for st in base['cmap'].tables:
            if st.format in (4, 12):
                st.cmap[u] = name
        return name

    cm_now = {}
    for st in base['cmap'].tables:
        if st.format != 14:
            cm_now.update(st.cmap)
    added_cur = []
    for u in (0x20A8, 0x20AD, 0x20BC, 0x20BE):
        if u not in cm_now:
            port_extra(PATHS['notomono'], u, 'mono')
            added_cur.append(u)
    if 0x17DB not in cm_now:
        port_extra(PATHS['khmer'], 0x17DB, 'khmer')
        added_cur.append(0x17DB)
    if 0x09F3 not in cm_now:
        port_extra(PATHS['bengali'], 0x09F3, 'bengali')
        added_cur.append(0x09F3)
    report['currency_added'] = ['U+%04X' % u for u in added_cur]

    # ---- U+3000 の可視化 ------------------------------------------------------------
    if not a.hs:
        f = TTFont(PATHS['udev'])
        gname = f.getBestCmap()[0x3000]
        upm = f['head'].unitsPerEm
        rec = record(f.getGlyphSet(), gname)
        p = simplify(rec)
        s_ = FULL / upm
        if bold:
            # Bold 用は線を太らせる（Noto の Regular と Bold の縦画の差の半分ほど）
            thick = 14 / s_
            outline = pathops.Path()
            p.draw(outline.getPen())
            outline.stroke(thick * 2, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 4)
            p = pathops.op(p, outline, pathops.PathOp.UNION, fix_winding=True)
        g3000 = cm_now[0x3000]
        t = (s_, 0, 0, s_, 0, 0)
        cs = make_charstring(p, t, FULL, td.FDArray[new_fd].Private, gsubrs)
        old_v = vm[g3000]
        set_glyph(g3000, cs, FULL, tr_bounds(p.bounds, t), new_fd)
        vm[g3000] = (old_v[0], VORG_Y - int(round(tr_bounds(p.bounds, t)[3])))
        report['u3000'] = 'visible'
    else:
        report['u3000'] = 'blank'

    # ---- 移植した字の FD のヒント情報 ---------------------------------------------------
    def ib(v):
        return int(round(v))
    xh, xo = ib(blue['x'][3]), ib(blue['o'][3])
    ch, co = ib(blue['H'][3]), ib(blue['O'][3])
    bo = ib(blue['o'][1])
    de = ib(blue['p'][1])
    pv.BlueValues = [min(bo, -1), 0, xh, max(xo, xh + 1), ch, max(co, ch + 1)]
    pv.OtherBlues = [de, de + 1] if de < -1 else []
    pv.BlueScale = 0.039625
    pv.BlueShift = 7
    pv.BlueFuzz = 0
    pv.StdVW = ib(blue['bar'][2] - blue['bar'][0])
    pv.StdHW = ib(blue['hyphen'][3] - blue['hyphen'][1])
    pv.LanguageGroup = 0
    pv.ExpansionFactor = 0.06
    if not pv.OtherBlues:
        del pv.OtherBlues
    report['blue'] = dict(BlueValues=pv.BlueValues, StdVW=pv.StdVW, StdHW=pv.StdHW)

    # ---- メタデータ -------------------------------------------------------------------
    base.setGlyphOrder(order)
    td.charset = list(order)
    os2 = base['OS/2']
    os2.achVendID = VENDOR
    os2.xAvgCharWidth = HALF
    os2.usWeightClass = 700 if bold else 400
    os2.fsSelection = (os2.fsSelection & ~0b1100001) | (0b100000 if bold else 0b1000000)
    os2.sxHeight = xh
    os2.sCapHeight = ch
    os2.panose.bFamilyType = 2
    os2.panose.bProportion = 9
    os2.panose.bWeight = 8 if bold else 5
    base['head'].macStyle = (base['head'].macStyle & ~1) | (1 if bold else 0)
    base['head'].fontRevision = float(VERSION)
    base['post'].isFixedPitch = 1
    base['post'].formatType = 3.0
    os2.recalcUnicodeRanges(base)
    rng = os2.getUnicodeRanges()
    rng.discard(16)          # ベンガル文字（৳ の1字だけ）は立てない
    rng |= {24, 25, 74, 80}  # タイ・ラオス・ミャンマー・クメール（仕様書 7.3）
    os2.setUnicodeRanges(rng)
    os2.ulCodePageRange1 |= 1 << 16   # タイ語（874）

    copyrights = [
        'Copyright 2026 %s %s' % (AUTHOR, REPO_URL),
        'Noto Sans Mono CJK: © 2014-2021 Adobe (http://www.adobe.com/).',
        'Monaspace: Copyright (c) 2023, GitHub https://github.com/githubnext/monaspace, '
        'with Reserved Font Name "Monaspace" (Argon, Neon, Xenon, Radon, Krypton).',
        'UDEV Gothic: Copyright (c) 2022 Yuko OTAWARA, with Reserved Font Name "UDEV Gothic".',
    ]
    extra_src = [(PATHS['notomono'].format(w=a.weight), 'Noto Sans Mono'),
                 (PATHS['bengali'].format(w=a.weight), 'Noto Sans Bengali')]
    for cfg in sea.SCRIPTS:
        extra_src.append((sea.path_for(cfg['key'], a.weight, SRC), 'Noto Sans ' + cfg['fd']))
    for path_, label in extra_src:
        c = TTFont(path_, lazy=True)['name'].getDebugName(0)
        copyrights.append('%s: %s' % (label, c))
    copyright_ = ' '.join(copyrights)
    lic = ('This Font Software is licensed under the SIL Open Font License, Version 1.1. '
           'This license is available with a FAQ at: https://openfontlicense.org')
    name = newTable('name')
    name.names = []
    entries = {
        0: copyright_,
        1: nm['family'],
        2: nm['style'],
        3: '%s;%s;%s' % (VERSION, VENDOR, nm['ps']),
        4: nm['full'],
        5: 'Version %s' % VERSION,
        6: nm['ps'],
        8: AUTHOR,          # Manufacturer
        9: AUTHOR,          # Designer
        11: REPO_URL,       # Vendor URL
        12: AUTHOR_URL,     # Designer URL
        13: lic,
        14: 'https://openfontlicense.org',
    }
    for nid, sv in entries.items():
        name.setName(sv, nid, 3, 1, 0x409)
        if nid in (1, 2, 3, 4, 5, 6):
            name.setName(sv, nid, 1, 0, 0)
    name.setName(nm['zh'], 1, 3, 1, 0x0804)        # 簡体字中国語のファミリー名
    name.setName(nm['zh_full'], 4, 3, 1, 0x0804)
    base['name'] = name

    cff.fontNames = [nm['ps']]
    td.FullName = nm['full']
    td.FamilyName = nm['family']
    td.Weight = 'Bold' if bold else 'Regular'
    td.Notice = '%s. Licensed under the SIL Open Font License, Version 1.1.' % nm['family'].split(' NL')[0].split(' HS')[0]
    td.Copyright = copyright_[:500]
    td.version = VERSION
    td.CIDFontVersion = float(VERSION)
    for attr in ('UniqueID', 'XUID'):
        if hasattr(td, attr):
            delattr(td, attr)

    # ---- 書き出し ------------------------------------------------------------------------
    os.makedirs(a.out, exist_ok=True)
    tmp = os.path.join(a.out, nm['ps'] + '.tmp.otf')
    out = os.path.join(a.out, nm['ps'] + '.otf')
    newglyphs = [g for g in order if td.FDSelect[order.index(g)] == new_fd] if False else None
    fd_list = td.FDSelect.gidArray
    hint_fds = {new_fd} | set(sea_fds)
    hint_list = [order[i] for i, f_ in enumerate(fd_list) if f_ in hint_fds]
    report['latin_fd_glyphs'] = len(hint_list)
    report['glyph_count'] = len(order)
    if len(order) > 65535:
        raise SystemExit('glyph count exceeded: %d' % len(order))
    log('glyph count', len(order), 'latin fd', len(hint_list))
    sort_features(base['GSUB'].table)
    sort_features(base['GPOS'].table)
    report['features'] = sorted({fr.FeatureTag for fr in base['GSUB'].table.FeatureList.FeatureRecord})
    report['gpos_features'] = sorted({fr.FeatureTag for fr in base['GPOS'].table.FeatureList.FeatureRecord})
    report['coverages_sorted'] = sort_coverages(base)
    log('coverages sorted', report['coverages_sorted'])
    base.save(tmp)
    log('saved', tmp)
    if not a.no_hint:
        lst = os.path.join(a.out, nm['ps'] + '.hint.txt')
        with open(lst, 'w') as fh:
            fh.write(','.join(hint_list))   # otfautohint はカンマ区切りで読む
        from afdko.otfautohint.__main__ import main as autohint
        rc = autohint(['--glyphs-file', lst, '--decimal', '-p', '1', tmp])
        os.remove(lst)
        log('autohint done', rc)
    f = TTFont(tmp)
    cffsubr.subroutinize(f)
    f.save(out)
    os.remove(tmp)
    log('wrote', out, os.path.getsize(out))
    import json
    with open(os.path.join(a.out, nm['ps'] + '.build.json'), 'w') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
