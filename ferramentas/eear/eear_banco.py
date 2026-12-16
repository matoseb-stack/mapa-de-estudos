"""Acrescenta ao banco da EEAR (questoes/eear-<área>.json + indice-eear.json) as questões recortadas por eear_gera.py.
Matéria pela posição na prova (64 questões: 1–16 Inglês, 17–32 Física, 33–48 Português, 49–64 Matemática); assunto pelas questões mais
parecidas da mesma matéria no banco (aproximado). "ANULADA" fica de fora. Uso: EEAR=/tmp/eear python3 eear_banco.py"""
import json, glob, re, os, shutil, collections, sys, math
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'ita_ime')); sys.path.insert(0, os.path.join(AQUI, '..', 'fuvest')); sys.path.insert(0, os.path.join(AQUI, '..', 'unesp'))
import monta_banco as mb
from fuvest_banco import ocr_texto
import unesp_banco as ub
EEAR = os.environ.get('EEAR', '/tmp/eear'); REPO = mb.REPO
AREA = {'por': 'linguagens', 'lit': 'linguagens', 'ing': 'linguagens', 'mat': 'matematica', 'fis': 'natureza'}


EXAMES = {'cfs1-2023': dict(ano=2023, dia=1, mo='CFS 1/2023', ordem=['por', 'ing', 'mat', 'fis']),
          'cfs1-2024': dict(ano=2024, dia=2, mo='CFS 1/2024', ordem=['por', 'ing', 'mat', 'fis']),
          'cfs2-2027': dict(ano=2027, dia=1, mo='CFS 2/2027', ordem=['por', 'mat', 'fis', 'ing']),
          'cfs2-2023': dict(ano=2023, dia=2, mo='CFS 2/2023', ordem=['por', 'ing', 'mat', 'fis']),
          'cfs1-2025': dict(ano=2025, dia=1, mo='CFS 1/2025', ordem=['por', 'mat', 'fis', 'ing']),
          'cfs2-2025': dict(ano=2025, dia=2, mo='CFS 2/2025', ordem=['por', 'mat', 'fis', 'ing']),
          'cfs1-2026': dict(ano=2026, dia=1, mo='CFS 1/2026', ordem=['por', 'mat', 'fis', 'ing']),
          'cfs2-2026': dict(ano=2026, dia=2, mo='CFS 2/2026', ordem=['por', 'mat', 'fis', 'ing'])}


def materia(ex, n):
    return EXAMES[ex]['ordem'][(n - 1) // 24]


def classifica(itens, B):
    df = collections.Counter()
    for _, _, t in B: df.update(set(t))
    for it in itens: df.update(set(it['tk']))
    N = len(B) + len(itens); idf = lambda w: math.log(N / (1 + df[w])) + 1
    vec = lambda t: (lambda c: {w: (1 + math.log(n)) * idf(w) for w, n in c.items()})(collections.Counter(t))
    def nrm(v):
        s = math.sqrt(sum(x * x for x in v.values())) or 1
        return {k: x / s for k, x in v.items()}
    BV = [(m, t, nrm(vec(tk))) for m, t, tk in B]
    for it in itens:
        m0 = materia(it['ex'], it['n']); ok = m0 if isinstance(m0, set) else {m0}; v = nrm(vec(it['tk']))
        sc = sorted(((sum(x * bv.get(k, 0) for k, x in v.items()), m, t) for m, t, bv in BV if m in ok), reverse=True)[:12]
        vm = collections.Counter()
        for sco, m, t in sc: vm[m] += sco
        m = vm.most_common(1)[0][0] if vm else sorted(ok)[0]
        vt = collections.Counter()
        for sco, mm, t in sc:
            if mm == m: vt[t] += sco
        it['m'] = m; it['t'] = vt.most_common(1)[0][0] if vt else 'Outros temas'


def main():
    itens = []
    for ex in EXAMES:
        f = f'{EEAR}/out/eear_{ex}.json'
        if not os.path.exists(f): continue
        for q in json.load(open(f)):
            g = (q['g'] or '').upper()
            if g not in ('A', 'B', 'C', 'D'): continue
            q['ex'] = ex; q['r'] = 'ABCD'.index(g); q['txt'] = mb.limpa(q['txt'])
            ap = ' '.join(ocr_texto(f"{EEAR}/out/{ex}/{k}.webp") for k in q['sh'] if os.path.exists(f"{EEAR}/out/{ex}/{k}.webp"))
            q['ap'] = re.sub(r'\s+', ' ', ap); q['tk'] = mb.toks(q['txt'] + ' ' + q['ap']); itens.append(q)
    B, _ = ub.banco_todas(); classifica(itens, B)
    novos = collections.defaultdict(list); chaves = {(EXAMES[e]['ano'], EXAMES[e]['dia']) for e in EXAMES}
    for q in itens:
        E = EXAMES[q['ex']]; a, d, n = E['ano'], E['dia'], q['n']; base = f"questoes/eear/{q['ex']}"; c = []
        for k in q['sh']:
            if os.path.exists(f"{EEAR}/out/{q['ex']}/{k}.webp"): c.append(f'![Texto de apoio]({base}/{k}.webp)')
        c.append(f'![Questão {n}]({base}/{n}.webp)')
        rec = dict(id=f'eear{a}-{d}-{n}', p='eear', ano=a, n=n, dia=d, mo=E['mo'], m=q['m'], t=q['t'], c='\n\n'.join(c), i='', a=[['', ''] for _ in range(4)], r=q['r'], d=0, x=0, b=q['txt'], o=f'{base}/{n}.webp')
        novos[AREA[q['m']]].append(rec)
        for src in [f"{EEAR}/out/{q['ex']}/{n}.webp"] + [f"{EEAR}/out/{q['ex']}/{k}.webp" for k in q['sh']]:
            if os.path.exists(src):
                dst = f'{REPO}/{base}/' + os.path.basename(src); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(src, dst)
    todas = {}
    for area in ('matematica', 'natureza', 'linguagens'):
        f = f'{REPO}/questoes/eear-{area}.json'
        velhas = [x for x in (json.load(open(f)) if os.path.exists(f) else []) if (int(x['ano']), int(x['dia'])) not in chaves]
        l = velhas + novos.get(area, [])
        l.sort(key=lambda x: (int(x['ano']), int(x['dia']), int(x['n'])))
        json.dump(l, open(f, 'w'), ensure_ascii=False, separators=(',', ':')); todas[area] = l
    fi = f'{REPO}/questoes/indice-eear.json'; ind = json.load(open(fi)); ind['areas'] = {}
    for area, l in todas.items():
        cnt = collections.Counter((x['m'], x['t']) for x in l)
        ind['areas'][area] = {'n': len(l), 'topicos': [[m, t, n] for (m, t), n in sorted(cnt.items())]}
    json.dump(ind, open(fi, 'w'), ensure_ascii=False, separators=(',', ':'))
    print({a: len(l) for a, l in todas.items()}, 'novas:', len(itens), collections.Counter(q['m'] for q in itens))


if __name__ == '__main__':
    main()
