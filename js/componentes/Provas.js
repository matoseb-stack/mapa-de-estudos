/* Provas — pesquise qualquer prova e veja tudo sobre ela num lugar só:
   - Resumo: como é a prova e o conteúdo do edital (catálogo questoes/catalogo-provas.json);
   - O que mais cai: raio-x calculado das questões do banco, por matéria e assunto (provas/<id>/raiox.json);
   - Provas antigas: um item por ano, com PDFs, simulado com cronômetro e treino das questões daquele ano (provas/<id>/provas.json);
   - Insights: o que o edital e os preparatórios destacam (provas/<id>/insights.json, só nas provas que têm);
   - Revisão: cruza o raio-x com o seu desempenho no banco.
   Os dados do raio-x e das provas antigas são gerados por ferramentas/provas_dados.py.
   Integração: LAComp.Provas.render(container, app) e LAComp.Provas.sair(). */
(function () {
  "use strict";
  let APP = null, CONT = null;
  const ST = { q: "", grupo: "", aberta: null, aba: "resumo", mat: null, tudo: false, cat: null, idx: null, dados: {}, sims: null, todosRx: null, tok: 0 };
  const esc = s => APP.esc(s);
  const norm = s => String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
  const COR = { por: "#2f80ed", lit: "#9b51e0", mat: "#e5484d", fis: "#f2994a", qui: "#27ae60", bio: "#219653", his: "#a0522d", geo: "#00a3a3", fil: "#6d4c41", soc: "#d81b60", art: "#8e24aa", edf: "#43a047", tic: "#546e7a", ing: "#1565c0", esp: "#c62828" };
  const GRUPOS = [["", "Todas"], ["vest", "Vestibulares"], ["mil", "Militares"], ["conc", "Concursos"], ["dir", "Direito"], ["idi", "Idiomas"], ["out", "Outras"]];
  const grupoDe = p => ({ Vestibular: "vest", Seriado: "vest", Militar: "mil", Concurso: "conc", Direito: "dir", Idioma: "idi" })[p.tipo] || "out";
  const ICONE = { vest: "🎓", mil: "🎖️", conc: "🏛️", dir: "⚖️", idi: "🌐", out: "📘" };
  // nome do simulado (simulados/indice.json → campo "prova") de cada prova que tem simulado com cronômetro
  const SIM = { enem: "ENEM", en: "Escola Naval", efomm: "EFOMM", pism1: "PISM UFJF" };
  const fmtN = n => Number(n).toLocaleString("pt-BR");

  async function json(u) { const r = await fetch(u); if (!r.ok) throw new Error(r.status); return r.json(); }
  async function base() {
    if (ST.cat) return;
    const [c, i, f] = await Promise.all([json("questoes/catalogo-provas.json"), json("provas/indice.json"), json("provas/img/creditos.json").catch(() => ({}))]);
    ST.fotos = f || {}; ST.cat = c.provas; ST.conferido = c.conferido; ST.idx = Object.fromEntries(i.map(x => [x.id, x]));
  }
  async function dadosDe(id) {
    if (ST.dados[id]) return ST.dados[id];
    const b = ST.idx[id]; if (!b) return (ST.dados[id] = {});
    const [raiox, provas, insights] = await Promise.all([json(`provas/${id}/raiox.json`), json(`provas/${id}/provas.json`), b.insights ? json(`provas/${id}/insights.json`).catch(() => null) : null]);
    return (ST.dados[id] = { raiox, provas, insights });
  }
  async function simulados() {
    if (ST.sims) return ST.sims;
    try { ST.sims = await json("simulados/indice.json"); } catch (e) { ST.sims = []; }
    return ST.sims;
  }
  const simDe = (id, ano) => (ST.sims || []).find(s => s.id === `${id}-${ano}`);
  function abrirBanco(id, extra) { const b = ST.idx[id]; APP.irBanco(Object.assign({ prova: b.banco }, b.filtro, extra || {})); }
  function irSimulados(id) { const n = SIM[id]; if (window.LAComp && LAComp.Simulados && LAComp.Simulados.filtrar) LAComp.Simulados.filtrar(n || ""); APP.irSimulados(); }

  /* ---------- lista e busca ---------- */
  function ordenar(l) { return l.slice().sort((a, b) => (!!ST.idx[b.id] - !!ST.idx[a.id]) || ((ST.idx[b.id] || {}).n || 0) - ((ST.idx[a.id] || {}).n || 0) || a.nome.localeCompare(b.nome, "pt-BR")); }
  function foto(p) { const f = (ST.fotos || {})[p.id]; return f ? (APP.base || "") + f.arq : ""; }
  function cartao(p) {
    const b = ST.idx[p.id], g = grupoDe(p), im = foto(p);
    return `<button type="button" class="pr-cartao pr-${g}" data-prova="${esc(p.id)}">
      <span class="pr-capa ${im ? "" : "sem"}" aria-hidden="true">${im ? `<img src="${esc(im)}" alt="" loading="lazy" decoding="async" width="480" height="270">` : `<i>${ICONE[g]}</i>`}</span>
      <span class="pr-txt"><b>${esc(p.nome)}</b><small>${esc(p.org || "")}${p.tipo ? " · " + esc(p.tipo) : ""}</small>
      ${b ? `<span class="pr-meta">${fmtN(b.n)} questões · ${b.anos[0] === b.anos[1] ? b.anos[0] : b.anos[0] + "–" + b.anos[1]}</span>` : `<span class="pr-meta pr-so">${p.cai ? (p.cai.aba && p.cai.aba !== "O que mais cai" ? p.cai.aba + " e edital" : "Temas que mais caem e edital") : p.so_provas ? "Como ingressar" : "Só o resumo do edital"}</span>`}</span></button>`;
  }
  function casa(p, toks) { const alvo = " " + norm([p.nome, p.org, p.tipo].concat(p.al || []).join(" ")); return toks.every(t => alvo.includes(" " + t) || (t.length > 3 && alvo.includes(t))); }
  function analisa(q) {
    const t = norm(q).split(/[\s,;]+/).filter(Boolean), anos = t.filter(x => /^(19|20)\d{2}$/.test(x)), txt = t.filter(x => !anos.includes(x));
    return { anos, txt };
  }
  function resultados() {
    const { anos, txt } = analisa(ST.q);
    let lista = ST.cat.filter(p => (!ST.grupo || grupoDe(p) === ST.grupo) && (!txt.length || casa(p, txt)));
    lista = ordenar(lista);
    const pagina = !txt.length && !ST.grupo;   // só a lista completa é paginada: poucos cartões na tela por vez deixam o celular leve
    let html = "";
    if (anos.length && lista.length) {
      const linhas = [];
      lista.forEach(p => { const b = ST.idx[p.id]; if (b) anos.forEach(a => { if (+a >= b.anos[0] && +a <= b.anos[1]) linhas.push([p, b, +a]); }); });
      if (linhas.length) html += `<div class="stack sm"><div class="pr-sec">Provas antigas</div><div class="pr-anos">${linhas.map(([p, b, a]) => `<div class="pr-ano"><span class="pr-ano-t"><b>${esc(b.curto)} ${a}</b><small>${esc(p.nome)}</small></span>
        <span class="row" style="gap:6px"><button class="btn sm" type="button" data-ver="${p.id}|${a}">Ver prova</button><button class="btn sm primary" type="button" data-treino="${p.id}|${a}">Treinar ${a}</button></span></div>`).join("")}</div></div>`;
    }
    if (lista.length) html += `<div class="stack sm">${txt.length || ST.grupo ? `<div class="pr-sec">Provas · ${lista.length}</div>` : ""}<div class="pr-grade">${(pagina ? lista.slice(0, ST.n || 12) : lista).map(cartao).join("")}</div>${pagina && lista.length > (ST.n || 12) ? `<div class="pr-mais"><button class="btn" type="button" id="pr-mais">Mostrar mais provas (${lista.length - (ST.n || 12)})</button></div>` : ""}</div>`;
    else if (!anos.length || !txt.length) html += `<div class="card pr-vazio"><b>Nenhuma prova com esse nome.</b><span class="small muted">Tente só uma parte do nome (por exemplo “naval”, “inss” ou “oab”). Se for um assunto, ele aparece logo abaixo.</span></div>`;
    if (txt.join("").length >= 3) html += `<div class="stack sm" id="pr-ass"></div>`;
    return html;
  }
  async function assuntos() {
    const alvo = CONT.querySelector("#pr-ass"); if (!alvo) return;
    const tok = ++ST.tok, { txt } = analisa(ST.q);
    if (!ST.todosRx) { try { ST.todosRx = await Promise.all(Object.keys(ST.idx).map(async id => [id, (await dadosDe(id)).raiox])); } catch (e) { return; } }
    if (tok !== ST.tok || !alvo.isConnected) return;
    const mapa = new Map();
    ST.todosRx.forEach(([id, R]) => R && R.materias.forEach(m => m.topicos.forEach(t => {
      if (/^outros temas$/i.test(t.t) || !txt.every(x => norm(t.t).includes(x))) return;
      const k = norm(t.t), o = mapa.get(k) || { t: t.t, m: m.m, nome: m.nome, onde: [], tot: 0 };
      o.onde.push({ id, n: t.n }); o.tot += t.n; mapa.set(k, o);
    })));
    const itens = [...mapa.values()].sort((a, b) => b.tot - a.tot).slice(0, 8);
    alvo.innerHTML = itens.length ? `<div class="pr-sec">Assuntos</div><div class="pr-assuntos">${itens.map(o => `<div class="card stack sm pr-ass"><div><b>${esc(o.t)}</b><div class="small" style="color:${COR[o.m] || "var(--muted)"}">${esc(o.nome)}</div></div>
      <div class="row" style="gap:6px;flex-wrap:wrap">${o.onde.sort((a, b) => b.n - a.n).map(x => `<button type="button" class="qb-chip" data-ass='${esc(JSON.stringify([x.id, o.m, o.t]))}'>${esc(ST.idx[x.id].curto)} · ${x.n}</button>`).join("")}</div></div>`).join("")}</div>` : "";
    alvo.querySelectorAll("[data-ass]").forEach(b => b.onclick = () => { const [id, m, t] = JSON.parse(b.dataset.ass); abrirBanco(id, { m, t }); });
  }
  function ligarResultados() {
    const r = CONT.querySelector("#pr-res");
    r.querySelectorAll("[data-prova]").forEach(b => b.onclick = () => abrir(b.dataset.prova));
    const mais = r.querySelector("#pr-mais"); if (mais) mais.onclick = () => { ST.n = (ST.n || 12) + 12; r.innerHTML = resultados(); ligarResultados(); };
    r.querySelectorAll("[data-ver]").forEach(b => b.onclick = () => { const [id] = b.dataset.ver.split("|"); ST.aba = "provas"; abrir(id, "provas"); });
    r.querySelectorAll("[data-treino]").forEach(b => b.onclick = () => { const [id, a] = b.dataset.treino.split("|"); abrirBanco(id, { ano: a }); });
    assuntos();
  }
  async function lista() {
    ST.aberta = null;
    CONT.innerHTML = `<div class="page pr-page">${APP.pageHead("Provas", "Pesquise uma prova para ver o que mais cai, as provas antigas, os insights e as questões.")}
      <div class="pr-busca">${APP.ico("search")}<input id="pr-q" type="search" inputmode="search" autocomplete="off" placeholder="Prova, ano ou assunto: EFOMM, ENEM 2019, logaritmos…" value="${esc(ST.q)}" aria-label="Buscar prova"></div>
      <div class="pr-chips" role="tablist">${GRUPOS.map(([k, n]) => `<button type="button" role="tab" class="qb-chip ${ST.grupo === k ? "on" : ""}" data-g="${k}">${n}</button>`).join("")}</div>
      <div id="pr-res"><div class="card row muted"><span class="spinner"></span>Carregando as provas…</div></div></div>`;
    try { await base(); await simulados(); } catch (e) { CONT.querySelector("#pr-res").innerHTML = `<div class="card"><b>Não foi possível carregar as provas.</b> <span class="small muted">Confira a internet e tente de novo.</span></div>`; return; }
    if (ST.aberta || !CONT.querySelector("#pr-res")) return;
    const res = () => { CONT.querySelector("#pr-res").innerHTML = resultados(); ligarResultados(); };
    res();
    const inp = CONT.querySelector("#pr-q"); let t = null;
    inp.oninput = () => { clearTimeout(t); t = setTimeout(() => { ST.q = inp.value; res(); }, 160); };
    CONT.querySelectorAll("[data-g]").forEach(b => b.onclick = () => { ST.grupo = b.dataset.g; CONT.querySelectorAll("[data-g]").forEach(x => x.classList.toggle("on", x === b)); res(); });
  }

  /* ---------- uma prova ---------- */
  const ABAS = [["resumo", "Resumo"], ["raiox", "O que mais cai"], ["provas", "Provas antigas"], ["insights", "Insights"], ["revisao", "Para você"], ["banco", "Questões"]];
  async function abrir(id, aba) {
    await base().catch(() => { });
    const p = ST.cat && ST.cat.find(x => x.id === id); if (!p) return lista();
    if (ST.aberta !== id) { ST.mat = null; ST.tudo = false; ST.aba = "resumo"; }
    if (aba) ST.aba = aba;
    ST.aberta = id; const b = ST.idx[id];
    const abas = ABAS.filter(([k]) => b ? (k !== "insights" || b.insights) : (k === "resumo" || (k === "raiox" && p.cai) || (k === "provas" && p.antigas))).map(([k, n]) => (!b && k === "raiox" && p.cai.aba) ? [k, p.cai.aba] : [k, n]);
    if (!abas.some(([k]) => k === ST.aba)) ST.aba = "resumo";
    CONT.innerHTML = `<div class="page pr-page">
      <button class="btn ghost sm pr-voltar" type="button" id="pr-voltar">← Provas</button>
      <header class="pr-topo pr-${grupoDe(p)} ${foto(p) ? "com-foto" : ""} ${foto(p) && /Marca de seu titular/.test((ST.fotos[p.id] || {}).credito || "") ? "capa-logo" : ""}">${foto(p) ? `<img class="pr-topo-img" src="${esc(foto(p))}" alt="" decoding="async">` : `<span class="pr-ic pr-ic-g" aria-hidden="true">${ICONE[grupoDe(p)]}</span>`}
        <div class="pr-topo-t" style="min-width:0"><h1>${esc(p.nome)}</h1><p class="muted">${esc(p.org || "")}${p.tipo ? " · " + esc(p.tipo) : ""}${b ? ` · ${fmtN(b.n)} questões no banco` : ""}</p></div></header>
      ${foto(p) ? `<p class="pr-credito small muted">${esc(ST.fotos[p.id].credito)}</p>` : ""}
      <div class="pr-acoes">${b ? `<button class="btn primary" type="button" id="pr-treinar">Treinar questões</button>` : ""}<span id="pr-sim"></span>${p.fonte ? `<a class="btn" href="${esc(p.fonte)}" target="_blank" rel="noopener">${p.so_provas ? "Site oficial" : "Edital oficial"} ↗</a>` : ""}</div>
      <div class="pr-abas" role="tablist">${abas.map(([k, n]) => `<button type="button" role="tab" class="pr-aba ${ST.aba === k ? "on" : ""}" data-aba="${k}" aria-selected="${ST.aba === k}">${n}</button>`).join("")}</div>
      <div id="pr-corpo"><div class="card row muted"><span class="spinner"></span>Carregando…</div></div></div>`;
    CONT.querySelector("#pr-voltar").onclick = () => { ST.aberta = null; lista(); };
    const tr = CONT.querySelector("#pr-treinar"); if (tr) tr.onclick = () => abrirBanco(id);
    CONT.querySelectorAll("[data-aba]").forEach(x => x.onclick = () => { ST.aba = x.dataset.aba; CONT.querySelectorAll("[data-aba]").forEach(y => { y.classList.toggle("on", y === x); y.setAttribute("aria-selected", y === x); }); corpo(); });
    if (SIM[id]) simulados().then(() => { const s = CONT.querySelector("#pr-sim"); if (s && ST.aberta === id && (ST.sims || []).some(x => x.prova === SIM[id])) { s.innerHTML = `<button class="btn" type="button" id="pr-simb">Fazer simulado</button>`; s.firstChild.onclick = () => irSimulados(id); } });
    if (b) { try { await dadosDe(id); } catch (e) { CONT.querySelector("#pr-corpo").innerHTML = `<div class="card"><b>Não foi possível carregar esta prova.</b> <span class="small muted">Confira a internet e tente de novo.</span></div>`; return; } }
    corpo();
  }
  const barra = (p, cor) => `<span class="rx-barra"><span style="width:${Math.max(2, Math.min(100, p))}%;background:${cor}"></span></span>`;
  function corpo() {
    const c = CONT.querySelector("#pr-corpo"); if (!c) return; const id = ST.aberta, b = ST.idx[id], p = ST.cat.find(x => x.id === id), D = ST.dados[id] || {};
    if (ST.aba === "resumo") c.innerHTML = resumo(p, b, D);
    else if (ST.aba === "raiox") c.innerHTML = (!b && p.cai) ? cai(p) : raiox(D.raiox);
    else if (ST.aba === "provas") c.innerHTML = provas(id, b, D.provas || []);
    else if (ST.aba === "insights") c.innerHTML = insights(D.insights);
    else if (ST.aba === "revisao") { revisao(c, id, b, D.raiox); return; }
    else c.innerHTML = banco(id, b, D.raiox);
    c.querySelectorAll("[data-treinar]").forEach(x => x.onclick = () => { const [m, t, ano] = JSON.parse(x.dataset.treinar); abrirBanco(id, { m: m || "", t: t || "", ano: ano || "" }); });
    c.querySelectorAll("[data-rx-m]").forEach(x => x.onclick = () => { ST.mat = x.dataset.rxM; ST.tudo = false; corpo(); });
    c.querySelectorAll("[data-bt-mais]").forEach(x => x.onclick = () => { ST.tudo = true; corpo(); });
    c.querySelectorAll("[data-sim]").forEach(x => x.onclick = () => irSimulados(id));
    c.querySelectorAll("[data-abrir-prova]").forEach(x => x.onclick = () => { ST.aba = "resumo"; abrir(x.dataset.abrirProva); window.scrollTo(0, 0); });
    c.querySelectorAll("[data-ir-aba]").forEach(x => x.onclick = () => { ST.aba = x.dataset.irAba; CONT.querySelectorAll("[data-aba]").forEach(y => { y.classList.toggle("on", y.dataset.aba === ST.aba); y.setAttribute("aria-selected", y.dataset.aba === ST.aba); }); corpo(); });
  }

  function resumo(p, b, D) {
    const mats = p.m || [];
    return `<div class="stack">
      <div class="card stack"><h2>Como é a prova</h2><p>${esc(p.est || "Veja abaixo as matérias e os assuntos cobrados no edital.")}</p>
        ${p.fonte ? (p.so_provas ? `<p class="small muted">Informações do site oficial (${esc(ST.conferido || "")}). <a href="${esc(p.fonte)}" target="_blank" rel="noopener">Abrir o site ↗</a></p>` : `<p class="small muted">Conteúdo conferido com o edital oficial${ST.conferido ? ` (${esc(ST.conferido)})` : ""}. <a href="${esc(p.fonte)}" target="_blank" rel="noopener">Abrir o edital ↗</a></p>`) : ""}</div>
      ${b ? `<div class="card stack"><h2>No Papiro</h2><p>${fmtN(b.n)} questões oficiais de ${b.anos[0] === b.anos[1] ? b.anos[0] : `${b.anos[0]} a ${b.anos[1]}`}, todas com gabarito. Veja o que mais cai, as provas antigas e treine por assunto.</p>
        <div class="row" style="gap:8px;flex-wrap:wrap"><button class="btn" type="button" data-ir-aba="raiox">O que mais cai</button><button class="btn" type="button" data-ir-aba="provas">Provas antigas</button>${D.insights ? `<button class="btn" type="button" data-ir-aba="insights">Insights</button>` : ""}</div></div>`
        : `<div class="card stack"><h2>Questões desta prova</h2><p class="small muted">Ainda não temos as questões desta prova no banco. O conteúdo do edital está logo abaixo, e as provas parecidas que já temos podem ajudar na preparação.</p>
          ${p.cai ? `<div><button class="btn" type="button" data-ir-aba="raiox">${esc(p.cai.aba || "O que mais cai")}</button></div>` : ""}
          ${(p.ponte || []).length ? `<div class="row" style="gap:8px;flex-wrap:wrap">${p.ponte.map(([pid, txt]) => `<button class="btn" type="button" data-abrir-prova="${esc(pid)}">${esc(txt)}</button>`).join("")}</div>` : ""}</div>`}
      ${mats.length ? `<div class="card stack"><h2>Matérias e assuntos do edital</h2><div class="pr-edital">${mats.map(([nome, n, tops]) => `<details class="pr-mat"><summary><b>${esc(nome)}</b>${n ? `<span class="pr-q">${n} questões</span>` : ""}</summary><ul>${(tops || []).map(t => `<li>${esc(t)}</li>`).join("")}</ul></details>`).join("")}</div></div>` : ""}</div>`;
  }
  function cai(p) {
    const C = p.cai;
    return `<div class="stack">
      <div class="card stack"><h2>${esc(C.aba || "O que mais cai")}</h2><p class="small muted">${esc(C.nota)}</p></div>
      <div class="pr-cai">${C.materias.map(m => `<div class="card stack"><h3>${esc(m.nome)}</h3><ul class="pr-cai-l">${m.itens.map(t => `<li>${esc(t)}</li>`).join("")}</ul>${m.obs ? `<p class="small muted">${esc(m.obs)}</p>` : ""}</div>`).join("")}</div>
      <div class="card stack"><h3>Fontes</h3><ul class="small ins-fontes">${C.fontes.map(([n, u]) => `<li><a href="${esc(u)}" target="_blank" rel="noopener">${esc(n)}</a></li>`).join("")}</ul></div></div>`;
  }
  function raiox(R) {
    if (!R) return `<div class="card">Sem dados desta prova.</div>`;
    const nm = m => (R.materias.find(x => x.m === m) || {}).nome || m;
    const atual = ST.mat == null ? R.materias[0].m : ST.mat, sel = atual ? R.materias.filter(x => x.m === atual) : R.materias;
    return `<div class="stack">
      <div class="card stack"><h2>O que mais cai</h2><p class="small muted">${esc(R.desc)} Quanto maior a porcentagem, mais vezes o assunto apareceu.</p></div>
      <div class="rx-dupla">
        <div class="card stack"><h3>🔥 Os que mais caem</h3>${R.mais.map((x, i) => `<div class="rx-linha"><span class="rx-n">${i + 1}</span><span class="rx-t"><b>${esc(x.t)}</b><small>${esc(nm(x.m))} · ${x.n} questões</small></span><span class="rx-p">${x.p}%</span></div>`).join("")}</div>
        <div class="card stack"><h3>🧊 Os que menos caem</h3>${R.menos.map(x => `<div class="rx-linha"><span class="rx-t"><b>${esc(x.t)}</b><small>${esc(nm(x.m))} · ${x.n} ${x.n === 1 ? "questão" : "questões"}</small></span><span class="rx-p">${x.p}%</span></div>`).join("")}</div>
      </div>
      ${R.areas ? `<div class="card stack"><h3>Peso de cada ${R.areas[0].a && /^dia/.test(R.areas[0].a) ? "dia" : "área"}</h3>${R.areas.map(x => `<div class="rx-linha"><span class="rx-t"><b>${esc(x.nome)}</b><small>${x.n} questões</small></span><span class="rx-p">${x.p}%</span></div>${barra(x.p * 1.4, "var(--accent)")}`).join("")}</div>` : ""}
      <div class="card stack"><h3>Peso de cada matéria</h3>${R.materias.map(x => `<div class="rx-linha"><span class="rx-t"><b>${esc(x.nome)}</b><small>${x.n} questões</small></span><span class="rx-p">${x.p}%</span></div>${barra(x.p * 2.4, COR[x.m] || "var(--accent)")}`).join("")}
        ${R.nota ? `<p class="small muted">${esc(R.nota)}</p>` : ""}</div>
      <div class="card stack"><h3>Dentro de cada matéria</h3>
        <div class="row" style="gap:6px;flex-wrap:wrap"><button type="button" class="qb-chip ${atual ? "" : "on"}" data-rx-m="">Todas</button>${R.materias.map(x => `<button type="button" class="qb-chip ${atual === x.m ? "on" : ""}" data-rx-m="${x.m}">${esc(x.nome)}</button>`).join("")}</div>
        ${sel.map(x => `<div class="rx-mat"><h4 style="color:${COR[x.m] || "inherit"}">${esc(x.nome)}</h4>
          ${x.topicos.map((t, i) => `<div class="rx-linha"><span class="rx-t"><b>${esc(t.t)}</b><small>${t.n} ${t.n === 1 ? "questão" : "questões"}${i === 0 ? " · o que mais cai" : ""}</small></span><span class="rx-p">${t.p}%</span><button class="btn sm" type="button" data-treinar='${esc(JSON.stringify([x.m, t.t, ""]))}'>Treinar</button></div>`).join("")}</div>`).join("")}
      </div></div>`;
  }
  function fontesAntigas(id) {
    const p = ST.cat.find(x => x.id === id), L = (p && p.antigas) || [];
    return L.length ? `<div class="card stack"><h3>Onde achar as provas</h3><div class="stack sm">${L.map(([n, u, o]) => `<a class="pr-fonte" href="${esc(u)}" target="_blank" rel="noopener"><b>${esc(n)}</b>${o ? `<small>${esc(o)}</small>` : ""}</a>`).join("")}</div><p class="small muted">Os arquivos ficam nesses sites; aqui o Papiro só indica o caminho.</p></div>` : "";
  }
  function provas(id, b, lista) {
    if (!b) return `<div class="stack"><div class="card stack"><h2>Provas antigas</h2><p class="small muted">Ainda não temos as questões desta prova dentro do Papiro, mas estes são os melhores lugares para achar as provas e os gabaritos dos anos anteriores.</p></div>${fontesAntigas(id)}</div>`;
    return `<div class="stack"><div class="card stack"><h2>Provas antigas</h2><p class="small muted">Treine as questões de cada ano já com o gabarito${lista.some(p => p.arq || p.link) ? ", ou abra a prova original" : ""}.</p></div>${fontesAntigas(id)}
      <div class="pr-anos-g">${lista.slice().reverse().map(p => { const s = SIM[id] && simDe(id, p.ano);
        return `<div class="card stack pr-ano-c"><div class="row" style="justify-content:space-between;align-items:center"><h3>${esc(b.curto)} ${p.ano}</h3>${p.n ? `<span class="pill">${p.n} questões</span>` : ""}</div>
          ${p.obs ? `<span class="small muted">${esc(p.obs)}</span>` : ""}
          <div class="row" style="gap:6px;flex-wrap:wrap">${(p.arq || []).map(([n, u]) => `<a class="btn sm" href="${/^https?:/.test(u) ? u : (APP.base || "") + u}" target="_blank" rel="noopener">📄 ${esc(n)}</a>`).join("")}${p.link ? `<a class="btn sm" href="${esc(p.link)}" target="_blank" rel="noopener">🔗 Prova original</a>` : ""}
          ${s ? `<button class="btn sm" type="button" data-sim>⏱ Simulado</button>` : ""}${p.n ? `<button class="btn sm primary" type="button" data-treinar='${esc(JSON.stringify(["", "", String(p.ano)]))}'>Treinar ${p.ano}</button>` : ""}</div></div>`; }).join("")}</div>
      </div>`;
  }
  function insights(I) {
    if (!I) return `<div class="card"><b>Insights em breve.</b></div>`;
    return `<div class="stack"><div class="card stack"><h2>💡 ${esc(I.titulo)}</h2><p class="small muted">Tirado do edital mais recente, das provas oficiais e do que os preparatórios destacam. Atualizado em ${esc(I.atualizado)}.</p></div>
      <div class="ins-lista">${I.itens.map(x => `<div class="card ins-item"><span class="ins-ic" aria-hidden="true">${esc(x.ic)}</span><div><h3>${esc(x.t)}</h3><p class="small">${esc(x.d)}</p></div></div>`).join("")}</div>
      <div class="card stack"><h3>Fontes</h3><ul class="small ins-fontes">${I.fontes.map(([n, u]) => `<li><a href="${esc(u)}" target="_blank" rel="noopener">${esc(n)}</a></li>`).join("")}</ul></div></div>`;
  }
  function banco(id, b, R) {
    const todos = []; R.materias.forEach(x => x.topicos.forEach(t => todos.push({ m: x.m, nome: x.nome, t: t.t, n: t.n })));
    todos.sort((a, c) => c.n - a.n);
    const fm = ST.mat || "", lista = todos.map((x, i) => Object.assign({ pos: i + 1 }, x)).filter(x => !fm || x.m === fm), LIM = 25, mostra = ST.tudo ? lista : lista.slice(0, LIM);
    return `<div class="stack"><div class="card stack"><h2>Questões ${esc(b.curto)}</h2><p class="small muted">${fmtN(R.total)} questões oficiais (${R.anos[0]} a ${R.anos[R.anos.length - 1]}). Escolha um assunto, do que mais cai para o que menos cai.</p>
        <div><button class="btn primary" type="button" data-treinar='${esc(JSON.stringify(["", ""]))}'>Treinar todas as questões</button></div></div>
      <div class="card stack"><div class="row" style="gap:6px;flex-wrap:wrap"><button type="button" class="qb-chip ${fm ? "" : "on"}" data-rx-m="">Todas</button>${R.materias.map(x => `<button type="button" class="qb-chip ${fm === x.m ? "on" : ""}" data-rx-m="${x.m}">${esc(x.nome)}</button>`).join("")}</div>
        ${mostra.map(x => `<div class="rx-linha"><span class="rx-n">${x.pos}</span><span class="rx-t"><b>${esc(x.t)}</b><small style="color:${COR[x.m] || "inherit"}">${esc(x.nome)}</small></span><span class="rx-p">${x.n}</span><button class="btn sm" type="button" data-treinar='${esc(JSON.stringify([x.m, x.t, ""]))}'>Treinar</button></div>`).join("")}
        ${lista.length > mostra.length ? `<button type="button" class="btn" data-bt-mais>Ver todos os ${lista.length} assuntos</button>` : ""}</div></div>`;
  }
  /* Revisão: cruza o peso de cada assunto no raio-x com o seu desempenho no banco (acertos e caderno de erros).
     prioridade = peso do assunto × chance de errar (erros + 1) / (feitas + 2) — assunto nunca treinado conta como 50%. */
  async function revisao(c, id, b, R) {
    c.innerHTML = `<div class="card row muted"><span class="spinner"></span>Cruzando o raio-x com as suas respostas…</div>`;
    const filtro = q => Object.entries(b.filtro || {}).every(([k, v]) => q[k] === v);
    let des = {};
    try { des = APP.desempenho ? await APP.desempenho(b.banco, filtro) : {}; } catch (e) { console.warn("revisão", e); }
    if (ST.aba !== "revisao" || !c.isConnected) return;
    const itens = [];
    R.materias.forEach(x => x.topicos.forEach(t => { if (/^outros temas$/i.test(t.t)) return; const d = des[x.m + "|" + t.t] || { f: 0, c: 0, p: 0 }, peso = t.n / R.total, erro = (d.f - d.c + 1) / (d.f + 2);
      itens.push({ m: x.m, nome: x.nome, t: t.t, peso, d, pri: peso * erro * (1 + Math.min(d.p, 5) * 0.15) }); }));
    itens.sort((a, z) => z.pri - a.pri);
    const feitas = Object.values(des).reduce((a, d) => a + d.f, 0), pend = Object.values(des).reduce((a, d) => a + d.p, 0), top = itens.slice(0, 12);
    const motivo = x => x.d.f ? `você acertou ${x.d.c} de ${x.d.f}` : "você ainda não treinou";
    c.innerHTML = `<div class="stack">
      <div class="card stack"><h2>Para você</h2><p class="small muted">Junta o que mais cai na prova com o que você mais erra no banco${feitas ? ` (${feitas} questões de ${esc(b.curto)} respondidas até agora)` : ""}. Os assuntos do topo são os que mais valem a pena revisar primeiro.</p>
        ${feitas < 20 ? `<p class="small">Você respondeu poucas questões de ${esc(b.curto)} até agora, então a lista ainda segue mais o peso da prova. Quanto mais você treina, mais ela fica do seu jeito.</p>` : ""}
        ${pend ? `<div><button class="btn primary sm" type="button" data-rv-erros>Corrigir os ${pend} erros pendentes</button></div>` : ""}</div>
      <div class="card stack">${top.map((x, i) => `<div class="rx-linha rv-linha"><span class="rx-n">${i + 1}</span><span class="rx-t"><b>${esc(x.t)}</b><small><span style="color:${COR[x.m] || "inherit"}">${esc(x.nome)}</span> · pesa ${(x.peso * 100).toFixed(1).replace(".", ",")}% da prova · ${motivo(x)}${x.d.p ? ` · ${x.d.p} no caderno de erros` : ""}</small></span>
        <span class="row" style="gap:6px">${x.d.p ? `<button class="btn sm" type="button" data-rv='${esc(JSON.stringify([x.m, x.t, "erradas"]))}'>Corrigir erros</button>` : ""}<button class="btn sm ${i < 3 ? "primary" : ""}" type="button" data-rv='${esc(JSON.stringify([x.m, x.t, ""]))}'>Treinar</button></span></div>`).join("")}</div></div>`;
    c.querySelectorAll("[data-rv]").forEach(x => x.onclick = () => { const [m, t, sit] = JSON.parse(x.dataset.rv); abrirBanco(id, { m, t, sit }); });
    const be = c.querySelector("[data-rv-erros]"); if (be) be.onclick = () => { APP.irCaderno ? APP.irCaderno(b.banco) : abrirBanco(id, { sit: "erradas" }); };
  }

  function render(cont, app) {
    APP = app; CONT = cont;
    if (window.__provaAbrir) { const a = window.__provaAbrir; window.__provaAbrir = null; ST.aberta = a.id; ST.aba = a.aba || "resumo"; ST.chegou = true; }
    if (!ST.chegou) ST.aberta = null;   // tocar em "Provas" sempre mostra a lista (a não ser que venha de um atalho)
    ST.fora = false; ST.chegou = false;
    if (ST.aberta) abrir(ST.aberta, ST.aba); else lista();
  }
  (window.LAComp = window.LAComp || {}).Provas = { render, sair() { ST.tok++; ST.fora = true; } };
})();
