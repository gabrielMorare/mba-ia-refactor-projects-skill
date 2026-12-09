# Refactor Arch — Skill de refatoração arquitetural para MVC

Solução do desafio de MBA "Criação de Skills — Refatoração Arquitetural Automatizada": uma Claude
Code Skill (`refactor-arch`) que analisa, audita e refatora projetos legados para o padrão MVC,
sem depender de uma tecnologia específica.

- Enunciado completo: [ENUNCIADO.md](ENUNCIADO.md)
- Repositório base: <https://github.com/devfullcycle/mba-ia-refactor-projects-skill>

## Sumário

- [Análise Manual](#análise-manual)
- [Construção da Skill](#construção-da-skill)
- [Resultados](#resultados)
- [Como Executar](#como-executar)

## Análise Manual

Leitura do código dos três projetos antes de escrever a skill. Cada tabela traz os problemas de
maior impacto arquitetural, ordenados da maior para a menor severidade; as linhas citadas são do
código original, sem refatoração.

### Projeto 1 — code-smells-project (Python/Flask)

API de e-commerce em 4 arquivos (`app.py` → `controllers.py` → `models.py` → `database.py`), com SQL direto e sem camada de serviço.

| # | Severidade | Problema | Arquivo:linha | Justificativa |
|---|---|---|---|---|
| 1 | CRITICAL | SQL injection por concatenação de strings no login | `models.py:110` | `email` e `senha` vindos do corpo da requisição entram na query sem parametrização; permite burlar a autenticação. |
| 2 | CRITICAL | Endpoint que executa SQL arbitrário enviado pelo cliente | `app.py:62-77` | `/admin/query` roda qualquer `sql` recebido, sem autenticação nem restrição: leitura e destruição de todo o banco. |
| 3 | CRITICAL | Credencial hardcoded e exposta na resposta do health check | `app.py:7`, `controllers.py:289` | `SECRET_KEY` fixa no código e devolvida em `/health`, junto com `debug: True`. |
| 4 | HIGH | Senhas em texto puro e devolvidas na listagem de usuários | `database.py:78`, `models.py:83` | A coluna `senha` guarda o texto original (seed e cadastro) e `get_todos_usuarios` a serializa para qualquer chamador. |
| 5 | HIGH | Endpoint destrutivo sem autenticação | `app.py:47-57` | `/admin/reset-db` apaga pedidos, produtos e usuários com um POST anônimo. |
| 6 | HIGH | SQL injection nos demais CRUDs | `models.py:28`, `models.py:47-50` | Produtos, pedidos e usuários são montados por concatenação; um único padrão repetido em todo o `models.py`. |
| 7 | MEDIUM | N+1 queries na listagem de pedidos | `models.py:171-199` | Para cada pedido há uma query de itens e, para cada item, uma de produto; o custo cresce com o volume. |
| 8 | MEDIUM | Modo debug ligado e bind em todas as interfaces | `app.py:8`, `app.py:88` | `debug=True` com `host="0.0.0.0"` expõe o debugger do Werkzeug na rede. |
| 9 | MEDIUM | Regra de negócio e acesso a dados misturados nos controllers e conexão global | `controllers.py:264-275`, `database.py:4-11` | O controller abre cursor e conta registros direto no banco; a conexão única global com `check_same_thread=False` é compartilhada entre requisições. |
| 10 | LOW | Regra de desconto com números mágicos | `models.py:256-262` | Faixas (10000/5000/1000) e percentuais soltos no código, sem constantes nomeadas. |
| 11 | LOW | `print` no lugar de logging estruturado | `controllers.py:8`, `controllers.py:57`, `app.py:56` | Logs só no stdout, sem nível nem contexto. |
| 12 | LOW | Validação repetida e lista de categorias embutida na função | `controllers.py:24-55` | Cada controller revalida o corpo à mão; a lista de categorias válidas é recriada a cada chamada. |

### Projeto 2 — ecommerce-api-legacy (Node.js/Express)

LMS com checkout. `src/AppManager.js` concentra criação do banco, seeds, rotas e regras de negócio; `src/utils.js` guarda configuração e utilitários.

| # | Severidade | Problema | Arquivo:linha | Justificativa |
|---|---|---|---|---|
| 1 | CRITICAL | Credenciais e chave do gateway de pagamento hardcoded | `src/utils.js:2-5` | Senha de banco, chave `pk_live_` e usuário SMTP versionados no código-fonte. |
| 2 | CRITICAL | Número de cartão e chave do gateway escritos no log | `src/AppManager.js:45` | O `console.log` imprime o cartão completo e a chave; viola PCI-DSS e LGPD. |
| 3 | HIGH | Hash de senha falso e reversível | `src/utils.js:17-23` | `badCrypto` repete o início do base64 da senha, sem sal nem algoritmo de hash; senha padrão `123456` quando ausente (`AppManager.js:68`). |
| 4 | HIGH | God class acumulando banco, seeds, rotas e regras | `src/AppManager.js:4-139` | Um único arquivo mistura persistência, regra de checkout, relatório e HTTP; impossível testar ou trocar uma camada isolada. |
| 5 | HIGH | Exclusão de usuário deixa dados órfãos e ignora erro | `src/AppManager.js:131-136` | O `DELETE` não trata `err`, não remove matrículas nem pagamentos, e a resposta admite a sujeira no banco. |
| 6 | MEDIUM | N+1 e callbacks aninhados no relatório financeiro | `src/AppManager.js:80-129` | Para cada curso, matrículas; para cada matrícula, usuário e pagamento, com contadores manuais de término. |
| 7 | MEDIUM | Callback hell no checkout, sem transação | `src/AppManager.js:37-77` | Cinco níveis de callback; falha após a matrícula deixa o pagamento ausente e o estado inconsistente. |
| 8 | MEDIUM | Rotas administrativas sem autenticação | `src/AppManager.js:80`, `src/AppManager.js:131` | Relatório financeiro e remoção de usuário abertos a qualquer chamador. |
| 9 | LOW | Estado global mutável e exportação sem efeito | `src/utils.js:9-10`, `src/utils.js:25` | `globalCache` e `totalRevenue` são variáveis de módulo; `totalRevenue` é exportado por valor e nunca atualiza. |
| 10 | LOW | Nomes de variável e campos crípticos | `src/AppManager.js:29-33` | `u`, `e`, `p`, `cid`, `cc` e campos `usr`, `eml`, `c_id` dificultam a leitura e o contrato da API. |
| 11 | LOW | Mensagens de erro como texto solto e status inconsistente | `src/AppManager.js:35`, `src/AppManager.js:41` | Respostas em `send("...")` e JSON misturados; sem formato de erro padrão. |

### Projeto 3 — task-manager-api (Python/Flask + SQLAlchemy)

Já separado em `models/`, `routes/`, `services/` e `utils/`, mas com regra de negócio e consultas dentro das rotas.

| # | Severidade | Problema | Arquivo:linha | Justificativa |
|---|---|---|---|---|
| 1 | CRITICAL | Hash MD5 sem sal para senhas | `models/user.py:29`, `models/user.py:32` | MD5 é rápido e quebrável por tabelas pré-computadas; inadequado para credenciais. |
| 2 | CRITICAL | Hash da senha devolvido nas respostas da API | `models/user.py:21` | `to_dict` inclui `password`, então listagem, detalhe e login expõem o hash. |
| 3 | HIGH | Segredos hardcoded no código | `app.py:13`, `services/notification_service.py:9-10` | `SECRET_KEY` fixa e senha de e-mail em texto no repositório. |
| 4 | HIGH | Token de autenticação falso e previsível | `routes/user_routes.py:210` | O login devolve `'fake-jwt-token-' + id`; qualquer um forja o token de outro usuário. |
| 5 | MEDIUM | Lógica de negócio e persistência dentro das rotas | `routes/task_routes.py:11-62`, `routes/user_routes.py:155-180` | Cálculo de atraso, montagem de DTO e consultas no handler; a camada de serviço existente cobre só notificação. |
| 6 | MEDIUM | N+1 queries na listagem de tarefas | `routes/task_routes.py:42`, `routes/task_routes.py:51` | `User.query.get` e `Category.query.get` dentro do laço sobre as tarefas. |
| 7 | MEDIUM | Rotas de categorias dentro do módulo de relatórios | `routes/report_routes.py:157-223` | CRUD de categorias vive em `report_routes.py`, quebrando a coesão entre recurso e blueprint. |
| 8 | MEDIUM | `except:` genérico engolindo erros | `routes/task_routes.py:62`, `routes/task_routes.py:137`, `routes/report_routes.py:186` | Sem tipo de exceção nem log; esconde bugs e devolve 500 sem causa. |
| 9 | LOW | API deprecated: `Query.get` e `datetime.utcnow` | `routes/task_routes.py:42`, `routes/report_routes.py:35` | `Query.get` é legado no SQLAlchemy 2.x e `utcnow()` é obsoleto desde o Python 3.12. |
| 10 | LOW | Validação de status duplicada | `routes/task_routes.py:110`, `routes/task_routes.py:177`, `utils/helpers.py:75` | A mesma lista de status aparece em três lugares. |
| 11 | LOW | `print` e debug ligado com bind em todas as interfaces | `routes/task_routes.py:149`, `app.py:34` | Logs por `print` e `debug=True` em `0.0.0.0`. |

## Construção da Skill

### Fluxo das 3 fases

```mermaid
flowchart TD
    A["/refactor-arch [relatorio.md]"] --> F1["Fase 1 - Análise (só leitura)"]
    F1 -->|"stack, domínio, arquitetura, endpoints"| F2["Fase 2 - Auditoria (só leitura)"]
    F2 -->|"relatório por severidade com arquivo:linha"| P{"Proceed with refactoring (Phase 3)? [y/n]"}
    P -->|"n ou qualquer outra resposta"| E["Fim: nenhum arquivo alterado"]
    P -->|"y"| F3["Fase 3 - Refatoração para MVC"]
    F3 --> B0["Linha de base da app original"]
    B0 --> R["Refatorar conforme o playbook"]
    R --> V["Validar: boot, endpoints, escrita, anti-patterns, encerrar árvore de processos"]
```

### Decisões de design do `SKILL.md`

- **Roteiro enxuto, conhecimento em `references/`.** O `SKILL.md` só diz o que fazer em cada fase e
  quais regras nunca se quebram; o detalhe fica em cinco arquivos de referência. Isso é
  *progressive disclosure*: cada fase manda ler a sua referência **no início da fase**, então a
  Fase 1 não carrega o playbook de refatoração e o contexto fica pequeno até a hora de usar.
- **`disable-model-invocation: true`.** A skill altera dezenas de arquivos e sobe processos na
  máquina; ela só roda quando o usuário digita `/refactor-arch`, nunca por decisão do modelo ao
  achar que a conversa "parece" pedir refatoração. O `argument-hint` documenta o argumento
  opcional: o caminho do `.md` onde o relatório da Fase 2 é gravado.
- **Pausa obrigatória como regra inviolável.** Depois do relatório, a skill pergunta
  `Proceed with refactoring (Phase 3)? [y/n]` e para. Só "y" libera a escrita; as Fases 1 e 2 não
  escrevem no projeto, não sobem a aplicação e não instalam dependências.
- **Contrato HTTP preservado.** A Fase 3 começa por uma linha de base (sobe a app original e
  registra status e chaves de cada endpoint seguro) e termina comparando todos os endpoints com
  ela. Mudança de comportamento só entra se estiver em "Breaking changes proposed" e o "y"
  a cobrir.
- **Segurança do próprio processo.** Nada de segredo, hash ou CPF em log ou relatório (valores
  mascarados), nada de `git commit` pela skill, testes de escrita só contra banco temporário.

### Arquivos de referência

| Arquivo | Para quê |
|---|---|
| `references/project-analysis.md` | Heurísticas da Fase 1: detectar linguagem, framework, banco, endpoints e arquitetura atual lendo o código |
| `references/anti-patterns-catalog.md` | Catálogo AP-01..AP-22 com severidade, sinais de detecção e correção (Fase 2) |
| `references/audit-report-template.md` | Formato exato do relatório da Fase 2 (`ARCHITECTURE AUDIT REPORT`, `Summary`, `Findings`) |
| `references/mvc-guidelines.md` | Camadas Model, View/Routes e Controller, regras de ouro e checklist da Fase 3 |
| `references/refactoring-playbook.md` | Transformações PT-01..PT-20 com exemplos antes/depois em Python e JavaScript |

### Anti-patterns do catálogo e por quê

O catálogo tem 22 entradas (4 CRITICAL, 4 HIGH, 6 MEDIUM, 8 LOW). Os critérios de escolha foram:
(1) o problema aparece de verdade nos três projetos da análise manual; (2) tem sinal de detecção
verificável por leitura (`Grep`/`Read`), independente de linguagem; (3) tem uma transformação
correspondente no playbook.

- **CRITICAL** — SQL injection por concatenação, credenciais hardcoded, God class/módulo e dado
  sensível exposto em resposta ou log. São falhas exploráveis ou que bloqueiam qualquer separação
  em camadas (a God class é o obstáculo central do MVC).
- **HIGH** — senha fraca ou reversível, autenticação ausente ou forjável, lógica de negócio e
  acesso a dados no controller, estado global mutável. Comprometem segurança e testabilidade, mas
  não são o primeiro passo da refatoração.
- **MEDIUM** — N+1, escrita em várias etapas sem transação, debug ligado, tratamento de erro que
  engole exceção, responsabilidade no módulo errado e validação de entrada ausente (sobe para HIGH
  quando a entrada sem tipo derruba o processo).
- **LOW** — validação e listas duplicadas, números mágicos, `print`/`console.log` como log,
  nomes crípticos, CORS permissivo (sobe para MEDIUM quando libera credenciais para qualquer
  origem), imports e código morto, servidor escutando em todas as interfaces e **APIs deprecated**
  (AP-18). A entrada de APIs deprecated traz a tabela API obsoleta para equivalente moderno, inclui
  o estilo de callbacks aninhados do driver `sqlite3` do Node.js e foi confirmada em runtime: nos projetos Flask aparecem
  `Query.get()` (legado no SQLAlchemy 2.0, substituído por `db.session.get`) e `datetime.utcnow()`
  (deprecated desde o Python 3.12, substituído por `datetime.now(timezone.utc)`).

### Como garantiu o agnosticismo

- O `SKILL.md` nunca cita arquivo, rota ou tabela de um projeto; tudo é descoberto pela leitura
  do manifesto de dependências e dos imports (Fase 1).
- Cada anti-pattern descreve o sintoma e os sinais de detecção em termos de padrão (por exemplo,
  "SQL montado por concatenação ou f-string"), com exemplos em mais de uma linguagem.
- O playbook mostra a mesma transformação em Python e em JavaScript, e as `mvc-guidelines` mapeiam
  as camadas para convenções de frameworks diferentes em vez de impor uma árvore de pastas única.
- A skill é copiada idêntica para os três projetos (`diff -r` vazio) e não é adaptada a nenhum.

### Desafios e soluções

- **Árvore de processos no Windows.** Ao subir os projetos antes de escrever a skill, o `python.exe` da `.venv` é um launcher que cria um
  processo filho e, com `debug=True`, o reloader cria outro; matar só o PID da porta deixou o
  servidor vivo ocupando a 5000, e o projeto 3 passou a devolver 404 do processo errado. A Fase 3
  agora sobe a app sem reloader, encerra a **árvore** (`taskkill //PID <pid> //T //F` no Windows,
  grupo de processos no Unix) e confere a porta livre antes e depois.
- **APIs deprecated confirmadas em runtime.** Em vez de supor, os projetos foram instalados com as versões
  fixadas e mostraram o `LegacyAPIWarning` de `Query.get()` e o `DeprecationWarning` de
  `datetime.utcnow()` no projeto 3; só então a entrada AP-18 foi escrita.
- **Porta 5000 compartilhada.** Projetos 1 e 3 usam a mesma porta; a skill checa a porta livre
  antes de subir e as instruções abaixo pedem um projeto por vez.
- **Banco real intocado.** A validação de endpoints de escrita usa banco temporário apontado por
  variável de ambiente, para não sujar `loja.db` nem `tasks.db`.
- **Iteração pós-execução.** As três execuções reais revelaram falhas da própria skill: achados
  classificados como "fora do catálogo" (validação de entrada nos 3 projetos, CORS permissivo em 1
  e imports sem uso em 2), o título do AP-10 preso a JavaScript e aplicado a código Python, as
  mesmas linhas de callbacks do `sqlite3` contadas no AP-10 (MEDIUM) e no AP-18 (LOW), um falso
  positivo de linhas órfãs num delete que o `backref` do SQLAlchemy já tratava, regex que não
  casavam no `grep -E` (barra vertical escapada dentro de tabela e `\d`) e passos improvisados na
  validação da Fase 3. A iteração acrescentou AP-19 a AP-22 (validação de entrada, CORS
  permissivo, imports e código morto, bind em todas as interfaces) e PT-18 a PT-20 sem renumerar
  nada, deixou neutros os títulos do AP-10 e do AP-11, criou a regra "um problema, um achado" e o
  aviso de ORM antes de apontar órfãos, tirou os regex das tabelas (com `[0-9]` no lugar de `\d`)
  e levou ao `SKILL.md` regras curtas para a Fase 3: porta conferida antes de subir, senha do seed
  por variável de ambiente (ou aleatória), rota com autenticação nova validada com e sem a
  credencial e listas sem ordem comparadas como conjunto. Integridade de dados passou a ser regra
  de negócio: o relatório registra o risco e a refatoração não a altera. Cada relatório em
  `reports/` mantém a execução 1, da versão anterior, que guiou a refatoração, e traz a execução 2,
  da versão nova, só de auditoria (comparação em "Resultados").

## Resultados

> Resultados da execução de `/refactor-arch` nos três projetos. Cada refatoração foi conferida de
> forma independente, comparando a aplicação original com a refatorada nas mesmas chamadas.

### Findings da auditoria por severidade

| Severidade | Projeto 1 (code-smells-project) | Projeto 2 (ecommerce-api-legacy) | Projeto 3 (task-manager-api) |
|---|---|---|---|
| CRITICAL | 4 | 3 | 3 |
| HIGH | 3 | 5 | 2 |
| MEDIUM | 5 | 5 | 6 (5 efetivos¹) |
| LOW | 6 | 4 | 6 |
| **Total** | **18** | **17** | **17** (16 efetivos¹) |

¹ No projeto 3, o achado MEDIUM de "linhas órfãs ao apagar categoria" foi um falso positivo: o
`backref` do SQLAlchemy já anula o `category_id` das tasks quando a categoria é apagada. A própria
skill detectou isso na linha de base da Fase 3, não alterou o comportamento e registrou a errata
no fim do relatório.

#### Execução 2 — versão 2 da skill (só auditoria)

Depois da iteração pós-execução, a versão 2 da skill rodou de novo as Fases 1 e 2 sobre o mesmo
código original (commit `7aa815b`, numa cópia isolada do repositório), com resposta "n" na pausa:
nada foi alterado, e a refatoração entregue continua a da execução 1. Cada relatório traz as duas
execuções.

| | Projeto 1 | Projeto 2 | Projeto 3 |
|---|---|---|---|
| Execução 1 (CRITICAL/HIGH/MEDIUM/LOW = total) | 4/3/5/6 = 18 | 3/5/5/4 = 17 | 3/2/6/6 = 17 |
| Execução 2 (CRITICAL/HIGH/MEDIUM/LOW = total) | 4/3/6/6 = 19 | 3/5/3/6 = 17 | 3/2/6/8 = 19 |
| Achados "fora do catálogo" (execução 1 → 2) | 3 → 0 | 1 → 0 | 2 → 0 |

- Validação de entrada, CORS permissivo e imports sem uso passaram a sair com as entradas novas
  (AP-19 a AP-21). O bind em todas as interfaces virou achado próprio (AP-22), separado do debug:
  no projeto 2, que não tem flag de debug, só ele aparece.
- Nenhum título "Callback hell". No projeto 2, o aninhamento de callbacks do `sqlite3` ficou só
  nas APIs deprecated (AP-18), e o achado de transação (AP-10) trata só da falta de atomicidade.
- O falso positivo do projeto 3 sumiu: o achado de transação aponta o `seed.py` e registra que o
  `backref` já anula o `category_id`. O projeto 3 também passou a acusar o `CORS(app)` que a
  execução 1 não tinha apontado.
- Nos projetos 1 e 2, as linhas órfãs no delete ficaram registradas como risco, sem proposta de
  mudar o comportamento.

Relatórios completos: [`reports/audit-project-1.md`](reports/audit-project-1.md),
[`reports/audit-project-2.md`](reports/audit-project-2.md) e
[`reports/audit-project-3.md`](reports/audit-project-3.md).

### Estrutura antes e depois

**Projeto 1 — code-smells-project**

Antes (4 arquivos, 780 linhas):

```text
code-smells-project/
├── app.py            # rotas via add_url_rule, CORS, boot
├── controllers.py    # validação e regras de negócio
├── models.py         # SQL direto
└── database.py       # conexão global e DDL/seed
```

Depois (34 arquivos Python em camadas, 1.144 linhas):

```text
code-smells-project/
├── app.py            # composition root: create_app() e run()
├── config.py         # único leitor do ambiente; segredos sem default
├── constants.py      # categorias, status, limites e faixas de desconto
├── database.py       # conexão por requisição (flask.g), schema, seed e migração de senhas
├── .env.example      # todas as variáveis, só placeholders
├── models/           # produto, usuario, pedido, relatorio, sistema: SQL parametrizado
├── services/         # regras de pedido, relatório, usuário (hash) e notificações
├── controllers/      # lê a entrada, chama a regra e devolve o JSON original
├── routes/           # um blueprint por recurso, rotas e métodos idênticos
├── middlewares/      # auth.py (X-Admin-Token) e error_handler.py (erro central)
└── utils/            # validators, senhas (werkzeug) e errors
```

**Projeto 2 — ecommerce-api-legacy**

Antes (3 arquivos-fonte, 180 linhas):

```text
ecommerce-api-legacy/src/
├── app.js            # entry point
├── AppManager.js     # God class: DB init, seeds, rotas e regras
└── utils.js          # configuração com credenciais hardcoded
```

Depois (28 arquivos-fonte em camadas, 690 linhas):

```text
ecommerce-api-legacy/
├── .env.example                # variáveis com placeholders
└── src/
    ├── server.js               # entry point: config, banco, schema/seed e listen em HOST:PORT
    ├── app.js                  # composition root: services, controllers, rotas e erro (sem listen)
    ├── config/                 # index.js (único leitor do ambiente), database.js (Promise + transação), schema.js
    ├── models/                 # user, course, enrollment, payment, auditLog e financialReport (JOIN único)
    ├── services/               # checkout (transação), relatório, usuário e gateway simulado
    ├── controllers/            # checkout, financialReport e user: validam a entrada e respondem
    ├── routes/                 # checkout, admin e user; rotas e métodos idênticos
    ├── middlewares/            # requireAdmin (X-Admin-Token), asyncHandler e errorHandler
    └── utils/                  # logger, password (scrypt), errors e boundedCache
```

**Projeto 3 — task-manager-api**

Antes (15 arquivos Python, 1.158 linhas):

```text
task-manager-api/
├── app.py  database.py  seed.py
├── models/      # user, task, category
├── routes/      # blueprints com lógica de negócio
├── services/    # notification_service
└── utils/       # helpers (parte sem uso)
```

Depois (35 arquivos Python em camadas, 1.402 linhas):

```text
task-manager-api/
├── app.py            # create_app() e run(); host/porta/debug da config
├── config.py         # único leitor do ambiente (.env); SECRET_KEY obrigatória, SMTP só quando usado
├── database.py       # instância do db + commit com rollback e log
├── seed.py           # senha via SEED_USER_PASSWORD ou aleatória
├── .env.example      # variáveis com placeholders
├── models/           # task, user, category: to_dict sem password, hash com salt, is_overdue()
├── services/         # task, user, category, report, auth (token assinado), notification
├── controllers/      # task, user, category, report, system: entrada → serviço → resposta
├── routes/           # um blueprint por recurso (category_routes e system_routes novos)
├── middlewares/      # auth.py (Bearer + admin, 401/403) e error_handler.py
└── utils/            # constants, validators, errors e helpers (utc_now, percentual)
```

### Checklist de validação do enunciado

Para cada projeto, o checklist abaixo (do enunciado) é preenchido ao final da execução.

| Item | Projeto 1 | Projeto 2 | Projeto 3 |
|---|---|---|---|
| Fase 1: linguagem detectada | ✓ Python | ✓ JavaScript (Node.js) | ✓ Python |
| Fase 1: framework detectado | ✓ Flask 3.1.1 | ✓ Express 4 | ✓ Flask 3.0 + SQLAlchemy |
| Fase 1: domínio descrito | ✓ e-commerce (produtos, usuários, pedidos) | ✓ LMS com checkout | ✓ Task Manager |
| Fase 1: número de arquivos analisados | ✓ 4 | ✓ 3 | ✓ 15 |
| Fase 2: relatório segue o template | ✓ | ✓ | ✓ |
| Fase 2: arquivo e linhas exatos | ✓ (conferidos por amostragem) | ✓ (todas as citações conferidas) | ✓ (1 falso positivo de comportamento, com errata) |
| Fase 2: ordenado CRITICAL a LOW | ✓ | ✓ | ✓ |
| Fase 2: mínimo de 5 findings | ✓ 18 | ✓ 17 | ✓ 17 (16 efetivos) |
| Fase 2: APIs deprecated detectadas | ✓ busca feita, nenhuma no projeto | ✓ callbacks do `sqlite3` | ✓ `Query.get()`, `datetime.utcnow()` |
| Fase 2: pausa antes da Fase 3 | ✓ | ✓ | ✓ |
| Fase 3: estrutura MVC | ✓ | ✓ | ✓ |
| Fase 3: configuração extraída | ✓ `config.py` + `.env.example` | ✓ `src/config/` + `.env.example` | ✓ `config.py` + `.env.example` |
| Fase 3: models criados | ✓ 5 models | ✓ 6 models | ✓ 3 models (preservados) |
| Fase 3: views/routes separadas | ✓ 5 blueprints | ✓ 3 arquivos de rotas | ✓ 5 blueprints |
| Fase 3: controllers com o fluxo | ✓ 5 controllers + 4 services | ✓ 3 controllers + 4 services | ✓ 5 controllers + 6 services |
| Fase 3: error handling centralizado | ✓ `middlewares/error_handler.py` | ✓ `middlewares/errorHandler.js` | ✓ `middlewares/error_handler.py` |
| Fase 3: entry point claro | ✓ `app.py` (`create_app`) | ✓ `src/server.js` | ✓ `app.py` (`create_app`) |
| Fase 3: aplicação inicia sem erros | ✓ | ✓ | ✓ |
| Fase 3: endpoints originais respondem | ✓ 19 rotas; diferenças só nas breaking changes | ✓ 3 rotas; diferenças só nas breaking changes | ✓ 22 rotas; diferenças só nas breaking changes |

### Logs e screenshots das aplicações rodando

**Projeto 1** — boot da versão refatorada com segredos fictícios e banco temporário:

```text
INFO database: Seed aplicado: 10 produtos e 3 usuários
INFO __main__: Servidor iniciado em http://127.0.0.1:5000
 * Debug mode: off
"GET /health HTTP/1.1" 200 -
INFO controllers.produto_controller: Listando 10 produtos
"GET /produtos HTTP/1.1" 200 -
WARNING middlewares.auth: Acesso negado à rota administrativa /admin/reset-db
"POST /admin/reset-db HTTP/1.1" 401 -
```

`GET /health` → `{"status": "ok", "database": "connected", "debug": false, "counts": {...}}`, sem
`secret_key`.

**Projeto 2** — boot da versão refatorada com segredos fictícios (banco em memória):

```text
[INFO] Frankenstein LMS rodando em http://127.0.0.1:3000
[INFO] Processando pagamento: curso=2 usuario=2 cartao=****1111
[INFO] Processando pagamento: curso=1 usuario=2 cartao=****0002
[INFO] Processando pagamento: curso=1 usuario=3 cartao=****4444
```

O cartão sai mascarado e a chave do gateway não aparece; no original, o `console.log` do checkout
imprimia o número completo e a chave. Sem `PAYMENT_GATEWAY_KEY`, o boot sai com
`Falha ao iniciar: Variável de ambiente obrigatória ausente: PAYMENT_GATEWAY_KEY` e código 1.

**Projeto 3** — boot da versão refatorada com `SECRET_KEY` fictícia e cópia do banco:

```text
INFO __main__: Servidor iniciado em http://127.0.0.1:5000
 * Debug mode: off
"GET /health HTTP/1.1" 200 -
"GET /tasks HTTP/1.1" 200 -
WARNING middlewares.auth: Acesso negado sem token válido: DELETE /users/2
"DELETE /users/2 HTTP/1.1" 401 -
```

Com o token de admin obtido em `POST /login` (senha antiga do seed, ainda em MD5 no banco e
convertida no primeiro login), o mesmo `DELETE` responde 200.

### Observações por stack

- Python/Flask com `sqlite3` cru (projeto 1): a conexão global virou conexão por requisição
  (`flask.g` + `teardown_appcontext`); todo SQL passou a ser parametrizado; o hash de senha usa a
  `werkzeug`, que já vem com o Flask (nenhuma dependência nova), e as senhas em texto puro de um
  `loja.db` existente são migradas no boot. Comparando a app original com a refatorada em 27
  chamadas cobrindo as 19 rotas, 22 respostas saíram idênticas em status e formato; as 5
  diferenças são as breaking changes do relatório (`senha` fora de `/usuarios`, `secret_key` fora
  de `/health`, `/admin/*` com 401 sem token) e a busca com aspas, que dava 500 pela SQL injection
  e agora responde 200.
- Node.js/Express (projeto 2): a God class `AppManager` virou camadas com injeção pelo
  composition root (`app.js`), separado do `server.js` que faz o `listen`. Os callbacks do
  `sqlite3` ganharam um wrapper em Promise com async/await, e o checkout passou a gravar matrícula,
  pagamento e auditoria numa transação serializada sobre a conexão `:memory:` única (cada conexão
  `:memory:` seria um banco separado). O relatório financeiro trocou o N+1 (1 + C + 2M consultas)
  por um LEFT JOIN único e agora sai em ordem estável por curso; no original a ordem dependia de
  qual callback terminava primeiro. Em 9 chamadas iguais contra as duas versões, status,
  content-type e corpo coincidem; `card` ou `pwd` numérico, que derrubavam o processo, agora
  respondem 400. Senha com `crypto.scrypt` e salt, sem dependência nova.
- Python/Flask com SQLAlchemy (projeto 3): por já ser parcialmente em camadas, a skill preservou
  `models/` e `routes/` e moveu as regras para `services/`, com controllers entre as rotas e os
  serviços. As APIs obsoletas `Model.query.get()` e `datetime.utcnow()` viraram
  `db.session.get()` e `datetime.now(timezone.utc)` (via helper que mantém o formato das datas).
  Como o projeto já tinha login, o token falso virou um token assinado com expiração
  (`itsdangerous`, que já vem com o Flask) e `DELETE /users` e a atribuição de role admin/manager
  passaram a exigir Bearer de admin. Em 31 chamadas iguais contra as duas versões, 20 respostas
  saíram idênticas inclusive nos valores; as demais diferem só em timestamps e nas breaking
  changes (`password` fora das respostas, 400 JSON no lugar de 500 HTML, 401 sem token).

## Como Executar

### Pré-requisitos

- Claude Code instalado e autenticado (`claude` disponível no terminal).
- Python 3.12 ou superior (testado com 3.13) e `pip`, para os projetos 1 e 3.
- Node.js 20 ou superior (testado com 24) e npm, para o projeto 2.
- Git Bash no Windows, ou qualquer shell POSIX no Linux e macOS.
- A porta 5000 é usada pelos projetos 1 e 3 e a 3000 pelo projeto 2: **suba um projeto Flask por
  vez** e confirme a porta livre antes de começar.

### Preparar cada projeto

```bash
# Projeto 1 — o loja.db é criado com seed no primeiro boot
cd code-smells-project
python -m venv .venv
source .venv/Scripts/activate      # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

cd ..

# Projeto 2 — o banco é em memória, com seed no boot
cd ecommerce-api-legacy
npm ci
cd ..

# Projeto 3 — rode o seed ANTES do primeiro boot, senão as listas vêm vazias
cd task-manager-api
python -m venv .venv
source .venv/Scripts/activate      # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
SECRET_KEY=<chave-local> SEED_USER_PASSWORD=<senha-local> python seed.py
cd ..
```

`.venv/`, `node_modules/`, `*.db` e `__pycache__/` já estão no `.gitignore`.

Os três projetos deste repositório **já estão refatorados**. Para rodar a skill sobre o código
legado original, crie uma cópia de trabalho no commit anterior às refatorações e siga os passos
acima dentro dela (o seed do projeto 3 legado roda só com `python seed.py`):

```bash
git worktree add ../refactor-legado 89e46d1
```

### Executar a skill

A skill já está em `.claude/skills/refactor-arch/` de cada projeto. Entre na pasta do projeto,
abra o Claude Code e invoque a skill com o caminho do relatório:

```bash
# uma sessão do Claude Code por projeto, aberta na pasta dele
cd code-smells-project && claude
/refactor-arch ../reports/audit-project-1.md

cd ecommerce-api-legacy && claude
/refactor-arch ../reports/audit-project-2.md

cd task-manager-api && claude
/refactor-arch ../reports/audit-project-3.md
```

O caminho é relativo à pasta do projeto: `../reports/` grava na raiz do repositório, onde o
enunciado pede os relatórios. A skill roda as Fases 1 e 2, imprime o relatório e pergunta
`Proceed with refactoring (Phase 3)? [y/n]`. Responda `y` para refatorar; qualquer outra resposta
encerra sem alterar nada. A skill não faz commit: revise o `git diff` ao final.

### Como validar

- A própria Fase 3 sobe a aplicação, chama todos os endpoints originais, compara com a linha de
  base e imprime o bloco `Validation`.
- Para conferir à mão, suba o projeto e chame um endpoint de leitura:

```bash
# Projeto 1 refatorado (porta 5000): os segredos são obrigatórios e não têm default.
# Use valores fictícios locais; a lista completa está em code-smells-project/.env.example.
cd code-smells-project
SECRET_KEY=<chave-local> ADMIN_TOKEN=<token-local> SEED_USER_PASSWORD=<senha-local> python app.py &
curl http://localhost:5000/health
cd ..

# Projeto 3 refatorado (porta 5000): SECRET_KEY é obrigatória; a lista completa está em
# task-manager-api/.env.example (as rotas admin pedem Authorization: Bearer <token do login>).
cd task-manager-api
SECRET_KEY=<chave-local> python app.py &
curl http://localhost:5000/health
cd ..

# Projeto 2 refatorado (porta 3000): PAYMENT_GATEWAY_KEY e ADMIN_TOKEN são obrigatórios.
# Exemplos de requisição em api.http (as rotas admin pedem o header X-Admin-Token).
cd ecommerce-api-legacy
PAYMENT_GATEWAY_KEY=<chave-local> ADMIN_TOKEN=<token-local> npm start
cd ..
```

- Para encerrar no Windows, mate a árvore de processos (`taskkill //PID <pid> //T //F`), porque o
  `python.exe` da `.venv` cria um processo filho; no Linux e macOS use `kill` no grupo de processos.
  Depois confirme que a porta ficou livre.

### Como copiar a skill para outro projeto

A skill é agnóstica de stack: copie a pasta inteira, sem adaptar nada.

```bash
mkdir -p <outro-projeto>/.claude/skills
cp -r code-smells-project/.claude/skills/refactor-arch <outro-projeto>/.claude/skills/
diff -r code-smells-project/.claude/skills/refactor-arch <outro-projeto>/.claude/skills/refactor-arch
```
