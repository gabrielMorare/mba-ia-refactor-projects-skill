# Relatório de auditoria — code-smells-project

Este arquivo guarda duas execuções da skill `/refactor-arch` sobre o mesmo código original:

- **Execução 1:** versão 1 da skill, Fases 1 a 3. É a que guiou a refatoração entregue.
- **Execução 2:** versão 2 da skill (depois da iteração pós-execução), só Fases 1 e 2, com
  resposta "n" na pausa. Serve de comparação: nada do projeto foi alterado.

## Execução 1 — versão 1 da skill (Fases 1 a 3)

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

## Execução 2 — versão 2 da skill (só Fases 1 e 2)

Rodada em 2026-12-08 sobre o código original (commit `7aa815b`), numa cópia isolada do
repositório, com a versão atual da skill. A resposta à pausa foi "n": nenhum arquivo do projeto foi
alterado, e a refatoração entregue continua a da execução 1.

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1 (sqlite3 cru)
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 4 | HIGH: 3 | MEDIUM: 6 | LOW: 6

## Findings

### [CRITICAL] SQL injection by string concatenation
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-299
File: app.py:59-78
Description: Todas as consultas com parâmetro montam o SQL concatenando dados da requisição (nome, descricao, categoria, email, senha, termo de busca, status). O login (models.py:109-111) concatena email e senha. Além disso, POST /admin/query (app.py:59-78) executa o SQL enviado pelo cliente e faz commit.
Impact: Login sem senha (`' OR '1'='1`), leitura de toda a base (inclusive senhas) e destruição ou alteração de qualquer tabela por qualquer pessoa.
Recommendation: Usar consultas parametrizadas (`?`) em toda a camada de model (PT-01). Em /admin/query: exigir credencial de admin e aceitar só um único SELECT, somente leitura (ver Breaking changes).

### [CRITICAL] Sensitive data exposed in responses and logs
File: models.py:83, 99
File: controllers.py:284-289, 161, 179, 182
Description: GET /usuarios e GET /usuarios/<id> devolvem o campo `senha` de cada usuário. GET /health devolve a SECRET_KEY (valor mascarado: `min***`), o caminho do banco e o flag de debug. Criação de usuário e login (sucesso e falha) escrevem o e-mail do cliente no log via print.
Impact: Qualquer chamada anônima obtém as senhas de todos os usuários e a chave de assinatura da aplicação. Os logs passam a guardar dado pessoal (LGPD).
Recommendation: Serializador de usuário sem o campo `senha`. Health sem `secret_key`, `db_path` e `debug`. Logs sem e-mail, só com o id (PT-04).

### [CRITICAL] Weak or reversible password handling
File: models.py:126-129, 109-111
Description: As senhas são gravadas em texto puro e comparadas dentro do SQL (`WHERE ... AND senha = '...'`). As senhas do seed, também em texto puro, estão no achado "Hardcoded credentials and secrets". Classificado como CRITICAL (não HIGH) porque o valor em claro também é devolvido pela API (achado anterior).
Impact: Um dump do banco, ou uma única chamada a GET /usuarios, entrega todas as senhas em claro, que costumam ser reutilizadas em outros sistemas.
Recommendation: Gravar com `werkzeug.security.generate_password_hash` e validar com `check_password_hash` no model. Werkzeug já vem com o Flask, então não há dependência nova (PT-05).

### [CRITICAL] Hardcoded credentials and secrets
File: app.py:7
File: database.py:76-78
Description: SECRET_KEY é um literal no código (valor mascarado). O seed cria três usuários, um deles admin, com senhas literais no código (valores mascarados: `adm***`, `123***`, `sen***`).
Impact: Quem lê o repositório consegue forjar sessões assinadas e entrar como admin. Rotacionar exige mudar o código e fazer deploy.
Recommendation: SECRET_KEY vem de variável de ambiente, sem default, e o boot falha com mensagem clara se ela faltar. Senhas do seed vêm de variável de ambiente; sem ela, são geradas aleatoriamente e nunca impressas. Documentar tudo em `.env.example` com placeholders (PT-02).

### [HIGH] Missing or forgeable authentication on sensitive routes
File: app.py:47-57, 59-60
File: controllers.py:167-186
Description: POST /admin/reset-db apaga todas as tabelas e POST /admin/query executa SQL, os dois sem nenhuma autenticação. Não existe nenhum mecanismo de autenticação no projeto: o login só devolve os dados do usuário, sem token ou sessão. Por isso DELETE /produtos/<id> (app.py:16), GET /usuarios (app.py:18) e GET /relatorios/vendas (app.py:28) também estão abertos.
Impact: Uma requisição anônima zera a base ou lê qualquer dado.
Recommendation: Proteger /admin/* com o header `X-Admin-Token`, comparado em tempo constante com a variável de ambiente ADMIN_TOKEN, que não tem default (PT-06). Proteger as demais rotas exige emitir token no login, o que é funcionalidade nova. Fica registrado como risco residual para decisão de produto e não será feito na Fase 3.

### [HIGH] Mutable global state and shared connection
File: database.py:4-5, 8-11
Description: Uma única conexão sqlite global, criada de forma preguiçosa com `global db_connection` e `check_same_thread=False`, é compartilhada por todas as requisições e threads. O caminho do banco é fixo.
Impact: Requisições concorrentes dividem cursor e transação: escrita pendente de uma requisição é confirmada pelo commit de outra. Testes não conseguem isolar o banco.
Recommendation: Conexão por requisição em `flask.g`, fechada no `teardown_appcontext`, com o caminho do banco vindo da configuração (PT-08).

### [HIGH] Business logic and data access inside controllers
File: app.py:49-55, 66-76
File: controllers.py:266-274
Description: Os handlers de /admin ficam no ponto de entrada e abrem cursor e executam SQL ali mesmo. O health_check do controller executa SQL direto, sem passar pelo model.
Impact: O acesso a dados fica espalhado por três camadas. Não dá para testar ou trocar a persistência sem HTTP.
Recommendation: Mover o SQL para models (admin e contagens do health). Controllers só orquestram e o app.py só compõe as peças (PT-07).

### [MEDIUM] Debug mode enabled
File: app.py:8, 88
Description: `DEBUG = True` na config e `app.run(debug=True)` fixos no código.
Impact: O debugger interativo do Werkzeug permite execução remota de código e expõe stack traces.
Recommendation: Debug controlado por variável de ambiente, desligado por padrão (PT-11).

### [MEDIUM] Missing input validation
File: controllers.py:26, 66, 148, 169-171, 190, 239-240, 43-50, 87-90, 118-121, 195-201
File: models.py:144
Description: O corpo é lido sem checar se é JSON ou objeto. Com corpo ausente, `dados.get` em None estoura (169-171, 239-240). `preco`/`estoque` são comparados e `nome` é medido com `len` sem checagem de tipo (43-50, 87-90). `float()` em preco_min/preco_max não tem try (118-121). O conteúdo de `itens` não é validado: falta de `produto_id` vira KeyError, e quantidade negativa passa pela checagem de estoque (models.py:144) e aumenta o estoque, gerando total negativo.
Impact: Requisição malformada comum vira 500 em vez de 400. Pedido com quantidade negativa corrompe estoque e faturamento.
Recommendation: Validar tipo e forma no controller (dict, números, string, itens com produto_id e quantidade inteiros positivos) e responder 400 com a chave `erro` (PT-18).

### [MEDIUM] Multi-step writes without a transaction
File: models.py:148-151, 157-161, 163-166, 168
File: app.py:51-55
File: models.py:68
Description: criar_pedido grava o pedido, os itens e baixa o estoque com um único commit no fim e sem rollback. Se der exceção no meio, as escritas ficam pendentes na conexão global e são confirmadas pelo próximo commit de outra requisição. A checagem de estoque (models.py:144) e a baixa (163-166) não são atômicas. O reset apaga 4 tabelas sem rollback. Risco registrado, sem mudança de regra: apagar um produto (models.py:68) deixa órfãos em itens_pedido, porque não há FK nem cascata.
Impact: Pedido sem itens ou estoque baixado sem pedido. Venda acima do estoque sob concorrência.
Recommendation: Envolver as escritas de criar_pedido e do reset numa transação com commit/rollback (PT-10). O comportamento do delete de produto (órfãos) não muda, porque é regra de negócio.

### [MEDIUM] N+1 queries
File: models.py:187-193, 219-225, 139-141, 154-156
Description: As listagens de pedidos fazem 1 query de itens por pedido e mais 1 query de produto por item. criar_pedido busca cada produto em loop e depois busca o preço de novo em outro loop.
Impact: Latência e carga no banco crescem com o número de pedidos e itens.
Recommendation: Carregar os itens com JOIN em produtos numa única consulta (filtrada por IN nos pedidos) e reaproveitar os produtos já lidos em criar_pedido (PT-09).

### [MEDIUM] Swallowed or generic error handling
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292
File: app.py:77-78
Description: Cada handler tem `except Exception` que devolve `str(e)` ao cliente com 500, quase sempre sem log. O health usa outro formato (`status`/`detalhes`). Não existe `errorhandler` central.
Impact: Detalhes internos (SQL, nomes de tabela) vazam para o cliente e a causa não fica registrada no log.
Recommendation: Handler central de erro que registra a exceção no log e devolve `{"erro": "Erro interno do servidor"}` com 500, mantendo a chave `erro`. No health, mantém `status`/`detalhes` com mensagem genérica (PT-12).

### [MEDIUM] Misplaced responsibility between modules
File: database.py:7-86
Description: get_db() acumula abertura de conexão, criação do esquema (DDL) e seed de dados, executados na primeira chamada de qualquer requisição.
Impact: Não dá para abrir uma conexão sem disparar DDL e seed, e o seed fica acoplado ao acesso a dados.
Recommendation: Separar conexão, criação de esquema e seed em funções próprias, chamadas na inicialização da app (PT-13).

### [LOW] Duplicated validation and embedded lists
File: controllers.py:28-46, 72-90, 52, 242
Description: As validações de criar_produto e atualizar_produto estão duplicadas. A lista de categorias é recriada dentro da função e a lista de status está inline no teste.
Impact: Uma regra muda num handler e não no outro.
Recommendation: Constantes de módulo para categorias e status, e uma função comum para os campos obrigatórios e os limites compartilhados, mantendo exatamente as checagens que cada handler faz hoje (PT-14).

### [LOW] Magic numbers
File: models.py:257-262
File: controllers.py:47-50
Description: As faixas de desconto (10000/5000/1000 com 10%/5%/2%) e os limites de tamanho do nome (2 e 200) estão escritos inline.
Impact: O significado se perde e mudar a regra exige procurar no código.
Recommendation: Constantes nomeadas com os mesmos valores (PT-14).

### [LOW] Print or console logging
File: app.py:56, 83-86
File: controllers.py:8, 11, 57, 61, 106, 208-210, 219, 248, 250
Description: print usado como log e para "notificações" simuladas (e-mail, SMS, push).
Impact: Não há nível, timestamp nem como filtrar ou enviar a um coletor de logs.
Recommendation: Módulo `logging` com logger por módulo, mantendo as mensagens sem dado pessoal (PT-15).

### [LOW] Permissive CORS
File: app.py:9
Description: `CORS(app)` libera todas as origens, fixo no código.
Impact: As origens permitidas não mudam por ambiente.
Recommendation: Origens lidas de CORS_ORIGINS, com default `*` para manter o comportamento atual em desenvolvimento (PT-19).

### [LOW] Server bound to all interfaces
File: app.py:88
Description: `host="0.0.0.0"` e porta 5000 fixos no código.
Impact: O processo de desenvolvimento fica exposto à rede e o endereço não muda por ambiente.
Recommendation: HOST e PORT por variável de ambiente, com defaults 127.0.0.1 e 5000 (PT-11).

### [LOW] Unused imports and dead code
File: models.py:2
File: database.py:2
Description: `import sqlite3` em models.py e `import os` em database.py não são usados.
Impact: Dão uma ideia errada das dependências de cada módulo.
Recommendation: Remover (PT-20).

## Breaking changes proposed
- GET /usuarios e GET /usuarios/<id> deixam de devolver o campo `senha`.
- GET /health deixa de devolver `secret_key`, `db_path` e `debug`. As demais chaves continuam iguais.
- POST /admin/reset-db e POST /admin/query passam a exigir o header `X-Admin-Token`, igual à variável ADMIN_TOKEN. Sem ele, ou com valor errado, a resposta é 401 `{"erro": ...}`.
- POST /admin/query passa a aceitar só um único SELECT, executado em modo somente leitura. Qualquer outra instrução recebe 400.
- Senhas passam a ser gravadas com hash. As senhas literais do seed deixam de valer: vêm de SEED_ADMIN_PASSWORD / SEED_USER_PASSWORD ou são aleatórias. Um `loja.db` antigo, com senhas em texto puro, precisa ser recriado (o repositório não versiona nenhum).
- Respostas 500 passam a trazer mensagem genérica em `erro` em vez do texto da exceção. A chave e o tipo não mudam.
- Entrada malformada passa a receber 400 em vez de 500: corpo não JSON, tipos errados, preco_min/preco_max não numéricos, item sem produto_id ou com quantidade não inteira ou ≤ 0.
- Debug desligado e bind em 127.0.0.1 por padrão (configuráveis por FLASK_DEBUG / HOST).
- Risco residual, sem mudança: as demais rotas de escrita e leitura de usuários continuam sem autenticação, porque o login não emite token.

================================
Total: 19 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

Resposta do usuário: **n** (Fase 3 não executada; nada foi alterado no projeto).
