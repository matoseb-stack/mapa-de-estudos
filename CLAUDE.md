# Logic Academy — guia do projeto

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

## Missões e Biblioteca
- `js/componentes/Missoes.js` (aba Missões). Missão PISM 1: `missoes/pism1/ufjf.webp` (foto, domínio público), `raiox.json` e `provas.json` gerados das questões do banco (Módulo I), PDFs em `missoes/pism1/provas/`. A música tema é sintetizada no navegador (sem arquivo). "Treinar" abre o banco com o filtro `mo:"I"`.
- Trilha (aba 🗺️ da missão, `js/componentes/Trilha.js`): `missoes/pism1/trilha.json` com "Guia do ano" e "Reta final" (unidades → etapas `licao|desafio|simulado|trofeu`, assuntos do banco, livro/página). Treino com questões do Módulo I; 60% conclui; estrelas, XP e ofensiva salvos no documento `trilha` da conta.
- Missão ENEM (mesmo componente): `missoes/enem/enem.webp` (Agência Brasil, CC BY 3.0 BR), `raiox.json`/`provas.json` gerados do banco ENEM inteiro, `trilha.json` pela Matriz de Referência (guia do ano + reta final, o que mais cai primeiro). A trilha (`Trilha.js`) recebe a config da missão (`id`, `dir`, `arq`, `filtro`, `rotulo`); o progresso de cada missão fica em `trilha.<id>`.
- ENEM 2024 e 2025: recortados do caderno azul (uma imagem por questão em `questoes/enem/<ano>/`, texto em `b`, gabarito oficial; anuladas ficam de fora). 2009–2023 vêm da API enem.dev.
- Missão Escola Naval (mesmo componente): banco `questoes/en-<area>.json` (`p:"en"`, `QB_INDICE_EN`), uma imagem por questão em `questoes/en/<ano>/` (texto de apoio compartilhado em imagem à parte, `...-apoio-N.webp`, citado no `c`), gabarito oficial da prova AMARELA (anuladas ficam de fora). Provas de 2017, 2018, 2019, 2021, 2025 e 2026 (o site da Marinha tem verificação anti-robô; os cadernos vieram do espelho público `arquivos.qconcursos.com`, e `assets.marinha.mil.br` precisa do intermediário da GlobalSign). `missoes/en/` tem foto (Marinha, CC BY-SA 2.0), `raiox.json`, `provas.json` e `trilha.json` com 3 guias (`base`, `consolida`, `final`); a trilha aceita qualquer número de guias.
- Concursos militares no banco (v3.41): `efomm`, `cn` (Colégio Naval), `afa`, `epcar`, `eear`, `esa` — arquivos `questoes/<prova>-<area>.json`, índices `questoes/indice-<prova>.json` e `QB_INDICE_<PROVA>` no `index.html`, uma imagem por questão em `questoes/<prova>/<ano>/<dia>-<n>.webp`. Provas e gabaritos oficiais do espelho público `arquivos.qconcursos.com` (versão A / prova Branca / Amarela / código 05 conforme o caderno; anuladas e questões com recorte incompleto ficam de fora). Matéria por blocos oficiais da prova; assunto pelas questões mais parecidas do banco. Ferramentas no scratchpad: `ferr2/recorta2.py`, `ferr2/gab2.py`, `ferr2/monta2.py`.
- Videoaulas da trilha (v3.44): `missoes/<id>/videos.json` (`{nicho, canais, matriz:{matéria:[canal]}, etapas:{idDaLição:[{v,t,c,ch,s,emb?}]}}`) gerado pela curadoria (`videos/curadoria.py` no scratchpad: busca pública do YouTube "assunto + canal", só aceita vídeo do canal recomendado com o assunto no título, 3 min–3 h, confere se pode ser embutido). Matriz: militar (EN) = Universo Narrado, Equaciona, Ferretto, Matemática em Evidência, O Matemático / Boaro, Renato Brito, Chama o Físico / Química do Monstro, Gabriel Cabral, Marcelão / Teacher Murilo, Inglês com Gringos / Noslen, Prof. Leo; vestibular (PISM, ENEM) = Ferretto, Gis com Giz / Física Total, Boaro / Química Simples / Biologia Total, Goulart, Samuel Cunha / Se Liga, Parabólica / Noslen, Zica. Lição sem vídeo → cartão de busca no YouTube; desafio → 1º vídeo de cada lição da unidade. "Assistido" em `trilha.<id>.vis`. Player: `youtube-nocookie.com/embed` (no servidor de testes daqui o YouTube bloqueia a reprodução; no aparelho do aluno toca).
- Trilha ↔ banco (v3.44): a trilha grava cada resposta no banco (`appMissao.registrar` → `qbRegistrar`: caderno de erros, estatísticas) e ordena o treino pelo histórico (`appMissao.historico`): não feitas → erradas → acertadas.
- Auditoria do banco (v3.44, ferramentas `auditoria/audita.py`, `corrige.py`, `indices.py` no scratchpad): `indices.py --gravar` recalcula `indice-*.json` e os `QB_INDICE_*` embutidos a partir dos arquivos. Nível (`d`) só existe no ENEM (TRI) e em "outras"; o filtro de nível some nas outras provas (`QB_COM_NIVEL`).
- Resolução comentada (v3.45): depois de responder, `qbResolucaoHtml(x)` mostra a explicação escrita (`exp`), o vídeo de resolução achado (`rv` = id do YouTube, `rvc` = canal; abre em `qbVideo`) ou, nas demais, um botão de busca no YouTube "prova ano questão N resolução" (`qbBuscaResolucao`). Na trilha, aparece no rodapé do treino (`appMissao.resolucao/verVideo`). Vídeos achados por `videos/resolucoes.py` no scratchpad (busca pública; só aceita título com prova, ano e número da questão e ao menos 2 palavras em comum com o enunciado; descarta PPL/reaplicação). Não copiar resoluções de outros sites (direitos autorais): só link/embed do vídeo ou texto próprio.
- Explicações escritas próprias: EN 2025, 2026 e 2021 (114, conferidas letra a letra com o gabarito). EN 2021 2º dia: o caderno do banco é a prova AZUL (estava com o gabarito da AMARELA — 35 de 37 erradas); corrigido com o gabarito azul e retirada a 13 (anulada na azul). Demais EN, EFOMM, CN (cor = 1ª coluna do gabarito) e AFA/EPCAR/ESA (versão A) conferidos pela capa. Divergência a revisar: EN 2026 questão 2 (a razão menor/maior raiz dá (7 − 3√5)/2; o gabarito oficial é A, a menor raiz). Próximos lotes: resto da EN, PISM Módulo I, ENEM Matemática/Natureza.
- Ao mudar `js/` ou `css/`, suba o `?v=` no `<script>`/`<link>` do `index.html`: o sw.js guarda para sempre os arquivos com versão no endereço.
- Celular e tablet (v3.46): folhas e janelas por cima travam a página de trás com a classe `tr-sem-rolagem` (só no `html`; travar `html` e `body` juntos fazia a página voltar ao topo) — na trilha, `travar()` em `Trilha.js`. Itens dentro de `.tr-folha` não encolhem (`flex-shrink:0`). `html,body{overflow-x:clip}` impede vazamento lateral. `--topbar-h` (altura do cabeçalho do celular, medida no `index.html`) para barras que grudam no topo (leitor de livros). A barra da trilha (`.tr-topo`) é de propósito estática. Raio-x abre na 1ª matéria (`ST.mat=null`); banco especializado mostra 25 assuntos + "ver todos". Testes de tela: `pw/rolagem.js`, `pw/folha2.js`, `pw/missao_rol.js` no scratchpad (iPhone 13, Galaxy S5, iPad).
- Métricas e navegação (v3.47): uma fonte só para o banco — `qbMetricas(prova)` (resolvidas = questões diferentes pela última resposta `r`, pendentes = `e[id].c==0`), usada no banco, no Caderno de Erros e nas Estatísticas (card `#est-banco`; "Tentativas registradas" = `L.q`, conta repetições). Corrigir/refazer não apaga mais `r` (estado `q.refaz`); `qbConsertarRegistro` arruma registros antigos. "Corrigir pendentes agora" → `abrirCadernoErros(prova)`. `go()` lembra a rolagem das listas (`S.rolagem`, `VOLTA_ROLAGEM`); menu trava só o `html` (`menu-aberto`). Trilha: barra fixa `.tr-fixa` (sticky abaixo de `--topbar-h`).
- Simulados (v3.47): `simulados/indice.json` + `simulados/<id>.json`. Além do PISM 1 (questões próprias), provas oficiais geradas do banco por `simul/gera.py` no scratchpad: `enem-2025`, `enem-2024` (1º dia sem redação, 4h30, escolha inglês/espanhol pelo campo `lg`; 2º dia 5h) e `en-<ano>` (dias completos no banco; 1º dia 5h, 2º dia 4h sem redação). Itens com `id` do banco: ao entregar, `APP.registrarVarios` grava no banco (caderno de erros, estatísticas). Resultado com resumo (acertos, ritmo por questão, comparação com a tentativa anterior, matérias mais fracas → treino no banco/caderno) e filtro "só os erros". Regenerar quando entrar prova nova no banco.
- Revisão inteligente (aba 🎯 das missões, v3.47): prioridade = peso do assunto no raio-x × (erros+1)/(feitas+2) × bônus de pendentes; dados de `appMissao.desempenho(prova, filtro)`.
- Semana (v3.47): `aplicarSemana`/`previaAplicacao` são a regra única de incluir × substituir (triagem e "Atualizar minha semana"), com prévia de quantos blocos entram/saem.
- Trilha (v3.47): a folha da etapa mostra o roteiro Assista → Treine → Reforce no banco (`CFG.banco` vem de `m.banco` da missão).
- Tour (`TUT_PASSOS`): passos de telas em `TELAS_FORA`/comunidade desligada somem sozinhos (`tutPassosValidos`); textos sem promessa de IA.
- Aba 💡 Insights das missões: `missoes/<id>/insights.json` (`{titulo, atualizado, itens:[{ic,t,d}], fontes:[[nome,url]]}`), tirado do edital mais recente, das provas e dos preparatórios. Revisar quando sair edital novo (PISM: Resolução 340/2026 com 40 objetivas + 16 discursivas; ENEM: matriz atual até 2027).
- `js/componentes/Biblioteca.js` (aba Biblioteca): e-books em `biblioteca/<matéria>/<arquivo>.pdf`, listados em `biblioteca/indice.json` (`{"livros":[{id,titulo,autor,materia,arquivo,paginas,descricao}]}`); matérias: mat, por, lit, fis, qui, bio, his, geo, fil, soc, ing, esp, red, out. Cada livro tem `sumario` (capítulos com assunto claro e subtópicos, cada um com a página do PDF) e o leitor (pdf.js) abre direto na página.
- Só entram livros de uso livre (domínio público, licença aberta ou reprodução autorizada, citando a fonte). Livros de editora/pirateados (ex.: FME do Z-Library) não vão para o site. Os atuais são o Livro Didático Público da SEED-PR (2006), "permitida a reprodução total ou parcial, desde que citada a fonte".

## Foco e comunidade (v3.42)
- Menu: "Estudar" (Início, Minha semana, Banco de questões, Missões, Pomodoro) na frente; o resto em "Mais ferramentas" (começa recolhido). Barra de baixo: Início, Semana, Questões, Missões, Mais.
- Telas fora do app (v3.43, `TELAS_FORA`): desafios (XP, molduras, títulos), idiomas, estante de anotações, PRO e mentoria; no perfil saem acessórios e privacidade social. O código continua; voltar só se o dono pedir.
- Comunidade desligada: chat, grupos, ranking (`SO_CONVERSA`) e mensagens diretas (`MENSAGENS_LIGADAS=false`) — alunos menores/LGPD. O código continua; religar só com pedido do dono e com moderação/idade mínima.
- Sem IA, o app não promete IA (botão "Montar minha semana", campo de observações escondido). Mensagens de erro sem termos técnicos (Firebase, Colaborador etc.).
- pdf.js só carrega quando alguém envia um PDF (`carregarPdfJs`). Visitante (quando existir) salva no aparelho (`la_visitante`).

## Acesso pago (regra do dono)
- Para usar o site é preciso conta + assinatura de R$ 10,00/mês (`ACESSO_PAGO`, `PRECO_ACESSO` no `index.html`): Pix combinado pelo WhatsApp, pedido em `pedidos/{uid}`, liberação no painel de administração (grava `assinaturas/{uid}.ate`, 31 dias). Sem modo visitante.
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
