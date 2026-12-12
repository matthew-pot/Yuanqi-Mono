"""GSUB の lookup を辿るための補助関数"""

def real(st):
    return st.ExtSubTable if hasattr(st, 'ExtSubTable') else st

def chain_records(st):
    recs = list(getattr(st, 'SubstLookupRecord', None) or [])
    for a in ('ChainSubClassSet', 'ChainSubRuleSet', 'SubClassSet', 'SubRuleSet'):
        for s in getattr(st, a, None) or []:
            if s is None:
                continue
            for r in (getattr(s, 'ChainSubClassRule', None) or getattr(s, 'ChainSubRule', None)
                      or getattr(s, 'SubClassRule', None) or getattr(s, 'SubRule', None) or []):
                recs += r.SubstLookupRecord
    return recs

def lookup_outputs(L, li, _seen=None):
    """lookup li が出力しうるグリフの集合（入れ子の lookup を含む）"""
    _seen = _seen if _seen is not None else set()
    if li in _seen:
        return set()
    _seen.add(li)
    out = set()
    for st in L[li].SubTable:
        st = real(st)
        tp = st.LookupType
        if tp == 1:
            out |= set(st.mapping.values())
        elif tp == 2:
            for v in st.mapping.values():
                out.update(v)
        elif tp == 3:
            for v in st.alternates.values():
                out.update(v)
        elif tp == 4:
            for ls in st.ligatures.values():
                out |= {x.LigGlyph for x in ls}
        elif tp in (5, 6):
            for r in chain_records(st):
                out |= lookup_outputs(L, r.LookupListIndex, _seen)
    return out


def sort_coverages(font):
    """最終の glyph 順で Coverage を並べ直し、対応する配列も同じ順に並べ替える。
    並べ直せない形式で順序が崩れていたら例外にする。戻り値は並べ直した数"""
    gid = font.getReverseGlyphMap()
    n = [0]

    def key(g):
        return gid[g]

    def sort_plain(cov):
        if cov is None:
            return
        if any(gid[a] > gid[b] for a, b in zip(cov.glyphs, cov.glyphs[1:])):
            cov.glyphs = sorted(set(cov.glyphs), key=key)
            n[0] += 1

    def sort_aligned(cov, arr):
        if cov is None:
            return arr
        if not any(gid[a] > gid[b] for a, b in zip(cov.glyphs, cov.glyphs[1:])):
            return arr
        pairs = sorted(zip(cov.glyphs, arr), key=lambda p: key(p[0]))
        cov.glyphs = [p[0] for p in pairs]
        n[0] += 1
        return [p[1] for p in pairs]

    def check(cov, what):
        if cov is not None and any(gid[a] > gid[b] for a, b in zip(cov.glyphs, cov.glyphs[1:])):
            raise RuntimeError('unsorted coverage in ' + what)

    for tag in ('GSUB', 'GPOS'):
        if tag not in font:
            continue
        for lookup in font[tag].table.LookupList.Lookup:
            for st in lookup.SubTable:
                st = real(st)
                name = type(st).__name__
                fmt = getattr(st, 'Format', None)
                if name in ('SingleSubst', 'MultipleSubst', 'AlternateSubst', 'LigatureSubst'):
                    continue   # fontTools が書き出し時に並べる
                if name in ('ChainContextSubst', 'ChainContextPos', 'ContextSubst', 'ContextPos'):
                    chain = name.startswith('Chain')
                    kind = 'Subst' if 'Subst' in name else 'Pos'
                    if fmt == 1:
                        attr = ('ChainSub' if chain else 'Sub') + 'RuleSet' if kind == 'Subst' else \
                               ('ChainPos' if chain else 'Pos') + 'RuleSet'
                        arr = getattr(st, attr)
                        setattr(st, attr, sort_aligned(st.Coverage, arr))
                    elif fmt == 2:
                        sort_plain(st.Coverage)
                    elif fmt == 3:
                        for a in ('InputCoverage', 'BacktrackCoverage', 'LookAheadCoverage', 'Coverage'):
                            for c in getattr(st, a, None) or []:
                                sort_plain(c)
                    continue
                if name == 'ReverseChainSingleSubst':
                    st.Substitute = sort_aligned(st.Coverage, st.Substitute)
                    for a in ('BacktrackCoverage', 'LookAheadCoverage'):
                        for c in getattr(st, a, None) or []:
                            sort_plain(c)
                    continue
                if tag == 'GPOS':
                    # 位置合わせの表：Coverage と対になる配列を一緒に並べ直す
                    if name == 'SinglePos':
                        if fmt == 1:
                            sort_plain(st.Coverage)
                        else:
                            st.Value = sort_aligned(st.Coverage, st.Value)
                        continue
                    if name == 'PairPos':
                        if fmt == 1:
                            st.PairSet = sort_aligned(st.Coverage, st.PairSet)
                            for ps in st.PairSet:
                                recs = ps.PairValueRecord
                                if any(gid[a.SecondGlyph] > gid[b.SecondGlyph] for a, b in zip(recs, recs[1:])):
                                    ps.PairValueRecord = sorted(recs, key=lambda r: gid[r.SecondGlyph])
                                    n[0] += 1
                        else:
                            sort_plain(st.Coverage)
                        continue
                    if name == 'CursivePos':
                        st.EntryExitRecord = sort_aligned(st.Coverage, st.EntryExitRecord)
                        continue
                    if name in ('MarkBasePos', 'MarkLigPos', 'MarkMarkPos'):
                        m_cov, m_arr = ('Mark1Coverage', 'Mark1Array') if name == 'MarkMarkPos' else ('MarkCoverage', 'MarkArray')
                        arr = getattr(st, m_arr)
                        arr.MarkRecord = sort_aligned(getattr(st, m_cov), arr.MarkRecord)
                        if name == 'MarkBasePos':
                            st.BaseArray.BaseRecord = sort_aligned(st.BaseCoverage, st.BaseArray.BaseRecord)
                        elif name == 'MarkLigPos':
                            st.LigatureArray.LigatureAttach = sort_aligned(st.LigatureCoverage, st.LigatureArray.LigatureAttach)
                        else:
                            st.Mark2Array.Mark2Record = sort_aligned(st.Mark2Coverage, st.Mark2Array.Mark2Record)
                        continue
                for a in ('Coverage', 'MarkCoverage', 'BaseCoverage', 'LigatureCoverage',
                          'Mark1Coverage', 'Mark2Coverage'):
                    check(getattr(st, a, None), '%s %s' % (tag, name))
    if 'GDEF' in font:
        g = font['GDEF'].table
        mg = getattr(g, 'MarkGlyphSetsDef', None)
        if mg:
            for c in mg.Coverage:
                sort_plain(c)
        for a in ('AttachList', 'LigCaretList'):
            obj = getattr(g, a, None)
            if obj is not None:
                check(obj.Coverage, 'GDEF ' + a)
    return n[0]


INPUT_LIST_ATTRS = ('Input', 'Backtrack', 'LookAhead', 'Component')


def collect_input_glyphs(font, tags=('GSUB', 'GPOS', 'GDEF')):
    """lookup の入力側・分類表に現れるグリフ名を集める（出力側は含めない）"""
    from fontTools.ttLib.tables import otTables as ot
    out = set()
    seen = set()

    def walk(obj):
        if obj is None or isinstance(obj, (str, int, float, bytes)):
            return
        if id(obj) in seen:
            return
        seen.add(id(obj))
        if isinstance(obj, ot.Coverage):
            out.update(obj.glyphs)
            return
        if isinstance(obj, ot.ClassDef):
            out.update(obj.classDefs)
            return
        if isinstance(obj, (ot.SingleSubst, ot.MultipleSubst)):
            out.update(obj.mapping)
            return
        if isinstance(obj, ot.AlternateSubst):
            out.update(obj.alternates)
            return
        if isinstance(obj, ot.LigatureSubst):
            for first, ligs in obj.ligatures.items():
                out.add(first)
                for lg in ligs:
                    out.update(lg.Component)
            return
        if isinstance(obj, list):
            for x in obj:
                walk(x)
            return
        d = getattr(obj, '__dict__', None)
        if d is None:
            return
        for k, v in d.items():
            if k in INPUT_LIST_ATTRS and isinstance(v, list) and v and isinstance(v[0], str):
                out.update(v)
            else:
                walk(v)
    for t in tags:
        if t in font:
            walk(font[t].table)
    return out
