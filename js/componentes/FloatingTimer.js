/* FloatingTimer — tempo de estudo flutuando por cima do site (pomodoro e cronômetro).
   - Quadro flutuante (dá para arrastar): tempo grande, anel de progresso no pomodoro, pausar/continuar,
     janela por cima de outros apps (Picture-in-Picture), notificação do sistema e abrir o relógio.
   - O ✕ fecha o quadro, mas fica uma faixinha no alto da tela com os minutos; tocar nela reabre o quadro.
   - Notificação do sistema "o app está aberto" (aparece sozinha ao fechar o quadro ou sair do app; o 🔔 desliga):
     mostra os minutos estudados, ou o que falta no pomodoro, e a ligação em andamento.
   Integração: o app chama LAComp.FloatingTimer.atualizar(estado) a cada tique, com
   estado = { ativo, tipo:"pomodoro"|"cronometro", texto:"12:34", rotulo, rodando, naTela, alvoSel, sessao, pct, resumo }
   e registra as ações com LAComp.FloatingTimer.configurar({ abrir(tipo), alternar(tipo) }). */
(function () {
  "use strict";
  let acoes = { abrir() {}, alternar() {} };
  let box = null, pill = null, ultimo = null, observador = null, relogioVisivel = true, relogioAlvo = null;
  const PREF = (() => { try { return JSON.parse(localStorage.getItem("la_ftimer") || "{}"); } catch (e) { return {}; } })();
  const salvar = () => { try { localStorage.setItem("la_ftimer", JSON.stringify(PREF)); } catch (e) {} };
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const I = (d, f) => `<svg viewBox="0 0 24 24" width="18" height="18" ${f ? 'fill="currentColor"' : 'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'} aria-hidden="true">${d}</svg>`;
  const ICON = {
    play: I('<path d="M8 5v14l11-7z"/>', 1), pause: I('<path d="M7 5h4v14H7zM13 5h4v14h-4z"/>', 1),
    abrir: I('<path d="M14 4h6v6M20 4l-8 8M10 6H5a1 1 0 0 0-1 1v12a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-5"/>'),
    pip: I('<rect x="3" y="5" width="18" height="14" rx="2"/><rect x="12" y="11" width="7" height="6" rx="1" fill="currentColor"/>'),
    sino: I('<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>'),
    fechar: I('<path d="M18 6L6 18M6 6l12 12"/>'),
    fantasma: I('<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/>')
  };
  const fechadoPara = () => PREF.fechado || "";
  const chaveDe = e => e.tipo + ":" + (e.sessao || "");

  /* ---------- quadro flutuante ---------- */
  function criar() {
    box = document.createElement("div"); box.className = "ft2"; box.hidden = true; box.setAttribute("role", "status"); box.setAttribute("aria-live", "off");
    box.innerHTML = `<div class="ft2-anel"><svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="44" class="ft2-trilho"/><circle cx="50" cy="50" r="44" class="ft2-prog"/></svg><span class="ft2-ponto"></span></div>
      <div class="ft2-txt"><small class="ft2-r"></small><b class="ft2-t">00:00</b><span class="ft2-m"></span></div>
      <div class="ft2-bs">
        <button type="button" class="ft2-b ft2-play" data-ft="alternar" aria-label="Pausar">${ICON.pause}</button>
        <button type="button" class="ft2-b ft2-mais" data-ft="mais1" aria-label="Mais 1 minuto" title="Mais 1 minuto">+1</button>
        <button type="button" class="ft2-b" data-ft="fantasma" aria-label="Modo fantasma (transparente)" title="Modo fantasma: fica transparente até você tocar">${ICON.fantasma}</button>
        <button type="button" class="ft2-b" data-ft="pip" aria-label="Janela por cima de outros apps" title="Janela por cima de outros apps">${ICON.pip}</button>
        <button type="button" class="ft2-b" data-ft="notif" aria-label="Notificação com os minutos" title="Notificação com os minutos">${ICON.sino}</button>
        <button type="button" class="ft2-b" data-ft="abrir" aria-label="Abrir o relógio" title="Abrir o relógio">${ICON.abrir}</button>
      </div>
      <button type="button" class="ft2-x" data-ft="fechar" aria-label="Fechar o quadro (fica uma faixa no alto da tela)" title="Fechar">${ICON.fechar}</button>`;
    document.body.appendChild(box);
    // modo fantasma: tocar acorda o quadro; 2,5 s depois do último toque ele volta a ficar transparente
    let tAcorda = 0;
    const acordar = () => { box.classList.add("acordado"); clearTimeout(tAcorda); tAcorda = setTimeout(() => { box.classList.remove("acordado"); if (document.activeElement && box.contains(document.activeElement)) document.activeElement.blur(); }, 2500); };
    box.addEventListener("pointerdown", acordar); box.addEventListener("pointermove", e => { if (e.pointerType === "mouse") acordar(); });
    box.addEventListener("click", e => {
      const b = e.target.closest("[data-ft]"); if (!b || !ultimo || box.dataset.arrastou === "1") return;
      const a = b.dataset.ft;
      if (a === "fechar") { PREF.fechado = chaveDe(ultimo); salvar(); atualizar(ultimo);
        if (ehIOS && !("Notification" in window) && !PREF.dicaInstalar) { PREF.dicaInstalar = 1; salvar(); avisar("No iPhone, as notificações só aparecem com o app na Tela de Início: toque em Compartilhar › Adicionar à Tela de Início. Para ver o tempo fora do Safari, use o botão da janela por cima."); }
        if (!PREF.semNotif) pedirNotificacao().then(() => { ultimaNotif = ""; notificar(); }); return; }
      if (a === "alternar") { acoes.alternar(ultimo.tipo); return; }
      if (a === "mais1") { if (acoes.maisUm) acoes.maisUm(ultimo.tipo); return; }
      if (a === "fantasma") { PREF.fantasma = !PREF.fantasma; salvar(); box.classList.toggle("fantasma", !!PREF.fantasma); b.classList.toggle("on", !!PREF.fantasma); avisar(PREF.fantasma ? "Modo fantasma: o quadro fica transparente até você tocar nele." : "Modo fantasma desligado."); return; }
      if (a === "pip") { if (!pipAberta()) { PREF.semAutoAte = 0; salvar(); } abrirPip(); return; }
      if (a === "notif") { alternarNotif(); return; }
      acoes.abrir(ultimo.tipo);
    });
    // arrastar pelo corpo do quadro
    let arr = null;
    box.addEventListener("pointerdown", e => {
      if (e.target.closest("button")) return;
      const r = box.getBoundingClientRect(); arr = { id: e.pointerId, dx: e.clientX - r.left, dy: e.clientY - r.top, x0: e.clientX, y0: e.clientY, mexeu: false };
      try { box.setPointerCapture(e.pointerId); } catch (er) {}
    });
    box.addEventListener("pointermove", e => {
      if (!arr || e.pointerId !== arr.id) return;
      if (!arr.mexeu && Math.hypot(e.clientX - arr.x0, e.clientY - arr.y0) < 6) return;
      arr.mexeu = true; box.classList.add("arrastando");
      posicionar(e.clientX - arr.dx, e.clientY - arr.dy);
    });
    const soltar = e => { if (!arr || e.pointerId !== arr.id) return; const m = arr.mexeu; arr = null; box.classList.remove("arrastando");
      if (m) { const r = box.getBoundingClientRect(); PREF.pos = { x: r.left / innerWidth, y: r.top / innerHeight }; salvar(); box.dataset.arrastou = "1"; setTimeout(() => { box.dataset.arrastou = ""; }, 50); } };
    box.addEventListener("pointerup", soltar); box.addEventListener("pointercancel", soltar);
    addEventListener("resize", () => { if (PREF.pos && !box.hidden) aplicarPos(); });

    pill = document.createElement("button"); pill.type = "button"; pill.className = "ft2-pill"; pill.hidden = true;
    pill.innerHTML = `<span class="ft2-ponto"></span><span class="ft2-pt"></span>`;
    pill.addEventListener("click", () => { PREF.fechado = ""; salvar(); if (ultimo) atualizar(ultimo); });
    document.body.appendChild(pill);
  }
  function posicionar(x, y) {
    const w = box.offsetWidth, h = box.offsetHeight;
    box.style.left = Math.max(6, Math.min(innerWidth - w - 6, x)) + "px"; box.style.top = Math.max(6, Math.min(innerHeight - h - 6, y)) + "px";
    box.style.right = "auto"; box.style.bottom = "auto";
  }
  function aplicarPos() { if (PREF.pos) posicionar(PREF.pos.x * innerWidth, PREF.pos.y * innerHeight); }

  // observa o relógio grande: se ele sair da tela ao rolar, o quadro aparece
  function vigiarRelogio(alvo) {
    if (alvo === relogioAlvo) return;
    relogioAlvo = alvo; relogioVisivel = !!alvo;
    if (observador) { observador.disconnect(); observador = null; }
    if (alvo && "IntersectionObserver" in window) {
      observador = new IntersectionObserver(ent => { relogioVisivel = ent[0].isIntersecting; if (ultimo) atualizar(ultimo); }, { threshold: 0.15 });
      observador.observe(alvo);
    }
  }

  function atualizar(estado) {
    ultimo = estado; enviarNativo(estado);
    if (!box) criar();
    const alvo = estado.alvoSel ? document.querySelector(estado.alvoSel) : null;
    vigiarRelogio(estado.naTela && alvo ? alvo : null);
    const chave = chaveDe(estado);
    if (PREF.fechado && PREF.fechado !== chave) { PREF.fechado = ""; salvar(); }   // timer novo: o quadro volta
    const noRelogio = estado.naTela && relogioVisivel;
    const fechado = PREF.fechado === chave;
    const era = box.hidden;
    box.hidden = !estado.ativo || noRelogio || fechado;
    pill.hidden = !estado.ativo || noRelogio || !fechado;
    if (era && !box.hidden) requestAnimationFrame(aplicarPos);
    if (estado.ativo) {
      box.classList.toggle("pausado", !estado.rodando); pill.classList.toggle("pausado", !estado.rodando);
      box.classList.toggle("pomo", estado.tipo === "pomodoro");
      box.classList.toggle("fantasma", !!PREF.fantasma); box.querySelector('[data-ft="fantasma"]').classList.toggle("on", !!PREF.fantasma);
      box.querySelector('[data-ft="mais1"]').hidden = estado.tipo !== "pomodoro";
      box.querySelector(".ft2-t").textContent = estado.texto;
      box.querySelector(".ft2-r").textContent = estado.rotulo || "";
      box.querySelector(".ft2-m").textContent = estado.resumo || "";
      const prog = box.querySelector(".ft2-prog"), L = 2 * Math.PI * 44, pct = estado.pct == null ? 1 : estado.pct;
      prog.style.strokeDasharray = L; prog.style.strokeDashoffset = L * (1 - pct);
      const bp = box.querySelector('[data-ft="alternar"]'); bp.innerHTML = estado.rodando ? ICON.pause : ICON.play; bp.setAttribute("aria-label", estado.rodando ? "Pausar" : "Continuar");
      box.querySelector('[data-ft="pip"]').hidden = !pipPossivel();
      if (AN()) { let on = false; try { on = AN().sobreposicaoPermitida() && AN().sobreposicaoLigada(); } catch (er) {} box.querySelector('[data-ft="pip"]').classList.toggle("on", on); }
      box.querySelector('[data-ft="notif"]').hidden = !("Notification" in window);
      box.querySelector('[data-ft="notif"]').classList.toggle("on", !PREF.semNotif && permitida());
      pill.querySelector(".ft2-pt").textContent = `${estado.tipo === "pomodoro" ? "🍅" : "⏱"} ${estado.resumo || estado.texto}${estado.rodando ? "" : " · pausado"}`;
      pill.title = "Toque para mostrar o tempo";
    }
    desenharPip(estado);
    if (estado.ativo) { relPreparar(estado); relSincronizar(estado); }
    else if (relVideo && relNaJanela()) { try { if (document.pictureInPictureElement) document.exitPictureInPicture(); else relVideo.webkitSetPresentationMode("inline"); } catch (er) {} relVideo.pause(); }
    notificar();
  }

  /* ---------- janela por cima de outros apps ----------
     PC (Chrome/Edge): janela própria com botões. Celular e tablet: um vídeo feito com o desenho do tempo
     (o vídeo precisa ter imagem antes de pedir a janela, senão o aparelho recusa). */
  let pipWin = null, pipVideo = null, pipCanvas = null, CH = null, fechandoPip = false;
  const pipPossivel = () => !!AN() || "documentPictureInPicture" in window || !!document.pictureInPictureEnabled || !!HTMLVideoElement.prototype.webkitSetPresentationMode;
  const dois = n => String(n).padStart(2, "0");
  const relogio = (seg, comHora) => { seg = Math.max(0, Math.floor(seg)); const h = Math.floor(seg / 3600), m = Math.floor(seg / 60) % 60, s2 = seg % 60; return (h || comHora ? h + ":" + dois(m) : dois(Math.floor(seg / 60))) + ":" + dois(s2); };
  const minTxt = m => m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ""}`;
  // recalcula o tempo a partir dos horários guardados (início, fim, quanto falta), não do último tique da página
  function aoVivo(e) {
    if (!e || !e.ativo) return e || { ativo: false };
    const x = Object.assign({}, e);
    if (e.tipo === "pomodoro") { const ms = e.rodando && e.fim ? Math.max(0, e.fim - Date.now()) : (e.restante != null ? e.restante : 0);
      x.texto = relogio(Math.ceil(ms / 1000)); if (e.total) x.pct = Math.max(0, Math.min(1, 1 - ms / e.total));
      x.resumo = (String(e.resumo || "").startsWith("Pausa") ? "Pausa: faltam " : "Faltam ") + minTxt(Math.max(1, Math.ceil(ms / 60000))); }
    else { const ms = e.rodando && e.inicio ? Date.now() - e.inicio : (e.ms || 0); x.texto = relogio(ms / 1000, true); x.resumo = minTxt(Math.floor(ms / 60000)) + " estudando"; }
    return x;
  }
  const estadoPip = () => aoVivo(ultimo || { ativo: false });
  /* relógio em vídeo (iPhone, iPad e Android): um vídeo de verdade com o tempo andando. Ele continua tocando na janela
     por cima mesmo quando a pessoa sai do navegador e o site fica parado. O site só pula para o segundo certo. */
  const REL = { cronometro: "midia/relogio-cronometro.mp4", pomodoro: "midia/relogio-pomodoro.mp4", maxC: 14400, maxP: 7200 };
  let relVideo = null, relTipo = "";
  const relVideos = {};
  function relElemento(tipo) {
    if (relVideos[tipo]) return relVideos[tipo];
    const v = document.createElement("video"); v.muted = true; v.playsInline = true; v.preload = "metadata";
    v.setAttribute("playsinline", ""); v.setAttribute("webkit-playsinline", ""); v.setAttribute("muted", "");
    v.setAttribute("autopictureinpicture", ""); try { v.autoPictureInPicture = true; } catch (er) {}   // o sistema pode abrir a janelinha sozinho ao sair
    v.style.cssText = "position:fixed;width:2px;height:2px;opacity:.01;pointer-events:none;bottom:0;left:0;z-index:-1";
    v.src = REL[tipo] || REL.cronometro; document.body.appendChild(v); return (relVideos[tipo] = v);
  }
  const ehIOS = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && /Mac/.test(navigator.userAgent));
  function relSegundo(e) {
    if (e.tipo === "pomodoro") { const falta = (e.restante != null ? e.restante : (e.fim ? e.fim - Date.now() : 0)) / 1000; return Math.max(0, Math.min(REL.maxP - 0.5, REL.maxP - falta)); }
    const ms = e.ms != null ? e.ms : (e.inicio ? Date.now() - e.inicio : 0); return Math.max(0, Math.min(REL.maxC - 0.5, ms / 1000));
  }
  function relPreparar(e) {                                   // carrega antes, para o toque abrir a janela na hora (exigência do iPhone)
    if (!e || !e.ativo || "documentPictureInPicture" in window) return;
    const v = relElemento(e.tipo === "pomodoro" ? "pomodoro" : "cronometro");
    if (relVideo !== v) { const antigo = relVideo, naJanela = relNaJanela(); relVideo = v; relTipo = e.tipo;
      if (antigo && naJanela) { try { if (document.pictureInPictureElement === antigo) v.requestPictureInPicture().catch(() => {}); } catch (er) {} } if (antigo) antigo.pause(); }
  }
  function relSincronizar(e) {
    if (!relVideo || !e.ativo || relTipo !== e.tipo || relVideo.readyState < 1) return;
    const alvo = relSegundo(e); if (Math.abs((relVideo.currentTime || 0) - alvo) > 1.5) try { relVideo.currentTime = alvo; } catch (er) {}
    if (e.rodando && relVideo.paused) relVideo.play().catch(() => {}); else if (!e.rodando && !relVideo.paused) relVideo.pause();
  }
  const relNaJanela = () => relVideo && (document.pictureInPictureElement === relVideo || relVideo.webkitPresentationMode === "picture-in-picture");
  /* app de Android (v3.48+): janela nativa por cima de QUALQUER app (pausar, minimizar, esconder), no lugar do vídeo-PiP.
     O site manda o estado a cada mudança; o app conta o tempo sozinho e devolve o "pausar" por window.appCronometroAcao. */
  const AN = () => window.LogicAndroid && typeof window.LogicAndroid.cronometro === "function" ? window.LogicAndroid : null;
  let nativoUlt = "";
  function enviarNativo(e) {
    const a = AN(); if (!a) return;
    const x = e && e.ativo ? { ativo: true, tipo: e.tipo, rodando: !!e.rodando, fim: e.fim || 0, restante: Math.round(e.restante || 0), inicio: e.inicio || 0, ms: Math.round(e.ms || 0), rotulo: e.rotulo || "", sessao: String(e.sessao || ""), texto: e.texto || "",
      total: Math.round(e.tipo === "pomodoro" ? (e.total || 0) : (e.pct ? (e.ms || 0) / e.pct : 0)) } : { ativo: false };
    // só manda quando muda de verdade (o relógio é contado no próprio app)
    const k = JSON.stringify(Object.assign({}, x, { restante: x.rodando ? 0 : Math.round((x.restante || 0) / 1000), ms: x.rodando ? 0 : Math.round((x.ms || 0) / 1000), inicio: Math.round((x.inicio || 0) / 2000), texto: "" }));
    if (k === nativoUlt) return; nativoUlt = k;
    try { a.cronometro(JSON.stringify(x)); } catch (er) {}
  }
  window.appCronometroAcao = acao => { if (!ultimo || !ultimo.ativo) return; if (acao === "alternar") acoes.alternar(ultimo.tipo); else if (acao === "mais1" && acoes.maisUm) acoes.maisUm(ultimo.tipo); };
  function sobreposicaoNativa(auto) {
    const a = AN(); let ok = false, lig = true;
    try { ok = a.sobreposicaoPermitida(); lig = a.sobreposicaoLigada(); } catch (er) {}
    if (auto) {
      // pede de novo de tempos em tempos (a cada 6 h) enquanto a permissão não for dada; antes só perguntava uma vez na vida
      if (!ok && (Date.now() - (PREF.pediuSobre || 0)) > 6 * 3600e3 && ultimo && ultimo.ativo) { PREF.pediuSobre = Date.now(); salvar();
        if (confirm("Quer que o tempo do pomodoro fique por cima de qualquer app enquanto você estuda? O Android vai pedir a permissão “Sobrepor a outros apps” para o Papiro.")) { try { a.pedirSobreposicao(); } catch (er) {} } }
      return;
    }
    if (!ok) { avisar("Ative “Sobrepor a outros apps” para o Papiro e volte para cá."); try { a.pedirSobreposicao(); } catch (er) {} return; }
    try { a.ligarSobreposicao(!lig); } catch (er) {}
    avisar(!lig ? "Pronto: ao sair do app, o tempo fica por cima dos outros apps." : "O tempo não vai mais aparecer por cima dos outros apps.");
    if (ultimo) atualizar(ultimo);
  }
  /* aviso nas telas de tempo: no app de Android, a janelinha por cima dos outros apps precisa da permissão "Sobrepor a outros apps" */
  function janelinhaPendente() {
    const a = AN(); if (!a) return false;
    try { return !a.sobreposicaoPermitida() || !a.sobreposicaoLigada(); } catch (er) { return false; }
  }
  function janelinhaLigar() {
    const a = AN(); if (!a) return;
    let ok = false;
    try { ok = a.sobreposicaoPermitida(); } catch (er) {}
    if (!ok) { avisar("Ative “Sobrepor a outros apps” para o Papiro e volte para cá."); try { a.pedirSobreposicao(); } catch (er) {} return; }
    try { a.ligarSobreposicao(true); } catch (er) {}
    avisar("Pronto: ao sair do app, o tempo fica por cima dos outros apps.");
    if (ultimo) atualizar(ultimo);
  }
  async function abrirPip(auto) {
    if (AN()) { sobreposicaoNativa(auto); return; }
    try {
      if ("documentPictureInPicture" in window) {
        if (pipWin && !pipWin.closed) { if (!auto) { fechandoPip = true; pipWin.close(); pipWin = null; } return; }
        const w = await documentPictureInPicture.requestWindow({ width: 300, height: 170 }); pipWin = w;
        w.document.head.innerHTML = `<style>body{margin:0;font-family:system-ui,sans-serif;background:linear-gradient(135deg,#0f172a,#1e293b);color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;height:100vh;user-select:none}
          .l{display:flex;align-items:center;gap:14px}b{font:600 42px/1 ui-monospace,monospace;letter-spacing:-1px}small{display:block;opacity:.7;font-size:12px;margin-bottom:6px}span{display:block;opacity:.85;font-size:13px;margin-top:6px}
          button{width:44px;height:44px;border-radius:50%;border:0;background:#5b8cff;color:#0f172a;cursor:pointer;display:grid;place-items:center}.p b{opacity:.6}#c{font-size:13px;opacity:.9;background:rgba(34,197,94,.18);padding:4px 10px;border-radius:999px}#c:empty{display:none}</style>`;
        w.document.body.innerHTML = `<div class="l"><div><small id="r"></small><b id="t"></b><span id="m"></span></div><button id="a" aria-label="Pausar ou continuar"></button></div><div id="c"></div>`;
        w.document.getElementById("a").onclick = () => { if (ultimo && ultimo.ativo) acoes.alternar(ultimo.tipo); };
        w.addEventListener("pagehide", () => { pipWin = null; if (!fechandoPip) { PREF.semAutoAte = Date.now() + 12 * 3600e3; salvar(); } fechandoPip = false; });
        w.setInterval(() => desenharPip(estadoPip()), 500);
        desenharPip(estadoPip()); return;
      }
      const e0 = estadoPip();
      if (e0.ativo) {
        relPreparar(e0);
        if (relNaJanela()) { if (!auto) { PREF.semAutoAte = Date.now() + 12 * 3600e3; salvar(); if (document.pictureInPictureElement) await document.exitPictureInPicture(); else relVideo.webkitSetPresentationMode("inline"); } return; }
        try { relVideo.currentTime = relSegundo(e0); } catch (er) {}
        const tocar = relVideo.play(); if (tocar && tocar.catch) tocar.catch(() => {});
        if (!e0.rodando) setTimeout(() => relVideo.pause(), 300);
        if (relVideo.webkitSupportsPresentationMode && relVideo.webkitSupportsPresentationMode("picture-in-picture") && (ehIOS || !relVideo.requestPictureInPicture)) relVideo.webkitSetPresentationMode("picture-in-picture");
        else if (relVideo.requestPictureInPicture) { if (relVideo.readyState < 1) await new Promise(ok => { relVideo.addEventListener("loadedmetadata", ok, { once: true }); setTimeout(ok, 2500); }); await relVideo.requestPictureInPicture(); }
        else throw new Error("sem pip");
        if (ehIOS && !auto && !PREF.dicaIOS) { PREF.dicaIOS = 1; salvar(); avisar("Pronto! Agora pode sair do Safari: o tempo continua correndo na janelinha por cima."); }
        return;
      }
      if (document.pictureInPictureElement === pipVideo && pipVideo) { if (!auto) await document.exitPictureInPicture(); return; }
      if (!pipCanvas) { pipCanvas = document.createElement("canvas"); pipCanvas.width = 480; pipCanvas.height = 270; }
      pintarCanvas(estadoPip());                                       // primeira imagem antes de ligar o vídeo
      if (!pipVideo) {
        pipVideo = document.createElement("video"); pipVideo.muted = true; pipVideo.playsInline = true; pipVideo.autoplay = true;
        pipVideo.setAttribute("playsinline", ""); pipVideo.setAttribute("muted", "");
        pipVideo.style.cssText = "position:fixed;width:2px;height:2px;opacity:.01;pointer-events:none;bottom:0;left:0;z-index:-1";
        document.body.appendChild(pipVideo);
        pipVideo.srcObject = pipCanvas.captureStream(5);
        pipVideo.addEventListener("leavepictureinpicture", () => {});
        try { navigator.mediaSession.setActionHandler("play", () => ultimo && acoes.alternar(ultimo.tipo)); navigator.mediaSession.setActionHandler("pause", () => ultimo && acoes.alternar(ultimo.tipo)); } catch (e) {}
      }
      const pronto = pipVideo.readyState >= 1 ? Promise.resolve() : new Promise(ok => { pipVideo.addEventListener("loadedmetadata", ok, { once: true }); setTimeout(ok, 1500); });
      const tocando = pipVideo.play().catch(() => {});
      // o pedido precisa sair logo após o toque: o desenho segue sendo atualizado enquanto o vídeo carrega
      const t = setInterval(() => pintarCanvas(estadoPip()), 100);
      await Promise.race([pronto, new Promise(ok => setTimeout(ok, 600))]); await tocando; clearInterval(t);
      if (pipVideo.requestPictureInPicture && document.pictureInPictureEnabled) await pipVideo.requestPictureInPicture();
      else if (pipVideo.webkitSupportsPresentationMode && pipVideo.webkitSupportsPresentationMode("picture-in-picture")) pipVideo.webkitSetPresentationMode("picture-in-picture");
      else throw new Error("sem pip");
    } catch (e) { console.warn("pip", e); if (!auto) avisar(ehIOS ? "O iPhone não deixou abrir a janela por cima. Confira em Ajustes › Geral › Imagem em Imagem se ela está ligada e tente de novo." : "Este aparelho não deixou abrir a janela por cima. Mesmo assim, ao sair do app, os minutos aparecem na notificação."); }
  }
  function desenharPip(e) {
    if (pipWin && !pipWin.closed) {
      const d = pipWin.document, t = d.getElementById("t"); if (!t) return;
      t.textContent = e.ativo ? e.texto : (CH ? "📞" : "--:--"); d.getElementById("r").textContent = e.ativo ? (e.rotulo || "") : "";
      d.getElementById("m").textContent = e.ativo ? (e.resumo || "") + (e.rodando ? "" : " · pausado") : CH ? "" : "Sem tempo rodando";
      const a = d.getElementById("a"); a.hidden = !e.ativo; a.innerHTML = e.rodando ? ICON.pause : ICON.play; d.body.className = e.ativo && !e.rodando ? "p" : "";
      d.getElementById("c").textContent = CH ? `📞 ${CH.titulo}${CH.mudo ? " · mudo" : ""}` : "";
    }
    if (pipCanvas) pintarCanvas(e);
  }
  function pintarCanvas(e) {
    const c = pipCanvas.getContext("2d"), W = 480, H = 270, g = c.createLinearGradient(0, 0, W, H);
    g.addColorStop(0, "#0f172a"); g.addColorStop(1, "#1e293b"); c.fillStyle = g; c.fillRect(0, 0, W, H);
    c.textAlign = "center";
    if (e.ativo) {
      const cy = CH ? 112 : 128;
      if (e.pct != null) { c.strokeStyle = "rgba(255,255,255,.15)"; c.lineWidth = 10; c.beginPath(); c.arc(W / 2, cy, 92, 0, 7); c.stroke();
        c.strokeStyle = e.tipo === "pomodoro" ? "#5b8cff" : "#4ade80"; c.lineCap = "round"; c.beginPath(); c.arc(W / 2, cy, 92, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * e.pct); c.stroke(); }
      c.fillStyle = "#fff"; c.font = "600 62px ui-monospace,monospace"; c.globalAlpha = e.rodando ? 1 : 0.6; c.fillText(e.texto, W / 2, cy + 20); c.globalAlpha = 1;
      c.font = "20px system-ui,sans-serif"; c.fillStyle = "rgba(255,255,255,.85)"; c.fillText((e.resumo || "") + (e.rodando ? "" : " · pausado"), W / 2, CH ? 228 : 248);
    } else if (CH) { c.fillStyle = "#fff"; c.font = "64px system-ui"; c.fillText("📞", W / 2, 120); }
    if (CH) { c.font = "600 19px system-ui,sans-serif"; c.fillStyle = "#4ade80"; c.fillText(`● ${CH.titulo}${CH.mudo ? " · mudo" : ""} · ${minDesde(CH.desde)}`, W / 2, e.ativo ? 258 : 190); }
    c.font = "13px system-ui,sans-serif"; c.fillStyle = "rgba(255,255,255,.45)"; c.textAlign = "left"; c.fillText("Papiro", 12, 22);
  }
  const minDesde = t => { const m = Math.max(0, Math.floor((Date.now() - (t || Date.now())) / 60000)); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`; };

  /* ---------- notificação "o app está aberto": aparece sozinha ao fechar o quadro ou ao sair do app ----------
     No Android o próprio sistema conta o tempo na notificação (horário de início ou de fim), mesmo com o app pausado. */
  let ultimaNotif = "", ultimaVez = 0;
  const permitida = () => "Notification" in window && window.Notification.permission === "granted";
  async function pedirNotificacao() {
    if (!("Notification" in window) || window.Notification.permission !== "default") return permitida();
    try { const p = await Notification.requestPermission(); if (p === "granted") { try { if (navigator.serviceWorker && !(await navigator.serviceWorker.getRegistration())) await navigator.serviceWorker.register("sw.js"); } catch (e) {} } return p === "granted"; } catch (e) { return false; }
  }
  async function alternarNotif() {
    if (!("Notification" in window)) { avisar("Este navegador não mostra notificações."); return; }
    if (permitida() && !PREF.semNotif) { PREF.semNotif = true; salvar(); fecharNotif(); avisar("Notificação desligada."); if (ultimo) atualizar(ultimo); return; }
    PREF.semNotif = false; salvar();
    if (!(await pedirNotificacao()) && !permitida()) { avisar("Libere as notificações do site nas configurações do navegador para ver os minutos na barra de notificações."); return; }
    ultimaNotif = ""; if (ultimo) atualizar(ultimo); avisar("Pronto: ao fechar o quadro ou sair do app, os minutos ficam na notificação.");
  }
  const hhmm = t => new Date(t).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
  async function notificar() {
    if (PREF.semNotif || !("Notification" in window) || Notification.permission !== "granted") return;
    const e = aoVivo(ultimo || { ativo: false }), fora = document.visibilityState !== "visible", fechado = e.ativo && PREF.fechado === chaveDe(e);
    const mostrar = (e.ativo && (fechado || fora)) || (CH && fora);
    if (!mostrar) { if (ultimaNotif) { ultimaNotif = ""; fecharNotif(); } return; }
    let titulo, corpo, ts;
    if (e.ativo) {
      titulo = `${e.tipo === "pomodoro" ? "🍅" : "⏱"} ${e.resumo || e.texto}${e.rodando ? "" : " · pausado"}`;
      corpo = `Papiro aberto · ${e.tipo === "pomodoro" ? (e.rodando && e.fim ? "termina às " + hhmm(e.fim) : "pomodoro") : (e.rodando ? "contando desde " + hhmm(e.inicio || Date.now()) : "cronômetro pausado")}${e.rotulo ? " · " + e.rotulo : ""}`;
      ts = e.tipo === "pomodoro" ? (e.rodando && e.fim ? e.fim : Date.now()) : (e.inicio || Date.now());
      if (CH) corpo += ` · 📞 ${CH.titulo}`;
    } else { titulo = `📞 ${CH.titulo}`; corpo = `Ligação ativa em segundo plano · ${minDesde(CH.desde)}${CH.mudo ? " · microfone desligado" : ""}`; ts = CH.desde || Date.now(); }
    const chave = titulo + corpo; if (chave === ultimaNotif && Date.now() - ultimaVez < 55000) return; ultimaNotif = chave; ultimaVez = Date.now();
    const o = { body: corpo, tag: "la-tempo", silent: true, renotify: false, requireInteraction: true, timestamp: ts, icon: "icones/icone-192.png", badge: "icones/icone-192.png", data: { url: location.href } };
    try { const r = navigator.serviceWorker && await navigator.serviceWorker.getRegistration(); if (r) await r.showNotification(titulo, o); else new Notification(titulo, o); } catch (er) {}
  }
  async function fecharNotif() { try { const r = navigator.serviceWorker && await navigator.serviceWorker.getRegistration(); if (r) (await r.getNotifications({ tag: "la-tempo" })).forEach(n => n.close()); } catch (e) {} }
  function avisar(t) { if (acoes.toast) acoes.toast(t); }
  document.addEventListener("visibilitychange", () => { ultimaNotif = ""; notificar();
    if (!AN() && document.visibilityState !== "visible" && ultimo && ultimo.ativo && ultimo.rodando && !pipAberta() && (PREF.semAutoAte || 0) < Date.now()) abrirPip(true); });
  /* tablet e celular: o navegador só abre a janelinha depois de um toque. Então, sempre que a pessoa volta ao site com o
     tempo rodando e a janelinha fechada (o sistema fechou, a página recarregou...), o primeiro toque já abre de novo. */
  const pipAberta = () => (pipWin && !pipWin.closed) || relNaJanela() || (pipVideo && document.pictureInPictureElement === pipVideo);
  let ultimaTentativa = 0;
  function reabrirNoToque(ev) {
    if (!ultimo || !ultimo.ativo || AN() || "documentPictureInPicture" in window || !pipPossivel()) return;
    if ((PREF.semAutoAte || 0) > Date.now() || pipAberta() || Date.now() - ultimaTentativa < 4000) return;
    if (ev && ev.target && ev.target.closest && ev.target.closest('[data-ft="pip"]')) return;   // o próprio botão já cuida
    ultimaTentativa = Date.now(); abrirPip(true);
  }
  ["touchend", "pointerup", "keydown"].forEach(t => document.addEventListener(t, reabrirNoToque, { capture: true, passive: true }));
  setInterval(() => { if ((ultimo && ultimo.ativo) || CH) { if (pipCanvas) pintarCanvas(estadoPip()); notificar(); } }, 30000);
  try { if (!AN()) navigator.mediaSession.setActionHandler("enterpictureinpicture", () => abrirPip(true)); } catch (e) {}
  function aoIniciar(e) {
    if (e) ultimo = e;
    if (!ultimo || !ultimo.ativo) return;
    pedirNotificacao();
    if (!pipPossivel() || pipAberta()) return;
    PREF.semAutoAte = 0; salvar(); ultimaTentativa = Date.now(); abrirPip(true);
  }
  // prepara os vídeos-relógio cedo nos aparelhos sem janela própria (só o começo do arquivo, alguns KB)
  if (!AN() && !("documentPictureInPicture" in window) && (document.pictureInPictureEnabled || HTMLVideoElement.prototype.webkitSetPresentationMode))
    setTimeout(() => { try { relElemento("cronometro"); relElemento("pomodoro"); } catch (e) {} }, 2500);
  // a ligação informa aqui quando começa, muda e termina (para a janela por cima e a notificação)
  function chamada(info) { CH = info || null; if (!CH && !(ultimo && ultimo.ativo)) { fecharNotif(); ultimaNotif = ""; } desenharPip(estadoPip()); notificar(); }

  (window.LAComp = window.LAComp || {}).FloatingTimer = { atualizar, chamada, abrirPip, aoIniciar, pipPossivel, pedirNotificacao, janelinhaPendente, janelinhaLigar, configurar(a) { acoes = Object.assign(acoes, a || {}); } };
})();
