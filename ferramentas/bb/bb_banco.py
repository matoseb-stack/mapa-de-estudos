"""Monta questoes/bb-concursos.json e questoes/indice-bb.json a partir dos recortes (bb_gera.py).
A matéria vem da posição da questão na prova (1–10 Português, 11–15 Inglês, 16–20 Matemática, 21–25 Atualidades, 26–30 Matemática financeira,
31–40 Conhecimentos bancários, 41–55 Informática, 56–70 Vendas e negociação). O assunto é escolhido por palavras-chave do enunciado
dentro da lista oficial do catálogo (aproximado). Uso: BB=/tmp/bb python3 bb_banco.py"""
import json, glob, re, os, shutil, collections, sys
BB = os.environ.get('BB', '/tmp/bb'); REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
REPO = os.path.abspath(REPO)

ASSUNTOS = {
    'por': ('Compreensão e interpretação de textos', [
        (r'crase|acento grave|sinal indicativo', 'Emprego da crase'), (r'vírgula|pontua|ponto e vírgula|dois-pontos|travess', 'Pontuação'),
        (r'concord[âa]ncia|flexion', 'Concordância nominal e verbal'), (r'reg[êe]ncia|regid[oa]|preposi[çc][ãa]o exigid', 'Regência nominal e verbal'),
        (r'pr[óo]clise|[êe]nclise|mes[óo]clise|coloca[çc][ãa]o pronominal|pronome[s]? (átono|oblíquo)', 'Colocação pronominal'),
        (r'reescrit|substitu[íi]d|sem altera[çc][ãa]o de sentido|mantendo o sentido|manteria o sentido|equivalente', 'Reescrita de frases e parágrafos'),
        (r'acentu|ortograf|grafia', 'Ortografia oficial e acentuação'),
        (r'ora[çc][ãa]o|per[íi]odo|fun[çc][ãa]o sint[áa]tica|sujeito|predicado|complemento|adjunto|subordinad|coordenad', 'Sintaxe da oração e do período'),
        (r'substantivo|adjetivo|adv[ée]rbio|conjun[çc][ãa]o|verbo|pronome|classe gramatical|artigo', 'Classes de palavras'),
        (r'tipologia|g[êe]nero textual|dissertativ|narrativ|descritiv|argumentativ', 'Tipologia textual'), (r'of[íi]cio|memorando|reda[çc][ãa]o oficial', 'Redação oficial')]),
    'ing': ('Interpretação de textos em inglês', [
        (r'closest in meaning|synonym|means that|means\b|can be replaced|word .* refers|the expression|antonym', 'Vocabulário em contexto e falsos cognatos'),
        (r'verb tense|present perfect|past simple|would|could|should|might|modal', 'Verbos modais'), (r'passive voice|is being|was being|been', 'Voz passiva'),
        (r'however|although|whereas|therefore|moreover|connective|linking', 'Conectivos'), (r'comparative|superlative|more than|the most', 'Comparativos e superlativos')]),
    'mat': ('Razão, proporção, regra de três e porcentagem', [
        (r'probabilidade|combina[çc]|arranjo|permuta|quantas (maneiras|formas|senhas|comiss)|de quantas|sorteio|an[áa]lise combinat', 'Números e problemas de contagem'),
        (r'proposi[çc]|verdadeir|falsa|l[óo]gic|conjunto|assertiv|nega[çc][ãa]o|se .* ent[ãa]o', 'Lógica proposicional e conjuntos'),
        (r'matriz|determinante|sistema linear|sistema de equa', 'Matrizes, determinantes e sistemas'), (r'fun[çc][ãa]o|logaritm|exponenc|log\b|gr[áa]fico', 'Funções, exponencial e logaritmo'),
        (r'progress[ãa]o|sequ[êe]ncia|termo geral', 'Sequências'), (r'porcent|raz[ãa]o|propor[çc]|regra de tr[êe]s|%|inversamente|diretamente', 'Razão, proporção, regra de três e porcentagem')]),
    'atu': ('Política, economia e sociedade', [
        (r'meio ambiente|sustent|clim[áa]tic|carbono|energia|tecnologia|intelig[êe]ncia artificial|digital|ambiental|ESG', 'Meio ambiente e tecnologia'),
        (r'guerra|ONU|China|Estados Unidos|Uni[ãa]o Europeia|BRICS|mundo|internacional|exterior|global', 'Brasil e mundo: fatos recentes')]),
    'mfin': ('Juros simples e compostos', [
        (r'SAC|Price|amortiza|presta[çc][ãa]o|financiamento', 'Sistemas de amortização SAC e Price'), (r'VPL|TIR|valor presente l[íi]quido|fluxo de caixa|taxa interna', 'Fluxo de caixa, VPL e TIR'),
        (r'desconto', 'Descontos'), (r'taxa (nominal|efetiva|equivalente|real|proporcional)|equivalente', 'Taxas nominal, efetiva e equivalentes')]),
    'ban': ('Produtos e serviços bancários', [
        (r'\bPix\b|open (finance|banking)|open insurance', 'Open finance e Pix'), (r'LGPD|dados pessoais|Lei Geral de Prote', 'LGPD'),
        (r'lavagem|COAF|financiamento do terrorismo', 'Prevenção à lavagem de dinheiro'), (r'FGC|Fundo Garantidor|garantia', 'Garantias do sistema financeiro'),
        (r'Conselho Monet[áa]rio|CMN|Banco Central|Bacen|Copom|Sistema Financeiro Nacional|institui[çc][õo]es financeiras|CVM|autoridade monet', 'Sistema Financeiro Nacional'),
        (r'mercado (monet[áa]rio|de capitais|de c[âa]mbio|de cr[ée]dito)|a[çc][õo]es|deb[êe]ntures|c[âa]mbio|Selic|t[íi]tulos p[úu]blicos|CDB|bolsa|Tesouro', 'Mercado monetário, de crédito, de capitais e de câmbio')]),
    'tic': ('Teoria da informação e organização de dados', [
        (r'Excel|Word|Windows|Linux|LibreOffice|planilha|sistema operacional|Calc\b|Writer|PowerPoint|Impress|atalho|Ctrl\+|navegador|Firefox|Chrome|Edge|Outlook|e-mail', 'Sistemas operacionais e aplicativos de escritório'),
        (r'malware|v[íi]rus|phishing|criptograf|backup|ransomware|golpe|firewall|senha|autentica|seguran[çc]a|autoriza|integridade|confidencialidade|certificado digital|assinatura digital', 'Segurança da informação: malware, criptografia, backup e golpes'),
        (r'nuvem|cloud|SaaS|IaaS|PaaS', 'Computação em nuvem'), (r'\bSQL\b|banco de dados|relacional|chave prim[áa]ria|SGBD|normaliza', 'Banco de dados: modelo relacional e SQL'),
        (r'big data|data warehouse|minera[çc][ãa]o|ETL|data lake|BI\b', 'Big data, data warehouse e mineração de dados'),
        (r'machine learning|aprendizado de m[áa]quina|intelig[êe]ncia artificial|rede neural|IA generativa|aprendizado (supervisionado|profundo)', 'Aprendizado de máquina e inteligência artificial: noções'),
        (r'Python|linguagem R\b|\bR\b|programa[çc][ãa]o|c[óo]digo|biblioteca|pandas|fun[çc][ãa]o def', 'Programação: noções de Python e R'),
        (r'rede|TCP|IP\b|DNS|HTTP|Wi-?Fi|protocolo|VPN|roteador|internet|URL|navega', 'Redes de computadores, internet e protocolos')]),
    'ven': ('Técnicas de vendas e negociação', [
        (r'C[óo]digo de Defesa do Consumidor|CDC\b|consumidor', 'Código de Defesa do Consumidor'), (r'ouvidoria|Resolu[çc][ãa]o (CMN|BCB)|Resolu[çc][ãa]o n', 'Resolução CMN sobre conduta e ouvidoria'),
        (r'[ée]tica|conduta|c[óo]digo de [ée]tica|integridade|compliance', 'Ética e conduta no atendimento'), (r'relacionamento|fideliza|CRM|reten[çc][ãa]o', 'Marketing de relacionamento'),
        (r'marketing|satisfa[çc][ãa]o|NPS|jornada|5 ?As|inbound|persona|segmenta|posicionamento|4 ?Ps|mix', 'Noções de marketing e satisfação do cliente'),
        (r'negocia[çc][ãa]o|barganha|BATNA|concess|acordo|atendimento', 'Atendimento e técnicas de negociação')]),
}


def assunto(m, txt):
    padrao, regras = ASSUNTOS[m]
    for rx, t in regras:
        if re.search(rx, txt, re.I): return t
    return padrao


def main():
    recs = []; ims = set()
    for f in sorted(glob.glob(BB + '/out/bb_20*.json')):
        for q in json.load(open(f)):
            if not q['g'] or q['g'] not in 'ABCDE': continue
            recs.append(q)
    shutil.rmtree(REPO + '/questoes/bb', ignore_errors=True)
    out = []
    for q in recs:
        a, n = q['ano'], q['n']; base = f'questoes/bb/{a}'; c = []
        sh = q.get('sh') if q['m'] != 'ing' else None
        if q['m'] == 'ing':   # todas as de inglês usam o texto da seção, quando há
            sh = next((f for f in (f'texto-{k}' for k in range(n, 10, -1) if os.path.exists(f'{BB}/out/{a}/texto-{k}.webp'))), None)
        if sh and os.path.exists(f'{BB}/out/{a}/{sh}.webp'): c.append(f'![Texto de apoio]({base}/{sh}.webp)'); ims.add((a, sh))
        c.append(f'![Questão {n}]({base}/{n}.webp)'); ims.add((a, str(n)))
        out.append(dict(id=f'bb{a}-{n}', p='bb', ano=a, n=n, dia=0, m=q['m'], t=assunto(q['m'], q['txt']), c='\n\n'.join(c), i='', a=[['', ''] for _ in range(5)],
                        r='ABCDE'.index(q['g']), d=0, x=0, b=re.sub(r'\s+', ' ', q['txt']), o=f'{base}/{n}.webp'))
    for a, nome in ims:
        dst = f'{REPO}/questoes/bb/{a}/{nome}.webp'; os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(f'{BB}/out/{a}/{nome}.webp', dst)
    out.sort(key=lambda r: (r['ano'], r['n']))
    json.dump(out, open(f'{REPO}/questoes/bb-concursos.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    cnt = collections.Counter((r['m'], r['t']) for r in out)
    ind = {'fonte': 'Banco do Brasil — Escriturário, Agente Comercial (Cesgranrio), provas de 2021 e 2023 e gabarito oficial do mesmo caderno; o assunto de cada questão foi escolhido por palavras-chave (aproximado)',
           'areas': {'concursos': {'n': len(out), 'topicos': [[m, t, n] for (m, t), n in sorted(cnt.items())]}}}
    json.dump(ind, open(f'{REPO}/questoes/indice-bb.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(out), 'questões;', dict(collections.Counter(r['m'] for r in out)))
    print('assuntos:', dict(collections.Counter(r['t'] for r in out).most_common(8)))


if __name__ == '__main__':
    main()
