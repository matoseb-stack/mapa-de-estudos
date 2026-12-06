package app.logicacademy.estudos;

import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.LinearLayout;
import android.widget.TextView;
import org.json.JSONObject;

/**
 * Cronômetro do pomodoro (ou do cronômetro livre) por cima de qualquer app do celular ou do tablet.
 * - Aparece quando o Logic Academy sai da frente com um tempo em andamento (e a pessoa deixou ligado).
 * - Quadro com o tempo e os botões: pausar/continuar, minimizar (vira uma bolinha só com o tempo) e esconder.
 * - Dá para arrastar; tocar no tempo abre o app no relógio. A conta do tempo é feita aqui (não depende do site estar ativo).
 * O site manda o estado por window.LogicAndroid.cronometro(json) e recebe o "pausar" por window.appCronometroAcao("alternar").
 */
public final class Sobreposicao {
    private Sobreposicao() { }

    public interface Acao { void executar(String acao); }

    private static Context ctx;
    private static Acao acao;
    private static final Handler H = new Handler(Looper.getMainLooper());
    private static WindowManager wm;
    private static LinearLayout raiz;
    private static WindowManager.LayoutParams lp;
    private static TextView tRotulo, tTempo, bPausa, bMin, bFechar;

    // estado vindo do site
    private static boolean ativo, rodando, pomodoro;
    private static long fim, restante, inicio, ms;
    private static String rotulo = "", sessao = "", textoFixo = "";
    // estado da janela
    private static boolean appNaFrente = true, minimizado = false;
    private static String escondidoPara = null;

    public static void iniciar(Context c, Acao a) {
        ctx = c.getApplicationContext();
        acao = a;
        wm = (WindowManager) ctx.getSystemService(Context.WINDOW_SERVICE);
    }

    public static boolean permitida(Context c) {
        return Build.VERSION.SDK_INT < 23 || Settings.canDrawOverlays(c);
    }

    public static boolean ligada() {
        return ctx != null && ctx.getSharedPreferences("logic", Context.MODE_PRIVATE).getBoolean("sobreposicao", true);
    }

    public static void ligar(boolean sim) {
        if (ctx == null) return;
        ctx.getSharedPreferences("logic", Context.MODE_PRIVATE).edit().putBoolean("sobreposicao", sim).apply();
        if (sim) escondidoPara = null;
        H.post(Sobreposicao::avaliar);
    }

    /** Estado do tempo mandado pelo site a cada mudança (começar, pausar, trocar de fase). */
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
            rotulo = o.optString("rotulo", "");
            textoFixo = o.optString("texto", "");
            String s = o.optString("tipo", "") + ":" + o.optString("sessao", "");
            if (!s.equals(sessao)) { sessao = s; escondidoPara = null; }
        } catch (Exception e) { ativo = false; }
        H.post(Sobreposicao::avaliar);
    }

    public static void appVisivel(boolean naFrente) {
        appNaFrente = naFrente;
        if (naFrente) escondidoPara = null;   // ao voltar para o app, o "esconder" vale até a próxima saída
        H.post(Sobreposicao::avaliar);
    }

    private static void avaliar() {
        boolean mostrar = ctx != null && ativo && !appNaFrente && ligada() && permitida(ctx) && !sessao.equals(escondidoPara);
        if (mostrar) mostrar(); else remover();
    }

    private static int dp(float v) {
        return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, ctx.getResources().getDisplayMetrics()));
    }

    private static TextView botao(String txt, String desc) {
        TextView b = new TextView(ctx);
        b.setText(txt);
        b.setContentDescription(desc);
        b.setTextColor(Color.WHITE);
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 17);
        b.setGravity(Gravity.CENTER);
        GradientDrawable f = new GradientDrawable();
        f.setShape(GradientDrawable.OVAL);
        f.setColor(0x33FFFFFF);
        b.setBackground(f);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(dp(40), dp(40));
        p.leftMargin = dp(6);
        b.setLayoutParams(p);
        return b;
    }

    private static void criar() {
        raiz = new LinearLayout(ctx);
        raiz.setOrientation(LinearLayout.HORIZONTAL);
        raiz.setGravity(Gravity.CENTER_VERTICAL);
        GradientDrawable fundo = new GradientDrawable();
        fundo.setCornerRadius(dp(22));
        fundo.setColor(0xF0111418);
        fundo.setStroke(dp(1), 0x5522D3EE);
        raiz.setBackground(fundo);
        raiz.setElevation(dp(8));

        LinearLayout txt = new LinearLayout(ctx);
        txt.setOrientation(LinearLayout.VERTICAL);
        tRotulo = new TextView(ctx);
        tRotulo.setTextColor(0xCCFFFFFF);
        tRotulo.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11);
        tRotulo.setSingleLine(true);
        tRotulo.setMaxWidth(dp(150));
        tTempo = new TextView(ctx);
        tTempo.setTextColor(Color.WHITE);
        tTempo.setTextSize(TypedValue.COMPLEX_UNIT_SP, 26);
        tTempo.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        txt.addView(tRotulo);
        txt.addView(tTempo);
        raiz.addView(txt);

        bPausa = botao("⏸", "Pausar");
        bMin = botao("–", "Minimizar");
        bFechar = botao("✕", "Esconder");
        raiz.addView(bPausa);
        raiz.addView(bMin);
        raiz.addView(bFechar);

        bPausa.setOnClickListener(v -> {
            // muda na hora aqui e avisa o site (que confirma mandando o estado novo)
            long agora = System.currentTimeMillis();
            if (rodando) { if (pomodoro) restante = Math.max(0, fim - agora); else ms = agora - inicio; rodando = false; }
            else { if (pomodoro) fim = agora + restante; else inicio = agora - ms; rodando = true; }
            desenhar();
            if (acao != null) acao.executar("alternar");
        });
        bMin.setOnClickListener(v -> { minimizado = true; desenhar(); });
        bFechar.setOnClickListener(v -> { escondidoPara = sessao; remover(); });
        tTempo.setOnClickListener(v -> { if (minimizado) { minimizado = false; desenhar(); } else abrirApp(); });
        tRotulo.setOnClickListener(v -> abrirApp());

        int tipo = Build.VERSION.SDK_INT >= 26 ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY : WindowManager.LayoutParams.TYPE_PHONE;
        lp = new WindowManager.LayoutParams(WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.WRAP_CONTENT, tipo,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS, PixelFormat.TRANSLUCENT);
        lp.gravity = Gravity.TOP | Gravity.START;
        android.content.SharedPreferences sp = ctx.getSharedPreferences("logic", Context.MODE_PRIVATE);
        lp.x = sp.getInt("sobre_x", dp(16));
        lp.y = sp.getInt("sobre_y", dp(120));

        // arrastar (com um toque curto continua sendo clique nos botões)
        View.OnTouchListener arrasta = new View.OnTouchListener() {
            float x0, y0; int lx, ly; boolean moveu;
            @Override
            public boolean onTouch(View v, MotionEvent e) {
                switch (e.getActionMasked()) {
                    case MotionEvent.ACTION_DOWN: x0 = e.getRawX(); y0 = e.getRawY(); lx = lp.x; ly = lp.y; moveu = false; return false;
                    case MotionEvent.ACTION_MOVE:
                        float dx = e.getRawX() - x0, dy = e.getRawY() - y0;
                        if (!moveu && Math.abs(dx) + Math.abs(dy) < dp(8)) return false;
                        moveu = true;
                        lp.x = Math.max(0, lx + (int) dx); lp.y = Math.max(0, ly + (int) dy);
                        try { wm.updateViewLayout(raiz, lp); } catch (Exception x) { }
                        return true;
                    case MotionEvent.ACTION_UP:
                    case MotionEvent.ACTION_CANCEL:
                        if (moveu) {
                            ctx.getSharedPreferences("logic", Context.MODE_PRIVATE).edit().putInt("sobre_x", lp.x).putInt("sobre_y", lp.y).apply();
                            return true;
                        }
                        return false;
                }
                return false;
            }
        };
        raiz.setOnTouchListener(arrasta);
        tTempo.setOnTouchListener(arrasta);
        tRotulo.setOnTouchListener(arrasta);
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
        long s = Math.max(0, t / 1000), h = s / 3600, m = (s / 60) % 60, x = s % 60;
        return h > 0 ? String.format(java.util.Locale.ROOT, "%d:%02d:%02d", h, m, x) : String.format(java.util.Locale.ROOT, "%02d:%02d", m, x);
    }

    private static final Runnable TIQUE = new Runnable() {
        @Override
        public void run() {
            if (raiz == null || raiz.getParent() == null) return;
            desenhar();
            H.postDelayed(this, 1000);
        }
    };

    private static void desenhar() {
        if (raiz == null) return;
        long agora = System.currentTimeMillis();
        String t;
        if (pomodoro) t = relogio(rodando && fim > 0 ? fim - agora : restante);
        else if (inicio > 0 || ms > 0) t = relogio(rodando && inicio > 0 ? agora - inicio : ms);
        else t = textoFixo;
        tTempo.setText((minimizado ? (pomodoro ? "🍅 " : "⏱ ") : "") + t);
        tRotulo.setText(rotulo + (rodando ? "" : " · pausado"));
        tRotulo.setVisibility(minimizado ? View.GONE : View.VISIBLE);
        int vis = minimizado ? View.GONE : View.VISIBLE;
        bPausa.setVisibility(vis); bMin.setVisibility(vis); bFechar.setVisibility(vis);
        bPausa.setText(rodando ? "⏸" : "▶");
        bPausa.setContentDescription(rodando ? "Pausar" : "Continuar");
        tTempo.setTextSize(TypedValue.COMPLEX_UNIT_SP, minimizado ? 16 : 26);
        int ph = minimizado ? dp(12) : dp(16), pv = minimizado ? dp(8) : dp(10);
        raiz.setPadding(ph, pv, minimizado ? dp(12) : dp(10), pv);
    }

    private static void mostrar() {
        try {
            if (raiz == null) criar();
            desenhar();
            if (raiz.getParent() == null) wm.addView(raiz, lp);
            H.removeCallbacks(TIQUE);
            H.postDelayed(TIQUE, 1000);
        } catch (Exception e) { remover(); }
    }

    private static void remover() {
        H.removeCallbacks(TIQUE);
        try { if (raiz != null && raiz.getParent() != null) wm.removeView(raiz); } catch (Exception e) { }
    }
}
