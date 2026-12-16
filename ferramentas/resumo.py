"""Fonte única dos números do banco de questões.
Conta as questões direto dos arquivos questoes/<prova>-<area>.json e:
  1) grava questoes/resumo.json (total, anos e quantidade por prova) — lido pelo app e pelas páginas;
  2) reescreve os trechos marcados <!--resumo:NOME-->…<!--/resumo:NOME--> e as meta tags das páginas estáticas,
     para o número aparecer certo mesmo sem JavaScript (buscadores).
Marketing arredonda sempre PARA BAIXO (10.000 → "10 mil"; 10.400 → "mais de 10 mil").
Uso: python3 ferramentas/resumo.py   (rode sempre que entrar prova nova no banco)"""
import glob, json, os, re, datetime
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INFO = {  # nome, instituição, grupo
    "enem": ("ENEM", "INEP", "Vestibulares"), "pas": ("PAS", "Cebraspe / UnB", "Vestibulares"), "pism": ("PISM", "COPESE / UFJF", "Vestibulares"),
    "encceja": ("ENCCEJA", "INEP", "Vestibulares"),
    "espcex": ("EsPCEx", "Exército Brasileiro", "Concursos militares"), "esa": ("ESA", "Exército Brasileiro", "Concursos militares"),
    "afa": ("AFA", "Força Aérea Brasileira", "Concursos militares"), "epcar": ("EPCAR", "Força Aérea Brasileira", "Concursos militares"),
    "eear": ("EEAR", "Força Aérea Brasileira", "Concursos militares"), "en": ("Escola Naval", "Marinha do Brasil", "Concursos militares"),
    "cn": ("Colégio Naval", "Marinha do Brasil", "Concursos militares"), "efomm": ("EFOMM", "Marinha do Brasil (Marinha Mercante)", "Concursos militares"),
    "uerj": ("UERJ", "Universidade do Estado do Rio de Janeiro", "Vestibulares"),
    "bb": ("Banco do Brasil", "Banco do Brasil (banca Cesgranrio)", "Concursos públicos"),
    "eam": ("EAM", "Marinha do Brasil (Escolas de Aprendizes-Marinheiros)", "Concursos militares"),
    "penal": ("Polícia Penal", "DEPEN / polícias penais (banca Cebraspe)", "Concursos públicos"),
    "trib": ("Tribunais", "Tribunais e órgãos de controle (banca Cebraspe)", "Concursos públicos"),
    "analista": ("Analista", "Analistas e auditores (banca Cebraspe)", "Concursos públicos"),
    "inss": ("INSS", "Instituto Nacional do Seguro Social (banca Cebraspe)", "Concursos públicos"),
    "pf": ("PF", "Polícia Federal (banca Cebraspe)", "Concursos públicos"),
    "prf": ("PRF", "Polícia Rodoviária Federal (banca Cebraspe)", "Concursos públicos"),
    "oab": ("OAB", "Ordem dos Advogados do Brasil (banca FGV)", "Concursos públicos"),
    "caixa": ("Caixa", "Caixa Econômica Federal (banca Cesgranrio)", "Concursos públicos"),
    "unicamp": ("Unicamp", "Comvest (Universidade Estadual de Campinas)", "Vestibulares"),
    "unesp": ("Unesp", "Vunesp (Universidade Estadual Paulista)", "Vestibulares"),
    "fuvest": ("Fuvest", "Fundação Universitária para o Vestibular (USP)", "Vestibulares"),
    "ita": ("ITA", "Instituto Tecnológico de Aeronáutica", "Concursos militares"), "ime": ("IME", "Instituto Militar de Engenharia", "Concursos militares"),
}

def mil(n):
    return f"{n:,}".replace(",", ".")

def marketing(n):
    k = n // 1000
    return f"{k} mil" if n % 1000 == 0 else f"mais de {k} mil"

def contar():
    por = {}
    for f in sorted(glob.glob(f"{R}/questoes/*-*.json")):
        b = os.path.basename(f)
        if b.startswith(("indice", "catalogo", "resumo")): continue
        for q in json.load(open(f)):
            p = q.get("p") or "enem"
            if p not in INFO: continue          # "outras" (exercícios avulsos) não entram no total de provas oficiais
            d = por.setdefault(p, {"n": 0, "anos": set()})
            d["n"] += 1; d["anos"].add(int(q["ano"]))
    provas = [{"p": p, "nome": INFO[p][0], "inst": INFO[p][1], "grupo": INFO[p][2], "n": d["n"], "de": min(d["anos"]), "ate": max(d["anos"]), "edicoes": len(d["anos"])}
              for p, d in por.items()]
    provas.sort(key=lambda x: (x["grupo"] != "Vestibulares", -x["n"]))
    tot = sum(x["n"] for x in provas)
    return {"total": tot, "totalTxt": mil(tot), "marketing": marketing(tot), "atualizado": datetime.date.today().isoformat(), "provas": provas}

def lista_provas(res):
    nomes = [x["nome"] for x in res["provas"]]
    return ", ".join(nomes[:-1]) + " e " + nomes[-1]

def blocos(res):
    anos = lambda x: str(x["de"]) if x["de"] == x["ate"] else f'{x["de"]} a {x["ate"]}'
    linhas = "\n".join(f'<tr><td>{x["nome"]}</td><td>{x["inst"]}</td><td>{anos(x)}</td><td>{mil(x["n"])}</td></tr>' for x in res["provas"])
    return {
        "total": mil(res["total"]), "marketing": res["marketing"], "provas": lista_provas(res),
        "tabela": f'\n{linhas}\n<tr class="tot"><td><b>Total</b></td><td></td><td></td><td><b>{mil(res["total"])}</b></td></tr>\n',
    }

def trocar_blocos(txt, b):
    for k, v in b.items():
        txt = re.sub(r"(<!--resumo:%s-->).*?(<!--/resumo:%s-->)" % (k, k), lambda m: m.group(1) + v + m.group(2), txt, flags=re.S)
    return txt

def main():
    res = contar()
    json.dump(res, open(f"{R}/questoes/resumo.json", "w"), ensure_ascii=False, indent=1)
    b = blocos(res)
    mk = res["marketing"]; mkM = mk[0].upper() + mk[1:]
    curta = lista_provas(res)
    metas = {
        "banco-de-questoes.html": f"{mkM} questões oficiais com gabarito: {curta}. Filtros por matéria, assunto e ano, caderno de erros e resolução comentada.",
        "index.html": f"Papiro: organizador de estudos com {mk} questões oficiais com gabarito ({curta}), plano semanal, pomodoro, simulados, revisões e estatísticas.",
    }
    for arq in ["index.html", "banco-de-questoes.html", "sobre.html"] + sorted(glob.glob(f"{R}/guias/*.html")):
        p = arq if os.path.isabs(arq) else f"{R}/{arq}"
        t0 = open(p).read(); t = trocar_blocos(t0, b)
        nome = os.path.relpath(p, R)
        if nome in metas:
            m = metas[nome].replace('"', "&quot;")
            t = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda x: x.group(1) + m + x.group(2), t, count=1)
            t = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda x: x.group(1) + m + x.group(2), t, count=1)
        # constante do app (index.html): o texto de marketing usado nas telas
        t = re.sub(r'const BANCO_MKT="[^"]*";', f'const BANCO_MKT="{mk}";', t)
        if t != t0: open(p, "w").write(t); print("atualizado:", nome)
    print(f'total {res["totalTxt"]} ({mk}) em {len(res["provas"])} provas')

if __name__ == "__main__":
    main()
