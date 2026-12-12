#!/usr/bin/env python3
"""源气等宽（Yuanqi Mono）· 源灯等宽（Yuandeng Mono）构建脚本

以 Genspace 2.000 的 build.py 为基础。用 Fontra Pak 内置的 Python 3.13 和 fontTools 运行（tools/fpython）。
用法：fpython build.py --family argon|neon --weight Regular|Bold [--nl] [--hs] --out DIR
argon → 源气等宽（Monaspace Argon），neon → 源灯等宽（Monaspace Neon）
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

# 来源字体放在仓库的 sources/ 或其上一级的 sources/ 中，也可用 SOURCES_DIR 指定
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
# 中文标点。保留基础字体的全角字形，用 cv96–cv98 切换
CP_QUOTES = (0x201C, 0x201D, 0x2018, 0x2019)
CP_ELLIPSIS = 0x2026
CP_DASH = 0x2014
CP_KEEP = set(CP_QUOTES) | {CP_ELLIPSIS, CP_DASH}
MIDDLE_DOT = 0x00B7
MSCALE = 500 / 1240            # Monaspace（UPM 2000，字宽 1240）→ 半角 500。横竖倍率相同
LINE_TOP, LINE_BOTTOM = 1160, -288
VORG_Y = 880
EM_CENTER_Y = 380              # (880 + -120) / 2
OVERHANG_TOL = 10              # 超出方格的容许量（分配给字符的字形）
FIT_MARGIN = 10                # 缩小放不进方格的字时左右的余量
MARK_GAP = 70                  # 合成字中符号之间的间距（Monaspace 单位）
NL_STRETCH = 1.5               # 缩小罗马数字时允许的纵横比（纵/横）
EMBOLDEN_K = 0.5               # 加粗因缩小而变细的笔画的比例
NOTO_CAP = 735                 # Noto Sans Mono CJK 拉丁大写字母的高度（SC 相同）

# 不移植的 Monaspace 符号
KEEP_SYMBOLS = set(map(ord, '☐☑☒✔✗✘❯❱➤⚡⚫⚪☰✕✖❮❰'))


# 为不超过字形数上限而额外去掉的符号（不够时通过增加不移植的符号来调整）
EXTRA_DROP = set(map(ord, '⏩⏪⏫⏬◽◾⬛⬜⭐⭕'      # 会显示为表情符号的全角符号
                         '⮨⮩⮪⮫⮬⮭⮮⮯'          # 装饰性箭头
                         '⮽⮾⮿⯀⯁⯂⯃⯄⯆⯈⯊⯋⯌⯍⯎⯏'  # 装饰性图形
                         '⭑⭒⭓⭔⭖⭗'))           # 小型星形、多边形


def drop_symbol(u):
    if u in EXTRA_DROP:
        return True
    if 0x1F780 <= u <= 0x1F7FF:      # 几何图形扩展
        return True
    if 0x1F800 <= u <= 0x1F8FF:      # 补充箭头 C
        return True
    if 0x1F550 <= u <= 0x1F567:      # 时钟表情符号
        return True
    if 0x1F000 <= u <= 0x1F77F:      # 其他表情符号、装饰性引号（🙶🙷🙸）
        return True
    if 0x1FBF0 <= u <= 0x1FBF9:      # 七段数字
        return True
    if 0x1D400 <= u <= 0x1D7FF:      # 双线数学字母
        return True
    if u == 0x107B2:                 # 小型大写 Y 修饰字母
        return True
    if 0xE120 <= u <= 0xE13F:        # Monaspace 内部用字形（如版本号“V1.400”）
        return True
    if (0x2600 <= u <= 0x26FF or 0x2700 <= u <= 0x27BF) and u not in KEEP_SYMBOLS:
        return True                  # 天体、易卦、骰子、装饰星形等
    return False


def eaw(u):
    return ud.east_asian_width(chr(u))


def is_hangul(u):
    return (0x1100 <= u <= 0x11FF or 0x3130 <= u <= 0x318F or 0xA960 <= u <= 0xA97F
            or 0xAC00 <= u <= 0xD7FF)


def is_zero_width(u):
    return ud.category(chr(u)) in ('Mn', 'Me')


def is_line_char(u):
    """伸缩到正好一行高度的字（制表符、方块元素、Powerline、旧式计算机符号）"""
    return 0x2500 <= u <= 0x259F or 0xE0A0 <= u <= 0xE0D7 or 0x1FB00 <= u <= 0x1FBEF


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


# ---------------------------------------------------------------------------
# 轮廓处理
# ---------------------------------------------------------------------------

def record(glyphset, name):
    rec = DecomposingRecordingPen(glyphset)
    glyphset[name].draw(rec)
    return rec


def simplify(rec):
    """返回去除重叠后的 pathops.Path"""
    path = pathops.Path()
    rec.replay(path.getPen())
    path.simplify(fix_winding=True)
    return path


def rec_bounds(rec):
    bp = BoundsPen(None)
    rec.replay(bp)
    return bp.bounds


def make_charstring(path_or_rec, transform, width, private, gsubrs):
    """变换后生成 CFF 字形。外轮廓统一为逆时针"""
    rp = RecordingPen()
    tp = TransformPen(rp, transform)
    if isinstance(path_or_rec, pathops.Path):
        path_or_rec.draw(tp)
    else:
        path_or_rec.replay(tp)
    # 先把二次曲线转为三次曲线（使转换后的控制点也纳入取整判断）
    cub = _CubicRecorder()
    rp.replay(cub)
    rp = cub
    ap = AreaPen()
    rp.replay(ap)
    exact = abs(ap.value)
    # 取整时的面积误差。细字超过 1.2% 时用 1/4 单位的坐标写出
    quantum = 1
    if exact > 1:
        ap2 = AreaPen()
        _round_replay(rp, ap2, 1)
        if abs(abs(ap2.value) - exact) / exact > 0.012:
            quantum = 4
    pen = T2CharStringPen(width, None, roundTolerance=0.5 if quantum == 1 else 0)
    target = ReverseContourPen(pen) if ap.value < 0 else pen   # 若为顺时针（TrueType 方向）则反转
    _round_replay(rp, target, quantum)
    cs = pen.getCharString(private=private, globalSubrs=gsubrs)
    return cs


class _CubicRecorder(BasePen):
    """把二次曲线转为三次曲线并记录（也支持 TrueType 全部为控制点的轮廓）"""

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
    """保留提示，把字形横向移动 dx，字宽设为 new_width"""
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
# GSUB 辅助
# ---------------------------------------------------------------------------

def iter_subtables(L):
    for i, l in enumerate(L):
        for st in l.SubTable:
            yield i, real(st)


def remap_outputs(gsub, mp):
    """改换替换输出端的字形名"""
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
    """从指定的 lookup 中去掉输入属于 bad 的替换（仅限单一替换）"""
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
    """按标签顺序重排 FeatureList（同时改写 LangSys 的编号）"""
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
# 主体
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
    ap.add_argument('--nl', action='store_true', help='无连字版')
    ap.add_argument('--hs', action='store_true', help='U+3000 不可见版')
    ap.add_argument('--out', required=True)
    ap.add_argument('--no-hint', action='store_true')
    a = ap.parse_args()
    bold = a.weight == 'Bold'
    lig = not a.nl
    nm = names_for(a.family, bold, a.nl, a.hs)
    report = {'name': nm}
    log('build', nm['ps'])

    # ---- 基础字体 ---------------------------------------------------------------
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
    selectors = set()   # 异体字选择符。subset 时不要求的话，IVS 对应表会整个被丢弃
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

    # 用于判断与原字形是否相同（含提示的指令序列、字宽和竖排数值）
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
        if drop_symbol(u) and u not in bcmap:   # 只去掉 Monaspace 独有的符号
            dropped.append(u)
            continue
        if u in bcmap and eaw(u) in 'WF':
            continue          # 全角、宽字符保留基础字体的字形
        if u == MIDDLE_DOT:
            continue          # · 由把基础字体的圆点移到半角方格中得到
        port.add(u)
    report['monaspace_dropped'] = len(dropped)

    # Texture Healing 只包含 calt 用到的部分字符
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
    # 作为替换目标保留的字形也会带 cmap，因此只保留要收录的字符
    mcm = {u: g_ for u, g_ in mono.getBestCmap().items() if u in port}
    mgo = mono.getGlyphOrder()
    mgs = mono.getGlyphSet()
    report['monaspace_glyphs'] = len(mgo) - 1
    log('monaspace subset', len(mgo), 'healing', len(healing))

    # ---- Monaspace 字形的去向（替换基础字体字形，还是新增） ----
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
                continue      # 中文标点保留基础字体的全角字形，因此不复用其位置
            # 只有使用 bg 的基础字体字符全部替换为该字形时才复用
            if all(c in port and mcm.get(c) == mg for c in brev[bg]):
                chosen = bg
                break
        if chosen:
            target[mg] = chosen
            used_bg.add(chosen)
        else:
            target[mg] = None   # 之后分配新的 CID
    reused = {v for v in target.values() if v}
    report['reused_base_glyphs'] = len(reused)

    # ---- 整理基础字体的字形 ------------------------------------------------------
    # 去掉被替换字符的 cmap（不复用的部分之后再加）
    new_cmap = dict(bcmap)
    for u in port:
        new_cmap.pop(u, None)
    for u in list(new_cmap):
        if 0xFB00 <= u <= 0xFB06:   # 删除 ﬁ 等连字
            del new_cmap[u]
    # 改写与替换后基础字体字形相同的其他字形（hwid 等所指）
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

    # 拼音合成用的连字（Ê̄ Ê̌ ê̄ ê̌）。输入字符会被替换，因此之后用 Monaspace 字形重新制作
    pinyin_ligs = []    # (基础字体字符, [符号], 连字字形)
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
                        continue   # 只处理符号会重叠的字（上方已有符号的 Ê ê）。M̄ 等靠符号定位即可
                    pinyin_ligs.append((us[0], us[1:], lg.LigGlyph))
    report['pinyin_ligatures'] = [ud.normalize('NFC', chr(b) + ''.join(map(chr, m))) for b, m, _ in pinyin_ligs]

    # 从被替换、被缩小的字形中去掉会破坏方格的替换
    replaced_inputs = set(reused)
    no_touch = set()
    for tag in ('vert', 'vrt2', 'fwid', 'aalt'):
        no_touch |= feats.get(tag, set())
    other = sorted(set(range(len(L))) - no_touch)
    n = drop_inputs(gsub, other, replaced_inputs)
    report['dropped_rules_on_replaced'] = n

    # 台湾的地区字形改用香港字形（与 Genspace 相反）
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

    # 改写 cmap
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

    # 把轮廓、字宽、竖排数值完全相同的字形合并为一个（仅限不出现在输入端的字形）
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

    # 让因替换而换成新字形的字符继承基础字体的竖排字形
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
    # 中文标点的全角字形（cv96–cv98 的输出），以及合并破折号的连字输出
    cp_base = {u: bcmap[u] for u in CP_KEEP if u in bcmap}
    keep_extra |= set(cp_base.values())
    dash_ligs = {}      # 部件数 → 基础字体的连字字形（—— → ⸺、——— → ⸻）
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

    # 求可达字形（不含 aalt）。从 aalt 中去掉不可达字形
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

    # 精简基础字体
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
    # GPOS 功能另行指定（去掉 halt、vhal）
    o.layout_features = sorted(set(keep_feats + ['aalt'] + gpos_feats))
    s.subset(base)
    for t in list(base.keys()):
        base[t]
    go = list(base.getGlyphOrder())
    report['base_glyphs_kept'] = len(go)
    log('base after subset', len(go))

    # ---- 字形数预算 --------------------------------------------------------
    new_mono = [mg for mg in mgo if mg != '.notdef' and not target[mg]]
    extra_cur = [0x20A8, 0x20AD, 0x20BC, 0x20BE, 0x17DB, 0x09F3]
    total = len(go) + len(new_mono) + len(extra_cur)
    report['glyph_total_planned'] = total
    log('planned total', total, '(new monaspace', len(new_mono), ')')
    if total > 65535:
        raise SystemExit('glyph budget exceeded: %d' % total)

    # ---- 准备 CFF -------------------------------------------------------------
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

    # 移植字符专用的字形组（FD）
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

    # ---- 注音声调符号：为定位（GPOS mark）复制并保留基础字体的组合符号 ------------
    # 基础字体的 mark 把符号放在注音符号上。若把这些符号换成 Monaspace 的字形，形状和位置
    # 会走样，因此复制替换前的字形，只在注音符号后面切换为副本（GSUB）。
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

    # ---- 移植 Monaspace 的字形 --------------------------------------------------
    mnames = {}
    for mg in mgo:
        if mg == '.notdef':
            mnames[mg] = '.notdef'
        else:
            mnames[mg] = target[mg] or alloc()
    line_mgs = {mcm[u] for u in mcm if is_line_char(u)}
    wide_mgs = {mcm[u] for u in mcm if eaw(u) in 'WF'}
    mhm = mono['hmtx'].metrics
    # 制表符纵向：把 Monaspace 的行范围对齐基础字体行的上端／下端
    lb = rec_bounds(record(mgs, mcm[0x2502]))
    ly0, ly1 = lb[1], lb[3]
    sy_line = (LINE_TOP - LINE_BOTTOM) / (ly1 - ly0)
    dy_line = LINE_BOTTOM - ly0 * sy_line
    report['line_scale_y'] = round(sy_line, 5)
    blue = {}
    # 组合符号的分类，以及允许超出方格的字形（连字和 Texture Healing 字形）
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
            # 组合符号：Monaspace 把符号画在自己的方格（0 到字宽）中，前提是用定位（GPOS）
            # 叠到前一个字上。有了基础字体的 GPOS，HarfBuzz 的自动定位就不起作用，
            # 因此直接把字形画在前一个字的方格（−500 到 0）中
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
                # 放不进方格的字缩小到方格中央（扁平的字只缩横向）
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

    # ---- 连接半角 — 的字形（开头、中间、结尾） ----------------------------
    # Monaspace 的 — 在方格左右有余白。制作把相接一端延伸到方格边缘的矩形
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

    # ---- 半角 ·：把基础字体的圆点移到方格中央（圆点中心高度 380） --------------------------------
    mid_src = base['cmap'].getBestCmap()[MIDDLE_DOT]   # 合并重复字形时可能已被改写
    mrec = record(bgs, mid_src)
    mb_ = rec_bounds(mrec)
    t_mid = (1, 0, 0, 1, HALF / 2 - (mb_[0] + mb_[2]) / 2, EM_CENTER_Y - (mb_[1] + mb_[3]) / 2)
    mid_name = alloc()
    cs = make_charstring(simplify(mrec), t_mid, HALF, td.FDArray[new_fd].Private, gsubrs)
    set_glyph(mid_name, cs, HALF, tr_bounds(mb_, t_mid), new_fd, new=True)
    report['middle_dot'] = dict(src=mid_src, center=[HALF / 2, EM_CENTER_Y])

    # ---- 组合 Monaspace 的字形和符号，制作 Monaspace 没有的拉丁字母 ------------------
    mgo_set = set(mgo)
    xh_top = rec_bounds(record(mgs, mcm[ord('x')]))[3]

    def composition(u):
        """把 u 分解为“Monaspace 中有的字 + Monaspace 中有的组合符号”。无法分解时返回 None"""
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
        # 上方带符号的 i、j 使用无点的 ı、ȷ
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
                mg = mg + '.case'          # 在大写字母和带符号的字上方使用较高位置的符号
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

    # 缩小符号的纵向中心：对齐 Monaspace 带圈数字（没有则用 ○）的中心
    for cu in (0x2460, 0x25CB):
        if cu in mcm:
            cb = tr_bounds(rec_bounds(record(mgs, mcm[cu])), (MSCALE, 0, 0, MSCALE, 0, 0))
            sym_center = (cb[1] + cb[3]) / 2
            break
    else:
        sym_center = EM_CENTER_Y
    report['symbol_center_y'] = round(sym_center, 1)
    ib_cap = blue['H'][3]                       # 拉丁大写字母的高度
    lat_stem = blue['bar'][2] - blue['bar'][0]  # 拉丁竖画的粗细

    # ---- 确定 cmap ------------------------------------------------------------
    for st in base['cmap'].tables:
        if st.format == 14:
            continue
        for u, mg in mcm.items():
            if st.format == 4 and u > 0xFFFF:
                continue
            st.cmap[u] = mnames[mg]
        st.cmap[MIDDLE_DOT] = mid_name

    # ---- 合并 Monaspace 的 GSUB 和 GDEF ----------------------------------------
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
    # 去掉指向空 lookup 的语言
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
        # Monaspace 按语言的 locl（土耳其语等）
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
    # 继承竖排字形（新字形 → 基础字体的竖排字形）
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
            for vg in dash_var.values():      # 连接用字形在竖排时也使用基础字体的竖排字形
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

    # 把注音符号后面的组合符号切换为定位用的基础字体字形（副本）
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

    # 把拼音的 Ê̄ Ê̌ ê̄ ê̌ 换成预合成字形（为了在 Monaspace 的 ccmp 把符号换成 .case 之后也生效，两种都注册）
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

    # ---- 中文标点 ------------------------------------------------------------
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

    # 合并全角破折号的字形的副本（cv98 用，字宽 2000、3000）。原字形作为 ⸺ ⸻ 缩为半角
    width_override = {}
    dash_full = {}
    for n_, lg in dash_ligs.items():
        ng = clone_glyph(lg)
        dash_full[n_] = ng
        width_override[ng] = FULL * n_

    # — 连续两个或以上时，换成相接一端延长的字形（ccmp，无连字版同样有效）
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
    # cv96：引号
    cv['cv96'] = [single({cm_cp[u]: cp_base[u] for u in CP_QUOTES})]
    # cv97：省略号
    cv['cv97'] = [single({cm_cp[CP_ELLIPSIS]: cp_base[CP_ELLIPSIS]})]
    # cv98：破折号。把半角 —（含连接字形）换成基础字体的全角 —，并把连续 2 个、3 个合并为一个字形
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
    # 竖排：基础字体没有 — 的竖排字形，由应用旋转基础字体的 — 显示。
    # 把半角 —（含连接字形）换回基础字体的 —，连续 2 个、3 个时与基础字体一样合并为一个字形
    for fr in FR:
        if fr.FeatureTag in ('vert', 'vrt2'):
            fr.Feature.LookupListIndex = sorted(set(fr.Feature.LookupListIndex) | set(cv['cv98']))
            fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)
    report['cv'] = {k: v for k, v in cv.items()}
    report['dash_full'] = {str(k): v for k, v in dash_full.items()}


    # GDEF：加入 Monaspace 字形的分类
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
            raise SystemExit('尚不支持合并 MarkAttachClassDef')
        mgs_def = getattr(mg_gdef.table, 'MarkGlyphSetsDef', None)
        if mgs_def and mgs_def.Coverage:
            # 基础字体没有标记过滤集合，因此不改编号直接移植
            if getattr(bgd, 'MarkGlyphSetsDef', None) and bgd.MarkGlyphSetsDef.Coverage:
                raise SystemExit('尚不支持合并 MarkGlyphSetsDef')
            bgd.MarkGlyphSetsDef = mgs_def
            bgd.Version = max(bgd.Version, 0x00010002)
            if not hasattr(bgd, 'MarkAttachClassDef'):
                bgd.MarkAttachClassDef = None
            if not hasattr(bgd, 'AttachList'):
                bgd.AttachList = None
            if not hasattr(bgd, 'LigCaretList'):
                bgd.LigCaretList = None

    # ---- 把字宽统一为 0、500、1000 --------------------------------------------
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
                # 不同宽度的字符共用一个字形：为半角一方分配副本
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
                # 字母的元音、收音，按初声方格从 920 扩到 1000 的量向左移回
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
                    # Monaspace 没有的拉丁字母（ǒ Ǖ Ǹ Ḿ 等）不缩小 Noto 字形，而是用 Monaspace 的字形和符号制作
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
            # 缩小：放进方格，横向居中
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
                # 线状的字（‥ ⸺ 等）：只缩横向
                sy = 1.0
                t = (sx, 0, 0, sy, ww / 2 - cx * sx, 0)
            elif cat == 'Nl':
                # 罗马数字：放在基线上，高度接近拉丁大写字母（以不过分瘦长为限）
                sy = min(1.0, max(sx, min(sx * NL_STRETCH, ib_cap / b[3])))
                t = (sx, 0, 0, sy, ww / 2 - cx * sx, 0)
            elif cat in ('Lu', 'Ll', 'Lt', 'Lm'):
                # 拉丁类字符（ℏ ℊ 等）：调成与 Monaspace 拉丁字母同样大小，放在基线上
                sx = min(sx, ib_cap / NOTO_CAP)
                sy = sx
                t = (sx, 0, 0, sy, ww / 2 - cx * sx, 0)
            elif cat.startswith('L'):
                # 半角谚文等：保持原来的中心
                sy = sx
                t = (sx, 0, 0, sy, ww / 2 - cx * sx, cy - cy * sy)
            else:
                # 符号：缩得越多，纵向中心越靠近拉丁符号的中心
                sy = sx
                wgt = min(1.0, (1 - sy) / 0.5)
                cy_new = EM_CENTER_Y + (sym_center - EM_CENTER_Y) * wgt
                t = (sx, 0, 0, sy, ww / 2 - cx * sx, cy_new - EM_CENTER_Y * sy)
            # 把因缩小而变细的笔画加粗到接近原来的粗细（以字内空白不被填满为限）
            p = pathops.Path()
            rec.replay(TransformPen(p.getPen(), t))
            p.simplify(fix_winding=True)
            s_eff = math.sqrt(sx * sy) if ih >= 200 else 1.0
            stem0 = getattr(td.FDArray[fdi].Private, 'StdVW', 0) or 0
            if stem0 < 55:
                stem0 = 91 if bold else 69     # Generic 等 FD 用 Dingbats 的值代替
            d = min(stem0, lat_stem) * (1 - s_eff) / 2 * EMBOLDEN_K if s_eff < 0.98 else 0
            if cat == 'Nl':
                d *= 0.6      # 罗马数字笔画间距窄，因此加粗得少一些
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

    # ---- 东南亚文字 ------------------------------------------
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

    # ---- 货币符号 ------------------------------------------------------------------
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

    # ---- U+3000 可见化 ------------------------------------------------------------
    if not a.hs:
        f = TTFont(PATHS['udev'])
        gname = f.getBestCmap()[0x3000]
        upm = f['head'].unitsPerEm
        rec = record(f.getGlyphSet(), gname)
        p = simplify(rec)
        s_ = FULL / upm
        if bold:
            # Bold 用的加粗线条（约为 Noto Regular 与 Bold 竖画差的一半）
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

    # ---- 移植字符 FD 的提示信息 ---------------------------------------------------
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

    # ---- 元数据 -------------------------------------------------------------------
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
    rng.discard(16)          # 孟加拉文（只有 ৳ 一个字）不置位
    rng |= {24, 25, 74, 80}  # 泰文、老挝文、缅甸文、高棉文
    os2.setUnicodeRanges(rng)
    os2.ulCodePageRange1 |= 1 << 16   # 泰文（874）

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
    name.setName(nm['zh'], 1, 3, 1, 0x0804)        # 简体中文字族名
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

    # ---- 写出 ------------------------------------------------------------------------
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
            fh.write(','.join(hint_list))   # otfautohint 读取逗号分隔的列表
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
