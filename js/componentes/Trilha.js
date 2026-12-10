/* Trilha das missões (PISM 1 e ENEM) — caminho de etapas, no estilo de jogo de idiomas:
   - Dois guias: "Guia do ano" (fevereiro a novembro) e "Reta final" (6 semanas). Dados em missoes/<missão>/trilha.json.
   - Cada etapa: o que estudar (com atalho para a página do livro na Biblioteca) + treino com questões reais da prova.
   - Guias de base (g.base "total" ou "misto"): treino em níveis crescentes com acervos mais fáceis (base.json).
   - Acertou 60% ou mais → etapa concluída: estrelas, XP, ofensiva (dias seguidos) e animação de comemoração.
   - O progresso fica na conta (documento "trilha").
   Integração: LAComp.Trilha.render(container, app, cfg) — app: { esc, md, ler, gravar, toast, irLivro(id, pag) };
   cfg: { id, dir, arq (arquivo de questões), filtro(q), rotulo } — sem cfg, abre a do PISM 1. */
(function () {
  "use strict";
  let APP = null, BOX = null;
  const PISM1 = { id: "pism1", dir: "missoes/pism1", arq: "pism", filtro: q => q.mo === "I", rotulo: "PISM" };
  let CFG = PISM1;
  const ST = { dados: {}, prog: null, guia: {}, questoes: {}, quiz: null, videos: {}, base: {}, raiox: {} };
  const esc = s => APP.esc(s);
  const L = "ABCDE";
  const AREA = { mat: "matematica", fis: "natureza", qui: "natureza", bio: "natureza", his: "humanas", geo: "humanas", fil: "humanas", soc: "humanas", por: "linguagens", lit: "linguagens", art: "linguagens", edf: "linguagens", tic: "linguagens", ing: "linguagens", esp: "linguagens" };
  const NOME = { mat: "Matemática", por: "Português", lit: "Literatura", fis: "Física", qui: "Química", bio: "Biologia", his: "História", geo: "Geografia", fil: "Filosofia", soc: "Sociologia", art: "Artes", edf: "Educação Física", tic: "Tecnologias da informação", ing: "Inglês", esp: "Espanhol" };
  const ICO = { mat: "➗", por: "📖", lit: "✒️", fis: "🚀", qui: "⚗️", bio: "🧬", his: "🏛️", geo: "🌍", fil: "🦉", soc: "🤝", art: "🎨", edf: "⚽", tic: "💻", ing: "🇬🇧", esp: "🇪🇸", desafio: "⚔️", simulado: "📝", trofeu: "🏆", tarefa: "✅" };
  const lista_m = m => Array.isArray(m) ? m : [m];
  const icoDe = e => e.ic || ICO[e.tipo === "licao" ? lista_m(e.m)[0] : e.tipo] || "⭐";
  const ONDA = [0, 55, 85, 55, 0, -55, -85, -55];
  const hoje = () => { const d = new Date(); return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); };

  /* ---------- dados e progresso ---------- */
  async function carregar() {
    const id = CFG.id;
    if (!ST.dados[id]) { const r = await fetch(CFG.dir + "/trilha.json"); if (!r.ok) throw new Error(r.status); ST.dados[id] = await r.json(); }
    if (!ST.prog) { let d = null; try { d = await APP.ler("trilha"); } catch (e) { } ST.prog = (d && typeof d === "object") ? d : {}; }
    const p = ST.prog[id] = ST.prog[id] || {}; p.lib = p.lib || {}; p.dias = p.dias || []; p.xp = p.xp || 0; p.vis = p.vis || {};
    const ids = ST.dados[id].guias.map(g => g.id); ids.forEach(k => { p[k] = p[k] || {}; });   // cada guia (ex.: ano/final ou base/consolida/final) guarda o seu progresso
    if (!ST.guia[id]) { let g = null; try { g = localStorage.getItem(chaveGuia()); } catch (e) { } ST.guia[id] = ids.includes(g) ? g : ids[0]; }
  }
  const chaveGuia = () => "la_trilha_guia" + (CFG.id === "pism1" ? "" : "_" + CFG.id);
  const DADOS = () => ST.dados[CFG.id];
  const P = () => ST.prog[CFG.id];
  function salvar() { try { APP.gravar("trilha", ST.prog); } catch (e) { } }
  function guiaAtual() { return DADOS().guias.find(g => g.id === ST.guia[CFG.id]) || DADOS().guias[0]; }
  function etapasDe(g) { const out = []; g.unidades.forEach((u, ui) => u.etapas.forEach((e, ei) => out.push({ e, u, ui, ei }))); return out; }
  const feito = (gid, id) => P()[gid][id];
  function ofensiva() {
    const ds = new Set(P().dias); let n = 0; const d = new Date();
    if (!ds.has(hoje())) d.setDate(d.getDate() - 1);   // a ofensiva só quebra se ontem também ficou sem estudar
    for (;;) { const k = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); if (!ds.has(k)) break; n++; d.setDate(d.getDate() - 1); }
    return n;
  }
  // etapa liberada: a primeira; a seguinte de uma concluída; ou a primeira de uma unidade que a pessoa escolheu começar
  function estado(g, lista, i) {
    const { e, ui, ei } = lista[i];
    if (feito(g.id, e.id)) return "feito";
    if (i === 0) return "atual";
    const ant = lista[i - 1];
    if (feito(g.id, ant.e.id)) return "atual";
    if (ei === 0 && P().lib[g.id + ":" + ui]) return "atual";
    if (ei > 0 && P().lib[g.id + ":" + ui] && lista.slice(i - ei, i).every(x => feito(g.id, x.e.id))) return "atual";
    return "bloq";
  }

  /* ---------- caminho ---------- */
  async function render(box, app, cfg) {
    APP = app; BOX = box; CFG = cfg || PISM1;
    BOX.innerHTML = `<div class="card">Carregando a trilha…</div>`;
    try { await carregar(); } catch (e) { BOX.innerHTML = `<div class="card"><b>Não foi possível abrir a trilha.</b> <span class="small muted">Confira a internet e tente de novo.</span></div>`; return; }
    caminho();
  }
  function caminho(focoId) {
    const g = guiaAtual(), lista = etapasDe(g), p = P();
    if (!ST.prog._ativa || ST.prog._ativa.m !== CFG.id || ST.prog._ativa.g !== g.id) { ST.prog._ativa = { m: CFG.id, g: g.id, em: Date.now() }; salvar(); }
    if (APP.missaoAtiva) APP.missaoAtiva(ST.prog);
    const nFeitas = lista.filter(x => feito(g.id, x.e.id)).length, estrelas = DADOS().guias.reduce((s, gg) => s + Object.values(p[gg.id] || {}).reduce((t, x) => t + (x.e || 0), 0), 0);
    const pct = Math.round(100 * nFeitas / lista.length);
    let i = 0, atualId = null;
    const uns = g.unidades.map((u, ui) => {
      const ini = i; const nos = u.etapas.map((e, ei) => {
        const k = i++, est = estado(g, lista, k); if (est === "atual" && !atualId) atualId = e.id;
        const f = feito(g.id, e.id), ic = icoDe(e);
        return `<div class="tr-no-l" style="--dx:${ONDA[k % ONDA.length]}px">
          ${est === "atual" && atualId === e.id ? `<span class="tr-balao">${nFeitas ? "CONTINUAR" : "COMEÇAR"}</span>` : ""}
          <button type="button" class="tr-no ${est} t-${e.tipo}" style="--cor:${u.cor}" data-no="${k}" aria-label="${esc(e.titulo)}${est === "bloq" ? " (bloqueada)" : est === "feito" ? " (concluída)" : ""}">
            <span class="tr-ic">${est === "bloq" ? "🔒" : ic}</span></button>
          ${f ? `<span class="tr-est">${"★".repeat(f.e || 1)}${"☆".repeat(3 - (f.e || 1))}</span>` : ""}
          <span class="tr-rot">${esc(e.titulo)}</span></div>`;
      }).join("");
      const feitasU = u.etapas.filter(e => feito(g.id, e.id)).length, alcançada = estado(g, lista, ini) !== "bloq";
      return `<section class="tr-unid" style="--cor:${u.cor}">
        <div class="tr-cab"><div><small>Unidade ${ui + 1}</small><b>${esc(u.titulo)}</b><span>${feitasU}/${u.etapas.length} etapas</span></div>
          ${!alcançada ? `<button type="button" class="btn sm tr-pular" data-lib="${ui}">Começar daqui</button>` : feitasU === u.etapas.length ? `<span class="tr-ok">🏆</span>` : ""}</div>
        <div class="tr-nos">${nos}</div></section>`;
    }).join("");
    BOX.innerHTML = `<div class="tr">
      <div class="tr-topo">
        <div class="tr-guias" role="tablist">${DADOS().guias.map(x => `<button type="button" role="tab" class="qb-chip ${x.id === g.id ? "on" : ""}" aria-selected="${x.id === g.id}" data-guia="${x.id}">${x.icone} ${esc(x.nome)}</button>`).join("")}</div>
        <div class="tr-stats"><span title="Dias seguidos estudando na trilha">🔥 <b>${ofensiva()}</b></span><span title="Pontos de experiência">⚡ <b>${p.xp}</b> XP</span><span title="Estrelas">⭐ <b>${estrelas}</b></span><span title="Progresso deste guia">🎯 <b>${pct}%</b></span></div>
      </div>
      <p class="small muted tr-sub">${esc(g.sub)}</p>
      ${g.base ? nivCartao(g) : ""}
      <div class="tr-fixa" role="progressbar" aria-label="Progresso de ${esc(g.nome)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}"><span class="tr-fixa-g">${g.icone} ${esc(g.nome)}</span><div class="tr-barra"><span style="width:${pct}%"></span></div><b>${pct}%</b><small>${nFeitas}/${lista.length}</small></div>
      ${uns}
    </div>`;
    BOX.querySelectorAll("[data-guia]").forEach(b => b.onclick = () => { ST.guia[CFG.id] = b.dataset.guia; try { localStorage.setItem(chaveGuia(), b.dataset.guia); } catch (e) { } caminho(); });
    BOX.querySelectorAll("[data-no]").forEach(b => b.onclick = () => abrirEtapa(g, lista, +b.dataset.no));
    BOX.querySelectorAll("[data-niv]").forEach(b => b.onclick = () => nivInicio(g));
    BOX.querySelectorAll("[data-lib]").forEach(b => b.onclick = () => {
      if (!confirm("Começar a trilha por esta unidade? As anteriores continuam abertas para você fazer quando quiser.")) return;
      P().lib[g.id + ":" + b.dataset.lib] = true; salvar(); caminho();
    });
    const ped = window.__trilhaAbrir; if (ped && ped.m === CFG.id) { window.__trilhaAbrir = null;
      if (ped.g && ped.g !== g.id && DADOS().guias.some(x => x.id === ped.g)) { ST.guia[CFG.id] = ped.g; try { localStorage.setItem(chaveGuia(), ped.g); } catch (e) { } window.__trilhaAbrir = { m: ped.m, e: ped.e }; caminho(); return; }
      const k = lista.findIndex(x => x.e.id === ped.e); if (k >= 0) setTimeout(() => abrirEtapa(g, lista, k, true), 120); }
    const alvo = BOX.querySelector(focoId ? `.tr-no[data-no="${lista.findIndex(x => x.e.id === focoId)}"]` : ".tr-no.atual");
    if (alvo) setTimeout(() => { try { alvo.scrollIntoView({ block: "center", behavior: focoId ? "smooth" : "auto" }); } catch (e) { } if (focoId) alvo.classList.add("tr-pulo"); }, 60);
  }

  /* ---------- folha da etapa ---------- */
  // trava a rolagem da página atrás enquanto houver folha, treino, vídeo ou comemoração aberta
  // (sem isso, o dedo arrasta a trilha inteira por trás da folha e parece que a tela rola sem fim)
  function travar() {
    const aberto = !!(document.getElementById("tr-folha") || document.getElementById("tr-quiz") || document.getElementById("tr-player") || document.querySelector(".tr-festa"));
    document.documentElement.classList.toggle("tr-sem-rolagem", aberto);
  }
  function folha(html) {
    fecharFolha();
    const f = document.createElement("div"); f.className = "tr-folha-fundo"; f.id = "tr-folha";
    f.innerHTML = `<div class="tr-folha" role="dialog" aria-modal="true">${html}</div>`;
    f.addEventListener("click", e => { if (e.target === f) fecharFolha(); });
    document.body.appendChild(f); travar(); return f.firstElementChild;
  }
  function fecharFolha() { const f = document.getElementById("tr-folha"); if (f) f.remove(); travar(); }
  function abrirEtapa(g, lista, k, daSemana) {
    const { e, u } = lista[k], est = estado(g, lista, k), f = feito(g.id, e.id);
    if (est === "bloq" && !daSemana) { APP.toast("Conclua a etapa anterior para abrir esta. Ou toque em “Começar daqui” no topo da unidade."); return; }
    const mats = [...new Set(lista_m(e.m || []))].map(m => NOME[m] || m).join(e.tipo === "licao" ? " ou " : ", ");
    const el = folha(`<div class="tr-f-cab" style="--cor:${u.cor}"><span class="tr-f-ic">${icoDe(e)}</span><div><small>${esc(u.titulo)}</small><h3>${esc(e.titulo)}</h3><span class="small">${esc(mats || "")}</span></div></div>
      <p>${esc(e.dica || "")}</p>
      ${e.tipo === "licao" || e.tipo === "desafio" ? `<ol class="tr-roteiro" aria-label="Como fazer esta etapa">
        <li><b>Assista</b><span>${e.tipo === "licao" ? "uma videoaula do assunto (lista abaixo)" : "o resumo das lições da unidade (abaixo)"}${e.livro ? " ou estude no livro" : ""}</span></li>
        <li class="${f ? "ok" : ""}"><b>Treine</b><span>${g.base ? `${e.n} questões oficiais em níveis crescentes: fundamento (ENCCEJA), base e ponte${g.base === "misto" ? ` e, no fim, uma da prova ${esc(CFG.rotulo)}` : `; as provas da ${esc(CFG.rotulo)} ficam para a Consolidação`}` : `${e.n} questões oficiais`}; acerte 60% para concluir${f ? (f.niv ? " · ✓ pulada pelo Nivelamento Logic" : ` · ✓ ${f.a}/${f.n}`) : ""}</span></li>
        <li data-rot-banco><b>Reforce no banco</b><span>mais questões desses assuntos; os erros vão para o Caderno de Erros</span>${CFG.banco && (e.t || []).length ? `<button type="button" class="btn sm ghost" data-banco>Abrir no banco</button>` : ""}</li></ol>` : ""}
      ${f ? `<p class="small">Você já concluiu: ${"★".repeat(f.e || 1)} · ${f.a}/${f.n} acertos. Pode refazer para ganhar mais estrelas.</p>` : ""}
      <div class="tr-f-bts">
        ${e.livro ? `<button type="button" class="btn" data-livro>📖 Estudar no livro (p. ${e.livro[1]})</button>` : ""}
        ${e.tipo === "tarefa" ? `${(e.itens || []).length ? `<ul class="tr-tarefa">${e.itens.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}${e.acao === "simulados" ? `<button type="button" class="btn" data-acao>📝 Abrir os simulados</button>` : ""}<button type="button" class="btn primary" data-tarefa>✅ Concluí esta tarefa</button>`
        : e.tipo === "trofeu" ? `<button type="button" class="btn primary" data-trofeu>🏆 Receber o troféu</button>` : `<button type="button" class="btn primary" data-ir>${e.tipo === "simulado" ? "📝 Começar simulado" : e.tipo === "desafio" ? "⚔️ Começar desafio" : "🎯 Começar treino"} · ${e.n} questões</button>`}
        <button type="button" class="btn ghost" data-x>Agora não</button></div>
      ${e.tipo !== "trofeu" && e.tipo !== "tarefa" ? `<p class="small muted tr-banco" hidden></p>` : ""}
      ${e.tipo === "licao" || e.tipo === "desafio" ? `<div class="tr-vid" data-vid></div>` : ""}`);
    el.querySelector("[data-x]").onclick = fecharFolha;
    const vb = el.querySelector("[data-vid]"); if (vb) Videos.montar(vb, g, lista, k);
    const hb = el.querySelector(".tr-banco"); if (hb) historicoEtapa(e).then(h => {
      if (!h || !h.feitas || !hb.isConnected) return;
      hb.hidden = false; const rb = el.querySelector("[data-rot-banco]"); if (rb) rb.classList.add("ok");
      hb.textContent = `No banco de questões você já resolveu ${h.feitas} ${h.feitas === 1 ? "questão" : "questões"} destes assuntos (${Math.round(100 * h.certas / h.feitas)}% de acerto)${h.pend ? ` e ${h.pend} ${h.pend === 1 ? "está" : "estão"} no caderno de erros` : ""}. O treino mostra primeiro as que você ainda não fez.`;
    });
    const bb = el.querySelector("[data-banco]"); if (bb) bb.onclick = () => { fecharFolha(); APP.irBanco(Object.assign({}, CFG.banco, { m: lista_m(e.m || [])[0] || "", t: e.tipo === "licao" ? (e.t || [])[0] || "" : "" })); };
    const lv = el.querySelector("[data-livro]"); if (lv) lv.onclick = () => { fecharFolha(); APP.irLivro(e.livro[0], e.livro[1]); };
    const ir = el.querySelector("[data-ir]"); if (ir) ir.onclick = () => { fecharFolha(); iniciarTreino(g, lista, k); };
    const tr = el.querySelector("[data-trofeu]"); if (tr) tr.onclick = () => { fecharFolha(); concluir(g, lista, k, 1, 1, true); };
    const ta = el.querySelector("[data-tarefa]"); if (ta) ta.onclick = () => { fecharFolha(); concluir(g, lista, k, 1, 1, "tarefa"); };
    const ac = el.querySelector("[data-acao]"); if (ac) ac.onclick = () => { fecharFolha(); if (APP.irSimulados) APP.irSimulados(); };
  }

  /* ---------- videoaulas recomendadas ----------
     missoes/<missão>/videos.json (gerado pela curadoria): { nicho, canais:{chave:nome}, matriz:{matéria:[chaves]},
     etapas:{ idDaLição: [{v: id do vídeo, t: título, c: canal, ch: chave do canal, s: segundos, emb?: false}] } }.
     Lição sem vídeo cadastrado (ou arquivo ausente) → cartões de busca no YouTube com o assunto + canal recomendado.
     Desafio → junta o 1º vídeo de cada lição da mesma unidade. "Assistido" fica no progresso da trilha (p.vis). */
  const Videos = (function () {
    // matriz reserva (a mesma da curadoria), usada só se o videos.json não carregar
    const RESERVA = {
      militar: { mat: ["Universo Narrado", "Equaciona com Paulo Pereira", "Professor Ferretto"], fis: ["Universo Narrado", "Física com Boaro", "Prof. Renato Brito"], qui: ["Química do Monstro", "Prof. Gabriel Cabral"], ing: ["Teacher Murilo", "Inglês com Gringos"], por: ["Português com Noslen", "Prof. Leo (Português)"] },
      vestibular: { mat: ["Professor Ferretto", "Gis com Giz"], fis: ["Física Total (Ivys Urquiza)", "Física com Boaro"], qui: ["Química Simples", "Química do Monstro"], bio: ["Biologia Total (Jubilut)", "Prof. Guilherme Goulart", "Samuel Cunha"], his: ["Se Liga nessa História", "Parabólica (Pedro Rennó)"], geo: ["Parabólica (Pedro Rennó)", "Se Liga nessa História"], por: ["Português com Noslen", "Redação e Gramática Zica"], lit: ["Português com Noslen", "Redação e Gramática Zica"], ing: ["Teacher Murilo", "Inglês com Gringos"], fil: ["Se Liga nessa História"], soc: ["Parabólica (Pedro Rennó)"] },
    };
    const nichoPadrao = () => ["en", "efomm", "afa", "espcex", "ita", "ime"].includes(CFG.id) ? "militar" : "vestibular";
    const busca = q => "https://www.youtube.com/results?search_query=" + encodeURIComponent(q);
    const assistir = v => "https://www.youtube.com/watch?v=" + v;
    const dur = s => !s ? "" : s >= 3600 ? `${Math.floor(s / 3600)}h${String(Math.round(s % 3600 / 60)).padStart(2, "0")}` : `${Math.round(s / 60)} min`;
    const sigla = n => n.replace(/^(Prof\.?|Professor|Teacher)\s+/i, "").split(/\s+/).filter(w => w.length > 2 || /^[A-Z]/.test(w)).slice(0, 2).map(w => w[0]).join("").toUpperCase();
    const corCanal = n => { let h = 0; for (const c of n) h = (h * 31 + c.charCodeAt(0)) % 360; return `hsl(${h} 55% 45%)`; };

    async function dados() {
      const id = CFG.id; if (id in ST.videos) return ST.videos[id];
      try { const r = await fetch(CFG.dir + "/videos.json"); ST.videos[id] = r.ok ? await r.json() : null; } catch (e) { ST.videos[id] = null; }
      return ST.videos[id];
    }
    function canaisDe(d, m) {
      if (d && d.matriz && d.matriz[m]) return d.matriz[m].map(k => d.canais[k]).filter(Boolean);
      return (RESERVA[(d && d.nicho) || nichoPadrao()][m] || []);
    }
    function lista(d, g, lst, k) {
      const { e, u } = lst[k];
      if (e.tipo === "licao") {
        const vs = (d && d.etapas && d.etapas[e.id]) || [];
        const buscas = vs.length >= 2 ? [] : [...new Set(lista_m(e.m))].flatMap(m => canaisDe(d, m).slice(0, 2 - vs.length).map(c => ({ busca: true, t: e.titulo, c, m })));
        return vs.concat(buscas);
      }
      // desafio: revisão das lições da unidade
      const out = [];
      u.etapas.filter(x => x.tipo === "licao").forEach(x => { const v = d && d.etapas && (d.etapas[x.id] || [])[0]; if (v) out.push(Object.assign({ licao: x.titulo }, v)); });
      return out.slice(0, 5);
    }
    async function montar(box, g, lst, k) {
      const d = await dados(); if (!box.isConnected) return;
      const vs = lista(d, g, lst, k); if (!vs.length) { box.remove(); return; }
      const vis = P().vis, nAss = () => vs.filter(v => v.v && vis[v.v]).length, comId = vs.filter(v => v.v).length;
      const cont = () => `${vs.length} ${vs.length === 1 ? "aula sugerida" : "aulas sugeridas"}${comId ? ` · ${nAss()}/${comId} assistida${nAss() === 1 ? "" : "s"}` : ""}`;
      box.innerHTML = `<button type="button" class="tr-vid-cab" aria-expanded="false" aria-controls="tr-vid-corpo">
          <span class="tr-vid-play" aria-hidden="true"><svg viewBox="0 0 24 24" width="18" height="18"><path d="M8 5.5v13l11-6.5z" fill="currentColor"/></svg></span>
          <span class="tr-vid-tit"><b>Videoaulas recomendadas</b><small data-cont>${cont()}</small></span>
          <span class="tr-vid-seta" aria-hidden="true">⌄</span></button>
        <div class="tr-vid-corpo" id="tr-vid-corpo"><div class="tr-vid-in">
          ${vs.map((v, i) => cartao(v, i)).join("")}
          <p class="small muted tr-vid-nota">Aulas de canais especialistas do YouTube, escolhidas pelo assunto da etapa${d && d.nicho === "militar" ? " e pelo nível das provas militares" : ""}. Os vídeos são dos próprios canais.</p>
        </div></div>`;
      const cab = box.querySelector(".tr-vid-cab");
      cab.onclick = () => { const ab = box.classList.toggle("aberto"); cab.setAttribute("aria-expanded", ab); };
      const atualizar = () => { const c = box.querySelector("[data-cont]"); if (c) c.textContent = cont(); };
      box.querySelectorAll("[data-ver]").forEach(b => b.onclick = () => player(vs[+b.dataset.ver], () => { marcar(vs[+b.dataset.ver].v, true, box); atualizar(); }));
      box.querySelectorAll("[data-ass]").forEach(c => c.onchange = () => { marcar(c.dataset.ass, c.checked, box); atualizar(); });
    }
    function cartao(v, i) {
      if (v.busca) return `<div class="tr-vc busca">
          <a class="tr-vc-capa" href="${busca(v.t + " " + v.c)}" target="_blank" rel="noopener" aria-label="Buscar no YouTube"><span>🔎</span></a>
          <div class="tr-vc-info"><b class="tr-vc-t">${esc(v.t)}: aulas no canal ${esc(v.c)}</b>
            <span class="tr-vc-canal"><i style="--cc:${corCanal(v.c)}">${esc(sigla(v.c))}</i>${esc(v.c)} <em title="Canal recomendado para esta trilha">✓ recomendado</em></span>
            <div class="tr-vc-bts"><a class="btn sm" href="${busca(v.t + " " + v.c)}" target="_blank" rel="noopener">Buscar no YouTube ↗</a></div></div></div>`;
      const ass = !!P().vis[v.v];
      return `<div class="tr-vc ${ass ? "visto" : ""}" data-vc="${esc(v.v)}">
          <button type="button" class="tr-vc-capa" data-ver="${i}" aria-label="Assistir: ${esc(v.t)}" ${v.emb === false ? "hidden" : ""}>
            <img src="https://i.ytimg.com/vi/${encodeURIComponent(v.v)}/mqdefault.jpg" alt="" loading="lazy"><span class="tr-vc-pl">▶</span>${v.s ? `<small>${dur(v.s)}</small>` : ""}</button>
          ${v.emb === false ? `<a class="tr-vc-capa" href="${assistir(v.v)}" target="_blank" rel="noopener"><img src="https://i.ytimg.com/vi/${encodeURIComponent(v.v)}/mqdefault.jpg" alt="" loading="lazy"><span class="tr-vc-pl">↗</span></a>` : ""}
          <div class="tr-vc-info">${v.licao ? `<small class="muted">${esc(v.licao)}</small>` : ""}<b class="tr-vc-t">${esc(v.t)}</b>
            <span class="tr-vc-canal"><i style="--cc:${corCanal(v.c)}">${esc(sigla(v.c))}</i>${esc(v.c)} <em title="Canal recomendado para esta trilha">✓ recomendado</em></span>
            <div class="tr-vc-bts">${v.emb === false ? "" : `<button type="button" class="btn sm primary" data-ver="${i}">▶ Assistir aqui</button>`}
              <a class="btn sm ghost" href="${assistir(v.v)}" target="_blank" rel="noopener">Abrir no YouTube ↗</a>
              <label class="tr-vc-ass"><input type="checkbox" data-ass="${esc(v.v)}" ${ass ? "checked" : ""}> Assistido</label></div></div></div>`;
    }
    function marcar(v, sim, box) {
      const p = P(); if (sim) p.vis[v] = hoje(); else delete p.vis[v]; salvar();
      (box || document).querySelectorAll(`[data-vc="${CSS.escape(v)}"]`).forEach(c => { c.classList.toggle("visto", sim); const ck = c.querySelector("[data-ass]"); if (ck) ck.checked = sim; });
    }
    function player(v, aoMarcar) {
      fecharPlayer();
      const f = document.createElement("div"); f.className = "tr-pl-fundo"; f.id = "tr-player";
      f.innerHTML = `<div class="tr-pl" role="dialog" aria-modal="true" aria-label="${esc(v.t)}">
          <div class="tr-pl-topo"><div><b>${esc(v.t)}</b><small>${esc(v.c)}</small></div><button type="button" class="tr-pl-x" aria-label="Fechar vídeo">✕</button></div>
          <div class="tr-pl-tela"><iframe src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(v.v)}?autoplay=1&rel=0&modestbranding=1&playsinline=1" title="${esc(v.t)}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe></div>
          <div class="tr-pl-pe"><a class="btn sm ghost" href="${assistir(v.v)}" target="_blank" rel="noopener">Abrir no YouTube ↗</a>
            <button type="button" class="btn sm primary" data-feito>${P().vis[v.v] ? "✓ Já assistida" : "Marcar como assistida"}</button></div></div>`;
      const fechar = () => fecharPlayer();
      f.addEventListener("click", e => { if (e.target === f) fechar(); });
      f.querySelector(".tr-pl-x").onclick = fechar;
      f.querySelector("[data-feito]").onclick = () => { aoMarcar(); fechar(); APP.toast("Aula marcada como assistida."); };
      f._esc = e => { if (e.key === "Escape") fechar(); }; document.addEventListener("keydown", f._esc);
      document.body.appendChild(f); travar(); setTimeout(() => f.querySelector(".tr-pl-x").focus(), 50);
    }
    function fecharPlayer() { const f = document.getElementById("tr-player"); if (f) { document.removeEventListener("keydown", f._esc); f.remove(); } travar(); }
    return { montar, fecharPlayer };
  })();

  /* ---------- treino (perguntas) ---------- */
  async function questoes(area) {
    const k = CFG.id + ":" + area;
    if (ST.questoes[k]) return ST.questoes[k];
    const r = await fetch(`questoes/${CFG.arq}-${area}.json`); if (!r.ok) throw new Error(r.status);
    return (ST.questoes[k] = (await r.json()).filter(q => CFG.filtro(q) && Number.isInteger(q.r)));
  }
  const embaralhar = a => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  /* ---------- ligação com o Banco de questões ----------
     O banco guarda cada resposta por id da questão (doc "questoes": r[id] = [alternativa, acertou, quando]).
     A trilha usa as mesmas questões e os mesmos ids: o que se responde aqui entra no banco (caderno de erros,
     estatísticas, questões do dia) e o que já foi feito no banco muda a ordem do treino. */
  async function historico() { try { return (APP.historico && await APP.historico()) || {}; } catch (e) { return {}; } }
  // ordem do treino: primeiro as que a pessoa nunca fez, depois as que errou, por último as que já acertou
  function porHistorico(lista, h) {
    const peso = q => { const r = h[q.id]; return !r ? 0 : r[1] ? 2 : 1; };
    return lista.map((q, i) => [peso(q), i, q]).sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(x => x[2]);
  }
  async function historicoEtapa(e) {
    try {
      const h = await historico(); if (!Object.keys(h).length) return null;
      const ms = [...new Set(lista_m(e.m || []))]; let feitas = 0, certas = 0, pend = 0;
      for (const m of ms) for (const q of (await questoes(AREA[m])).filter(q => q.m === m && (e.tipo !== "licao" || e.t.includes(q.t)))) {
        const r = h[q.id]; if (!r) continue; feitas++; if (r[1]) certas++; else pend++;
      }
      return { feitas, certas, pend };
    } catch (x) { return null; }
  }
  /* ---------- base sólida: nas guias de base o treino usa acervos públicos mais fáceis do mesmo assunto
     (missoes/<id>/base.json, gerado por ferramentas/base_trilha.py), em níveis crescentes; a prova-alvo fica para depois ---------- */
  const ROT = { encceja: "ENCCEJA", enem: "ENEM", epcar: "EPCAR", cn: "Colégio Naval", esa: "ESA", eear: "EEAR", espcex: "EsPCEx", pas: "PAS", pism: "PISM", afa: "AFA", efomm: "EFOMM", en: "Escola Naval" };
  const NIVEL_ROT = { 1: "fundamento", 2: "base", 3: "ponte" };
  async function baseDados() {
    const id = CFG.id; if (id in ST.base) return ST.base[id];
    try { const r = await fetch(CFG.dir + "/base.json"); ST.base[id] = r.ok ? (await r.json()).licoes : null; } catch (x) { ST.base[id] = null; }
    return ST.base[id];
  }
  const rotuloQ = q => q.lv ? `${ROT[q.p] || q.p} ${q.ano} · ${NIVEL_ROT[q.lv]}` : `${CFG.rotulo} ${q.ano}`;
  async function montarBase(e, g) {
    const B = await baseDados(); if (!B) return null;
    let pools = null;
    if (e.tipo === "licao") pools = B[e.id];
    else { const u = g.unidades.find(u => u.etapas.includes(e)); pools = { 1: [], 2: [], 3: [] }; (u ? u.etapas : []).forEach(x => { const p = B[x.id]; if (p) for (const k of [1, 2, 3]) pools[k].push(...(p[k] || [])); }); }
    if (!pools) return null;
    const h = await historico(), n = e.n || 5, real = g.base === "misto" && e.tipo === "licao" ? 1 : 0;
    const cota = e.tipo === "licao" ? { 1: 2, 2: 2, 3: Math.max(0, n - 4 - real) } : { 1: 1, 2: Math.floor(n / 2), 3: n - 1 - Math.floor(n / 2) };
    const fila = {}, usadas = new Set(), out = [];
    for (const k of [1, 2, 3]) fila[k] = porHistorico(embaralhar((pools[k] || []).slice()), h);
    const tira = k => { while (fila[k].length) { const q = fila[k].shift(); if (!usadas.has(q.id)) { usadas.add(q.id); return q; } } return null; };
    let falta = 0;
    for (const k of [1, 2, 3]) for (let i = 0; i < cota[k]; i++) { const q = tira(k); if (q) out.push(q); else falta++; }
    for (const k of [2, 3, 1]) while (falta > 0) { const q = tira(k); if (!q) break; out.push(q); falta--; }
    out.sort((a, b) => a.lv - b.lv);
    if (real + falta > 0) { const r = (await montarReal(e)).filter(q => !usadas.has(q.id)).slice(0, real + falta); out.push(...r); }
    return out.slice(0, n);
  }
  async function montar(e, g) {
    if (g && g.base && (e.tipo === "licao" || (e.tipo === "desafio" && g.base === "total"))) { const b = await montarBase(e, g); if (b && b.length) return b; }
    return montarReal(e);
  }
  async function montarReal(e) {
    const ms = lista_m(e.m), h = await historico();
    const pools = {};
    for (const m of new Set(ms)) pools[m] = porHistorico(embaralhar((await questoes(AREA[m])).filter(q => q.m === m)), h);
    if (e.tipo === "licao") {
      const todas = ms.flatMap(m => pools[m]);
      const certos = porHistorico(embaralhar(todas.filter(q => e.t.includes(q.t))), h), outros = porHistorico(embaralhar(todas.filter(q => !e.t.includes(q.t))), h);
      return certos.concat(outros).slice(0, e.n);
    }
    // matéria repetida na lista = peso maior (ex.: Matemática vale metade do 2º dia do ENEM)
    const out = [], usadas = new Set(), por = Math.ceil(e.n / ms.length), pos = {};
    ms.forEach(m => { let k = 0; for (const q of pools[m].slice(pos[m] || 0)) { pos[m] = (pos[m] || 0) + 1; if (usadas.has(q.id)) continue; usadas.add(q.id); out.push(q); if (++k >= por) break; } });
    return embaralhar(out).slice(0, e.n);
  }
  async function iniciarTreino(g, lista, k) {
    const { e } = lista[k];
    let qs;
    try { qs = await montar(e, g); } catch (x) { APP.toast("Não foi possível carregar as questões. Confira a internet."); return; }
    if (!qs.length) { APP.toast("Ainda não há questões para esta etapa."); return; }
    ST.quiz = { g, lista, k, qs, i: 0, acertos: 0, combo: 0, escolha: null, respondida: false };
    telaQuiz();
  }
  function telaQuiz() {
    const z = ST.quiz, q = z.qs[z.i], e = z.lista[z.k].e;
    const temTexto = (q.a || []).some(a => a && (a[0] || a[1]));
    const fundo = document.getElementById("tr-quiz") || Object.assign(document.createElement("div"), { id: "tr-quiz", className: "tr-quiz" });
    if (!fundo.isConnected) document.body.appendChild(fundo);
    document.documentElement.classList.add("tr-sem-rolagem");
    fundo.innerHTML = `<div class="tr-q-topo"><button type="button" class="tr-q-x" aria-label="Sair do treino">✕</button>
        <div class="tr-q-prog"><span style="width:${Math.round(100 * z.i / z.qs.length)}%"></span></div>
        <span class="tr-q-combo ${z.combo >= 2 ? "on" : ""}">🔥 ${z.combo}</span></div>
      <div class="tr-q-corpo"><small class="muted">${esc(e.titulo)} · questão ${z.i + 1} de ${z.qs.length} · ${esc(rotuloQ(q))}</small>
        <div class="tr-q-enun">${APP.md(q.c)}${q.i ? APP.md(q.i) : ""}</div></div>
      ${temTexto ? `<div class="tr-q-alts tr-q-alts-t" role="group" aria-label="Alternativas">${(q.a || []).map((a, i) => `<button type="button" class="tr-alt tr-alt-t" data-alt="${i}"><b>${L[i]}</b><span>${a[0] ? APP.md(a[0]) : ""}${a[1] ? `<img src="${esc(a[1])}" alt="Alternativa ${L[i]}" loading="lazy">` : ""}</span></button>`).join("")}</div>`
        : `<div class="tr-q-alts" role="group" aria-label="Alternativas">${L.slice(0, (q.a || []).length || 5).split("").map((l, i) => `<button type="button" class="tr-alt" data-alt="${i}">${l}</button>`).join("")}</div>`}
      <div class="tr-q-pe" id="tr-pe"><button type="button" class="btn primary tr-verif" disabled>Verificar</button></div>`;
    fundo.querySelector(".tr-q-x").onclick = () => { if (z.i === 0 || confirm("Sair do treino? O progresso desta etapa não será salvo.")) sairQuiz(); };
    fundo.querySelectorAll("[data-alt]").forEach(b => b.onclick = () => {
      if (z.respondida) return; z.escolha = +b.dataset.alt;
      fundo.querySelectorAll("[data-alt]").forEach(x => x.classList.toggle("sel", x === b));
      fundo.querySelector(".tr-verif").disabled = false; som("toque");
    });
    fundo.querySelector(".tr-verif").onclick = verificar;
    fundo.scrollTop = 0;
  }
  function verificar() {
    const z = ST.quiz, q = z.qs[z.i], fundo = document.getElementById("tr-quiz"); if (!z || z.respondida || z.escolha == null) return;
    z.respondida = true; const ok = z.escolha === q.r; (z.res = z.res || []).push(ok);
    try { if (APP.registrar) APP.registrar(q, z.escolha); } catch (e) { }   // conta no banco de questões, no caderno de erros e nas estatísticas
    if (ok) { z.acertos++; z.combo++; } else z.combo = 0;
    fundo.querySelectorAll("[data-alt]").forEach(x => { const i = +x.dataset.alt; x.disabled = true; if (i === q.r) x.classList.add("certa"); else if (i === z.escolha) x.classList.add("errada"); });
    const frases = ["Mandou bem!", "Isso aí!", "Perfeito!", "Arrasou!", "Excelente!"];
    const pe = fundo.querySelector("#tr-pe"); pe.className = "tr-q-pe " + (ok ? "ok" : "erro");
    pe.innerHTML = `<div class="tr-fb"><b>${ok ? (z.combo >= 3 ? `🔥 ${z.combo} seguidas!` : frases[Math.floor(Math.random() * frases.length)]) : "Quase!"}</b><span>${ok ? "+10 XP" : `Resposta certa: ${L[q.r]}`}</span></div>
      <button type="button" class="btn primary tr-cont">Continuar</button>`;
    // resolução comentada: explicação escrita, vídeo de resolução ou busca no YouTube
    const rs = APP.resolucao ? APP.resolucao(q) : null;
    if (rs && (rs.exp || rs.rv || rs.url)) {
      const box = document.createElement("div"); box.className = "tr-resol";
      box.innerHTML = `${rs.exp ? `<details><summary>💡 Ver explicação</summary><div class="tr-resol-exp">${APP.md(rs.exp)}</div></details>` : ""}
        ${rs.rv ? `<button type="button" class="btn sm ghost" data-rv>▶ Resolução em vídeo</button>` : rs.url ? `<a class="btn sm ghost" href="${esc(rs.url)}" target="_blank" rel="noopener">🔎 Resolução no YouTube ↗</a>` : ""}`;
      pe.insertBefore(box, pe.querySelector(".tr-cont"));
      const b = box.querySelector("[data-rv]"); if (b) b.onclick = () => APP.verVideo(q);
    }
    som(ok ? "certo" : "errado");
    fundo.querySelector(".tr-q-combo").outerHTML = `<span class="tr-q-combo ${z.combo >= 2 ? "on" : ""}">🔥 ${z.combo}</span>`;
    const c = pe.querySelector(".tr-cont"); c.focus(); c.onclick = () => { z.i++; z.escolha = null; z.respondida = false; if (z.i < z.qs.length) telaQuiz(); else resultado(); };
  }
  function sairQuiz() { const f = document.getElementById("tr-quiz"); if (f) f.remove(); ST.quiz = null; travar(); }
  function resultado() {
    const z = ST.quiz, n = z.qs.length, pct = z.acertos / n;
    if (z.niv) { sairQuiz(); nivResultado(z); return; }
    sairQuiz();
    if (pct >= 0.6) concluir(z.g, z.lista, z.k, z.acertos, n, false);
    else {
      som("errado");
      const el = folha(`<div class="tr-falhou"><div class="tr-masc triste">🤔</div><h3>Quase lá!</h3><p>Você acertou <b>${z.acertos} de ${n}</b>. Precisa de ${Math.ceil(0.6 * n)} para concluir esta etapa.</p><p class="small muted">Dica: revise o conteúdo e tente de novo. Cada tentativa é treino.</p></div>
        <div class="tr-f-bts"><button type="button" class="btn primary" data-de-novo>Tentar de novo</button>${z.lista[z.k].e.livro ? `<button type="button" class="btn" data-livro>📖 Revisar no livro</button>` : ""}<button type="button" class="btn ghost" data-x>Voltar à trilha</button></div>`);
      el.querySelector("[data-x]").onclick = fecharFolha;
      el.querySelector("[data-de-novo]").onclick = () => { fecharFolha(); iniciarTreino(z.g, z.lista, z.k); };
      const lv = el.querySelector("[data-livro]"); if (lv) lv.onclick = () => { fecharFolha(); const e = z.lista[z.k].e; APP.irLivro(e.livro[0], e.livro[1]); };
    }
  }

  /* ---------- Nivelamento Logic (opcional) ----------
     Antes da trilha: as matérias com mais lições na guia de base, 4 questões cada, em níveis crescentes
     (fundamento → base → ponte → prova). Pontos 1/2/3/4: 7+ = avançado (pula todas as lições de base da matéria),
     3–6 = intermediário (pula a 1ª metade), até 2 = começa do zero. Fica em P().niv[guia]. */
  const NIV_PTS = [1, 2, 3, 4], NIV_NOME = { ini: "Começando", inter: "Intermediário", avan: "Avançado" };
  // as 4 matérias mais importantes: peso no raio-x da prova (o que mais cai) + metade do nº de lições na guia de base
  async function nivMaterias(g) {
    const c = {}; g.unidades.forEach(u => u.etapas.forEach(e => { if (e.tipo === "licao") { const m = lista_m(e.m)[0]; c[m] = (c[m] || 0) + 1; } }));
    if (!(CFG.id in ST.raiox)) { try { const r = await fetch(CFG.dir + "/raiox.json"); ST.raiox[CFG.id] = r.ok ? await r.json() : null; } catch (x) { ST.raiox[CFG.id] = null; } }
    const peso = {}; ((ST.raiox[CFG.id] || {}).materias || []).forEach(x => peso[x.m] = Math.round(x.p || 0));
    const nota = m => (peso[m] || 0) + c[m] / 2;
    return Object.keys(c).sort((a, b) => nota(b) - nota(a)).slice(0, 4);
  }
  function licoesDa(g, m) { const out = []; g.unidades.forEach(u => u.etapas.forEach(e => { if (e.tipo === "licao" && lista_m(e.m)[0] === m) out.push(e); })); return out; }
  function nivCartao(g) {
    const r = (P().niv || {})[g.id];
    if (r) return `<div class="tr-niv feito"><span class="tr-niv-ic">🧭</span><div><b>Nivelamento Logic</b><span class="small">${Object.entries(r.mats).map(([m, x]) => `${ICO[m] || ""} ${esc(NOME[m] || m)}: <b>${NIV_NOME[x.nivel]}</b>`).join(" · ")}${r.pulou ? ` · ${r.pulou} lições puladas` : ""}</span></div><button type="button" class="btn sm" data-niv>Refazer</button></div>`;
    return `<div class="tr-niv"><span class="tr-niv-ic">🧭</span><div><b>Nivelamento Logic <span class="small muted">· opcional</span></b><span class="small">Um teste rápido nas matérias que mais pesam nesta missão, do fácil ao nível da prova. Se você já domina uma matéria, as lições de base dela são puladas.</span></div><button type="button" class="btn sm primary" data-niv>Fazer o nivelamento</button></div>`;
  }
  async function nivInicio(g) {
    let qs = [], mats = [];
    try {
      const B = await baseDados(), h = await historico(); mats = await nivMaterias(g);
      for (const m of mats) {
        const ls = licoesDa(g, m), pool = { 1: [], 2: [], 3: [] };
        ls.forEach(e => { const p = B && B[e.id]; if (p) for (const k of [1, 2, 3]) pool[k].push(...(p[k] || [])); });
        const escolhidas = [];
        for (const k of [1, 2, 3]) { const q = porHistorico(embaralhar(pool[k].slice()), h)[0]; if (q) escolhidas.push(Object.assign({}, q, { nivK: k - 1, nivM: m })); }
        const reais = porHistorico(embaralhar((await questoes(AREA[m])).filter(q => q.m === m && ls.some(e => (e.t || []).includes(q.t)))), h);
        if (reais[0]) escolhidas.push(Object.assign({}, reais[0], { nivK: 3, nivM: m }));
        qs.push(...escolhidas);
      }
    } catch (x) { APP.toast("Não foi possível carregar o nivelamento. Confira a internet."); return; }
    if (qs.length < 4) { APP.toast("O nivelamento ainda não está disponível para esta missão."); return; }
    const el = folha(`<div class="tr-f-cab" style="--cor:#0ea5e9"><span class="tr-f-ic">🧭</span><div><small>Opcional · ${qs.length} questões</small><h3>Nivelamento Logic</h3><span class="small">${mats.map(m => esc(NOME[m] || m)).join(", ")}</span></div></div>
      <p>Para cada matéria vêm 4 questões, da mais fácil até uma da prova ${esc(CFG.rotulo)}. No fim você vê o seu nível em cada uma e decide se quer pular as lições de base que já domina.</p>
      <p class="small muted">Responda sem consultar: o objetivo é achar o seu ponto de partida, não tirar nota.</p>
      <div class="tr-f-bts"><button type="button" class="btn primary" data-ok>Começar</button><button type="button" class="btn ghost" data-x>Agora não</button></div>`);
    el.querySelector("[data-x]").onclick = fecharFolha;
    el.querySelector("[data-ok]").onclick = () => { fecharFolha(); ST.quiz = { niv: true, g, lista: [{ e: { titulo: "Nivelamento Logic" } }], k: 0, qs, i: 0, acertos: 0, combo: 0, escolha: null, respondida: false, res: [] }; telaQuiz(); };
  }
  function nivResultado(z) {
    const g = z.g, mats = {};
    z.qs.forEach((q, i) => { const x = mats[q.nivM] = mats[q.nivM] || { s: 0, max: 0, a: 0, n: 0 }; x.max += NIV_PTS[q.nivK]; x.n++; if (z.res[i]) { x.s += NIV_PTS[q.nivK]; x.a++; } });
    const pular = [];
    Object.entries(mats).forEach(([m, x]) => {
      x.nivel = x.s >= 7 ? "avan" : x.s >= 3 ? "inter" : "ini";
      const ls = licoesDa(g, m).filter(e => !feito(g.id, e.id)); x.pula = x.nivel === "avan" ? ls : x.nivel === "inter" ? ls.slice(0, Math.floor(ls.length / 2)) : [];
      pular.push(...x.pula);
    });
    som(pular.length ? "certo" : "toque");
    const el = folha(`<div class="tr-f-cab" style="--cor:#0ea5e9"><span class="tr-f-ic">🧭</span><div><small>Resultado</small><h3>Seu ponto de partida</h3><span class="small">${z.acertos} de ${z.qs.length} acertos</span></div></div>
      <div class="tr-niv-res">${Object.entries(mats).map(([m, x]) => `<div class="tr-niv-l n-${x.nivel}"><span>${ICO[m] || ""} <b>${esc(NOME[m] || m)}</b> <small>${x.a}/${x.n}</small></span><span class="tr-niv-b"><i style="width:${Math.round(100 * x.s / (x.max || 1))}%"></i></span><span class="tr-niv-t">${NIV_NOME[x.nivel]}${x.pula.length ? ` · pula ${x.pula.length} ${x.pula.length === 1 ? "lição" : "lições"}` : ""}</span></div>`).join("")}</div>
      <p class="small muted">Avançado: as lições de base da matéria são puladas. Intermediário: pula a primeira metade. Começando: você faz todas, do fundamento em diante. Você pode voltar a qualquer lição pulada quando quiser.</p>
      <div class="tr-f-bts">${pular.length ? `<button type="button" class="btn primary" data-aplica>Pular ${pular.length} ${pular.length === 1 ? "lição" : "lições"} e seguir</button>` : ""}<button type="button" class="btn ${pular.length ? "ghost" : "primary"}" data-so>${pular.length ? "Não pular nada" : "Começar a trilha"}</button></div>`);
    const guarda = n => { const p = P(); p.niv = p.niv || {}; p.niv[g.id] = { em: Date.now(), mats: Object.fromEntries(Object.entries(mats).map(([m, x]) => [m, { s: x.s, nivel: x.nivel }])), pulou: n }; };
    el.querySelector("[data-so]").onclick = () => { guarda(0); salvar(); fecharFolha(); caminho(); };
    const ap = el.querySelector("[data-aplica]");
    if (ap) ap.onclick = () => { const p = P(); pular.forEach(e => { if (!p[g.id][e.id]) p[g.id][e.id] = { e: 1, a: 0, n: 0, d: hoje(), niv: 1 }; }); guarda(pular.length); salvar(); if (APP.missaoAtiva) APP.missaoAtiva(ST.prog); fecharFolha(); caminho(); APP.toast(`${pular.length} lições puladas pelo nivelamento.`); };
  }

  /* ---------- conclusão com comemoração ---------- */
  function concluir(g, lista, k, acertos, n, trofeu) {
    const { e, u } = lista[k], p = P(), antes = p[g.id][e.id], pct = acertos / n;
    const tarefa = trofeu === "tarefa"; if (tarefa) trofeu = false;
    const est = trofeu || tarefa ? 3 : pct >= 0.9 ? 3 : pct >= 0.75 ? 2 : 1;
    const xp = trofeu ? 100 : tarefa ? 40 : acertos * 10 + 20 + (est - 1) * 10;
    const novoDia = !p.dias.includes(hoje());
    p[g.id][e.id] = { e: Math.max(est, (antes && antes.e) || 0), a: acertos, n, d: hoje() };
    p.xp += xp; if (novoDia) p.dias = p.dias.concat(hoje()).slice(-400);
    salvar();
    if (APP.etapaConcluida && !trofeu && !tarefa) { try { APP.etapaConcluida({ m: CFG.id, g: g.id, e: { id: e.id, titulo: e.titulo, tipo: e.tipo, m: e.m, t: e.t || [] }, primeira: !antes, prog: ST.prog }); } catch (er) { console.warn("semana", er); } }
    const fimUnidade = u.etapas.every(x => p[g.id][x.id]) && !(antes);
    comemorar({ titulo: trofeu ? "Trilha concluída!" : fimUnidade ? "Unidade concluída!" : tarefa ? "Tarefa concluída!" : "Etapa concluída!", sub: e.titulo, est, xp, acertos: trofeu || tarefa ? null : acertos, n, ofensiva: ofensiva(), novoDia, grande: trofeu || fimUnidade, cor: u.cor },
      () => { const prox = lista[k + 1]; caminho(prox ? prox.e.id : e.id); });
  }
  function comemorar(o, depois) {
    const f = document.createElement("div"); f.className = "tr-festa" + (o.grande ? " grande" : ""); f.style.setProperty("--cor", o.cor);
    f.innerHTML = `<canvas class="tr-confete"></canvas>
      <div class="tr-festa-c">
        <div class="tr-masc">${o.grande ? "🏆" : "🎉"}</div>
        <h2>${esc(o.titulo)}</h2><p>${esc(o.sub)}</p>
        <div class="tr-estrelas">${[1, 2, 3].map(i => `<span class="tr-estrela ${i <= o.est ? "on" : ""}" style="--d:${0.35 + i * 0.25}s">★</span>`).join("")}</div>
        <div class="tr-ganhos">
          <div class="tr-ganho xp"><small>XP</small><b data-xp>+0</b></div>
          ${o.acertos != null ? `<div class="tr-ganho ac"><small>ACERTOS</small><b>${o.acertos}/${o.n}</b></div>` : ""}
          <div class="tr-ganho of"><small>OFENSIVA</small><b>🔥 ${o.ofensiva}</b></div>
        </div>
        ${o.novoDia ? `<p class="tr-novo-dia">${o.ofensiva > 1 ? `${o.ofensiva} dias seguidos estudando! Continue amanhã.` : "Você começou uma ofensiva! Volte amanhã para mantê-la."}</p>` : ""}
        <button type="button" class="btn primary tr-cont">Continuar</button>
      </div>`;
    document.body.appendChild(f); travar();
    som(o.grande ? "fanfarra" : "vitoria");
    setTimeout(() => [1, 2, 3].forEach(i => { if (i <= o.est) setTimeout(() => som("estrela", i), (0.35 + i * 0.25) * 1000); }), 0);
    const xpEl = f.querySelector("[data-xp]"); let v = 0; const passo = Math.max(1, Math.round(o.xp / 30));
    const t = setInterval(() => { v = Math.min(o.xp, v + passo); xpEl.textContent = "+" + v; if (v >= o.xp) clearInterval(t); }, 40);
    confete(f.querySelector("canvas"), o.grande ? 260 : 140);
    const fechar = () => { clearInterval(t); f.classList.add("saindo"); setTimeout(() => { f.remove(); travar(); depois && depois(); }, 250); };
    const bt = f.querySelector(".tr-cont"); bt.onclick = fechar; setTimeout(() => bt.focus(), 300);
  }
  function confete(cv, qtd) {
    const ctx = cv.getContext("2d"), dpr = Math.min(2, window.devicePixelRatio || 1);
    const W = cv.width = innerWidth * dpr, H = cv.height = innerHeight * dpr;
    const cores = ["#58cc02", "#1cb0f6", "#ff9600", "#ff4b4b", "#ce82ff", "#ffc800"];
    const ps = Array.from({ length: qtd }, () => ({ x: W / 2 + (Math.random() - .5) * W * .3, y: H * .35, vx: (Math.random() - .5) * 18 * dpr, vy: (-Math.random() * 16 - 6) * dpr, r: (4 + Math.random() * 6) * dpr, c: cores[Math.random() * cores.length | 0], a: Math.random() * 6, va: (Math.random() - .5) * .3 }));
    let fim = performance.now() + 3200;
    (function quadro(t) {
      if (!cv.isConnected) return; ctx.clearRect(0, 0, W, H);
      ps.forEach(p => { p.vy += .45 * dpr; p.vx *= .99; p.x += p.vx; p.y += p.vy; p.a += p.va; ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.a); ctx.fillStyle = p.c; ctx.fillRect(-p.r, -p.r / 2, p.r * 2, p.r); ctx.restore(); });
      if (t < fim) requestAnimationFrame(quadro); else ctx.clearRect(0, 0, W, H);
    })(performance.now());
  }
  /* ---------- sons (sintetizados, sem arquivos) ---------- */
  let AC = null;
  function som(tipo, n) {
    try {
      AC = AC || new (window.AudioContext || window.webkitAudioContext)(); if (AC.state === "suspended") AC.resume();
      const t0 = AC.currentTime, nota = (f, ini, dur, tipoO, vol) => { const o = AC.createOscillator(), g = AC.createGain(); o.type = tipoO || "triangle"; o.frequency.value = f; g.gain.setValueAtTime(.0001, t0 + ini); g.gain.exponentialRampToValueAtTime(vol || .18, t0 + ini + .02); g.gain.exponentialRampToValueAtTime(.0001, t0 + ini + dur); o.connect(g); g.connect(AC.destination); o.start(t0 + ini); o.stop(t0 + ini + dur + .05); };
      if (tipo === "toque") nota(660, 0, .06, "sine", .06);
      else if (tipo === "certo") { nota(784, 0, .12); nota(1175, .09, .22); }
      else if (tipo === "errado") { nota(220, 0, .18, "sawtooth", .08); nota(185, .14, .26, "sawtooth", .07); }
      else if (tipo === "estrela") nota(880 * Math.pow(1.26, (n || 1) - 1), 0, .3, "sine", .16);
      else if (tipo === "vitoria") [523, 659, 784, 1047].forEach((f, i) => nota(f, i * .09, .35));
      else if (tipo === "fanfarra") { [523, 659, 784, 1047, 784, 1047, 1319].forEach((f, i) => nota(f, i * .11, .4, "square", .07)); [262, 330, 392].forEach(f => nota(f, .77, 1.2, "triangle", .1)); }
    } catch (e) { }
  }

  window.LAComp = window.LAComp || {};
  window.LAComp.Trilha = { render, _quiz: () => ST.quiz, sair() { sairQuiz(); fecharFolha(); Videos.fecharPlayer(); document.querySelectorAll(".tr-festa").forEach(x => x.remove()); travar(); } };
})();
