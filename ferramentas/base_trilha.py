"""Monta o banco de BASE de cada lição das trilhas (missoes/<id>/base.json).

Nas guias de base, o treino não usa a prova-alvo (difícil e com assuntos de outras etapas): usa questões oficiais
de acervos públicos do mesmo assunto, em níveis crescentes:
  nível 1 (fundamento): ENCCEJA (INEP)
  nível 2 (base):       ENEM fácil (TRI), EPCAR, Colégio Naval, ESA, EEAR
  nível 3 (ponte):      ENEM médio (TRI), EsPCEx, PAS, PISM, AFA, EFOMM
A prova-alvo da missão fica sempre de fora. Rodar de novo quando entrar prova nova no banco:
  python3 ferramentas/base_trilha.py
"""
import json, os, glob, random
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AREA = {"mat": "matematica", "fis": "natureza", "qui": "natureza", "bio": "natureza", "his": "humanas", "geo": "humanas", "fil": "humanas",
        "soc": "humanas", "por": "linguagens", "lit": "linguagens", "art": "linguagens", "edf": "linguagens", "tic": "linguagens", "ing": "linguagens", "esp": "linguagens"}
ALVO = {"en": {"en"}, "enem": {"enem"}, "pism1": {"pism"}, "efomm": {"efomm"}}
POR_NIVEL = 14          # questões guardadas por nível em cada lição
CAMPOS = ("id", "p", "ano", "n", "m", "t", "c", "i", "a", "r", "d", "nv", "mo", "et", "banca", "dia")

def nivel(q):
    p, d = q.get("p"), q.get("d") or 0
    if p == "encceja": return 1
    if p == "enem": return 2 if d == 1 else 3 if d == 2 else None
    if p in ("epcar", "cn", "esa", "eear"): return 2
    if p in ("espcex", "pas", "pism", "afa", "efomm"): return 3
    return None

banco = {}
for f in glob.glob(os.path.join(R, "questoes", "*-*.json")):
    nome = os.path.basename(f)
    if nome.startswith(("indice", "catalogo", "resumo", "amostra", "outras")): continue
    try: d = json.load(open(f))
    except Exception: continue
    if not isinstance(d, list): continue
    for q in d:
        if not isinstance(q.get("r"), int) or not q.get("t") or not q.get("m"): continue
        if q.get("ce") or len(q.get("a") or []) < 4: continue          # itens de certo/errado (PAS) não entram
        if q.get("p") == "pism" and q.get("mo") not in (None, "I", "II", "III"): continue
        nv = nivel(q)
        if nv: banco.setdefault((q["m"], q["t"]), []).append((nv, q))

def enxuto(q, nv):
    o = {k: q[k] for k in CAMPOS if k in q}; o["lv"] = nv; return o

for mis in ("en", "enem", "pism1", "efomm"):
    tr = json.load(open(os.path.join(R, "missoes", mis, "trilha.json")))
    out, falta = {}, []
    for g in tr["guias"]:
        if not g.get("base"): continue
        for u in g["unidades"]:
            for e in u["etapas"]:
                if e.get("tipo") != "licao": continue
                ms = e["m"] if isinstance(e["m"], list) else [e["m"]]
                pool = {1: [], 2: [], 3: []}; vistos = set()
                for m in ms:
                    for t in e.get("t", []):
                        for nv, q in banco.get((m, t), []):
                            if q.get("p") in ALVO[mis] or q["id"] in vistos: continue
                            vistos.add(q["id"]); pool[nv].append(q)
                rnd = random.Random(e["id"] + mis)
                niv = {}
                for nv in (1, 2, 3):
                    l = pool[nv][:]; rnd.shuffle(l); niv[str(nv)] = [enxuto(q, nv) for q in l[:POR_NIVEL]]
                tot = sum(len(v) for v in niv.values())
                if tot < 5: falta.append(f'{g["id"]}/{e["id"]} {e["titulo"]} ({tot})')
                out[e["id"]] = niv
    json.dump({"geradoPor": "ferramentas/base_trilha.py", "niveis": {"1": "Fundamento (ENCCEJA)", "2": "Base", "3": "Ponte"}, "licoes": out},
              open(os.path.join(R, "missoes", mis, "base.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    tam = os.path.getsize(os.path.join(R, "missoes", mis, "base.json")) // 1024
    cont = [sum(len(v[k]) for v in out.values()) for k in ("1", "2", "3")]
    print(f"{mis}: {len(out)} lições · nível 1/2/3 = {cont} · {tam} KB · com menos de 5: {len(falta)}")
    for x in falta: print("   ", x)
