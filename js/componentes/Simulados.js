/* Simulados — provas completas no formato oficial, com cronômetro e regra de não sair da aba.
   - Cada simulado fica em simulados/<id>.json (dias, textos de apoio, objetivas com gabarito e explicação, discursivas com resposta esperada).
   - Durante a prova: cronômetro regressivo; sair da aba (trocar de aba, minimizar, bloquear a tela, recarregar) ZERA a prova.
   - Ao entregar: objetivas corrigidas na hora; discursivas corrigidas pela IA (ou pela própria pessoa, comparando com a resposta esperada).
   Integração: LAComp.Simulados.render(container, app) e LAComp.Simulados.emProva(). */
(function () {
  "use strict";
  const L = "ABCDE";
  let APP = null, CONT = null, tique = null;
  const ST = { lista: null, cache: {}, prova: null, resultado: null, hist: null, aviso: "", filtro: "" };
  // ENEM: o 1º dia traz as 5 primeiras em inglês e em espanhol; o aluno escolhe uma língua e o dia fica só com ela
  const LINGUAS = [["ingles", "Inglês"], ["espanhol", "Espanhol"]];
  const diaDe = (s, dia, lg) => { const d = s && s.dias.find(x => x.dia === dia); if (!d || !d.lingua) return d;
    const l = lg || "ingles"; return Object.assign({}, d, { objetivas: d.objetivas.filter(q => !q.lg || q.lg === l), materias: d.materias.filter(m => m !== (l === "ingles" ? "esp" : "ing")), lg: l }); };
  const temDisc = d => (d.discursivas || []).length > 0;
  const rotuloSim = s => s.rotulo || `${s.prova} · Módulo ${s.modulo}`;
  const esc = s => APP.esc(s);
  const nomeMat = m => (APP.mat && APP.mat[m]) || m;
  const relogio = ms => { const s = Math.max(0, Math.round(ms / 1000)), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, x = s % 60; return `${h}:${String(m).padStart(2, "0")}:${String(x).padStart(2, "0")}`; };
  const minTxt = ms => { const m = Math.round(ms / 60000); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ""}`; };

  async function carregarLista() { if (ST.lista) return ST.lista; const r = await fetch("simulados/indice.json"); if (!r.ok) throw new Error(r.status); return (ST.lista = await r.json()); }
  async function carregarSim(id) { if (ST.cache[id]) return ST.cache[id]; const it = (await carregarLista()).find(x => x.id === id); const r = await fetch(it.arquivo); if (!r.ok) throw new Error(r.status); return (ST.cache[id] = await r.json()); }
  async function historico() { if (ST.hist) return ST.hist; let d = null; try { d = await APP.ler("simulados"); } catch (e) {} ST.hist = (d && Array.isArray(d.h)) ? d.h : []; return ST.hist; }
  function salvarHist() { APP.gravar("simulados", { h: ST.hist.slice(-30) }); }

  /* ---------- lista ---------- */
  async function telaLista() {
    CONT.innerHTML = `<div class="page sim-page">${APP.pageHead("Simulados", "Provas completas no formato oficial, com cronômetro. Faça como no dia da prova: sem sair da aba.")}<div class="card row muted"><span class="spinner"></span>Carregando simulados…</div></div>`;
    let lista, h;
    try { [lista, h] = await Promise.all([carregarLista(), historico()]); }
    catch (e) { CONT.querySelector(".card").outerHTML = `<div class="card stack"><b>Não foi possível carregar os simulados.</b><span class="small muted">Verifique sua conexão e tente de novo.</span></div>`; return; }
    if (!naTela()) return;
    const sims = await Promise.all(lista.map(x => carregarSim(x.id).catch(() => null)));
    const provas = [...new Set(lista.map(x => x.prova))];
    if (ST.filtro && !provas.includes(ST.filtro)) ST.filtro = "";
    CONT.innerHTML = `<div class="page sim-page">${APP.pageHead("Simulados", "Provas completas no formato oficial, com cronômetro. Faça como no dia da prova: sem sair da aba.")}
      ${ST.aviso ? `<div class="card sim-zerado" role="alert">⛔ <b>${esc(ST.aviso)}</b></div>` : ""}
      ${provas.length > 1 ? `<div class="sim-filtro" role="tablist" aria-label="Escolher a prova">${[["", "Todas"]].concat(provas.map(p => [p, p])).map(([k, n]) => `<button type="button" role="tab" class="sim-chip ${ST.filtro === k ? "on" : ""}" aria-selected="${ST.filtro === k}" data-sim-f="${esc(k)}">${esc(n)} <small>${k ? lista.filter(x => x.prova === k).length : lista.length}</small></button>`).join("")}</div>` : ""}
      ${sims.map((s, i) => ST.filtro && lista[i].prova !== ST.filtro ? "" : s ? cartaoSim(s, h) : `<div class="card">Não foi possível abrir ${esc(lista[i].nome)}.</div>`).join("")}
    </div>`;
    ST.aviso = "";
    CONT.querySelectorAll("[data-sim-f]").forEach(b => b.onclick = () => { ST.filtro = b.dataset.simF; telaLista(); });
    CONT.querySelectorAll("[data-sim-ir]").forEach(b => b.onclick = () => { const [id, d] = b.dataset.simIr.split("|"); confirmarInicio(id, +d); });
    CONT.querySelectorAll("[data-sim-ver]").forEach(b => b.onclick = () => { const t = ST.hist[+b.dataset.simVer]; if (t) verResultado(t); });
  }
  function cartaoSim(s, h) {
    const meus = h.map((t, i) => [t, i]).filter(([t]) => t.sim === s.id).reverse();
    return `<div class="card stack sim-card">
      <div class="row" style="justify-content:space-between;align-items:flex-start;gap:12px"><div style="min-width:0"><span class="eyebrow">${esc(rotuloSim(s))}</span><h2 style="margin:4px 0">${esc(s.nome)}</h2>
        <p class="small muted" style="margin:0">${esc(s.descricao)}</p></div><span class="sim-selo">📝</span></div>
      <div class="sim-dias">${s.dias.map(d0 => { const d = diaDe(s, d0.dia); return `<div class="sim-dia">
        <div><b>${d.dia}º dia</b> · ${d0.materias.map(nomeMat).join(", ")}</div>
        <div class="small muted">${temDisc(d) ? `${d.objetivas.length} objetivas (1 ponto cada) + ${d.discursivas.length} discursivas (5 pontos cada)` : `${d.objetivas.length} questões objetivas`} · ${minTxt(d.duracaoMin * 60000)}${d.obs ? ` · ${esc(d.obs)}` : ""}</div>
        <button class="btn primary" type="button" data-sim-ir="${s.id}|${d.dia}">${APP.ico("play")}Começar o ${d.dia}º dia</button></div>`; }).join("")}</div>
      <div class="small muted sim-regras">⏱️ O tempo é o da prova real. <b>Não saia da aba</b>: trocar de aba, minimizar o navegador, bloquear a tela ou recarregar a página zera o simulado.</div>
      ${meus.length ? `<div class="stack sm"><div class="eyebrow">Suas tentativas</div>${meus.slice(0, 8).map(([t, i]) => `<button type="button" class="li sim-tent" data-sim-ver="${i}">
        <div style="min-width:0;text-align:left"><b>${t.dia}º dia · ${t.nDisc ? `${fmtPts(t.total)} de ${t.max} pontos` : `${t.obj} de ${t.nObj} acertos`}</b><div class="small muted">${new Date(t.em).toLocaleDateString("pt-BR")} · objetivas ${t.obj}/${t.nObj} (${Math.round(t.obj / Math.max(1, t.nObj) * 100)}%)${t.nDisc ? ` · discursivas ${fmtPts(t.disc)}/${t.nDisc * 5}${t.discPend ? " (correção pendente)" : ""}` : ""} · ${minTxt(t.tempo)}</div></div><span class="small muted">Ver correção ›</span></button>`).join("")}</div>` : ""}
    </div>`;
  }
  // figuras da questão (gráficos, esquemas, mapas, obras de arte): com fonte e toque para ampliar
  // questões oficiais do banco: as imagens podem vir do site oficial (dentro do app)
  const srcDe = u => (/^questoes\//.test(u) && APP.base ? APP.base : "") + u;
  const figs = q => (q.img || []).map(f => `<figure class="sim-fig"><button type="button" class="sim-fig-b" data-zoom="${esc(srcDe(f.src))}" aria-label="Ampliar a figura"><img src="${esc(srcDe(f.src))}" alt="${esc(f.alt || "Figura da questão")}" loading="lazy"></button>${f.fonte ? `<figcaption class="small muted">${esc(f.fonte)}</figcaption>` : ""}</figure>`).join("");
  function ampliar(src, alt) {
    const bg = document.createElement("div"); bg.className = "modal-bg sim-zoom";
    bg.innerHTML = `<div class="sim-zoom-c" role="dialog" aria-modal="true" aria-label="Figura ampliada"><button class="btn sm" type="button" data-z="x">Fechar ✕</button><img src="${esc(src)}" alt="${esc(alt || "")}"></div>`;
    document.body.appendChild(bg); bg.addEventListener("click", e => { if (e.target === bg || e.target.closest('[data-z="x"]')) bg.remove(); });
  }
  document.addEventListener("click", e => { const b = e.target.closest(".sim-fig-b"); if (b && CONT && CONT.contains(b)) { const im = b.querySelector("img"); ampliar(b.dataset.zoom, im && im.alt); } });
  const fmtPts = n => (Math.round((+n || 0) * 10) / 10).toLocaleString("pt-BR");

  function confirmarInicio(id, dia) {
    const s = ST.cache[id], d0 = s && s.dias.find(x => x.dia === dia); if (!d0) return; let lg = "ingles"; const d = () => diaDe(s, dia, lg);
    const bg = document.createElement("div"); bg.className = "modal-bg";
    bg.innerHTML = `<div class="card stack modal" role="dialog" aria-modal="true" aria-labelledby="sim-c-t" style="max-width:520px">
      <h3 id="sim-c-t">${esc(s.nome)} · ${dia}º dia</h3>
      <ul class="small stack sm" style="margin:0;padding-left:18px">
        <li><b>${d().objetivas.length} questões objetivas</b>${temDisc(d0) ? ` e <b>${d0.discursivas.length} discursivas</b>` : ""}: ${d0.materias.filter(m => !d0.lingua || (m !== "ing" && m !== "esp")).map(nomeMat).join(", ")}${d0.lingua ? " e a língua estrangeira que você escolher" : ""}.</li>
        <li>Tempo: <b>${minTxt(d0.duracaoMin * 60000)}</b>${d0.obs ? ` (${esc(d0.obs.replace(/\.$/, ""))})` : ""}. Quando acabar, a prova é entregue sozinha.</li>
        ${s.banco ? `<li>Suas respostas entram no banco de questões: os erros vão para o <b>Caderno de Erros</b> e contam nas estatísticas.</li>` : ""}
        <li><b>Não saia desta aba.</b> Se você trocar de aba, minimizar, bloquear a tela, atender uma ligação ou recarregar, <b>o simulado é zerado</b>.</li>
        <li>Dica: deixe o celular no modo “não perturbe” e tenha papel para rascunho.</li></ul>
      ${d0.lingua ? `<div class="stack sm"><b class="small">Língua estrangeira (questões 1 a 5)</b><div class="row" style="gap:8px" role="radiogroup" aria-label="Língua estrangeira">${LINGUAS.map(([k, n]) => `<button type="button" class="sim-chip ${k === lg ? "on" : ""}" role="radio" aria-checked="${k === lg}" data-lg="${k}">${n}</button>`).join("")}</div></div>` : ""}
      <div class="row" style="justify-content:flex-end;gap:8px"><button class="btn ghost" type="button" data-c="n">Agora não</button><button class="btn primary" type="button" data-c="s">${APP.ico("play")}Começar agora</button></div></div>`;
    document.body.appendChild(bg);
    bg.addEventListener("click", e => { const b = e.target.closest("[data-lg]"); if (b) { lg = b.dataset.lg; bg.querySelectorAll("[data-lg]").forEach(x => { const on = x === b; x.classList.toggle("on", on); x.setAttribute("aria-checked", on); }); return; }
      if (e.target === bg || e.target.closest('[data-c="n"]')) bg.remove(); else if (e.target.closest('[data-c="s"]')) { bg.remove(); iniciar(s, d()); } });
  }

  /* ---------- prova ---------- */
  function iniciar(s, d) {
    const agora = Date.now();
    ST.prova = { s, d, lg: d.lg || "", inicio: agora, fim: agora + d.duracaoMin * 60000, atual: 0, resp: {}, disc: {}, marcadas: {} };
    try { document.documentElement.requestFullscreen && matchMedia("(max-width:860px)").matches && document.documentElement.requestFullscreen().catch(() => {}); } catch (e) {}
    telaProva(); clearInterval(tique); tique = setInterval(atualizarRelogio, 1000);
  }
  const itensDe = d => d.objetivas.map(q => ({ tipo: "o", q })).concat(d.discursivas.map(q => ({ tipo: "d", q })));
  function telaProva() {
    const P = ST.prova; if (!P) return; if (ehAdm()) admGuardar(); const itens = itensDe(P.d), it = itens[P.atual], q = it.q;
    const resp = it.tipo === "o" ? P.resp[q.n] : null, feitas = Object.keys(P.resp).length + Object.keys(P.disc).filter(k => Object.values(P.disc[k] || {}).some(v => String(v).trim())).length;
    CONT.innerHTML = `<div class="page sim-prova">
      <div class="sim-barra card">
        <div style="min-width:0"><b>${esc(P.s.nome)} · ${P.d.dia}º dia</b><div class="small muted">${feitas} de ${itens.length} respondidas${ehAdm() ? " · 🔑 administrador: pode sair e voltar (o tempo pausa)" : ""}</div></div>
        <div class="sim-tempo mono" id="sim-tempo" aria-live="off">${relogio(P.fim - Date.now())}</div>
        <button class="btn primary" type="button" id="sim-entregar">Entregar</button>
      </div>
      <nav class="sim-nav ${itens.length > 40 ? "muitas" : ""}" aria-label="Questões">${itens.map((x, i) => { const ok = x.tipo === "o" ? P.resp[x.q.n] != null : Object.values(P.disc[x.q.n] || {}).some(v => String(v).trim());
        return `<button type="button" class="sim-nb ${i === P.atual ? "on" : ""} ${ok ? "ok" : ""} ${P.marcadas[i] ? "marc" : ""}" data-ir="${i}" aria-label="${x.tipo === "o" ? "Questão " + x.q.n : "Discursiva " + x.q.n}">${x.tipo === "o" ? x.q.n : "D" + x.q.n}</button>`; }).join("")}</nav>
      <article class="card sim-q">
        <div class="row" style="justify-content:space-between;gap:8px;flex-wrap:wrap"><div class="row" style="gap:6px;flex-wrap:wrap"><span class="pill solid">${it.tipo === "o" ? "Questão " + q.n : "Questão discursiva " + q.n}</span><span class="pill">${esc(nomeMat(q.m))}</span>${q.a && q.a.every(x => !x) ? `<span class="small muted">marque a letra da sua resposta</span>` : ""}${it.tipo === "d" ? `<span class="pill">5 pontos</span>` : ""}</div>
          <button class="btn sm ghost" type="button" id="sim-marcar" aria-pressed="${!!P.marcadas[P.atual]}">${P.marcadas[P.atual] ? "★ Marcada para revisar" : "☆ Marcar para revisar"}</button></div>
        ${(q.apoio || []).map(k => `<details class="sim-apoio" open><summary>${esc(((P.d.textos[k] || "").match(/\*\*(.+?)\*\*/) || [, "Texto de apoio"])[1])}</summary><div class="sim-txt">${APP.md((P.d.textos[k] || "").replace(/^\*\*.+?\*\*\s*/, ""))}</div></details>`).join("")}
        ${figs(q)}
        <div class="sim-enun">${APP.md(q.texto)}</div>
        ${it.tipo === "o" ? `<div class="sim-alts ${q.a.every(x => !x) ? "so-letra" : ""}" role="radiogroup" aria-label="Alternativas">${q.a.map((t, k) => `<button type="button" class="sim-alt ${resp === k ? "on" : ""}" role="radio" aria-checked="${resp === k}" data-alt="${k}"><span class="qb-l">${L[k]}</span><span>${esc(t)}</span></button>`).join("")}</div>`
          : `<div class="stack">${q.itens.map(x => `<label class="field"><span><b>${x.p})</b> ${esc(x.enun)} <span class="small muted">(${fmtPts(x.pontos)} pontos)</span></span><textarea data-disc="${x.p}" rows="5" placeholder="Escreva sua resposta…">${esc((P.disc[q.n] || {})[x.p] || "")}</textarea></label>`).join("")}</div>`}
        <div class="row sim-acoes"><button class="btn ghost" type="button" id="sim-ant" ${P.atual <= 0 ? "disabled" : ""}>${APP.ico("back")}Anterior</button>
          <button class="btn" type="button" id="sim-prox" ${P.atual >= itens.length - 1 ? "disabled" : ""}>Próxima${APP.ico("next")}</button></div>
      </article></div>`;
    const ir = i => { P.atual = Math.max(0, Math.min(itens.length - 1, i)); telaProva(); const a = CONT.querySelector(".sim-q"), br = CONT.querySelector(".sim-barra"), lim = br ? br.getBoundingClientRect().bottom + 8 : 0; if (a && a.getBoundingClientRect().top < lim) scrollBy(0, a.getBoundingClientRect().top - lim); };
    CONT.querySelectorAll("[data-ir]").forEach(b => b.onclick = () => ir(+b.dataset.ir));
    // prova longa no celular: a fileira de números rola de lado e fica centrada na questão atual
    const nav = CONT.querySelector(".sim-nav.muitas"), nb = nav && nav.querySelector(".sim-nb.on"); if (nb && nav.scrollWidth > nav.clientWidth) nav.scrollLeft = nb.offsetLeft - nav.offsetLeft - nav.clientWidth / 2 + nb.offsetWidth / 2;
    CONT.querySelectorAll("[data-alt]").forEach(b => b.onclick = () => { const k = +b.dataset.alt; if (P.resp[q.n] === k) delete P.resp[q.n]; else P.resp[q.n] = k; const y = scrollY; telaProva(); scrollTo(0, y); });
    CONT.querySelectorAll("[data-disc]").forEach(t => t.oninput = () => { (P.disc[q.n] = P.disc[q.n] || {})[t.dataset.disc] = t.value; if (ehAdm()) admGuardar(); });
    CONT.querySelectorAll("[data-disc]").forEach(t => t.onchange = () => { const y = scrollY; telaProva(); scrollTo(0, y); });
    CONT.querySelector("#sim-ant").onclick = () => ir(P.atual - 1);
    CONT.querySelector("#sim-prox").onclick = () => ir(P.atual + 1);
    CONT.querySelector("#sim-marcar").onclick = () => { P.marcadas[P.atual] = !P.marcadas[P.atual]; const y = scrollY; telaProva(); scrollTo(0, y); };
    CONT.querySelector("#sim-entregar").onclick = () => {
      const falta = itens.length - feitasAgora();
      if (falta > 0 && !confirm(`Ainda há ${falta} ${falta === 1 ? "questão sem resposta" : "questões sem resposta"}. Entregar mesmo assim?`)) return;
      if (falta <= 0 && !confirm("Entregar o simulado agora?")) return;
      entregar(false);
    };
  }
  const feitasAgora = () => { const P = ST.prova; return Object.keys(P.resp).length + Object.keys(P.disc).filter(k => Object.values(P.disc[k] || {}).some(v => String(v).trim())).length; };
  function atualizarRelogio() {
    const P = ST.prova; if (!P) { clearInterval(tique); return; } if (P.pausaEm) return;
    const falta = P.fim - Date.now(), el = document.getElementById("sim-tempo");
    if (el) { el.textContent = relogio(falta); el.classList.toggle("pouco", falta < 15 * 60000); }
    if (falta <= 0) entregar(true);
  }
  /* administrador: pode sair e voltar quando quiser — o tempo pausa enquanto está fora e a prova fica guardada no aparelho */
  const ehAdm = () => !!(APP && APP.ehAdmin && APP.ehAdmin());
  const ADM_KEY = "la_sim_adm";
  function admPausar() { const P = ST.prova; if (!P || P.pausaEm) return; P.pausaEm = Date.now(); clearInterval(tique); admGuardar(); }
  function admRetomar() { const P = ST.prova; if (!P || !P.pausaEm) return; P.fim += Date.now() - P.pausaEm; P.inicio += Date.now() - P.pausaEm; P.pausaEm = 0; clearInterval(tique); tique = setInterval(atualizarRelogio, 1000); admGuardar(); }
  function admGuardar() { const P = ST.prova; try { if (P) localStorage.setItem(ADM_KEY, JSON.stringify({ sim: P.s.id, dia: P.d.dia, lg: P.lg, inicio: P.inicio, fim: P.fim, pausaEm: P.pausaEm || Date.now(), atual: P.atual, resp: P.resp, disc: P.disc, marcadas: P.marcadas })); else localStorage.removeItem(ADM_KEY); } catch (e) {} }
  async function admRestaurar() { let g = null; try { g = JSON.parse(localStorage.getItem(ADM_KEY) || "null"); } catch (e) {} if (!g) return false;
    try { const s = await carregarSim(g.sim), d = diaDe(s, g.dia, g.lg); if (!d) return false; ST.prova = Object.assign({ s, d }, g); delete ST.prova.sim; delete ST.prova.dia; return true; } catch (e) { return false; } }
  // sair da aba zera a prova (menos para o administrador, que só pausa)
  function zerar(motivo) {
    if (!ST.prova) return;
    if (ehAdm()) { admPausar(); return; } clearInterval(tique); ST.prova = null;
    ST.aviso = motivo || "Você saiu da aba durante o simulado e ele foi zerado. Comece de novo quando estiver pronto.";
    try { sessionStorage.setItem("la_sim_zerado", ST.aviso); } catch (e) {}
    if (naTela()) telaLista();
  }
  document.addEventListener("visibilitychange", () => { if (!ST.prova) return; if (document.visibilityState === "hidden") zerar(); else if (ehAdm() && naTela()) { admRetomar(); telaProva(); } });
  addEventListener("pagehide", () => { if (ST.prova) zerar("A página foi fechada ou recarregada durante o simulado, e ele foi zerado."); });
  addEventListener("beforeunload", e => { if (ST.prova && !ehAdm()) { e.preventDefault(); e.returnValue = ""; } });

  /* ---------- correção ---------- */
  async function entregar(acabouTempo) {
    const P = ST.prova; if (!P) return; clearInterval(tique); ST.prova = null; try { localStorage.removeItem(ADM_KEY); } catch (e) {}
    const d = P.d, tempo = Math.min(Date.now(), P.fim) - P.inicio;
    const obj = d.objetivas.filter(q => P.resp[q.n] === q.r).length;
    const t = { sim: P.s.id, nome: P.s.nome, dia: d.dia, lg: P.lg || "", dur: d.duracaoMin * 60000, em: Date.now(), tempo, resp: P.resp, discResp: P.disc, notas: {}, obj, nObj: d.objetivas.length, nDisc: d.discursivas.length, disc: 0, discPend: true, max: d.objetivas.length + d.discursivas.length * 5, total: obj, acabouTempo: !!acabouTempo };
    await historico(); ST.hist.push(t); salvarHist();
    // fecha o ciclo: objetivas com questão do banco viram resposta no banco (erros no caderno de erros, estatísticas)
    const doBanco = d.objetivas.filter(q => q.id && P.resp[q.n] != null);
    if (doBanco.length && APP.registrarVarios) { try { t.banco = await APP.registrarVarios(doBanco.map(q => [{ id: q.id, r: q.r, m: q.m, p: q.p, ano: q.ano, n: q.n }, P.resp[q.n]])); salvarHist(); } catch (e) { console.warn("simulado → banco", e); } }
    CONT.innerHTML = `<div class="page sim-page"><div class="card stack" style="align-items:center;text-align:center;padding:32px">${acabouTempo ? "<b>⏰ O tempo acabou e a prova foi entregue.</b>" : "<b>Prova entregue!</b>"}${temDisc(d) ? `<div class="row muted"><span class="spinner"></span>A IA está corrigindo as questões discursivas…</div>` : ""}</div></div>`;
    await corrigirDisc(t, d);
    verResultado(t);
  }
  function promptCorrecao(d, t) {
    return `Você é professor corretor do PISM (UFJF), Módulo I. Corrija as respostas discursivas abaixo com o rigor da banca: compare com a resposta esperada, aceite respostas equivalentes com outras palavras, dê nota parcial quando a resposta estiver incompleta e nota zero para resposta em branco ou errada. Cada item tem a pontuação máxima indicada (use múltiplos de 0,5).
${d.discursivas.map(q => `QUESTÃO D${q.n} (${q.m}): ${q.texto}
${q.itens.map(x => `Item ${x.p}) [vale ${x.pontos}] ${x.enun}
Resposta esperada: ${x.esperado}
Resposta do estudante: """${String(((t.discResp[q.n] || {})[x.p]) || "").slice(0, 1500) || "(em branco)"}"""`).join("\n")}`).join("\n\n")}

Responda SOMENTE com JSON: {"notas":[{"q":1,"itens":[{"p":"a","nota":2.5,"comentario":"o que faltou ou o que está certo, em 1 frase"}]}]}`;
  }
  async function corrigirDisc(t, d) {
    const algum = d.discursivas.some(q => q.itens.some(x => String(((t.discResp[q.n] || {})[x.p]) || "").trim()));
    if (!algum) { d.discursivas.forEach(q => { t.notas[q.n] = {}; q.itens.forEach(x => t.notas[q.n][x.p] = { nota: 0, comentario: "Em branco." }); }); fecharNotas(t, d); return; }
    if (!APP.iaJson) return;
    try {
      const r = await APP.iaJson(promptCorrecao(d, t));
      (r && Array.isArray(r.notas) ? r.notas : []).forEach(n => { const q = d.discursivas.find(z => z.n === +n.q); if (!q) return; t.notas[q.n] = t.notas[q.n] || {};
        (n.itens || []).forEach(i => { const x = q.itens.find(z => z.p === String(i.p).toLowerCase()); if (!x) return; const v = Math.max(0, Math.min(x.pontos, Math.round((+i.nota || 0) * 2) / 2)); t.notas[q.n][x.p] = { nota: v, comentario: String(i.comentario || "").slice(0, 300), ia: 1 }; }); });
      const completo = d.discursivas.every(q => q.itens.every(x => t.notas[q.n] && t.notas[q.n][x.p]));
      if (completo) fecharNotas(t, d);
    } catch (e) { console.warn("correção do simulado", e); }
    salvarHist();
  }
  function fecharNotas(t, d) {
    t.disc = d.discursivas.reduce((a, q) => a + q.itens.reduce((b, x) => b + (((t.notas[q.n] || {})[x.p] || {}).nota || 0), 0), 0);
    t.discPend = !d.discursivas.every(q => q.itens.every(x => t.notas[q.n] && t.notas[q.n][x.p])); t.total = t.obj + t.disc; salvarHist();
  }
  /* resumo logo depois da prova: acerto, ritmo, comparação com a tentativa anterior e o próximo passo */
  function resumoSim(s, d, t, porMat) {
    const n = t.nObj, brancos = d.objetivas.filter(q => t.resp[q.n] == null).length, erros = n - t.obj - brancos, pct = Math.round(t.obj / Math.max(1, n) * 100);
    const dur = t.dur || d.duracaoMin * 60000, porQ = t.tempo / Math.max(1, n), ideal = dur / Math.max(1, n);
    const ritmo = t.acabouTempo ? `O tempo acabou com ${brancos} em branco: treine passar adiante nas difíceis e voltar depois.`
      : brancos > n * 0.2 ? `Você entregou com ${brancos} em branco: na prova, marque todas (em branco é ponto perdido) e reserve os últimos 15 minutos para isso.`
      : porQ <= ideal * 0.6 ? "Você terminou bem antes do tempo: use a sobra para revisar as marcadas e as contas." : porQ <= ideal ? "Ritmo dentro do tempo da prova." : "Ritmo apertado: corte o tempo gasto nas questões mais longas.";
    const ant = (ST.hist || []).filter(x => x.sim === t.sim && x.dia === t.dia && x.em < t.em).pop();
    const fracas = Object.keys(porMat).map(m => ({ m, p: porMat[m] })).filter(x => x.p.no >= 2).map(x => ({ m: x.m, pct: x.p.o / x.p.no, o: x.p.o, no: x.p.no })).sort((a, b) => a.pct - b.pct).slice(0, 2).filter(x => x.pct < 0.8);
    const min = x => { const m = x / 60000; return m < 1 ? `${Math.round(m * 60)} s` : `${m.toFixed(1).replace(".", ",")} min`; };
    return `<div class="card stack sim-resumo">
      <div class="stats" style="margin:0">
        <div class="stat"><div class="eyebrow">Acertos</div><div class="v">${t.obj}<small class="muted"> / ${n}</small></div><div class="s">${pct}%${ant ? ` · ${pct - Math.round(ant.obj / Math.max(1, ant.nObj) * 100) >= 0 ? "▲" : "▼"} ${Math.abs(pct - Math.round(ant.obj / Math.max(1, ant.nObj) * 100))} pontos vs. a anterior` : ""}</div></div>
        <div class="stat"><div class="eyebrow">Erros · em branco</div><div class="v">${erros}<small class="muted"> · ${brancos}</small></div><div class="s">${t.banco ? "erros já estão no Caderno de Erros" : "veja a correção abaixo"}</div></div>
        <div class="stat"><div class="eyebrow">Tempo</div><div class="v">${minTxt(t.tempo)}<small class="muted"> / ${minTxt(dur)}</small></div><div class="s">${min(porQ)} por questão (a prova dá ${min(ideal)})</div></div>
      </div>
      <div class="sim-passo"><b>Próximo passo</b><span class="small">${esc(ritmo)}${fracas.length ? ` Onde você mais perdeu pontos: ${fracas.map(x => `${esc(nomeMat(x.m))} (${x.o}/${x.no})`).join(" e ")}.` : pct >= 80 ? " Ótimo resultado: mantenha o ritmo com outra prova." : ""}</span>
        <div class="row" style="gap:8px;flex-wrap:wrap">${t.banco && s.banco && erros ? `<button class="btn primary sm" type="button" id="sim-caderno">Corrigir os erros no Caderno de Erros</button>` : ""}
          ${s.banco ? fracas.map(x => `<button class="btn sm" type="button" data-sim-treino="${esc(x.m)}">Treinar ${esc(nomeMat(x.m))} no banco</button>`).join("") : ""}
          <button class="btn ghost sm" type="button" id="sim-refazer">Refazer este dia</button></div></div>
    </div>`;
  }
  // questão oficial: explicação escrita (se houver), vídeo de resolução achado ou busca no YouTube; simulado próprio: o comentário
  function resolucaoSim(q) {
    if (!q.id) return `<div class="sim-exp"><b>Comentário:</b> ${esc(q.exp)}</div>`;
    const r = APP.resolucao ? APP.resolucao(q) : { exp: q.exp };
    return `${r.exp ? `<div class="sim-exp"><b>Comentário:</b> ${esc(r.exp)}</div>` : ""}<div class="row" style="gap:8px;flex-wrap:wrap">${r.rv ? `<button class="btn sm" type="button" data-sim-rv="${q.n}">${APP.ico("play")}Ver resolução em vídeo</button>` : r.url ? `<a class="btn sm ghost" href="${esc(r.url)}" target="_blank" rel="noopener">Buscar a resolução em vídeo ↗</a>` : ""}</div>`;
  }
  async function verResultado(t) {
    const s = await carregarSim(t.sim), d = diaDe(s, t.dia, t.lg); ST.resultado = t;
    const porMat = {}, pm = m => (porMat[m] = porMat[m] || { o: 0, no: 0, d: 0, nd: 0 }); d.materias.forEach(pm);
    d.objetivas.forEach(q => { const p = pm(q.m); p.no++; if (t.resp[q.n] === q.r) p.o++; });
    (d.discursivas || []).forEach(q => { const p = pm(q.m); p.nd += 5; p.d += q.itens.reduce((b, x) => b + (((t.notas[q.n] || {})[x.p] || {}).nota || 0), 0); });
    CONT.innerHTML = `<div class="page sim-page">
      ${APP.pageHead(`${esc(s.nome)} · ${t.dia}º dia`, `Feito em ${new Date(t.em).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" })} · tempo usado: ${minTxt(t.tempo)}${t.acabouTempo ? " (o tempo acabou)" : ""}`, `<button class="btn" type="button" id="sim-voltar">${APP.ico("back")}Simulados</button>`)}
      ${resumoSim(s, d, t, porMat)}
      <div class="stats" ${temDisc(d) ? "" : 'style="display:none"'}>
        <div class="stat"><div class="eyebrow">Nota</div><div class="v">${fmtPts(t.total)}<small class="muted"> / ${t.max}</small></div><div class="prog" style="margin-top:8px"><i style="width:${Math.round(t.total / t.max * 100)}%"></i></div></div>
        <div class="stat"><div class="eyebrow">Objetivas</div><div class="v">${t.obj}<small class="muted"> / ${t.nObj}</small></div><div class="s">${Math.round(t.obj / t.nObj * 100)}% de acerto</div></div>
        <div class="stat"><div class="eyebrow">Discursivas</div><div class="v">${fmtPts(t.disc)}<small class="muted"> / ${t.nDisc * 5}</small></div><div class="s">${t.discPend ? "correção pendente" : "corrigidas"}</div></div>
      </div>
      <div class="card stack sm"><div class="eyebrow">Por matéria</div>${Object.keys(porMat).filter(m => porMat[m].no + porMat[m].nd).map(m => { const p = porMat[m], pts = p.o + p.d, max = p.no + p.nd; return `<div class="sim-mat"><span>${esc(nomeMat(m))}</span><div class="prog"><i style="width:${Math.round(pts / max * 100)}%"></i></div><span class="small mono">${fmtPts(pts)}/${max}</span><span class="small muted">${p.o}/${p.no} obj. · ${fmtPts(p.d)}/${p.nd} disc.</span></div>`; }).join("")}</div>
      ${t.discPend ? `<div class="card stack sm sim-pend"><b>As discursivas ainda não foram corrigidas.</b><span class="small muted">A IA não conseguiu corrigir agora. Tente de novo ou corrija você mesmo, comparando com a resposta esperada.</span><div class="row" style="gap:8px"><button class="btn primary" type="button" id="sim-recorrigir">${APP.ico("spark")}Corrigir com a IA</button></div></div>` : ""}
      <div class="row" style="justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin:20px 0 8px"><h2 style="margin:0">Correção das objetivas</h2>
        <div class="row" style="gap:6px" role="tablist" aria-label="Quais questões mostrar">${[["", "Todas"], ["no", "Só os erros"], ["branco", "Em branco"]].map(([k, n]) => `<button type="button" role="tab" class="sim-chip ${(ST.verSo || "") === k ? "on" : ""}" aria-selected="${(ST.verSo || "") === k}" data-ver-so="${k}">${n}</button>`).join("")}</div></div>
      <div class="stack sm sim-corrs" data-so="${ST.verSo || ""}">${d.objetivas.map(q => { const m = t.resp[q.n], ok = m === q.r; return `<details class="card sim-corr ${ok ? "ok" : m == null ? "branco" : "no"}"><summary><span class="sim-st">${ok ? "✓" : m == null ? "—" : "✗"}</span><b>Questão ${q.n}</b> <span class="small muted">${esc(nomeMat(q.m))}${q.t ? " · " + esc(q.t) : ""}${q.nivel ? " · " + esc(q.nivel) : ""}</span><span class="small sim-gab">${m == null ? "em branco" : "você: " + L[m]} · gabarito: <b>${L[q.r]}</b></span></summary>
        ${(q.apoio || []).map(k => `<details class="sim-apoio"><summary>Ver ${esc(((d.textos[k] || "").match(/\*\*(.+?)\*\*/) || [, "texto"])[1])}</summary><div class="sim-txt">${APP.md((d.textos[k] || "").replace(/^\*\*.+?\*\*\s*/, ""))}</div></details>`).join("")}
        ${figs(q)}
        <div class="sim-enun">${APP.md(q.texto)}</div>
        <div class="sim-alts ${q.a.every(x => !x) ? "so-letra" : ""}">${q.a.map((x, k) => `<div class="sim-alt ${k === q.r ? "certa" : k === m ? "errada" : ""}"><span class="qb-l">${L[k]}</span><span>${esc(x)}</span></div>`).join("")}</div>
        ${resolucaoSim(q)}<div class="small muted">${q.id ? "" : "Baseada em: "}${esc(q.base)}</div></details>`; }).join("")}</div>
      ${temDisc(d) ? `<h2 style="margin:20px 0 8px">Correção das discursivas</h2>
      <div class="stack sm">${d.discursivas.map(q => `<details class="card sim-corr" open><summary><b>Discursiva ${q.n}</b> <span class="small muted">${esc(nomeMat(q.m))} · ${esc(q.t)}</span><span class="small sim-gab">${fmtPts(q.itens.reduce((b, x) => b + (((t.notas[q.n] || {})[x.p] || {}).nota || 0), 0))} / 5</span></summary>
        ${(q.apoio || []).map(k => `<details class="sim-apoio"><summary>Ver ${esc(((d.textos[k] || "").match(/\*\*(.+?)\*\*/) || [, "texto"])[1])}</summary><div class="sim-txt">${APP.md((d.textos[k] || "").replace(/^\*\*.+?\*\*\s*/, ""))}</div></details>`).join("")}
        ${figs(q)}
        <div class="sim-enun">${APP.md(q.texto)}</div>
        ${q.itens.map(x => { const n = (t.notas[q.n] || {})[x.p]; return `<div class="sim-item stack sm"><div><b>${x.p})</b> ${esc(x.enun)}</div>
          <div class="sim-sua"><span class="eyebrow">Sua resposta</span><div>${esc(((t.discResp[q.n] || {})[x.p]) || "(em branco)")}</div></div>
          <div class="sim-esp"><span class="eyebrow">Resposta esperada</span><div>${esc(x.esperado)}</div></div>
          <div class="row" style="gap:8px;flex-wrap:wrap"><span class="pill ${n ? (n.nota >= x.pontos ? "ok" : n.nota > 0 ? "" : "no") : ""}">${n ? fmtPts(n.nota) : "?"} / ${fmtPts(x.pontos)}</span>${n && n.comentario ? `<span class="small muted">${n.ia ? "IA: " : ""}${esc(n.comentario)}</span>` : ""}
            <span class="small muted" style="margin-left:auto">Corrigir eu mesmo:</span>${[0, x.pontos / 2, x.pontos].map(v => `<button type="button" class="btn sm ${n && n.nota === v ? "primary" : "ghost"}" data-nota="${q.n}|${x.p}|${v}">${fmtPts(v)}</button>`).join("")}</div></div>`; }).join("")}
        <div class="small muted">Baseada em: ${esc(q.base)}</div></details>`).join("")}</div>` : ""}
    </div>`;
    // filtro "só os erros / em branco" sem redesenhar a página (não perde a posição)
    CONT.querySelectorAll("[data-ver-so]").forEach(b => b.onclick = () => { ST.verSo = b.dataset.verSo; const box = CONT.querySelector(".sim-corrs"); if (box) box.dataset.so = ST.verSo;
      CONT.querySelectorAll("[data-ver-so]").forEach(x => { const on = x === b; x.classList.toggle("on", on); x.setAttribute("aria-selected", on); }); });
    CONT.querySelectorAll("[data-sim-rv]").forEach(b => b.onclick = () => { const q = d.objetivas.find(z => String(z.n) === b.dataset.simRv); if (q && APP.verVideo) APP.verVideo(q); });
    const cad = CONT.querySelector("#sim-caderno"); if (cad) cad.onclick = () => { ST.resultado = null; APP.irCaderno(s.banco); };
    CONT.querySelectorAll("[data-sim-treino]").forEach(b => b.onclick = () => { ST.resultado = null; APP.irBanco({ prova: s.banco, m: b.dataset.simTreino }); });
    const rep = CONT.querySelector("#sim-refazer"); if (rep) rep.onclick = () => { ST.resultado = null; confirmarInicio(s.id, t.dia); };
    CONT.querySelector("#sim-voltar").onclick = () => { ST.resultado = null; telaLista(); };
    const rc = CONT.querySelector("#sim-recorrigir"); if (rc) rc.onclick = async () => { rc.disabled = true; rc.textContent = "Corrigindo…"; await corrigirDisc(t, d); verResultado(t); };
    CONT.querySelectorAll("[data-nota]").forEach(b => b.onclick = () => { const [qn, p, v] = b.dataset.nota.split("|"); (t.notas[qn] = t.notas[qn] || {})[p] = { nota: +v, comentario: "Nota dada por você.", eu: 1 }; fecharNotas(t, d); const y = scrollY; verResultado(t).then(() => scrollTo(0, y)); });
    scrollTo(0, 0);
  }

  const naTela = () => APP && APP.naTela && APP.naTela();
  async function render(container, app) {
    APP = app; CONT = container;
    try { const z = sessionStorage.getItem("la_sim_zerado"); if (z) { ST.aviso = z; sessionStorage.removeItem("la_sim_zerado"); } } catch (e) {}
    if (!ST.prova && ehAdm()) await admRestaurar();
    if (!ST.prova) { try { localStorage.removeItem(ADM_KEY); } catch (e) {} }
    if (ST.prova) { if (ehAdm()) admRetomar(); telaProva(); return; }
    if (ST.resultado) { verResultado(ST.resultado); return; }
    telaLista();
  }
  // sair do simulado para outra tela do site também zera (o site pergunta antes)
  function sairPermitido() {
    if (!ST.prova) return true;
    if (ehAdm()) { admPausar(); return true; }
    if (!confirm("Se você sair agora, o simulado será zerado. Sair mesmo?")) return false;
    zerar("Você saiu do simulado antes de entregar, e ele foi zerado."); return true;
  }
  (window.LAComp = window.LAComp || {}).Simulados = { render, emProva: () => !!ST.prova, sairPermitido, filtrar: p => { ST.filtro = p || ""; }, _estado: () => ST };
})();
