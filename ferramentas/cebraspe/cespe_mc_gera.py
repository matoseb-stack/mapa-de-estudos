"""Recorta cadernos antigos do Cespe com questões de múltipla escolha ("QUESTÃO N" em caixa, alternativas A–E), 2 colunas.
A questão vai do marcador "QUESTÃO N" até o próximo marcador, título de texto ("Texto para as questões de X a Y"), cabeçalho de matéria (linha toda em maiúsculas)
ou o rodapé. Os textos "Texto para as questões de X a Y" viram apoio das questões X..Y. Gabarito: tabela "Questão … / Gabarito …" (X = anulada).
Uso: CEB=/pasta python3 cespe_mc_gera.py <rótulo> <n> <gabarito.pdf>   (caderno em $CEB/<rótulo>.pdf; saída em $CEB/out/<rótulo>/ e out/ceb_<rótulo>.json)"""
import sys, os, re, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cebraspe_gera as c
r = c.r; CEB = c.CEB; DPI = c.DPI
c.TOPO = 30
RODAPE = 778
MARC = re.compile(r'^QUEST[ÃA]O\s+(\d+)$')
TXT = re.compile(r'^Texto\b.*quest[õo]es? (?:de )?(\d+) (?:a|e) (\d+)', re.I)
CAB = re.compile(r'^[A-ZÁÉÍÓÚÃÕÇ ,]{8,}$')
JUNK = re.compile(r'^(RASCUNHO|UnB/CESPE|Cargo:|– \d+ –)')


def gabarito(pdf):
    t = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    ls = [l for l in t.splitlines() if l.strip()]; g = {}
    for i, l in enumerate(ls[:-1]):
        if re.match(r'^\s*Quest[ãa]o\b', l) and ls[i + 1].strip().startswith('Gabarito'):
            nums = re.findall(r'\d+', l); vs = ls[i + 1].split()[1:]
            for n, v in zip(nums, vs):
                if v in ('A', 'B', 'C', 'D', 'E', 'X'): g[int(n)] = v
    return g


def gera(rot, n, gab):
    pdf = f'{CEB}/{rot}.pdf'; out = f'{CEB}/out/{rot}'; os.makedirs(out, exist_ok=True)
    pgs = c.palavras(pdf); k = DPI / 72.0; imgs = r.renderiza(pdf, DPI, range(len(pgs)))
    segs = []; atual = None            # segmentos em ordem de leitura: dict(tipo, n|(a,b), fr=[(pg,y0,y1,xa,xb)])
    for pi, pg in enumerate(pgs):
        for xa, xb in ((0, pg['W'] / 2), (pg['W'] / 2, pg['W'])):
            ls = [l for l in c.linhas(pg, xa, xb) if l['y0'] < RODAPE]
            for i, l in enumerate(ls):
                fim = (ls[i + 1]['y0'] - 1) if i + 1 < len(ls) else RODAPE
                t = l['t']; m = MARC.match(t) or re.search(r'QUEST[ÃA]O\s+(\d+)$', t); tx = TXT.match(t)
                if JUNK.match(t): continue
                if m: atual = dict(tipo='q', n=int(m.group(1)), fr=[]); segs.append(atual)
                elif tx: atual = dict(tipo='t', a=int(tx.group(1)), b=int(tx.group(2)), fr=[]); segs.append(atual)
                elif CAB.match(t) and len(t) >= 8: atual = None; continue
                if atual is None: continue
                fr = atual['fr']
                if fr and fr[-1][0] == pi and fr[-1][3] == xa and abs(fr[-1][2] - l['y0']) < 16: fr[-1] = (pi, fr[-1][1], fim, xa, xb)
                else: fr.append((pi, l['y0'] - 3, fim, xa, xb))
    g = gabarito(f'{CEB}/{gab}')
    apo = {}; recs = []
    for sg in segs:
        if sg['tipo'] == 't':
            im = c.frag_img(imgs, k, sg['fr'], pgs)
            if im: ti = len(apo); im.save(f'{out}/apoio-{ti}.webp', quality=80, method=6); apo[ti] = dict(a=sg['a'], b=sg['b'], txt=c.texto(pgs, sg['fr']))
    for sg in segs:
        if sg['tipo'] != 'q' or sg['n'] > n: continue
        im = c.frag_img(imgs, k, sg['fr'], pgs)
        if im is None: continue
        im.save(f'{out}/{sg["n"]}.webp', quality=80, method=6)
        ap = [ti for ti, v in apo.items() if v['a'] <= sg['n'] <= v['b']]
        recs.append(dict(n=sg['n'], g=g.get(sg['n']), ap=ap, txt=c.texto(pgs, sg['fr'])))
    json.dump(dict(itens=recs, apoio={str(a): v['txt'] for a, v in apo.items()}), open(f'{CEB}/out/ceb_{rot}.json', 'w'), ensure_ascii=False)
    falt = [x for x in range(1, n + 1) if x not in {y['n'] for y in recs}]
    print(rot, 'questões', len(recs), 'apoios', len(apo), 'sem gabarito', [x['n'] for x in recs if not x['g']], 'faltando', falt, 'anuladas', [x['n'] for x in recs if x['g'] == 'X'], flush=True)


if __name__ == '__main__':
    gera(sys.argv[1], int(sys.argv[2]), sys.argv[3])
