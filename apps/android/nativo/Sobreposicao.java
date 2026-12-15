package app.logicacademy.estudos;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.media.AudioManager;
import android.media.ToneGenerator;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.text.TextUtils;
import android.util.DisplayMetrics;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.LinearLayout;
import android.widget.TextView;
import org.json.JSONObject;
import java.util.Locale;

/**
 * Cronômetro do pomodoro (ou do cronômetro livre) por cima de qualquer app do celular ou do tablet — "cápsula dinâmica".
 * Estados: compacto (anel de progresso + ponto + rótulo + tempo) → toque expande os botões (pausar/continuar, +1 min,
 * modo fantasma, som, recolher, esconder) e recolhe sozinho depois de alguns segundos. Ao zerar o pomodoro: anel e borda
 * em cor de alerta pulsando e um bipe curto (dá para silenciar). Arrasta com o dedo, encaixa na borda mais próxima e
 * nunca sai da tela (16 dp de margem, também ao girar o aparelho). Tema claro/escuro do sistema.
 * A conta do tempo é feita aqui pelos horários reais (não depende do site estar ativo nem de contar segundos).
 * O site manda o estado por window.LogicAndroid.cronometro(json) e recebe as ações por window.appCronometroAcao("alternar"|"mais1").
 */
public final class Sobreposicao {
    private Sobreposicao() { }

    public interface Acao { void executar(String acao); }

    private static Context ctx;
    private static Acao acao;
    private static final Handler H = new Handler(Looper.getMainLooper());
    private static WindowManager wm;
    private static LinearLayout raiz, botoes;
    private static WindowManager.LayoutParams lp;
    private static Anel anel;
    private static TextView tRotulo, tTempo, bPausa, bMais, bFantasma, bSom, bMin, bFechar;
    private static GradientDrawable fundo;

    // estado vindo do site
    private static boolean ativo, rodando, pomodoro;
    private static long fim, restante, inicio, ms, total;
    private static String rotulo = "", sessao = "", textoFixo = "";
    // estado da janela
    private static boolean appNaFrente = true, expandido = false, concluido = false, escuroAtual = true, temaAplicado = false;
    private static String escondidoPara = null, bipouPara = null;

    private static final int MARGEM = 16;
    private static final int COR_POMO = 0xFF22D3EE, COR_CRONO = 0xFF4ADE80, COR_PAUSA = 0xFFFBBF24, COR_ALERTA = 0xFFF97316;

    public static void iniciar(Context c, Acao a) {
        ctx = c.getApplicationContext();
        acao = a;
        wm = (WindowManager) ctx.getSystemService(Context.WINDOW_SERVICE);
    }

    private static SharedPreferences prefs() { return ctx.getSharedPreferences("logic", Context.MODE_PRIVATE); }

    public static boolean permitida(Context c) {
        return Build.VERSION.SDK_INT < 23 || Settings.canDrawOverlays(c);
    }

    public static boolean ligada() { return ctx != null && prefs().getBoolean("sobreposicao", true); }

    public static void ligar(boolean sim) {
        if (ctx == null) return;
        prefs().edit().putBoolean("sobreposicao", sim).apply();
        if (sim) escondidoPara = null;
        H.post(Sobreposicao::avaliar);
    }

    /** Estado do tempo mandado pelo site a cada mudança (começar, pausar, +1 min, trocar de fase). */
    public static void estado(String json) {
        try {
            JSONObject o = new JSONObject(json == null ? "{}" : json);
            ativo = o.optBoolean("ativo", false);
            pomodoro = "pomodoro".equals(o.optString("tipo"));
            rodando = o.optBoolean("rodando", false);
            fim = o.optLong("fim", 0);
            restante = o.optLong("restante", 0);
            inicio = o.optLong("inicio", 0);
            ms = o.optLong("ms", 0);
            total = o.optLong("total", 0);
            rotulo = o.optString("rotulo", "");
            textoFixo = o.optString("texto", "");
            String s = o.optString("tipo", "") + ":" + o.optString("sessao", "");
            if (!s.equals(sessao)) { sessao = s; escondidoPara = null; bipouPara = null; }
        } catch (Exception e) { ativo = false; }
        H.post(Sobreposicao::avaliar);
    }

    public static void appVisivel(boolean naFrente) {
        appNaFrente = naFrente;
        if (naFrente) escondidoPara = null;   // ao voltar para o app, o "esconder" vale até a próxima saída
        H.post(Sobreposicao::avaliar);
    }

    private static void avaliar() {
        boolean fora = ctx != null && ativo && !appNaFrente && !sessao.equals(escondidoPara);
        boolean janela = fora && ligada() && permitida(ctx);
        if (janela) mostrar(); else remover();
        // plano B: sem a permissão de "sobrepor a outros apps", o tempo fica numa notificação fixa com o relógio correndo
        avisoNotificacao(fora && ligada() && !permitida(ctx));
    }

    private static final int NOTIF_ID = 4177;
    private static final String NOTIF_CANAL = "tempo_estudo";
    private static boolean avisoAtivo = false;

    private static void avisoNotificacao(boolean mostrar) {
        if (ctx == null) return;
        try {
            NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;
            if (!mostrar) { if (avisoAtivo) { nm.cancel(NOTIF_ID); avisoAtivo = false; } return; }
            if (Build.VERSION.SDK_INT >= 26) nm.createNotificationChannel(new NotificationChannel(NOTIF_CANAL, "Tempo de estudo", NotificationManager.IMPORTANCE_LOW));
            Intent abrir = ctx.getPackageManager().getLaunchIntentForPackage(ctx.getPackageName());
            PendingIntent pi = abrir == null ? null : PendingIntent.getActivity(ctx, 0, abrir, PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0));
            long agora = System.currentTimeMillis();
            Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(ctx, NOTIF_CANAL) : new Notification.Builder(ctx);
            b.setSmallIcon(ctx.getApplicationInfo().icon)
                    .setContentTitle(pomodoro ? "Pomodoro" : "Cronômetro")
                    .setContentText((rotulo.isEmpty() ? "" : rotulo + " · ") + (rodando ? "contando" : "pausado") + " · toque para voltar ao Papiro")
                    .setOngoing(true).setOnlyAlertOnce(true).setShowWhen(true);
            if (pi != null) b.setContentIntent(pi);
            if (rodando) {
                b.setUsesChronometer(true);
                if (pomodoro) { b.setWhen(fim > 0 ? fim : agora + restante); if (Build.VERSION.SDK_INT >= 24) b.setChronometerCountDown(true); }
                else b.setWhen(inicio > 0 ? inicio : agora - ms);
            } else { b.setUsesChronometer(false); b.setWhen(agora); }
            nm.notify(NOTIF_ID, b.build());
            avisoAtivo = true;
        } catch (Exception e) { }
    }

    private static int dp(float v) {
        return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, ctx.getResources().getDisplayMetrics()));
    }

    private static boolean escuro() {
        return (ctx.getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
    }

    /* ---------- anel de progresso com o ponto de status ---------- */
    static final class Anel extends View {
        float pct = 0; int cor = COR_POMO, trilho = 0x33FFFFFF; boolean pulsa = true, alerta = false;
        final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG); final RectF r = new RectF();
        Anel(Context c) { super(c); }
        @Override
        protected void onDraw(Canvas c) {
            float w = getWidth(), h = getHeight(), esp = w * 0.11f;
            r.set(esp, esp, w - esp, h - esp);
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(esp); p.setStrokeCap(Paint.Cap.ROUND);
            p.setColor(trilho); p.setAlpha(Math.max(40, (trilho >>> 24))); c.drawOval(r, p);
            long t = System.currentTimeMillis();
            float onda = (float) (0.5 + 0.5 * Math.sin(t / (alerta ? 160.0 : 260.0)));
            p.setColor(cor); if (alerta) p.setAlpha((int) (130 + 125 * onda));
            c.drawArc(r, -90, 360f * Math.max(0.02f, Math.min(1f, pct)), false, p);
            p.setStyle(Paint.Style.FILL); p.setColor(alerta ? COR_ALERTA : pulsa ? cor : COR_PAUSA);
            if (pulsa || alerta) p.setAlpha((int) (110 + 145 * onda));
            c.drawCircle(w / 2, h / 2, w * 0.13f, p);
            if (pulsa || alerta) postInvalidateDelayed(80);
        }
    }

    private static TextView botao(String txt, String desc) {
        TextView b = new TextView(ctx);
        b.setText(txt);
        b.setContentDescription(desc);
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
        b.setGravity(Gravity.CENTER);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        GradientDrawable f = new GradientDrawable();
        f.setShape(GradientDrawable.OVAL);
        b.setBackground(f);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(dp(36), dp(36));
        p.leftMargin = dp(5);
        b.setLayoutParams(p);
        return b;
    }

    private static void criar() {
        raiz = new LinearLayout(ctx);
        raiz.setOrientation(LinearLayout.HORIZONTAL);
        raiz.setGravity(Gravity.CENTER_VERTICAL);
        fundo = new GradientDrawable();
        fundo.setCornerRadius(dp(999));
        raiz.setBackground(fundo);
        raiz.setElevation(dp(10));
        raiz.setClickable(true);

        anel = new Anel(ctx);
        LinearLayout.LayoutParams pa = new LinearLayout.LayoutParams(dp(30), dp(30));
        pa.rightMargin = dp(8);
        raiz.addView(anel, pa);

        LinearLayout txt = new LinearLayout(ctx);
        txt.setOrientation(LinearLayout.VERTICAL);
        tRotulo = new TextView(ctx);
        tRotulo.setTextSize(TypedValue.COMPLEX_UNIT_SP, 10.5f);
        tRotulo.setSingleLine(true);
        tRotulo.setEllipsize(TextUtils.TruncateAt.END);
        tRotulo.setMaxWidth(dp(110));
        tTempo = new TextView(ctx);
        tTempo.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18);
        tTempo.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));   // números com a mesma largura: não "pulam"
        if (Build.VERSION.SDK_INT >= 21) tTempo.setFontFeatureSettings("tnum");
        txt.addView(tRotulo);
        txt.addView(tTempo);
        raiz.addView(txt);

        botoes = new LinearLayout(ctx);
        botoes.setOrientation(LinearLayout.HORIZONTAL);
        botoes.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout.LayoutParams pb = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        pb.leftMargin = dp(4);
        raiz.addView(botoes, pb);
        bPausa = botao("⏸", "Pausar");
        bMais = botao("+1", "Mais 1 minuto");
        bFantasma = botao("◐", "Modo fantasma (transparente)");
        bSom = botao("♪", "Som ao terminar");
        bMin = botao("‹", "Recolher");
        bFechar = botao("✕", "Esconder");
        for (TextView b : new TextView[]{bPausa, bMais, bFantasma, bSom, bMin, bFechar}) botoes.addView(b);

        bPausa.setOnClickListener(v -> {
            // muda na hora aqui e avisa o site (que confirma mandando o estado novo)
            long agora = System.currentTimeMillis();
            if (rodando) { if (pomodoro) restante = Math.max(0, fim - agora); else ms = agora - inicio; rodando = false; }
            else { if (pomodoro) fim = agora + restante; else inicio = agora - ms; rodando = true; }
            mexeu(); desenhar();
            if (acao != null) acao.executar("alternar");
        });
        bMais.setOnClickListener(v -> {
            if (!pomodoro) return;
            if (rodando) fim += 60000; else restante += 60000;
            total += 60000; concluido = false; bipouPara = null;
            mexeu(); desenhar();
            if (acao != null) acao.executar("mais1");
        });
        bFantasma.setOnClickListener(v -> { prefs().edit().putBoolean("sobre_fantasma", !fantasma()).apply(); mexeu(); desenhar(); });
        bSom.setOnClickListener(v -> { prefs().edit().putBoolean("sobre_mudo", !mudo()).apply(); mexeu(); desenhar(); });
        bMin.setOnClickListener(v -> { expandido = false; desenhar(); });
        bFechar.setOnClickListener(v -> { escondidoPara = sessao; remover(); });

        int tipo = Build.VERSION.SDK_INT >= 26 ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY : WindowManager.LayoutParams.TYPE_PHONE;
        lp = new WindowManager.LayoutParams(WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.WRAP_CONTENT, tipo,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS, PixelFormat.TRANSLUCENT);
        lp.gravity = Gravity.TOP | Gravity.START;
        lp.x = prefs().getInt("sobre_x", dp(MARGEM));
        lp.y = prefs().getInt("sobre_y", dp(120));

        // toque curto no corpo: compacto ↔ expandido (no expandido, tocar no tempo abre o relógio no app)
        raiz.setOnClickListener(v -> { if (!expandido) { expandido = true; mexeu(); desenhar(); } });
        txt.setOnClickListener(v -> { if (expandido) abrirApp(); else { expandido = true; mexeu(); desenhar(); } });
        anel.setOnClickListener(v -> { expandido = !expandido; mexeu(); desenhar(); });

        // arrastar pelo corpo (os botões continuam com o clique deles); ao soltar, encaixa na borda mais próxima
        View.OnTouchListener arrasta = new View.OnTouchListener() {
            float x0, y0; int lx, ly; boolean moveu;
            @Override
            public boolean onTouch(View v, MotionEvent e) {
                switch (e.getActionMasked()) {
                    case MotionEvent.ACTION_DOWN:
                        x0 = e.getRawX(); y0 = e.getRawY(); lx = lp.x; ly = lp.y; moveu = false;
                        raiz.setAlpha(1f); return false;
                    case MotionEvent.ACTION_MOVE:
                        float dx = e.getRawX() - x0, dy = e.getRawY() - y0;
                        if (!moveu && Math.abs(dx) + Math.abs(dy) < dp(8)) return false;
                        moveu = true;
                        lp.x = lx + (int) dx; lp.y = ly + (int) dy; prender(false);
                        try { wm.updateViewLayout(raiz, lp); } catch (Exception x) { }
                        return true;
                    case MotionEvent.ACTION_UP:
                    case MotionEvent.ACTION_CANCEL:
                        mexeu();
                        if (moveu) {
                            prender(true);
                            try { wm.updateViewLayout(raiz, lp); } catch (Exception x) { }
                            prefs().edit().putInt("sobre_x", lp.x).putInt("sobre_y", lp.y).apply();
                            return true;
                        }
                        return false;
                }
                return false;
            }
        };
        raiz.setOnTouchListener(arrasta);
        txt.setOnTouchListener(arrasta);
        anel.setOnTouchListener(arrasta);
    }

    private static boolean fantasma() { return prefs().getBoolean("sobre_fantasma", false); }
    private static boolean mudo() { return prefs().getBoolean("sobre_mudo", false); }

    // modo fantasma: depois de mexer, volta a ficar transparente; o expandido recolhe sozinho
    private static long ultimoToque = 0;
    private static void mexeu() { ultimoToque = System.currentTimeMillis(); if (raiz != null) raiz.setAlpha(1f); }

    /** Mantém dentro da tela com 16 dp de margem; com encaixar=true, gruda na borda esquerda ou direita mais próxima. */
    private static void prender(boolean encaixar) {
        if (raiz == null || lp == null) return;
        DisplayMetrics dm = ctx.getResources().getDisplayMetrics();
        int w = raiz.getWidth() > 0 ? raiz.getWidth() : dp(170), h = raiz.getHeight() > 0 ? raiz.getHeight() : dp(48), m = dp(MARGEM);
        int maxX = Math.max(m, dm.widthPixels - w - m), maxY = Math.max(m, dm.heightPixels - h - m);
        if (encaixar) lp.x = (lp.x + w / 2 < dm.widthPixels / 2) ? m : maxX;
        lp.x = Math.max(m, Math.min(maxX, lp.x));
        lp.y = Math.max(m, Math.min(maxY, lp.y));
    }

    private static void abrirApp() {
        try {
            Intent i = new Intent(ctx, MainActivity.class);
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_REORDER_TO_FRONT);
            i.putExtra(SequenciaWidget.EXTRA_ABRIR, pomodoro ? "pomodoro" : "cronometro");
            ctx.startActivity(i);
        } catch (Exception e) { }
    }

    private static String relogio(long t) {
        long s = Math.max(0, (t + 999) / 1000), h = s / 3600, m = (s / 60) % 60, x = s % 60;
        return h > 0 ? String.format(Locale.ROOT, "%d:%02d:%02d", h, m, x) : String.format(Locale.ROOT, "%02d:%02d", m, x);
    }

    private static void bipe() {
        if (mudo()) return;
        try {
            final ToneGenerator tg = new ToneGenerator(AudioManager.STREAM_NOTIFICATION, 55);
            tg.startTone(ToneGenerator.TONE_PROP_BEEP2, 260);
            H.postDelayed(tg::release, 600);
        } catch (Exception e) { }
    }

    private static final Runnable TIQUE = new Runnable() {
        @Override
        public void run() {
            if (raiz == null || raiz.getParent() == null) return;
            long agora = System.currentTimeMillis();
            if (expandido && agora - ultimoToque > 6000) expandido = false;
            if (fantasma() && agora - ultimoToque > 2500) raiz.setAlpha(0.4f);
            desenhar();
            H.postDelayed(this, 500);
        }
    };

    private static void aplicarTema() {
        boolean esc = escuro();
        if (temaAplicado && esc == escuroAtual) return;
        temaAplicado = true; escuroAtual = esc;
        int texto = esc ? 0xFFFFFFFF : 0xFF0F172A, sub = esc ? 0xB3FFFFFF : 0x990F172A, bt = esc ? 0x24FFFFFF : 0x140F172A;
        tTempo.setTextColor(texto); tRotulo.setTextColor(sub);
        for (TextView b : new TextView[]{bPausa, bMais, bFantasma, bSom, bMin, bFechar}) {
            b.setTextColor(texto); ((GradientDrawable) b.getBackground()).setColor(bt);
        }
        anel.trilho = esc ? 0x33FFFFFF : 0x220F172A;
    }

    private static void desenhar() {
        if (raiz == null) return;
        aplicarTema();
        long agora = System.currentTimeMillis();
        String t; float pct;
        if (pomodoro) {
            long falta = rodando && fim > 0 ? fim - agora : restante;
            t = relogio(falta);
            long tot = Math.max(total, Math.max(falta, 1));
            pct = 1f - Math.max(0, falta) / (float) tot;
            boolean acabou = rodando && falta <= 0;
            if (acabou && !sessao.equals(bipouPara)) { bipouPara = sessao; bipe(); }
            concluido = acabou;
        } else {
            long dec = inicio > 0 || ms > 0 ? (rodando && inicio > 0 ? agora - inicio : ms) : 0;
            t = dec > 0 || inicio > 0 ? relogio(dec) : textoFixo;
            pct = total > 0 ? Math.min(1f, dec / (float) total) : (dec % 60000) / 60000f;   // sem meta: o anel dá a volta a cada minuto
            concluido = false;
        }
        tTempo.setText(t);
        tRotulo.setText(concluido ? "Tempo esgotado!" : (rotulo + (rodando ? "" : " · pausado")));
        anel.pct = pct; anel.pulsa = rodando && !concluido; anel.alerta = concluido;
        anel.cor = concluido ? COR_ALERTA : !rodando ? COR_PAUSA : pomodoro ? COR_POMO : COR_CRONO;
        anel.invalidate();
        boolean esc = escuroAtual;
        fundo.setColor(esc ? 0xE6121820 : 0xF2FFFFFF);
        fundo.setStroke(dp(concluido ? 2 : 1), concluido ? COR_ALERTA : esc ? 0x33FFFFFF : 0x1F0F172A);

        botoes.setVisibility(expandido ? View.VISIBLE : View.GONE);
        bMais.setVisibility(pomodoro ? View.VISIBLE : View.GONE);
        bPausa.setText(rodando ? "⏸" : "▶");
        bPausa.setContentDescription(rodando ? "Pausar" : "Continuar");
        bFantasma.setAlpha(fantasma() ? 1f : 0.55f);
        bSom.setText(mudo() ? "🔕" : "♪");
        bSom.setContentDescription(mudo() ? "Som desligado" : "Som ligado");
        raiz.setPadding(dp(8), dp(7), dp(expandido ? 8 : 16), dp(7));
        if (!fantasma() || concluido) raiz.setAlpha(1f);
        // depois de girar a tela ou mudar de tamanho, continua visível
        int ox = lp.x, oy = lp.y; prender(false);
        if ((ox != lp.x || oy != lp.y) && raiz.getParent() != null) { try { wm.updateViewLayout(raiz, lp); } catch (Exception e) { } }
    }

    private static void mostrar() {
        try {
            if (raiz == null) criar();
            desenhar();
            if (raiz.getParent() == null) { wm.addView(raiz, lp); mexeu(); }
            H.removeCallbacks(TIQUE);
            H.postDelayed(TIQUE, 500);
        } catch (Exception e) { remover(); }
    }

    private static void remover() {
        H.removeCallbacks(TIQUE);
        try { if (raiz != null && raiz.getParent() != null) wm.removeView(raiz); } catch (Exception e) { }
    }
}
