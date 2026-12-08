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
| 4 | HIGH | Token de autenticação falso e previsível | `routes/user_routes.py:209` | O login devolve `'fake-jwt-token-' + id`; qualquer um forja o token de outro usuário. |
| 5 | MEDIUM | Lógica de negócio e persistência dentro das rotas | `routes/task_routes.py:11-62`, `routes/user_routes.py:155-180` | Cálculo de atraso, montagem de DTO e consultas no handler; a camada de serviço existente cobre só notificação. |
| 6 | MEDIUM | N+1 queries na listagem de tarefas | `routes/task_routes.py:42`, `routes/task_routes.py:51` | `User.query.get` e `Category.query.get` dentro do laço sobre as tarefas. |
| 7 | MEDIUM | Rotas de categorias dentro do módulo de relatórios | `routes/report_routes.py:157-223` | CRUD de categorias vive em `report_routes.py`, quebrando a coesão entre recurso e blueprint. |
| 8 | MEDIUM | `except:` genérico engolindo erros | `routes/task_routes.py:62`, `routes/task_routes.py:137`, `routes/report_routes.py:186` | Sem tipo de exceção nem log; esconde bugs e devolve 500 sem causa. |
| 9 | LOW | API deprecated: `Query.get` e `datetime.utcnow` | `routes/task_routes.py:42`, `routes/report_routes.py:35` | `Query.get` é legado no SQLAlchemy 2.x e `utcnow()` é obsoleto desde o Python 3.12. |
| 10 | LOW | Validação de status duplicada | `routes/task_routes.py:110`, `routes/task_routes.py:177`, `utils/helpers.py:75` | A mesma lista de status aparece em três lugares. |
| 11 | LOW | `print` e debug ligado com bind em todas as interfaces | `routes/task_routes.py:149`, `app.py:34` | Logs por `print` e `debug=True` em `0.0.0.0`. |

## Construção da Skill

> Preenchida na wave 5.

## Resultados

> Preenchida na wave 5.

## Como Executar

> Preenchida na wave 5.
