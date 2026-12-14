# Papiro (antes Logic Academy) — guia do projeto

Site de estudos em português (plano semanal, pomodoro/cronômetro, banco de questões, flashcards, IA, comunidade).

## Estrutura
- `index.html` — o app inteiro (HTML + CSS + JS num arquivo só). Edite direto aqui.
- `questoes/catalogo-provas.json` — catálogo de provas da triagem (provas, matérias, tópicos, fontes e o campo `conferido`). Edital novo: editar só esse arquivo (o `index.html` carrega com `catalogoPronto`).
- `questoes/` — banco de questões: `<prova>-<area>.json` + `indice-<prova>.json` (ENEM, EsPCEx, PISM, PAS) e imagens `questoes/<prova>/...webp`.
  Os índices também ficam embutidos no `index.html` (`QB_INDICE`, `QB_INDICE_ESP`, `QB_INDICE_PISM`, `QB_INDICE_PAS`).
- `firestore.rules` — regras do Firestore (grupos, chats, arquivos em partes, voz/WebRTC, presença, chamadas, ranking, desafios).
- `firebase.json` — hosting (site `logicacademy` + site antigo que redireciona) e regras.
- `icones/` (laranja = site de testes) e `icones-oficial/` (preto = site oficial; o workflow copia por cima no deploy).
- `firebase-config.js` — config pública do Firebase (projeto `mapa-de-estudos-d6eca`).

## Publicação (regra do dono: SEMPRE testes primeiro)
1. Commit/push na branch `main` → GitHub Pages = **site de testes** (`https://matoseb-stack.github.io/mapa-de-estudos/`, mostra a faixa "Versão de testes").
2. Só quando o dono disser "pode publicar no oficial": push da mesma versão na branch `producao` →
   `.github/workflows/firebase.yml` publica hosting + regras em **https://logicacademy.web.app** (precisa do segredo `FIREBASE_SERVICE_ACCOUNT`).
- `.github/workflows/regras.yml` (manual) publica só as regras do Firestore.

## Números do banco e amostra grátis
- Fonte única dos números: `python3 ferramentas/resumo.py` conta os arquivos do banco e gera `questoes/resumo.json`; reescreve os trechos `<!--resumo:total|marketing|provas|tabela-->` das páginas, as meta tags de `index.html`/`banco-de-questoes.html` e a constante `BANCO_MKT` do app. Marketing sempre arredonda para baixo ("10 mil" com 10.000). Rodar sempre que entrar prova nova.
- Amostra grátis sem login: `amostra.html` (`/amostra` por rewrite no `firebase.json`) sorteia 10 questões do ENEM de `questoes/amostra.json` (gerado por `python3 ferramentas/amostra.py`: só questões em texto, 2015–2023, com nível TRI). "Criar minha conta" → `./?criar=1` abre a aba de cadastro.
- Tela de entrada: prints reais em `img/print-*.webp` (`PRINTS_APP`); depoimentos (`DEPOIMENTOS`) e garantia (`GARANTIA_TXT`) só aparecem quando preenchidos — nunca inventar depoimento.
- Planos aguardando aprovação: `planos/pagamento-pix-automatico.md` (o Mercado Pago já está em `functions/index.js`) e `planos/funcionalidades-novas.md` (pasta fora da publicação).

## PDF de questões enviado solto (regra do dono)
Quando o dono mandar um PDF de questões sem outra instrução:
1. Ler tudo e identificar banca, ano, assunto, gabarito (oficial ou do material) e figuras.
2. Separar cada questão (do número até a última alternativa); texto de apoio comum vai junto em cada questão; figuras recortadas em `questoes/outras/<lote>/...webp`.
3. Classificar matéria e assunto pela lista oficial do banco (criar assunto novo só se nenhum servir); nível do material ou estimado.
4. Gabarito oficial/do material conferido questão por questão (`gf:"material"`); sem gabarito, resolver e marcar `gf:"resolvido"`; explicação curta em `exp`.
5. Não duplicar questão que já está no banco.
6. Gravar em `questoes/outras-<area>.json` (`p:"outras"`, `banca`, `ano`, `adapt`, `n` sequencial dentro de "outras") e atualizar `QB_INDICE_OUT` no `index.html`.
7. Ajustar fonte (banca/ano), formatação (expoentes, frações, símbolos) e nível quando precisar; publicar nos testes e **mandar direto para o oficial, sem esperar o "pronto"** (autorizado pelo dono para PDFs de exercícios). Depois, avisar o resumo: quantas entraram, quais já estavam no banco e o que foi ajustado.

## Papiro v4.0 (substitui "Logic Academy", Missões e Grupos)
- Nome **Papiro**, logo da pantera de óculos (ícones gerados do desenho enviado pelo dono: `icones/`, `icones-oficial/`, `img/papiro-*`). O domínio continua `logicacademy.web.app`; os apps Android/Windows ainda usam o nome e os identificadores antigos (`LogicAndroid`, `LogicAcademyApp`) — não renomear sem pedido.
- Visual claro, sem neon (pedido do dono, estilo Duolingo/Estratégia/GoodNotes): bloco `/* ===== Papiro: visual claro e limpo */` no fim do `<style>` do `index.html` (azul da marca `#2150d6`, cartões com borda de 2px, botões "de apertar", fonte Nunito). Neon removido de vez (`NEONS`, `data-neon`).
- **Missões, trilhas, vídeos da trilha, base sólida e nivelamento foram retirados** (`missoes/`, `Missoes.js`, `Trilha.js`). Semana não depende mais de missão (`avisoParadoHtml` fala da prova escolhida e abre a aba Provas).
- Aba **Provas** (`js/componentes/Provas.js`, ícone de lupa): busca por prova, ano ("ENEM 2019") ou assunto; por prova: Resumo (edital), O que mais cai (raio-x), Provas antigas (PDFs, simulado, treinar por ano), Insights, Para você (revisão inteligente) e Questões. Dados em `provas/<id>/raiox.json`, `provas.json`, `insights.json` e `provas/indice.json`, gerados por `python3 ferramentas/provas_dados.py` das questões do banco (rodar quando entrar prova nova). `window.__provaAbrir={id,aba}` abre direto numa prova.
- **Grupos e comunidade desligados** (`GRUPOS_LIGADOS=false`); o código e as regras do Firestore continuam.
- Início: cartão do cronômetro no topo (`timerCartaoHtml`, `atualizarCartaoTimer`, `INI`): pomodoro ou cronômetro, matéria do plano, 15/25/50/90 min e começar ali mesmo.
- **Fachada** (`renderFachada`, só no navegador e sem login; apps e `?criar=1`/`?entrar=1` vão direto ao login): palavra PAPIRO gigante (Geist 800) com a pantera recortada na frente (`img/papiro-pantera.webp`, recorte do logo), botões em pílula de contorno para baixar o Android (`LogicAcademy.apk`) e o Windows (`LogicAcademy-Instalador.exe`) com a versão lida de `versao.json`, fita de diferenciais em contorno passando atrás dos botões, grão de filme. Link "Entrar" leva ao formulário. CSS `.fch-*` em `css/componentes.css`.
- **Abertura** (`js/componentes/Intro.js`, `LAComp.Intro.tocar`): na fachada, uma vez por sessão (`sessionStorage pp_intro`): folhas de papiro flutuando + botão Começar → voo em direção à luz (canvas 2D) → estouro azul → frase "Conquiste sua aprovação agora." → revela a página. Tem Pular, respeita "reduzir movimento" e o som (whoosh) só toca depois do toque.
- Tipografia: títulos Bricolage Grotesque, texto Plus Jakarta Sans, números/cronômetro/fachada Geist (+ Geist Mono nos rótulos). Marca dentro do app = monograma "P" (a foto da pantera só aparece na fachada, nos ícones e nos apps). Barra lateral começa recolhida; dock de botões fixo embaixo em todas as telas (Início, Semana, Questões, Provas, Simulados, Mais).
- Provas sem questões no banco (ITA, IME, Vestibular UnB, UFBA) vivem só no `questoes/catalogo-provas.json`: campo `cai` (aba "O que mais cai" qualitativa, com fontes e sem porcentagens inventadas), `ponte` (botões para provas parecidas) e `so_provas:true` (some da triagem). UFBA entra pelo SiSU (ENEM); só Música/Teatro têm prova própria.
- **ITA e IME no banco** (`questoes/ita-<área>.json`, `questoes/ime-<área>.json`, imagens em `questoes/ita/<ano>/` e `questoes/ime/<ano>/`, `QB_INDICE_ITA`/`QB_INDICE_IME`): ITA = 1ª fase 2019–2026 dos PDFs oficiais de `vestibular.ita.br/provas.htm` (+ `gabarito_<ano>.pdf`; páginas escaneadas passam por OCR, 2025/2026 só têm Mat/Fís/Quí/Inglês; textos compartilhados e constantes entram como `texto-A-B.webp`/`apoio-<mat>.webp` ligados no `c`); IME = prova objetiva de Matemática (1–15), Física (16–30) e Química (31–40) dos PDFs íntegros do Eu Militar (`eumilitar.com/concursos/ime/provas-anteriores/`, o site oficial do IME não abre daqui), gabarito oficial; Português/Inglês do IME e as discursivas ainda não entraram. Anuladas ficam de fora. Assunto (`t`) por vizinhos mais parecidos do banco (aproximado). Ferramentas em `ferramentas/ita_ime/` (recortam pelas coordenadas do texto do PDF, ver o cabeçalho de cada uma); depois rodar `provas_dados.py` e `resumo.py`.
- Cupom de entrada, acesso pago e simulados continuam como antes. A aba **Simulados saiu do menu e da barra de baixo** (dez/2026); o simulado só abre de dentro de Provas (`irSimulados`).
- **Provas antigas com PDF** (`provas/<id>/pdf/<ano>.pdf`, listados em `provas/<id>/provas.json` no campo `arq`): EsPCEx 1996–2026, ESA, AFA, EPCAR, Colégio Naval, Escola Naval, EFOMM, ITA e IME, baixados do Eu Militar (`eumilitar.com/concursos/<prova>/provas-anteriores/`, PDFs em um bucket público do próprio site; capa do Eu Militar + prova + gabarito). Para provas sem banco, o catálogo tem `antigas:[[nome,url,obs]]` (links para acervos oficiais e de terceiros) e `cai` (temas que mais caem, só qualitativo e com fontes; para idiomas/SSA/UnB/UFBA a aba vira "Como é a prova"/"Como entrar"). Todas as provas do catálogo têm banco ou `cai` e foto (`provas/img/creditos.json`; fotos do Wikimedia Commons pegas pelas páginas de categoria e `Special:FilePath`, porque a API do Commons bloqueia por excesso de pedidos; algumas provas parecidas reutilizam a mesma foto). Os PDFs ficam no site de origem (links diretos do Eu Militar em `arq`), não no repositório. Mobile/Safari: nunca usar `background-attachment:fixed` no body (deixava a lista de provas preta ao rolar) e a barra de baixo tem 5 colunas.
- **Sem gamificação (dez/2026)**: `GAMIFICACAO=false` no topo do script do `index.html` desliga XP, níveis, sequência/ofensiva, conquistas, desafios e confete (cartão de XP, faixa de sequência no Início, avisos de lembrete falando de sequência). O código continua; religar só a pedido do dono. A "cor de destaque" do usuário foi retirada (o app ignora `acento` salvo) e `.btn.primary` usa `--grad-fg` (branco no claro, `--inv-fg` no escuro) para o texto nunca sumir.
- **Tema de Natal**: constante `NATAL` (liga sozinha de 1/dez a 6/jan; `?natal=1` liga, `?natal=0` desliga). Troca o logo do app/fachada por `img/papiro-logo-natal.png` e a pantera da fachada por `img/papiro-pantera-natal.webp` (gorro desenhado por cima do recorte) e acrescenta neve e luzinhas (`natalFachadaHtml`, CSS `.nat-*`). Os ícones dos apps e do site oficial não mudam.
- **Nome**: o texto visível é sempre "Papiro". Ficam com o nome antigo de propósito: domínio `logicacademy.web.app`, appId `app.logicacademy.estudos`, alias da assinatura `logicacademy`, `LogicAndroid`/`LogicAcademyApp`, arquivos `LogicAcademy*.apk/.exe` e o sal `logic-academy:` do hash de senha dos grupos. Mudar domínio/Play Store: decidir com o dono.

- `js/componentes/Biblioteca.js` (aba Biblioteca): e-books em `biblioteca/<matéria>/<arquivo>.pdf`, listados em `biblioteca/indice.json` (`{"livros":[{id,titulo,autor,materia,arquivo,paginas,descricao}]}`); matérias: mat, por, lit, fis, qui, bio, his, geo, fil, soc, ing, esp, red, out. Cada livro tem `sumario` (capítulos com assunto claro e subtópicos, cada um com a página do PDF) e o leitor (pdf.js) abre direto na página.
- Só entram livros de uso livre (domínio público, licença aberta ou reprodução autorizada, citando a fonte). Livros de editora/pirateados (ex.: FME do Z-Library) não vão para o site. Os atuais são o Livro Didático Público da SEED-PR (2006), "permitida a reprodução total ou parcial, desde que citada a fonte".

## Foco e comunidade (v3.42)
- Menu: "Estudar" (Início, Minha semana, Banco de questões, Missões, Pomodoro) na frente; o resto em "Mais ferramentas" (começa recolhido). Barra de baixo: Início, Semana, Questões, Missões, Mais.
- Telas fora do app (v3.43, `TELAS_FORA`): desafios (XP, molduras, títulos), idiomas, estante de anotações, PRO e mentoria; no perfil saem acessórios e privacidade social. O código continua; voltar só se o dono pedir.
- Comunidade desligada: chat, voz e ranking globais, amigos (`SO_CONVERSA`) e mensagens diretas (`MENSAGENS_LIGADAS=false`) — alunos menores/LGPD. O código continua; religar só com pedido do dono e com moderação/idade mínima.
- Grupos religados a pedido do dono (v3.55, `GRUPOS_LIGADOS`): menu "Comunidade" (Grupos, Buscar grupos); grupo público (aberto) ou privado (senha, só o hash fica guardado). Tempo de estudo segue privado: dentro do grupo cada membro publica o próprio tempo em `grupos/{gid}/membros/{uid}.rank` (`tempoNosGrupos`), lido só por membros (regra). Moderação: criador/admins apagam mensagens e removem membros; botão ⚑ denuncia mensagem → coleção `denuncias` → painel de administração ("Apagar mensagem" / "Descartar"). Sem mensagem direta a partir do grupo enquanto `MENSAGENS_LIGADAS=false`.
- Sem IA, o app não promete IA (botão "Montar minha semana", campo de observações escondido). Mensagens de erro sem termos técnicos (Firebase, Colaborador etc.).
- pdf.js só carrega quando alguém envia um PDF (`carregarPdfJs`). Visitante (quando existir) salva no aparelho (`la_visitante`).

## Acesso pago (regra do dono)
- Para usar o site é preciso conta + assinatura de R$ 10,00/mês (`ACESSO_PAGO`, `PRECO_ACESSO` no `index.html`): Pix combinado pelo WhatsApp, pedido em `pedidos/{uid}`, liberação no painel de administração (grava `assinaturas/{uid}.ate`, 31 dias). Sem modo visitante.
- Cupom de entrada (v3.55): campo opcional no cadastro (guardado em `la_cupom` e usado sozinho na tela de assinatura) e "Tem um cupom de entrada?" na tela de assinatura. `cupons/{código}` = `{dias, limite (0 = sem limite), usados, ativo}`, código sempre em minúsculas (`normCupom`). O aluno lê o cupom pelo código (não lista), usa um cupom por conta (`cuponsUsados/{uid}`) e grava a própria `assinaturas/{uid}` com `plano:"cupom"`, tudo conferido pelas regras (`cupomResgateOk`). Painel → Cupons: criar, pausar/reativar. Primeiro cupom: `matos` (31 dias, sem limite), criado sozinho quando o administrador abre o painel (`CUPONS_INICIAIS`). Testes das regras no emulador: `scratchpad/emu/teste.mjs`.
- Não pagam: o dono (`ADMIN_EMAIL`) e as contas de `ISENTOS` (hoje só a conta do emblema especial, a mesma de `EXCLUSIVOS`). Não incluir mais ninguém sem o dono pedir.
- A Mentoria com IA foi retirada (menu, rota e botões); os outros recursos de IA continuam.

## Vídeos de divulgação (preferência do dono)
- Não usar a voz sintetizada do Piper (soou artificial) nem legenda na tela.
- Personagens e cenário com modelos 3D prontos da internet, de licença livre (citar a fonte), em vez de formas montadas à mão, para não parecer feito por IA.
- Usar os modelos com as cores que já vêm no arquivo (sem repintar). Fontes que funcionam: Kenney (CC0, espelho `Kenney-CCO/Kenney-CCO.glb` no jsDelivr), Quaternius (CC0, `quaternius.trebeljahr.com/glb/...`), Kit Cidade Low Poly (CC0, `kayquer/kit-cidade-lowpoly`: ônibus, ponto, ruas brasileiras). O pacote de transporte do OpenGameArt vem sem cor — não usar.
- Voz: neural da Microsoft (`pt-BR-AntonioNeural` / `pt-BR-FranciscaNeural`) via edge-tts, apontando o certifi para o certificado do proxy. Kokoro e Piper soam robóticos.
- Processo em duas etapas: uma cria a cena e outra, separada, revisa antes de gravar (personagem atravessando cadeira/cama, pés flutuando, veículo fora da faixa, modelo sem cor, câmera dentro de objeto, trechos com tempo errado). Só gravar e entregar depois da revisão.

## Apps (Android .apk e Windows .exe)
- `apps/android` (Capacitor + código nativo em `apps/android/nativo`) e `apps/windows` (Electron). Os apps abrem o site oficial; o site fala com eles por `window.LogicAndroid` / `window.logicApp` (chamada em segundo plano, widget, lembretes agendados, versão).
- `.github/workflows/apps.yml` monta e publica em `releases/download/apps/` quando `apps/**` muda.
- Cronômetro por cima de outros apps (Android, v3.48): `apps/android/nativo/Sobreposicao.java` (janela `TYPE_APPLICATION_OVERLAY`, permissão `SYSTEM_ALERT_WINDOW`): aparece quando o app sai da frente com pomodoro/cronômetro ativo; arrastar, pausar/continuar, minimizar (bolinha), esconder (até a próxima saída ou sessão nova), tocar no tempo abre o relógio. O site (`FloatingTimer.js`) manda o estado por `LogicAndroid.cronometro(json)` só quando muda; o app conta o tempo sozinho; o pausar volta por `window.appCronometroAcao("alternar")`. v3.49: visual de cápsula (anel de progresso com ponto pulsante, tema claro/escuro do sistema, números de largura fixa), toque expande os botões (pausar, +1 min → `appCronometroAcao("mais1")`/`maisUmMinutoPomo`, fantasma 40%, som, recolher, esconder) e recolhe em 6 s; ao zerar: laranja pulsando + bipe `ToneGenerator` (mudo em `sobre_mudo`); encaixa na borda e fica 16 dp dentro da tela (também ao girar). No quadro do site: botões +1 e fantasma (classe `acordado` 2,5 s depois do toque). No app novo o vídeo-PiP fica desligado; o botão de janela do quadro liga/desliga (`ligarSobreposicao`) ou pede a permissão (`pedirSobreposicao`).
- `versao.json`: `site` é preenchido sozinho na publicação oficial; ao mudar um app, suba a versão em `apps/*/package.json` **e** em `versao.json` (`android`/`windows`) para os apps antigos avisarem.

## Segurança
- Nunca peça nem receba a chave da conta de serviço ou segredos do reCAPTCHA: vão só nos segredos do GitHub/Firebase.
- Nunca desligue a verificação TLS nem contorne captchas.

## Comunicação
- O dono escreve em português; responda em português simples, sem jargão.
