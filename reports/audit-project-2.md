# Relatório de auditoria — ecommerce-api-legacy

Este arquivo guarda duas execuções da skill `/refactor-arch` sobre o mesmo código original:

- **Execução 1:** versão 1 da skill, Fases 1 a 3. É a que guiou a refatoração entregue.
- **Execução 2:** versão 2 da skill (depois da iteração pós-execução), só Fases 1 e 2, com
  resposta "n" na pausa. Serve de comparação: nada do projeto foi alterado.

## Execução 1 — versão 1 da skill (Fases 1 a 3)

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express ^4.18.2 (sqlite3 ^5.1.6)
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 3 | HIGH: 5 | MEDIUM: 5 | LOW: 4

## Findings

### [CRITICAL] Sensitive data exposed in responses and logs
File: src/AppManager.js:45
Description: O checkout grava no console o número completo do cartão recebido no corpo da
  requisição e a chave do gateway de pagamento (valor mascarado: `pk_***`), a cada compra.
Impact: PAN em log viola o PCI-DSS e é incidente de LGPD. Com a chave live do gateway, qualquer
  pessoa com acesso aos logs ou ao coletor faz cobranças em nome da empresa.
Recommendation: Remover cartão e chave do log. Registrar só o id do curso e do usuário, com o
  cartão mascarado (últimos 4 dígitos) se for preciso rastrear (PT-04).

### [CRITICAL] Hardcoded credentials and secrets
File: src/utils.js:2-5
File: src/AppManager.js:18
Description: O objeto `config` guarda literais de usuário e senha do banco (valores mascarados:
  `adm***`, `sen***`), a chave live do gateway de pagamento (`pk_***`) e o usuário SMTP
  (`no-***`). O seed cria um usuário com senha fixa em texto puro (`1***`).
Impact: Quem lê o repositório tem as credenciais de produção e a chave de cobrança. Trocar
  essas credenciais exige mudar o código e fazer deploy.
Recommendation: Criar o módulo `config` lendo variáveis de ambiente. Segredos (chave do gateway,
  credenciais de banco/SMTP) não têm default, e a ausência da chave do gateway faz o boot falhar
  com mensagem clara. As credenciais de banco e SMTP, que o código não usa, deixam de existir no
  fonte e ficam só no `.env.example` como placeholders. O seed passa a gravar senha aleatória com
  hash, nunca divulgada (PT-02).

### [CRITICAL] God class or God module
File: src/AppManager.js:4-139
Description: Uma única classe abre a conexão (7), cria as 5 tabelas e insere o seed (10-23),
  registra as 3 rotas e, dentro delas, executa o SQL e aplica as regras: busca do curso,
  find-or-create do usuário, aprovação do pagamento, matrícula, pagamento, auditoria, cálculo de
  receita e exclusão (25-138).
Impact: Nenhuma parte pode ser testada sem banco e HTTP reais, e toda mudança mexe no mesmo
  arquivo. É o oposto da separação de camadas do MVC.
Recommendation: Separar em config, database (conexão, schema e seed), models (acesso a dados por
  tabela), controllers (regras de checkout, relatório e usuários), routes (mapeamento HTTP →
  controller), middleware de erro e um `app.js` que só compõe as peças (PT-03).

### [HIGH] Missing or forgeable authentication on sensitive routes
File: src/AppManager.js:80-129
File: src/AppManager.js:131-137
Description: GET /api/admin/financial-report devolve a receita por curso e o nome de cada aluno
  com o valor pago, e DELETE /api/users/:id apaga qualquer usuário. As duas são anônimas, e não
  há nenhum mecanismo de autenticação no projeto (nenhum authorization, bearer ou middleware).
Impact: Qualquer requisição anônima lê dados financeiros e pessoais ou apaga contas.
Recommendation: Exigir nas duas rotas o header `X-Admin-Token`, comparado em tempo constante com
  a variável `ADMIN_TOKEN` (segredo sem default) (PT-06). Autenticar o cliente do checkout
  exigiria login com token, que é funcionalidade nova: fica fora desta refatoração e vira
  recomendação de follow-up.

### [HIGH] Missing input type validation crashes the process (fora do catálogo)
File: src/AppManager.js:35, 46, 68
File: src/utils.js:20
File: src/AppManager.js:92-93
Description: O checkout só verifica se os campos existem (35). Um `card` que não é string, por
  exemplo o número 4111, faz `cc.startsWith` (46) lançar TypeError. Um `pwd` que não é string,
  por exemplo um número, faz `Buffer.from(pwd)` (utils.js:20) lançar TypeError. As duas exceções
  saem dentro de callbacks do sqlite3, fora de qualquer try. No relatório, um erro na consulta de
  matrículas deixa `enrollments` indefinido e `enrollments.length` (93) lança TypeError. Fica
  HIGH, e não MEDIUM, porque uma única requisição anônima derruba a API.
Impact: A exceção não capturada encerra o processo Node. Como o banco é em memória, cair também
  apaga todos os dados gravados desde o boot.
Recommendation: Validar o tipo de `card` (string) e de `pwd` (string, quando enviado) e devolver
  o mesmo 400 "Bad Request" já usado para campo ausente. Tratar o erro do banco antes de usar o
  resultado (PT-12, PT-07).

### [HIGH] Weak or reversible password handling
File: src/utils.js:17-23
File: src/AppManager.js:68
File: src/AppManager.js:18
Description: `badCrypto` repete os 2 primeiros caracteres do base64 da senha e corta em 10, sem
  salt. O "hash" depende só do início da senha, então senhas que começam igual colidem e o valor
  é trivialmente invertível. Sem `pwd`, o checkout cria a conta com uma senha padrão fixa
  (`123***`). O seed grava a senha em texto puro.
Impact: Um dump do banco entrega as senhas (ou um prefixo que basta para adivinhá-las), e toda
  conta criada sem senha tem a mesma senha conhecida.
Recommendation: Hash com `crypto.scrypt` e salt aleatório por usuário (módulo nativo do Node, sem
  dependência nova). Sem `pwd`, gravar hash de uma senha aleatória não divulgada em vez do
  default fixo. O seed também passa a gravar hash. Nenhuma rota devolve ou compara a senha,
  então o contrato HTTP não muda (PT-05).

### [HIGH] Business logic and data access inside controllers
File: src/AppManager.js:28-78
File: src/AppManager.js:80-129
File: src/AppManager.js:131-137
Description: O handler do checkout valida a entrada, consulta curso e usuário, cria o usuário,
  decide a aprovação do pagamento pelo prefixo do cartão e grava matrícula, pagamento e
  auditoria. O handler do relatório calcula a receita (só pagamentos PAID) e monta o DTO. O
  handler do DELETE executa o SQL direto.
Impact: As regras de pagamento e de receita não podem ser testadas nem reaproveitadas sem HTTP e
  banco reais.
Recommendation: Models com o SQL parametrizado por tabela, controllers com as regras de checkout,
  relatório e exclusão, e rotas que só leem a requisição, chamam o controller e respondem (PT-07).

### [HIGH] Mutable global state and shared connection
File: src/utils.js:9-15, 25
File: src/AppManager.js:2, 59
Description: `globalCache` e `totalRevenue` são variáveis de módulo mutáveis e exportadas.
  `logAndCache` grava no cache a cada checkout (AppManager.js:59), mas nada lê esse cache, que
  cresce sem limite. `totalRevenue` é exportado por valor e nunca atualizado (importado sem uso
  em AppManager.js:2).
Impact: Vazamento de memória proporcional ao número de usuários, estado oculto compartilhado
  entre requisições e testes, e código morto que engana o leitor.
Recommendation: Encapsular o cache numa instância com dono (o controller de checkout) em vez de
  variável de módulo, e remover o `totalRevenue` morto e os imports sem uso. A conexão única em
  memória é necessária (cada conexão `:memory:` é um banco separado) e fica no módulo database,
  injetada nos models (PT-08).

### [MEDIUM] Callback hell and missing transaction
File: src/AppManager.js:37-77
File: src/AppManager.js:83-127
File: src/AppManager.js:131-137
Description: O checkout aninha 6 níveis de callback e grava usuário (69), matrícula (50),
  pagamento (54) e auditoria (57) sem transação. O erro da auditoria é ignorado (57). O relatório
  controla o fim com contadores manuais (86, 93, 97, 117-121) e ignora `err` em 92, 104 e 106.
  O DELETE ignora o erro (133) e deixa matrículas e pagamentos órfãos, como a própria mensagem
  de resposta admite.
Impact: Uma falha no meio do checkout deixa matrícula sem pagamento ou usuário sem matrícula, e
  os erros desaparecem em silêncio.
Recommendation: Wrapper em Promise sobre o sqlite3 com async/await, e escritas do checkout dentro
  de BEGIN/COMMIT/ROLLBACK, serializadas sobre a conexão única. No DELETE, a regra fica a mesma
  (sem cascata, para não mudar o domínio): só o erro passa a ser tratado (PT-10).

### [MEDIUM] Swallowed or generic error handling
File: src/AppManager.js:38, 57, 92, 104, 106, 133
File: src/app.js:1-14
Description: Em 38, um erro do banco vira 404 "Curso não encontrado". Em 57, 92, 104, 106 e 133
  o `err` é ignorado. Nada registra a causa, e não há middleware central de erro
  (`app.use((err, req, res, next) => ...)`).
Impact: Falha de infraestrutura aparece como "curso não existe" ou como sucesso, sem log para
  investigar.
Recommendation: Propagar os erros para um middleware central que registra a exceção e responde
  500 em texto puro. As mensagens e status dos caminhos de erro existentes ficam iguais, exceto
  os listados em Breaking changes (PT-12).

### [MEDIUM] N+1 queries
File: src/AppManager.js:83-127
Description: O relatório faz 1 consulta de cursos, mais 1 de matrículas por curso (92), mais 2
  por matrícula: usuário (104) e pagamento (106).
Impact: Com C cursos e M matrículas são 1 + C + 2M consultas, e a latência cresce linearmente
  com as vendas.
Recommendation: Uma única consulta com LEFT JOIN courses → enrollments → users → payments,
  ordenada por curso e matrícula, agregada em memória no mesmo formato de saída (PT-09).

### [MEDIUM] Misplaced responsibility between modules
File: src/utils.js:1-25
Description: Um módulo "utils" guarda a configuração com segredos, o cache de negócio e o hash
  de senha, três responsabilidades sem relação entre si.
Impact: Baixa coesão: não dá para prever onde fica a config ou a regra de senha, e qualquer
  import de utils traz os segredos junto.
Recommendation: Separar em `config` (ambiente), `utils/password` (hash) e cache encapsulado no
  controller de checkout (PT-13).

### [MEDIUM] Debug mode on and bind to all interfaces
File: src/app.js:12
File: src/utils.js:6
Description: `app.listen(config.port)` sem host faz o servidor escutar em todas as interfaces, e a
  porta é fixa no código. Não há flag de debug, então só a parte de bind se aplica.
Impact: As rotas administrativas anônimas ficam acessíveis a qualquer máquina da rede.
Recommendation: HOST com default 127.0.0.1 e PORT com default 3000, ambos lidos de variável de
  ambiente (PT-11).

### [LOW] Print or console logging
File: src/app.js:13
File: src/AppManager.js:45
File: src/utils.js:13
Description: `console.log` é o único log: sem nível, sem timestamp e sem contexto.
Impact: Não dá para filtrar por nível nem mascarar os dados de forma centralizada.
Recommendation: Logger mínimo próprio com nível e timestamp (sem dependência nova), usado no boot,
  no checkout e no middleware de erro (PT-15).

### [LOW] Cryptic names
File: src/AppManager.js:26, 29-33, 52
Description: Variáveis internas `u`, `e`, `p`, `cid`, `cc`, `enrId` e o alias `self`. Os campos
  do JSON (`usr`, `eml`, `pwd`, `c_id`, `card`) fazem parte do contrato.
Impact: Quem lê o código precisa decifrar o significado de cada variável.
Recommendation: Renomear só as variáveis internas (`name`, `email`, `password`, `courseId`,
  `cardNumber`), mantendo os nomes dos campos do JSON (PT-16).

### [LOW] Magic numbers
File: src/AppManager.js:46, 68
File: src/utils.js:6, 19, 22
Description: A regra de aprovação "cartão começa com 4" fica inline, assim como a senha padrão,
  a porta 3000 e os números 10000 e 10 do `badCrypto`.
Impact: As regras de negócio não têm nome, e mudar uma delas exige procurar no código.
Recommendation: Constante nomeada para o prefixo de aprovação do cartão. Porta na config. O
  `badCrypto` e a senha padrão saem com a correção de senha (PT-14).

### [LOW] Deprecated APIs
File: src/AppManager.js:37, 40, 50, 54, 57, 69, 83, 92, 104, 106, 133
Description: Toda a persistência usa o estilo de callback do sqlite3 (`db.get/run/all(sql,
  params, (err, ...) => ...)`).
Impact: Fonte do callback hell e dos erros ignorados. Não compõe com async/await nem com
  middleware de erro.
Recommendation: Wrapper em Promise (`run`/`get`/`all` com async/await) sobre o próprio sqlite3,
  sem trocar de driver nem instalar dependência (PT-17).

## Breaking changes proposed
- GET /api/admin/financial-report e DELETE /api/users/:id passam a exigir o header
  `X-Admin-Token` igual à variável `ADMIN_TOKEN`. Sem o header, ou com valor inválido, respondem
  401 com texto "Não autorizado".
- POST /api/checkout com `card` que não é string, ou com `pwd` enviado e que não é string, passa
  a responder 400 "Bad Request". Hoje o processo cai e não há resposta.
- POST /api/checkout: um erro do banco na busca do curso passa a responder 500 "Erro DB". Hoje
  responde 404 "Curso não encontrado".
- DELETE /api/users/:id: um erro do banco passa a responder 500 "Erro DB". Hoje responde 200 com a
  mensagem de sucesso mesmo quando falha.
- Por padrão o servidor escuta só em 127.0.0.1 (configurável por `HOST`). Hoje escuta em todas as
  interfaces.

================================
Total: 17 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

## Execução 2 — versão 2 da skill (só Fases 1 e 2)

Rodada em 2026-12-08 sobre o código original (commit `7aa815b`), numa cópia isolada do
repositório, com a versão atual da skill. A resposta à pausa foi "n": nenhum arquivo do projeto foi
alterado, e a refatoração entregue continua a da execução 1.

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 3 | HIGH: 5 | MEDIUM: 3 | LOW: 6

## Findings

### [CRITICAL] Hardcoded credentials and secrets
File: src/utils.js:2-5
Description: O objeto `config` traz no código-fonte o usuário e a senha do banco (`sen***`), uma chave live do gateway de pagamento (`pk_live_***`) e o usuário SMTP. Nada disso vem do ambiente. dbUser, dbPass e smtpUser nem são usados pelo código.
Impact: Quem lê o repositório tem a chave de produção do gateway e a senha do banco. Trocar essas credenciais exige mudar o código e fazer deploy.
Recommendation: Criar o módulo `src/config/` lendo de variáveis de ambiente. O segredo usado (chave do gateway) fica sem default e o boot falha se faltar. Os literais mortos são removidos. A porta passa a vir de `PORT`, com default 3000. Tudo fica documentado em `.env.example` com placeholders.

### [CRITICAL] Sensitive data exposed in responses and logs
File: src/AppManager.js:45
Description: O checkout escreve no console o número completo do cartão (`cc`) e a chave do gateway em texto claro.
Impact: Violação de PCI-DSS e incidente de LGPD: o PAN e a chave live vão para qualquer coletor de log.
Recommendation: Remover o log do PAN e da chave. Se for preciso registrar algo, registrar só o cartão mascarado (últimos 4 dígitos) por meio de um logger central.

### [CRITICAL] God class or God module
File: src/AppManager.js:4-139
Description: A classe `AppManager` abre a conexão (:7), cria as tabelas e insere o seed (:10-23) e registra as três rotas com SQL e regras dentro delas (:25, 28, 80, 131). O `src/utils.js` mistura configuração, cache global e criptografia.
Impact: Nenhuma camada pode ser testada ou trocada isoladamente, e toda mudança mexe no mesmo arquivo.
Recommendation: Separar em config, database (conexão, schema, seed), models (acesso a dados por tabela), controllers (regras), routes (mapeamento HTTP), middlewares (erro e autenticação) e um `app.js` que só compõe as peças.

### [HIGH] Missing or forgeable authentication on sensitive routes
File: src/AppManager.js:80, 131
Description: `GET /api/admin/financial-report` expõe a receita e os nomes dos alunos, e `DELETE /api/users/:id` apaga usuários. Nenhuma das duas exige autenticação, e não há nenhum mecanismo de auth no projeto.
Impact: Qualquer requisição anônima lê dados financeiros ou apaga contas.
Recommendation: Criar um middleware de autorização administrativa que exige `Authorization: Bearer <token>`, com o token lido da variável `ADMIN_TOKEN` (sem default), e aplicá-lo às duas rotas. Isso muda o contrato (veja Breaking changes).

### [HIGH] Missing input validation
File: src/AppManager.js:29-35, 46; src/utils.js:20
Description: O checkout verifica só a presença dos campos (:35), sem checar tipos. `cc.startsWith` (:46) e `Buffer.from(pwd)` (utils.js:20) quebram com TypeError quando `card` ou `pwd` chegam como número, e `c_id` não é validado como inteiro. Severidade elevada para HIGH porque a exceção é lançada dentro de um callback do sqlite3, sem nenhum handler.
Impact: Uma única requisição malformada, por exemplo `"card": 4111...` como número, derruba o processo inteiro (DoS para todos os clientes).
Recommendation: Validar no controller os tipos de `usr`, `eml`, `pwd` (opcional) e `card` (strings não vazias) e de `c_id` (inteiro positivo), respondendo 400 "Bad Request", a mesma resposta que o código já dá hoje.

### [HIGH] Weak or reversible password handling
File: src/utils.js:17-23; src/AppManager.js:18, 68
Description: `badCrypto` gera o "hash" repetindo os 2 primeiros caracteres do base64 da senha e truncando em 10. É determinístico, sem sal e trivialmente reversível por força bruta. O seed grava a senha em texto claro (:18, valor mascarado), e o checkout usa a senha padrão literal `123***` quando `pwd` falta (:68).
Impact: Um dump do banco revela as senhas na hora, e todo usuário criado sem `pwd` compartilha a mesma senha conhecida.
Recommendation: Usar `crypto.scrypt` com sal aleatório (módulo nativo, sem dependência nova). Sem `pwd`, gerar uma senha aleatória que nunca é impressa. A senha do usuário do seed vem de `SEED_USER_PASSWORD` (ou é aleatória) e também é gravada com hash.

### [HIGH] Business logic and data access inside controllers
File: src/AppManager.js:37-75, 83-128
Description: Os handlers de rota fazem SQL direto e aplicam as regras de negócio: busca do curso ativo, criação do usuário, decisão de aprovação do pagamento, matrícula, pagamento e auditoria no checkout; soma de receita e montagem da lista de alunos no relatório.
Impact: As regras não podem ser testadas nem reutilizadas sem HTTP e banco.
Recommendation: Mover o SQL para models (`UserModel`, `CourseModel`, `EnrollmentModel`, `PaymentModel`, `AuditLogModel`) e as regras para controllers (`CheckoutController`, `ReportController`, `UserController`). As rotas só traduzem a requisição para a resposta.

### [HIGH] Mutable global state and shared connection
File: src/utils.js:9-10, 14, 25; src/AppManager.js:59
Description: `globalCache` e `totalRevenue` são `let` de módulo. O checkout grava no cache global (:59) e o cache nunca é lido. `totalRevenue` é exportado por valor (utils.js:25), então quem importa nunca vê atualizações, e ele nunca é atualizado.
Impact: Acoplamento oculto e estado que vaza entre requisições e testes, e o cache cresce sem limite.
Recommendation: Remover o cache global e o contador mortos. O estado vive no banco, e a conexão é criada no módulo de database e injetada nos models.

### [MEDIUM] Multi-step writes without a transaction
File: src/AppManager.js:50, 54, 57, 69; src/AppManager.js:133
Description: O checkout grava usuário (:69), matrícula (:50), pagamento (:54) e auditoria (:57) em passos separados, sem BEGIN/COMMIT. O DELETE de usuário (:133) deixa matrículas e pagamentos órfãos: não há FK nem cascata, e a própria mensagem de resposta admite isso.
Impact: Uma falha no meio deixa matrícula sem pagamento ou usuário sem matrícula, e o delete deixa linhas que apontam para usuários inexistentes.
Recommendation: Envolver as escritas do checkout numa transação (BEGIN/COMMIT/ROLLBACK). O comportamento do delete em relação aos filhos é regra de negócio e NÃO será alterado: o risco de órfãos fica registrado.

### [MEDIUM] Swallowed or generic error handling
File: src/AppManager.js:38, 57, 92, 104, 106, 133
Description: O erro de banco vira 404 "Curso não encontrado" (:38). Os erros são ignorados nos callbacks de auditoria (:57), relatório (:92, :104, :106) e delete (:133, que responde sucesso mesmo com falha). Em :92, um erro deixa `enrollments` undefined e `enrollments.length` derruba o processo. Não há handler central de erro.
Impact: Falhas reais viram respostas de sucesso ou derrubam o servidor, e os logs não registram a causa.
Recommendation: Propagar os erros via async/await para um middleware central `(err, req, res, next)` que registra a causa e responde 500 com o mesmo corpo texto já usado ("Erro DB"). Os casos de 404 e 400 continuam como estão.

### [MEDIUM] N+1 queries
File: src/AppManager.js:89-106
Description: O relatório faz 1 consulta por curso (:92) e, para cada matrícula, mais 2 consultas (usuário em :104 e pagamento em :106) dentro de `forEach` aninhados.
Impact: O número de round trips cresce com cursos × matrículas, e o relatório fica lento com volume.
Recommendation: Carregar cursos e matrículas com usuários e pagamentos em uma consulta com LEFT JOIN no model e agregar no controller, preservando o formato `{course, revenue, students:[{student, paid}]}`.

### [LOW] Deprecated APIs
File: src/AppManager.js:37, 40, 50, 54, 57, 69, 83, 92, 104, 106, 133 (contadores manuais :86, 93, 97, 117, 120)
Description: Todo o acesso usa o estilo callback do driver `sqlite3` (`db.get/run/all(sql, params, (err, …) => …)`), com callback hell de até 6 níveis e contadores manuais (`coursesPending`, `enrPending`) para saber quando responder.
Impact: Um código frágil, difícil de ler e propenso a respostas duplicadas ou perdidas e a exceções não capturadas.
Recommendation: async/await sobre um wrapper de promise do próprio projeto (`util.promisify` / `new Promise` em volta de `run/get/all`), sem dependência nova.

### [LOW] Server bound to all interfaces
File: src/app.js:12
Description: `app.listen(config.port, cb)` não passa host, então escuta em todas as interfaces.
Impact: Em desenvolvimento, o serviço fica acessível pela rede inteira, e o endereço não muda por ambiente.
Recommendation: Ler `HOST` do ambiente com default `127.0.0.1` e passá-lo ao `listen`.

### [LOW] Print or console logging
File: src/utils.js:13; src/app.js:13
Description: Os logs são feitos com `console.log` solto, sem nível nem contexto.
Impact: Não dá para filtrar por nível nem mascarar dados de forma centralizada.
Recommendation: Criar um logger mínimo em `src/utils/logger.js` (níveis info/error, timestamp) e usá-lo no boot e no handler de erro.

### [LOW] Magic numbers
File: src/AppManager.js:46
Description: A regra de aprovação do pagamento é o literal `"4"` (prefixo do cartão) dentro do handler.
Impact: O significado da regra se perde, e mudá-la exige procurar no código.
Recommendation: Criar a constante nomeada `APPROVED_CARD_PREFIX` no controller de checkout, sem mudar o comportamento.

### [LOW] Cryptic names
File: src/AppManager.js:29-33
Description: As variáveis internas `u`, `e`, `p`, `cid`, `cc` escondem o significado. Os nomes externos (`usr`, `eml`, `pwd`, `c_id`, `card`) fazem parte do contrato HTTP.
Impact: Quem lê precisa fazer engenharia reversa do handler.
Recommendation: Renomear só as variáveis internas (`name`, `email`, `password`, `courseId`, `cardNumber`). Os campos do JSON de entrada ficam como estão.

### [LOW] Unused imports and dead code
File: src/AppManager.js:2; src/utils.js:25
Description: `totalRevenue` é importado e nunca usado (AppManager.js:2), e `globalCache` é exportado sem nenhum consumidor (utils.js:25).
Impact: Engana quem lê sobre as dependências reais e o estado vivo.
Recommendation: Remover os imports e exports mortos junto com o estado global.

## Breaking changes proposed
- `GET /api/admin/financial-report` e `DELETE /api/users/:id` passam a exigir o header `Authorization: Bearer <ADMIN_TOKEN>` (token vindo da variável de ambiente `ADMIN_TOKEN`). Sem ele ou com o token errado, a resposta é 401 com o texto "Unauthorized". Com o token válido, a resposta é a mesma de hoje.
- `POST /api/checkout` com tipos inválidos (`card`, `usr`, `eml` ou `pwd` que não sejam string; `c_id` que não seja inteiro positivo) passa a responder 400 "Bad Request" em vez de derrubar o processo.
- Caminhos de erro de banco que hoje derrubam o processo ou fingem sucesso passam a responder 500 "Erro DB":
  - o relatório, quando uma consulta falha;
  - o DELETE, quando a exclusão falha.
  Nas respostas de sucesso, rotas, status e chaves não mudam.

================================
Total: 17 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

Resposta do usuário: **n** (Fase 3 não executada; nada foi alterado no projeto).
