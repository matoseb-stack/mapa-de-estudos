"""Monta questoes/caixa-concursos.json e questoes/indice-caixa.json a partir dos recortes (caixa_gera.py).
A matéria vem da posição da questão na prova (1–5 Português, 6–10 Inglês, 11–15 Matemática financeira, 16–20 Probabilidade e estatística,
21–25 Ética e compliance, 26–40 Conhecimentos bancários, 41–45 TI, 46–50 Comportamentos digitais, 51–60 Atendimento bancário).
O assunto é escolhido por palavras-chave do enunciado dentro da lista do catálogo (aproximado). Uso: CX=/tmp/cx python3 caixa_banco.py"""
import json, glob, re, os, shutil, collections
CX = os.environ.get('CX', '/tmp/cx'); REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

ASSUNTOS = {
    'por': ('Compreensão e interpretação de textos', [
        (r'crase|acento grave|sinal indicativo', 'Emprego da crase'), (r'v[íi]rgula|pontua|ponto e v[íi]rgula|dois-pontos|travess', 'Pontuação'),
        (r'concord[âa]ncia|flexion', 'Concordância nominal e verbal'), (r'reg[êe]ncia|regid[oa]|preposi[çc][ãa]o exigid', 'Regência nominal e verbal'),
        (r'pr[óo]clise|[êe]nclise|mes[óo]clise|coloca[çc][ãa]o pronominal', 'Colocação pronominal'),
        (r'reescrit|substitu[íi]d|sem altera[çc][ãa]o de sentido|mantendo o sentido|manteria o sentido|equivalente', 'Reescrita de frases e parágrafos'),
        (r'acentu|ortograf|grafia', 'Ortografia oficial e acentuação'),
        (r'ora[çc][ãa]o|per[íi]odo|fun[çc][ãa]o sint[áa]tica|sujeito|predicado|complemento|adjunto|subordinad|coordenad', 'Sintaxe da oração e do período'),
        (r'substantivo|adjetivo|adv[ée]rbio|conjun[çc][ãa]o|verbo|pronome|classe gramatical|artigo', 'Classes de palavras'),
        (r'tipologia|g[êe]nero textual|dissertativ|narrativ|descritiv|argumentativ', 'Tipologia textual'), (r'of[íi]cio|memorando|reda[çc][ãa]o oficial', 'Redação oficial')]),
    'ing': ('Interpretação de textos em inglês', [
        (r'the word .{0,40}(indicates|expresses|introduces|conveys)|connective|linking|however|although|whereas', 'Conectivos'),
        (r'closest in meaning|synonym|means that|means\b|can be replaced|word .* refers|the expression|antonym|could be replaced', 'Vocabulário em contexto e falsos cognatos'),
        (r'verb tense|present perfect|past simple', 'Tempos verbais'), (r'modal verb|auxiliary verb', 'Verbos modais'),
        (r'passive voice|is being|was being|been', 'Voz passiva'), (r'comparative|superlative|more than|the most', 'Comparativos e superlativos')]),
    'mfin': ('Juros simples e compostos', [
        (r'(?-i:\bSAC\b)|Price|amortiza|financiamento', 'Sistemas de amortização SAC e Price'), (r'(?-i:\bVPL\b|\bTIR\b)|valor presente l[íi]quido|fluxo de caixa|taxa interna', 'Fluxo de caixa, VPL e TIR'),
        (r'desconto|promiss[óo]ria', 'Descontos'), (r'taxa (nominal|efetiva|equivalente|real|proporcional)|equivalente', 'Taxas nominal, efetiva e equivalentes')]),
    'est': ('Probabilidade', [
        (r'discreta|cont[íi]nua|nominal|ordinal|escalar|dispers|\bm[ée]dia\b|mediana|\bmoda\b|desvio|amplitude|quartil|vari[âa]ncia', 'Estatística descritiva'),
        (r'binomial|distribui[çc][ãa]o normal|poisson|distribui[çc][ãa]o de probabilidade', 'Distribuições de probabilidade'),
        (r'amostra|infer[êe]ncia|intervalo de confian[çc]a|hip[óo]tese', 'Amostragem e inferência: noções'), (r'probabilidade', 'Probabilidade')]),
    'eti': ('Ética e moral', [
        (r'lavagem|(?-i:\bCOAF\b)|sigilo|Lei Complementar n', 'Sigilo bancário e prevenção à lavagem de dinheiro'),
        (r'conflito de interesse', 'Lei de Conflito de Interesses'), (r'acesso [àa] informa', 'Lei de Acesso à Informação'),
        (r'Decreto|C[óo]digo de [ÉE]tica', 'Código de Ética do Servidor (Decreto 1.171/1994)')]),
    'ban': ('Produtos e serviços bancários', [
        (r'abono salarial|seguro-?desemprego|FGTS|Pasep|(?-i:\bPIS\b)|Bolsa Fam', 'Programas sociais e FGTS'),
        (r'moeda estrangeira|mercado cambial|mercado de c[âa]mbio', 'Mercado monetário, de crédito, de capitais e de câmbio'),
        (r'blockchain|(?-i:\bDLT\b)|criptoativo|moedas digitais|inova[çc][õo]es financeiras|fintech|ativos digitais', 'Inovações financeiras e moedas digitais'),
        (r'\bPix\b|open (finance|banking)|open insurance', 'Open finance e Pix'), (r'LGPD|dados pessoais|Lei Geral de Prote', 'LGPD'),
        (r'lavagem|(?-i:\bCOAF\b)|financiamento do terrorismo', 'Prevenção à lavagem de dinheiro'), (r'(?-i:\bFGC\b)|Fundo Garantidor|garantia', 'Garantias do sistema financeiro'),
        (r'Estatuto Social|capital social|Conselho Monet[áa]rio|(?-i:\bCMN\b)|Sistema Financeiro Nacional|institui[çc][õo]es financeiras|(?-i:\bCVM\b)', 'Sistema Financeiro Nacional'),
        (r'valores mobili[áa]rios|fundo|cotas|\ba[çc][õo]es\b|deb[êe]ntures|(?-i:\bCDB\b)|bolsa|Tesouro|renda fixa|mercado (monet[áa]rio|de capitais|de c[âa]mbio|de cr[ée]dito)', 'Mercado monetário, de crédito, de capitais e de câmbio'),
        (r'pol[íi]tica (monet|fiscal|cambial)|Copom|taxa b[áa]sica|Quantitative|d[íi]vida p[úu]blica|desvaloriza|c[âa]mbio|d[óo]lar|infla[çc][ãa]o|Selic|banco central|bancos centrais', 'Política monetária, fiscal e câmbio')]),
    'tic': ('Segurança da informação: malware, backup e golpes', [
        (r'blockchain|intelig[êe]ncia artificial|machine learning|big data|ci[êe]ncia de dados', 'Tecnologias emergentes: blockchain, IA e dados', 1),
        (r'criptograf|esteganograf|ISO/IEC|LGPD|seguran[çc]a da informa|conformidade|malware|phishing|backup', 'Segurança da informação: malware, backup e golpes'),
        (r'home office|reuni[ãa]o on-?line|(?-i:\bZoom\b|\bTeams\b|\bMeet\b)|colabora', 'Trabalho remoto e ferramentas de colaboração'),
        (r'nuvem|cloud|(?-i:SaaS|IaaS|PaaS)', 'Computação em nuvem'), (r'Excel|planilha|(?-i:\bWord\b)|editor de texto|LibreOffice|(?-i:\bCalc\b|\bWriter\b)', 'Editores de texto e planilhas'),
        (r'Windows|Linux|sistema operacional', 'Sistemas operacionais Windows e Linux'), (r'e-mail|correio eletr', 'Correio eletrônico'),
        (r'intranet|navegador|Firefox|Chrome|(?-i:\bEdge\b)', 'Internet, intranet e navegadores'), (r'\bredes?\b|(?-i:\bTCP\b|\bDNS\b|\bHTTP\b|\bVPN\b)|Wi-?Fi|protocolo|roteador', 'Redes de computadores: noções')]),
    'dig': ('Cultura digital e inovação', [
        (r'(?-i:\bOKR\b)|Objetivos e Resultados|Design Thinking|Design de Servi[çc]o|metodologia', 'Metodologias e gestão: OKR e Design Thinking'),
        (r'teletrabalho|home office|remot|l[íi]der', 'Teletrabalho e liderança'), (r'privacidade|seguran[çc]a|LGPD|prote[çc][ãa]o de dados', 'Segurança e privacidade'),
        (r'canais digitais|aplicativo|atendimento digital|chatbot|autoatendimento', 'Canais digitais de atendimento')]),
    'ate': ('Técnicas de vendas e negociação', [
        (r'lacuna|valor percebido|satisfa[çc][ãa]o do cliente|qualidade (do|dos) (atendimento|servi)', 'Marketing de relacionamento'),
        (r'\bpriorit[áa]ri|inclus[ãa]o|defici[êe]ncia|Pessoa Idosa', 'Atendimento prioritário e inclusão'),
        (r'ouvidoria|Conselho Monet[áa]rio|Resolu[çc][ãa]o', 'Ouvidoria e normas de relacionamento (CMN e Banco Central)'),
        (r'C[óo]digo de Defesa do Consumidor|(?-i:\bCDC\b)|consumidor', 'Código de Defesa do Consumidor'),
        (r'relacionamento|fideliza|(?-i:\bCRM\b)|reten[çc][ãa]o', 'Marketing de relacionamento'),
        (r'[ée]tica|conduta|integridade', 'Ética e conduta no atendimento')]),
}


def assunto(m, txt):
    padrao, regras = ASSUNTOS[m]
    txt = re.sub(r'(\w)- (\w)', r'\1\2', txt)          # "lava- gem" -> "lavagem"
    for r in regras:
        rx, t = r[0], r[1]
        if re.search(rx, txt[:300] if len(r) > 2 else txt, re.I): return t       # 3º item: só o enunciado (início do texto)
    return padrao


def main():
    recs = []; ims = set()
    for f in sorted(glob.glob(CX + '/out/bb_20*.json')):
        for q in json.load(open(f)):
            if not q['g'] or q['g'] not in 'ABCDE': continue
            recs.append(q)
    shutil.rmtree(REPO + '/questoes/caixa', ignore_errors=True)
    out = []
    for q in recs:
        a, n = q['ano'], q['n']; base = f'questoes/caixa/{a}'; c = []
        sh = q.get('sh') if q['m'] != 'ing' else None
        if q['m'] == 'ing':   # todas as de inglês usam o texto da seção
            sh = next((f for f in (f'texto-{k}' for k in range(n, 5, -1) if os.path.exists(f'{CX}/out/{a}/texto-{k}.webp'))), None)
        if sh and os.path.exists(f'{CX}/out/{a}/{sh}.webp'): c.append(f'![Texto de apoio]({base}/{sh}.webp)'); ims.add((a, sh))
        c.append(f'![Questão {n}]({base}/{n}.webp)'); ims.add((a, str(n)))
        out.append(dict(id=f'caixa{a}-{n}', p='caixa', ano=a, n=n, dia=0, m=q['m'], t=assunto(q['m'], q['txt']), c='\n\n'.join(c), i='', a=[['', ''] for _ in range(5)],
                        r='ABCDE'.index(q['g']), d=0, x=0, b=re.sub(r'\s+', ' ', q['txt']), o=f'{base}/{n}.webp'))
    for a, nome in ims:
        dst = f'{REPO}/questoes/caixa/{a}/{nome}.webp'; os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(f'{CX}/out/{a}/{nome}.webp', dst)
    out.sort(key=lambda r: (r['ano'], r['n']))
    json.dump(out, open(f'{REPO}/questoes/caixa-concursos.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    cnt = collections.Counter((r['m'], r['t']) for r in out)
    ind = {'fonte': 'Caixa Econômica Federal — Técnico Bancário Novo (Cesgranrio), prova de 26/05/2024 (Prova 1, Gabarito 1); gabarito divulgado pela Cesgranrio em 27/05/2024; o assunto de cada questão foi escolhido por palavras-chave (aproximado)',
           'areas': {'concursos': {'n': len(out), 'topicos': [[m, t, n] for (m, t), n in sorted(cnt.items())]}}}
    json.dump(ind, open(f'{REPO}/questoes/indice-caixa.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(out), 'questões;', dict(collections.Counter(r['m'] for r in out)))
    for (m, t), n in sorted(cnt.items()): print(f'  {m:5} {n:2}  {t}')


if __name__ == '__main__':
    main()
