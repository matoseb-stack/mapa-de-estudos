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
INSS16 = [(1, 14, 'por', 'Interpretação e gramática de texto'), (15, 15, 'por', 'Redação oficial (Manual da Presidência)'), (16, 21, 'eti', 'Ética no serviço público'),
          (22, 27, 'dad', 'Regime jurídico dos servidores (Lei n.º 8.112/1990)'), (28, 31, 'dad', 'Administração pública'), (32, 34, 'dco', 'Direitos fundamentais'),
          (35, 39, 'dad', 'Atos administrativos e concessão de serviço'), (40, 44, 'tic', 'Informática'), (45, 45, 'dpr', 'Seguridade social (Lei n.º 8.212/1991)'),
          (46, 50, 'mat', 'Raciocínio lógico e operações com conjuntos'), (51, 95, 'dpr', 'Seguridade social, RGPS, segurados e custeio'), (96, 115, 'ass', 'Assistência social (LOAS e SUAS)'),
          (116, 120, 'dpr', 'Regulamento da Previdência Social')]
PROVAS = {'prf': dict(nome='PRF', fonte='PRF — Concurso para Policial Rodoviário Federal (Cespe/Cebraspe), editais de 2008, 2013, 2018 e 2021: prova objetiva (itens certo/errado) e gabarito definitivo; itens anulados ficam de fora; a matéria e o assunto vêm da posição do item na prova (aproximado)',
                      exames=[dict(rot='prf2008-prova', ano=2008, mo='Aplicação 14/9/2008', ordem=1, ranges=PRF08, mc=True), dict(rot='prf13', ano=2013, mo='Edital 2013', ordem=1, ranges=PRF13), dict(rot='prf18', ano=2018, mo='Edital 2018 (prova de 3/2/2019)', ordem=1, ranges=PRF18),
                              dict(rot='578_PRF_001_01', ano=2021, mo='Edital 2021', ordem=1, ranges=PRF21),
                              dict(rot='prf21_ing', ano=2021, mo='Edital 2021 · inglês', ordem=2, ranges=[(1, 8, 'ing', 'Interpretação de texto em inglês')]),
                              dict(rot='prf21_esp', ano=2021, mo='Edital 2021 · espanhol', ordem=3, ranges=[(1, 8, 'esp', 'Interpretação de texto em espanhol')])]),
          'inss': dict(nome='INSS', fonte='INSS — Técnico do Seguro Social (Cespe/Cebraspe), concurso de 2016 (prova de 15/5/2016, caderno ALGA): prova objetiva (itens certo/errado) e gabarito definitivo; itens anulados ficam de fora; matéria e assunto pela posição (aproximado)',
                      exames=[dict(rot='inss16_tec', ano=2016, mo='Técnico 2016', ordem=1, ranges=INSS16)]),
          'trib': dict(nome='Tribunais', fonte='Tribunais e órgãos de controle — Técnico (Cespe/Cebraspe): TCU Técnico de Controle Externo 2012 e STJ Técnico Judiciário 2015 (conhecimentos básicos), prova objetiva e gabarito definitivo; itens anulados ficam de fora; matéria e assunto automáticos (aproximado)',
                       exames=[dict(rot='tcu12_tec', ano=2012, mo='TCU Técnico 2012', ordem=1, ranges='auto'), dict(rot='stj15_bas', ano=2015, mo='STJ Técnico 2015 · básicos', ordem=1, ranges='auto')]),
          'penal': dict(nome='Polícia Penal', fonte='DEPEN — Agente Penitenciário Federal (Cespe/Cebraspe), concursos de 2013 e 2015: conhecimentos básicos e específicos, prova objetiva e gabarito definitivo; itens anulados ficam de fora; matéria e assunto automáticos (aproximado)',
                        exames=[dict(rot='depen13_bas', ano=2013, mo='DEPEN Agente 2013 · básicos', ordem=1, ranges='auto'), dict(rot='depen13_esp', ano=2013, mo='DEPEN Agente 2013 · específicos', ordem=2, ranges='auto'),
                                dict(rot='depen15_bas', ano=2015, mo='DEPEN Agente 2015 · básicos', ordem=1, ranges='auto'), dict(rot='depen15_esp', ano=2015, mo='DEPEN Agente 2015 · específicos (área 3)', ordem=2, ranges='auto')]),
          'analista': dict(nome='Analista', fonte='Analistas e auditores (Cespe/Cebraspe): TCU Auditor Federal de Controle Externo 2011, 2013 e 2015 (conhecimentos gerais), prova objetiva e gabarito definitivo; itens anulados ficam de fora; matéria e assunto automáticos (aproximado)',
                           exames=[dict(rot='tcu11_aud', ano=2011, mo='TCU Auditor 2011', ordem=1, ranges='auto'), dict(rot='tcu13_aud', ano=2013, mo='TCU Auditor 2013', ordem=1, ranges='auto'), dict(rot='tcu15_ger', ano=2015, mo='TCU Auditor 2015 · conhecimentos gerais', ordem=1, ranges='auto')]),
          'pf': dict(nome='PF', fonte='Polícia Federal — Polícia Federal (Cebraspe), edital de 2021 (provas de 23/05/2021 de Agente, Delegado, Escrivão e Papiloscopista): prova objetiva (itens certo/errado) e gabarito definitivo; itens anulados ficam de fora; a matéria e o assunto vêm da posição do item na prova (aproximado)',
                     exames=[dict(rot='pf13_delegado', ano=2013, mo='Delegado 2013', ordem=1, ranges='auto'), dict(rot='pf13_escrivao', ano=2013, mo='Escrivão 2013', ordem=2, ranges='auto'), dict(rot='pf13_basico', ano=2013, mo='Conhecimentos básicos 2013', ordem=3, ranges='auto'),
                              dict(rot='pf14_agente', ano=2014, mo='Agente 2014', ordem=1, ranges='auto'),
                              dict(rot='pf18_agente', ano=2018, mo='Agente 2018', ordem=1, ranges='auto'), dict(rot='pf18_delegado', ano=2018, mo='Delegado 2018', ordem=2, ranges='auto'),
                              dict(rot='pf18_escrivao', ano=2018, mo='Escrivão 2018', ordem=3, ranges='auto'), dict(rot='pf18_papilo', ano=2018, mo='Papiloscopista 2018', ordem=4, ranges='auto'),
                              dict(rot='pf21_agente', ano=2021, mo='Agente 2021', ordem=1, ranges=PF21), dict(rot='pf21_delegado', ano=2021, mo='Delegado 2021', ordem=2, ranges=PF21_DEL),
                              dict(rot='pf21_escrivao', ano=2021, mo='Escrivão 2021', ordem=3, ranges=PF21_ESC), dict(rot='pf21_papilo', ano=2021, mo='Papiloscopista 2021', ordem=4, ranges=PF21_PAP)])}


import unicodedata
# classificação automática por palavras-chave do comando do grupo + texto dos itens (provas sem estrutura fixa conhecida; aproximado)
AUTO = [('tic', 'Informática', ['internet', 'intranet', 'navegador', 'word', 'excel', 'writer', 'calc', 'planilha', 'nuvem', 'cloud', 'firewall', 'antivirus', 'malware', 'vírus', 'phishing', 'backup', 'sistema operacional', 'windows', 'linux', 'rede de computadores', 'banco de dados', 'sql', 'python', 'e-mail', 'correio eletrônico', 'criptografia', 'segurança da informação', 'software', 'hardware', 'big data', 'bigdata', 'metadados', 'protocolo']),
        ('cont', 'Contabilidade', ['patrimônio', 'contábil', 'contabil', 'balanço', 'ativo', 'passivo', 'escrituração', 'demonstração do resultado', 'lançamento', 'depreciação', 'custos', 'nbc']),
        ('arq', 'Arquivologia', ['arquivo', 'arquivologia', 'documento arquivístico', 'gestão documental']),
        ('est', 'Probabilidade e estatística', ['variável aleatória', 'probabilidade', 'estatística', 'desvio padrão', 'regressão', 'média amostral', 'amostra', 'distribuição', 'esperança', 'correlação']),
        ('mat', 'Raciocínio lógico e matemática', ['proposição', 'premissa', 'conclusão', 'sequência', 'combinação', 'equipes', 'conjunto', 'função', 'porcentagem', 'probabilidade condicional', 'raciocínio lógico', 'tabela-verdade', 'p1', 'p2']),
        ('dpp', 'Direito processual penal', ['processo penal', 'inquérito', 'prisão', 'flagrante', 'habeas corpus', 'prova ilícita', 'denúncia', 'ação penal', 'interceptação', 'cadeia de custódia', 'cpp', 'competência criminal', 'busca e apreensão']),
        ('dpe', 'Direito penal', ['crime', 'código penal', 'pena', 'dolo', 'culpa', 'tentativa', 'tráfico', 'furto', 'roubo', 'homicídio', 'lei penal', 'legislação especial', 'estatuto do desarmamento', 'lavagem', 'organização criminosa', 'contra a administração pública', 'tortura', 'drogas']),
        ('dco', 'Direito constitucional', ['constituição', ' cf ', 'direitos fundamentais', 'poder legislativo', 'poder executivo', 'poder judiciário', 'stf', 'controle de constitucionalidade', 'mandado de segurança', 'habeas data', 'federação', 'segurança pública', 'estado de defesa', 'estado de sítio']),
        ('dad', 'Direito administrativo', ['administração pública', 'administrativ', 'servidor público', 'licitação', 'improbidade', 'ato administrativo', '8.112', 'poder de polícia', 'responsabilidade civil do estado', 'agente público', 'servidor']),
        ('dtb', 'Direito financeiro e tributário', ['tributo', 'tributár', 'imposto', 'financeiro', 'orçamento', 'contribuinte']),
        ('dci', 'Direito civil', ['código civil', 'contrato', 'obrigaç', 'posse', 'propriedade', 'sucessão', 'pessoa jurídica', 'prescrição']),
        ('dpc', 'Direito processual civil', ['processo civil', 'cpc', 'tutela', 'sentença', 'recurso', 'litisconsórcio']),
        ('din', 'Direito internacional e migração', ['extradição', 'migração', 'estrangeiro', 'tratado', 'refúgio', 'expulsão']),
        ('ddh', 'Direitos humanos', ['direitos humanos', 'convenção americana', 'tráfico de pessoas', 'pacto', 'declaração universal']),
        ('eti', 'Ética no serviço público', ['ética', 'código de ética', 'decoro']),
        ('por', 'Língua Portuguesa', ['texto', 'linguístic', 'coesão', 'redação oficial', 'manual de redação', 'sentido', 'verbal', 'pronome', 'vírgula', 'gramatical', 'ortografia', 'crase']),
        ('fis', 'Física', ['velocidade', 'aceleração', 'energia', 'força', 'campo elétrico', 'carga elétrica', 'onda', 'óptica']),
        ('qui', 'Química', ['reação', 'molécula', 'ácido', 'átomo', 'elemento químico', 'ligação química', 'mol']),
        ('bio', 'Biologia', ['célula', 'dna', 'proteína', 'organismo', 'metabólic', 'genét'])]


def _n(t): return unicodedata.normalize('NFC', t.lower())


def auto_ranges(rot):
    d = json.load(open(f'{CEB}/out/ceb_{rot}.json')); apo = d['apoio']; por_g = collections.OrderedDict()
    for it in d['itens']: por_g.setdefault(tuple(it['ap']), []).append(it)
    saida = []; ult = ('por', 'Língua Portuguesa')
    for k, its in por_g.items():
        cab = ' '.join(apo.get(str(g), '') for g in k)[-260:]; corpo = ' '.join(i['txt'] for i in its)
        t = _n(cab) + ' ' + _n(cab) + ' ' + _n(corpo); best = (0, None)
        for m, nome, ws in AUTO:
            sc = sum(t.count(w) for w in ws)
            if sc > best[0]: best = (sc, (m, nome))
        c = best[1] or ult; ult = c
        for i in its: saida.append((i['n'], c))
    saida.sort(); cls = [c for _, c in saida]
    for _ in range(2):                              # filtro de moda (janela de 7) tira os "ilhotas" de 1–3 itens
        novo = []
        for i in range(len(cls)):
            jan = cls[max(0, i - 3): i + 4]; novo.append(max(set(jan), key=lambda c: (jan.count(c), c == cls[i])))
        cls = novo
    saida = [(n, c) for (n, _), c in zip(saida, cls)]
    rs = []
    for n, (m, nome) in saida:
        if rs and rs[-1][2] == m and rs[-1][1] == n - 1 or (rs and rs[-1][2] == m and n - rs[-1][1] <= 3): rs[-1] = (rs[-1][0], n, m, nome)
        else: rs.append((n, n, m, nome))
    return rs


def main(prova):
    P = PROVAS[prova]; novos = []; anos = {e['ano'] for e in P['exames']}
    shutil.rmtree(f'{REPO}/questoes/{prova}', ignore_errors=True)   # tira as imagens antigas (nomes sem prefixo)
    for e in P['exames']:
        d = json.load(open(f"{CEB}/out/ceb_{e['rot']}.json")); apo = d['apoio']; a = e['ano']; base = f'questoes/{prova}/{a}'
        os.makedirs(f'{REPO}/{base}', exist_ok=True); pre = f"{e['ordem']}-"   # prefixo da ordem: cargos/cadernos do mesmo ano não podem repartir o mesmo arquivo
        for it in d['itens']:
            g = it['g']
            if g not in (('A', 'B', 'C', 'D', 'E') if e.get('mc') else ('C', 'E')): continue
            n = it['n']; m = t = None
            for (x0, x1, mm, tt) in (e['ranges'] if e['ranges'] != 'auto' else e.setdefault('_r', auto_ranges(e['rot']))):
                if x0 <= n <= x1: m, t = mm, tt
            if not m: continue
            shutil.copy(f"{CEB}/out/{e['rot']}/{n}.webp", f'{REPO}/{base}/{pre}{n}.webp')
            ap = [k for k in it['ap'] if os.path.exists(f"{CEB}/out/{e['rot']}/apoio-{k}.webp")]
            for k in ap: shutil.copy(f"{CEB}/out/{e['rot']}/apoio-{k}.webp", f'{REPO}/{base}/{pre}a{k}.webp')
            c = ''.join(f'![Texto de apoio]({base}/{pre}a{k}.webp)\n\n' for k in ap) + f'![Item {n}]({base}/{pre}{n}.webp)'
            rec = dict(id=f'{prova}{a}-{e["ordem"]}-{n}', p=prova, ano=a, n=n, dia=0, mo=e['mo'], m=m, t=t, c=c, i='', d=0, x=0, b=re.sub(r'^QUEST[ÃA]O\s*\d+\s*', '', it['txt']), o=f'{base}/{pre}{n}.webp', **(dict(a=[['', ''] for _ in range(5)], r='ABCDE'.index(g)) if e.get('mc') else dict(ce=1, a=[['Certo', ''], ['Errado', '']], r=0 if g == 'C' else 1)))
            if ap: rec['oa'] = f'{base}/{pre}a{ap[0]}.webp'; rec['bt'] = ' '.join(apo[str(k)] for k in ap)[:6000]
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
