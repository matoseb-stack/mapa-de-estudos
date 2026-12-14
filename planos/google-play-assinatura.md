# Assinatura pelo Google Play — o que falta fazer no Console (passo a passo)

**Decisão atual:** Android = assinatura pelo Google Play (conferida no app, sem servidor). PC (Windows) = Pix combinado pelo WhatsApp, como hoje.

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

## 5. Não precisa de servidor (nem do plano Blaze)
O app pergunta ao Google Play, no próprio aparelho, se a conta Google tem a assinatura `papiro_mensal` ativa. A assinatura vale em qualquer aparelho da mesma conta Google (use "Já assinei: restaurar acesso" depois de reinstalar). A cada abertura o app confirma de novo; sem internet vale até 3 dias depois da última confirmação. Nada disso passa por servidor seu.
(Se um dia quiser conferir as compras num servidor, o código pronto está em `functions/play.js`; ele exige o plano Blaze e é ligado criando a variável `FUNCOES=1` no GitHub. Não é necessário agora.)

## 6. Testar antes de abrir ao público
1. Console → **Configurações → Teste de licença**: adicione os e-mails dos testadores. Compras deles não cobram.
2. Instale o app pelo link do **teste fechado**, crie uma conta, toque em **Assinar com o Google Play** e confira se a tela de acesso abre sozinha.
3. Cancele em Play Store → Assinaturas e veja o acesso continuar até o fim do período.

## Dinheiro e impostos
O Google repassa a receita (já descontada a taxa) para a conta bancária do titular do perfil de pagamentos. Converse com um contador sobre imposto de renda do titular antes de começar.
