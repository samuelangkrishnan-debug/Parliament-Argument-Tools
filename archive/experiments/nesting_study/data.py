"""Human-drawn argument trees -> list of docs: {id, group, units:[text], parent:[int or -1], rel:[...]}, units in text order."""
import glob, re, json, collections
import xml.etree.ElementTree as ET

C = '/home/claude/corp/'

def micro(folder, tag):
    docs = []
    for f in sorted(glob.glob(folder + '/*.xml')):
        r = ET.parse(f).getroot()
        edu = {e.get('id'): (i, (e.text or '').strip(), e.get('implicit') == 'true') for i, e in enumerate(r.findall('edu'))}
        adus = [a.get('id') for a in r.findall('adu')]
        role = {a.get('id'): a.get('type') for a in r.findall('adu')}
        E = {e.get('id'): (e.get('src'), e.get('trg'), e.get('type')) for e in r.findall('edge')}
        segs = collections.defaultdict(list)
        for s, t, ty in E.values():
            if ty == 'seg':
                segs[t].append(edu[s])
        # joint nodes, if any, just carry their edus
        txt, pos, imp = {}, {}, {}
        for a in adus:
            if not segs[a]:
                continue
            ss = sorted(segs[a]); txt[a] = ' '.join(x[1] for x in ss); pos[a] = ss[0][0]; imp[a] = any(x[2] for x in ss)
        def resolve(t, seen=()):
            """An edge can point at another edge: 'add' (linked premise) -> same target; undercut -> the undercut edge's source."""
            if t in E:
                s2, t2, ty2 = E[t]
                return s2, t2, ty2
            return None
        par, rel = {}, {}
        for s, t, ty in E.values():
            if ty == 'seg':
                continue
            if t in E:
                s2, t2, ty2 = E[t]
                if ty == 'add':            # joined to a co-premise: goes under the same parent
                    tt = t2
                    k = 0
                    while tt in E and k < 9:
                        # co-premise of an undercut: target is that undercut's edge
                        tt = E[tt][0]; k += 1
                    par[s] = tt; rel[s] = 'add'
                else:                      # undercut: shown under the point whose link it attacks
                    par[s] = s2; rel[s] = ty
            else:
                par[s] = t; rel[s] = ty
        nodes = sorted(txt, key=lambda a: pos[a])
        ix = {a: i for i, a in enumerate(nodes)}
        P = [ix.get(par[a], -2) if a in par else -1 for a in nodes]
        docs.append(dict(id=r.get('id'), corpus=tag, group=r.get('topic_id') or r.get('id'), units=[txt[a] for a in nodes], parent=P,
                         rel=[rel.get(a, 'root') for a in nodes], role=[role[a] for a in nodes], implicit=[imp[a] for a in nodes], pre=[''] * len(nodes)))
    return docs

def essays(split):
    """Paragraph-level persuasive essays (Stab & Gurevych). Premise targets are relative offsets among components."""
    docs = []
    blocks = open(C + f'acl2017-neural_end2end_am/data/conll/Paragraph_Level/{split}.dat', encoding='utf8').read().split('\n\n')
    for bi, b in enumerate(blocks):
        toks = [l.split('\t') for l in b.split('\n') if l.strip()]
        if not toks: continue
        comps, gap = [], []
        for t in toks:
            w, lab = t[1], t[4]
            if lab.startswith('B-'):
                comps.append([[w], lab[2:], ' '.join(gap)]); gap = []
            elif lab.startswith('I-'):
                comps[-1][0].append(w)
            else:
                gap.append(w)
        if not comps: continue
        fix = lambda s: re.sub(r"\s+([.,;:!?')])", r'\1', s).replace(" n't", "n't")
        P, rel = [], []
        for i, (w, lab, g) in enumerate(comps):
            p = lab.split(':')
            if p[0] == 'Premise':
                P.append(i + int(p[1])); rel.append({'Support': 'sup', 'Attack': 'reb'}[p[2]])
            else:
                P.append(-1); rel.append('root')
        docs.append(dict(id=f'pe_{split}_{bi}', corpus='essay', group=f'{split}_{bi//4}', units=[fix(' '.join(w)) for w, _, _ in comps], parent=P,
                         rel=rel, role=[l.split(':')[0] for _, l, _ in comps], implicit=[False] * len(comps), pre=[fix(g) for _, _, g in comps]))
    return docs

def load():
    return dict(m1=micro(C + 'arg-microtexts/corpus/en', 'm1'), m2=micro(C + 'arg-microtexts-part2/corpus', 'm2'),
                pe_train=essays('train') + essays('dev'), pe_test=essays('test'))

def ok(d):
    n = len(d['units']); P = d['parent']
    if P.count(-1) != 1 or any(p < -1 or p >= n for p in P) or n < 3: return False
    for i in range(n):
        k, j = 0, i
        while P[j] != -1:
            j = P[j]; k += 1
            if k > n: return False
    return True

if __name__ == '__main__':
    D = load()
    for k, v in D.items():
        good = [d for d in v if ok(d)]
        n = sum(len(d['units']) for d in good)
        rel = collections.Counter(r for d in good for r in d['rel'])
        print(k, 'docs', len(v), 'single-tree>=3', len(good), 'units', n, dict(rel), 'implicit', sum(sum(d['implicit']) for d in good))
        print('   roots per doc', collections.Counter(min(d['parent'].count(-1), 4) for d in v), 'bad', sum(any(p == -2 for p in d['parent']) for d in v))
