"""移植东南亚文字（泰文、老挝文、高棉文、缅甸文）

从 Noto Sans Thai / Lao / Khmer / Myanmar 的 ExtraCondensed 中，取出所需字符以及排版功能
可达的字形，缩小到 0.85 倍后放入方格（0、500、1000、1500）。
GSUB、GPOS、GDEF 改换字形名后并入基础字体，锚点和位置值按与字形相同的变换改写。
"""
import io
import statistics
import unicodedata
from collections import Counter

from fontTools import subset
from fontTools.cffLib import FontDict, PrivateDict
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables.otBase import ValueRecord

from otlutil import real

S = 0.85                 # 缩小倍率（横竖相同）
CELL = 500
INK_MARGIN = 20          # 方格宽度减去墨迹宽度后的最小余量（左右合计）
OVERHANG_TOL = 10
ATTACH_MIN = 30          # 原字体中向步进右侧伸出超过此值的尾部，视为按伸到下一个字下方设计
ATTACH_DEPTH = 3         # 与所属字之间夹着的、有步进的附属字形个数上限（超过时修正为近似值）
PREBASE = (0x17C1, 0x17C2, 0x17C3, 0x1031)   # 写在辅音前的元音符号（េ ែ ៃ、ေ）
RA_PREFIX = 'medial_ra'  # 缅甸文的 ြ（包围后一个辅音的字形）
KH_RO_PREFIX = 'uni17D2179A'  # 高棉文前置的 ្រ（绕到后一个辅音左下方的字形）

SCRIPTS = [
    # key、OpenType 文字标签、FD 名称、字符范围、GSUB 功能、GPOS 功能、字宽的决定方式
    dict(key='thai', tag='thai', fd='Thai', ranges=[(0x0E00, 0x0E7F)], exclude={0x0E3F},
         gsub='ccmp liga locl', gpos='mark mkmk dist', grid=True),
    dict(key='lao', tag='lao ', fd='Lao', ranges=[(0x0E80, 0x0EFF)], exclude=set(),
         gsub='ccmp locl', gpos='mark mkmk', grid=True),
    dict(key='khmer', tag='khmr', fd='Khmer', ranges=[(0x1780, 0x17FF), (0x19E0, 0x19FF)], exclude=set(),
         gsub='ccmp locl pref blwf abvf pstf pres blws abvs psts clig liga',
         gpos='mark mkmk abvm blwm dist', grid=False),
    dict(key='myanmar', tag='mym2', fd='Myanmar',
         ranges=[(0x1000, 0x109F), (0xAA60, 0xAA7F), (0xA9E0, 0xA9FF)], exclude=set(),
         gsub='ccmp locl blwf blws abvs', gpos='mark mkmk dist', grid=False),
]
ZW = (0x200B, 0x200C, 0x200D)
DOTTED = 0x25CC


def cell_for(a):
    """为缩小后的步进 a 分配的方格"""
    if a <= 0:
        return 0
    if a <= 550:
        return 500
    if a <= 1050:
        return 1000
    return 1500


def path_for(key, weight, src):
    name = {'thai': 'Thai', 'lao': 'Lao', 'khmer': 'Khmer', 'myanmar': 'Myanmar'}[key]
    sfx = 'ExtraCondensed' + ('Bold' if weight == 'Bold' else '')
    return '%s/noto-sea/NotoSans%s-%s.otf' % (src, name, sfx)


def subset_font(path, cfg):
    f = TTFont(path)
    p0 = f['CFF '].cff.topDictIndex[0].Private
    blues = {k: getattr(p0, k, None) for k in ('BlueValues', 'OtherBlues', 'StdVW', 'StdHW')}
    cm = f.getBestCmap()
    us = set()
    for lo, hi in cfg['ranges']:
        us |= {u for u in cm if lo <= u <= hi}
    us -= cfg['exclude']
    chars = sorted(us)
    us |= {DOTTED} | set(ZW)
    o = subset.Options()
    o.layout_features = sorted(set(cfg['gsub'].split()) | set(cfg['gpos'].split()))
    o.layout_scripts = ['DFLT', cfg['tag']]
    o.layout_closure = True
    o.notdef_outline = True
    o.glyph_names = True
    o.name_IDs = []
    o.hinting = False
    o.desubroutinize = True
    o.drop_tables += ['DSIG', 'kern']
    s = subset.Subsetter(o)
    s.populate(unicodes=sorted(us))
    s.subset(f)
    return f, chars, blues


def glyph_bounds(gs, g):
    bp = BoundsPen(gs)
    gs[g].draw(bp)
    return bp.bounds


def lig_cells(f, adv):
    """连字的格数：有步进的组成部分的个数（泰文 ฤๅ ฦๅ 为 2）"""
    res = {}
    if 'GSUB' not in f:
        return res
    for l in f['GSUB'].table.LookupList.Lookup:
        for st in l.SubTable:
            st = real(st)
            if st.LookupType != 4:
                continue
            for first, ligs in st.ligatures.items():
                for lg in ligs:
                    n = sum(1 for c in [first] + list(lg.Component) if adv[c] > 0)
                    if adv[lg.LigGlyph] > 0:
                        res[lg.LigGlyph] = max(res.get(lg.LigGlyph, 1), n, 1)
    return res


def dependents(f, cmap):
    """返回附属字形（组合符号、元音符号、下加辅音，以及由它们替换得到的字形），
    以及其中写在辅音前的字形"""
    dep = {g for u, g in cmap.items() if unicodedata.category(chr(u)) in ('Mn', 'Mc')}
    pre = {cmap[u] for u in PREBASE if u in cmap}
    if 'GSUB' not in f:
        return dep, pre
    changed = True
    while changed:
        changed = False
        for l in f['GSUB'].table.LookupList.Lookup:
            for st in l.SubTable:
                st = real(st)
                tp = st.LookupType
                pairs = []
                if tp == 1:
                    pairs = [(a, [b]) for a, b in st.mapping.items()]
                elif tp == 2:
                    pairs = [(a, list(b)) for a, b in st.mapping.items()]
                elif tp == 3:
                    pairs = [(a, list(b)) for a, b in st.alternates.items()]
                elif tp == 4:
                    # 连字的首个组成部分是附属字形时视为附属（如 ្ + 辅音 → 下加辅音）；首个是辅音时按辅音处理
                    pairs = [(a, [lg.LigGlyph for lg in ligs]) for a, ligs in st.ligatures.items()]
                for a, outs in pairs:
                    for b in outs:
                        if a in dep and b not in dep:
                            dep.add(b)
                            changed = True
                        if tp in (1, 3) and a in pre and b not in pre:
                            pre.add(b)
                            changed = True
    return dep, pre


def walk_records(obj, fn, seen):
    """对嵌套 lookup 的调用（SubstLookupRecord、PosLookupRecord）应用 fn"""
    if obj is None or isinstance(obj, (str, int, float, bytes)):
        return
    if id(obj) in seen:
        return
    seen.add(id(obj))
    if isinstance(obj, (ot.SubstLookupRecord, ot.PosLookupRecord)):
        fn(obj)
        return
    if isinstance(obj, (list, tuple)):
        for x in obj:
            walk_records(x, fn, seen)
        return
    if isinstance(obj, dict):
        for x in obj.values():
            walk_records(x, fn, seen)
        return
    d = getattr(obj, '__dict__', None)
    if d:
        for v in d.values():
            walk_records(v, fn, seen)


def port(base, env, report):
    """env: weight, src, ps, set_glyph, alloc, td, gsubrs, make_charstring, simplify, record,
    tr_bounds, dotted（基础字体 U+25CC 的字形名）, cs_bounds（返回基础字体字形范围的函数）"""
    td = env['td']
    gsubrs = env['gsubrs']
    zw_names = {}
    rep = {}
    fd_ids = []
    gdef = base['GDEF'].table
    for cfg in SCRIPTS:
        f, chars, npv = subset_font(path_for(cfg['key'], env['weight'], env['src']), cfg)
        go = f.getGlyphOrder()
        gs = f.getGlyphSet()
        adv = {g: f['hmtx'][g][0] for g in go}
        cmap = f.getBestCmap()
        rcm = {}
        for u, g in cmap.items():
            rcm.setdefault(g, u)
        ncls = f['GDEF'].table.GlyphClassDef.classDefs if 'GDEF' in f else {}
        # 格数按 Regular 的步进决定。若按字重分别决定，同一个字在 Regular 与 Bold 中字宽会不同，
        # 切换为粗体时列会错位
        ref_adv = adv
        if env['weight'] != 'Regular':
            rm = TTFont(path_for(cfg['key'], 'Regular', env['src']))['hmtx'].metrics
            ref_adv = {g: (rm[g][0] if g in rm else adv[g]) for g in go}

        def cellw(g):
            return cell_for(ref_adv[g] * S)

        # ---- FD ----
        fd = FontDict()
        fd0 = td.FDArray[0]
        if hasattr(fd0, 'FontMatrix'):
            fd.FontMatrix = list(fd0.FontMatrix)
        fd.FontName = env['ps'] + '-' + cfg['fd']
        pv = PrivateDict()
        pv.nominalWidthX = 0
        pv.defaultWidthX = CELL

        def sc(vals):
            out = [int(round(v * S)) for v in vals]
            for i in range(1, len(out)):
                if out[i] <= out[i - 1] and i % 2 == 1:
                    out[i] = out[i - 1] + 1
            return out
        pv.BlueValues = sc(npv['BlueValues'])
        if npv['OtherBlues']:
            pv.OtherBlues = sc(npv['OtherBlues'])
        pv.BlueScale = 0.039625
        pv.BlueShift = 7
        pv.BlueFuzz = 0
        pv.StdVW = int(round(npv['StdVW'] * S))
        pv.StdHW = int(round(npv['StdHW'] * S))
        pv.LanguageGroup = 0
        pv.ExpansionFactor = 0.06
        fd.Private = pv
        td.FDArray.items.append(fd)
        fdi = len(td.FDArray.items) - 1
        fd_ids.append(fdi)

        # ---- 名称对应 ----
        names = {'.notdef': '.notdef'}
        for g in go[1:]:
            u = rcm.get(g)
            if u == DOTTED:
                names[g] = env['dotted']
            elif u in ZW:
                if u not in zw_names:
                    zw_names[u] = env['alloc']()
                    rp = RecordingPen()
                    cs = env['make_charstring'](rp, (1, 0, 0, 1, 0, 0), 0, pv, gsubrs)
                    env['set_glyph'](zw_names[u], cs, 0, None, fdi, new=True)
                names[g] = zw_names[u]
            else:
                names[g] = env['alloc']()

        # ---- 各字形的变换 ----
        ligc = lig_cells(f, adv)
        bounds = {g: glyph_bounds(gs, g) for g in go[1:]}
        width = {}
        tr = {}
        squeezed = {}
        attach = {}      # 靠向所属字的字形：'L'（靠向前一个字）、'RV'、'RO'、'RA'（靠向后一个字）
        assumed = {}     # 放置靠向后一个字的字形时，假定的后一个字在方格中的左侧余量
        dep, pre = dependents(f, cmap) if not cfg['grid'] else (set(), set())
        overhang = []
        spacers = []
        # 步进为 0 的字形的移动量：方格 500 的字形居中移动量（中位数）的反方向
        pads = []
        for g in go[1:]:
            if adv[g] > 0 and not g.startswith(RA_PREFIX) and not g.startswith(KH_RO_PREFIX):
                a = adv[g] * S
                if (cfg['grid'] and ligc.get(g, 1) == 1) or (not cfg['grid'] and cellw(g) == CELL):
                    if a <= CELL:
                        pads.append((CELL - a) / 2)
        shift0 = -statistics.median(pads) if pads else 0
        for g in go[1:]:
            u = rcm.get(g)
            if u in ZW:
                tr[g] = (1, 0, 0, 1, 0, 0)
                width[g] = 0
                continue
            a0 = adv[g]
            b = bounds[g]
            if u == DOTTED:
                # 虚线圆使用 Monaspace 的字形。锚点按“Noto 圆心对齐 Monaspace 圆心”平移
                mb = env['cs_bounds'](env['dotted'])
                if b and mb:
                    dx = (mb[0] + mb[2]) / 2 - S * (b[0] + b[2]) / 2
                    dy = (mb[1] + mb[3]) / 2 - S * (b[1] + b[3]) / 2
                else:
                    dx, dy = (CELL - a0 * S) / 2, 0
                tr[g] = (S, 0, 0, S, dx, dy)
                width[g] = CELL
                continue
            if a0 == 0:
                tr[g] = (S, 0, 0, S, shift0, 0)
                width[g] = 0
                continue
            if cfg['key'] == 'khmer' and g.startswith(KH_RO_PREFIX):
                # ្រ：1 格。靠向后一个辅音（后者按方格 500 居中移动量的中位数放置）
                tr[g] = (S, 0, 0, S, CELL - shift0 - S * a0, 0)
                width[g] = CELL
                attach[g] = 'RO'
                assumed[g] = -shift0
                continue
            if g.startswith(RA_PREFIX):
                # ြ：1 格。保持与后一个辅音（放在方格中央）的位置关系
                xmax = b[2] if b else a0
                ac = (xmax - a0 + 40) * S          # 被包围辅音缩小后步进的估计值
                pad_c = (cell_for(ac) - ac) / 2
                tr[g] = (S, 0, 0, S, CELL + pad_c - S * a0, 0)
                width[g] = CELL
                attach[g] = 'RA'
                assumed[g] = pad_c
                continue
            a = a0 * S
            if not cfg['grid'] and b is None and u is None:
                # 无轮廓的字形（缅甸文中 GSUB 插在宽下加辅音之后的空白）：
                # 与改变步进的调整（dist）一样，按 500 的倍数取整。结果全部为 0
                W = int(round(ref_adv[g] * S / CELL)) * CELL
                tr[g] = (S, 0, 0, S, (W - a) / 2 if W else 0, 0)
                width[g] = W
                spacers.append(g)
                continue
            if not cfg['grid'] and g in dep and cellw(g) == CELL:
                # 有步进的附属字形（下加辅音、ျ、ា、း、េ 等）不放在方格中央，
                # 而是像原字体一样让步进框与所属字的框相接。方格的余量集中到音节的两端。
                # 不同所属字之间余量的差别由 GPOS（dist）补偿（attach_lookups）
                # 只有从方格另一端伸出的字形才横向压缩，并保持靠拢一侧的边不动
                sx = 1.0
                if g in pre:
                    if b and b[0] * S + CELL - shift0 - a < -OVERHANG_TOL:
                        sx = (CELL - shift0 + OVERHANG_TOL) / (S * (a0 - b[0]))
                        squeezed[g] = round(sx, 3)
                    tr[g] = (S * sx, 0, 0, S, CELL - shift0 - a * sx, 0)
                    attach[g] = 'RV'
                    assumed[g] = -shift0
                else:
                    if b and b[2] * S + shift0 > CELL + OVERHANG_TOL:
                        sx = (CELL - shift0 - INK_MARGIN / 2) / (b[2] * S)
                        squeezed[g] = round(sx, 3)
                    tr[g] = (S * sx, 0, 0, S, shift0, 0)
                    attach[g] = 'L'
                width[g] = CELL
                continue
            if not cfg['grid'] and b and b[0] < -ATTACH_MIN:
                overhang.append(g)
            if cfg['grid']:
                W = CELL * ligc.get(g, 1)
            else:
                W = cellw(g)
            sx = 1.0
            lo, hi = (b[0], b[2]) if b else (0, a0)
            if not cfg['grid'] and b and b[2] > a0 + ATTACH_MIN:
                # 向步进右侧伸出的尾部（如 ဉ）是按伸到下一个字下方设计的，不压缩，让它伸出
                hi = max(a0, lo)
            if b and (hi - lo) * S > W - INK_MARGIN:
                sx = (W - INK_MARGIN) / ((hi - lo) * S)
                squeezed[g] = round(sx, 3)
            dx = (W - a * sx) / 2
            if b:
                x0, x1 = lo * S * sx + dx, hi * S * sx + dx
                if x0 < -OVERHANG_TOL:
                    dx += -OVERHANG_TOL - x0
                elif x1 > W + OVERHANG_TOL:
                    dx -= x1 - (W + OVERHANG_TOL)
            tr[g] = (S * sx, 0, 0, S, dx, 0)
            width[g] = W

        # ---- 輪郭 ----
        for g in go[1:]:
            u = rcm.get(g)
            if u == DOTTED or u in ZW:
                continue
            rec = env['record'](gs, g)
            path = env['simplify'](rec)
            has = len(list(path.contours)) > 0
            cs = env['make_charstring'](path, tr[g], width[g], pv, gsubrs)
            bb = env['tr_bounds'](path.bounds, tr[g]) if has else None
            env['set_glyph'](names[g], cs, width[g], bb, fdi, new=True)

        # ---- 改换名称后的表 ----
        fake = TTFont()
        fake.setGlyphOrder([names[g] for g in go])
        tables = {}
        for tag in ('GDEF', 'GSUB', 'GPOS'):
            if tag in f:
                t = newTable(tag)
                t.decompile(f[tag].compile(f), fake)
                tables[tag] = t.table
        ftr = {names[g]: tr[g] for g in go[1:]}
        ftr['.notdef'] = (1, 0, 0, 1, 0, 0)

        # ---- GDEF ----
        mac_off = 0
        mgs_off = 0
        sg = tables.get('GDEF')
        if sg is not None:
            if getattr(gdef, 'GlyphClassDef', None) is None:
                gdef.GlyphClassDef = ot.GlyphClassDef()
                gdef.GlyphClassDef.classDefs = {}
            for g, c in sg.GlyphClassDef.classDefs.items():
                if g != '.notdef' and g != env['dotted']:
                    gdef.GlyphClassDef.classDefs[g] = c
            smac = getattr(sg, 'MarkAttachClassDef', None)
            if smac and smac.classDefs:
                bmac = getattr(gdef, 'MarkAttachClassDef', None)
                if bmac is None:
                    bmac = gdef.MarkAttachClassDef = ot.MarkAttachClassDef()
                    bmac.classDefs = {}
                mac_off = max(bmac.classDefs.values(), default=0)
                for g, c in smac.classDefs.items():
                    if g == env['dotted']:
                        continue
                    bmac.classDefs[g] = c + mac_off
                if max(bmac.classDefs.values()) > 255:
                    raise SystemExit('MarkAttachClassDef overflow')
            smgs = getattr(sg, 'MarkGlyphSetsDef', None)
            if smgs and smgs.Coverage:
                bm = getattr(gdef, 'MarkGlyphSetsDef', None)
                if bm is None:
                    bm = gdef.MarkGlyphSetsDef = ot.MarkGlyphSetsDef()
                    bm.MarkSetTableFormat = 1
                    bm.Coverage = []
                mgs_off = len(bm.Coverage)
                bm.Coverage.extend(smgs.Coverage)
                bm.MarkSetCount = len(bm.Coverage)
            gdef.Version = max(gdef.Version, 0x00010002)
            for at in ('MarkAttachClassDef', 'AttachList', 'LigCaretList', 'MarkGlyphSetsDef'):
                if not hasattr(gdef, at):
                    setattr(gdef, at, None)

        # ---- GSUB、GPOS ----
        info = {}
        for tag in ('GSUB', 'GPOS'):
            st_ = tables.get(tag)
            if st_ is None:
                continue
            BT = base[tag].table
            att_lookups = []
            if tag == 'GPOS' and attach:
                # 为了在组合符号定位之前生效，先于移植的 lookup 添加
                att_lookups = attach_lookups(BT, gdef, cfg, go, names, adv, width, tr, attach, assumed, shift0,
                                             ncls, rcm, bounds, info)
                att_lookups += kern_lookups(BT, path_for(cfg['key'], env['weight'], env['src']), cfg, names,
                                            attach, info)
            off = len(BT.LookupList.Lookup)
            if tag == 'GPOS':
                transform_gpos(st_, ftr, info)

            def bump(r):
                r.LookupListIndex += off
            for l in st_.LookupList.Lookup:
                walk_records(l.SubTable, bump, set())
                if l.LookupFlag & 0x10:
                    l.MarkFilteringSet += mgs_off
                mat = (l.LookupFlag >> 8) & 0xFF
                if mat:
                    l.LookupFlag = (l.LookupFlag & 0xFF) | ((mat + mac_off) << 8)
                BT.LookupList.Lookup.append(l)
            BT.LookupList.LookupCount = len(BT.LookupList.Lookup)
            allowed = set(cfg['gsub' if tag == 'GSUB' else 'gpos'].split())
            register_script(BT, st_, cfg['tag'], allowed, off)
            if att_lookups:
                add_to_feature(BT, cfg['tag'], 'dist', att_lookups)

        # ---- cmap ----
        for st in base['cmap'].tables:
            if st.format in (4, 12):
                for u in chars:
                    st.cmap[u] = names[cmap[u]]
        for u in ZW:
            if u in zw_names:
                for st in base['cmap'].tables:
                    if st.format in (4, 12):
                        st.cmap[u] = zw_names[u]

        hist = Counter(width[g] for g in go[1:] if rcm.get(g) != DOTTED)
        rep[cfg['key']] = dict(
            chars=len(chars), glyphs=len(go) - 1, widths={str(k): v for k, v in sorted(hist.items())},
            squeezed=len(squeezed), mark_shift=round(shift0, 1), values=info,
            map={g: [names[g]] + [round(x, 4) for x in tr[g]] for g in go[1:]},
            attach=attach, attached=dict(Counter(attach.values())), left_overhang_not_attached=overhang,
            spacers=len(spacers),
        )
    report['sea'] = rep
    return fd_ids


def new_anchor(a, t):
    if a is None:
        return None
    n = ot.Anchor()
    n.Format = 1
    n.XCoordinate = int(round(a.XCoordinate * t[0] + t[4]))
    n.YCoordinate = int(round(a.YCoordinate * t[3] + t[5]))
    return n


def transform_gpos(table, ftr, info):
    """用所属字形的变换换算锚点，缩小位置值。步进值按 500 的倍数取整"""
    done = set()
    cnt = Counter()

    def tv(v):
        if v is None or id(v) in done:
            return
        done.add(id(v))
        for at in ('XPlacement', 'YPlacement', 'YAdvance'):
            x = getattr(v, at, None)
            if x:
                setattr(v, at, int(round(x * S)))
        x = getattr(v, 'XAdvance', None)
        if x:
            nx = int(round(x * S / CELL)) * CELL
            cnt['xadv_rounded_to_0' if nx == 0 else 'xadv_kept'] += 1
            v.XAdvance = nx

    for l in table.LookupList.Lookup:
        for st in l.SubTable:
            st = real(st)
            tp = st.LookupType
            if tp == 1:
                if st.Format == 1:
                    tv(st.Value)
                else:
                    for v in st.Value:
                        tv(v)
            elif tp == 2:
                if st.Format == 1:
                    for ps in st.PairSet:
                        for r in ps.PairValueRecord:
                            tv(getattr(r, 'Value1', None))
                            tv(getattr(r, 'Value2', None))
                else:
                    for c1 in st.Class1Record:
                        for c2 in c1.Class2Record:
                            tv(getattr(c2, 'Value1', None))
                            tv(getattr(c2, 'Value2', None))
            elif tp == 3:
                for g, r in zip(st.Coverage.glyphs, st.EntryExitRecord):
                    r.EntryAnchor = new_anchor(r.EntryAnchor, ftr[g])
                    r.ExitAnchor = new_anchor(r.ExitAnchor, ftr[g])
            elif tp == 4:
                for g, r in zip(st.MarkCoverage.glyphs, st.MarkArray.MarkRecord):
                    r.MarkAnchor = new_anchor(r.MarkAnchor, ftr[g])
                for g, r in zip(st.BaseCoverage.glyphs, st.BaseArray.BaseRecord):
                    r.BaseAnchor = [new_anchor(x, ftr[g]) for x in r.BaseAnchor]
                cnt['mark_base'] += 1
            elif tp == 5:
                for g, r in zip(st.MarkCoverage.glyphs, st.MarkArray.MarkRecord):
                    r.MarkAnchor = new_anchor(r.MarkAnchor, ftr[g])
                for g, la in zip(st.LigatureCoverage.glyphs, st.LigatureArray.LigatureAttach):
                    for cr in la.ComponentRecord:
                        cr.LigatureAnchor = [new_anchor(x, ftr[g]) for x in cr.LigatureAnchor]
                cnt['mark_lig'] += 1
            elif tp == 6:
                for g, r in zip(st.Mark1Coverage.glyphs, st.Mark1Array.MarkRecord):
                    r.MarkAnchor = new_anchor(r.MarkAnchor, ftr[g])
                for g, r in zip(st.Mark2Coverage.glyphs, st.Mark2Array.Mark2Record):
                    r.Mark2Anchor = [new_anchor(x, ftr[g]) for x in r.Mark2Anchor]
                cnt['mark_mark'] += 1
    info.update(cnt)


def register_script(BT, st_, tag, allowed, off):
    """把原字体文字（没有则为 DFLT）的功能中只属于 allowed 的部分，注册为 tag 文字"""
    srs = {sr.ScriptTag: sr for sr in st_.ScriptList.ScriptRecord}
    src = srs.get(tag) or srs.get('DFLT')
    if src is None:
        return
    FR = BT.FeatureList.FeatureRecord
    made = {}

    def conv(ls):
        n = ot.LangSys()
        n.LookupOrder = None
        n.ReqFeatureIndex = 0xFFFF
        n.FeatureIndex = []
        for i in ls.FeatureIndex:
            sfr = st_.FeatureList.FeatureRecord[i]
            if sfr.FeatureTag not in allowed:
                continue
            lks = tuple(li + off for li in sfr.Feature.LookupListIndex)
            key = (sfr.FeatureTag, lks)
            if key not in made:
                fr = ot.FeatureRecord()
                fr.FeatureTag = sfr.FeatureTag
                fr.Feature = ot.Feature()
                fr.Feature.FeatureParams = None
                fr.Feature.LookupListIndex = list(lks)
                fr.Feature.LookupCount = len(lks)
                FR.append(fr)
                made[key] = len(FR) - 1
            n.FeatureIndex.append(made[key])
        n.FeatureCount = len(n.FeatureIndex)
        return n

    sc = ot.Script()
    sc.DefaultLangSys = conv(src.Script.DefaultLangSys) if src.Script.DefaultLangSys else None
    sc.LangSysRecord = []
    for lr in src.Script.LangSysRecord:
        nl = ot.LangSysRecord()
        nl.LangSysTag = lr.LangSysTag
        nl.LangSys = conv(lr.LangSys)
        sc.LangSysRecord.append(nl)
    sc.LangSysCount = len(sc.LangSysRecord)
    BT.FeatureList.FeatureCount = len(FR)
    if any(sr.ScriptTag == tag for sr in BT.ScriptList.ScriptRecord):
        raise SystemExit('script %r already exists' % tag)
    rec = ot.ScriptRecord()
    rec.ScriptTag = tag
    rec.Script = sc
    BT.ScriptList.ScriptRecord.append(rec)
    BT.ScriptList.ScriptRecord.sort(key=lambda r: r.ScriptTag)
    BT.ScriptList.ScriptCount = len(BT.ScriptList.ScriptRecord)


def _cov(glyphs):
    c = ot.Coverage()
    c.glyphs = sorted(set(glyphs))
    return c


def attach_lookups(BT, gdef, cfg, go, names, adv, width, tr, attach, assumed, shift0, ncls, rcm, bounds, info):
    """生成 lookup，按所属字在方格中的位置，补正靠向所属字的字形的位置。

    放入方格的字形，其缩小后的步进框（从原点起 步进×倍率）在方格中的位置因字形而异。
    原字体中相邻字的步进框是相接的，因此把靠拢字形横向移动，使其框与相邻字的框相接。
    移动量是“所属字的余量”与“中间每夹一个附属字形时的方格余量”之和，
    因此每一项各用一个 lookup 再相加。步进（方格）不变。返回要注册到功能中的 lookup 编号。
    """
    med = -shift0
    box = {}       # 字形 → (框的起点, 框的终点到方格终点的距离, 框的宽度)
    for g in go[1:]:
        if width[g] <= 0 or rcm.get(g) in ZW:
            continue
        bw = tr[g][0] * adv[g]
        box[g] = (tr[g][4], width[g] - tr[g][4] - bw, bw)
    left = [g for g in box if attach.get(g) == 'L']
    right = [g for g in box if attach.get(g) in ('RV', 'RO', 'RA')]
    wrap = [g for g in right if attach[g] != 'RV']       # ြ、្រ：前面可能有元音符号（ေ、េ）
    vowel = [g for g in right if attach[g] == 'RV']
    static = [g for g in box if g not in attach]
    # 既无轮廓也无字宽、又不是组合符号的字形（GSUB 作为标记或空白插入的字形）。它们在上下文中不会被跳过，
    # 因此另外准备紧挨在靠拢字形前面有一个此类字形时的规则
    blank = [names[g] for g in go[1:] if width[g] == 0 and bounds[g] is None and ncls.get(g) != 3
             and rcm.get(g) not in ZW]
    L = BT.LookupList.Lookup
    first = len(L)
    chains = []
    singles = {}   # 移动量 → SinglePos 的 lookup
    everyone = [names[g] for g in left + right]

    def single(delta):
        delta = int(round(delta))
        if delta not in singles:
            st = ot.SinglePos()
            st.Format = 1
            st.Coverage = _cov(everyone)
            st.ValueFormat = 1
            st.Value = ValueRecord()
            st.Value.XPlacement = delta
            lk = ot.Lookup()
            lk.LookupType = 1
            lk.LookupFlag = 0
            lk.SubTable = [st]
            lk.SubTableCount = 1
            singles[delta] = lk
        return singles[delta]

    def group(glyphs, key):
        d = {}
        for g in glyphs:
            d.setdefault(int(round(key(g))), []).append(names[g])
        return sorted(d.items())

    records = []

    def rule(subtables, back, inp, ahead, delta):
        if int(round(delta)) == 0:
            return
        st = ot.ChainContextPos()
        st.Format = 3
        st.BacktrackCoverage = [_cov(x) for x in back]
        st.BacktrackGlyphCount = len(back)
        st.InputCoverage = [_cov(inp)]
        st.InputGlyphCount = 1
        st.LookAheadCoverage = [_cov(x) for x in ahead]
        st.LookAheadGlyphCount = len(ahead)
        r = ot.PosLookupRecord()
        r.SequenceIndex = 0
        r.LookupListIndex = single(delta)     # 编号最后再填
        st.PosLookupRecord = [r]
        st.PosCount = 1
        records.append(r)
        subtables.append(st)

    lnames = [names[g] for g in left]
    if left:
        by_box = group(left, lambda g: box[g][2])
        by_end = group(static, lambda g: box[g][1])
        # 所属字的余量：中间夹着 i 个附属字形时也是同样的量
        sub = []
        for z in ([], [blank]) if blank else ([],):
            for i in range(ATTACH_DEPTH + 1):
                for e, ps in by_end:
                    rule(sub, z + [lnames] * i + [ps], lnames, [], med - e)
        chains.append(sub)
        # 中间夹着的附属字形的部分：前面第 i 个字形的方格余量（框宽 − 方格宽）
        for i in range(1, ATTACH_DEPTH + 1):
            sub = []
            for z in ([], [blank]) if blank else ([],):
                for bw, ps in by_box:
                    rule(sub, z + [lnames] * (i - 1) + [ps], lnames, [], bw - CELL)
            chains.append(sub)
        # 紧前面有 GSUB 插入的空白（为避开宽下加辅音而插入，字宽已设为 0）时：
        # 按空白的量向右移动
        sub = []
        gaps = [g for g in go[1:] if names[g] in set(blank) and adv[g] > 0]
        for a_, zs in group(gaps, lambda g: adv[g] * S):
            rule(sub, [zs], lnames, [], a_)
        chains.append(sub)
    if right:
        by_start = group(static, lambda g: box[g][0])
        # 后一个字是所属字时：对齐所属字框的起点
        sub = []
        for p, gs_ in group(right, lambda g: assumed[g]):
            for s0, ns in by_start:
                rule(sub, [], gs_, [ns], s0 - p)
        chains.append(sub)
        if vowel and wrap:
            # 元音符号后面是 ြ、្រ 时：对齐其框的起点，再加上更后面的所属字的部分
            sub = []
            for p, gs_ in group(vowel, lambda g: assumed[g]):
                for s0, ns in group(wrap, lambda g: box[g][0]):
                    rule(sub, [], gs_, [ns], s0 - p)
            chains.append(sub)
            sub = []
            vnames = [names[g] for g in vowel]
            for p, ws in group(wrap, lambda g: assumed[g]):
                for s0, ns in by_start:
                    rule(sub, [], vnames, [ws, ns], s0 - p)
            chains.append(sub)
    chains = [c for c in chains if c]
    if not chains:
        return []

    # 查看上下文时跳过无步进的组合符号。有步进的组合符号（占方格）不跳过
    spacing_marks = [names[g] for g in box if ncls.get(g) == 3]
    flag, mfs = 0x08, None
    if spacing_marks:
        bm = getattr(gdef, 'MarkGlyphSetsDef', None)
        if bm is None:
            bm = gdef.MarkGlyphSetsDef = ot.MarkGlyphSetsDef()
            bm.MarkSetTableFormat = 1
            bm.Coverage = []
        bm.Coverage.append(_cov(spacing_marks))
        bm.MarkSetCount = len(bm.Coverage)
        gdef.Version = max(gdef.Version, 0x00010002)
        flag, mfs = 0x10, len(bm.Coverage) - 1
    for sub in chains:
        lk = ot.Lookup()
        lk.LookupType = 8
        lk.LookupFlag = flag
        if mfs is not None:
            lk.MarkFilteringSet = mfs
        lk.SubTable = sub
        lk.SubTableCount = len(sub)
        L.append(lk)
    index = {}
    for delta, lk in sorted(singles.items()):
        index[id(lk)] = len(L)
        L.append(lk)
    for r in records:
        r.LookupListIndex = index[id(r.LookupListIndex)]
    BT.LookupList.LookupCount = len(L)
    info['attach_lookups'] = len(chains)
    info['attach_rules'] = sum(len(c) for c in chains)
    info['attach_shifts'] = len(singles)
    return list(range(first, first + len(chains)))


def kern_lookups(BT, path, cfg, names, attach, info):
    """在原字体的 kern 中，只移植为避免与靠向前一字的字形相撞而做的调整。

    缅甸文中，辅音上方的宽符号（如 kinzi）后接 ါ 时，kern 会加大辅音的步进，
    把 ါ 向右移开。由于步进不能改，改为把 ါ 的位置（XPlacement）向右移动同样的量。
    ါ 靠在自己方格的左端，方格中有空余。
    """
    f = TTFont(path)
    if 'GPOS' not in f:
        return []
    T = f['GPOS'].table
    srs = {sr.ScriptTag: sr for sr in T.ScriptList.ScriptRecord}
    sr = srs.get(cfg['tag']) or srs.get('DFLT')
    if sr is None or sr.Script.DefaultLangSys is None:
        return []
    lis = []
    for fi in sr.Script.DefaultLangSys.FeatureIndex:
        fr = T.FeatureList.FeatureRecord[fi]
        if fr.FeatureTag == 'kern':
            lis += list(fr.Feature.LookupListIndex)
    left = {g for g, k in attach.items() if k == 'L'}
    subtables = []
    singles = {}
    records = []
    skipped = 0

    def members(cd, c, universe=None):
        return [g for g, k in cd.classDefs.items() if k == c and g in names and (universe is None or g in universe)]

    for li in lis:
        lk = T.LookupList.Lookup[li]
        for st in lk.SubTable:
            st = real(st)
            if st.LookupType != 8 or st.Format != 2 or lk.LookupFlag != 0:
                skipped += 1
                continue
            cov = set(st.Coverage.glyphs)
            for ci, cs in enumerate(st.ChainPosClassSet or []):
                if cs is None or ci == 0:
                    continue
                for r in cs.ChainPosClassRule:
                    if r.Backtrack or not r.LookAhead or 0 in r.Input or 0 in r.LookAhead \
                            or len(r.PosLookupRecord) != 1 or r.PosLookupRecord[0].SequenceIndex != 0:
                        continue
                    nst = [real(x) for x in T.LookupList.Lookup[r.PosLookupRecord[0].LookupListIndex].SubTable]
                    if len(nst) != 1 or nst[0].LookupType != 1 or nst[0].Format != 1:
                        skipped += 1
                        continue
                    xa = getattr(nst[0].Value, 'XAdvance', 0) or 0
                    targets = [g for g in members(st.LookAheadClassDef, r.LookAhead[0]) if g in left]
                    if not xa or not targets:
                        continue
                    firsts = [g for g in members(st.InputClassDef, ci, cov) if g in set(nst[0].Coverage.glyphs)]
                    seq = [firsts] + [members(st.InputClassDef, c) for c in r.Input]
                    ahead = [members(st.LookAheadClassDef, c) for c in r.LookAhead[1:]]
                    if not all(seq) or not all(ahead):
                        continue
                    delta = int(round(xa * S))
                    if delta not in singles:
                        sp = ot.SinglePos()
                        sp.Format = 1
                        sp.Coverage = _cov(names[g] for g in left)
                        sp.ValueFormat = 1
                        sp.Value = ValueRecord()
                        sp.Value.XPlacement = delta
                        nl = ot.Lookup()
                        nl.LookupType = 1
                        nl.LookupFlag = 0
                        nl.SubTable = [sp]
                        nl.SubTableCount = 1
                        singles[delta] = nl
                    c = ot.ChainContextPos()
                    c.Format = 3
                    c.BacktrackCoverage = [_cov(names[g] for g in x) for x in reversed(seq)]
                    c.BacktrackGlyphCount = len(seq)
                    c.InputCoverage = [_cov(names[g] for g in targets)]
                    c.InputGlyphCount = 1
                    c.LookAheadCoverage = [_cov(names[g] for g in x) for x in ahead]
                    c.LookAheadGlyphCount = len(ahead)
                    pr = ot.PosLookupRecord()
                    pr.SequenceIndex = 0
                    pr.LookupListIndex = singles[delta]
                    c.PosLookupRecord = [pr]
                    c.PosCount = 1
                    records.append(pr)
                    subtables.append(c)
    info['kern_rules_ported'] = len(subtables)
    info['kern_subtables_skipped'] = skipped
    if not subtables:
        return []
    L = BT.LookupList.Lookup
    lk = ot.Lookup()
    lk.LookupType = 8
    lk.LookupFlag = 0
    lk.SubTable = subtables
    lk.SubTableCount = len(subtables)
    first = len(L)
    L.append(lk)
    index = {}
    for delta, nl in sorted(singles.items()):
        index[id(nl)] = len(L)
        L.append(nl)
    for pr in records:
        pr.LookupListIndex = index[id(pr.LookupListIndex)]
    BT.LookupList.LookupCount = len(L)
    return [first]


def add_to_feature(BT, tag, feat, lookups):
    """向 tag 文字的功能 feat 添加 lookup。没有该功能时新建"""
    sr = [r for r in BT.ScriptList.ScriptRecord if r.ScriptTag == tag][0]
    FR = BT.FeatureList.FeatureRecord
    done = set()
    new = None
    for ls in [sr.Script.DefaultLangSys] + [r.LangSys for r in sr.Script.LangSysRecord]:
        if ls is None:
            continue
        idx = [i for i in ls.FeatureIndex if FR[i].FeatureTag == feat]
        for i in idx:
            if i not in done:
                done.add(i)
                fe = FR[i].Feature
                fe.LookupListIndex = sorted(set(fe.LookupListIndex) | set(lookups))
                fe.LookupCount = len(fe.LookupListIndex)
        if not idx:
            if new is None:
                fr = ot.FeatureRecord()
                fr.FeatureTag = feat
                fr.Feature = ot.Feature()
                fr.Feature.FeatureParams = None
                fr.Feature.LookupListIndex = sorted(lookups)
                fr.Feature.LookupCount = len(lookups)
                FR.append(fr)
                new = len(FR) - 1
            ls.FeatureIndex.append(new)
            ls.FeatureCount = len(ls.FeatureIndex)
    BT.FeatureList.FeatureCount = len(FR)
