/* Assinatura pelo Google Play (Play Billing) — confere a compra feita no app Android da Play Store e libera o acesso.
   - validarCompraPlay (chamada pelo app com o login do aluno): recebe o "purchaseToken", pergunta ao Google se a assinatura é válida,
     confere que a compra é DESTE aluno e grava assinaturas/{uid} (o mesmo registro que o site já lê para liberar o acesso).
   - atualizarAssinaturaPlay: o app chama ao abrir; reconfere a compra guardada (renovação, cancelamento, reembolso).
   - playNotificacoes: avisos em tempo real do Google (Pub/Sub, tópico "play-rtdn") para renovar/encerrar sem esperar o aluno abrir o app.
   O preço e o produto ficam no Play Console. Nada aqui usa segredo: a função roda com a conta de serviço do projeto, que o dono
   convida no Play Console (Usuários e permissões → API) com o papel "Ver dados financeiros e gerenciar pedidos". */
const { onRequest } = require("firebase-functions/v2/https");
const { onMessagePublished } = require("firebase-functions/v2/pubsub");
const logger = require("firebase-functions/logger");
const admin = require("firebase-admin");
const crypto = require("crypto");
const { GoogleAuth } = require("google-auth-library");

const REGIAO = "southamerica-east1";
const PACOTE = "app.logicacademy.estudos";
const PRODUTOS = ["papiro_mensal"];          // id da assinatura criada no Play Console
const API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/" + PACOTE;
const CARENCIA_MS = 3 * 864e5;               // se o pagamento falhar, o Google dá uns dias de carência: o acesso segue

const sha = t => crypto.createHash("sha256").update(String(t)).digest("hex");
/** Mesmo valor que o app manda ao Google na compra (obfuscatedAccountId): liga a compra a UMA conta do Papiro. */
const idDaConta = uid => sha("papiro:" + uid).slice(0, 32);

let _auth = null;
async function chamarGoogle(caminho, op = {}) {
  _auth = _auth || new GoogleAuth({ scopes: ["https://www.googleapis.com/auth/androidpublisher"] });
  const cli = await _auth.getClient();
  const tk = (await cli.getAccessToken()).token;
  const r = await fetch(API + caminho, { ...op, headers: { Authorization: "Bearer " + tk, "Content-Type": "application/json", ...(op.headers || {}) } });
  const corpo = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error("Google Play " + r.status); e.status = r.status; e.corpo = corpo; throw e; }
  return corpo;
}

/** Transforma a resposta do Google (subscriptionsv2) no que o Papiro precisa. Pura: testada sem rede. */
function interpretar(resp, uid, agora = Date.now()) {
  const linha = (resp.lineItems || []).find(l => PRODUTOS.includes(l.productId));
  if (!linha) return { ok: false, motivo: "produto-invalido" };
  const dono = resp.externalAccountIdentifiers && resp.externalAccountIdentifiers.obfuscatedExternalAccountId;
  if (uid && dono !== idDaConta(uid)) return { ok: false, motivo: "compra-de-outra-conta" };
  const fim = Date.parse(linha.expiryTime || "") || 0;
  const estado = resp.subscriptionState || "";
  let ate = 0;
  if (estado === "SUBSCRIPTION_STATE_ACTIVE" || estado === "SUBSCRIPTION_STATE_CANCELED") ate = fim;          // cancelada: vale até o fim do período já pago
  else if (estado === "SUBSCRIPTION_STATE_IN_GRACE_PERIOD") ate = Math.max(fim, agora) + CARENCIA_MS;
  // ON_HOLD, PAUSED, EXPIRED, PENDING: sem acesso
  return {
    ok: true, estado, ate, ativa: ate > agora, produto: linha.productId,
    renova: !!(linha.autoRenewingPlan && linha.autoRenewingPlan.autoRenewEnabled),
    teste: !!resp.testPurchase, pendenteReconhecer: resp.acknowledgementState === "ACKNOWLEDGEMENT_STATE_PENDING", pedido: resp.latestOrderId || ""
  };
}

async function consultar(token) { return chamarGoogle("/purchases/subscriptionsv2/tokens/" + encodeURIComponent(token)); }
async function reconhecer(produto, token) {
  try { await chamarGoogle(`/purchases/subscriptions/${encodeURIComponent(produto)}/tokens/${encodeURIComponent(token)}:acknowledge`, { method: "POST", body: "{}" }); }
  catch (e) { logger.warn("reconhecer compra", e.status, JSON.stringify(e.corpo || {}).slice(0, 200)); }
}

/** Grava o acesso. Nunca encurta um acesso maior que o aluno já tenha (cupom, Pix etc.). */
async function gravar(uid, r, tokenHash) {
  const ref = db().collection("assinaturas").doc(uid);
  const atual = await ref.get();
  const ateAtual = atual.exists && atual.data().ate ? atual.data().ate.toMillis() : 0;
  const origemPlay = atual.exists && atual.data().liberadoPor === "google-play";
  // só mexe se o registro já era do Google Play ou se a compra dá mais prazo que o atual
  if (!origemPlay && ateAtual >= r.ate) return false;
  const doc = {
    ate: admin.firestore.Timestamp.fromMillis(r.ate), plano: "google", status: r.ativa ? "ativo" : "encerrado",
    liberadoPor: "google-play", atualizado: admin.firestore.FieldValue.serverTimestamp(), renova: r.renova, estadoPlay: r.estado
  };
  await ref.set(doc, { merge: false });
  return true;
}
const db = () => admin.firestore();

async function uidDoLogin(req) {
  const m = /^Bearer (.+)$/.exec(req.get("Authorization") || "");
  if (!m) return null;
  try { return (await admin.auth().verifyIdToken(m[1])).uid; } catch (e) { return null; }
}

async function validarEGravar(uid, token) {
  const resp = await consultar(token);
  const r = interpretar(resp, uid);
  if (!r.ok) return r;
  if (r.pendenteReconhecer && r.ativa) await reconhecer(r.produto, token);
  const th = sha(token);
  const dono = await db().collection("comprasPlay").doc(th).get();
  if (dono.exists && dono.data().uid !== uid) return { ok: false, motivo: "compra-de-outra-conta" };
  await db().collection("comprasPlay").doc(th).set({ uid, produto: r.produto, token, atualizado: admin.firestore.FieldValue.serverTimestamp(), estado: r.estado }, { merge: true });
  await gravar(uid, r, th);
  return r;
}

exports.validarCompraPlay = onRequest({ region: REGIAO, cors: true, invoker: "public" }, async (req, res) => {
  if (req.method !== "POST") { res.status(405).json({ erro: "metodo" }); return; }
  const uid = await uidDoLogin(req);
  if (!uid) { res.status(401).json({ erro: "login" }); return; }
  const token = req.body && req.body.token;
  if (typeof token !== "string" || token.length < 20 || token.length > 2000) { res.status(400).json({ erro: "token" }); return; }
  try {
    const r = await validarEGravar(uid, token);
    if (!r.ok) { res.status(403).json({ erro: r.motivo }); return; }
    res.json({ ok: true, ativa: r.ativa, ate: r.ate, renova: r.renova, estado: r.estado });
  } catch (e) {
    logger.error("validarCompraPlay", e.status, e.message, JSON.stringify(e.corpo || {}).slice(0, 300));
    res.status(e.status === 404 || e.status === 410 ? 404 : 502).json({ erro: "google" });
  }
});

exports.atualizarAssinaturaPlay = onRequest({ region: REGIAO, cors: true, invoker: "public" }, async (req, res) => {
  if (req.method !== "POST") { res.status(405).json({ erro: "metodo" }); return; }
  const uid = await uidDoLogin(req);
  if (!uid) { res.status(401).json({ erro: "login" }); return; }
  try {
    const q = await db().collection("comprasPlay").where("uid", "==", uid).limit(5).get();
    let melhor = null;
    for (const d of q.docs) {
      try { const r = await validarEGravar(uid, d.data().token); if (r.ok && (!melhor || r.ate > melhor.ate)) melhor = r; } catch (e) { logger.warn("atualizar", e.status); }
    }
    res.json({ ok: true, ativa: !!(melhor && melhor.ativa), ate: melhor ? melhor.ate : 0 });
  } catch (e) { logger.error("atualizarAssinaturaPlay", e.message); res.status(500).json({ erro: "interno" }); }
});

exports.playNotificacoes = onMessagePublished({ topic: "play-rtdn", region: REGIAO }, async evento => {
  let msg; try { msg = JSON.parse(Buffer.from(evento.data.message.data, "base64").toString("utf8")); } catch (e) { return; }
  if (msg.packageName !== PACOTE) return;
  const n = msg.subscriptionNotification; if (!n || !n.purchaseToken) return;     // ignora avisos de teste e de compras avulsas
  const doc = await db().collection("comprasPlay").doc(sha(n.purchaseToken)).get();
  if (!doc.exists) { logger.info("aviso de compra desconhecida"); return; }
  try { await validarEGravar(doc.data().uid, n.purchaseToken); } catch (e) { logger.error("playNotificacoes", e.status, e.message); }
});

if (process.env.LA_TESTE) exports._teste = { interpretar, idDaConta };   // só nos testes locais
