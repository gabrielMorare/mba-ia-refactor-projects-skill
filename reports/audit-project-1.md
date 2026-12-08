```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1 (sqlite3)
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 4 | HIGH: 3 | MEDIUM: 5 | LOW: 6

## Findings

### [CRITICAL] SQL injection by string concatenation
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-297
File: app.py:59-78
Description: Toda consulta do models.py monta o SQL concatenando dados do request (nome, descrição,
  e-mail, senha, termo de busca, categoria, status). Em login_usuario (109-111), email e senha
  entram direto no WHERE. Além disso, POST /admin/query (app.py:61-69) executa qualquer SQL
  enviado no corpo da requisição.
Impact: Login sem senha (`' OR '1'='1`), leitura e destruição de qualquer tabela. O /admin/query
  é um console SQL anônimo aberto na rede.
Recommendation: Usar consultas parametrizadas (`?`) em todas as funções do model (PT-01). Proteger
  e restringir o /admin/query (ver Breaking changes).

### [CRITICAL] Sensitive data exposed in responses and logs
File: models.py:83, 99
File: controllers.py:285-289
File: controllers.py:161, 179, 182
Description: GET /usuarios e GET /usuarios/<id> devolvem o campo `senha` de cada usuário.
  GET /health devolve a SECRET_KEY (valor mascarado: `min***`), o caminho do banco, a flag de
  debug e o ambiente. Criação de usuário e login (com sucesso ou não) gravam o e-mail do cliente
  no log via print.
Impact: Qualquer chamada anônima obtém todas as senhas e a chave de assinatura da aplicação, e
  dado pessoal (e-mail) vaza para o log (LGPD).
Recommendation: Serializar usuário sem `senha`, tirar `secret_key` do /health e registrar o
  usuário no log só pelo id, com logger (PT-04).

### [CRITICAL] Weak or reversible password handling
File: models.py:126-129, 109-111
File: database.py:75-82
Description: As senhas são gravadas em texto puro (INSERT em criar_usuario), comparadas em texto
  puro dentro do SQL do login e semeadas em texto puro (valores mascarados: `adm***`, `123***`,
  `sen***`). Passou de HIGH para CRITICAL porque a senha em claro também sai na API (achado acima).
Impact: Um dump do banco ou uma chamada a GET /usuarios entrega todas as senhas na hora.
Recommendation: Gerar hash com werkzeug.security (generate_password_hash/check_password_hash, que
  já vem com o Flask, sem dependência nova), verificar a senha no model e não no SQL, e migrar no
  boot, de forma idempotente, as senhas em claro já gravadas (PT-05).

### [CRITICAL] Hardcoded credentials and secrets
File: app.py:7
File: controllers.py:289
File: database.py:76-78
Description: A SECRET_KEY é um literal no código (valor mascarado: `min***`) e se repete no
  /health. O seed cria a conta admin e dois clientes com senhas fixas versionadas.
Impact: Quem lê o repositório pode forjar sessões e entrar como admin em qualquer banco criado
  pelo seed. A troca dessas credenciais exige mudar o código.
Recommendation: SECRET_KEY lida de variável de ambiente sem default (o boot falha se faltar), num
  módulo de config. Senhas do seed vindas de variável de ambiente; se não houver, usuário semeado
  com senha aleatória não divulgada (PT-02).

### [HIGH] Missing or forgeable authentication on sensitive routes
File: app.py:47-57, 59-78
File: app.py:16
File: controllers.py:167-183
Description: POST /admin/reset-db apaga as 4 tabelas e POST /admin/query executa SQL arbitrário,
  ambas sem autenticação. O DELETE de produtos também é anônimo. O login não emite token, então
  não existe mecanismo de autenticação no projeto (nenhum login_required, Authorization ou bearer).
Impact: Uma requisição anônima zera ou lê o banco inteiro.
Recommendation: Exigir nas rotas /admin/* o header X-Admin-Token, comparado em tempo constante com
  a variável ADMIN_TOKEN (segredo sem default) (PT-06). Autenticar as demais rotas exigiria um
  login com token, ou seja, funcionalidade nova: fica fora desta refatoração e vira recomendação
  de follow-up.

### [HIGH] Business logic and data access inside controllers
File: app.py:47-78
File: controllers.py:264-274
File: controllers.py:208-210, 247-250
File: models.py:137-146, 256-262
Description: O app.py, que deveria só compor a aplicação, contém handlers com SQL direto
  (reset e query). health_check abre cursor e conta tabelas dentro do controller. As notificações
  de pedido (e-mail/SMS/push simulados) estão no controller. Regras de negócio (checagem de
  estoque, cálculo do total do pedido, faixas de desconto do relatório) estão misturadas ao SQL
  no models.py.
Impact: Nenhuma regra pode ser testada sem banco e HTTP, e o app.py e o models.py crescem com
  responsabilidades misturadas.
Recommendation: Estrutura MVC: config, models (só acesso a dados, parametrizado), controllers
  (regras de pedido, desconto e notificação), routes/views (blueprints que fazem parse da entrada
  e devolvem JSON) e app.py só como composição (PT-07, PT-03).

### [HIGH] Mutable global state and shared connection
File: database.py:4-11
File: database.py:14-84
Description: Uma única conexão sqlite3 global (`global db_connection`, check_same_thread=False) é
  compartilhada por todas as requisições e threads, e a primeira chamada a get_db() ainda cria as
  tabelas e roda o seed.
Impact: Requisições concorrentes compartilham a mesma transação: um commit de uma requisição
  confirma escritas pela metade de outra. O estado vaza entre testes e o caminho do banco não é
  configurável.
Recommendation: Conexão por requisição (flask.g + teardown_appcontext). Criação de schema e seed
  numa função de init chamada uma vez no boot. Caminho do banco vindo de config (PT-08).

### [MEDIUM] Callback hell and missing transaction
File: models.py:133-169
File: models.py:65-70
Description: criar_pedido grava o pedido, os itens e a baixa de estoque com um único commit no
  final, sem rollback. Uma exceção no meio deixa escritas pendentes na conexão compartilhada, que
  o próximo commit de outra requisição confirma. A baixa de estoque não confere o saldo de forma
  atômica (verifica antes e subtrai depois). deletar_produto apaga o produto e deixa itens_pedido
  órfãos.
Impact: Pedido sem itens, ou estoque baixado de um pedido que falhou. Estoque negativo sob
  concorrência.
Recommendation: Envolver o pedido numa transação explícita (with conn: / rollback em erro) e
  aplicar a baixa com `UPDATE ... WHERE estoque >= ?` checando o rowcount (PT-10). A regra do
  delete continua a mesma (sem mudar o domínio); só se registra o risco dos órfãos.

### [MEDIUM] N+1 queries
File: models.py:171-201, 203-233
File: models.py:139-141, 154-156
File: models.py:239-254
Description: As listagens de pedidos fazem 1 consulta por pedido (itens) e mais 1 por item (nome
  do produto). criar_pedido lê cada produto duas vezes. O relatório de vendas roda 5 consultas
  separadas sobre a mesma tabela.
Impact: Latência e carga no banco crescem com o número de pedidos e itens.
Recommendation: Carregar itens e nomes com um JOIN único agrupado em memória, reaproveitar o
  produto lido na validação e calcular o relatório com uma consulta agregada (SUM/CASE) (PT-09).

### [MEDIUM] Debug mode on and bind to all interfaces
File: app.py:8, 88
File: controllers.py:288
Description: DEBUG=True e app.run(host="0.0.0.0", debug=True) estão fixos no código, e o /health
  ecoa debug=True e ambiente "producao".
Impact: O debugger do Werkzeug fica exposto na rede (execução remota de código) e o stack trace
  revela detalhes internos.
Recommendation: Debug desligado por padrão e host 127.0.0.1, ambos configuráveis por variável de
  ambiente. O /health passa a refletir a config real (PT-11).

### [MEDIUM] Swallowed or generic error handling
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292
File: app.py:77-78
Description: Os 17 handlers têm `except Exception as e` que devolve 500 com `str(e)`, sem log
  estruturado e sem tratamento central (não existe errorhandler).
Impact: A mensagem interna (SQL, tipos, caminhos) vaza para o cliente, e as falhas reais ficam
  sem causa registrada.
Recommendation: Handler central de erro (app.errorhandler) que registra a exceção no log e
  devolve `{"erro": "Erro interno do servidor"}`, com 500 e a mesma chave (PT-12).

### [MEDIUM] Missing input type validation (fora do catálogo)
File: controllers.py:37-50, 81-90
File: controllers.py:118-121
File: controllers.py:153-158
File: controllers.py:169-170, 239-240
File: controllers.py:195-201
Description: Fora do catálogo; MEDIUM porque toda entrada malformada vira 500 em vez de 400.
  O código não valida tipos: preco/estoque em string quebram a comparação (TypeError → 500),
  preco_min não numérico quebra o float() (→ 500), login e atualização de status sem corpo JSON
  quebram em `.get` de None (→ 500), item de pedido sem produto_id/quantidade dá KeyError (→ 500)
  e o e-mail não tem validação de formato.
Impact: O cliente recebe 500 e mensagem interna por erro dele, e entrada hostil chega ao model
  sem ser filtrada.
Recommendation: Validar tipos e campos no controller e responder 400 com `{"erro": ...}`, no
  mesmo formato das validações que já existem.

### [LOW] Duplicated validation and embedded lists
File: controllers.py:28-50, 72-90
File: controllers.py:52, 242
File: models.py:12-21, 31-40, 304-313
File: models.py:79-86, 95-102
File: models.py:178-199, 211-231
Description: As validações de criar e atualizar produto estão duplicadas e já divergem (atualizar
  não confere o tamanho do nome nem a categoria). As listas de categorias e de status são literais
  dentro das funções. O mapeamento linha → dict de produto, usuário e pedido se repete.
Impact: Uma regra muda num lugar e fica velha no outro.
Recommendation: Constantes de domínio (CATEGORIAS_VALIDAS, STATUS_VALIDOS), um validador único de
  produto e serializadores únicos por entidade (PT-14). Atualizar continua com as regras de hoje,
  porque a divergência é comportamento atual.

### [LOW] Magic numbers
File: models.py:257-262
File: controllers.py:47, 49
Description: Faixas de desconto (10000/5000/1000 com 10%/5%/2%) e limites de tamanho do nome
  (2/200) estão escritos inline.
Impact: O significado da regra se perde, e mudar uma faixa exige caçar o número no código.
Recommendation: Constantes nomeadas no módulo de domínio (PT-14).

### [LOW] Print or console logging
File: app.py:56, 83-86
File: controllers.py:8, 11, 57, 61, 106, 208-210, 219, 248, 250
Description: Todo o log é feito com print, sem nível, sem timestamp e sem contexto. As
  "notificações" de pedido também são prints.
Impact: Não dá para filtrar nem enviar o log a um coletor, e dado sensível escapa ao mascaramento.
Recommendation: Usar o módulo logging com logger por módulo e níveis (PT-15).

### [LOW] Cryptic names
File: controllers.py:14, 56, 64, 98
File: models.py:24, 54, 65, 89, 187-193, 219-225
Description: `id` sobrescreve o builtin em handlers e funções do model. `prod`, `cursor2` e
  `cursor3` não dizem o que guardam.
Impact: Leitura mais difícil e risco de sombrear o builtin.
Recommendation: Renomear só as variáveis internas (produto_id, produto, etc.). Os nomes de rota e
  de campo do JSON continuam os mesmos (PT-16).

### [LOW] Permissive CORS (fora do catálogo)
File: app.py:9
Description: Fora do catálogo; LOW porque a API não usa cookie de sessão. CORS(app) libera
  qualquer origem.
Impact: Qualquer site pode chamar a API a partir do navegador da vítima.
Recommendation: Origens configuráveis por CORS_ORIGINS, com default "*" para não quebrar o
  contrato atual.

### [LOW] Unused imports (fora do catálogo)
File: models.py:2
File: database.py:2
Description: Fora do catálogo; LOW por ser só limpeza. `import sqlite3` em models.py e
  `import os` em database.py não são usados.
Impact: Código morto que confunde a leitura.
Recommendation: Remover na reorganização dos módulos.

Deprecated APIs: busca feita com todos os padrões da tabela do AP-18 (utcnow,
before_first_request, JSONEncoder, query.get, os.popen, distutils...): nenhuma ocorrência.

## Breaking changes proposed
- GET /usuarios e GET /usuarios/<id> deixam de devolver o campo `senha`.
- GET /health deixa de devolver `secret_key`. `debug` e `ambiente` mantêm o tipo e passam a
  refletir a config real.
- POST /admin/reset-db e POST /admin/query passam a exigir o header `X-Admin-Token` igual a
  ADMIN_TOKEN; sem ele, respondem 401 `{"erro": ..., "sucesso": false}`.
- POST /admin/query passa a aceitar só uma instrução SELECT; qualquer outra responde 400.
- Senhas passam a ser gravadas com hash. As senhas em claro existentes são migradas no boot, e o
  login continua funcionando com a mesma senha.
- Usuários do seed deixam de ter as senhas fixas antigas: a senha vem de SEED_USER_PASSWORD ou,
  se ela não estiver definida, é aleatória e não divulgada.
- Entrada malformada (tipos errados, corpo JSON ausente, item de pedido incompleto, preco_min
  não numérico) passa de 500 para 400 `{"erro": ...}`.
- Respostas 500 mantêm a chave `erro`, mas com mensagem genérica em vez de `str(e)`.
- Boot: debug desligado e host 127.0.0.1 por padrão (configuráveis por variável de ambiente), e
  SECRET_KEY e ADMIN_TOKEN obrigatórios no ambiente.

================================
Total: 18 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

Resposta do usuário: **y** (Fase 3 autorizada, com as breaking changes acima confirmadas).
