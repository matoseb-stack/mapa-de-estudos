package app.logicacademy.estudos;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;
import com.getcapacitor.BridgeActivity;
import org.json.JSONObject;

/**
 * Versão do app para a Google Play Store: sem atualização por APK de fora da loja, sem janelinha por cima de outros apps,
 * sem chamadas de voz/vídeo e sem login Google/Apple dentro do navegador embutido (o site sabe disso por LogicAndroid.canal()).
 * A ponte com o site é pequena de propósito: só lembretes, widget, notificações, versão e abrir links.
 */
public class MainActivity extends BridgeActivity {
    private Compras compras;

    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        WebView wv = getBridge().getWebView();
        wv.addJavascriptInterface(new Ponte(), "LogicAndroid");
        // assinatura pelo Google Play: o app entrega o "purchaseToken" ao site, que confere no servidor
        compras = new Compras(this, (ev, json) -> runOnUiThread(() -> {
            try { getBridge().getWebView().evaluateJavascript("window.appPlay&&appPlay(" + JSONObject.quote(ev) + "," + JSONObject.quote(json) + ")", null); } catch (Exception e) { }
        }));
        // Android 13+: pedir para mostrar notificações (lembretes de estudo)
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 1);
        }
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        abrirPedido(intent);
    }

    @Override
    public void onResume() {
        super.onResume();
        abrirPedido(getIntent());
    }

    /** Toque no widget (ex.: botão "Estudar"): abre a tela pedida assim que o site estiver pronto e logado. */
    void abrirPedido(Intent intent) {
        if (intent == null) return;
        String tela = intent.getStringExtra(SequenciaWidget.EXTRA_ABRIR);
        if (tela == null || tela.isEmpty() || "inicio".equals(tela)) return;
        intent.removeExtra(SequenciaWidget.EXTRA_ABRIR);
        final String js = "(typeof abrirPorUrl==='function'&&abrirPorUrl('./?abrir='+" + JSONObject.quote(tela) + ")===true)";
        final android.os.Handler h = new android.os.Handler(android.os.Looper.getMainLooper());
        final int[] tentativas = {0};
        Runnable tentar = new Runnable() {
            @Override
            public void run() {
                try {
                    getBridge().getWebView().evaluateJavascript(js, r -> {
                        if (!"true".equals(r) && ++tentativas[0] < 60) h.postDelayed(this, 500);
                    });
                } catch (Exception e) { if (++tentativas[0] < 60) h.postDelayed(this, 500); }
            }
        };
        h.postDelayed(tentar, 300);
    }

    /** "Voltar" na primeira tela só esconde o app (não fecha). */
    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        WebView wv = getBridge() != null ? getBridge().getWebView() : null;
        if (wv != null && wv.canGoBack()) wv.goBack();
        else moveTaskToBack(true);
    }

    private class Ponte {
        /** O site usa isto para saber que está no app da Play Store. */
        @JavascriptInterface
        public String canal() { return "play"; }

        /** Preço da assinatura no Google Play (chega em window.appPlay("produto", ...)). */
        @JavascriptInterface
        public void precoAssinatura(String id) { if (compras != null) compras.produto(id); }

        /** Abre a tela de compra do Google; idConta liga a compra a esta conta do Papiro. */
        @JavascriptInterface
        public void comprarAssinatura(String id, String idConta) { if (compras != null) runOnUiThread(() -> compras.comprar(id, idConta)); }

        /** Reconhece a compra no Google (o Google devolve o dinheiro sozinho se a compra não for reconhecida em 3 dias). */
        @JavascriptInterface
        public void confirmarCompra(String token) { if (compras != null && token != null) compras.reconhecer(token); }

        /** Procura assinaturas já feitas nesta conta Google (chega em window.appPlay("restauradas", ...)). */
        @JavascriptInterface
        public void restaurarCompras() { if (compras != null) compras.restaurar(); }

        @JavascriptInterface
        public String versao() {
            try { return getPackageManager().getPackageInfo(getPackageName(), 0).versionName; } catch (Exception e) { return ""; }
        }

        @JavascriptInterface
        public void widget(String json) {
            getSharedPreferences("logic", MODE_PRIVATE).edit().putString("widget", json).apply();
            SequenciaWidget.atualizarTodos(MainActivity.this);
        }

        @JavascriptInterface
        public void agendar(String json) { Lembretes.agendar(MainActivity.this, json); }

        @JavascriptInterface
        public void notificar(String titulo, String texto) { Lembretes.mostrar(MainActivity.this, titulo, texto); }

        /** Abre um endereço seguro (https) no navegador do celular. */
        @JavascriptInterface
        public void abrirLink(String url) {
            if (url == null || !url.startsWith("https://")) return;
            try {
                Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
            } catch (Exception e) { }
        }

        @JavascriptInterface
        public void permitirNotificacoes() {
            if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                runOnUiThread(() -> requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 1));
            }
        }
    }
}
