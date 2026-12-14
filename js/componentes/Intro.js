/* Intro da fachada: "Conquiste sua aprovação agora".
   Cena escura com folhas de papiro flutuando e um botão COMEÇAR; ao tocar, a câmera atravessa as folhas em direção a uma luz,
   a tela estoura em azul e a frase aparece brilhando antes de revelar a página. Sem bibliotecas: canvas 2D com perspectiva simples.
   Uso: LAComp.Intro.tocar(elementoRaiz, aoTerminar). Respeita "reduzir movimento" (pula direto). */
(function () {
  const LAComp = (window.LAComp = window.LAComp || {});
  const TAU = Math.PI * 2;
  const ease = (t) => t * t * t;                       // acelera no começo, como quem entra correndo
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  function whoosh() {                                  // som curto de "passagem", só depois do toque (o navegador exige o gesto)
    try {
      const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return () => { };
      const ac = new AC(), dur = 2.2, n = ac.sampleRate * dur, buf = ac.createBuffer(1, n, ac.sampleRate), d = buf.getChannelData(0);
      for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
      const src = ac.createBufferSource(); src.buffer = buf;
      const bp = ac.createBiquadFilter(); bp.type = "bandpass"; bp.Q.value = 0.9;
      bp.frequency.setValueAtTime(180, ac.currentTime); bp.frequency.exponentialRampToValueAtTime(2800, ac.currentTime + 1.9);
      const g = ac.createGain(); g.gain.setValueAtTime(0.0001, ac.currentTime);
      g.gain.exponentialRampToValueAtTime(0.16, ac.currentTime + 1.7); g.gain.exponentialRampToValueAtTime(0.0001, ac.currentTime + dur);
      src.connect(bp); bp.connect(g); g.connect(ac.destination); src.start();
      return () => { try { ac.close(); } catch (e) { } };
    } catch (e) { return () => { }; }
  }

  function tocar(raiz, aoTerminar) {
    const reduz = (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches) || document.documentElement.dataset.semAnim === "1";
    let terminou = false;
    const fim = () => { if (terminou) return; terminou = true; try { sessionStorage.setItem("pp_intro", "1"); } catch (e) { } aoTerminar && aoTerminar(); };
    if (reduz) { fim(); return; }

    const ov = document.createElement("div");
    ov.className = "intro"; ov.setAttribute("role", "dialog"); ov.setAttribute("aria-label", "Abertura do Papiro");
    ov.innerHTML = `<canvas class="intro-c" aria-hidden="true"></canvas>
      <div class="intro-topo"><span>papiro</span><button type="button" class="intro-pular">Pular</button></div>
      <div class="intro-meio"><button type="button" class="intro-go">Começar</button><p>Toque para entrar</p></div>
      <div class="intro-flash"></div>
      <div class="intro-frase"><h2>Sua aprovação<br>começa aqui.</h2><p>Pesquise provas · Raio-x · Questões oficiais · Plano semanal</p></div>`;
    raiz.appendChild(ov);

    const cv = ov.querySelector("canvas"), cx = cv.getContext("2d");
    let W = 0, H = 0, dpr = 1;
    const ajusta = () => { dpr = Math.min(2, window.devicePixelRatio || 1); W = ov.clientWidth; H = ov.clientHeight; cv.width = W * dpr; cv.height = H * dpr; cx.setTransform(dpr, 0, 0, dpr, 0, 0); };
    ajusta(); window.addEventListener("resize", ajusta);

    // cartões com os recursos do app passando em volta da câmera; o centro fica livre
    const ROT = ["Pesquisar provas", "Raio-x do que mais cai", "Provas antigas", "Banco de questões", "Simulados", "Plano semanal", "Cronômetro", "Revisão 1·7·30 dias", "ENEM", "ITA", "IME", "EFOMM", "Escola Naval", "PISM", "PAS", "Colégio Naval", "EsPCEx", "Caderno de erros"];
    const COR = ["#8fb2ff", "#ffd36a", "#7ae0b0", "#ff9fb0", "#c3a7ff"];
    const N = W < 700 ? 46 : 78, FAR = 70, folhas = [], poeira = [];
    const nova = (z, i) => { const a = Math.random() * TAU, r = 1.5 + Math.pow(Math.random(), 0.7) * 6.2; return { x: Math.cos(a) * r, y: Math.sin(a) * r * 0.6, z, rot: (Math.random() - 0.5) * 0.35, vr: (Math.random() - 0.5) * 0.06, w: 2.5, h: 0.62, txt: ROT[i % ROT.length], cor: COR[i % COR.length], forte: i % ROT.length < 4 }; };
    for (let i = 0; i < N; i++) folhas.push(nova(Math.random() * FAR, i));
    for (let i = 0; i < 160; i++) poeira.push({ x: (Math.random() - 0.5) * 16, y: (Math.random() - 0.5) * 10, z: Math.random() * FAR, s: 0.4 + Math.random() * 1.2 });

    let cam = 0, vel = 1.1, t0 = performance.now(), arrancou = 0, raf = 0, fase = "espera", luz = 0, somFecha = () => { };
    function quadro(agora) {
      const dt = Math.min(0.05, (agora - (quadro.u || agora)) / 1000); quadro.u = agora;
      if (fase === "voo") {
        const p = clamp((agora - arrancou) / 2100, 0, 1);
        vel = 1.1 + ease(p) * 62; luz = ease(p);
        if (p >= 1) { fase = "flash"; estoura(); }
      }
      cam += vel * dt;
      // fundo e luz no fim do túnel
      const g = cx.createRadialGradient(W / 2, H * 0.46, 0, W / 2, H * 0.46, Math.max(W, H) * 0.8);
      g.addColorStop(0, "#14308a"); g.addColorStop(0.55, "#0a1a55"); g.addColorStop(1, "#050b26");
      cx.fillStyle = g; cx.fillRect(0, 0, W, H);
      const f = Math.min(W, H) * 0.95;
      const rl = Math.min(W, H) * (0.05 + luz * 0.9);
      const lg = cx.createRadialGradient(W / 2, H * 0.46, 0, W / 2, H * 0.46, rl);
      lg.addColorStop(0, `rgba(255,255,255,${0.55 + luz * 0.45})`); lg.addColorStop(0.25, `rgba(120,160,255,${0.45 + luz * 0.4})`); lg.addColorStop(1, "rgba(33,80,214,0)");
      cx.fillStyle = lg; cx.fillRect(0, 0, W, H);
      // poeira (como a neve do vídeo de referência)
      cx.fillStyle = "#cfe0ff";
      for (const p of poeira) {
        let z = p.z - cam; z = ((z % FAR) + FAR) % FAR; if (z < 0.4) continue;
        const k = f / z, sx = W / 2 + p.x * k, sy = H * 0.46 + p.y * k; if (sx < -5 || sx > W + 5 || sy < -5 || sy > H + 5) continue;
        cx.globalAlpha = clamp(1 - z / FAR, 0.05, 0.8) * 0.8; const r = Math.max(0.6, p.s * k * 0.02); cx.fillRect(sx, sy, r, r * (1 + vel * 0.12));
      }
      // cartões, dos mais longe para os mais perto
      const ord = folhas.map(o => { let z = o.z - cam; z = ((z % FAR) + FAR) % FAR; return [z, o]; }).sort((a, b) => b[0] - a[0]);
      for (const [z, o] of ord) {
        if (z < 0.6) continue;
        o.rot += o.vr * dt;
        const k = f / z, sx = W / 2 + o.x * k, sy = H * 0.46 + o.y * k, w = o.w * k, h = o.h * k;
        if (sx < -w || sx > W + w || sy < -h || sy > H + h) continue;
        const fog = clamp(1 - z / FAR, 0, 1), al = Math.pow(fog, 0.85);
        cx.save(); cx.translate(sx, sy); cx.rotate(o.rot);
        cx.globalAlpha = al; cx.fillStyle = o.forte ? "rgba(255,255,255,.22)" : "rgba(255,255,255,.12)";
        cx.strokeStyle = "rgba(255,255,255,.55)"; cx.lineWidth = Math.max(1, h * 0.04);
        cx.beginPath(); cx.roundRect ? cx.roundRect(-w / 2, -h / 2, w, h, h * 0.5) : cx.rect(-w / 2, -h / 2, w, h); cx.fill(); cx.stroke();
        cx.fillStyle = o.cor; cx.beginPath(); cx.arc(-w / 2 + h * 0.5, 0, h * 0.14, 0, TAU); cx.fill();
        const px = h * 0.36; if (px >= 5) { cx.fillStyle = "#fff"; cx.font = `700 ${px}px Geist, system-ui, sans-serif`; cx.textBaseline = "middle"; cx.fillText(o.txt, -w / 2 + h * 0.8, 0); }
        cx.restore();
      }
      cx.globalAlpha = 1;
      if (fase === "espera" || fase === "voo") raf = requestAnimationFrame(quadro);
    }
    raf = requestAnimationFrame(quadro);

    function estoura() {
      ov.classList.add("flash");
      setTimeout(() => { cancelAnimationFrame(raf); ov.classList.add("frase"); }, 380);
      setTimeout(() => { ov.classList.add("sai"); }, 380 + 2300);
      setTimeout(sair, 380 + 2300 + 800);
    }
    function sair() { window.removeEventListener("resize", ajusta); cancelAnimationFrame(raf); somFecha(); ov.remove(); fim(); }
    ov.querySelector(".intro-go").onclick = () => { if (fase !== "espera") return; fase = "voo"; arrancou = performance.now(); ov.classList.add("voando"); somFecha = whoosh(); };
    ov.querySelector(".intro-pular").onclick = () => { fase = "fim"; sair(); };
    ov.addEventListener("keydown", e => { if (e.key === "Escape") { fase = "fim"; sair(); } });
    setTimeout(() => { const b = ov.querySelector(".intro-go"); if (b && !terminou) b.focus({ preventScroll: true }); }, 50);
  }
  LAComp.Intro = { tocar, jaViu: () => { try { return sessionStorage.getItem("pp_intro") === "1"; } catch (e) { return false; } } };
})();
