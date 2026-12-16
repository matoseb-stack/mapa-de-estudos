"""Recorta as questões da 1ª fase do Exame de Ordem (OAB/FGV): caderno com texto, 2 colunas, 80 questões (A)–(D).
O número da questão vem sozinho numa linha ("6") no início da coluna; o rodapé ("TIPO 1 – BRANCA", "Página N") e o cabeçalho ficam de fora.
Gabarito (preliminar, tabela "PROVA TIPO 1" do PDF de gabaritos da FGV): linhas de números seguidas de linhas de letras.
Uso: OAB=/pasta python3 oab_gera.py <rótulo> [<gabarito.pdf>]   (caderno em $OAB/<rótulo>.pdf; saída em $OAB/out/<rótulo>/)"""
import sys, os, re, json, subprocess, html
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ita_ime'))
import ita_recorta as r
from PIL import Image
OAB = os.environ.get('OAB', '/tmp/oab'); DPI = 170
TOPO, BASE = 58, 786


def palavras(pdf):
    h = subprocess.run(['pdftotext', '-bbox', pdf, '-'], capture_output=True, text=True).stdout
    out = []
    for pg in re.findall(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', h, re.S):
        ws = [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', pg[2])]
        out.append(dict(W=float(pg[0]), H=float(pg[1]), w=ws))
    return out


def linhas(pg, xa, xb):
    ws = sorted([w for w in pg['w'] if xa <= (w[0] + w[2]) / 2 < xb and TOPO < w[1] < BASE], key=lambda w: (round(w[3] / 3), w[0]))
    ls = []
    for w in ws:
        if ls and abs(ls[-1]['b'] - w[3]) < 2.5: ls[-1]['w'].append(w); ls[-1]['y0'] = min(ls[-1]['y0'], w[1]); ls[-1]['y1'] = max(ls[-1]['y1'], w[3])
        else: ls.append(dict(y0=w[1], y1=w[3], b=w[3], w=[w]))
    for l in ls: l['t'] = ' '.join(x[4] for x in sorted(l['w'], key=lambda x: x[0])); l['x0'] = min(x[0] for x in l['w'])
    return ls


def gabarito(pdf, tipo=1):
    """{n: letra} do bloco "PROVA TIPO <tipo>" (linhas de números seguidas de linhas de letras); anulada = 'ANULADA' fica sem letra."""
    t = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    ini = re.search(r'TIPO\s+%d\b' % tipo, t)
    if not ini: return {}
    fim = re.search(r'TIPO\s+%d\b' % (tipo + 1), t[ini.end():])
    bloco = t[ini.end(): ini.end() + fim.start()] if fim else t[ini.end():]
    ls = [l for l in bloco.splitlines() if l.strip()]
    g = {}
    for i, l in enumerate(ls[:-1]):
        nums = re.findall(r'\d+', l)
        if len(nums) >= 10 and not re.search(r'[A-Za-z]', l):
            letras = re.findall(r'ANULADA|[A-D\*]', ls[i + 1])
            for n, v in zip(nums, letras):
                if v in 'ABCD' and len(v) == 1: g[int(n)] = v
    return g


def gera(rot, gab=None):
    pdf = f'{OAB}/{rot}.pdf'; out = f'{OAB}/out/{rot}'; os.makedirs(out, exist_ok=True)
    pgs = palavras(pdf); k = DPI / 72.0
    imgs = r.renderiza(pdf, DPI, range(len(pgs)))
    itens = []; atual = None; prox = 1
    for pi, pg in enumerate(pgs):
        for xa, xb in ((0, pg['W'] / 2), (pg['W'] / 2, pg['W'])):
            ls = linhas(pg, xa, xb)
            for i, l in enumerate(ls):
                fim = ls[i + 1]['y0'] - 1 if i + 1 < len(ls) else BASE
                if re.fullmatch(r'\d{1,2}', l['t']) and int(l['t']) == prox and prox <= 80 and l['x0'] < xa + 60 and (i + 1 >= len(ls) or ls[i + 1]['y0'] - l['y1'] < 40):
                    atual = dict(n=prox, tr=[], d=False); itens.append(atual); prox += 1
                if atual is None or atual.get('fim'): continue
                if atual['d'] and l['x0'] < (50 if xa == 0 else 319) and not re.match(r'^\(D\)', l['t']):      # depois da alternativa (D), linha sem recuo = acabou a questão
                    atual['fim'] = True; continue
                if re.match(r'^\(D\)', l['t']): atual['d'] = True
                tr = atual['tr']
                if tr and tr[-1][0] == pi and tr[-1][3] == xa and abs(tr[-1][2] - l['y0']) < 16: tr[-1] = (pi, tr[-1][1], fim, xa, xb)
                else: tr.append((pi, l['y0'] - 2, fim, xa, xb))
    g = gabarito(f'{OAB}/{gab}') if gab else {}
    recs = []
    for it in itens:
        parts = []
        for pi, y0, y1, xa, xb in it['tr']:
            if y1 - y0 < 4: continue
            c = imgs[pi].crop((int((xa + 14 if xa == 0 else xa + 2) * k), int(max(0, y0) * k), int((xb - 4 if xa else xb - 6) * k), int(min(BASE + 4, y1) * k)))
            parts.append(c)
        if not parts: continue
        w = max(p.width for p in parts); h = sum(p.height for p in parts)
        j = Image.new('RGB', (w, h), (255, 255, 255)); y = 0
        for p in parts: j.paste(p, (0, y)); y += p.height
        j = r.trim(j, 8)
        if j.width > 1000: j = j.resize((1000, int(j.height * 1000 / j.width)), Image.LANCZOS)
        j.save(f'{out}/{it["n"]}.webp', quality=80, method=6)
        txt = []
        for pi, y0, y1, xa, xb in it['tr']:
            ws = sorted([w for w in pgs[pi]['w'] if xa <= (w[0] + w[2]) / 2 < xb and y0 - 2 <= w[1] < y1 + 1], key=lambda w: (round(w[3] / 3), w[0]))
            txt.append(' '.join(w[4] for w in ws))
        recs.append(dict(n=it['n'], g=g.get(it['n']), sh=[], txt=re.sub(r'\s+', ' ', ' '.join(txt)).strip()))
    json.dump(recs, open(f'{OAB}/out/oab_{rot}.json', 'w'), ensure_ascii=False)
    print(rot, 'questões', len(recs), 'sem gabarito', [x['n'] for x in recs if not x['g']], 'faltando', [n for n in range(1, 81) if n not in {x['n'] for x in recs}], flush=True)


if __name__ == '__main__':
    gera(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
