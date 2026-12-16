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
PF21 = [(1, 5, 'por', 'Interpretação de texto'), (6, 8, 'por', 'Gramática (texto 2A1-I)'), (9, 18, 'por', 'Interpretação e gramática (texto 2A1-II)'), (19, 24, 'por', 'Redação oficial (Manual da Presidência)'),
        (25, 27, 'dad', 'Regime disciplinar do servidor'), (28, 30, 'dco', 'Competência da Polícia Federal e direitos fundamentais'), (31, 33, 'dpp', 'Cadeia de custódia e flagrante'),
        (34, 36, 'dpe', 'Legislação penal especial (drogas, migração e meio ambiente)'), (37, 48, 'est', 'Variáveis aleatórias, estimação e regressão'), (49, 51, 'mat', 'Análise combinatória'),
        (52, 57, 'mat', 'Lógica proposicional'), (58, 60, 'mat', 'Teoria dos conjuntos'), (61, 65, 'tic', 'Internet, navegador e planilhas'), (66, 70, 'tic', 'Redes e segurança da informação'),
        (71, 76, 'tic', 'Computação em nuvem e engenharia de software'), (77, 78, 'tic', 'Dados, informação e conhecimento'), (79, 82, 'tic', 'Redes de computadores'), (83, 83, 'tic', 'Metadados de arquivos'),
        (84, 85, 'tic', 'Programação em Python e R'), (86, 88, 'tic', 'Mineração de dados, aprendizado de máquina e big data'), (89, 96, 'tic', 'Banco de dados, modelagem e API'),
        (97, 101, 'cont', 'Patrimônio e situação líquida'), (102, 103, 'cont', 'Fatos contábeis'), (104, 109, 'cont', 'Escrituração contábil'), (110, 112, 'cont', 'NBC TSP Estrutura Conceitual'),
        (113, 114, 'cont', 'Recebíveis e perdas estimadas'), (115, 117, 'cont', 'Demonstração do resultado do exercício'), (118, 120, 'cont', 'Pronunciamentos do CPC')]
PROVAS = {'prf': dict(nome='PRF', fonte='PRF — Concurso para Policial Rodoviário Federal (Cebraspe), edital de 2021: prova objetiva (itens certo/errado) e gabarito definitivo; itens anulados ficam de fora; a matéria e o assunto vêm da posição do item na prova (aproximado)',
                      exames=[dict(rot='578_PRF_001_01', ano=2021, mo='Edital 2021', ordem=1, ranges=PRF21)]),
          'pf': dict(nome='PF', fonte='Polícia Federal — Agente de Polícia Federal (Cebraspe), edital de 2021 (prova de 23/05/2021): prova objetiva (itens certo/errado) e gabarito definitivo; itens anulados ficam de fora; a matéria e o assunto vêm da posição do item na prova (aproximado)',
                     exames=[dict(rot='pf21_agente', ano=2021, mo='Agente 2021', ordem=1, ranges=PF21)])}


def main(prova):
    P = PROVAS[prova]; novos = []; anos = {e['ano'] for e in P['exames']}
    for e in P['exames']:
        d = json.load(open(f"{CEB}/out/ceb_{e['rot']}.json")); apo = d['apoio']; a = e['ano']; base = f'questoes/{prova}/{a}'
        os.makedirs(f'{REPO}/{base}', exist_ok=True)
        for it in d['itens']:
            g = it['g']
            if g not in ('C', 'E'): continue
            n = it['n']; m = t = None
            for (x0, x1, mm, tt) in e['ranges']:
                if x0 <= n <= x1: m, t = mm, tt
            if not m: continue
            shutil.copy(f"{CEB}/out/{e['rot']}/{n}.webp", f'{REPO}/{base}/{n}.webp')
            ap = [k for k in it['ap'] if os.path.exists(f"{CEB}/out/{e['rot']}/apoio-{k}.webp")]
            for k in ap: shutil.copy(f"{CEB}/out/{e['rot']}/apoio-{k}.webp", f'{REPO}/{base}/a{k}.webp')
            c = ''.join(f'![Texto de apoio]({base}/a{k}.webp)\n\n' for k in ap) + f'![Item {n}]({base}/{n}.webp)'
            rec = dict(id=f'{prova}{a}-{e["ordem"]}-{n}', p=prova, ano=a, n=n, dia=0, mo=e['mo'], m=m, t=t, c=c, i='', d=0, x=0, b=it['txt'], o=f'{base}/{n}.webp', ce=1, a=[['Certo', ''], ['Errado', '']], r=0 if g == 'C' else 1)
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
