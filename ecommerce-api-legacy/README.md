# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
cp .env.example .env   # preencha PAYMENT_GATEWAY_KEY e ADMIN_TOKEN
node --env-file=.env src/server.js
```

`npm start` também funciona se as variáveis já estiverem no ambiente. Sem `PAYMENT_GATEWAY_KEY` ou
`ADMIN_TOKEN`, o boot falha com uma mensagem dizendo qual variável falta.

A aplicação sobe em `http://127.0.0.1:3000` (configurável por `HOST` e `PORT`). O banco SQLite é
em memória e carrega os seeds automaticamente no boot.

As rotas `GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem o header
`X-Admin-Token` com o valor de `ADMIN_TOKEN`.

Exemplos de requisições estão em `api.http`.

## Estrutura

```
src/
  server.js      ponto de entrada: config, banco, schema/seed e listen
  app.js         composição: services, controllers, rotas e middleware de erro
  config/        variáveis de ambiente, conexão SQLite (Promise + transação) e schema/seed
  models/        acesso a dados por tabela (SQL parametrizado)
  services/      regras de checkout, relatório financeiro, usuários e gateway de pagamento
  controllers/   validação da entrada e montagem da resposta
  routes/        mapeamento método + caminho → controller
  middlewares/   autenticação admin, wrapper async e tratamento central de erro
  utils/         logger, hash de senha, erros de domínio e cache limitado
```
