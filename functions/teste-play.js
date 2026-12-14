// Testa a leitura da resposta do Google Play sem rede: LA_TESTE=1 node teste-play.js
process.env.LA_TESTE = "1";
const Module = require("module");
const orig = Module._load;
Module._load = function (req, ...r) {   // sem Firebase de verdade: só a função pura é testada
  if (req === "firebase-admin" || req.startsWith("firebase-functions") || req === "google-auth-library") return new Proxy({}, { get: () => () => ({}) });
  return orig.call(this, req, ...r);
};
const { _teste } = require("./play.js");
const assert = require("assert");
const agora = Date.parse("2026-12-14T12:00:00Z"), uid = "abc123";
const base = (estado, expira, extra = {}) => ({ subscriptionState: estado, lineItems: [{ productId: "papiro_mensal", expiryTime: expira, autoRenewingPlan: { autoRenewEnabled: true } }],
  externalAccountIdentifiers: { obfuscatedExternalAccountId: _teste.idDaConta(uid) }, acknowledgementState: "ACKNOWLEDGEMENT_STATE_PENDING", ...extra });
let n = 0; const T = (nome, f) => { f(); n++; console.log("ok  ", nome); };
T("assinatura ativa libera até o fim do período", () => { const r = _teste.interpretar(base("SUBSCRIPTION_STATE_ACTIVE", "2027-01-14T12:00:00Z"), uid, agora); assert(r.ok && r.ativa && r.ate === Date.parse("2027-01-14T12:00:00Z") && r.renova && r.pendenteReconhecer); });
T("cancelada continua valendo até vencer", () => { const r = _teste.interpretar(base("SUBSCRIPTION_STATE_CANCELED", "2026-12-20T12:00:00Z"), uid, agora); assert(r.ok && r.ativa); });
T("cancelada e vencida não libera", () => { const r = _teste.interpretar(base("SUBSCRIPTION_STATE_CANCELED", "2026-12-01T12:00:00Z"), uid, agora); assert(r.ok && !r.ativa); });
T("carência de pagamento mantém o acesso", () => { const r = _teste.interpretar(base("SUBSCRIPTION_STATE_IN_GRACE_PERIOD", "2026-12-13T12:00:00Z"), uid, agora); assert(r.ok && r.ativa); });
T("em espera (pagamento falhou) não libera", () => { const r = _teste.interpretar(base("SUBSCRIPTION_STATE_ON_HOLD", "2026-12-13T12:00:00Z"), uid, agora); assert(r.ok && !r.ativa); });
T("expirada não libera", () => { const r = _teste.interpretar(base("SUBSCRIPTION_STATE_EXPIRED", "2026-11-01T12:00:00Z"), uid, agora); assert(r.ok && !r.ativa); });
T("compra de outra conta é recusada", () => { const r = _teste.interpretar(base("SUBSCRIPTION_STATE_ACTIVE", "2027-01-14T12:00:00Z"), "outro", agora); assert(!r.ok && r.motivo === "compra-de-outra-conta"); });
T("produto desconhecido é recusado", () => { const x = base("SUBSCRIPTION_STATE_ACTIVE", "2027-01-14T12:00:00Z"); x.lineItems[0].productId = "outro"; const r = _teste.interpretar(x, uid, agora); assert(!r.ok && r.motivo === "produto-invalido"); });
T("compra sem identificador da conta é recusada", () => { const x = base("SUBSCRIPTION_STATE_ACTIVE", "2027-01-14T12:00:00Z"); delete x.externalAccountIdentifiers; assert(!_teste.interpretar(x, uid, agora).ok); });
console.log(n + " testes ok");
