"""Recorta as questões da prova da ESA (Escola de Sargentos das Armas, Exame Intelectual, área Geral, 50 questões A–E, cada uma numa caixa
com o número num círculo na margem) e lê o gabarito definitivo, onde a resposta certa é uma bolinha PRETA (detectada por imagem).
Uso: ESA=/tmp/esa python3 esa_gera.py 2024   (prova em $ESA/p<ano>.pdf, gabarito em $ESA/g<ano>.pdf; saída em $ESA/out)
Provas: cópia do QConcursos (arquivos.qconcursos.com/prova/arquivo_prova/...); gabaritos: cópia do Estratégia Militares do documento da ESA.
Página 1 do gabarito = Prova Modelo A (o caderno é o Tipo A); "ANULADA" fica de fora."""
import sys, os, re, json, subprocess, html
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ita_ime'))
import ita_recorta as r
from PIL import Image
ESA = os.environ.get('ESA', '/tmp/esa'); OUT = f'{ESA}/out'; DPI = 170
TOPO, RODAPE = 62, 36


def palavras(pdf, pag=None):
    h = subprocess.run(['pdftotext', '-bbox'] + (['-f', str(pag), '-l', str(pag)] if pag else []) + [pdf, '-'], capture_output=True, text=True).stdout
    out = []
    for pg in re.findall(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', h, re.S):
        ws = [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', pg[2])]
        out.append(dict(W=float(pg[0]), H=float(pg[1]), w=ws))
    return out


def gabarito(pdf, pagina=1):
    """Letra marcada (bolinha preta) de cada questão da página do modelo; devolve {n: 'A'..'E' ou None (anulada)}."""
    pg = palavras(pdf, pagina)[0]
    subprocess.run(['pdftoppm', '-f', str(pagina), '-l', str(pagina), '-r', '150', '-gray', '-png', pdf, f'{ESA}/_gab'], check=True)
    f = sorted(x for x in os.listdir(ESA) if x.startswith('_gab'))[-1]
    im = Image.open(f'{ESA}/{f}').convert('L'); k = 150 / 72.0
    letras = {'Ⓐ': 'A', 'Ⓑ': 'B', 'Ⓒ': 'C', 'Ⓓ': 'D', 'Ⓔ': 'E'}
    nums = [(w[0], w[1], int(w[4])) for w in pg['w'] if re.fullmatch(r'\d{2}', w[4]) and int(w[4]) <= 60]
    bol = [w for w in pg['w'] if w[4] in letras]
    g = {}
    for x, y, n in nums:
        linha = [w for w in bol if abs(w[1] - y) < 6 and x < w[0] < x + 110]    # só a própria coluna
        if not linha: g[n] = None; continue                    # "ANULADA" (sem bolinhas)
        escuros = []
        for w in linha:
            cx, cy = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
            c = im.crop((int((cx - 4) * k), int((cy - 4) * k), int((cx + 4) * k), int((cy + 4) * k)))
            escuros.append((sum(c.get_flattened_data() if hasattr(c,'get_flattened_data') else c.getdata()) / max(1, c.width * c.height), letras[w[4]]))
        m = min(escuros)
        g[n] = m[1] if m[0] < 90 else None
    for x in os.listdir(ESA):
        if x.startswith('_gab'): os.remove(f'{ESA}/{x}')
    return {n: l for n, l in g.items()}


def segmenta(pgs, total=50):
    marcas = []; prox = 1
    for pi, pg in enumerate(pgs):
        for w in sorted(pg['w'], key=lambda w: (w[1], w[0])):
            if prox <= total and w[0] < 75 and TOPO < w[1] < pg['H'] - RODAPE and w[4] == '%02d' % prox:
                marcas.append((pi, prox, w[1])); prox += 1
    return marcas


def ano_(ano):
    pdf = f'{ESA}/p{ano}.pdf'; pgs = palavras(pdf); marcas = segmenta(pgs); g = gabarito(f'{ESA}/g{ano}.pdf')
    pags = set(m[0] for m in marcas); imgs = r.renderiza(pdf, DPI, pags); k = DPI / 72.0
    os.makedirs(f'{OUT}/{ano}', exist_ok=True); recs = []
    extras = []          # (índice da questão, algarismos romanos "Texto II", nome do arquivo)
    for i, (pi, n, y) in enumerate(marcas):
        prox_y = next((m[2] for m in marcas[i + 1:i + 2] if m[0] == pi), None)
        H = pgs[pi]['H']; y0 = y - 10; y1 = (prox_y - 10) if prox_y else (H - RODAPE)
        W = pgs[pi]['W']; ws = [w for w in pgs[pi]['w'] if y0 <= w[1] < y1]
        es = [w[3] for w in ws if w[4] == 'Ⓔ']                       # fim da caixa da questão = última alternativa (E)
        fim = (max(es) + 12) if es and y1 - (max(es) + 12) > 40 else y1
        im = imgs[pi]
        def corta(a, b2): return r.trim(im.crop((int(30 * k), max(0, int(a * k)), int((W - 30) * k), min(im.height, int(b2 * k)))), 8)
        c = corta(y0, fim)
        if c.width > 1000: c = c.resize((1000, int(c.height * 1000 / c.width)), Image.LANCZOS)
        c.save(f'{OUT}/{ano}/{n}.webp', quality=80, method=6)
        if fim < y1:                                                   # texto de apoio solto depois da caixa (vale para as questões seguintes)
            ex = [w for w in pgs[pi]['w'] if fim - 10 <= w[1] < y1]
            romanos = re.findall(r'TEXTO\s+([IVX]+)', ' '.join(w[4] for w in sorted(ex, key=lambda w: (round(w[1] / 4), w[0]))))
            if romanos:
                e = corta(fim - 6, y1)
                prox = marcas[i + 1] if i + 1 < len(marcas) else None
                if prox and prox[0] == pi + 1 and prox[2] - 10 > TOPO + 60:      # o texto continua no topo da página seguinte
                    im2 = imgs[pi + 1]; W2 = pgs[pi + 1]['W']
                    c2 = r.trim(im2.crop((int(30 * k), int(TOPO * k), int((W2 - 30) * k), int((prox[2] - 10) * k))), 8)
                    j = Image.new('RGB', (max(e.width, c2.width), e.height + c2.height), (255, 255, 255)); j.paste(e, (0, 0)); j.paste(c2, (0, e.height)); e = j
                if e.width > 1000: e = e.resize((1000, int(e.height * 1000 / e.width)), Image.LANCZOS)
                e.save(f'{OUT}/{ano}/apoio-{n}.webp', quality=80, method=6); extras.append((i, romanos, f'apoio-{n}'))
        txt = ' '.join(w[4] for w in sorted([w for w in pgs[pi]['w'] if y0 <= w[1] < fim], key=lambda w: (round(w[1] / 4), w[0])))
        refs = re.findall(r'Texto\s+([IVX]+)', txt); apoio = []
        for rom in dict.fromkeys(refs):
            ant = [e for e in extras if e[0] < i and rom in e[1]]
            if ant and ant[-1][2] not in apoio: apoio.append(ant[-1][2])
        recs.append(dict(ano=ano, n=n, g=g.get(n), txt=txt, sh=apoio))
    json.dump(recs, open(f'{OUT}/esa_{ano}.json', 'w'), ensure_ascii=False)
    print(ano, 'questões', len(marcas), 'com gabarito', sum(1 for x in recs if x['g']), 'anuladas/sem', [x['n'] for x in recs if not x['g']], flush=True)


if __name__ == '__main__':
    for a in sys.argv[1:]: ano_(int(a))
