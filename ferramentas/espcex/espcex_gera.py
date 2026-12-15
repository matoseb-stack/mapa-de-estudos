"""Recorta as questões da EsPCEx a partir do PDF da prova (layout da Vunesp: duas colunas, marcador "QUESTÃO NN", chamada
"para responder às questões de X a Y") e lê o gabarito final do mesmo PDF ("após os recursos"; "N" = anulada, fica de fora).
Uso: ESP=/tmp/esp python3 espcex_gera.py 2026   (PDF em $ESP/espcex<ano>.pdf; saída em $ESP/out)
O PDF vem do Eu Militar (eumilitar.com/concursos/espcex/provas-anteriores/): capa + prova íntegra + gabarito.
Páginas de cada dia e quantidade de questões em DIAS (o 2º dia tem quatro versões de gabarito; o caderno é a Versão 1)."""
import sys, os, re, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'unesp')); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ita_ime'))
import ita_recorta as r
import unesp_gera as u
from PIL import Image
ESP = os.environ.get('ESP', '/tmp/esp'); OUT = f'{ESP}/out'
# ano -> {dia: (primeira página, última página, nº de questões)} (páginas a partir de 1)
DIAS = {2026: {1: (2, 21, 44), 2: (22, 41, 56)}}


def gabarito(pdf, dia):
    """Tabela final do dia (Versão 1) no fim do PDF; devolve {n: letra} sem as anuladas."""
    t = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    marca = f'{dia}º dia (' if dia == 1 else f'{dia}º dia (Matemática'
    blocos = [m.start() for m in re.finditer(r'Exame Intelectual \| %dº dia' % dia, t) if 'Gabarito' in t[m.start() - 80:m.start() + 20] or 'após' in t[m.start() - 90:m.start() + 20]]
    ini = [m.start() for m in re.finditer(r'(\d)º dia · Gabarito oficial após', t) if int(m.group(1)) == dia]
    if not ini: return {}
    trecho = t[ini[-1]:]
    v1 = re.search(r'Vers[ãa]o 1(.*?)(?:Vers[ãa]o 2|N = quest)', trecho, re.S)
    g = {}
    for a, b in re.findall(r'(?<!\d)(\d{1,2})\s*-\s*([A-EN])\b', v1.group(1) if v1 else ''):
        g[int(a)] = b
    return g


def ano_(ano):
    pdf = f'{ESP}/espcex{ano}.pdf'; pgs = r.paginas(pdf); recs = []
    os.makedirs(f'{OUT}/{ano}', exist_ok=True)
    for dia, (p0, p1, total) in DIAS[ano].items():
        sub = pgs[p0 - 1:p1]; Q, SH = u.segmenta(sub, total=total); g = gabarito(pdf, dia)
        off = p0 - 1
        def desloca(segs): return [(pi + off, *rest) for (pi, *rest) in segs]
        pags = set(s[0] + off for q in list(Q.values()) + list(SH.values()) for s in q['segs']); imgs = r.renderiza(pdf, u.DPI, pags)
        for n, q in sorted(Q.items()):
            im = u.corta(desloca(q['segs']), imgs)
            if im is None: continue
            if im.height > 3200: print('  ALERTA recorte muito alto', dia, n, im.height); im = im.crop((0, 0, im.width, 3200))
            if im.width > 1000: im = im.resize((1000, int(im.height * 1000 / im.width)), Image.LANCZOS)
            im.save(f'{OUT}/{ano}/{dia}-{n}.webp', quality=78, method=6)
            sh = [k for k in SH if k[0] <= n <= k[1]]
            recs.append(dict(ano=ano, dia=dia, n=n, g=g.get(n), txt=' '.join(q['lines']), sh=sh))
        for k, s in SH.items():
            im = u.corta(desloca(s['segs']), imgs)
            if im is None: continue
            if im.width > 1000: im = im.resize((1000, int(im.height * 1000 / im.width)), Image.LANCZOS)
            im.save(f'{OUT}/{ano}/{dia}-texto-{k[0]}-{k[1]}.webp', quality=78, method=6)
        falta = [n for n in range(1, total + 1) if n not in Q]; sg = [n for n in Q if g.get(n) is None]
        print(ano, 'dia', dia, 'questões', len(Q), 'faltam', falta, 'sem gabarito/anuladas', sg, 'gabarito', len(g), 'textos', sorted(SH), flush=True)
    json.dump(recs, open(f'{OUT}/espcex_{ano}.json', 'w'), ensure_ascii=False)


if __name__ == '__main__':
    for a in sys.argv[1:]: ano_(int(a))
