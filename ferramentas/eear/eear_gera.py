"""Recorta as questões do Exame de Admissão ao CFS da EEAR (Escola de Especialistas de Aeronáutica): caderno com texto, 2 colunas,
96 questões a–d (1–24 Português, 25–48 Inglês, 49–72 Matemática, 73–96 Física). O gabarito vem do próprio PDF ("Gabarito Provisório",
linhas "NN  X  Solicitar recurso dessa questão"): é o provisório, divulgado logo depois da prova.
Uso: EEAR=/pasta python3 eear_gera.py <rótulo>   (caderno em $EEAR/<rótulo>.pdf; saída em $EEAR/out/<rótulo>/)
Textos de apoio: "Read the text and answer questions 25, 26 and 27" e, no Português, o bloco que termina em
"As questões de 01 a 04 referem-se ao texto acima." — cada um vira apoio-<k>.webp ligado às questões citadas."""
import sys, os, re, json, subprocess, html
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ita_ime'))
import ita_recorta as r
from PIL import Image
EEAR = os.environ.get('EEAR', '/tmp/eear'); DPI = 170
TOPO, RODAPE = 22, 72
RE_Q = re.compile(r'^(\d{2})\s*[–\-]\s')
RE_READ = re.compile(r'^Read the (?:text|texts|comic|chart)[^.]*?questions?\s+([\d, and]+)', re.I)
RE_SEC = re.compile(r'^AS QUEST[ÕO]ES DE \d+ A \d+', re.I)
RE_ACIMA = re.compile(r'^As quest[õo]es de (\d+) a (\d+) referem-se ao texto acima', re.I)


def palavras(pdf):
    h = subprocess.run(['pdftotext', '-bbox', pdf, '-'], capture_output=True, text=True).stdout
    out = []
    for pg in re.findall(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', h, re.S):
        ws = [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', pg[2])]
        out.append(dict(W=float(pg[0]), H=float(pg[1]), w=ws))
    return out


def limite(pg):
    ys = [w[1] for w in pg['w'] if w[4] in ('Página', 'Pagina') and w[1] > pg['H'] * 0.8]
    return (min(ys) - 1) if ys else pg['H'] - RODAPE


def linhas(pg, xa, xb):
    ws = sorted([w for w in pg['w'] if xa <= (w[0] + w[2]) / 2 < xb and TOPO < w[1] < limite(pg)], key=lambda w: (round(w[3] / 3), w[0]))
    ls = []
    for w in ws:
        if ls and abs(ls[-1]['b'] - w[3]) < 2.5: ls[-1]['w'].append(w); ls[-1]['y1'] = max(ls[-1]['y1'], w[3]); ls[-1]['y0'] = min(ls[-1]['y0'], w[1])
        else: ls.append(dict(y0=w[1], y1=w[3], b=w[3], w=[w]))
    for l in ls: l['t'] = ' '.join(x[4] for x in sorted(l['w'], key=lambda x: x[0])); l['x0'] = min(x[0] for x in l['w'])
    return ls


def gabarito(pdf):
    t = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    g = {}
    for m in re.finditer(r'(?<!\d)(\d{2})\s+([A-D])\s+Solicitar', t): g[int(m.group(1))] = m.group(2)
    if not g:                                   # gabarito OFICIAL: "NN  X" em 4 colunas; ANULADA fica sem letra
        i = t.find('GABARITO OFICIAL')
        for m in re.finditer(r'(?<!\d)(\d{2})\s+(ANULADA|[A-D])\b', t[i:] if i >= 0 else t):
            if m.group(2) != 'ANULADA': g[int(m.group(1))] = m.group(2)
    return g


def gera(rot):
    pdf = f'{EEAR}/{rot}.pdf'; out = f'{EEAR}/out/{rot}'; os.makedirs(out, exist_ok=True)
    pgs = palavras(pdf); k = DPI / 72.0
    ini = next(i for i, p in enumerate(pgs) if any(RE_Q.match(l['t']) for xa, xb in ((0, p['W'] / 2), (p['W'] / 2, p['W'])) for l in linhas(p, xa, xb)))
    imgs = r.renderiza(pdf, DPI, range(ini, len(pgs)))
    itens = []; atual = None      # item = dict(tipo, n|lista, trechos=[(pi, y0, y1, xa, xb)])
    for pi in range(ini, len(pgs)):
        pg = pgs[pi]
        if any(w[4].upper().startswith('PROVIS') for w in pg['w']): break          # páginas do gabarito
        for xa, xb in ((0, pg['W'] / 2), (pg['W'] / 2, pg['W'])):
            ls = linhas(pg, xa, xb)
            for i, l in enumerate(ls):
                t = l['t']; fim = ls[i + 1]['y0'] - 1 if i + 1 < len(ls) else limite(pg)
                if t.lower().startswith('rascunho'): atual = None; continue
                m = RE_Q.match(t); rd = RE_READ.match(t); sec = RE_SEC.match(t); ac = RE_ACIMA.match(t)
                if m and l['x0'] < xa + 60 and int(m.group(1)) <= 96:
                    atual = dict(tipo='q', n=int(m.group(1)), tr=[]); itens.append(atual)
                elif rd:
                    nums = [int(x) for x in re.findall(r'\d+', rd.group(1))]
                    atual = dict(tipo='a', lista=nums, tr=[]); itens.append(atual)
                elif sec:
                    atual = dict(tipo='p', lista=[], tr=[]); itens.append(atual)          # pode virar apoio se achar "referem-se ao texto acima"
                if atual is None: continue
                if ac and atual['tipo'] == 'p': atual['lista'] = list(range(int(ac.group(1)), int(ac.group(2)) + 1)); atual['tipo'] = 'a'
                tr = atual['tr']
                if tr and tr[-1][0] == pi and tr[-1][3] == xa and abs(tr[-1][2] - l['y0']) < 14: tr[-1] = (pi, tr[-1][1], fim, xa, xb)
                else: tr.append((pi, l['y0'] - 2, fim, xa, xb))
    g = gabarito(pdf); recs = []; apoios = []
    def monta(tr):
        parts = []
        for pi, y0, y1, xa, xb in tr:
            if min(limite(pgs[pi]), y1 - 1) - max(0, y0) < 4: continue
            im = imgs[pi]; c = im.crop((int((20 if xa == 0 else xa + 1) * k), int(max(0, y0) * k), int((xb + 1 if xa == 0 else pgs[pi]['W'] - 14) * k), int(min(limite(pgs[pi]), y1 - 1) * k)))
            parts.append(c)
        if not parts: return None
        w = max(p.width for p in parts); h = sum(p.height for p in parts)
        j = Image.new('RGB', (w, h), (255, 255, 255)); y = 0
        for p in parts: j.paste(p, (0, y)); y += p.height
        import numpy as np
        a2 = np.array(j.convert('L')); esc = a2 < 140
        for x in np.where(esc.mean(axis=0) > 0.55)[0]:                      # filete vertical entre colunas
            if esc.shape[0] > 30: a2[:, max(0, x - 1):x + 2] = 255
        for y in np.where(esc.mean(axis=1) > 0.6)[0]: a2[max(0, y - 1):y + 2, :] = 255          # filete do rodapé
        j = r.trim(Image.fromarray(a2).convert('RGB'), 8)
        if j.width > 1000: j = j.resize((1000, int(j.height * 1000 / j.width)), Image.LANCZOS)
        return j
    # os blocos "p" sem lista são só o cabeçalho da seção: ignorados
    ap_n = 0
    for it in itens:
        if it['tipo'] == 'a' and it['tr']:
            im0 = monta(it['tr'])
            if im0 is None: continue
            ap_n += 1; nome = f'apoio-{ap_n}'; im0.save(f'{out}/{nome}.webp', quality=80, method=6)
            apoios.append((nome, it['lista']))
    for it in itens:
        if it['tipo'] != 'q' or not it['tr']: continue
        n = it['n']; im = monta(it['tr'])
        if im is None: continue
        im.save(f'{out}/{n}.webp', quality=80, method=6)
        partes = []
        for pi, y0, y1, xa, xb in it['tr']:
            ws = sorted([w for w in pgs[pi]['w'] if xa <= (w[0] + w[2]) / 2 < xb and y0 - 2 <= w[1] < y1 + 1], key=lambda w: (round(w[3] / 3), w[0]))
            partes.append(' '.join(w[4] for w in ws))
        recs.append(dict(n=n, g=g.get(n), sh=[a for a, lst in apoios if n in lst], txt=re.sub(r'\s+', ' ', ' '.join(partes)).strip()))
    json.dump(recs, open(f'{EEAR}/out/eear_{rot}.json', 'w'), ensure_ascii=False)
    nn = sorted(x['n'] for x in recs)
    print(rot, 'questões', len(recs), 'sem gabarito', [x['n'] for x in recs if not x['g']], 'faltando', [n for n in range(1, 97) if n not in nn], 'apoios', apoios, flush=True)


if __name__ == '__main__':
    for a in sys.argv[1:]: gera(a)
