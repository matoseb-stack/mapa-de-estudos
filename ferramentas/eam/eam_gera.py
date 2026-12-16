"""Recorta as questões do CPAEAM (Escola de Aprendizes-Marinheiros) de um caderno escaneado (sem texto) e lê o gabarito final.
Cada página tem 2 colunas; o OCR (tesseract, em português) acha os marcadores "QUESTÃO N" e a alternativa "(E)" de cada questão.
Uso: EAM=/pasta python3 eam_gera.py 2024   (precisa de $EAM/prova-amarela.pdf e $EAM/gab2024.pdf)
Saída: $EAM/out/<ano>/<n>.webp e $EAM/out/eam_<ano>.json"""
import os, re, sys, json, subprocess
from PIL import Image
import pytesseract

EAM = os.environ.get('EAM', '/tmp/eam'); OUT = f'{EAM}/out'; DPI = 200


def ocr_col(img):
    d = pytesseract.image_to_data(img, lang='por', config='--psm 4', output_type=pytesseract.Output.DICT)
    linhas = {}
    for i, t in enumerate(d['text']):
        if not t.strip(): continue
        k = (d['block_num'][i], d['par_num'][i], d['line_num'][i])
        l = linhas.setdefault(k, {'t': [], 'top': d['top'][i], 'bot': d['top'][i] + d['height'][i]})
        l['t'].append(t); l['top'] = min(l['top'], d['top'][i]); l['bot'] = max(l['bot'], d['top'][i] + d['height'][i])
    return sorted(({'t': ' '.join(v['t']), 'top': v['top'], 'bot': v['bot']} for v in linhas.values()), key=lambda x: x['top'])


def paginas(pdf, p1, p2):
    os.makedirs(f'{EAM}/pg', exist_ok=True)
    base = f'{EAM}/pg/{os.path.basename(pdf)[:-4]}'
    if not os.path.exists(f'{base}-{p1:02d}.png'): subprocess.run(['pdftoppm', '-r', str(DPI), '-f', str(p1), '-l', str(p2), '-png', pdf, base], check=True)
    return base


def colunas(im):
    """Divide a página no filete vertical do meio: a coluna (entre 40% e 60% da largura) com a maior sequência contínua de pixels escuros."""
    import numpy as np
    a = np.array(im.convert('L')) < 140; W = a.shape[1]
    lo, hi = int(W * .40), int(W * .60)
    melhor, xr = -1, W // 2
    for x in range(lo, hi):
        c = a[:, x]; run = best = gap = 0
        for v in c:
            if v: run += 1; gap = 0
            else:
                gap += 1
                if gap > 4: best = max(best, run); run = 0
        best = max(best, run)
        if best > melhor: melhor, xr = best, x
    return [(0, xr - 3), (xr + 3, W)]


def gabarito(pdf):
    """Lê a tabela do gabarito final pelas posições das palavras (coluna Amarela = x < 240; duas colunas de 25).
    'NN-Alterada para X' vale X; 'Anulada' fica sem letra."""
    h = subprocess.run(['pdftotext', '-bbox', pdf, '-'], capture_output=True, text=True).stdout
    pg = h.split('<page')[1]
    ws = [(float(a), float(b), float(c), float(d), t) for a, b, c, d, t in re.findall(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)<', pg)]
    ws = [w for w in ws if w[0] < 240 and w[1] > 190]
    g = {}
    for w in ws:
        m = re.match(r'^(\d{2})(-?)(Alterada)?$', w[4])
        if not m: continue
        n = int(m.group(1)); x0 = w[0]
        col = (110, 172) if x0 < 150 else (172, 240)
        if m.group(3) or m.group(2) == '-' and not any(abs(v[1] - w[1]) < 6 and v[0] > w[2] and re.match(r'^[A-E]$', v[4]) for v in ws):
            alt = [v for v in ws if 5 < v[1] - w[1] < 20 and col[0] <= v[0] < col[1] + 20 and re.match(r'^[A-E]$', v[4])]
            if alt: g[n] = alt[0][4]
            continue
        if 1 <= n <= 50:
            cand = [v for v in ws if abs(v[1] - w[1]) < 6 and v[0] > w[2] and col[0] <= v[0] < col[1] + 30 and re.match(r'^[A-E]$', v[4])]
            if cand: g[n] = sorted(cand)[0][4]
    return g


def sem_filetes(im):
    """Apaga os filetes verticais/horizontais compridos (linha entre colunas, rodapé)."""
    import numpy as np
    a = np.array(im.convert('L')); esc = a < 140
    for x in np.where(esc.mean(axis=0) > 0.6)[0]: a[:, max(0, x - 1):x + 2] = 255
    for y in np.where(esc.mean(axis=1) > 0.6)[0]: a[max(0, y - 1):y + 2, :] = 255
    return Image.fromarray(a).convert('RGB')


def aparar(im, m=8):
    """Apara o branco ignorando manchinhas isoladas do scanner (linhas/colunas com poucos pontos escuros)."""
    import numpy as np
    a = np.array(im.convert('L')) < 190
    ys = np.where(a.sum(axis=1) > 6)[0]; xs = np.where(a.sum(axis=0) > 4)[0]
    if len(ys) == 0 or len(xs) == 0: return None
    return im.crop((max(0, xs.min() - m), max(0, ys.min() - m), min(im.width, xs.max() + m), min(im.height, ys.max() + m)))


def ano_(ano, prova='prova-amarela.pdf', pdfg=None, p1=2, p2=14, tag=None, g=None, total=50):
    """tag = nome da pasta de saída (padrão: o ano); g = gabarito já lido {n: letra}; total = nº de questões."""
    pdf = f'{EAM}/{prova}'
    base = paginas(pdf, p1, p2)
    tag = tag or ano
    os.makedirs(f'{OUT}/{tag}', exist_ok=True)
    por = {}; apoios = []                # apoios: [(faixa (a,b), [imagens])]
    atual = None; atual_ok = True; buf = None
    for p in range(p1, p2 + 1):
        im = Image.open(f'{base}-{p:02d}.png').convert('RGB'); W, H = im.size
        for (x0, x1) in colunas(im):
            col = sem_filetes(im.crop((x0, 0, x1, H)))
            from PIL import ImageDraw
            dr = ImageDraw.Draw(col)                                   # sobra do filete entre as colunas, na borda da coluna
            if x0 == 0: dr.rectangle((col.width - 9, 0, col.width, col.height), fill=(255, 255, 255))
            else: dr.rectangle((0, 0, 9, col.height), fill=(255, 255, 255))
            ls = ocr_col(col.convert('L'))
            rod = [l['top'] for l in ls if re.search(r'^(Prova:|Portugu[eê]s,|Matem[aá]tica e|CPA\w+/\d{4}|P[aá]gina)', l['t'], re.I) and l['top'] > H * 0.88]
            limite = min(rod) - 4 if rod else int(H * 0.95)
            ls = [l for l in ls if l['top'] < limite and l['top'] > H * 0.03]
            mk = []
            for l in ls:
                m = re.match(r'^[\s|!\[]*QUEST[ÃA]O\W{0,2}\s*(\d{1,2})\b', l['t'], re.I)
                if m: mk.append((l['top'], 'Q', int(m.group(1)))); continue
                m = re.match(r'^[\s|!\[]*Texto\s+(\d+)\s*\(?\s*quest', l['t'], re.I) or re.match(r'^[\s|!\[]*(TEXTO|Read text|Read the text)', l['t'])
                if m: mk.append((l['top'], 'T', len(apoios) + sum(1 for x in mk if x[1] == 'T') + 1))
            fins = [l['bot'] for l in ls if re.match(r'^[\s|!]*\(?E[\)\]]', l['t'])]
            tem_texto = sum(len(l['t']) for l in ls if l['top'] < (mk[0][0] if mk else limite)) 
            c1 = mk[0][0] if mk else limite
            # cabeça da coluna (antes da primeira marca)
            if c1 > 60 and tem_texto > 120:
                fh = [f for f in fins if f < c1]
                if atual is not None and not atual_ok:
                    fim = max(fh) + 14 if fh else c1 - 4
                    por.setdefault(atual, []).append(col.crop((0, 0, col.width, fim))); atual_ok = bool(fh)
                    if buf is not None and fim < c1 - 80: buf[1].append(col.crop((0, fim, col.width, c1 - 4)))
                elif buf is not None:
                    buf[1].append(col.crop((0, int(H * 0.04), col.width, c1 - 4)))
            for j, (a, tp, n) in enumerate(mk):
                prox = mk[j + 1][0] - 4 if j + 1 < len(mk) else limite
                trecho = col.crop((0, max(0, a - 6), col.width, prox))
                if tp == 'T':
                    buf = [None, [trecho]]; apoios.append(buf); buf[0] = n; continue
                fq = [f for f in fins if a < f <= prox + 4]
                por.setdefault(n, []).append(trecho); atual = n; atual_ok = bool(fq)
    # texto de apoio: lê o cabeçalho "Texto N (questões de A a B)" e liga às questões da faixa
    faixa = {}
    for k, (n, imgs) in enumerate(apoios):
        w = max(i.width for i in imgs); h = sum(i.height for i in imgs); j = Image.new('RGB', (w, h), (255, 255, 255)); y = 0
        for i in imgs: j.paste(i, (0, y)); y += i.height
        j = aparar(j)
        if j is None: continue
        if j.width > 1000: j = j.resize((1000, int(j.height * 1000 / j.width)), Image.LANCZOS)
        if j.height > 16000: j = j.crop((0, 0, j.width, 16000))
        nome = f'apoio-{n}'; j.save(f'{OUT}/{tag}/{nome}.webp', quality=80, method=6)
        cab = pytesseract.image_to_string(j.crop((0, 0, j.width, min(j.height, 170))), lang='eng+por', config='--psm 6')
        m = re.search(r'quest[õo]es\s+(?:de\s+)?(\d+)\s+a\s+(\d+)', cab, re.I)
        if m:
            for q in range(int(m.group(1)), int(m.group(2)) + 1): faixa.setdefault(q, []).append(nome)
        else:
            m = re.search(r'questions?\s+((?:\d+\s*(?:,|and|to|a)?\s*)+)', cab.replace('\n', ' '), re.I)
            if m:
                nums = [int(x) for x in re.findall(r'\d+', m.group(1))]
                if re.search(r'\bto\b', m.group(1)) and len(nums) == 2: nums = list(range(nums[0], nums[1] + 1))
                for q in nums: faixa.setdefault(q, []).append(nome)
    g = g if g is not None else (gabarito(f'{EAM}/{pdfg}') if pdfg else {})
    recs = []
    for n in sorted(por):
        partes = por[n]; w = max(i.width for i in partes); h = sum(i.height for i in partes)
        j = Image.new('RGB', (w, h), (255, 255, 255)); y = 0
        for i in partes: j.paste(i, (0, y)); y += i.height
        j = aparar(j)
        if j is None: continue
        if j.width > 1000: j = j.resize((1000, int(j.height * 1000 / j.width)), Image.LANCZOS)
        j.save(f'{OUT}/{tag}/{n}.webp', quality=80, method=6)
        txt = pytesseract.image_to_string(j, lang='por', config='--psm 6')
        sh = list(faixa.get(n, []))
        for mm in re.finditer(r'textos?\s+0?(\d)\s+e\s+0?(\d)', txt, re.I):
            for k in mm.groups():
                if f'apoio-{k}' not in sh and os.path.exists(f'{OUT}/{tag}/apoio-{k}.webp'): sh.append(f'apoio-{k}')
        recs.append(dict(ano=ano, n=n, g=g.get(n), txt=re.sub(r'\s+', ' ', txt).strip(), sh=sorted(sh)))
    json.dump(recs, open(f'{OUT}/eam_{tag}.json', 'w'), ensure_ascii=False)
    print(ano, 'questões', len(recs), 'sem gabarito', [r['n'] for r in recs if not r['g']], 'faltando', [n for n in range(1, total + 1) if n not in por], 'apoios', [a[0] for a in apoios], flush=True)


if __name__ == '__main__':
    ano_(int(sys.argv[1]), pdfg=sys.argv[2] if len(sys.argv) > 2 else None)
