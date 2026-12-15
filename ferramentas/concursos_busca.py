"""Busca os concursos abertos e previstos no PCI Concursos e grava concursos/proximos.json (lido pelo Início do app).
Roda sozinho todo dia pelo GitHub (.github/workflows/concursos.yml); à mão: python3 ferramentas/concursos_busca.py
Só lê as listas públicas (concursos nacionais e a lista geral); não usa login e não manda nenhum dado de aluno."""
import re, json, os, html, urllib.request, datetime
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTES = ["https://www.pciconcursos.com.br/concursos/nacional/", "https://www.pciconcursos.com.br/concursos/"]
UA = {"User-Agent": "Mozilla/5.0 (compatible; PapiroBot/1.0; lista publica de concursos)"}
# palavras do nome do órgão -> concurso do Papiro (para destacar o que interessa a cada aluno)
TAGS = [("bb", r"banco do brasil"), ("caixa", r"caixa econ"), ("pf", r"pol[ií]cia federal|\bPF\b"), ("prf", r"rodovi[aá]ria federal|\bPRF\b"), ("inss", r"\bINSS\b|seguro social"),
        ("militar", r"ex[eé]rcito|marinha|aeron[aá]utica|for[cç]a a[eé]rea|\bEEAR\b|\bAFA\b|\bESA\b|\bEsPCEx\b|\bAMAN\b|militar|corpo de bombeiros|\bPM\b"),
        ("policia", r"pol[ií]cia|\bPM\b|\bPC\b|penal|guarda"), ("tribunal", r"tribunal|\bTRT\b|\bTRE\b|\bTJ\b|\bTRF\b|minist[eé]rio p[uú]blico|defensoria|\bMP\b"),
        ("saude", r"sa[uú]de|hospital|\bSUS\b|enfermag"), ("educacao", r"universidade|instituto federal|\bIF\b|educa[cç][aã]o|escola|professor|\bUF[A-Z]{1,3}\b"), ("prefeitura", r"prefeitura|c[aâ]mara municipal|munic[ií]pio")]


def baixa(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read().decode("utf-8", "ignore")


def txt(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def parse(pagina):
    out = []
    for m in re.finditer(r'<div class="na"[^>]*data-url="([^"]+)"[^>]*>(.*?)(?=<div class="na"|<div class="clear"></div>\s*<div class="(?:ad|pg)|$)', pagina, re.S):
        url, corpo = m.group(1), m.group(2)
        o = re.search(r'<div class="ca">\s*<a [^>]*>(.*?)</a>', corpo, re.S)
        cd = re.search(r'<div class="cd">(.*?)</div>', corpo, re.S)
        ce = re.search(r'<div class="ce">(.*?)</div>', corpo, re.S)
        if not (o and ce): continue
        org = txt(o.group(1)); info = cd.group(1) if cd else ""
        vagas = re.search(r"(\d[\d.]*)\s+vagas?", txt(info)); sal = re.search(r"R\$\s*([\d.]+,\d{2})", txt(info))
        partes = [txt(x) for x in re.split(r"<br\s*/?>|</span>", info) if txt(x)]
        d = re.search(r"(\d{2})/(\d{2})/(\d{4})", txt(ce.group(1)))
        rotulo = txt(ce.group(1))
        fim = None
        if d: fim = f"{d.group(3)}-{d.group(2)}-{d.group(1)}"
        out.append(dict(org=org, url=url, vagas=int(vagas.group(1).replace(".", "")) if vagas else None, salario=sal.group(1) if sal else None,
                        cargos=partes[1] if len(partes) > 1 else "", nivel=partes[2] if len(partes) > 2 else "", ate=fim, situacao=re.sub(r"\s*\d{2}/\d{2}/\d{4}", "", rotulo).strip()))
    return out


def main():
    hoje = datetime.date.today().isoformat(); vistos = {}; erros = []
    for f in FONTES:
        try:
            for it in parse(baixa(f)): vistos.setdefault(it["url"], it)
        except Exception as e:
            erros.append(f"{f}: {e}")
    itens = []
    for it in vistos.values():
        if it["ate"] and it["ate"] < hoje: continue            # prazo já passou
        it["tags"] = [t for t, rx in TAGS if re.search(rx, it["org"], re.I)]
        itens.append(it)
    itens.sort(key=lambda x: (x["ate"] or "9999", -(x["vagas"] or 0)))
    os.makedirs(os.path.join(R, "concursos"), exist_ok=True)
    dst = os.path.join(R, "concursos", "proximos.json")
    # se a busca falhar por completo, mantém o arquivo anterior (o app continua mostrando o último que deu certo)
    if not itens and os.path.exists(dst):
        print("nenhum item novo; mantendo o arquivo anterior", erros); return
    json.dump(dict(atualizado=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), fonte="PCI Concursos (pciconcursos.com.br)", itens=itens[:400]), open(dst, "w"), ensure_ascii=False, separators=(",", ":"))
    print(len(itens), "concursos;", "erros:", erros or "nenhum")


if __name__ == "__main__":
    main()
