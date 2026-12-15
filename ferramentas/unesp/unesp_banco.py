"""Monta questoes/unesp-<área>.json e questoes/indice-unesp.json a partir dos recortes (unesp_gera.py).
Matéria e assunto: vizinhos mais parecidos do banco que já existe (aproximado), como na Fuvest. Uso: UN=/tmp/un python3 unesp_banco.py"""
import json, glob, re, os, shutil, collections, sys, math
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'ita_ime')); sys.path.insert(0, os.path.join(AQUI, '..', 'fuvest'))
import monta_banco as mb
from fuvest_banco import ocr_texto
UN = os.environ.get('UN', '/tmp/un'); REPO = mb.REPO


def banco_todas():
    L = []; AREA = {}
    for f in glob.glob(REPO + '/questoes/*-*.json'):
        if re.search(r'indice|catalogo|amostra|resumo|/unesp-|-concursos', f): continue
        try: d = json.load(open(f))
        except Exception: continue
        if not isinstance(d, list): continue
        area = os.path.basename(f).rsplit('-', 1)[1][:-5]
        for q in d:
            if isinstance(q, dict) and q.get('m') and q.get('t') and len(q.get('b') or '') > 60:
                L.append((q['m'], q['t'], mb.toks(q['b']))); AREA.setdefault(q['m'], area)
    return L, AREA


def permitidas(n):
    """A prova tem 1–20 Português/Literatura/Artes, 21–30 Inglês e, da 31 em diante, Humanas, Natureza e Exatas (a fronteira varia de ano para ano)."""
    if n <= 20: return {'por', 'lit', 'art'}
    if n <= 30: return {'ing'}
    ok = {'his', 'geo', 'fil', 'soc', 'bio', 'qui', 'fis', 'mat'}
    if n <= 60: ok.discard('mat')        # nos três cadernos a Matemática só aparece da 61 em diante
    return ok


FIL = re.compile(r'filosof|Locke|\bKant\b|Plat[ãa]o|Arist[óo]teles|Descartes|Hegel|Nietzsche|S[óo]crates|\bHume\b|Espinosa|Rousseau|Hobbes|metaf[íi]sic|epistemolog|ontolog|existencialis|\bSartre\b|Schopenhauer|Kierkegaard|Heidegger|Foucault', re.I)
SOC = re.compile(r'sociolog|Durkheim|\bWeber\b|Bourdieu|Bauman|Gramsci|Giddens|Adorno|Horkheimer|Habermas|Simmel|Norbert Elias|\banomia\b|habitus', re.I)


def forca(it):
    """Filosofia e Sociologia quase não aparecem com texto parecido no banco; palavras inequívocas decidem a matéria."""
    if it['n'] <= 30: return None
    txt = (it['txt'] + ' ' + it.get('ap', ''))[:900]
    f = len(FIL.findall(txt)); so = len(SOC.findall(txt))
    if f == 0 and so == 0: return None
    return 'fil' if f >= so else 'soc'


def classifica(itens, B):
    """Vizinhos mais parecidos do banco (TF-IDF), só entre as matérias possíveis para a posição da questão."""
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
        ok = {forca(it)} if forca(it) else permitidas(it['n']); v = nrm(vec(it['tk']))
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
    for f in sorted(glob.glob(UN + '/out/unesp_20*.json')):
        for q in json.load(open(f)):
            g = q['g']
            if not g or g not in 'ABCDE': continue
            q['r'] = 'ABCDE'.index(g); q['txt'] = mb.limpa(q['txt'])
            q.setdefault('key', str(q['ano']))
            ap = ' '.join(ocr_texto(f"{UN}/out/{q['key']}/texto-{k[0]}-{k[1]}.webp") for k in q['sh'] if os.path.exists(f"{UN}/out/{q['key']}/texto-{k[0]}-{k[1]}.webp"))
            q['ap'] = re.sub(r'\s+', ' ', ap); q['tk'] = mb.toks(q['txt'] + ' ' + q['ap']); itens.append(q)
    B, AREA = banco_todas(); classifica(itens, B)
    shutil.rmtree(REPO + '/questoes/unesp', ignore_errors=True)
    por = collections.defaultdict(list)
    for q in itens:
        a = q['ano']; n = q['n']; kk = q['key']; base = f'questoes/unesp/{kk}'; c = []
        for k in q['sh']:
            if os.path.exists(f'{UN}/out/{kk}/texto-{k[0]}-{k[1]}.webp'): c.append(f'![Texto de apoio]({base}/texto-{k[0]}-{k[1]}.webp)')
        c.append(f'![Questão {n}]({base}/{n}.webp)')
        rec = dict(id=f'unesp{kk}-{n}', p='unesp', ano=a, mo=q.get('mo'), n=n, dia=1, m=q['m'], t=q['t'], c='\n\n'.join(c), i='', a=[['', ''] for _ in range(5)], r=q['r'], d=0, x=0, b=q['txt'], o=f'{base}/{n}.webp')
        por[AREA.get(q['m'], 'humanas')].append(rec)
        for src in [f'{UN}/out/{kk}/{n}.webp'] + [f'{UN}/out/{kk}/texto-{k[0]}-{k[1]}.webp' for k in q['sh']]:
            if os.path.exists(src):
                dst = f'{REPO}/{base}/' + os.path.basename(src); os.makedirs(os.path.dirname(dst), exist_ok=True)
                if not os.path.exists(dst): shutil.copy(src, dst)
    for f in glob.glob(REPO + '/questoes/unesp-*.json'): os.remove(f)
    for area, l in por.items():
        l.sort(key=lambda r: (r['ano'], r['n']))
        json.dump(l, open(f'{REPO}/questoes/unesp-{area}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    ind = {'fonte': 'Unesp (Vunesp) — 1ª fase do Vestibular, Prova de Conhecimentos Gerais, Versão 1 e gabarito oficial; cópia dos arquivos da Vunesp hospedada pelo Estratégia Vestibulares', 'areas': {}}
    for area, l in por.items():
        cnt = collections.Counter((r['m'], r['t']) for r in l)
        ind['areas'][area] = {'n': len(l), 'topicos': [[m, t, n] for (m, t), n in sorted(cnt.items())]}
    json.dump(ind, open(f'{REPO}/questoes/indice-unesp.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print({a: len(l) for a, l in por.items()}, sum(len(l) for l in por.values()))
    mats = collections.Counter(q['m'] for q in itens); print('por matéria:', dict(mats.most_common()))


if __name__ == '__main__':
    main()
