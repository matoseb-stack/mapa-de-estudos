"""Recorta as questões do concurso do Banco do Brasil (Escriturário – Agente Comercial, banca Cesgranrio; 70 questões objetivas A–E,
duas colunas) e lê o gabarito oficial do mesmo caderno. Uso: python3 bb_gera.py   (PDFs em $BB; saída em $BB/out)
Provas: 2021 (PDF com caderno + gabaritos, cópia do Notícias de Mogi) e 2023 (caderno do Direção Concursos + gabaritos oficiais da Cesgranrio
publicados por ele). O caderno usado é sempre a "Prova A"; o gabarito é o de mesmo número impresso no caderno ("Gabarito N").
A questão começa num número sozinho na margem; o texto de apoio (que vem antes da primeira questão que o usa) é recortado à parte."""
import sys, os, re, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ita_ime'))
import ita_recorta as r
from PIL import Image
BB = os.environ.get('BB', '/tmp/bb'); OUT = f'{BB}/out'; DPI = 170
# ano → (caderno, páginas das questões, gabarito (pdf, número do gabarito impresso no caderno), páginas do gabarito dentro do PDF)
PROVAS = {2021: dict(pdf='d21.pdf', pags=range(3, 17), gab='d21.pdf', gnum=1), 2023: dict(pdf='d23.pdf', pags=range(3, 17), gab='g23.pdf', gnum=2)}
SECOES = [(1, 10, 'por'), (11, 15, 'ing'), (16, 20, 'mat'), (21, 25, 'atu'), (26, 30, 'mfin'), (31, 40, 'ban'), (41, 55, 'tic'), (56, 70, 'ven')]
CAB = re.compile(r'^(CONHECIMENTOS (B[ÁA]SICOS|ESPEC[ÍI]FICOS)|L[ÍI]NGUA (PORTUGUESA|INGLESA)|MATEM[ÁA]TICA( FINANCEIRA)?|ATUALIDADES DO MERCADO FINANCEIRO|CONHECIMENTOS BANC[ÁA]RIOS|CONHECIMENTOS DE INFORM[ÁA]TICA|VENDAS E NEGOCIA[ÇC][ÃA]O)$')
TOPO, BASE = 62, 776


def secao(n):
    return next(s for a, b, s in SECOES if a <= n <= b)


def fluxo(pgs, pags):
    """Linhas de todas as páginas na ordem de leitura (coluna esquerda, depois a direita), sem cabeçalho e rodapé."""
    F = []
    for pi in pags:
        pg = pgs[pi]; mid = pg['W'] / 2
        for l in pg['lines']:
            if not (TOPO < l['y0'] < BASE) or not l['t'].strip():
                continue
            F.append(dict(pi=pi, col=0 if l['x0'] < mid else 1, x0=l['x0'], y0=l['y0'], y1=l['y1'], t=l['t'].strip(), W=pg['W']))
    F.sort(key=lambda z: (z['pi'], z['col'], z['y0'], z['x0']))
    return F


def marcadores(F):
    """Posições (índices no fluxo) dos números de questão: número sozinho na margem, esperado em sequência, com a primeira linha do
    enunciado alinhada logo abaixo (números de parágrafo/linha do texto têm texto ao lado ou recuado)."""
    M = {}; esperado = 1
    for i, l in enumerate(F):
        if esperado > 70: break
        if re.fullmatch(r'\d{1,2}', l['t']) and int(l['t']) == esperado:
            lado = [m for m in F if m['pi'] == l['pi'] and m['col'] == l['col'] and m is not l and abs(m['y0'] - l['y0']) < 5 and m['x0'] > l['x0'] + 5]
            if lado: continue
            prox = next((m for m in F[i + 1:i + 4] if m['pi'] == l['pi'] and m['col'] == l['col'] and m['y0'] > l['y0'] + 3), None)
            if not prox or abs(prox['x0'] - l['x0']) > 4: continue
            M[esperado] = i; esperado += 1
    return M


def segmentos(F, ini, fim, extender_ate_fim=False):
    """Faixas (página, coluna, y0, y1, W) cobrindo as linhas F[ini:fim]; quando a questão continua na coluna seguinte a faixa vai até o fim da coluna."""
    seg = []; i = ini
    while i < fim:
        j = i
        while j + 1 < fim and F[j + 1]['pi'] == F[i]['pi'] and F[j + 1]['col'] == F[i]['col']: j += 1
        a, b = F[i], F[j]
        y0 = min(l['y0'] for l in F[i:j + 1]) - 4; y1 = max(l['y1'] for l in F[i:j + 1]) + 4
        if i > ini: y0 = TOPO - 4                # continuação no topo da coluna/página seguinte
        if j + 1 < fim: y1 = BASE + 4            # a questão segue na coluna/página seguinte
        seg.append((a['pi'], a['col'], y0, y1, a['W'])); i = j + 1
    return seg


def corta(seg, imgs):
    k = DPI / 72.0; partes = []
    for (pi, col, y0, y1, W) in seg:
        im = imgs[pi]; mid = W / 2
        xa, xb = (14, mid - 3) if col == 0 else (mid + 3, W - 14)
        c = im.crop((int(xa * k), max(0, int(y0 * k)), int(xb * k), min(im.height, int(y1 * k))))
        c = r.trim(c, 6)
        if c.width > 8 and c.height > 8: partes.append(c)
    if not partes: return None
    w = max(p.width for p in partes); h = sum(p.height for p in partes) + 8 * (len(partes) - 1)
    o = Image.new('RGB', (w, h), 'white'); y = 0
    for p in partes: o.paste(p, (0, y)); y += p.height + 8
    return o


def gabarito(pdf, num):
    """Tabela 'GABARITO N' (pares "NN - L") do PDF de gabaritos."""
    n = int(subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout.split('Pages:')[1].split()[0])
    for p in range(1, n + 1):
        t = subprocess.run(['pdftotext', '-f', str(p), '-l', str(p), '-layout', pdf, '-'], capture_output=True, text=True).stdout
        m = re.search(r'GABARITO\s+(\d)\b', t)
        if m and int(m.group(1)) == num and re.search(r'\b1\s*-\s*[A-E]\b', t) and re.search(r'\b70\s*-\s*[A-E]\b', t):
            return {int(a): b for a, b in re.findall(r'(?<!\d)(\d{1,2})\s*-\s*([A-E])\b', t)}
    return {}


def prova(ano):
    cfg = PROVAS[ano]; pdf = f'{BB}/{cfg["pdf"]}'
    pgs = r.paginas(pdf); F = fluxo(pgs, cfg['pags']); M = marcadores(F)
    falta = [n for n in range(1, 71) if n not in M]
    print(ano, 'marcadores achados', len(M), 'faltam', falta)
    g = gabarito(f'{BB}/{cfg["gab"]}', cfg['gnum'])
    print(ano, 'gabarito', len(g), 'respostas')
    pags = set(l['pi'] for l in F); imgs = r.renderiza(pdf, DPI, pags)
    d = f'{OUT}/{ano}'; os.makedirs(d, exist_ok=True)
    base_atual = None; bases = {}; recs = []
    ini = [l for l in F[:M.get(1, 0)]]
    while ini and CAB.match(ini[0]['t'].upper()): ini = ini[1:]
    if ini and len(' '.join(l['t'] for l in ini)) > 120:       # texto de apoio que abre a prova (antes da questão 1)
        bi = corta(segmentos(F, F.index(ini[0]), M[1]), imgs)
        if bi is not None: bi.save(f'{d}/texto-1.webp', quality=64, method=6); bases['texto-1'] = 1; base_atual = 'texto-1'
    for n in range(1, 71):
        if n not in M: continue
        i0 = M[n]; i1 = M.get(n + 1, len(F))
        trecho = F[i0:i1]
        # fim da questão: última alternativa (E) e suas linhas recuadas; o resto até o próximo número é texto de apoio da seguinte
        iE = max((k for k, l in enumerate(trecho) if re.match(r'^\(E\)', l['t'])), default=None)
        fim = len(trecho)
        if iE is not None:
            k = iE + 1; colx = trecho[iE]['x0'] - 0
            while k < len(trecho) and trecho[k]['pi'] == trecho[iE]['pi'] and trecho[k]['col'] == trecho[iE]['col'] and trecho[k]['x0'] > colx + 8: k += 1
            fim = k
        q_lin = trecho[:fim]; resto = trecho[fim:] if n < 70 else []
        # texto de apoio da próxima: tira o título da seção
        while resto and CAB.match(resto[0]['t'].upper()): resto = resto[1:]
        sec = secao(n)
        txt = ' '.join(l['t'] for l in q_lin)
        img = corta(segmentos(F, i0, i0 + fim), imgs)
        if img is None: continue
        if img.width > 900: img = img.resize((900, int(img.height * 900 / img.width)), Image.LANCZOS)
        img.save(f'{d}/{n}.webp', quality=64, method=6)
        refs = bool(re.search(r'texto|trecho|fragmento|par[áa]grafo|segmento|express[ãa]o|palavra|termo|per[íi]odo|frase|t[íi]tulo|autor|segundo o|according|the text|the passage|the author|the word|refers', txt, re.I))
        sh = base_atual if (base_atual and refs) else None
        recs.append(dict(ano=ano, n=n, m=sec, g=g.get(n), txt=txt, sh=sh))
        if n in (b for a, b, s in SECOES): base_atual = None      # acabou a seção: o texto dela não vale para a próxima
        # prepara o texto de apoio que vem depois desta questão (vale para as próximas)
        if resto and len(' '.join(l['t'] for l in resto)) > 120:
            a = M[n] + fim; b = a + len(resto)
            bi = corta(segmentos(F, a, b), imgs)
            if bi is not None:
                nome = f'texto-{n + 1}'; bi.save(f'{d}/{nome}.webp', quality=64, method=6); bases[nome] = n + 1; base_atual = nome
    # a questão que abre cada seção também usa o texto que veio logo antes dela
    json.dump(recs, open(f'{OUT}/bb_{ano}.json', 'w'), ensure_ascii=False)
    sem = [x['n'] for x in recs if not x['g']]
    print(ano, 'questões', len(recs), 'sem gabarito', sem, 'textos de apoio', sorted(bases))


if __name__ == '__main__':
    for a in (int(x) for x in sys.argv[1:]) or PROVAS: prova(a)
