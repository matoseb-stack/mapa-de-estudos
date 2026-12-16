"""ITA 1ª fase 2008–2018: um PDF por matéria (fisica_/ingles_/portugues_/matematica_/quimica_<ano>.pdf em vestibular.ita.br/provas/) + gabarito_<ano>.pdf.
Uma coluna; a questão começa em "Questão N." (ou "N." na 1ª de Física) e vai até a próxima; "As questões de X a Y referem-se…" é texto compartilhado;
o que vem antes da 1ª questão (notações, constantes) é o apoio da matéria. Uso: ITA=/pasta python3 ita_antigo.py <ano>…   (saída em $ITA/out/<ano>/ e out/ita_<ano>.json)
Depois: python3 ita_antigo_banco.py <ano>… acrescenta ao banco sem apagar o que já existe."""
import sys, os, re, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ita_recorta as r
ITA = os.environ.get('ITA', '/tmp/ita'); DPI = 170
ORDEM = [('mat', 'matematica', 0), ('fis', 'fisica', 20), ('qui', 'quimica', 40), ('ing', 'ingles', 60), ('por', 'portugues', 80)]   # deslocamento do nº exibido
COLUNAS = ['fis', 'ing', 'por', 'mat', 'qui']
N0 = {'por': 21}


def salva(im, path, maxw=1100):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if im.width > maxw: im = im.resize((maxw, int(im.height * maxw / im.width)), r.Image.LANCZOS)
    im.save(path, quality=80, method=6)


def gabarito(pdf):
    t = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    g = {c: {} for c in COLUNAS}
    for l in t.splitlines():
        par = re.findall(r'(\d{1,2})\s+([A-E]|\(\*+\)|\*+)(?:\s*\(\d\))?(?=\s|$)', l)
        if len(par) == 5:
            for c, (n, v) in zip(COLUNAS, par): g[c].setdefault(int(n), v)
    return g


def segmenta(pgs, n0):
    Q = {}; SH = {}; apoio = []; cur = None; esperado = n0; primeiro = True
    for pi, pg in enumerate(pgs):
        H = pg['H']
        ls = [l for l in pg['lines'] if not (re.fullmatch(r'\d{1,3}', l['t']) and l['y0'] > H * 0.88)]
        if not ls: continue
        top = min(min(l['y0'] for l in ls), H * 0.05); bot = max(max(l['y1'] for l in ls), H * 0.94)
        marks = []
        for l in ls:
            nl = r.norm(l['t']); m = re.match(r'^(?:QUESTAO\s+)?(\d{1,2})\s*[\.\)]', nl)
            if re.match(r'^AS QUESTOES DISSERTATIVAS', nl): marks.append(('x', None, l['y0'])); continue
            if not m and nl.startswith('QUESTAO') and l['x0'] < 90:      # o número caiu em outra linha (fórmula/figura ao lado)
                for l2 in ls:
                    if l2 is not l and abs(l2['y0'] - l['y0']) < 24:
                        m = re.match(r'^(\d{1,2})\s*[\.\)]', r.norm(l2['t']))
                        if m and int(m.group(1)) == esperado: break
                        m = None
            if m and l['x0'] < 90 and int(m.group(1)) == esperado: marks.append(('q', int(m.group(1)), l['y0'])); esperado += 1; continue
            ms = re.search(r'QUESTOES\s+(?:DE\s+)?(\d{1,2})\s*(?:A|AO|ATE|E)\s*(\d{1,2})', nl)
            if ms and l['x0'] < 120 and int(ms.group(2)) > int(ms.group(1)): marks.append(('s', (int(ms.group(1)), int(ms.group(2))), l['y0']))
        marks.sort(key=lambda z: z[2])
        first = marks[0][2] if marks else bot + 4
        above = [l for l in ls if l['y1'] <= first - 2]
        if above:
            if cur is None:
                if primeiro: apoio.append((pi, top - 3, first - 3))
            elif isinstance(cur, tuple): SH[cur[1]].append((pi, top - 3, first - 3))
            else: Q[cur]['segs'].append((pi, top - 3, first - 3)); Q[cur]['lines'] += [l['t'] for l in above]
        for k, mk in enumerate(marks):
            nxt = marks[k + 1][2] if k + 1 < len(marks) else bot + 4
            if mk[0] == 'x': cur = None; primeiro = False
            elif mk[0] == 's': SH[mk[1]] = [(pi, mk[2] - 3, nxt - 3)]; cur = ('s', mk[1])
            else: n = mk[1]; cur = n; Q[n] = dict(segs=[(pi, mk[2] - 3, nxt - 3)], lines=[l['t'] for l in ls if mk[2] - 3 <= l['y0'] < nxt - 3])
            primeiro = False
    for n, q in Q.items(): q['sh'] = [k for k in SH if k[0] <= n <= k[1]]
    return Q, SH, apoio


def ano_(ano):
    out = f'{ITA}/out/{ano}'; os.makedirs(out, exist_ok=True); g = gabarito(f'{ITA}/gabarito_{ano}.pdf'); recs = []
    for m, nome, off in ORDEM:
        pdf = f'{ITA}/{nome}_{ano}.pdf'
        if not os.path.exists(pdf): print('falta', pdf); continue
        pgs = r.paginas(pdf); n0 = N0.get(m, 1)
        if not any('QUESTAO' in r.norm(l['t']) for pg in pgs for l in pg['lines']):          # camada de texto embaralhada (química 2018): lê por OCR
            for pi, pg in enumerate(pgs): pg['lines'] = r.ocr_linhas(pdf, pi, pg['W'], pg['H'])
        Q, SH, ap = segmenta(pgs, n0)
        pags = set(p for q in Q.values() for (p, _, _) in q['segs']) | set(p for v in SH.values() for (p, _, _) in v) | set(p for (p, _, _) in ap)
        imgs = r.renderiza(pdf, DPI, pags)
        tem_ap = False
        if ap and m in ('mat', 'fis', 'qui'):
            im = r.monta(ap, imgs, pgs, DPI)
            if im is not None: salva(im, f'{out}/apoio-{m}.webp'); tem_ap = True
        for k, segs in SH.items():
            im = r.monta(segs, imgs, pgs, DPI)
            if im is not None: salva(im, f'{out}/texto-{m}-{k[0]}-{k[1]}.webp')
        for n, q in sorted(Q.items()):
            if n not in g[m]: continue            # 21–30 de Mat/Fís/Quí são dissertativas (2ª parte do caderno): fora
            im = r.monta(q['segs'], imgs, pgs, DPI)
            if im is None: print('SEM IMAGEM', ano, m, n); continue
            nn = off + (n - n0 + 1); salva(im, f'{out}/{nn}.webp')
            recs.append(dict(ano=ano, n=nn, m=m, g=g[m].get(n), sh=[f'{m}-{a}-{b}' for a, b in q['sh']], apoio=tem_ap, txt=' '.join(q['lines'])))
        print(ano, m, len(Q), 'questões; texto compartilhado', sorted(SH), 'gab', len(g[m]), 'apoio', tem_ap)
    json.dump(recs, open(f'{ITA}/out/ita_{ano}.json', 'w'), ensure_ascii=False)
    print(ano, 'total', len(recs), 'sem gabarito', [(x['m'], x['n']) for x in recs if not x['g']][:12], 'anuladas', [(x['m'], x['n']) for x in recs if x['g'] and x['g'].startswith(('(', '*'))][:12])


if __name__ == '__main__':
    for a in sys.argv[1:]: ano_(int(a))
