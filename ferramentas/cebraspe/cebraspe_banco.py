"""Monta questoes/<prova>-concursos.json (+ indice-<prova>.json) com os itens certo/errado recortados por cebraspe_gera.py.
Matéria e assunto vêm da POSIÇÃO do item na prova (ranges em EXAMES); itens anulados (gabarito X) ficam de fora.
Uso: CEB=/pasta python3 cebraspe_banco.py <prova>   (prova = chave de PROVAS)"""
import json, os, re, shutil, collections, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(AQUI, '..', '..'))
CEB = os.environ.get('CEB', '/tmp/ceb')
MAT = {'ltr': 'Legislação de trânsito', 'dad': 'Direito administrativo', 'dco': 'Direito constitucional', 'dpe': 'Direito penal', 'dpp': 'Direito processual penal', 'ddh': 'Direitos humanos',
       'por': 'Língua Portuguesa', 'mat': 'Matemática', 'tic': 'Informática', 'fis': 'Física', 'eti': 'Ética e compliance', 'geo': 'Geografia', 'est': 'Probabilidade e estatística', 'cont': 'Contabilidade'}
# (de, até, matéria, assunto)
PRF21 = [(9, 14, 'por', 'Interpretação de texto'), (15, 21, 'por', 'Gramática e reescrita'), (22, 26, 'por', 'Redação oficial (Manual da Presidência)'),
         (27, 30, 'mat', 'Proporcionalidade e porcentagem'), (31, 32, 'mat', 'Sequências e progressões'), (33, 39, 'tic', 'Internet, nuvem e segurança da informação'),
         (40, 44, 'fis', 'Mecânica: colisões, energia e movimento'), (45, 50, 'eti', 'Ética no serviço público'), (51, 55, 'geo', 'Transportes e rede urbana do Brasil'),
         (56, 85, 'ltr', 'Código de Trânsito e resoluções do CONTRAN'), (86, 92, 'dad', 'Atos administrativos e legislação da PRF'),
         (93, 99, 'dco', 'Direitos fundamentais e estado de defesa'), (100, 104, 'dpe', 'Crimes de trânsito e contra a fé pública'),
         (105, 109, 'dpp', 'Prisão em flagrante e processo penal'), (110, 115, 'dpe', 'Leis penais especiais (drogas, armas e tortura)'), (116, 120, 'ddh', 'Direitos humanos')]
PRF08 = [(1, 10, 'por', 'Interpretação, coesão e gramática'), (11, 12, 'mat', 'Raciocínio lógico'), (13, 19, 'mat', 'Estatística, porcentagem e tabelas'), (20, 20, 'mat', 'Geometria espacial'),
         (21, 30, 'geo', 'Brasil: Norte, Centro-Oeste e atualidades'), (31, 40, 'tic', 'Editor de texto, navegador, vírus e correio eletrônico'), (41, 70, 'ltr', 'Código de Trânsito e resoluções do CONTRAN'),
         (71, 72, 'dco', 'Segurança pública e administração pública na Constituição'), (73, 74, 'dpe', 'Crimes contra a administração, o patrimônio e legislação penal especial'),
         (75, 77, 'dpp', 'Inquérito policial e prisão em flagrante'), (78, 79, 'dad', 'Carreira de PRF e bens públicos'), (80, 80, 'dci', 'Responsabilidade civil')]
PRF13 = [(1, 15, 'por', 'Interpretação e gramática de texto'), (16, 17, 'mat', 'Razão, proporção e regra de três'), (18, 20, 'mat', 'Estatística e leitura de gráficos'), (21, 22, 'mat', 'Função afim e modelos lineares'),
         (23, 25, 'mat', 'Função quadrática'), (26, 34, 'dco', 'Princípios e direitos fundamentais'), (35, 40, 'dco', 'Organização do Estado e dos Poderes'), (41, 45, 'eti', 'Ética no serviço público'),
         (46, 48, 'tic', 'Editor de texto e planilha'), (49, 50, 'tic', 'Segurança da informação'), (51, 62, 'dad', 'Responsabilidade do Estado, servidores e improbidade'), (63, 74, 'dpe', 'Código Penal: parte geral e parte especial'),
         (75, 84, 'dpp', 'Inquérito, ação penal, prisão e provas'), (85, 96, 'dpe', 'Legislação penal especial'), (97, 108, 'ddh', 'Cidadania, conflitos e direitos humanos'),
         (109, 114, 'dad', 'Legislação da PRF'), (115, 120, 'fis', 'Mecânica e ondas (efeito Doppler)')]
PRF18 = [(1, 20, 'por', 'Interpretação e gramática de texto'), (21, 23, 'mat', 'Sequências e progressões'), (24, 26, 'mat', 'Geometria espacial: vistas de sólidos'), (27, 28, 'mat', 'Funções e modelos'),
         (29, 34, 'tic', 'Internet, redes, segurança e nuvem'), (35, 40, 'fis', 'Mecânica: lançamento e movimento circular'), (41, 44, 'eti', 'Ética no serviço público'),
         (45, 48, 'geo', 'Rede rodoviária e globalização'), (49, 50, 'his', 'História da PRF'), (51, 64, 'ltr', 'Crimes e infrações de trânsito'), (65, 90, 'ltr', 'Código de Trânsito e resoluções do CONTRAN'),
         (91, 95, 'dad', 'Servidores, atos e poderes administrativos'), (96, 100, 'dco', 'Direitos fundamentais e defesa do Estado'), (101, 108, 'dpe', 'Teoria do crime e crimes em espécie'),
         (109, 110, 'dpp', 'Prova e cadeia de custódia'), (111, 115, 'dpe', 'Legislação penal especial'), (116, 120, 'ddh', 'Direitos humanos')]
PF21 = [(1, 5, 'por', 'Interpretação de texto'), (6, 8, 'por', 'Gramática (texto 2A1-I)'), (9, 18, 'por', 'Interpretação e gramática (texto 2A1-II)'), (19, 24, 'por', 'Redação oficial (Manual da Presidência)'),
        (25, 27, 'dad', 'Regime disciplinar do servidor'), (28, 30, 'dco', 'Competência da Polícia Federal e direitos fundamentais'), (31, 33, 'dpp', 'Cadeia de custódia e flagrante'),
        (34, 36, 'dpe', 'Legislação penal especial (drogas, migração e meio ambiente)'), (37, 48, 'est', 'Variáveis aleatórias, estimação e regressão'), (49, 51, 'mat', 'Análise combinatória'),
        (52, 57, 'mat', 'Lógica proposicional'), (58, 60, 'mat', 'Teoria dos conjuntos'), (61, 65, 'tic', 'Internet, navegador e planilhas'), (66, 70, 'tic', 'Redes e segurança da informação'),
        (71, 76, 'tic', 'Computação em nuvem e engenharia de software'), (77, 78, 'tic', 'Dados, informação e conhecimento'), (79, 82, 'tic', 'Redes de computadores'), (83, 83, 'tic', 'Metadados de arquivos'),
        (84, 85, 'tic', 'Programação em Python e R'), (86, 88, 'tic', 'Mineração de dados, aprendizado de máquina e big data'), (89, 96, 'tic', 'Banco de dados, modelagem e API'),
        (97, 101, 'cont', 'Patrimônio e situação líquida'), (102, 103, 'cont', 'Fatos contábeis'), (104, 109, 'cont', 'Escrituração contábil'), (110, 112, 'cont', 'NBC TSP Estrutura Conceitual'),
        (113, 114, 'cont', 'Recebíveis e perdas estimadas'), (115, 117, 'cont', 'Demonstração do resultado do exercício'), (118, 120, 'cont', 'Pronunciamentos do CPC')]
PF_COMUM = [r for r in PF21 if r[1] <= 96]
PF21_DEL = [(1, 15, 'dad', 'Improbidade, responsabilidade do Estado, controle e servidores'), (16, 30, 'dco', 'Direito constitucional e segurança pública'), (31, 33, 'dem', 'Sociedades e direito empresarial'),
            (34, 39, 'dpc', 'Processo civil e responsabilidade civil'), (40, 43, 'din', 'Lei de Migração e cooperação internacional'), (44, 46, 'ddh', 'Tráfico de pessoas'),
            (47, 85, 'dpe', 'Direito penal: teoria do crime, pena, crimes em espécie e legislação especial'), (86, 102, 'dpp', 'Processo penal: competência e prova'), (103, 105, 'dpe', 'Criminologia'),
            (106, 107, 'dpr', 'Seguridade social'), (108, 113, 'dad', 'Direito administrativo e situações hipotéticas'), (114, 120, 'dtb', 'Direito financeiro e tributário')]
PF21_ESC = PF_COMUM + [(97, 114, 'cont', 'Contabilidade geral e pública'), (115, 120, 'arq', 'Arquivologia')]
PF21_PAP = PF_COMUM + [(97, 104, 'bio', 'Biologia celular, metabolismo e genética'), (105, 112, 'fis', 'Ondas, eletrostática e óptica'), (113, 120, 'qui', 'Química geral e reações')]
PROVAS = {'prf': dict(nome='PRF', fonte='PRF — Concurso para Policial Rodoviário Federal (Cespe/Cebraspe), editais de 2008, 2013, 2018 e 2021: prova objetiva (itens certo/errado) e gabarito definitivo; itens anulados ficam de fora; a matéria e o assunto vêm da posição do item na prova (aproximado)',
                      exames=[dict(rot='prf2008-prova', ano=2008, mo='Aplicação 14/9/2008', ordem=1, ranges=PRF08, mc=True), dict(rot='prf13', ano=2013, mo='Edital 2013', ordem=1, ranges=PRF13), dict(rot='prf18', ano=2018, mo='Edital 2018 (prova de 3/2/2019)', ordem=1, ranges=PRF18),
                              dict(rot='578_PRF_001_01', ano=2021, mo='Edital 2021', ordem=1, ranges=PRF21),
                              dict(rot='prf21_ing', ano=2021, mo='Edital 2021 · inglês', ordem=2, ranges=[(1, 8, 'ing', 'Interpretação de texto em inglês')]),
                              dict(rot='prf21_esp', ano=2021, mo='Edital 2021 · espanhol', ordem=3, ranges=[(1, 8, 'esp', 'Interpretação de texto em espanhol')])]),
          'pf': dict(nome='PF', fonte='Polícia Federal — Polícia Federal (Cebraspe), edital de 2021 (provas de 23/05/2021 de Agente, Delegado, Escrivão e Papiloscopista): prova objetiva (itens certo/errado) e gabarito definitivo; itens anulados ficam de fora; a matéria e o assunto vêm da posição do item na prova (aproximado)',
                     exames=[dict(rot='pf21_agente', ano=2021, mo='Agente 2021', ordem=1, ranges=PF21), dict(rot='pf21_delegado', ano=2021, mo='Delegado 2021', ordem=2, ranges=PF21_DEL),
                              dict(rot='pf21_escrivao', ano=2021, mo='Escrivão 2021', ordem=3, ranges=PF21_ESC), dict(rot='pf21_papilo', ano=2021, mo='Papiloscopista 2021', ordem=4, ranges=PF21_PAP)])}


def main(prova):
    P = PROVAS[prova]; novos = []; anos = {e['ano'] for e in P['exames']}
    for e in P['exames']:
        d = json.load(open(f"{CEB}/out/ceb_{e['rot']}.json")); apo = d['apoio']; a = e['ano']; base = f'questoes/{prova}/{a}'
        os.makedirs(f'{REPO}/{base}', exist_ok=True)
        for it in d['itens']:
            g = it['g']
            if g not in (('A', 'B', 'C', 'D', 'E') if e.get('mc') else ('C', 'E')): continue
            n = it['n']; m = t = None
            for (x0, x1, mm, tt) in e['ranges']:
                if x0 <= n <= x1: m, t = mm, tt
            if not m: continue
            shutil.copy(f"{CEB}/out/{e['rot']}/{n}.webp", f'{REPO}/{base}/{n}.webp')
            ap = [k for k in it['ap'] if os.path.exists(f"{CEB}/out/{e['rot']}/apoio-{k}.webp")]
            for k in ap: shutil.copy(f"{CEB}/out/{e['rot']}/apoio-{k}.webp", f'{REPO}/{base}/a{k}.webp')
            c = ''.join(f'![Texto de apoio]({base}/a{k}.webp)\n\n' for k in ap) + f'![Item {n}]({base}/{n}.webp)'
            rec = dict(id=f'{prova}{a}-{e["ordem"]}-{n}', p=prova, ano=a, n=n, dia=0, mo=e['mo'], m=m, t=t, c=c, i='', d=0, x=0, b=re.sub(r'^QUEST[ÃA]O\s*\d+\s*', '', it['txt']), o=f'{base}/{n}.webp', **(dict(a=[['', ''] for _ in range(5)], r='ABCDE'.index(g)) if e.get('mc') else dict(ce=1, a=[['Certo', ''], ['Errado', '']], r=0 if g == 'C' else 1)))
            if ap: rec['oa'] = f'{base}/a{ap[0]}.webp'; rec['bt'] = ' '.join(apo[str(k)] for k in ap)[:6000]
            novos.append(rec)
    f = f'{REPO}/questoes/{prova}-concursos.json'
    velhas = [x for x in (json.load(open(f)) if os.path.exists(f) else []) if int(x['ano']) not in anos]
    l = velhas + novos; l.sort(key=lambda x: (int(x['ano']), int(x['n'])))
    json.dump(l, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
    cnt = collections.Counter((x['m'], x['t']) for x in l)
    ind = {'fonte': P['fonte'], 'areas': {'concursos': {'n': len(l), 'topicos': [[m, t, n] for (m, t), n in sorted(cnt.items())]}}}
    json.dump(ind, open(f'{REPO}/questoes/indice-{prova}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(l), collections.Counter(x['m'] for x in l))


if __name__ == '__main__': main(sys.argv[1])
