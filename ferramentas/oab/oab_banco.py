"""Monta questoes/oab-concursos.json (+ indice-oab.json) com as questões recortadas por oab_gera.py.
Matéria: 1–8 Ética profissional e 9–10 Filosofia do direito (estrutura fixa da prova); nas demais, por palavras-chave (aproximado).
Uso: OAB=/pasta python3 oab_banco.py"""
import json, os, re, shutil, collections, unicodedata, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'ita_ime'))
import monta_banco as mb
OAB = os.environ.get('OAB', '/tmp/oab'); REPO = mb.REPO
EXAMES = [dict(rot='o38', ano=2023, mo='XXXVIII', ordem=38)]
MAT = {'etp': 'Ética profissional', 'fid': 'Filosofia do direito', 'dco': 'Direito constitucional', 'dad': 'Direito administrativo', 'dci': 'Direito civil',
       'dpc': 'Direito processual civil', 'dpe': 'Direito penal', 'dpp': 'Direito processual penal', 'dtr': 'Direito do trabalho', 'dpt': 'Direito processual do trabalho',
       'dtb': 'Direito tributário', 'dem': 'Direito empresarial', 'ddh': 'Direitos humanos', 'din': 'Direito internacional', 'dec': 'Direito da criança e do adolescente',
       'ddc': 'Direito do consumidor', 'dam': 'Direito ambiental', 'dpr': 'Direito previdenciário', 'dle': 'Direito eleitoral', 'dir': 'Direito (geral)'}
KW = {
 'dle': ['eleitoral', 'eleicao', 'eleicoes', 'candidato', 'partido politico', 'justica eleitoral', 'propaganda eleitoral', 'coligacao', 'mandato eletivo', 'tse'],
 'ddh': ['direitos humanos', 'convencao americana', 'corte interamericana', 'comissao interamericana', 'pacto de san jose', 'declaracao universal'],
 'din': ['direito internacional', 'extradicao', 'imunidade de jurisdicao', 'asilo', 'tratado internacional', 'cooperacao juridica internacional', 'organizacao internacional', 'estrangeiro', 'carta rogatoria', 'homologacao de sentenca estrangeira'],
 'dec': ['crianca', 'adolescente', 'ato infracional', 'estatuto da crianca', 'conselho tutelar', 'adocao', 'menor de idade'],
 'ddc': ['consumidor', 'fornecedor', 'relacao de consumo', 'cdc', 'vicio do produto', 'defeito do produto'],
 'dam': ['meio ambiente', 'ambiental', 'licenciamento', 'preservacao permanente', 'unidade de conservacao', 'reserva legal', 'poluidor'],
 'dpr': ['previdenci', 'aposentadoria', 'segurado', 'beneficio', 'inss', 'auxilio-doenca', 'pensao por morte', 'salario-maternidade'],
 'dtb': ['tributo', 'tributar', 'imposto', 'icms', 'iss ', 'ipi', 'iptu', 'itbi', 'ipva', 'contribuinte', 'lancamento', 'credito tributario', 'execucao fiscal', 'ctn', 'taxa de', 'contribuicao de melhoria', 'fato gerador', 'imunidade tributaria', 'sujeito passivo'],
 'dem': ['sociedade limitada', 'sociedade anonima', 'empresario', 'falencia', 'recuperacao judicial', 'recuperacao extrajudicial', 'titulo de credito', 'cheque', 'duplicata', 'nota promissoria', 'junta comercial', 'socio', 'registro de empresas', 'estabelecimento empresarial', 'marca', 'cotas'],
 'dpt': ['reclamacao trabalhista', 'reclamante', 'reclamada', 'vara do trabalho', 'justica do trabalho', 'tst', 'recurso de revista', 'audiencia trabalhista', 'embargos de declaracao trabalhista', 'ritos sumarissimo', 'execucao trabalhista'],
 'dtr': ['empregado', 'empregador', 'clt', 'jornada de trabalho', 'salario', 'ferias', 'rescisao', 'aviso previo', 'horas extras', 'fgts', 'sindicato', 'contrato de trabalho', 'vinculo empregaticio', 'terceirizacao'],
 'dpp': ['inquerito policial', 'denuncia', 'acao penal', 'prisao preventiva', 'flagrante', 'tribunal do juri', 'codigo de processo penal', 'queixa-crime', 'delegado', 'medida cautelar penal', 'prisao temporaria', 'interrogatorio', 'acusado'],
 'dpe': ['crime', 'dolo', 'culpa', 'tentativa', 'furto', 'roubo', 'homicidio', 'codigo penal', 'concurso de crimes', 'pena privativa', 'tipicidade', 'excludente de ilicitude', 'legitima defesa', 'estelionato', 'lesao corporal', 'receptacao', 'trafico', 'penal'],
 'dad': ['administracao publica', 'licitacao', 'improbidade', 'servidor publico', 'concessao', 'ato administrativo', 'contrato administrativo', 'desapropriacao', 'poder de policia', 'autarquia', 'agente publico', 'processo administrativo', 'permissao de servico', 'responsabilidade civil do estado'],
 'dco': ['constituicao federal', 'stf', 'acao direta', 'adi', 'emenda constitucional', 'mandado de seguranca', 'habeas corpus', 'controle de constitucionalidade', 'direitos fundamentais', 'federacao', 'medida provisoria', 'cpi', 'lei organica', 'poder legislativo', 'camara dos deputados', 'senado', 'presidente da republica', 'competencia legislativa', 'estado de defesa', 'estado de sitio', 'imunidade parlamentar'],
 'dpc': ['peticao inicial', 'contestacao', 'apelacao', 'cpc', 'citacao', 'tutela provisoria', 'cumprimento de sentenca', 'litisconsorcio', 'competencia', 'sentenca', 'agravo', 'prazo', 'processo civil', 'juizo', 'audiencia de conciliacao', 'incidente', 'recurso especial', 'reconvencao', 'embargos', 'execucao'],
 'dci': ['contrato', 'propriedade', 'posse', 'heranca', 'sucessao', 'casamento', 'divorcio', 'obrigacao', 'usufruto', 'condominio', 'locacao', 'responsabilidade civil', 'prescricao', 'codigo civil', 'registro de imoveis', 'enriquecimento', 'testamento', 'alimentos', 'uniao estavel', 'doacao', 'fianca', 'compra e venda', 'hipoteca', 'usucapiao', 'pessoa juridica'],
}
def norm(t): return unicodedata.normalize('NFD', t.lower()).encode('ascii', 'ignore').decode()
def classifica(n, txt):
    if n <= 8: return 'etp'
    if n <= 10: return 'fid'
    t = ' ' + norm(txt) + ' '; best = ('dir', 0)
    for m, ws in KW.items():
        sc = sum(t.count(w if w.endswith(' ') else w) for w in ws)
        if sc > best[1]: best = (m, sc)
    return best[0]
def main():
    novos = []; chaves = {e['ano'] for e in EXAMES}
    for e in EXAMES:
        for q in json.load(open(f"{OAB}/out/oab_{e['rot']}.json")):
            g = (q['g'] or '').upper()
            if g not in ('A', 'B', 'C', 'D'): continue
            m = classifica(q['n'], q['txt']); a = e['ano']; base = f"questoes/oab/{a}"; n = q['n']
            rec = dict(id=f'oab{a}-{e["ordem"]}-{n}', p='oab', ano=a, n=n, dia=0, mo=e['mo'], m=m, t=MAT[m], c=f'![Questão {n}]({base}/{n}.webp)', i='', a=[['', ''] for _ in range(4)], r='ABCD'.index(g), d=0, x=0, b=q['txt'], o=f'{base}/{n}.webp')
            novos.append(rec)
            dst = f'{REPO}/{base}/{n}.webp'; os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(f"{OAB}/out/{e['rot']}/{n}.webp", dst)
    f = f'{REPO}/questoes/oab-concursos.json'
    velhas = [x for x in (json.load(open(f)) if os.path.exists(f) else []) if int(x['ano']) not in chaves]
    l = velhas + novos; l.sort(key=lambda x: (int(x['ano']), int(x['n'])))
    json.dump(l, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
    cnt = collections.Counter((x['m'], x['t']) for x in l)
    ind = {'fonte': 'OAB — Exame de Ordem Unificado, 1ª fase (FGV): prova Tipo 1 e gabarito preliminar da FGV/Conselho Federal; a matéria foi escolhida por posição e palavras-chave (aproximado)', 'areas': {'concursos': {'n': len(l), 'topicos': [[m, t, n] for (m, t), n in sorted(cnt.items())]}}}
    json.dump(ind, open(f'{REPO}/questoes/indice-oab.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(l), collections.Counter(x['m'] for x in l))
if __name__ == '__main__': main()
