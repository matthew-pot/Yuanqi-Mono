"""東南アジアの文字（タイ・ラオス・クメール・ミャンマー）の移植（源气等宽 仕様書 4.3・5.2・6.2）

Noto Sans Thai / Lao / Khmer / Myanmar の ExtraCondensed から、必要な文字と組版用の機能で
到達できる字形を取り出し、0.85 倍に縮めて升目（0・500・1000・1500）に置く。
GSUB・GPOS・GDEF は字形の名前を付け替えて土台に統合し、アンカーと位置の値は字形と同じ変換で書き換える。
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

S = 0.85                 # 縮小の倍率（縦横同じ）
CELL = 500
INK_MARGIN = 20          # 升目の幅からインクの幅を引いた最小の余白（左右の合計）
OVERHANG_TOL = 10
ATTACH_MIN = 30          # 移植元で、送り幅よりこれ以上右にはみ出す尾は、次の字の下に入る設計とみなす
ATTACH_DEPTH = 3         # 親の字との間に挟まる、送り幅のある従属の字形の数の上限（これを超えると補正が近似になる）
PREBASE = (0x17C1, 0x17C2, 0x17C3, 0x1031)   # 子音の前に置かれる母音記号（េ ែ ៃ、ေ）
RA_PREFIX = 'medial_ra'  # ミャンマー文字の ြ（次の子音を囲む字形）
KH_RO_PREFIX = 'uni17D2179A'  # クメール文字の前に付く ្រ（次の子音の左下に回り込む字形）

SCRIPTS = [
    # key, OpenType のスクリプトタグ, FD の名前, 文字の範囲, GSUB の機能, GPOS の機能, 字幅の決め方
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
    """縮小後の送り幅 a に割り当てる升目（仕様書 5.2）"""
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
    """合字の升目の数：送り幅のある構成要素の数（タイの ฤๅ ฦๅ が 2）"""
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
    """従属の字形（結合記号・母音記号・下に付く子音と、それらから置き換えで作られる字形）と、
    そのうち子音の前に置かれる字形を返す"""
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
                    # 合字は、先頭が従属の字形なら従属（្ + 子音 → 下に付く子音 など）。先頭が子音なら子音の扱い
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
    """入れ子の lookup の呼び出し（SubstLookupRecord・PosLookupRecord）に fn を適用する"""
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
    tr_bounds, dotted（土台の U+25CC の字形名）, cs_bounds（土台の字形の範囲を返す関数）"""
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
        # 升目の数は Regular の送り幅で決める。太さごとに決めると、同じ字が Regular と Bold で違う字幅になり、
        # 太字に切り替えたときに列がずれる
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

        # ---- 名前の対応 ----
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

        # ---- 字形ごとの変換 ----
        ligc = lig_cells(f, adv)
        bounds = {g: glyph_bounds(gs, g) for g in go[1:]}
        width = {}
        tr = {}
        squeezed = {}
        attach = {}      # 親の字に寄せる字形：'L'（前の字に寄せる）、'RV'・'RO'・'RA'（次の字に寄せる）
        assumed = {}     # 次の字に寄せる字形を置くときに仮定した、次の字の升目の中での左の余白
        dep, pre = dependents(f, cmap) if not cfg['grid'] else (set(), set())
        overhang = []
        spacers = []
        # 送り幅 0 の字形を動かす量：升目 500 の字形の中央寄せの量（中央値）の逆向き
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
                # 点線の丸は Monaspace の字形を使う。アンカーは Noto の丸の中心を Monaspace の丸の中心に合わせて移す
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
                # ្រ：1マス。次の子音（升目 500 の中央寄せの量の中央値で置かれる）に寄せる
                tr[g] = (S, 0, 0, S, CELL - shift0 - S * a0, 0)
                width[g] = CELL
                attach[g] = 'RO'
                assumed[g] = -shift0
                continue
            if g.startswith(RA_PREFIX):
                # ြ：1マス。次の子音（升目の中央に置かれる）との位置関係を保つ
                xmax = b[2] if b else a0
                ac = (xmax - a0 + 40) * S          # 囲む子音の縮小後の送り幅の見積もり
                pad_c = (cell_for(ac) - ac) / 2
                tr[g] = (S, 0, 0, S, CELL + pad_c - S * a0, 0)
                width[g] = CELL
                attach[g] = 'RA'
                assumed[g] = pad_c
                continue
            a = a0 * S
            if not cfg['grid'] and b is None and u is None:
                # 輪郭のない字形（ミャンマー文字で、幅の広い下付きの子音の後に GSUB が挟む空き）：
                # 送り幅を変える調整（dist）と同じく、500 の倍数に丸める。どれも 0 になる
                W = int(round(ref_adv[g] * S / CELL)) * CELL
                tr[g] = (S, 0, 0, S, (W - a) / 2 if W else 0, 0)
                width[g] = W
                spacers.append(g)
                continue
            if not cfg['grid'] and g in dep and cellw(g) == CELL:
                # 送り幅のある従属の字形（下に付く子音、ျ、ា、း、េ など）は、升目の中央には置かず、
                # 移植元と同じく送りの箱が親の字の箱に接するように置く。升目の余りは音節の端に寄る。
                # 親の字ごとの余白の違いは GPOS（dist）で補う（attach_lookups）
                # 升目の反対側の端からはみ出す字形だけ、寄せる側の端を動かさずに横に縮める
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
                # 送り幅より右にはみ出す尾（ဉ など）は、次の字の下に入る設計。縮めずに張り出させる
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

        # ---- 名前を付け替えた表 ----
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

        # ---- GSUB・GPOS ----
        info = {}
        for tag in ('GSUB', 'GPOS'):
            st_ = tables.get(tag)
            if st_ is None:
                continue
            BT = base[tag].table
            att_lookups = []
            if tag == 'GPOS' and attach:
                # 結合記号の位置合わせより前に働くように、移植する lookup より先に追加する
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
    """アンカーを持ち主の字形の変換で写し、位置の値を縮める。送り幅の値は 500 の倍数に丸める"""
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
    """移植元のスクリプト（なければ DFLT）の機能のうち allowed だけを、tag のスクリプトとして登録する"""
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
    """親の字に寄せる字形の位置を、親の字の升目の中での置かれ方に合わせて補う lookup を作る。

    升目に置いた字形は、縮小した送りの箱（原点から 送り幅×倍率）が升目の中のどこにあるかが字形ごとに違う。
    移植元では隣り合う字の送りの箱が接しているので、寄せる字形の箱が隣の字の箱に接するように横にずらす。
    ずらす量は「親の字の余白の分」と「間に挟まる従属の字形1つごとの升目の余りの分」の和なので、
    項ごとに別の lookup にして足し合わせる。送り幅（升目）は変えない。機能に登録する lookup の番号を返す。
    """
    med = -shift0
    box = {}       # 字形 → (箱の始まり, 箱の終わりから升目の終わりまで, 箱の幅)
    for g in go[1:]:
        if width[g] <= 0 or rcm.get(g) in ZW:
            continue
        bw = tr[g][0] * adv[g]
        box[g] = (tr[g][4], width[g] - tr[g][4] - bw, bw)
    left = [g for g in box if attach.get(g) == 'L']
    right = [g for g in box if attach.get(g) in ('RV', 'RO', 'RA')]
    wrap = [g for g in right if attach[g] != 'RV']       # ြ・្រ：前に母音記号（ေ・េ）が付くことがある
    vowel = [g for g in right if attach[g] == 'RV']
    static = [g for g in box if g not in attach]
    # 輪郭も字幅もなく、結合記号でもない字形（GSUB が目印や空きとして挟むもの）。文脈の中で読み飛ばされないので、
    # 寄せる字形の直前に1つある場合の規則を別に用意する
    blank = [names[g] for g in go[1:] if width[g] == 0 and bounds[g] is None and ncls.get(g) != 3
             and rcm.get(g) not in ZW]
    L = BT.LookupList.Lookup
    first = len(L)
    chains = []
    singles = {}   # ずらす量 → SinglePos の lookup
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
        r.LookupListIndex = single(delta)     # 番号は最後に入れる
        st.PosLookupRecord = [r]
        st.PosCount = 1
        records.append(r)
        subtables.append(st)

    lnames = [names[g] for g in left]
    if left:
        by_box = group(left, lambda g: box[g][2])
        by_end = group(static, lambda g: box[g][1])
        # 親の字の余白の分：間に従属の字形が i 個挟まっていても同じ量
        sub = []
        for z in ([], [blank]) if blank else ([],):
            for i in range(ATTACH_DEPTH + 1):
                for e, ps in by_end:
                    rule(sub, z + [lnames] * i + [ps], lnames, [], med - e)
        chains.append(sub)
        # 間に挟まる従属の字形の分：i 個前の字形の升目の余り（箱の幅 − 升目）
        for i in range(1, ATTACH_DEPTH + 1):
            sub = []
            for z in ([], [blank]) if blank else ([],):
                for bw, ps in by_box:
                    rule(sub, z + [lnames] * (i - 1) + [ps], lnames, [], bw - CELL)
            chains.append(sub)
        # 直前に GSUB が挟んだ空き（幅の広い下付きの子音をよけるためのもの。字幅は 0 にしてある）があるとき：
        # 空きの分だけ右にずらす
        sub = []
        gaps = [g for g in go[1:] if names[g] in set(blank) and adv[g] > 0]
        for a_, zs in group(gaps, lambda g: adv[g] * S):
            rule(sub, [zs], lnames, [], a_)
        chains.append(sub)
    if right:
        by_start = group(static, lambda g: box[g][0])
        # 次の字が親の字のとき：親の字の箱の始まりに合わせる
        sub = []
        for p, gs_ in group(right, lambda g: assumed[g]):
            for s0, ns in by_start:
                rule(sub, [], gs_, [ns], s0 - p)
        chains.append(sub)
        if vowel and wrap:
            # 母音記号の次が ြ・្រ のとき：その箱の始まりに合わせ、さらにその先の親の字の分を足す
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

    # 文脈を見るとき、送り幅のない結合記号は読み飛ばす。送り幅のある結合記号（升目を取る）は読み飛ばさない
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
    """移植元の kern のうち、前の字に寄せる字形との衝突を避けるための調整だけを移す。

    ミャンマー文字では、子音の上の幅の広い記号（キンジなど）の次に ါ が来るとき、kern が子音の送り幅を
    広げて ါ を右に逃がす。送り幅は変えられないので、同じ量だけ ါ の位置（XPlacement）を右にずらす。
    ါ は自分の升目の左端に寄せてあり、升目の中に空きがある。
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
    """tag のスクリプトの機能 feat に lookup を足す。機能がなければ作る"""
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
