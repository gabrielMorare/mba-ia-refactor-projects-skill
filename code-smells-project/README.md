# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`, já refatorada para MVC.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # troque os placeholders; SECRET_KEY e ADMIN_TOKEN são obrigatórios
export $(grep -v '^#' .env | xargs)   # ou defina as variáveis de outro jeito no seu shell
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (configurável por `HOST` e `PORT`). O banco SQLite (`loja.db`, ou o caminho de `DATABASE_PATH`) é criado no primeiro boot com produtos e usuários de exemplo. A senha dos usuários do seed vem de `SEED_USER_PASSWORD`; sem ela, é aleatória. As rotas `/admin/*` exigem o header `X-Admin-Token` com o valor de `ADMIN_TOKEN`.

## Estrutura

```
app.py            ponto de entrada: create_app() compõe config, banco, erros e rotas
config.py         configuração lida do ambiente (único módulo que lê variáveis)
constants.py      constantes de domínio (categorias, status, faixas de desconto)
database.py       conexão por requisição, schema, seed e migração de senhas legadas
models/           acesso a dados com consultas parametrizadas
services/         regras de negócio (pedido, relatório, usuário, notificações)
controllers/      leitura da entrada e montagem da resposta HTTP
routes/           um blueprint por recurso
middlewares/      autenticação admin e tratamento central de erros
utils/            validadores, hash de senha e erros de domínio
```
