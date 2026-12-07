"""Gera questoes/amostra.json para a página /amostra (10 questões grátis, sem login).
Tira do banco do ENEM só questões completas em texto (sem figura nem imagem), de 2015 a 2023, com dificuldade TRI
conhecida (1 fácil, 2 média, 3 difícil), de tamanho razoável; até 12 por área e nível. A página sorteia 10 delas.
Uso: python3 ferramentas/amostra.py"""
import json, os, random
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AREAS = {"matematica": "Matemática", "natureza": "Ciências da Natureza", "humanas": "Ciências Humanas", "linguagens": "Linguagens"}
random.seed(42)
out = []
for a, nome in AREAS.items():
    qs = [q for q in json.load(open(f"{R}/questoes/enem-{a}.json"))
          if 2015 <= q["ano"] <= 2023 and q.get("d") in (1, 2, 3) and not q.get("f") and "![" not in (q.get("c") or "") + (q.get("i") or "")
          and not q.get("lg") and 120 <= len(q.get("c") or "") + len(q.get("i") or "") <= 1300
          and all(isinstance(x, list) and x[0] and not x[1] for x in q["a"]) and len(q["a"]) == 5]
    for d in (1, 2, 3):
        grupo = [q for q in qs if q["d"] == d]; random.shuffle(grupo)
        for q in grupo[:12]:
            out.append({"id": q["id"], "ano": q["ano"], "n": q["n"], "area": a, "areaNome": nome, "m": q["m"], "t": q.get("t", ""), "d": d,
                        "c": q["c"], "i": q.get("i", ""), "a": [x[0] for x in q["a"]], "r": q["r"], "exp": q.get("exp", ""), "rv": q.get("rv", "")})
json.dump(out, open(f"{R}/questoes/amostra.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out), "questões no conjunto da amostra")
