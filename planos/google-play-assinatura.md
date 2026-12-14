# Assinatura pelo Google Play — o que falta fazer no Console (passo a passo)

O código já está pronto (app da Play, site e funções do servidor). Falta só a parte que depende da sua conta Google. **Nunca envie chaves ou senhas por conversa**: arquivos de chave vão só nos segredos do GitHub.

## 1. Conta de desenvolvedor (quem tem 18 anos ou mais)
1. Entre em https://play.google.com/console e crie a conta de desenvolvedor **pessoal** (taxa única; confira o valor atual).
2. O **titular** precisa ser maior de idade (um responsável). Convide a pessoa que vai operar o app em **Usuários e permissões**.
3. Preencha o **perfil de pagamentos** (é nele que o dinheiro cai).
4. Contas pessoais novas precisam de **teste fechado com 12 testadores por 14 dias** antes de publicar em produção (confirme no Console).

## 2. Criar o app
1. **Criar app** → nome Papiro, idioma português (Brasil), tipo **App**, gratuito.
2. Nome do pacote (definitivo, não muda depois): `app.logicacademy.estudos`.
3. Em **Configurar o app**: política de privacidade `https://logicacademy.web.app/privacidade.html`, público-alvo **13 anos ou mais**, classificação de conteúdo, segurança dos dados (e-mail, nome, estudo; exclusão de conta em `https://logicacademy.web.app/excluir-conta.html`).

## 3. Chave de envio e pacote
1. Gere uma chave de envio (arquivo `.jks`) **no seu computador**: `keytool -genkeypair -v -keystore envio.jks -alias papiro -keyalg RSA -keysize 2048 -validity 10000`.
2. No GitHub (repositório → Settings → Secrets → Actions) crie: `PLAY_KEYSTORE_B64` (o `.jks` em base64: `base64 -w0 envio.jks`), `PLAY_KEYSTORE_PASSWORD`, `PLAY_KEY_ALIAS` (papiro) e `PLAY_KEY_PASSWORD`.
3. Rode o fluxo **Android para a Play Store (AAB)** (aba Actions). Baixe o arquivo `Papiro-play.aab` em Artifacts e envie em **Teste fechado**. Aceite o **Play App Signing**.

## 4. Criar a assinatura
1. **Monetizar → Produtos → Assinaturas → Criar assinatura**.
2. ID do produto: **`papiro_mensal`** (tem que ser exatamente esse).
3. Plano básico: renovação **mensal**, preço **R$ 10,00**, renovação automática, **cancelamento a qualquer momento**. Ative-o.
4. (Opcional) crie uma oferta de teste grátis para novos assinantes.

## 5. Liberar o servidor para conferir as compras
1. Console → **Configurações → Acesso à API** (ou Usuários e permissões → Convidar) e convide a conta de serviço do projeto: `mapa-de-estudos-d6eca@appspot.gserviceaccount.com` (se não existir, use a conta de serviço padrão do Cloud Functions mostrada no Google Cloud → IAM).
2. Permissão: **Ver dados financeiros, pedidos e respostas de pesquisas de cancelamento** e **Gerenciar pedidos e assinaturas**.
3. No Google Cloud, ative a **Google Play Android Developer API** do projeto.
4. O projeto Firebase precisa estar no plano **Blaze** (o plano gratuito não publica funções; a última publicação mostrou "Permissions denied enabling cloudfunctions.googleapis.com"). Depois de mudar o plano, ative no Google Cloud → APIs: Cloud Functions, Cloud Build, Artifact Registry, Cloud Run, Eventarc e Pub/Sub, e dê à conta de serviço do GitHub os papéis "Administrador do Cloud Functions", "Usuário da conta de serviço" e "Administrador do Pub/Sub". Depois rode de novo o fluxo "Publicar no Firebase" (aba Actions).
Depois da publicação do site, as funções `validarCompraPlay`, `atualizarAssinaturaPlay` e `playNotificacoes` sobem sozinhas.

## 6. Avisos em tempo real (renovação, cancelamento, reembolso) — recomendado
1. Console → **Monetizar → Configuração de monetização → Notificações do desenvolvedor em tempo real**.
2. Tópico: `projects/mapa-de-estudos-d6eca/topics/play-rtdn`.
3. No Google Cloud → Pub/Sub → tópico `play-rtdn` → Permissões: adicione `google-play-developer-notifications@system.gserviceaccount.com` como **Publicador do Pub/Sub**.
4. Use "Enviar notificação de teste". Sem isso o acesso ainda se atualiza quando a pessoa abre o app, só que mais devagar.

## 7. Testar antes de abrir ao público
1. Console → **Configurações → Teste de licença**: adicione os e-mails dos testadores. Compras deles não cobram.
2. Instale o app pelo link do **teste fechado**, crie uma conta, toque em **Assinar com o Google Play** e confira se a tela de acesso abre sozinha.
3. Cancele em Play Store → Assinaturas e veja o acesso continuar até o fim do período.

## Dinheiro e impostos
O Google repassa a receita (já descontada a taxa) para a conta bancária do titular do perfil de pagamentos. Converse com um contador sobre imposto de renda do titular antes de começar.
