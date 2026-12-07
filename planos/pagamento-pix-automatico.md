# Etapa 5 — Pix automático com liberação imediata (proposta, NÃO implementada)

## O que já existe (achado na leitura)
- `functions/index.js` já tem a integração com o **Mercado Pago**:
  - `criarPagamento` (chamada pelo app, com login): cria o checkout do plano `mensal` (R$ 10,00, 31 dias). **O preço fica só no servidor.**
  - `mpWebhook` (chamado pelo Mercado Pago): **busca o pagamento de novo na API** (não confia no corpo do aviso), confere valor/moeda/referência e, numa transação, soma 31 dias em `assinaturas/{uid}.ate`. Também desconta em caso de estorno, e grava `pagamentos/{id}` para não liberar duas vezes.
- `.github/workflows/firebase.yml` já publica as funções **se** existir o segredo `MERCADOPAGO_ACCESS_TOKEN` no GitHub e o projeto estiver no plano **Blaze**.
- O app já tem `pagarPro(plano)` chamando `criarPagamento`.
- **Falta:** ligar isso na tela de assinatura (hoje ela só oferece o Pix pelo WhatsApp) e fazer a configuração na sua conta.

## Fluxo proposto
1. O aluno entra → a tela de assinatura mostra **"Pagar com Pix agora (liberação na hora)"** e, embaixo, "Prefiro combinar pelo WhatsApp" (o fluxo atual continua como reserva).
2. O app chama `criarPagamento` → a função cria o pagamento e devolve o pagamento Pix.
   - **Opção A (já pronta):** devolve o link do Checkout Pro, e o aluno paga no site do Mercado Pago.
   - **Opção B (recomendada para celular):** criar o pagamento direto em `/v1/payments` com `payment_method_id: "pix"` e devolver o **QR Code e o "copia e cola"**, mostrados dentro do app com um botão "Copiar". Exige trocar ~20 linhas em `criarPagamento`.
3. O aluno paga no app do banco → o Mercado Pago chama `mpWebhook` → a assinatura é liberada em segundos.
4. O app escuta `assinaturas/{uid}` (já lê esse documento para checar acesso) e, quando `ate` muda, entra sozinho, com o aviso "Pagamento confirmado".
5. Renovação: no vencimento, a mesma tela aparece de novo. Não há cobrança recorrente automática, que é o que a tela promete hoje ("sem renovação automática").

## Coleções e campos
- **Não muda o formato de nada existente.** `assinaturas/{uid}` continua com `ate`, `plano`, `status`, `ultimoPagamento`, `atualizado`. São os mesmos campos que as regras já aceitam, e a liberação manual pelo painel continua funcionando.
- **Nova coleção só do servidor:** `pagamentos/{idDoMercadoPago}` = `{uid, plano, valor, metodo, status, em, estornadoEm?}`. Ela já é gravada pela função.
- Opcional: `pedidos/{uid}` ganha `status:"pago"` quando o webhook confirma, para o painel de administração mostrar o pedido como resolvido.

## Regras de segurança (firestore.rules)
- `pagamentos/{id}`: `allow read: if ehAdmin(); allow write: if false;`. Só a função grava, e o Admin SDK passa por cima das regras.
- `assinaturas/{uid}`: **sem mudança**. O aluno só lê o próprio documento e só o administrador escreve pelo app, enquanto a função grava pelo servidor.
- Endurecimento do webhook (recomendado): conferir o cabeçalho `x-signature` com a **chave secreta do webhook** (segredo `MP_WEBHOOK_SECRET` no Secret Manager). Assim um aviso falso nem chega a consultar a API.

## O que você precisa criar (sem me mandar nenhuma chave)
1. **Firebase:** passar o projeto `mapa-de-estudos-d6eca` para o plano **Blaze** (paga por uso; nesse volume o custo fica perto de zero) e definir um alerta de orçamento.
2. **Mercado Pago (conta vendedor):**
   - Painel do desenvolvedor → **Criar aplicação** ("Pagamentos online", Checkout Pro ou API de pagamentos).
   - Copiar o **Access Token de produção**. Para testar antes, usar o de teste.
   - Em **Webhooks**, cadastrar a URL `https://southamerica-east1-mapa-de-estudos-d6eca.cloudfunctions.net/mpWebhook` com o evento **Pagamentos**, e copiar a **chave secreta** do webhook.
   - Conferir se a conta tem a **chave Pix cadastrada** (sem ela o Pix não aparece).
3. **GitHub → Settings → Secrets → Actions:**
   - `MERCADOPAGO_ACCESS_TOKEN`: o token, colado por você.
   - `MERCADOPAGO_WEBHOOK_SECRET`: a chave do webhook, se aprovar o endurecimento.
4. **Google Cloud → IAM:** a conta de serviço do deploy precisa dos papéis *Cloud Functions Admin*, *Secret Manager Admin* e *Service Account User*. O workflow já avisa se faltar algum.

## O que eu faria depois da sua aprovação
1. Botão "Pagar com Pix agora" na tela de assinatura, usando `pagarPro`; o WhatsApp continua como reserva.
2. Opção B (QR Code e copia e cola dentro do app) e a escuta de `assinaturas/{uid}` para liberar na hora.
3. Validação do `x-signature` e regra de `pagamentos`.
4. Teste completo com o **token de teste** do Mercado Pago, no site de testes, antes do oficial.
