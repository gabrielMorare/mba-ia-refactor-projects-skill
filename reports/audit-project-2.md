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
