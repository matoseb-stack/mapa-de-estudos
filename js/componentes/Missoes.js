/* Missões — trilhas guiadas para uma prova específica: Missão PISM 1 (UFJF, Módulo I), ENEM, Escola Naval e EFOMM. Cada uma tem
   - foto e música tema (composta aqui mesmo, no navegador, sem arquivo e sem direitos de terceiros);
   - Trilha gamificada (js/componentes/Trilha.js) com guia do ano e reta final;
   - Raio-x da prova: o que mais e o que menos cai, em porcentagem, geral e por matéria (calculado das questões do banco);
   - Provas antigas para consultar;
   - Banco especializado: as questões da prova, por assunto, dos que mais caem para os que menos caem.
   Integração: LAComp.Missoes.render(container, app) e LAComp.Missoes.parar(). */
(function () {
  "use strict";
  let APP = null, CONT = null;
  const ST = { aberta: null, aba: "trilha", d: {}, mat: "" };
  const esc = s => APP.esc(s);
  const SOM_KEY = "la_missao_som";
  const somLigado = () => { try { return localStorage.getItem(SOM_KEY) !== "0"; } catch (e) { return true; } };
  const MISSOES = [{
    id: "pism1", nome: "Missão PISM 1", sub: "UFJF · Módulo I (1ª série do ensino médio)", curto: "PISM 1",
    foto: "missoes/pism1/ufjf.webp", credito: "Foto: campus da UFJF, Juiz de Fora (Wikimedia Commons, domínio público)",
    texto: "Tudo o que você precisa para o Módulo I do PISM, já no formato novo (40 objetivas e 16 discursivas): a trilha, o raio-x do que mais cai, os insights, as provas antigas e um banco só com questões do PISM 1.",
    trilha: { id: "pism1", dir: "missoes/pism1", arq: "pism", filtro: q => q.mo === "I", rotulo: "PISM" },
    banco: { prova: "pism", mo: "I" }, musica: 0
  }, {
    id: "enem", nome: "Missão ENEM", sub: "Exame Nacional do Ensino Médio · INEP", curto: "ENEM",
    foto: "missoes/enem/enem.webp", credito: "Foto: participantes do Enem, Wilson Dias/Agência Brasil (CC BY 3.0 BR, via Wikimedia Commons)",
    texto: "Prepare-se para o ENEM pela Matriz de Referência: uma trilha que começa pelo que mais cai, o raio-x de 17 edições, as provas antigas e o banco completo de 2009 a 2025.",
    trilha: { id: "enem", dir: "missoes/enem", arq: "enem", filtro: () => true, rotulo: "ENEM" },
    banco: { prova: "enem" }, musica: 1
  }, {
    id: "en", nome: "Missão Escola Naval", sub: "Marinha do Brasil · CPAEN (oficial da Marinha)", curto: "Escola Naval",
    foto: "missoes/en/en.webp", credito: "Foto: fachada da Escola Naval, Marinha do Brasil (CC BY-SA 2.0, via Wikimedia Commons)",
    texto: "Base sólida, consolidação e reta final para a Escola Naval: trilha com Cálculo, vetores e Física de prova, raio-x das provas oficiais, insights dos editais e dos preparatórios e o banco com as provas de 2017 a 2026.",
    trilha: { id: "en", dir: "missoes/en", arq: "en", filtro: () => true, rotulo: "Escola Naval" },
    banco: { prova: "en" }, musica: 2,
    provasTit: "Provas antigas da Escola Naval", oficial: "🔗 Ver no site da Marinha", bancoDesc: "objetivas das provas oficiais da Escola Naval (sem as anuladas)"
  }, {
    id: "efomm", nome: "Missão EFOMM", sub: "Marinha Mercante · DPC/CIAGA e CIABA (oficial da Marinha Mercante)", curto: "EFOMM",
    foto: "missoes/efomm/efomm.webp", credito: "Foto: alunos da EFOMM no CIAGA, Marinha do Brasil (CC BY-SA 2.0, via Wikimedia Commons)",
    texto: "Base sólida, consolidação e reta final para a EFOMM: as quatro matérias com o mesmo peso (10 acertos em cada para não ser eliminado), raio-x das provas oficiais, insights do edital e dos preparatórios, videoaulas e o banco com as provas de 2010 a 2026.",
    trilha: { id: "efomm", dir: "missoes/efomm", arq: "efomm", filtro: () => true, rotulo: "EFOMM" },
    banco: { prova: "efomm" }, musica: 3,
    provasTit: "Provas antigas da EFOMM", oficial: "🔗 Ver no site do CIAGA", bancoDesc: "objetivas das provas oficiais da EFOMM (sem as anuladas)"
  }];
  MISSOES.forEach(m => { m.trilha.banco = m.banco; }); // a trilha abre o banco da missão ("Reforce no banco")
  const COR = { por: "#2f80ed", lit: "#9b51e0", mat: "#eb5757", fis: "#f2994a", qui: "#27ae60", bio: "#219653", his: "#a0522d", geo: "#00a3a3", fil: "#6d4c41", soc: "#d81b60", art: "#8e24aa", edf: "#43a047", tic: "#546e7a", ing: "#1565c0", esp: "#c62828" };
  const MIS = () => MISSOES.find(x => x.id === ST.aberta) || MISSOES[0];
  const D = () => ST.d[MIS().id] || {};

  /* ---------- música tema (sintetizada) ---------- */
  const M = { ctx: null, mestre: null, timer: null, prox: 0, passo: 0, tocando: false };
  const nota = n => 440 * Math.pow(2, (n - 69) / 12);
  // Tema 0 (PISM 1) — Lá menor épico: Am – F – C – G (cada acorde = 8 colcheias)
  // Tema 1 (ENEM) — Ré maior, animado: D – A – Bm – G
  // Tema 2 (Escola Naval) — Sol maior, marcha: G – Em – C – D
  const TEMAS = [
    { bpm: 100, ac: [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]],
      mel: [76, null, 74, 72, 71, null, 72, 74, 72, null, 69, null, 67, 69, 71, null, 72, null, 71, 69, 67, null, 69, 72, 74, null, 71, null, 67, null, null, null] },
    { bpm: 118, ac: [[50, 54, 57], [57, 61, 64], [59, 62, 66], [55, 59, 62]],
      mel: [74, 76, 78, null, 81, null, 78, 76, 73, null, 76, 78, 76, null, 73, 71, 71, 74, 78, null, 76, 74, 73, null, 71, 74, 79, null, 78, 76, 74, null] },
    { bpm: 112, ac: [[55, 59, 62], [52, 55, 59], [48, 52, 55], [50, 54, 57]],
      mel: [67, null, 67, 71, 74, null, 71, 67, 76, null, 74, 71, 67, null, null, null, 72, null, 72, 76, 79, null, 76, 72, 74, null, 78, 81, 79, null, null, null] },
    // Tema 3 (EFOMM) — Ré menor, canção de marinheiro: Dm – B♭ – F – C
    { bpm: 108, ac: [[50, 53, 57], [46, 50, 53], [53, 57, 60], [48, 52, 55]],
      mel: [74, null, 77, 76, 74, null, 69, null, 70, null, 74, 72, 70, null, 69, null, 72, null, 69, 72, 77, null, 76, 74, 72, null, 74, 76, 72, null, null, null] }];
  let ACORDES = TEMAS[0].ac, MELODIA = TEMAS[0].mel, COLCHEIA = 60 / 100 / 2;
  function tom(tipo, freq, ini, dur, vol, filtro) {
    const o = M.ctx.createOscillator(), g = M.ctx.createGain();
    o.type = tipo; o.frequency.value = freq;
    g.gain.setValueAtTime(0.0001, ini);
    g.gain.exponentialRampToValueAtTime(vol, ini + Math.min(0.08, dur / 3));
    g.gain.exponentialRampToValueAtTime(0.0001, ini + dur);
    let ult = o;
    if (filtro) { const f = M.ctx.createBiquadFilter(); f.type = "lowpass"; f.frequency.value = filtro; o.connect(f); ult = f; }
    ult.connect(g); g.connect(M.mestre); o.start(ini); o.stop(ini + dur + 0.05);
  }
  function bumbo(t) {
    const o = M.ctx.createOscillator(), g = M.ctx.createGain();
    o.frequency.setValueAtTime(130, t); o.frequency.exponentialRampToValueAtTime(42, t + 0.18);
    g.gain.setValueAtTime(0.9, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.3);
    o.connect(g); g.connect(M.mestre); o.start(t); o.stop(t + 0.32);
  }
  function chimbal(t) {
    const n = M.ctx.createBufferSource(), b = M.ctx.createBuffer(1, 2205, 44100), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length);
    n.buffer = b; const f = M.ctx.createBiquadFilter(); f.type = "highpass"; f.frequency.value = 7000;
    const g = M.ctx.createGain(); g.gain.value = 0.12; n.connect(f); f.connect(g); g.connect(M.mestre); n.start(t);
  }
  function agendar() {
    while (M.prox < M.ctx.currentTime + 0.25) {
      const p = M.passo % 32, ac = ACORDES[Math.floor(p / 8)], t = M.prox, volta = Math.floor(M.passo / 32);
      if (p % 8 === 0) ac.forEach(n => tom("sawtooth", nota(n), t, COLCHEIA * 8, 0.035, 900));         // pad
      if (p % 4 === 0) tom("sine", nota(ac[0] - 12), t, COLCHEIA * 3.5, 0.22);                          // baixo
      tom("triangle", nota(ac[p % 3] + 12), t, COLCHEIA * 0.9, 0.05);                                   // arpejo
      if (p % 4 === 0) bumbo(t);
      if (p % 2 === 1) chimbal(t);
      if (volta % 2 === 1 && MELODIA[p] != null) tom("square", nota(MELODIA[p]), t, COLCHEIA * 1.6, 0.045, 2400); // tema
      M.prox += COLCHEIA; M.passo++;
    }
  }
  function tocar() {
    if (M.tocando || !somLigado()) return;
    const T = TEMAS[MIS().musica || 0]; ACORDES = T.ac; MELODIA = T.mel; COLCHEIA = 60 / T.bpm / 2;
    try {
      const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
      M.ctx = M.ctx || new AC(); if (M.ctx.state === "suspended") M.ctx.resume();
      M.mestre = M.ctx.createGain(); M.mestre.gain.setValueAtTime(0.0001, M.ctx.currentTime);
      M.mestre.gain.exponentialRampToValueAtTime(0.5, M.ctx.currentTime + 2.5); M.mestre.connect(M.ctx.destination);
      M.prox = M.ctx.currentTime + 0.1; M.passo = 0; M.tocando = true;
      M.timer = setInterval(agendar, 60); agendar();
    } catch (e) { M.tocando = false; }
    botaoSom();
  }
  function parar() {
    if (M.timer) clearInterval(M.timer); M.timer = null;
    if (M.mestre && M.ctx) { const g = M.mestre; try { g.gain.cancelScheduledValues(M.ctx.currentTime); g.gain.setValueAtTime(g.gain.value, M.ctx.currentTime); g.gain.exponentialRampToValueAtTime(0.0001, M.ctx.currentTime + 0.6); } catch (e) { } setTimeout(() => { try { g.disconnect(); } catch (e) { } }, 800); }
    M.mestre = null; M.tocando = false; botaoSom();
  }
  function botaoSom() {
    const b = CONT && CONT.querySelector("#mis-som"); if (!b) return;
    b.textContent = M.tocando ? "🔊 Música: ligada" : "🔇 Música: desligada"; b.setAttribute("aria-pressed", M.tocando ? "true" : "false");
  }

  /* ---------- dados ---------- */
  async function json(u) { const r = await fetch(u); if (!r.ok) throw new Error(r.status); return r.json(); }
  async function dados() {
    const m = MIS(); if (ST.d[m.id]) return;
    const [raiox, provas, insights] = await Promise.all([json(m.trilha.dir + "/raiox.json"), json(m.trilha.dir + "/provas.json"), json(m.trilha.dir + "/insights.json").catch(() => null)]);
    ST.d[m.id] = { raiox, provas, insights };
  }

  /* ---------- telas ---------- */
  function lista() {
    parar(); ST.aberta = null;
    CONT.innerHTML = `<div class="page mis-page">${APP.pageHead("Missões", "Trilhas completas para uma prova: o que mais cai, provas antigas e questões só dela.")}
      <div class="mis-lista">${MISSOES.map(m => `
        <button class="mis-cartao" type="button" data-mis="${m.id}" style="background-image:linear-gradient(180deg,rgba(0,0,0,.05),rgba(0,0,0,.78)),url('${m.foto}')">
          <span class="mis-selo">🎯 Missão</span><b>${esc(m.nome)}</b><span>${esc(m.sub)}</span><span class="btn sm primary" aria-hidden="true">Entrar na missão</span>
        </button>`).join("")}
        <div class="card mis-embreve"><b>Novas missões em breve</b><span class="small muted">Outras provas vão ganhar a sua missão aqui.</span></div>
      </div></div>`;
    CONT.querySelectorAll("[data-mis]").forEach(b => b.onclick = () => abrir(b.dataset.mis));
  }
  async function abrir(id) {
    const m = MISSOES.find(x => x.id === id); if (!m) return lista();
    if (ST.aberta !== id) { ST.mat = null; ST.bancoTudo = false; }   // null = abre na 1ª matéria (lista curta no celular)
    ST.aberta = id; tocar();
    CONT.innerHTML = `<div class="page mis-page">
      <div class="mis-hero" style="background-image:linear-gradient(180deg,rgba(0,0,0,.15),rgba(0,0,0,.8)),url('${m.foto}')">
        <button class="btn sm ghost mis-voltar" type="button" id="mis-voltar">← Missões</button>
        <button class="btn sm ghost mis-somb" type="button" id="mis-som" aria-pressed="false"></button>
        <div class="mis-hero-txt"><span class="mis-selo">🎯 Missão</span><h1>${esc(m.nome)}</h1><p>${esc(m.texto)}</p></div>
        <small class="mis-credito">${esc(m.credito)}</small>
      </div>
      <div class="mis-abas" role="tablist">${[["trilha", "🗺️ Trilha"], ["revisao", "🎯 Revisão inteligente"], ["raiox", "🩻 Raio-x da prova"], ["insights", "💡 Insights"], ["provas", "📄 Provas antigas"], ["banco", "🧠 Banco especializado"]].map(([k, n]) => `<button type="button" role="tab" class="qb-chip ${ST.aba === k ? "on" : ""}" aria-selected="${ST.aba === k}" data-aba="${k}">${n}</button>`).join("")}</div>
      <div id="mis-corpo"><div class="card">Carregando…</div></div></div>`;
    botaoSom();
    CONT.querySelector("#mis-voltar").onclick = lista;
    CONT.querySelector("#mis-som").onclick = () => { const lig = !M.tocando; try { localStorage.setItem(SOM_KEY, lig ? "1" : "0"); } catch (e) { } if (lig) tocar(); else parar(); };
    CONT.querySelectorAll("[data-aba]").forEach(b => b.onclick = () => { ST.aba = b.dataset.aba; CONT.querySelectorAll("[data-aba]").forEach(x => { x.classList.toggle("on", x === b); x.setAttribute("aria-selected", x === b); }); corpo(); });
    try { await dados(); } catch (e) { CONT.querySelector("#mis-corpo").innerHTML = `<div class="card"><b>Não foi possível carregar a missão.</b> <span class="small muted">Confira a internet e tente de novo.</span></div>`; return; }
    corpo();
  }
  function barra(p, cor) { return `<span class="rx-barra"><span style="width:${Math.max(2, Math.min(100, p))}%;background:${cor}"></span></span>`; }
  function corpo() {
    const c = CONT.querySelector("#mis-corpo"); if (!c) return;
    if (ST.aba !== "trilha" && window.LAComp && LAComp.Trilha) LAComp.Trilha.sair();
    if (ST.aba === "trilha") { if (window.LAComp && LAComp.Trilha) LAComp.Trilha.render(c, APP, MIS().trilha); else c.innerHTML = `<div class="card">Atualize a página para abrir a trilha.</div>`; return; }
    if (ST.aba === "revisao") { revisao(c); return; }
    if (ST.aba === "raiox") c.innerHTML = raiox(); else if (ST.aba === "insights") c.innerHTML = insights(); else if (ST.aba === "provas") c.innerHTML = provas(); else c.innerHTML = banco();
    c.querySelectorAll("[data-treinar]").forEach(b => b.onclick = () => { const [m, t, ano] = JSON.parse(b.dataset.treinar); parar(); APP.irBanco(Object.assign({}, MIS().banco, { m: m || "", t: t || "", ano: ano || "" })); });
    c.querySelectorAll("[data-rx-m]").forEach(b => b.onclick = () => { ST.mat = b.dataset.rxM; ST.bancoTudo = false; corpo(); });
    c.querySelectorAll("[data-bt-mais]").forEach(b => b.onclick = () => { ST.bancoTudo = true; corpo(); });
  }
  function raiox() {
    const R = D().raiox, nm = m => (R.materias.find(x => x.m === m) || {}).nome || m;
    const atual = ST.mat == null ? R.materias[0].m : ST.mat, sel = atual ? R.materias.filter(x => x.m === atual) : R.materias;
    return `<div class="stack">
      <div class="card stack"><h2>O que é o raio-x</h2><p class="small muted">${R.desc ? esc(R.desc) : `Contamos as ${R.total} questões objetivas do Módulo I do PISM de ${R.anos[0]} a ${R.anos[R.anos.length - 1]} (${R.anos.length} provas) e separamos por matéria e assunto.`} A porcentagem mostra quanto cada assunto pesa. Use para decidir o que estudar primeiro.</p></div>
      <div class="rx-dupla">
        <div class="card stack"><h3>🔥 O que mais cai (geral)</h3>${R.mais.map((x, i) => `<div class="rx-linha"><span class="rx-n">${i + 1}</span><span class="rx-t"><b>${esc(x.t)}</b><small>${esc(nm(x.m))} · ${x.n} questões</small></span><span class="rx-p">${x.p}%</span></div>${barra(x.p * 6, COR[x.m])}`).join("")}</div>
        <div class="card stack"><h3>🧊 O que menos cai (geral)</h3>${R.menos.map(x => `<div class="rx-linha"><span class="rx-t"><b>${esc(x.t)}</b><small>${esc(nm(x.m))} · ${x.n} ${x.n === 1 ? "questão" : "questões"}</small></span><span class="rx-p">${x.p}%</span></div>`).join("")}</div>
      </div>
      ${R.areas ? `<div class="card stack"><h3>Peso de cada área</h3>${R.areas.map(x => `<div class="rx-linha"><span class="rx-t"><b>${esc(x.nome)}</b><small>${x.n} questões</small></span><span class="rx-p">${x.p}%</span></div>${barra(x.p * 3, "#5b6cff")}`).join("")}</div>` : ""}
      <div class="card stack"><h3>Peso de cada matéria na prova</h3>${R.materias.map(x => `<div class="rx-linha"><span class="rx-t"><b>${esc(x.nome)}</b><small>${x.n} questões</small></span><span class="rx-p">${x.p}%</span></div>${barra(x.p * 4, COR[x.m])}`).join("")}
        <p class="small muted">${esc(R.nota || "No Módulo I, cada matéria tem o mesmo número de questões objetivas; a diferença está nos assuntos de dentro de cada matéria.")}</p></div>
      <div class="card stack"><h3>Dentro de cada matéria</h3>
        <div class="row" style="gap:6px;flex-wrap:wrap"><button type="button" class="qb-chip ${atual ? "" : "on"}" data-rx-m="">Todas</button>${R.materias.map(x => `<button type="button" class="qb-chip ${atual === x.m ? "on" : ""}" data-rx-m="${x.m}">${esc(x.nome)}</button>`).join("")}</div>
        ${sel.map(x => `<div class="rx-mat"><h4 style="color:${COR[x.m]}">${esc(x.nome)}</h4>
          ${x.topicos.map((t, i) => `<div class="rx-linha"><span class="rx-t"><b>${esc(t.t)}</b><small>${t.n} ${t.n === 1 ? "questão" : "questões"}${i === 0 ? " · o que mais cai" : i === x.topicos.length - 1 && x.topicos.length > 2 ? " · o que menos cai" : ""}</small></span><span class="rx-p">${t.p}%</span><button class="btn sm ghost" type="button" data-treinar='${esc(JSON.stringify([x.m, t.t]))}'>Treinar</button></div>${barra(t.p, COR[x.m])}`).join("")}
        </div>`).join("")}
      </div></div>`;
  }
  /* Revisão inteligente: cruza o peso de cada assunto no raio-x com o seu desempenho no banco (acerto e caderno de erros).
     prioridade = peso do assunto na prova × chance de errar (erros + 1) / (feitas + 2) — assunto nunca treinado conta como 50%. */
  async function revisao(c) {
    const m = MIS(), R = D().raiox;
    c.innerHTML = `<div class="card row muted"><span class="spinner"></span>Cruzando o raio-x com as suas respostas…</div>`;
    let des = {};
    try { des = APP.desempenho ? await APP.desempenho(m.banco.prova, m.trilha.filtro) : {}; } catch (e) { console.warn("revisão", e); }
    if (ST.aba !== "revisao" || !c.isConnected) return;
    const itens = [];
    R.materias.forEach(x => x.topicos.forEach(t => { if (/^outros temas$/i.test(t.t)) return; const d = des[x.m + "|" + t.t] || { f: 0, c: 0, p: 0 }, peso = t.n / R.total, erro = (d.f - d.c + 1) / (d.f + 2);
      itens.push({ m: x.m, nome: x.nome, t: t.t, peso, d, erro, pri: peso * erro * (1 + Math.min(d.p, 5) * 0.15) }); }));
    itens.sort((a, b) => b.pri - a.pri);
    const feitas = Object.values(des).reduce((a, d) => a + d.f, 0), pend = Object.values(des).reduce((a, d) => a + d.p, 0), top = itens.slice(0, 12);
    const motivo = x => x.d.f ? `você acertou ${x.d.c} de ${x.d.f}` : "você ainda não treinou";
    c.innerHTML = `<div class="stack">
      <div class="card stack"><h2>🎯 Revisão inteligente</h2><p class="small muted">Junta o que mais cai na prova (raio-x) com o que você mais erra no banco${feitas ? ` (${feitas} questões ${esc(m.curto)} respondidas até agora)` : ""}. Os assuntos do topo são os que mais rendem pontos se você revisar agora.</p>
        ${feitas < 20 ? `<p class="small">Você respondeu poucas questões ${esc(m.curto)} até agora, então a lista ainda segue mais o peso do raio-x. Quanto mais você treina, mais ela fica do seu jeito.</p>` : ""}
        ${pend ? `<div><button class="btn primary sm" type="button" data-rv-erros>Corrigir os ${pend} erros pendentes do ${esc(m.curto)}</button></div>` : ""}</div>
      <div class="card stack">${top.map((x, i) => `<div class="rx-linha rv-linha"><span class="rx-n">${i + 1}</span><span class="rx-t"><b>${esc(x.t)}</b><small><span style="color:${COR[x.m]}">${esc(x.nome)}</span> · pesa ${(x.peso * 100).toFixed(1).replace(".", ",")}% da prova · ${motivo(x)}${x.d.p ? ` · ${x.d.p} no caderno de erros` : ""}</small></span>
        <span class="row rv-bts" style="gap:6px">${x.d.p ? `<button class="btn sm" type="button" data-treinar='${esc(JSON.stringify([x.m, x.t, "", "erradas"]))}'>Corrigir erros</button>` : ""}<button class="btn sm ${i < 3 ? "primary" : ""}" type="button" data-treinar='${esc(JSON.stringify([x.m, x.t]))}'>Revisar</button></span></div>`).join("")}</div></div>`;
    c.querySelectorAll("[data-treinar]").forEach(b => b.onclick = () => { const [mm, t, ano, sit] = JSON.parse(b.dataset.treinar); parar(); APP.irBanco(Object.assign({}, MIS().banco, { m: mm || "", t: t || "", ano: ano || "", sit: sit || "" })); });
    const be = c.querySelector("[data-rv-erros]"); if (be) be.onclick = () => { parar(); APP.irCaderno ? APP.irCaderno(m.banco.prova) : APP.irBanco(Object.assign({}, m.banco, { sit: "erradas" })); };
  }
  function provas() {
    const m = MIS(), oficial = m.oficial || (m.id === "enem" ? "🔗 Ver no site do INEP" : "🔗 Ver no site da UFJF");
    return `<div class="stack"><div class="card stack"><h2>${esc(m.provasTit || ("Provas antigas " + (m.id === "enem" ? "do ENEM" : "do Módulo I")))}</h2><p class="small muted">Abra a prova original para ver como ela é, ou treine as questões daquele ano já com o gabarito no banco do site.</p></div>
      <div class="pv-lista">${D().provas.slice().reverse().map(p => `<div class="card stack pv-ano"><div class="row" style="justify-content:space-between;align-items:center"><h3>${esc(m.curto === "PISM 1" ? "PISM" : m.curto)} ${p.ano}</h3>${p.n ? `<span class="small muted">${p.n} questões no banco</span>` : ""}</div>
        ${p.obs ? `<span class="small muted">${esc(p.obs)}</span>` : ""}
        <div class="row" style="gap:6px;flex-wrap:wrap">${(p.arq || []).map(([n, u]) => `<a class="btn sm" href="${(APP.base || "") + u}" target="_blank" rel="noopener">📄 ${esc(n)}</a>`).join("")}${p.link ? `<a class="btn sm" href="${p.link}" target="_blank" rel="noopener">${oficial}</a>` : ""}
        ${p.n ? `<button class="btn sm primary" type="button" data-treinar='${JSON.stringify(["", "", String(p.ano)])}'>Treinar ${p.ano}</button>` : ""}</div></div>`).join("")}</div></div>`;
  }
  // insights: o que o edital, as provas e os preparatórios mostram (com as fontes)
  function insights() {
    const I = D().insights;
    if (!I) return `<div class="card"><b>Insights em breve.</b></div>`;
    return `<div class="stack"><div class="card stack"><h2>💡 ${esc(I.titulo)}</h2><p class="small muted">Tirado do edital mais recente, das provas oficiais e do que os preparatórios destacam. Atualizado em ${esc(I.atualizado)}.</p></div>
      <div class="ins-lista">${I.itens.map(x => `<div class="card ins-item"><span class="ins-ic" aria-hidden="true">${esc(x.ic)}</span><div><h3>${esc(x.t)}</h3><p class="small">${esc(x.d)}</p></div></div>`).join("")}</div>
      <div class="card stack"><h3>Fontes</h3><ul class="small ins-fontes">${I.fontes.map(([n, u]) => `<li><a href="${esc(u)}" target="_blank" rel="noopener">${esc(n)}</a></li>`).join("")}</ul></div></div>`;
  }
  function banco() {
    const R = D().raiox, todos = [], m = MIS();
    R.materias.forEach(x => x.topicos.forEach(t => todos.push({ m: x.m, nome: x.nome, t: t.t, n: t.n })));
    todos.sort((a, b) => b.n - a.n);
    // filtro por matéria (o mesmo do raio-x) e lista curta: os 25 que mais caem, com "ver todos"
    const fm = ST.mat || "", lista = todos.map((x, i) => Object.assign({ pos: i + 1 }, x)).filter(x => !fm || x.m === fm), LIM = 25, mostra = ST.bancoTudo ? lista : lista.slice(0, LIM);
    return `<div class="stack"><div class="card stack"><h2>Banco especializado ${esc(m.curto)}</h2><p class="small muted">${R.total} questões ${m.bancoDesc ? `${esc(m.bancoDesc)} (${R.anos[0]} a ${R.anos[R.anos.length - 1]})` : m.id === "enem" ? `do ENEM (${R.anos[0]} a ${R.anos[R.anos.length - 1]})` : "objetivas do Módulo I"}, com gabarito oficial. Os assuntos estão em ordem do que mais cai para o que menos cai: comece pelo topo.</p>
        <div><button class="btn primary" type="button" data-treinar='${JSON.stringify(["", ""])}'>Treinar todas as questões do ${esc(m.curto)}</button></div></div>
      <div class="card stack"><div class="row" style="gap:6px;flex-wrap:wrap"><button type="button" class="qb-chip ${fm ? "" : "on"}" data-rx-m="">Todas</button>${R.materias.map(x => `<button type="button" class="qb-chip ${fm === x.m ? "on" : ""}" data-rx-m="${x.m}">${esc(x.nome)}</button>`).join("")}</div>
        ${mostra.map(x => `<div class="rx-linha"><span class="rx-n">${x.pos}</span><span class="rx-t"><b>${esc(x.t)}</b><small style="color:${COR[x.m]}">${esc(x.nome)}</small></span><span class="rx-p">${x.n}</span><button class="btn sm" type="button" data-treinar='${esc(JSON.stringify([x.m, x.t]))}'>Treinar</button></div>`).join("")}
        ${lista.length > mostra.length ? `<button type="button" class="btn" data-bt-mais>Ver todos os ${lista.length} assuntos</button>` : ""}</div></div>`;
  }

  function render(cont, app) {
    APP = app; CONT = cont;
    if (ST.aberta) abrir(ST.aberta); else lista();
  }
  window.LAComp = window.LAComp || {};
  // semana → trilha: abre a missão, a aba da trilha e a etapa pedida
  function irEtapa(m, g, e) { if (!MISSOES.some(x => x.id === m)) return; ST.aberta = m; ST.aba = "trilha"; window.__trilhaAbrir = { m, g, e }; }
  window.LAComp.Missoes = { render, irEtapa, MISSOES, parar() { parar(); if (window.LAComp.Trilha) window.LAComp.Trilha.sair(); }, sair() { parar(); } };
})();
