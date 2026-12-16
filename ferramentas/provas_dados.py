#!/usr/bin/env python3
"""Gera provas/<id>/raiox.json e provas/<id>/provas.json de cada prova que tem questões no banco (aba Provas do app).
O raio-x (o que mais e o que menos cai) é contado das questões de questoes/<prova>-<área>.json; a lista de provas antigas
traz um item por ano. Textos escritos à mão ficam: `nota` do raio-x, `obs`, `link` e `arq` (PDFs) de provas.json, e insights.json.
Também escreve provas/indice.json (lista que a aba Provas lê). Rodar de novo quando entrar prova nova no banco:
  python3 ferramentas/provas_dados.py
"""
import json, glob, os, collections
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAT = {"mat": "Matemática", "fis": "Física", "qui": "Química", "bio": "Biologia", "his": "História", "geo": "Geografia", "fil": "Filosofia",
       "soc": "Sociologia", "por": "Língua Portuguesa", "lit": "Literatura", "art": "Artes", "edf": "Educação Física",
       "tic": "Informática", "ing": "Inglês", "esp": "Espanhol",
       "mfin": "Matemática Financeira", "atu": "Atualidades do Mercado Financeiro", "ban": "Conhecimentos Bancários", "ven": "Vendas e Negociação",
       "est": "Probabilidade e Estatística", "eti": "Ética e Compliance", "dig": "Comportamentos Digitais", "ate": "Atendimento Bancário"}
# id da prova (igual ao do catálogo) → (código no banco, filtro, nome curto)
EXAMES = [
    ("enem", "enem", None, "ENEM"), ("pism1", "pism", ("mo", "I"), "PISM 1"), ("pism2", "pism", ("mo", "II"), "PISM 2"),
    ("pism3", "pism", ("mo", "III"), "PISM 3"), ("pas1", "pas", ("et", 1), "PAS 1"), ("pas2", "pas", ("et", 2), "PAS 2"),
    ("pas3", "pas", ("et", 3), "PAS 3"), ("espcex", "espcex", None, "EsPCEx"), ("esa", "esa", None, "ESA"), ("eear", "eear", None, "EEAR"),
    ("afa", "afa", None, "AFA"), ("epcar", "epcar", None, "EPCAR"), ("en", "en", None, "Escola Naval"), ("efomm", "efomm", None, "EFOMM"),
    ("cn", "cn", None, "Colégio Naval"), ("ita", "ita", None, "ITA"), ("ime", "ime", None, "IME"), ("fuvest", "fuvest", None, "Fuvest"), ("uerj", "uerj", None, "UERJ"), ("unicamp", "unicamp", None, "Unicamp"), ("unesp", "unesp", None, "Unesp"), ("bb", "bb", None, "Banco do Brasil"), ("caixa", "caixa", None, "Caixa"), ("oab", "oab", None, "OAB"), ("prf", "prf", None, "PRF"), ("pf", "pf", None, "PF"), ("inss", "inss", None, "INSS"), ("penal", "penal", None, "Polícia Penal"), ("analista", "analista", None, "Analista"), ("trib", "trib", None, "Tribunais"), ("eam", "eam", None, "EAM"), ("encceja", "encceja", None, "Encceja")]
OFICIAL = {"unesp": "https://www.vunesp.com.br/", "bb": "https://www.cesgranrio.org.br/concursos/", "oab": "https://oab.fgv.br/", "caixa": "https://caixa.cesgranrio.org.br/provas-gabaritos", "unicamp": "https://www.comvest.unicamp.br/vestibulares-anteriores/", "uerj": "https://www.vestibular.uerj.br/", "fuvest": "https://www.fuvest.br/acervo-vestibular-2002/", "ita": "https://vestibular.ita.br/provas.htm", "ime": "https://eumilitar.com/concursos/ime/provas-anteriores/", "enem": "https://www.gov.br/inep/pt-br/areas-de-atuacao/avaliacao-e-exames-educacionais/enem/provas-e-gabaritos"}
catalogo = {p["id"]: p for p in json.load(open(os.path.join(R, "questoes", "catalogo-provas.json")))["provas"]}
banco = collections.defaultdict(list)
for f in glob.glob(os.path.join(R, "questoes", "*-*.json")):
    n = os.path.basename(f)
    if n.startswith(("indice", "catalogo", "resumo", "amostra", "outras")): continue
    d = json.load(open(f))
    if isinstance(d, list):
        for q in d: banco[q.get("p") or "enem"].append(q)

def antigo(i, nome):
    for base in ("provas", "missoes"):
        p = os.path.join(R, base, i, nome)
        if os.path.exists(p): return json.load(open(p))
    return None
pc = lambda n, d: round(100 * n / d, 1)
indice = []
for i, pb, filt, curto in EXAMES:
    qs = [q for q in banco[pb] if not filt or q.get(filt[0]) == filt[1]]
    if not qs: continue
    cat = catalogo.get(i, {}); total = len(qs); anos = sorted({q["ano"] for q in qs})
    mats = []
    for m in sorted({q["m"] for q in qs}, key=lambda m: -sum(1 for q in qs if q["m"] == m)):
        qm = [q for q in qs if q["m"] == m]; c = collections.Counter(q["t"] for q in qm)
        mats.append({"m": m, "nome": MAT.get(m, m), "n": len(qm), "p": pc(len(qm), total), "topicos": [{"t": t, "n": n, "p": pc(n, len(qm))} for t, n in c.most_common()]})
    todos = collections.Counter((q["m"], q["t"]) for q in qs if q["t"] != "Outros temas")
    mais = [{"m": m, "t": t, "n": n, "p": pc(n, total)} for (m, t), n in todos.most_common(10)]
    menos = [{"m": m, "t": t, "n": n, "p": pc(n, total)} for (m, t), n in sorted(todos.items(), key=lambda x: (x[1], x[0]))[:8]]
    areas = None
    dias = collections.Counter(q.get("dia") for q in qs if q.get("dia") in (1, 2))
    if i == "enem":
        A = {"linguagens": "Linguagens", "matematica": "Matemática", "natureza": "Ciências da Natureza", "humanas": "Ciências Humanas"}
        AR = {"mat": "matematica", "fis": "natureza", "qui": "natureza", "bio": "natureza", "his": "humanas", "geo": "humanas", "fil": "humanas", "soc": "humanas"}
        c = collections.Counter(AR.get(q["m"], "linguagens") for q in qs)
        areas = [{"a": k, "nome": A[k], "n": n, "p": pc(n, total)} for k, n in c.most_common()]
    elif len(dias) == 2 and sum(dias.values()) == total and min(dias.values()) / total > .3:
        areas = [{"a": "dia%d" % d, "nome": "%dº dia" % d, "n": dias[d], "p": pc(dias[d], total)} for d in (1, 2)]
    velho = antigo(i, "raiox.json") or {}
    nota = velho.get("nota") or cat.get("est") or ""
    raiox = {"total": total, "anos": anos,
             "desc": "Contamos as %d questões objetivas de %s de %d a %d (%d %s) que estão no banco e separamos por matéria e assunto." % (
                 total, curto, anos[0], anos[-1], len(anos), "prova" if len(anos) == 1 else "provas"), "nota": nota}
    if areas: raiox["areas"] = areas
    raiox.update({"materias": mats, "mais": mais, "menos": menos})
    # provas antigas: um item por ano; textos, links e PDFs escritos à mão ficam
    ant = {p["ano"]: p for p in (antigo(i, "provas.json") or [])}
    for p in ant.values():
        if str(p.get("obs", "")).startswith("No banco:"): del p["obs"]      # texto automático: refeito a cada rodada
    provas = []
    for a in anos:
        n = sum(1 for q in qs if q["ano"] == a); p = dict(ant.get(a, {})); p.update({"ano": a, "n": n})
        if "arq" in p: p["arq"] = [[t, u.replace("missoes/", "provas/")] for t, u in p["arq"]]
        if not p.get("link") and i in OFICIAL: p["link"] = OFICIAL[i]
        dd = collections.defaultdict(set)
        for q in qs:
            if q["ano"] == a and q.get("dia"): dd[q["dia"]].add(MAT.get(q["m"], q["m"]))
        if len(dd) > 1 and not p.get("obs") and all(len(v) <= 3 for v in dd.values()): p["obs"] = "No banco: " + " · ".join("%dº dia: %s" % (d, " e ".join(sorted(v))) for d, v in sorted(dd.items())) + "."
        provas.append(p)
    os.makedirs(os.path.join(R, "provas", i), exist_ok=True)
    json.dump(raiox, open(os.path.join(R, "provas", i, "raiox.json"), "w"), ensure_ascii=False)
    json.dump(provas, open(os.path.join(R, "provas", i, "provas.json"), "w"), ensure_ascii=False)
    tem_ins = os.path.exists(os.path.join(R, "provas", i, "insights.json")) or os.path.exists(os.path.join(R, "missoes", i, "insights.json"))
    indice.append({"id": i, "banco": pb, "filtro": {filt[0]: filt[1]} if filt else {}, "curto": curto, "n": total, "anos": [anos[0], anos[-1]], "insights": tem_ins})
    print("%-8s %5d questões · %d anos · %d matérias%s" % (i, total, len(anos), len(mats), " · insights" if tem_ins else ""))
json.dump(indice, open(os.path.join(R, "provas", "indice.json"), "w"), ensure_ascii=False)
