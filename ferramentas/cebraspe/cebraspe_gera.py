"""Recorta cadernos do Cebraspe (itens "certo/errado", texto, 2 colunas) e lê o gabarito definitivo.
O item começa com o número colado ao texto ("15 O pronome…") na margem da coluna; as linhas seguintes do item têm recuo.
Linhas sem recuo entre dois itens = texto de apoio / comando ("Com relação…, julgue os itens a seguir"); o grupo vale para os itens seguintes
(um comando curto que cita "texto" mantém o texto longo anterior). Linhas "Assunto:…" e "campanha PRF @twitter" pertencem ao item anterior.
Uso: CEB=/pasta python3 cebraspe_gera.py <rótulo> <primeiro> <último> [<gabarito.pdf> [<regex da 1ª linha útil|-> [<pagina:y_esq[:y_dir] de corte|-> [<itens só com o número, ex. 24,25,26|-> [<margem esq:dir das colunas, ex. 37:303> [<tolerância> [<pág=margem direita,...>]]]]]]]  (caderno em $CEB/<rótulo>.pdf; saída em $CEB/out/<rótulo>/)"""
import sys, os, re, json, subprocess, html
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ita_ime'))
import ita_recorta as r
from PIL import Image
CEB = os.environ.get('CEB', '/tmp/ceb'); DPI = 170
TOPO, BASE = 42, 804     # os rodapés começam em ~805; a última linha do corpo chega a y0 ≈ 802 (com 800 ela era cortada e o item saía truncado)
TOL = [2.6]          # tolerância do alinhamento do número do item
CSP = {}             # margem da coluna direita por página (índice) quando ela muda
CS = [28, 303]      # margem esquerda das colunas (onde o número do item começa)
JUNK = re.compile(r'^(Espaço livre|BLOCO [IVX]+|CEBRASPE|RASCUNHO|Cargo: |– \d+ –)', re.I)
ANEXA = re.compile(r'^(Assunto:|campanha PRF)')


def _dig(t):
    """Cadernos do Cespe de 2016 trazem o número do item em fonte própria (dígito d = código 0x12 + d); troca por dígitos normais."""
    return ''.join(chr(48 + ord(ch) - 0x12) for ch in t) if t and len(t) <= 3 and all(0x12 <= ord(ch) <= 0x1b for ch in t) else t


def palavras(pdf):
    h = subprocess.run(['pdftotext', '-bbox', pdf, '-'], capture_output=True, text=True).stdout
    out = []
    for pg in re.findall(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', h, re.S):
        ws = [(float(a), float(b), float(c), float(d), _dig(html.unescape(t))) for a, b, c, d, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', pg[2])]
        out.append(dict(W=float(pg[0]), H=float(pg[1]), w=ws))
    return out


def linhas(pg, xa, xb):
    ws = sorted([w for w in pg['w'] if xa <= (w[0] + w[2]) / 2 < xb and TOPO < w[1] < BASE], key=lambda w: (round(w[3] / 3), w[0]))
    ls = []
    for w in ws:
        if ls and abs(ls[-1]['b'] - w[3]) < 2.5: ls[-1]['w'].append(w); ls[-1]['y0'] = min(ls[-1]['y0'], w[1]); ls[-1]['y1'] = max(ls[-1]['y1'], w[3])
        else: ls.append(dict(y0=w[1], y1=w[3], b=w[3], w=[w]))
    for l in ls:
        l['w'].sort(key=lambda x: x[0]); l['t'] = ' '.join(x[4] for x in l['w']); l['x0'] = l['w'][0][0]
    return ls


def gabarito(pdf):
    """{n: 'C'|'E'|'X'} das linhas 'Item …' e 'Gabarito …' do PDF de gabaritos definitivos (X = anulado)."""
    t = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    ls = [l for l in t.splitlines() if l.strip()]; g = {}
    for i, l in enumerate(ls[:-1]):
        if l.strip().startswith('Item') and ls[i + 1].strip().startswith('Gabarito'):
            nums = re.findall(r'\d+', l); vs = ls[i + 1].split()[1:]
            for n, v in zip(nums, vs):
                if v in ('C', 'E', 'X') and int(n) > 0: g[int(n)] = v
    return g


def segmenta(pgs, n0, n1, ini=None, corte=None, sozinhos=()):
    """Lê as linhas em ordem de leitura; devolve itens [{n, tr:[(pg,y0,y1,xa,xb)]}] e grupos de apoio [{ls:[...]}] com o grupo vigente de cada item."""
    itens = []; grupos = []; atual = None; gcur = None; prox = n0; em_item = False; pulando = bool(ini)
    for pi, pg in enumerate(pgs):
        for xa, xb, cs in ((0, pg['W'] / 2, CS[0]), (pg['W'] / 2, pg['W'], CSP.get(pi, CS[1]))):
            todas = linhas(pg, xa, xb)
            if corte:
                cp, cy = corte[0], (corte[1] if xa == 0 else corte[-1])
                todas = [l for l in todas if pi > cp or (pi == cp and l['y0'] >= cy)]
            ls = todas
            for i, l in enumerate(ls):
                fim = ls[i + 1]['y0'] - 1 if i + 1 < len(ls) else BASE
                if pulando:
                    if re.match(ini, l['t']): pulando = False
                    else: continue
                w0 = l['w'][0]
                if JUNK.match(l['t']): em_item = False; continue
                if i > 0 and em_item and l['y0'] - ls[i - 1]['y1'] > 18: em_item = False      # vão grande = acabou o item
                if re.fullmatch(r'\d{1,3}', w0[4]) and int(w0[4]) == prox and prox <= n1 and abs(w0[0] - cs) < TOL[0] and ((len(l['w']) > 1 and l['w'][1][0] > w0[0] + 8) or int(w0[4]) in sozinhos):
                    if gcur: grupos.append(gcur); gcur = None
                    atual = dict(n=prox, tr=[], g=len(grupos) - 1); itens.append(atual); prox += 1; em_item = True
                elif em_item and ANEXA.match(l['t']):
                    em_item = False       # a linha anexada ainda é do item, mas o que vem depois é apoio
                elif em_item and l['x0'] > cs + 8:
                    pass
                else:
                    em_item = False
                    if gcur is None: gcur = dict(ls=[])
                    gcur['ls'].append((pi, l['y0'] - 4, fim, xa, xb, l['t'])); continue
                tr = atual['tr']
                if tr and tr[-1][0] == pi and tr[-1][3] == xa and abs(tr[-1][2] - l['y0']) < 16: tr[-1] = (pi, tr[-1][1], fim, xa, xb)
                else: tr.append((pi, l['y0'] - 3, fim, xa, xb))
    return itens, grupos


def apoios(grupos):
    """Para cada grupo, a lista de grupos que valem (texto longo anterior + comando curto que cita 'texto')."""
    res = []; longo = None
    for gi, g in enumerate(grupos):
        txt = ' '.join(x[5] for x in g['ls']); curto = len(g['ls']) < 6
        if curto and longo is not None and re.search(r'\btexto\b', txt, re.I): res.append([longo, gi])
        else:
            res.append([gi])
            if not curto: longo = gi
    return res


def frag_img(imgs, k, frags, pgs):
    """Junta os trechos (pg, y0, y1, xa, xb) numa só imagem, uma coluna por trecho."""
    parts = []
    for pi, y0, y1, xa, xb in frags:
        if y1 - y0 < 4: continue
        cs = CS[0] if xa == 0 else CSP.get(pi, CS[1])
        parts.append(imgs[pi].crop((int((cs - 5 if xa == 0 else cs - 3) * k), int(max(0, y0) * k), int((cs + 267 if xa == 0 else cs + 270) * k), int(min(BASE + 2, y1) * k))))
    if not parts: return None
    w = max(p.width for p in parts); h = sum(p.height for p in parts)
    j = Image.new('RGB', (w, h), (255, 255, 255)); y = 0
    for p in parts: j.paste(p, (0, y)); y += p.height
    j = r.trim(j, 8)
    if j.width > 1000: j = j.resize((1000, int(j.height * 1000 / j.width)), Image.LANCZOS)
    return j


def texto(pgs, frags):
    t = []
    for pi, y0, y1, xa, xb in frags:
        ws = sorted([w for w in pgs[pi]['w'] if xa <= (w[0] + w[2]) / 2 < xb and y0 - 2 <= w[1] < y1 + 1], key=lambda w: (round(w[3] / 3), w[0]))
        t.append(' '.join(w[4] for w in ws))
    return re.sub(r'\s+', ' ', ' '.join(t)).strip()


def gera(rot, n0, n1, gab=None, ini=None, corte=None, sozinhos=()):
    pdf = f'{CEB}/{rot}.pdf'; out = f'{CEB}/out/{rot}'; os.makedirs(out, exist_ok=True)
    pgs = palavras(pdf); k = DPI / 72.0; imgs = r.renderiza(pdf, DPI, range(len(pgs)))
    itens, grupos = segmenta(pgs, n0, n1, ini, corte, sozinhos); vig = apoios(grupos)
    g = gabarito(f'{CEB}/{gab}') if gab else {}
    # os fragmentos "Assunto:…" ficam no item anterior; o apoio de cada grupo
    usados = {}
    for it in itens:
        for gi in (vig[it['g']] if it['g'] >= 0 else []): usados.setdefault(gi, None)
    for gi in usados:
        fr = []; ls = grupos[gi]['ls']
        for (pi, y0, y1, xa, xb, t) in ls:
            if fr and fr[-1][0] == pi and fr[-1][3] == xa: fr[-1] = (pi, fr[-1][1], y1, xa, xb)
            else: fr.append((pi, y0, y1, xa, xb))
        # o último trecho de cada coluna vai só até a última linha de texto (menos folga para o próximo item)
        im = frag_img(imgs, k, fr, pgs)
        if im: im.save(f'{out}/apoio-{gi}.webp', quality=80, method=6)
        usados[gi] = texto(pgs, fr)
    recs = []
    for it in itens:
        im = frag_img(imgs, k, [(a, b, c, d, e) for a, b, c, d, e in it['tr']], pgs)
        if im is None: continue
        im.save(f'{out}/{it["n"]}.webp', quality=80, method=6)
        recs.append(dict(n=it['n'], g=g.get(it['n']), ap=vig[it['g']] if it['g'] >= 0 else [], txt=texto(pgs, it['tr'])))
    json.dump(dict(itens=recs, apoio={str(k_): v for k_, v in usados.items()}), open(f'{CEB}/out/ceb_{rot}.json', 'w'), ensure_ascii=False)
    falt = [n for n in range(n0, n1 + 1) if n not in {x['n'] for x in recs}]
    print(rot, 'itens', len(recs), 'grupos de apoio', len(usados), 'sem gabarito', [x['n'] for x in recs if not x['g']], 'faltando', falt, 'anuladas', [x['n'] for x in recs if x['g'] == 'X'], flush=True)


if __name__ == '__main__':
    if len(sys.argv) > 8: CS[:] = [float(x) for x in sys.argv[8].split(':')]
    if len(sys.argv) > 9: TOL[0] = float(sys.argv[9])
    if len(sys.argv) > 10: CSP.update({int(a): float(b) for a, b in (x.split('=') for x in sys.argv[10].split(','))})
    gera(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else None, sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != '-' else None, tuple(float(x) for x in sys.argv[6].split(':')) if len(sys.argv) > 6 and sys.argv[6] != '-' else None, tuple(int(x) for x in sys.argv[7].split(',')) if len(sys.argv) > 7 and sys.argv[7] != '-' else ())
