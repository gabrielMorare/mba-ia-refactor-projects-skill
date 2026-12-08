```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1, SQLite)
Files:   15 analyzed | ~1160 lines of code

## Summary
CRITICAL: 3 | HIGH: 2 | MEDIUM: 6 | LOW: 6

## Findings

### [CRITICAL] Sensitive data exposed in responses and logs
File: models/user.py:21
File: routes/user_routes.py:33, 85, 129, 209
Description: User.to_dict() serializa o campo `password` (hash da senha), e esse dict é devolvido por GET /users/<id>, POST /users, PUT /users/<id> e no objeto `user` de POST /login.
Impact: Qualquer chamador obtém o hash de senha de qualquer usuário. Como o hash é MD5 sem salt (achado seguinte), a senha original sai em segundos.
Recommendation: Tirar `password` do to_dict() do model. O resto do JSON do usuário fica igual.

### [CRITICAL] Hardcoded credentials and secrets
File: app.py:13
File: services/notification_service.py:9-10
File: seed.py:19, 26, 33
Description: SECRET_KEY é um literal no código (valor mascarado: `sup***`). Usuário e senha do SMTP também são literais (`tas***`, `sen***`). O seed grava senhas fixas e curtas nos três usuários (valores mascarados).
Impact: Quem lê o repositório consegue forjar sessões e tokens assinados e usar a conta de e-mail. Os usuários do seed têm senhas conhecidas por qualquer um.
Recommendation: Criar um módulo de configuração que lê do ambiente (com python-dotenv, já declarado). SECRET_KEY obrigatória, sem default: se faltar, o boot falha com mensagem clara. SMTP_USER e SMTP_PASSWORD são lidas pelo NotificationService e falham com mensagem clara só quando ele for instanciado (hoje nada o instancia). O seed usa SEED_USER_PASSWORD ou, se ela não estiver definida, uma senha aleatória não divulgada. Tudo documentado em `.env.example` com placeholders.

### [CRITICAL] Weak or reversible password handling
File: models/user.py:3, 29, 32
Description: A senha é gravada e conferida com hashlib.md5, sem salt. Severidade elevada a CRITICAL porque esse hash é devolvido pela API (achado 1).
Impact: Um dump do banco, ou uma simples resposta da API, entrega as senhas por rainbow table. Como as pessoas reutilizam senhas, o dano vai além deste sistema.
Recommendation: Usar werkzeug.security.generate_password_hash e check_password_hash (o Werkzeug já vem com o Flask, então não há dependência nova). Para não quebrar o login, check_password continua aceitando um hash MD5 legado e regrava a senha no formato novo no primeiro login bem-sucedido.

### [HIGH] Missing or forgeable authentication on sensitive routes
File: routes/user_routes.py:210
File: routes/user_routes.py:52, 71-72, 119-122, 134-151
Description: O login devolve o token previsível `fake-jwt-token-<id>`, e nenhuma rota exige autenticação. Qualquer chamador anônimo apaga usuários em cascata com as tasks deles (DELETE /users/<id>) e cria ou promove usuários a `admin`/`manager` pelo campo `role` de POST /users e PUT /users/<id>.
Impact: Escalada de privilégio e destruição de dados sem credencial nenhuma; qualquer um forja o token de qualquer usuário.
Recommendation: Gerar no POST /login um token assinado com SECRET_KEY (itsdangerous, que já vem com o Flask) e com expiração configurável. Exigir `Authorization: Bearer <token>` de um usuário admin em DELETE /users/<id> e para atribuir role `admin` ou `manager` em POST /users e PUT /users/<id>. Sem token, ou com token inválido, a resposta é 401; com usuário que não é admin, 403. Ambas com corpo `{"error": ...}`. As demais rotas continuam públicas, como hoje: exigir auth em tudo mudaria o contrato inteiro.

### [HIGH] Business logic and data access inside controllers
File: routes/task_routes.py:11-63, 65-83, 85-154, 156-223, 240-271, 273-299
File: routes/user_routes.py:10-25, 42-90, 92-132, 134-151, 153-183, 185-211
File: routes/report_routes.py:12-101, 103-155, 157-165
Description: Os handlers consultam o ORM direto, validam a entrada, calculam estatísticas e montam os DTOs à mão: task_routes.py:17-28 e user_routes.py:162-169 repetem Task.to_dict, e summary_report tem 90 linhas. A regra de "task atrasada" está copiada em task_routes.py:30-39, 71-80, 283-287, user_routes.py:171-180 e report_routes.py:34-36, 132-135, embora models/task.py:50-60 já tenha is_overdue(). O completion_rate está repetido em task_routes.py:296 e report_routes.py:67, 151, embora utils/helpers.py:14-17 tenha calculate_percentage. A pasta services/ não guarda nenhuma regra de negócio.
Impact: As regras só podem ser testadas via HTTP, as cópias já divergem e task_routes.py, com 299 linhas, concentra tudo.
Recommendation: Preservar models/ e routes/ (blueprints). Criar em services/ os serviços de task, user, category e report, que concentram consulta, validação e cálculo. As rotas passam a só ler a entrada, chamar o serviço e serializar a resposta. A regra de atraso fica em Task.is_overdue() e os DTOs saem dos to_dict do model, com as mesmas chaves de hoje.

### [MEDIUM] Debug mode on and bind to all interfaces
File: app.py:34
Description: app.run(debug=True, host='0.0.0.0') é um literal, e a URI do banco também (app.py:11).
Impact: O debugger interativo do Werkzeug, exposto em todas as interfaces, permite execução remota de código.
Recommendation: Ler DEBUG (padrão desligado), HOST (padrão 127.0.0.1), PORT (padrão 5000) e DATABASE_URL (padrão sqlite:///tasks.db, o mesmo arquivo de hoje) do módulo de configuração.

### [MEDIUM] Swallowed or generic error handling
File: routes/task_routes.py:62, 137, 151-153, 204, 221, 236
File: routes/user_routes.py:87-89, 130, 149
File: routes/report_routes.py:186, 207, 221
File: utils/helpers.py:46, 49, 88
Description: Há `except:` sem tipo e `except Exception` que descartam a causa. task_routes.py:62 engole qualquer erro da listagem. A causa só aparece via print(str(e)), e não existe handler central (nenhum errorhandler no projeto).
Impact: Falhas reais viram 500 genéricos sem registro útil, e exceções não tratadas devolvem a página HTML do debugger em vez de JSON.
Recommendation: Capturar só exceções específicas (SQLAlchemyError, ValueError), registrar a causa com logging e criar um handler central de 500 que responde `{"error": "Erro interno"}`. As respostas 404/405 padrão do Flask não mudam.

### [MEDIUM] Unvalidated input types cause 500 errors
File: routes/task_routes.py:96-100, 113, 167-170, 182, 261, 264
File: routes/user_routes.py:61, 64, 106, 115
File: routes/report_routes.py:196-197
Description: Achado fora do catálogo; MEDIUM porque gera falha visível ao cliente a partir de uma entrada comum. O código compara ou mede valores sem checar o tipo: priority string contra int, len() de title não string, re.match/len de email e password não string, int() direto no query string de /tasks/search. PUT /categories/<id> sem corpo JSON faz `'name' in None`.
Impact: Uma entrada malformada derruba o handler com TypeError ou ValueError e devolve 500 (HTML com debug) em vez de 400.
Recommendation: Validar os tipos no serviço e responder 400 `{"error": ...}`. As regras e mensagens existentes não mudam, e nenhuma regra nova é adicionada.

### [MEDIUM] Callback hell and missing transaction (orphan rows on delete)
File: routes/report_routes.py:211-223
File: models/task.py:14
Description: DELETE /categories/<id> apaga a categoria sem tocar nas tasks que apontam para ela. No SQLite a FK não é validada, então category_id fica apontando para um id que não existe.
Impact: Fica referência órfã no banco, e as tasks mostram um category_id inexistente ao lado de category_name null.
Recommendation: Na mesma transação do delete, zerar category_id (null) das tasks daquela categoria.

### [MEDIUM] N+1 queries
File: routes/task_routes.py:41-57
File: routes/user_routes.py:22
File: routes/report_routes.py:53-56, 159-163
File: routes/report_routes.py:15-28
File: routes/task_routes.py:275-279
Description: GET /tasks roda User.query.get e Category.query.get para cada task, GET /users carrega u.tasks (lazy) por usuário e os relatórios consultam por usuário e por categoria dentro do loop. Além disso, o summary roda 12 counts separados e o stats roda 5.
Impact: O número de consultas cresce com o volume de dados, e as listagens ficam lentas com milhares de registros.
Recommendation: Usar joinedload/selectinload nas relações e agregações com GROUP BY (func.count) para os contadores. O JSON não muda.

### [MEDIUM] Misplaced responsibility between modules
File: routes/report_routes.py:157-223
Description: O CRUD de /categories está no blueprint de relatórios.
Impact: Baixa coesão: quem procura as rotas de categoria não as encontra pelo nome do módulo.
Recommendation: Mover essas rotas para routes/category_routes.py, num blueprint próprio, com os mesmos caminhos e métodos.

### [LOW] Duplicated validation and embedded lists
File: routes/task_routes.py:110, 177
File: routes/user_routes.py:61, 71, 106, 120
File: models/task.py:39
File: utils/helpers.py:21, 75, 110-116
Description: A lista de status aparece 4 vezes, a de roles 2 vezes e a regex de e-mail 3 vezes. As constantes VALID_STATUSES, VALID_ROLES etc. existem em utils/helpers.py:110-116, mas nenhum módulo as usa.
Impact: Mudar uma regra exige achar todas as cópias, e as cópias divergem.
Recommendation: Uma única fonte de constantes e validadores, usada pelos serviços e pelos models.

### [LOW] Magic numbers
File: routes/task_routes.py:96, 99, 104, 113, 167, 169, 182
File: routes/user_routes.py:64, 115
File: routes/report_routes.py:24-28, 45, 129, 180
Description: Limites de título (3/200), faixa de prioridade (1-5), prioridade padrão (3), tamanho mínimo de senha (4), janela de 7 dias, "alta prioridade" <= 2 e cor padrão estão como literais.
Impact: O significado se perde e a mesma regra é editada em vários pontos.
Recommendation: Constantes nomeadas no módulo de constantes.

### [LOW] Print or console logging
File: routes/task_routes.py:149, 153, 219, 234
File: routes/user_routes.py:83, 89, 147
File: services/notification_service.py:21, 24
File: utils/helpers.py:39, 41
Description: print é usado como log; user_routes.py:83 imprime o nome do usuário e notification_service.py:21 o e-mail do destinatário.
Impact: Não há nível nem filtro, e dado pessoal vai parar no console.
Recommendation: Usar o módulo logging, registrando só ids (sem nome nem e-mail). Os prints do seed.py ficam, porque são a saída de um script de linha de comando.

### [LOW] Deprecated APIs
File: routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227
File: routes/user_routes.py:29, 94, 136, 155
File: routes/report_routes.py:105, 192, 213
File: models/task.py:15-16, 52
File: models/user.py:14
File: models/category.py:11
File: routes/task_routes.py:31, 72, 215, 285
File: routes/user_routes.py:172
File: routes/report_routes.py:35, 42, 45, 71, 133
File: services/notification_service.py:35
File: utils/helpers.py:38
File: seed.py:66, 67, 69, 70, 74
Description: Model.query.get(id) é a Query API legada do SQLAlchemy 2.x. datetime.utcnow() está obsoleto desde o Python 3.12 e também é usado como default de coluna.
Impact: Gera warnings hoje e vai quebrar na próxima versão major.
Recommendation: Trocar por db.session.get(Model, id) e por datetime.now(timezone.utc), via um helper que devolve UTC naive. As colunas DateTime são naive e o formato de str() precisa continuar igual.

### [LOW] Unused imports and dead code
File: app.py:7
File: routes/task_routes.py:7
File: routes/user_routes.py:6
File: routes/report_routes.py:7-8
File: utils/helpers.py:3-7
File: models/task.py:3, 38-48
Description: Achado fora do catálogo; LOW porque afeta só a legibilidade. Há imports que nada usa (os, sys, json, time, hashlib, math, format_date, calculate_percentage). Task.validate_status e validate_priority nunca são chamados.
Impact: Ruído para quem lê, além de dar a falsa impressão de que essas regras são aplicadas.
Recommendation: Remover os imports sem uso. Os helpers e métodos de validação passam a ser usados pelos serviços ou são removidos se continuarem sem uso.

### [LOW] Cryptic names
File: routes/task_routes.py:16, 51
File: routes/user_routes.py:14
File: routes/report_routes.py:24-28, 55, 160
File: seed.py:16, 39, 78
Description: São usados nomes como t, u, c, cat, p1..p5, u1, c1 e td.
Impact: O leitor tem que deduzir o significado de cada variável.
Recommendation: Renomear só as variáveis internas. As chaves do JSON não mudam.

## Breaking changes proposed
- GET /users/<id>, POST /users, PUT /users/<id> e o objeto `user` de POST /login deixam de
  devolver o campo `password`.
- POST /login: a chave `token` continua string, mas passa a ser um token assinado com expiração
  (TOKEN_MAX_AGE_SECONDS, padrão 3600) em vez de `fake-jwt-token-<id>`.
- DELETE /users/<id> passa a exigir `Authorization: Bearer <token>` de um usuário admin. Sem
  token ou com token inválido responde 401 `{"error": ...}`; com usuário não admin, 403.
- POST /users com `role` admin/manager e PUT /users/<id> que atribua `role` admin/manager
  passam a exigir o mesmo token de admin (401/403 como acima). Role `user` continua livre.
- Senhas passam a ser gravadas com hash com salt (Werkzeug). Hashes MD5 já gravados continuam
  funcionando no login e são convertidos no primeiro login bem-sucedido.
- Usuários do seed deixam de ter as senhas fixas: a senha vem de SEED_USER_PASSWORD ou, se ela
  não estiver definida, é aleatória e não divulgada.
- Entrada malformada (priority/title/email/password com tipo errado, priority/user_id não
  numérico em /tasks/search, PUT /categories/<id> sem corpo JSON) passa de 500 para 400
  `{"error": ...}`.
- Exceções não tratadas passam a responder 500 JSON `{"error": "Erro interno"}` em vez da página
  HTML do debugger.
- DELETE /categories/<id> passa a zerar (null) o category_id das tasks daquela categoria.
- Boot: debug desligado e host 127.0.0.1 por padrão (DEBUG, HOST, PORT configuráveis), e
  SECRET_KEY obrigatória no ambiente.

================================
Total: 17 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

Resposta do usuário: **y** (Fase 3 autorizada, com as breaking changes acima confirmadas).

## Correção pós-validação (Fase 3)

O achado **[MEDIUM] Callback hell and missing transaction (orphan rows on delete)** era um
**falso positivo**. A linha de base da Fase 3 mostrou que, na aplicação original,
`DELETE /categories/<id>` já zera o `category_id` das tasks da categoria: o backref
`Category.tasks` (de `models/task.py:21`) faz o SQLAlchemy anular a FK dos filhos ao apagar o pai,
e a cópia do banco não tinha nenhuma task órfã. Nada foi alterado nesse comportamento, e a breaking
change correspondente ("DELETE /categories/<id> passa a zerar o category_id") não muda nada para o
cliente. Total efetivo: 16 achados (CRITICAL: 3 | HIGH: 2 | MEDIUM: 5 | LOW: 6).
