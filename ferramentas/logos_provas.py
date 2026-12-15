"""Monta as capas das provas com o logo ou brasão da instituição (placa branca sobre o azul da marca) e atualiza provas/img/creditos.json.
Uso: python3 ferramentas/logos_provas.py <pasta com os logos baixados: <chave>.png>
Os logos vêm da Wikipédia/Wikimedia Commons (brasões oficiais e logotipos simples). São marcas de seus titulares e aparecem só para
identificar a prova, com a fonte na página da prova. Prova sem logo achado continua com a foto que já tinha."""
import sys, os, json
from PIL import Image, ImageDraw
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA = sys.argv[1] if len(sys.argv) > 1 else '/tmp/logos/img'
# id da prova -> (chave do arquivo, nome da instituição, página de origem)
W = 'https://pt.wikipedia.org/wiki/'
M = {
 'enem': ('enem', 'Logotipo do Enem (Inep/MEC)', W + 'Exame_Nacional_do_Ensino_Médio'),
 'encceja': ('enem', 'Logotipo do Enem (Inep/MEC)', W + 'Exame_Nacional_do_Ensino_Médio'),
 'fuvest': ('usp', 'Brasão da USP (a Fuvest é a fundação do vestibular da USP)', W + 'Universidade_de_São_Paulo'),
 'unicamp': ('unicamp', 'Logotipo da Unicamp', W + 'Universidade_Estadual_de_Campinas'),
 'unesp': ('unesp', 'Logotipo da Unesp', W + 'Universidade_Estadual_Paulista'),
 'uerj': ('uerj', 'Logotipo da UERJ', W + 'Universidade_do_Estado_do_Rio_de_Janeiro'),
 'pism1': ('ufjf', 'Brasão da UFJF', W + 'Universidade_Federal_de_Juiz_de_Fora'), 'pism2': ('ufjf', 'Brasão da UFJF', W + 'Universidade_Federal_de_Juiz_de_Fora'), 'pism3': ('ufjf', 'Brasão da UFJF', W + 'Universidade_Federal_de_Juiz_de_Fora'),
 'ufba': ('ufba', 'Brasão da UFBA', W + 'Universidade_Federal_da_Bahia'),
 'ssa1': ('upe', 'Brasão da UPE', W + 'Universidade_de_Pernambuco'), 'ssa2': ('upe', 'Brasão da UPE', W + 'Universidade_de_Pernambuco'), 'ssa3': ('upe', 'Brasão da UPE', W + 'Universidade_de_Pernambuco'),
 'espcex': ('aman', 'Brasão da Academia Militar das Agulhas Negras (AMAN)', W + 'Academia_Militar_das_Agulhas_Negras'),
 'eear': ('eear', 'Brasão da Escola de Especialistas de Aeronáutica (EEAR)', W + 'Escola_de_Especialistas_de_Aeronáutica'),
 'afa': ('fab', 'Brasão da Força Aérea Brasileira', W + 'Força_Aérea_Brasileira'), 'epcar': ('fab', 'Brasão da Força Aérea Brasileira', W + 'Força_Aérea_Brasileira'),
 'en': ('marinha', 'Logotipo da Marinha do Brasil', W + 'Marinha_do_Brasil'), 'cn': ('marinha', 'Logotipo da Marinha do Brasil', W + 'Marinha_do_Brasil'), 'efomm': ('marinha', 'Logotipo da Marinha do Brasil', W + 'Marinha_do_Brasil'),
 'pf': ('pf', 'Logotipo da Polícia Federal', W + 'Polícia_Federal_do_Brasil'), 'prf': ('prf', 'Logotipo da Polícia Rodoviária Federal', W + 'Polícia_Rodoviária_Federal'),
 'inss': ('inss', 'Logotipo do INSS', W + 'Instituto_Nacional_do_Seguro_Social'), 'pmsp': ('pmsp', 'Brasão da Polícia Militar do Estado de São Paulo', W + 'Polícia_Militar_do_Estado_de_São_Paulo'),
 'receita': ('receita', 'Logotipo da Receita Federal', W + 'Receita_Federal_do_Brasil'), 'fiscal': ('receita', 'Logotipo da Receita Federal', W + 'Receita_Federal_do_Brasil'),
 'procuradoria': ('agu', 'Logotipo da Advocacia-Geral da União', W + 'Advocacia-Geral_da_União'), 'magis': ('mp', 'Logotipo do Ministério Público Federal', W + 'Ministério_Público_Federal'),
 'defensoria': ('defensoria', 'Brasão da República', W + 'Defensoria_Pública_da_União'), 'trib': ('tse', 'Logotipo do Tribunal Superior Eleitoral', W + 'Tribunal_Superior_Eleitoral'),
 'analista': ('tse', 'Logotipo do Tribunal Superior Eleitoral', W + 'Tribunal_Superior_Eleitoral'),
 'pc': ('pc', 'Brasão da Polícia Civil', W + 'Polícia_Civil_do_Estado_de_São_Paulo'), 'delegado': ('pc', 'Brasão da Polícia Civil', W + 'Polícia_Civil_do_Estado_de_São_Paulo'),
 'bb': ('bb', 'Logotipo do Banco do Brasil', W + 'Banco_do_Brasil'), 'caixa': ('caixa', 'Logotipo da Caixa Econômica Federal', W + 'Caixa_Econômica_Federal'),
}
AZ1, AZ2 = (14, 36, 104), (33, 80, 214)


def capa(logo, dst):
    Wd, Hd = 1200, 600
    fundo = Image.new('RGB', (Wd, Hd)); px = fundo.load()
    for y in range(Hd):
        t = y / Hd
        c = tuple(int(AZ1[i] + (AZ2[i] - AZ1[i]) * t) for i in range(3))
        for x in range(Wd): px[x, y] = c
    placa = Image.new('RGBA', (420, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(placa)
    d.rounded_rectangle((0, 0, 419, 299), radius=34, fill=(255, 255, 255, 255))
    lg = logo.convert('RGBA'); lg.thumbnail((340, 220), Image.LANCZOS)
    placa.alpha_composite(lg, ((420 - lg.width) // 2, (300 - lg.height) // 2))
    fundo = fundo.convert('RGBA'); fundo.alpha_composite(placa, ((Wd - 420) // 2, 70))
    fundo.convert('RGB').save(dst, quality=84, method=6)


def main():
    cred = json.load(open(f'{R}/provas/img/creditos.json')); feitas = []; sem = []
    for pid, (chave, nome, pagina) in M.items():
        src = f'{PASTA}/{chave}.png'
        if not os.path.exists(src) or os.path.getsize(src) < 500: sem.append(pid); continue
        try: logo = Image.open(src)
        except Exception: sem.append(pid); continue
        dst = f'{R}/provas/img/{pid}.webp'; capa(logo, dst)
        cred[pid] = {'arq': f'provas/img/{pid}.webp', 'credito': f'{nome}, via Wikipédia. Marca de seu titular, usada apenas para identificar a prova.', 'pagina': pagina}
        feitas.append(pid)
    json.dump(cred, open(f'{R}/provas/img/creditos.json', 'w'), ensure_ascii=False, indent=1)
    print(len(feitas), 'capas com logo:', ' '.join(feitas)); print('sem logo (mantêm a foto):', ' '.join(sem))


if __name__ == '__main__':
    main()
