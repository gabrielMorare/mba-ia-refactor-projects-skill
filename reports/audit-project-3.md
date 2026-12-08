# Relatório de auditoria — task-manager-api

Este arquivo guarda duas execuções da skill `/refactor-arch` sobre o mesmo código original:

- **Execução 1:** versão 1 da skill, Fases 1 a 3. É a que guiou a refatoração entregue.
- **Execução 2:** versão 2 da skill (depois da iteração pós-execução), só Fases 1 e 2, com
  resposta "n" na pausa. Serve de comparação: nada do projeto foi alterado.

## Execução 1 — versão 1 da skill (Fases 1 a 3)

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

### Correção pós-validação (Fase 3)

O achado **[MEDIUM] Callback hell and missing transaction (orphan rows on delete)** era um
**falso positivo**. A linha de base da Fase 3 mostrou que, na aplicação original,
`DELETE /categories/<id>` já zera o `category_id` das tasks da categoria: o backref
`Category.tasks` (de `models/task.py:21`) faz o SQLAlchemy anular a FK dos filhos ao apagar o pai,
e a cópia do banco não tinha nenhuma task órfã. Nada foi alterado nesse comportamento, e a breaking
change correspondente ("DELETE /categories/<id> passa a zerar o category_id") não muda nada para o
cliente. Total efetivo: 16 achados (CRITICAL: 3 | HIGH: 2 | MEDIUM: 5 | LOW: 6).

## Execução 2 — versão 2 da skill (só Fases 1 e 2)

Rodada em 2026-12-08 sobre o código original (commit `7aa815b`), numa cópia isolada do
repositório, com a versão atual da skill. A resposta à pausa foi "n": nenhum arquivo do projeto foi
alterado, e a refatoração entregue continua a da execução 1.

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1, SQLite)
Files:   15 analyzed | ~1160 lines of code

## Summary
CRITICAL: 3 | HIGH: 2 | MEDIUM: 6 | LOW: 8

## Findings

### [CRITICAL] Sensitive data exposed in responses and logs
File: models/user.py:21
File: routes/user_routes.py:33, 85, 129, 209
File: routes/user_routes.py:83
File: services/notification_service.py:21
Description: User.to_dict() serializa o campo `password` (o hash da senha), e esse dict é devolvido por GET /users/<id>, POST /users, PUT /users/<id> e dentro de `user` no POST /login. Além disso, user_routes.py:83 grava o nome do usuário no stdout e notification_service.py:21 grava o e-mail do destinatário (dado pessoal no log).
Impact: Qualquer pessoa, sem autenticação, obtém o hash de senha de qualquer usuário e pode quebrá-lo offline (o hash é MD5 sem salt, veja o próximo achado). Dado pessoal no log viola a LGPD.
Recommendation: Ter um serializer público de User sem `password` (o to_dict interno fica restrito ao model), usado em todas as respostas; logs só com id, nunca com nome ou e-mail (PT-04).

### [CRITICAL] Weak or reversible password handling
File: models/user.py:27-32
Description: A senha vira hash com hashlib.md5, sem salt e sem fator de custo, e a comparação usa `==` simples. Escalado para CRITICAL porque esse hash é devolvido pela API (achado anterior).
Impact: MD5 sem salt cai em segundos com rainbow tables; um vazamento do banco ou de uma resposta expõe todas as senhas, que os usuários costumam reutilizar.
Recommendation: Usar werkzeug.security.generate_password_hash/check_password_hash (o Werkzeug já vem com o Flask, sem dependência nova). check_password continua aceitando o hash MD5 antigo e regrava o hash no formato novo no primeiro login que der certo. A coluna `password` (String 255) comporta o formato novo, então o esquema não muda (PT-05).

### [CRITICAL] Hardcoded credentials and secrets
File: app.py:13
File: services/notification_service.py:9-10
File: seed.py:19, 26, 33
Description: SECRET_KEY é um literal no código (valor mascarado: `sup***`). Usuário e senha SMTP também estão fixos no código (valores mascarados: `tas***`, `sen***`), e o seed cria três usuários, um deles admin, com senhas literais curtas (valores mascarados).
Impact: Qualquer pessoa com acesso ao repositório consegue forjar a assinatura de sessões/tokens, entrar na conta SMTP e fazer login como admin em qualquer ambiente que rodou o seed. Trocar uma credencial exige alterar o código.
Recommendation: Criar um módulo de configuração que lê SECRET_KEY e as credenciais SMTP de variáveis de ambiente, sem default: se SECRET_KEY faltar, o boot falha com mensagem clara; as credenciais SMTP são exigidas quando o serviço de notificação é instanciado. As senhas do seed vêm de SEED_*_PASSWORD; sem elas, são geradas aleatoriamente e nunca impressas. Criar .env.example com placeholders (PT-02).

### [HIGH] Missing or forgeable authentication on sensitive routes
File: routes/user_routes.py:210
File: routes/task_routes.py:225
File: routes/user_routes.py:134
File: routes/report_routes.py:211
File: routes/user_routes.py:52, 71, 119-122
Description: O login devolve `'fake-jwt-token-' + id`, um token previsível que nenhuma rota confere. Nenhuma rota exige autenticação: os três DELETE (tasks, users, categories) aceitam chamada anônima, e qualquer pessoa pode criar um usuário com role `admin` (POST /users) ou se promover a admin (PUT /users/<id>). Não há nenhum login_required/verificação de token no projeto.
Impact: Um chamador anônimo apaga usuários (e as tasks deles), tasks e categorias, ou escala privilégios para admin. O token pode ser forjado para qualquer id.
Recommendation: Gerar no login um token assinado e com expiração, com itsdangerous e SECRET_KEY (já são dependências do Flask), mantendo a chave `token` como string. Criar um decorator de autenticação (Bearer) e aplicá-lo aos três DELETE. Atribuir uma role diferente de `user` no POST /users, ou mudar `role` no PUT /users/<id>, passa a exigir token de admin. Ver "Breaking changes proposed" (PT-06).

### [HIGH] Business logic and data access inside controllers
File: routes/task_routes.py:11-63, 85-154, 156-223, 240-271, 273-299
File: routes/user_routes.py:10-25, 42-90, 92-132, 153-183
File: routes/report_routes.py:12-101, 103-155
Description: Os handlers consultam o ORM direto, validam as regras (status, prioridade, título, e-mail, role), calculam o atraso, estatísticas e taxas de conclusão e montam o JSON à mão. A regra de "task atrasada" aparece copiada em task_routes.py:30-39, 71-80, 283-287, user_routes.py:171-180 e report_routes.py:33-43, 132-135, embora Task.is_overdue() (models/task.py:50-60) já exista sem uso. summary_report tem ~90 linhas e create_task ~70. O `services/` só tem um serviço de notificação que ninguém usa.
Impact: As regras não podem ser testadas sem HTTP e divergem entre as cópias; qualquer mudança de regra precisa ser feita em seis lugares.
Recommendation: Preservar models/ e os blueprints. Criar controllers/services por recurso (tasks, users, categories, reports) com validação, consultas e regras; o model concentra o cálculo de atraso (is_overdue) e a serialização; as rotas só leem a requisição, chamam o controller e devolvem a resposta (PT-07).

### [MEDIUM] Debug mode enabled
File: app.py:34
Description: app.run(debug=True) está fixo no código, o que ativa o debugger interativo do Werkzeug e o reloader.
Impact: Somado ao bind em 0.0.0.0 (achado LOW), o debugger fica acessível pela rede e permite execução remota de código; stack traces vazam detalhes internos.
Recommendation: Ler debug de FLASK_DEBUG com default desligado; ler a porta de PORT (default 5000) (PT-11).

### [MEDIUM] Missing input validation
File: routes/task_routes.py:96, 99, 113, 167, 169, 182, 261, 264
File: routes/user_routes.py:61, 64, 106, 115, 125
File: routes/report_routes.py:196-202
Description: Os valores do corpo e da query string são usados sem checar o tipo. `priority` é comparado com `<` sem garantir que seja número (vira TypeError com "2" ou null); `len(title)`/`len(password)` e `re.match(email)` quebram com número ou null; `int(priority)`/`int(user_id)` na busca não têm try. Em update_category, `'name' in data` roda sem checar se o corpo existe (corpo `null` gera TypeError). `active` e `color` são gravados sem validação de tipo/formato. O marshmallow está no requirements e não é usado.
Impact: Uma requisição malformada comum devolve 500 (página HTML) em vez de 400, e valores de tipo errado podem chegar ao banco.
Recommendation: Validar tipo e formato na camada de controller, reaproveitando as regras que já existem (1 a 5, 3 a 200 caracteres, mínimo de 4 caracteres, regex de e-mail, cor `#RRGGBB` via is_valid_color), e devolver 400 com `{'error': ...}` (PT-18). Os limites atuais não mudam.

### [MEDIUM] Swallowed or generic error handling
File: routes/task_routes.py:62-63, 137, 151-154, 204, 221-223, 236-238
File: routes/user_routes.py:87-90, 130-132, 149-151
File: routes/report_routes.py:186-188, 207-209, 221-223
File: utils/helpers.py:46, 49, 88
File: services/notification_service.py:23-25
Description: Há `except:` sem tipo e `except Exception` que descartam a causa: get_tasks envolve o handler inteiro e devolve 500 genérico sem log. Não existe @app.errorhandler, então 404/405/500 fora dos handlers saem como HTML do Flask, enquanto as rotas devolvem JSON `{'error': ...}`.
Impact: Falhas reais viram respostas genéricas sem rastro no log, e o cliente recebe dois formatos de erro.
Recommendation: Capturar só as exceções esperadas (ValueError no parse de data, SQLAlchemyError no commit, com rollback e log), e criar handlers centrais de erro que devolvem `{'error': ...}` em JSON e registram a causa no logger (PT-12).

### [MEDIUM] N+1 queries
File: routes/task_routes.py:41-57
File: routes/user_routes.py:14-22
File: routes/report_routes.py:55-56
File: routes/report_routes.py:161-163
Description: GET /tasks roda User.query.get e Category.query.get para cada task; GET /users acessa a relação lazy `u.tasks` por usuário; o relatório resumo roda uma consulta de tasks por usuário; GET /categories roda um COUNT por categoria. O resumo também faz 9 COUNTs separados (report_routes.py:19-28).
Impact: O número de consultas cresce com o volume de dados; as listagens ficam lentas com milhares de registros.
Recommendation: Carregar usuário e categoria com joinedload/selectinload e calcular as contagens com GROUP BY em uma consulta por agregação, mantendo o mesmo JSON de saída (PT-09).

### [MEDIUM] Multi-step writes without a transaction
File: seed.py:11-14, 37, 63, 92
Description: O seed apaga as três tabelas e faz commit (linha 14), depois insere usuários, categorias e tasks em três commits separados.
Impact: Uma falha no meio do seed deixa o banco vazio ou parcialmente povoado. (Nas rotas, delete_user apaga as tasks e o usuário com um commit só, e a relação `backref` sem cascade de Category anula `category_id` das tasks no delete da categoria; não há órfãos a apontar.)
Recommendation: Executar o seed como uma unidade (um commit no final e rollback em caso de erro), com db.session.flush() para obter os ids intermediários. O que o seed apaga e insere continua igual (PT-10).

### [MEDIUM] Misplaced responsibility between modules
File: routes/report_routes.py:157-223
Description: O CRUD de `/categories` (4 rotas) fica dentro do blueprint de relatórios.
Impact: Baixa coesão: ninguém procura as rotas de categoria em report_routes.py, e mudanças em categorias caem no módulo errado.
Recommendation: Mover as rotas de categoria para routes/category_routes.py com um blueprint próprio, sem mudar caminho, método ou resposta (PT-13).

### [LOW] Deprecated APIs
File: routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227
File: routes/user_routes.py:29, 94, 136, 155
File: routes/report_routes.py:105, 192, 213
File: models/category.py:11
File: models/task.py:15, 16, 52
File: models/user.py:14
File: routes/task_routes.py:31, 72, 215, 285
File: routes/user_routes.py:172
File: routes/report_routes.py:35, 42, 45, 71, 133
File: seed.py:66, 67, 69, 70, 74
File: services/notification_service.py:35
File: utils/helpers.py:38
Description: Model.query.get(id) é a API legada de Query do SQLAlchemy 2.x; datetime.utcnow() é obsoleto desde o Python 3.12, inclusive como default/onupdate de coluna.
Impact: DeprecationWarning hoje e quebra na próxima versão maior do SQLAlchemy/Python.
Recommendation: Trocar por db.session.get(Model, id), por datetime.now(timezone.utc) e, nas colunas, por default=lambda: datetime.now(timezone.utc). Os valores continuam gravados sem fuso (naive UTC), para manter o formato de `created_at`/`due_date` nas respostas e as comparações com dados já gravados (PT-17).

### [LOW] Duplicated validation and embedded lists
File: routes/task_routes.py:110, 177
File: models/task.py:39
File: utils/helpers.py:75, 110
File: routes/user_routes.py:71, 120
File: utils/helpers.py:111
File: routes/user_routes.py:61, 106
File: utils/helpers.py:21
File: routes/task_routes.py:96-100, 167-170, 113, 182
File: models/task.py:46
File: utils/helpers.py:64, 84
Description: A lista de status válidos aparece em 5 lugares, a de roles em 3, a regex de e-mail em 3, e os limites de título e de prioridade em 4. As constantes de utils/helpers.py:110-116 existem e nenhum handler as usa.
Impact: Mudar uma regra num lugar e esquecer os outros faz o comportamento divergir entre create e update.
Recommendation: Uma única fonte das constantes e validadores (VALID_STATUSES, VALID_ROLES, limites), importada pelos controllers (PT-14).

### [LOW] Magic numbers
File: routes/report_routes.py:24-28, 45, 129
Description: As prioridades 1 a 5 são mapeadas para critical/high/medium/low/minimal por literais, "alta prioridade" é `priority <= 2` e a janela de atividade recente é `timedelta(days=7)`.
Impact: O significado das regras some no meio do código e cada ajuste exige busca textual.
Recommendation: Constantes nomeadas (mapa de prioridade, HIGH_PRIORITY_MAX, RECENT_ACTIVITY_DAYS) com os mesmos valores (PT-14).

### [LOW] Print or console logging
File: routes/task_routes.py:149, 153, 219, 234
File: routes/user_routes.py:89, 147
File: services/notification_service.py:24
File: utils/helpers.py:39, 41
File: seed.py:93-96
Description: Os logs da aplicação usam print, sem nível nem contexto; user_routes.py:89 e task_routes.py:153 imprimem str(e) do banco.
Impact: Não dá para filtrar por nível nem mandar para um coletor, e mensagens de exceção do banco vão para o stdout sem controle.
Recommendation: Usar o módulo logging (logger por módulo), registrando ids e nunca dados pessoais. O print de resumo do seed (script de linha de comando) pode continuar como saída de CLI (PT-15).

### [LOW] Permissive CORS
File: app.py:15
Description: CORS(app) libera todas as origens, sem configuração.
Impact: Qualquer site pode chamar a API a partir do navegador do usuário, e as origens permitidas não mudam por ambiente.
Recommendation: Ler as origens permitidas de CORS_ORIGINS (PT-19).

### [LOW] Server bound to all interfaces
File: app.py:34
Description: host='0.0.0.0' está fixo no código.
Impact: O processo de desenvolvimento fica exposto a toda a rede (agravado pelo debug ligado).
Recommendation: Ler o host de HOST com default 127.0.0.1 (PT-11).

### [LOW] Unused imports and dead code
File: app.py:7
File: routes/task_routes.py:7
File: routes/user_routes.py:6
File: routes/report_routes.py:7-8
File: utils/helpers.py:3-7
File: models/task.py:3
File: utils/helpers.py:19, 25, 31, 36, 57
File: models/task.py:38, 45
File: models/user.py:34
Description: São imports não usados: os/sys/json (app.py), json/os/sys/time (task_routes), hashlib/json (user_routes), format_date/calculate_percentage/json (report_routes), os/json/sys/math/hashlib (helpers), json (models/task). Também há funções que nada chama: validate_email, sanitize_string, generate_id, log_action, process_task_data, Task.validate_status, Task.validate_priority, User.is_admin, além do NotificationService inteiro. Essas funções duplicam regras vivas e já divergiram delas (process_task_data aceita data DD/MM/YYYY, as rotas não).
Impact: As dependências reais ficam escondidas, e quem lê não sabe qual versão da regra vale.
Recommendation: Remover os imports mortos. Reaproveitar nos controllers os helpers que servem (constantes, is_overdue, is_admin, is_valid_color, calculate_percentage) e remover os que duplicam regra com divergência (process_task_data). NotificationService fica, com as credenciais vindas da configuração (PT-20).

### [LOW] Cryptic names
File: routes/report_routes.py:24-28, 33, 55, 59, 119, 161
File: routes/task_routes.py:16, 268, 283
File: routes/user_routes.py:14, 37, 141, 161
File: models/category.py:14
File: models/task.py:45
File: models/user.py:27, 31
Description: Variáveis de negócio de uma letra ou abreviadas (`t`, `u`, `c`, `d`, `p`, `p1`..`p5`, `pwd`).
Impact: Leitura mais lenta, principalmente nos relatórios, onde `p1`..`p5` escondem o significado das prioridades.
Recommendation: Renomear só as variáveis internas (task, user, category, password, critical_count...). Os nomes dos campos JSON não mudam (PT-16).

## Breaking changes proposed
- O campo `password` (hash) deixa de aparecer nos objetos de usuário devolvidos por GET /users/<id>, POST /users, PUT /users/<id> e em `user` do POST /login. As demais chaves e tipos não mudam.
- POST /login: `token` continua sendo string na mesma chave, mas passa a ser um token assinado e com expiração, e não `fake-jwt-token-<id>`.
- DELETE /tasks/<id>, DELETE /users/<id> e DELETE /categories/<id> passam a exigir `Authorization: Bearer <token>` de um usuário ativo. Sem token ou com token inválido, a resposta é 401 `{'error': ...}`.
- POST /users com `role` diferente de `user`, e PUT /users/<id> com `role`, passam a exigir token de admin: 401 sem token, 403 com token de quem não é admin. O cadastro com role `user` (ou sem role) continua aberto.
- Entrada malformada (tipo errado, corpo ausente/`null`, priority/user_id não numéricos em /tasks/search, `color` fora de `#RRGGBB`, `active` não booleano) passa a devolver 400 `{'error': ...}` em vez de 500 ou de gravar o valor.
- Erros não tratados e 404/405 em rotas inexistentes passam a devolver JSON `{'error': ...}` em vez da página HTML do Flask/debugger.
- Implantação: o debug vem desligado por padrão, o bind padrão passa a ser 127.0.0.1 (HOST para mudar), as origens CORS vêm de CORS_ORIGINS e SECRET_KEY passa a ser obrigatória no boot. Os hashes MD5 existentes continuam válidos no login e são regravados no formato novo (o conteúdo do banco muda; o esquema, não).

================================
Total: 19 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

Resposta do usuário: **n** (Fase 3 não executada; nada foi alterado no projeto).
