"""Acrescenta ao banco da AFA (questoes/afa-<área>.json + indice-afa.json) as questões recortadas por afa_gera.py.
Matéria pela posição na prova (64 questões: 1–16 Inglês, 17–32 Física, 33–48 Português, 49–64 Matemática); assunto pelas questões mais
parecidas da mesma matéria no banco (aproximado). "ANULADA" fica de fora. Uso: AFA=/tmp/afa python3 afa_banco.py"""
import json, glob, re, os, shutil, collections, sys, math
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'ita_ime')); sys.path.insert(0, os.path.join(AQUI, '..', 'fuvest')); sys.path.insert(0, os.path.join(AQUI, '..', 'unesp'))
import monta_banco as mb
from fuvest_banco import ocr_texto
import unesp_banco as ub
AFA = os.environ.get('AFA', '/tmp/afa'); REPO = mb.REPO
AREA = {'por': 'linguagens', 'lit': 'linguagens', 'ing': 'linguagens', 'mat': 'matematica', 'fis': 'natureza'}


def materia(dia, n):
    return 'ing' if n <= 16 else 'fis' if n <= 32 else {'por', 'lit'} if n <= 48 else 'mat'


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
        m0 = materia(1, it['n']); ok = m0 if isinstance(m0, set) else {m0}; v = nrm(vec(it['tk']))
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
    for f in sorted(glob.glob(AFA + '/out/afa_20*.json')):
        for q in json.load(open(f)):
            g = q['g']
            g = (g or '').upper()
            if g not in ('A', 'B', 'C', 'D'): continue            # anulada ou sem gabarito
            q['r'] = 'ABCD'.index(g); q['txt'] = mb.limpa(q['txt'])
            ap = ' '.join(ocr_texto(f"{AFA}/out/{q['ano']}/texto-{k[0]}-{k[1]}.webp") for k in q['sh'] if os.path.exists(f"{AFA}/out/{q['ano']}/texto-{k[0]}-{k[1]}.webp"))
            q['ap'] = re.sub(r'\s+', ' ', ap); q['tk'] = mb.toks(q['txt'] + ' ' + q['ap']); itens.append(q)
    B, _ = ub.banco_todas(); classifica(itens, B)
    anos = {q['ano'] for q in itens}
    novos = collections.defaultdict(list)
    for q in itens:
        a, d, n = q['ano'], 1, q['n']; base = f'questoes/afa/{a}'; c = []
        for k in q['sh']:
            if os.path.exists(f'{AFA}/out/{a}/texto-{k[0]}-{k[1]}.webp'): c.append(f'![Texto de apoio]({base}/texto-{k[0]}-{k[1]}.webp)')
        c.append(f'![Questão {n}]({base}/{n}.webp)')
        rec = dict(id=f'afa{a}-{d}-{n}', p='afa', ano=a, n=n, dia=d, m=q['m'], t=q['t'], c='\n\n'.join(c), i='', a=[['', ''] for _ in range(4)], r=q['r'], d=0, x=0, b=q['txt'], o=f'{base}/{n}.webp')
        novos[AREA[q['m']]].append(rec)
        for src in [f'{AFA}/out/{a}/{n}.webp'] + [f'{AFA}/out/{a}/texto-{k[0]}-{k[1]}.webp' for k in q['sh']]:
            if os.path.exists(src):
                dst = f'{REPO}/{base}/' + os.path.basename(src); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(src, dst)
    todas = {}
    for area in ('matematica', 'natureza', 'linguagens'):
        f = f'{REPO}/questoes/afa-{area}.json'
        velhas = [x for x in (json.load(open(f)) if os.path.exists(f) else []) if int(x['ano']) not in anos]
        l = velhas + novos.get(area, [])
        l.sort(key=lambda x: (int(x['ano']), int(x['dia']), int(x['n'])))
        json.dump(l, open(f, 'w'), ensure_ascii=False, separators=(',', ':')); todas[area] = l
    fi = f'{REPO}/questoes/indice-afa.json'; ind = json.load(open(fi)); ind['areas'] = {}
    for area, l in todas.items():
        cnt = collections.Counter((x['m'], x['t']) for x in l)
        ind['areas'][area] = {'n': len(l), 'topicos': [[m, t, n] for (m, t), n in sorted(cnt.items())]}
    json.dump(ind, open(fi, 'w'), ensure_ascii=False, separators=(',', ':'))
    print({a: len(l) for a, l in todas.items()}, 'novas:', len(itens), collections.Counter(q['m'] for q in itens))


if __name__ == '__main__':
    main()
