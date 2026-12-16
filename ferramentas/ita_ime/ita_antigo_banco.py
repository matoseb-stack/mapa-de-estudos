"""Acrescenta ao banco o ITA 1ª fase 2008–2018 gerado por ita_antigo.py (sem apagar 2019–2026). Uso: ITA=/pasta python3 ita_antigo_banco.py <ano>…"""
import sys, os, json, re, glob, shutil, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import monta_banco as mb
ITA = os.environ.get('ITA', '/tmp/ita'); REPO = mb.REPO
anos = [int(a) for a in sys.argv[1:]]
itens = []
for a in anos:
    for q in json.load(open(f'{ITA}/out/ita_{a}.json')):
        g = q['g']
        if not g or g.startswith(('(', '*')): continue
        q['r'] = 'ABCDE'.index(g); q['txt'] = mb.limpa(q['txt']); q['tk'] = mb.toks(q['txt']); itens.append(q)
mb.classifica(itens, mb.banco())
novos = collections.defaultdict(list)
for q in itens:
    a = q['ano']; n = q['n']; m = q['m']; base = f'questoes/ita/{a}'; c = []
    if q['apoio'] and os.path.exists(f'{ITA}/out/{a}/apoio-{m}.webp'): c.append(f'![Texto de apoio]({base}/apoio-{m}.webp)')
    for k in q['sh']:
        if os.path.exists(f'{ITA}/out/{a}/texto-{k}.webp'): c.append(f'![Texto de apoio]({base}/texto-{k}.webp)')
    c.append(f'![Questão {n}]({base}/{n}.webp)')
    rec = dict(id=f'ita{a}-{n}', p='ita', ano=a, n=n, dia=1, m=m, t=q['t'], c='\n\n'.join(c), i='', a=[['', ''] for _ in range(5)], r=q['r'], d=0, x=0, b=q['txt'], o=f'{base}/{n}.webp')
    novos[mb.AREA[m]].append(rec)
    srcs = [f'{ITA}/out/{a}/{n}.webp'] + ([f'{ITA}/out/{a}/apoio-{m}.webp'] if q['apoio'] else []) + [f'{ITA}/out/{a}/texto-{k}.webp' for k in q['sh']]
    for src in srcs:
        if os.path.exists(src):
            dst = f'{REPO}/{base}/' + os.path.basename(src); os.makedirs(os.path.dirname(dst), exist_ok=True)
            if not os.path.exists(dst): shutil.copy(src, dst)
total = {}
for area, l in novos.items():
    f = f'{REPO}/questoes/ita-{area}.json'; velhas = [x for x in (json.load(open(f)) if os.path.exists(f) else []) if x['ano'] not in anos]
    todas = velhas + l; todas.sort(key=lambda x: (x['ano'], x['n']))
    json.dump(todas, open(f, 'w'), ensure_ascii=False, separators=(',', ':')); total[area] = todas
ind = {'fonte': 'ITA (Instituto Tecnológico de Aeronáutica) — provas da 1ª fase 2008–2026 e gabaritos oficiais (vestibular.ita.br); questões anuladas ficaram de fora; o assunto foi escolhido pelas questões mais parecidas do banco (aproximado)', 'areas': {}}
for area in ('matematica', 'natureza', 'linguagens'):
    f = f'{REPO}/questoes/ita-{area}.json'
    if not os.path.exists(f): continue
    l = json.load(open(f)); cnt = collections.Counter((x['m'], x['t']) for x in l)
    ind['areas'][area] = {'n': len(l), 'topicos': [[m, t, n] for (m, t), n in sorted(cnt.items())]}
json.dump(ind, open(f'{REPO}/questoes/indice-ita.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print({a: len(json.load(open(f'{REPO}/questoes/ita-{a}.json'))) for a in ind['areas']}, 'novas', sum(len(v) for v in novos.values()))
