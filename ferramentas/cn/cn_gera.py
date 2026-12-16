"""Colégio Naval (CPACN) por OCR: os cadernos do Serviço de Seleção do Pessoal da Marinha são escaneados (sem texto), mesmo layout da EAM.
Reaproveita ferramentas/eam/eam_gera.py (recorte por coluna, "QUESTÃO N", "(E)", "Texto N (questões …)").
Gabarito: PDF "gabaritos preliminares/finais" da Marinha com tabelas AMARELA | AZUL, uma por seção:
  seção 1 = "Matemática e Inglês" (1º dia, 40 questões), seção 2 = "Português, Estudos sociais e Ciências" (2º dia, 50 questões).
Uso: EAM=/pasta python3 cn_gera.py <ano> <cor: amarela|azul> <prova_dia1.pdf> <prova_dia2.pdf> <gabarito.pdf>   (saída em $EAM/out/cn<ano>-d1|d2)"""
import os, re, sys, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'eam'))
import eam_gera as e
import pytesseract
from PIL import Image


def gabarito(pdf, cor):
    """{secao: {n: letra}} lendo as tabelas por posição (4 pares número-letra por linha: 2 da AMARELA, 2 da AZUL)."""
    txt = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    sec = 0; out = {1: {}, 2: {}}; cores = ['amarela', 'azul']
    for l in txt.splitlines():
        achou = re.findall(r'AMARELA|AZUL|ROSA|VERDE|BRANCA', l, re.I)
        if len(achou) >= 2 and not re.search(r'\d{2}\s*-', l): cores = [x.lower() for x in achou]; continue
        if re.search(r'Matem[aá]tica e Ingl|1º\s*DIA', l, re.I): sec = 1; continue
        if re.search(r'Portugu[eê]s,|F[ií]sica e Portugu|2º\s*DIA', l, re.I): sec = 2; continue
        pares = [(n, g.capitalize() if g.lower() == 'anulada' else g) for n, g in re.findall(r'(\d{2})\s*-\s*(Anulada|ANULADA|[A-E]\b)', l)]
        if sec and len(pares) == 4:
            k = cores.index(cor.lower()) if cor.lower() in cores else 0
            ps = pares[2 * k:2 * k + 2]
            for n, g in ps:
                if g != 'Anulada': out[sec][int(n)] = g             # anulada fica de fora
    return out


def cor_do_caderno(pdf, pagina=3):
    subprocess.run(['pdftoppm', '-r', '110', '-f', str(pagina), '-l', str(pagina), '-png', '-singlefile', pdf, f'{e.EAM}/_cor'], check=True)
    im = Image.open(f'{e.EAM}/_cor.png'); W, H = im.size
    t = pytesseract.image_to_string(im.crop((0, int(H * .9), W // 2, H)), lang='por')
    m = re.search(r'Prova:\s*(\w+)', t)
    return m.group(1) if m else '?'


def ultima_pagina(pdf, pagina=3):
    """Lê "Página: 3/18" no rodapé: a prova termina na página 18 (depois vêm a folha de redação e o rascunho)."""
    subprocess.run(['pdftoppm', '-r', '110', '-f', str(pagina), '-l', str(pagina), '-png', '-singlefile', pdf, f'{e.EAM}/_ult'], check=True)
    im = Image.open(f'{e.EAM}/_ult.png'); W, H = im.size
    t = pytesseract.image_to_string(im.crop((W // 2, int(H * .9), W, H)), lang='por')
    m = re.search(r'(\d+)\s*/\s*(\d+)', t)
    return int(m.group(2)) if m else 999


if __name__ == '__main__':
    ano, cor, p1, p2, gab = int(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
    g = gabarito(f'{e.EAM}/{gab}', cor)
    for dia, prova, total in ((1, p1, 40), (2, p2, 50)):
        pdf = f'{e.EAM}/{prova}'
        n = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))
        n = min(n, ultima_pagina(pdf))
        print('caderno', prova, 'cor lida no rodapé:', cor_do_caderno(pdf), 'páginas', n, flush=True)
        e.ano_(ano, prova=prova, p1=2, p2=n, tag=f'cn{ano}-d{dia}', g=g[dia], total=total)
