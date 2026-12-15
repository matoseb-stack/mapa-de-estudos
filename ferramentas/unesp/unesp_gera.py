"""Recorta as questões da 1ª fase do Vestibular Unesp (Prova de Conhecimentos Gerais, 90 questões A–E, duas colunas) e lê o gabarito.
Uso: python3 unesp_gera.py <ano> ...   (PDFs em $UN/p<ano>.pdf e $UN/g<ano>.pdf; saída em $UN/out)
Cadernos e gabaritos (Versão 1, a divulgada à imprensa pela Vunesp): cópias do Estratégia Vestibulares (vestibulares.estrategia.com/portal/wp-content/uploads/...),
porque vunesp.com.br dá 403 para robôs. A questão começa na linha "QUESTÃO NN"; o texto de apoio começa na chamada "para responder às questões de X a Y"
e vale para as questões dessa faixa. Baseado em ferramentas/fuvest/fuvest_gera.py."""
import sys, os, re, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ita_ime'))
import ita_recorta as r
from PIL import Image
UN = os.environ.get('UN', '/tmp/un'); OUT = f'{UN}/out'; DPI = 170
TOPO, RODAPE = 18, 36
RX_Q = re.compile(r'^QUESTAO\s+(\d{1,2})$')
RX_FAIXA = re.compile(r'QUESTOES\s+(?:DE\s+)?(\d{1,2})\s*(?:A|E|AO)\s*(\d{1,2})')
RX_CHAMA = re.compile(r'RESPONDER|^LEIA|^EXAMINE|^OBSERVE|^ANALISE|^CONSIDERE|^INSTRUCAO')


def colunas(pg):
    W, H = pg['W'], pg['H']; mid = W / 2
    cols = []
    for ci, (a, b) in enumerate([(0, mid), (mid, W)]):
        ls = [l for l in pg['lines'] if a <= l['x0'] < b and TOPO < l['y0'] < H - RODAPE and l['t'].strip()]
        cols.append(dict(ci=ci, x0=a, x1=b, ls=sorted(ls, key=lambda z: (z['y0'], z['x0']))))
    return cols


def chamada(ls, i):
    """(faixa, y) se a linha i (ou ela junto com a seguinte) é a chamada de um texto de apoio."""
    t = r.norm(ls[i]['t']).strip()
    if not RX_CHAMA.search(t): return None
    seg = r.norm(ls[i + 1]['t']).strip() if i + 1 < len(ls) else ''
    junta = (t[:-1] + seg) if t.endswith('-') else (t + ' ' + seg)        # "ques-" + "tões" -> "questões"
    for janela in (t, junta):
        m = RX_FAIXA.search(janela)
        if m: return (int(m.group(1)), int(m.group(2)))
        m = re.search(r'QUESTAO\s+(\d{1,2})\b', janela)
        if m and 'RESPONDER' in janela: return (int(m.group(1)), int(m.group(1)))
    return None


def D(m):
    """folga acima da marca: o título 'QUESTÃO NN' é uma faixa azul que começa ~7 pt acima do texto"""
    return 7 if m[0] == 'q' else 3


def segmenta(pgs, total=90):
    Q = {}; SH = {}; cur = None; prox = 1
    for pi, pg in enumerate(pgs):
        H = pg['H']
        for col in colunas(pg):
            ls = col['ls']
            if not ls: continue
            top = TOPO; bot = H - RODAPE
            marks = []
            for i, l in enumerate(ls):
                t = r.norm(l['t']).strip(); m = RX_Q.match(t)
                if m and int(m.group(1)) == prox:
                    marks.append(('q', prox, l['y0'])); prox += 1; continue
                ft = chamada(ls, i)
                if ft and (not marks or marks[-1][0] != 's' or marks[-1][1] != ft) and prox <= total + 1:
                    if not (marks and marks[-1][0] == 's' and abs(marks[-1][2] - l['y0']) < 30): marks.append(('s', ft, l['y0']))
            marks.sort(key=lambda z: z[2])
            first = marks[0][2] if marks else bot
            above = [l for l in ls if l['y1'] <= first + 1]
            seg = (pi, col['x0'], col['x1'], top, first - (D(marks[0]) if marks else 3))
            if isinstance(cur, tuple) and cur[0] == 's' and seg[4] > top + 2: SH[cur[1]]['segs'].append(seg)
            elif isinstance(cur, int) and cur in Q and seg[4] > top + 2 and not Q[cur]['fim'] and above:
                Q[cur]['segs'].append(seg); Q[cur]['lines'] += [l['t'] for l in above]
            for k, mk in enumerate(marks):
                y0 = mk[2] - D(mk); y1 = (marks[k + 1][2] - D(marks[k + 1])) if k + 1 < len(marks) else bot
                if mk[0] == 'q':
                    n = mk[1]; cur = n
                    Q[n] = dict(segs=[(pi, col['x0'], col['x1'], y0, y1)], lines=[l['t'] for l in ls if y0 <= l['y0'] < y1], fim=False)
                else:
                    cur = ('s', mk[1]); SH[mk[1]] = dict(segs=[(pi, col['x0'], col['x1'], y0, y1)])
            if isinstance(cur, int) and cur in Q and any(re.match(r'^\(E\)', t) for t in Q[cur]['lines']): Q[cur]['fim'] = True
    return Q, SH


def corta(segs, imgs):
    k = DPI / 72.0; parts = []
    for (pi, xa, xb, y0, y1) in segs:
        im = imgs[pi]; x0 = max(0, int((xa + (14 if xa == 0 else 2)) * k)); x1 = min(im.width, int((xb - (2 if xa == 0 else 14)) * k))
        y0 = max(0, int(y0 * k)); y1 = min(im.height, int(y1 * k))
        if y1 - y0 < 8: continue
        parts.append(r.trim(im.crop((x0, y0, x1, y1)), 6))
    if not parts: return None
    w = max(p.width for p in parts); h = sum(p.height for p in parts) + 8 * (len(parts) - 1)
    out = Image.new('RGB', (w, h), 'white'); y = 0
    for p in parts: out.paste(p, (0, y)); y += p.height + 8
    return out


def gabarito(pdf):
    t = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    t = t.split('Versão', 1)[-1]
    return {int(a): b for a, b in re.findall(r'(?<!\d)(\d{1,2})\s*-\s*([A-E])\b', t)}


def ano_(key):
    """key = '2025' (vestibular regular) ou '2025ma' (meio de ano); arquivos p<key>.pdf e g<key>.pdf"""
    ano = int(key[:4]); mo = key[4:].upper() or None
    pdf = f'{UN}/p{key}.pdf'; pgs = r.paginas(pdf)
    Q, SH = segmenta(pgs); g = gabarito(f'{UN}/g{key}.pdf')
    pags = set(s[0] for q in list(Q.values()) + list(SH.values()) for s in q['segs']); imgs = r.renderiza(pdf, DPI, pags)
    os.makedirs(f'{OUT}/{key}', exist_ok=True); recs = []
    for n, q in sorted(Q.items()):
        im = corta(q['segs'], imgs)
        if im is None: continue
        if im.height > 3200: print('  ALERTA recorte muito alto', ano, n, im.height); im = im.crop((0, 0, im.width, 3200))
        if im.width > 1000: im = im.resize((1000, int(im.height * 1000 / im.width)), Image.LANCZOS)
        im.save(f'{OUT}/{key}/{n}.webp', quality=78, method=6)
        sh = [k for k in SH if k[0] <= n <= k[1]]
        recs.append(dict(ano=ano, mo=mo, key=key, n=n, g=g.get(n), txt=' '.join(q['lines']), sh=sh))
    for k, s in SH.items():
        im = corta(s['segs'], imgs)
        if im is None: continue
        if im.height > 4200: print('  ALERTA texto de apoio muito alto', ano, k, im.height)
        if im.width > 1000: im = im.resize((1000, int(im.height * 1000 / im.width)), Image.LANCZOS)
        im.save(f'{OUT}/{key}/texto-{k[0]}-{k[1]}.webp', quality=78, method=6)
    json.dump(recs, open(f'{OUT}/unesp_{key}.json', 'w'), ensure_ascii=False)
    falta = [n for n in range(1, 91) if n not in Q]; sg = [n for n in Q if g.get(n) is None]
    print(key, 'questões', len(Q), 'faltam', falta, 'sem gabarito', sg, 'textos', sorted(SH), flush=True)


if __name__ == '__main__':
    for a in sys.argv[1:]: ano_(a)
