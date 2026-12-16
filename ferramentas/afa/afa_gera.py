"""Recorta as questões da prova de admissão da AFA (EPCAR: CFOAV/CFOINT/CFOINF; Inglês, Física, Português e Matemática, 4 alternativas a–d,
duas colunas, questão no formato "NN - enunciado") e lê o gabarito da VERSÃO A do mesmo PDF ("ANULADA" fica de fora).
Uso: AFA=/tmp/afa python3 afa_gera.py 2023   (PDF em $AFA/afa<ano>.pdf; saída em $AFA/out). PDF do Eu Militar (capa + prova + gabarito).
A leitura é por blocos (pdftotext -bbox-layout) porque a leitura por linha junta as duas colunas."""
import sys, os, re, json, subprocess, html
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ita_ime'))
import ita_recorta as r
from PIL import Image
AFA = os.environ.get('AFA', '/tmp/afa'); OUT = f'{AFA}/out'; DPI = 170; TOPO = 40; RODAPE = 30
RX_Q = re.compile(r'^(\d{2})\s*-\s')
SECOES = {'LINGUA INGLESA': 'ing', 'FISICA': 'fis', 'LINGUA PORTUGUESA': 'por', 'MATEMATICA': 'mat'}


def paginas(pdf):
    """Linhas montadas palavra por palavra e já separadas por coluna (a leitura por linha mistura as duas colunas)."""
    h = subprocess.run(['pdftotext', '-bbox', pdf, '-'], capture_output=True, text=True).stdout
    out = []
    for pg in re.findall(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', h, re.S):
        W, H, corpo = float(pg[0]), float(pg[1]), pg[2]; mid = W / 2
        ws = [(float(m[0]), float(m[1]), float(m[2]), float(m[3]), html.unescape(m[4])) for m in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', corpo)]
        ls = []
        for col in (0, 1):
            cw = sorted([w for w in ws if (w[0] < mid) == (col == 0)], key=lambda w: (round(w[1] / 3), w[0]))
            atual = []; y = None
            for w in cw:
                if atual and abs(w[1] - y) > 3: ls.append(atual); atual = []
                if not atual: y = w[1]
                atual.append(w)
            if atual: ls.append(atual)
        L = []
        for g in ls:
            g.sort(key=lambda w: w[0])
            L.append(dict(x0=g[0][0], y0=min(w[1] for w in g), x1=g[-1][2], y1=max(w[3] for w in g), t=' '.join(w[4] for w in g).strip()))
        out.append(dict(W=W, H=H, lines=L))
    return out


def faixa(ls, i):
    t = ls[i]['t']
    if not re.match(r'^(Directions?|Leia|Texto|Instru|Considere|Com base)', t, re.I): return None
    j = t + ' ' + (ls[i + 1]['t'] if i + 1 < len(ls) else '')
    m = re.search(r'quest(?:ões|oes|ions?)\s+(.*)', j, re.I)
    if not m: return None
    n = [int(x) for x in re.findall(r'(?<!\d)(\d{2})(?!\d)', m.group(1)[:60])]
    return (min(n), max(n)) if n else None


def segmenta(pgs, total=80):
    Q = {}; SH = {}; cur = None; prox = 1; sec = None
    for pi, pg in enumerate(pgs):
        H = pg['H']; mid = pg['W'] / 2
        for ci, (a, b) in enumerate([(0, mid), (mid, pg['W'])]):
            ls = sorted([l for l in pg['lines'] if a <= l['x0'] < b and TOPO < l['y0'] < H - RODAPE], key=lambda z: (z['y0'], z['x0']))
            if not ls: continue
            marks = []
            for i, l in enumerate(ls):
                n_ = r.norm(l['t']).strip()
                if n_ in SECOES: sec = SECOES[n_]; continue
                m = RX_Q.match(l['t'])
                if m and int(m.group(1)) == prox and prox <= total: marks.append(('q', prox, l['y0'], sec)); prox += 1; continue
                ft = faixa(ls, i)
                if ft and not (marks and marks[-1][0] == 's' and abs(marks[-1][2] - l['y0']) < 30): marks.append(('s', ft, l['y0'], sec))
            marks.sort(key=lambda z: z[2])
            first = marks[0][2] if marks else H - RODAPE
            above = [l for l in ls if l['y1'] <= first + 1]
            seg = (pi, a, b, TOPO, first - 3)
            rasc = any('RASCUNHO' in l['t'] for l in ls)
            if isinstance(cur, tuple) and cur[0] == 's' and seg[4] > TOPO + 2 and not rasc and len(SH[cur[1]]['segs']) < 4: SH[cur[1]]['segs'].append(seg)
            elif isinstance(cur, int) and cur in Q and seg[4] > TOPO + 2 and not Q[cur]['fim'] and above and not rasc and len(Q[cur]['segs']) < 2:
                Q[cur]['segs'].append(seg); Q[cur]['lines'] += [l['t'] for l in above]
                if any(re.match(r'^d\)', l['t']) for l in above): Q[cur]['fim'] = True
            for k, mk in enumerate(marks):
                y0 = mk[2] - 3; y1 = (marks[k + 1][2] - 3) if k + 1 < len(marks) else H - RODAPE
                if mk[0] == 'q':
                    n = mk[1]; cur = n
                    lines = [l['t'] for l in ls if y0 <= l['y0'] < y1]
                    Q[n] = dict(segs=[(pi, a, b, y0, y1)], lines=lines, fim=any(re.match(r'^d\)', t) for t in lines), sec=mk[3])
                else:
                    cur = ('s', mk[1]); SH[mk[1]] = dict(segs=[(pi, a, b, y0, y1)])
    return Q, SH


def sem_filete(im):
    """Apaga o filete vertical preto entre as colunas (colunas de pixels quase todas escuras nas bordas)."""
    import numpy as np
    a = np.asarray(im.convert('L')).copy(); h, w = a.shape; rgb = np.asarray(im).copy()
    for xs in (range(0, min(30, w)), range(max(0, w - 30), w)):
        for x in xs:
            if (a[:, x] < 110).mean() > 0.55: rgb[:, x] = 255
    return Image.fromarray(rgb)


def corta(segs, imgs):
    k = DPI / 72.0; parts = []
    for (pi, xa, xb, y0, y1) in segs:
        im = imgs[pi]; x0 = max(0, int((xa + (14 if xa == 0 else 2)) * k)); x1 = min(im.width, int((xb - (2 if xa == 0 else 14)) * k))
        y0 = max(0, int(y0 * k)); y1 = min(im.height, int(y1 * k))
        if y1 - y0 < 8: continue
        parts.append(r.trim(sem_filete(im.crop((x0, y0, x1, y1))), 6))
    if not parts: return None
    w = max(p.width for p in parts); h = sum(p.height for p in parts) + 8 * (len(parts) - 1)
    out = Image.new('RGB', (w, h), 'white'); y = 0
    for p in parts: out.paste(p, (0, y)); y += p.height + 8
    return out


def gabarito(pdf):
    """Primeira coluna (VERSÃO A) da tabela de gabarito oficial no fim do PDF."""
    t = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    i = t.find('GABARITO OFICIAL', t.find('PROVAS DE LÍNGUA INGLESA'))
    g = {}
    for ln in t[i:].splitlines():
        m = re.match(r'^\s*(\d{2})\s+([A-D]|ANULADA)\b', ln)
        if m and int(m.group(1)) not in g: g[int(m.group(1))] = m.group(2)
    return g


def gabarito_externo(pdf, versao='A'):
    """Gabarito em PDF à parte: três colunas (VERSÃO A | B | C), cada linha "NN  X  NN  X  NN  X"; 'ANULADA' fica de fora."""
    t = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    k = 'ABC'.index(versao.upper()); g = {}
    for ln in t.splitlines():
        trios = re.findall(r'(\d{2})\s+(ANULADA|[A-D])\b', ln)
        if len(trios) >= k + 1:
            n, v = trios[k]
            if int(n) not in g: g[int(n)] = v
    return g


def ano_(ano, gab_pdf=None, versao='A', arq=None):
    """arq = nome do PDF em $AFA (padrão afa<ano>.pdf); gab_pdf = gabarito à parte (se não, a tabela no fim do próprio PDF)."""
    pdf = f'{AFA}/{arq or f"afa{ano}.pdf"}'; pgs = paginas(pdf)
    Q, SH = segmenta(pgs); g = gabarito_externo(f'{AFA}/{gab_pdf}', versao) if gab_pdf else gabarito(pdf)
    pags = set(s[0] for q in list(Q.values()) + list(SH.values()) for s in q['segs']); imgs = r.renderiza(pdf, DPI, pags)
    os.makedirs(f'{OUT}/{ano}', exist_ok=True); recs = []
    for n, q in sorted(Q.items()):
        im = corta(q['segs'], imgs)
        if im is None: continue
        if im.height > 3200: print('  ALERTA recorte muito alto', n, im.height); im = im.crop((0, 0, im.width, 3200))
        if im.width > 1000: im = im.resize((1000, int(im.height * 1000 / im.width)), Image.LANCZOS)
        im.save(f'{OUT}/{ano}/{n}.webp', quality=78, method=6)
        recs.append(dict(ano=ano, n=n, g=g.get(n), sec=q['sec'], txt=' '.join(q['lines']), sh=[k for k in SH if k[0] <= n <= k[1]]))
    for k, s in SH.items():
        im = corta(s['segs'], imgs)
        if im is None: continue
        if im.width > 1000: im = im.resize((1000, int(im.height * 1000 / im.width)), Image.LANCZOS)
        im.save(f'{OUT}/{ano}/texto-{k[0]}-{k[1]}.webp', quality=78, method=6)
    json.dump(recs, open(f'{OUT}/afa_{ano}.json', 'w'), ensure_ascii=False)
    por = {}
    for q in recs: por.setdefault(q['sec'], []).append(q['n'])
    print(ano, 'questões', len(Q), {k: (min(v), max(v), len(v)) for k, v in por.items()}, 'gabarito', len(g), 'textos', sorted(SH), flush=True)


if __name__ == '__main__':
    for a in sys.argv[1:]: ano_(int(a))
