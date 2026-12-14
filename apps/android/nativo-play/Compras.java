package app.logicacademy.estudos;

import android.app.Activity;
import android.os.Handler;
import android.os.Looper;
import com.android.billingclient.api.AcknowledgePurchaseParams;
import com.android.billingclient.api.BillingClient;
import com.android.billingclient.api.BillingClientStateListener;
import com.android.billingclient.api.BillingFlowParams;
import com.android.billingclient.api.BillingResult;
import com.android.billingclient.api.PendingPurchasesParams;
import com.android.billingclient.api.ProductDetails;
import com.android.billingclient.api.Purchase;
import com.android.billingclient.api.PurchasesUpdatedListener;
import com.android.billingclient.api.QueryProductDetailsParams;
import com.android.billingclient.api.QueryPurchasesParams;
import java.util.ArrayList;
import java.util.List;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Assinatura pelo Google Play (Play Billing). O app só mostra o preço, abre a tela de compra do Google e entrega o
 * "purchaseToken" ao site; quem confere a compra e libera o acesso é o servidor (função validarCompraPlay).
 * Eventos enviados ao site (window.appPlay(evento, json)):
 *   "pronto"   {}                                  Play Billing conectado
 *   "indisponivel" {motivo}                         sem Play Store / sem Billing neste aparelho
 *   "produto"  {id, preco, periodo}                 preço da assinatura, no formato local (ex.: "R$ 10,00")
 *   "compra"   {token, produtos[], estado}          compra concluída ("comprado") ou aguardando pagamento ("pendente")
 *   "cancelado" {}                                  a pessoa fechou a tela de compra
 *   "erro"     {msg}
 *   "restauradas" {compras:[{token, produtos[]}]}   compras ativas encontradas na conta Google (reinstalação, outro aparelho)
 */
public class Compras implements PurchasesUpdatedListener {
    public interface Saida { void evento(String nome, String json); }

    private final Activity atividade;
    private final Saida saida;
    private final Handler h = new Handler(Looper.getMainLooper());
    private BillingClient cliente;
    private boolean conectado = false;
    private final List<ProductDetails> produtos = new ArrayList<>();

    public Compras(Activity a, Saida s) {
        atividade = a;
        saida = s;
        try {
            cliente = BillingClient.newBuilder(a)
                    .setListener(this)
                    .enablePendingPurchases(PendingPurchasesParams.newBuilder().enableOneTimeProducts().build())
                    .enableAutoServiceReconnection()
                    .build();
            conectar(null);
        } catch (Throwable t) {
            cliente = null;
            emitir("indisponivel", "{\"motivo\":\"billing\"}");
        }
    }

    private void emitir(String nome, String json) { saida.evento(nome, json); }

    private void conectar(final Runnable depois) {
        if (cliente == null) return;
        if (conectado && cliente.isReady()) { if (depois != null) depois.run(); return; }
        cliente.startConnection(new BillingClientStateListener() {
            @Override public void onBillingSetupFinished(BillingResult r) {
                conectado = r.getResponseCode() == BillingClient.BillingResponseCode.OK;
                if (conectado) { emitir("pronto", "{}"); if (depois != null) depois.run(); }
                else emitir("indisponivel", "{\"motivo\":\"codigo" + r.getResponseCode() + "\"}");
            }
            @Override public void onBillingServiceDisconnected() { conectado = false; }
        });
    }

    /** Consulta o preço da assinatura no Google (já no formato e na moeda da pessoa). */
    public void produto(final String id) {
        conectar(() -> {
            QueryProductDetailsParams q = QueryProductDetailsParams.newBuilder()
                    .setProductList(java.util.Collections.singletonList(QueryProductDetailsParams.Product.newBuilder()
                            .setProductId(id).setProductType(BillingClient.ProductType.SUBS).build()))
                    .build();
            cliente.queryProductDetailsAsync(q, (r, res) -> {
                List<ProductDetails> lista = res == null ? null : res.getProductDetailsList();
                if (r.getResponseCode() != BillingClient.BillingResponseCode.OK || lista == null || lista.isEmpty()) {
                    emitir("indisponivel", "{\"motivo\":\"produto\"}");
                    return;
                }
                produtos.clear();
                produtos.addAll(lista);
                ProductDetails pd = lista.get(0);
                List<ProductDetails.SubscriptionOfferDetails> ofertas = pd.getSubscriptionOfferDetails();
                if (ofertas == null || ofertas.isEmpty()) { emitir("indisponivel", "{\"motivo\":\"oferta\"}"); return; }
                List<ProductDetails.PricingPhase> fases = ofertas.get(0).getPricingPhases().getPricingPhaseList();
                ProductDetails.PricingPhase fase = fases.get(fases.size() - 1);
                try {
                    JSONObject o = new JSONObject();
                    o.put("id", pd.getProductId());
                    o.put("preco", fase.getFormattedPrice());
                    o.put("periodo", fase.getBillingPeriod());
                    emitir("produto", o.toString());
                } catch (Exception e) { emitir("erro", "{\"msg\":\"produto\"}"); }
            });
        });
    }

    /** Abre a tela de compra do Google. idConta liga a compra a UMA conta do Papiro (o servidor confere). */
    public void comprar(final String id, final String idConta) {
        conectar(() -> {
            ProductDetails pd = null;
            for (ProductDetails p : produtos) if (p.getProductId().equals(id)) pd = p;
            if (pd == null || pd.getSubscriptionOfferDetails() == null || pd.getSubscriptionOfferDetails().isEmpty()) { emitir("indisponivel", "{\"motivo\":\"produto\"}"); return; }
            final ProductDetails alvo = pd;
            h.post(() -> {
                BillingFlowParams.ProductDetailsParams pdp = BillingFlowParams.ProductDetailsParams.newBuilder()
                        .setProductDetails(alvo).setOfferToken(alvo.getSubscriptionOfferDetails().get(0).getOfferToken()).build();
                BillingFlowParams fp = BillingFlowParams.newBuilder()
                        .setProductDetailsParamsList(java.util.Collections.singletonList(pdp))
                        .setObfuscatedAccountId(idConta == null ? "" : idConta).build();
                BillingResult r = cliente.launchBillingFlow(atividade, fp);
                if (r.getResponseCode() != BillingClient.BillingResponseCode.OK) emitir("erro", "{\"msg\":\"compra-" + r.getResponseCode() + "\"}");
            });
        });
    }

    /** Procura assinaturas ativas na conta Google (para quem reinstalou o app ou trocou de aparelho). */
    public void restaurar() {
        conectar(() -> cliente.queryPurchasesAsync(QueryPurchasesParams.newBuilder().setProductType(BillingClient.ProductType.SUBS).build(), (r, lista) -> {
            try {
                JSONArray arr = new JSONArray();
                if (r.getResponseCode() != BillingClient.BillingResponseCode.OK || lista == null) {
                    emitir("erro", "{\"msg\":\"consulta-" + r.getResponseCode() + "\"}");   // não confundir "não consegui consultar" com "não tem assinatura"
                    return;
                }
                {
                    for (Purchase p : lista) {
                        if (p.getPurchaseState() != Purchase.PurchaseState.PURCHASED) continue;
                        if (!p.isAcknowledged()) reconhecer(p.getPurchaseToken());
                        JSONObject o = new JSONObject();
                        o.put("token", p.getPurchaseToken());
                        o.put("produtos", new JSONArray(p.getProducts()));
                        arr.put(o);
                    }
                }
                emitir("restauradas", new JSONObject().put("compras", arr).toString());
            } catch (Exception e) { emitir("erro", "{\"msg\":\"restaurar\"}"); }
        }));
    }

    /** Reconhece a compra no Google. Sem isso, o Google cancela e devolve o dinheiro em 3 dias. Compras já reconhecidas são ignoradas. */
    public void reconhecer(String token) {
        conectar(() -> cliente.acknowledgePurchase(AcknowledgePurchaseParams.newBuilder().setPurchaseToken(token).build(), r -> { }));
    }

    @Override
    public void onPurchasesUpdated(BillingResult r, List<Purchase> lista) {
        int c = r.getResponseCode();
        if (c == BillingClient.BillingResponseCode.USER_CANCELED) { emitir("cancelado", "{}"); return; }
        if (c == BillingClient.BillingResponseCode.ITEM_ALREADY_OWNED) { restaurar(); return; }
        if (c != BillingClient.BillingResponseCode.OK || lista == null) { emitir("erro", "{\"msg\":\"compra-" + c + "\"}"); return; }
        for (Purchase p : lista) {
            try {
                JSONObject o = new JSONObject();
                o.put("token", p.getPurchaseToken());
                o.put("produtos", new JSONArray(p.getProducts()));
                o.put("estado", p.getPurchaseState() == Purchase.PurchaseState.PURCHASED ? "comprado" : "pendente");
                emitir("compra", o.toString());
            } catch (Exception e) { emitir("erro", "{\"msg\":\"compra\"}"); }
        }
    }
}
