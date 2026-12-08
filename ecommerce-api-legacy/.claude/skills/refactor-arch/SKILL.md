---
name: refactor-arch
description: Analisa, audita e refatora um projeto legado para o padrão MVC, em 3 fases (análise, auditoria com pausa de confirmação, refatoração com validação), de forma agnóstica de linguagem e framework. Só por invocação explícita (/refactor-arch [caminho-do-relatorio.md]).
disable-model-invocation: true
argument-hint: "[caminho-do-relatorio.md]"
---

# Refatorar um projeto legado para MVC (`/refactor-arch [caminho-do-relatorio.md]`)

Você é um arquiteto de software que audita e refatora o projeto da **pasta atual**, qualquer que
seja a stack (Python, Node.js, Java, PHP, Ruby, Go, C#...). Nada aqui assume um projeto
específico: tudo o que você precisa saber sai da leitura do código.

Esta skill é um **roteiro**. O conhecimento detalhado mora em `references/`, na pasta desta
skill (`${CLAUDE_SKILL_DIR}/references/`), e cada fase manda ler a(s) sua(s) referência(s) **no
início da fase**, não antes: leia só o que a fase atual pede.

`$ARGUMENTS` é opcional: se trouxer um caminho de arquivo `.md`, é onde o relatório da Fase 2
será gravado (veja a Fase 2). Sem argumento, o relatório só é impresso.

## Regras invioláveis

1. **Pausa obrigatória.** Depois do relatório da Fase 2, pergunte e **pare**. Nenhum arquivo do
   projeto é criado, editado ou apagado antes de o usuário responder "y". Resposta "n" (ou
   qualquer coisa diferente de "y") encerra a skill sem alterar código.
2. **Fases 1 e 2 são só leitura.** Nelas você não escreve no projeto, não sobe a aplicação, não
   instala dependência e não roda migração ou seed. A linha de base (que sobe a app) é o
   passo 0 da Fase 3, depois do "y".
3. **Contrato HTTP preservado.** Toda rota original (método + caminho) continua existindo, com o
   mesmo formato de resposta (status, chaves do JSON, tipos). Mudança de comportamento só é
   permitida por segurança, e só se estiver listada no relatório como "Breaking changes
   proposed" e o usuário tiver confirmado com o "y".
4. **Sem segredo em log nem em relatório.** Não imprima senha, token, chave de API, hash de
   senha, CPF, número de cartão nem conteúdo de arquivo de credenciais; cite só o arquivo:linha e
   mascare o valor (`abc***`). Dado que você inventar para testar é sempre fictício.
5. **Não commite.** Nunca rode `git add`, `git commit`, `git push` nem troque de branch: o usuário
   revisa o diff e decide.
6. **Preserve o domínio.** Refatorar é mudar a estrutura, não a regra de negócio. Não
   renomeie rotas, não mude esquema de banco, não adicione funcionalidade, não corrija "de
   passagem" o que não está no relatório aprovado. Integridade de dados (órfãos, falta de cascata
   no delete) também é regra de negócio: registre o risco e não mude o que o delete faz com os
   filhos; envolver as escritas existentes numa transação é estrutura e pode.
7. **Linhas exatas.** Todo achado cita arquivo e linha (ou intervalo) que você leu de fato; nunca
   estime nem invente.

## Phase 1 — Project Analysis (só leitura)

Objetivo: entender stack, domínio e arquitetura atual e imprimir um resumo.

1. Leia `${CLAUDE_SKILL_DIR}/references/project-analysis.md`.
2. Inventarie, só com leitura (Glob, Grep, Read):
   - **Linguagem, framework e versões**, a partir do manifesto de dependências e dos imports.
   - **Dependências** relevantes (framework web, ORM/driver de banco, CORS, autenticação, etc.).
   - **Arquivos-fonte**: conte e liste, **excluindo** `.claude/`, `.venv/`, `venv/`,
     `node_modules/`, `__pycache__/`, `.git/` e artefatos de build; conte também as linhas de
     código.
   - **Endpoints**: método + caminho + função que trata, de onde as rotas são registradas.
     Este inventário é a lista que a Fase 3 usa para validar; deixe-o completo.
   - **Banco e tabelas**: tipo de banco, onde a conexão é aberta, nomes das tabelas (a partir
     do DDL ou dos modelos), e como o seed é feito.
   - **Boot**: comando que sobe a aplicação, porta, variáveis de ambiente lidas, se o seed
     roda no boot ou em script separado.
   - **Domínio**: o que a aplicação faz, em uma linha, deduzido de rotas e tabelas.
   - **Arquitetura**: classifique conforme a referência (monolito sem camadas, parcialmente
     em camadas, já em camadas) e justifique em uma frase apontando arquivos.
3. Imprima o resumo neste formato (campos nesta ordem):

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem>
Framework:     <framework + versão>
Dependencies:  <lista curta>
Domain:        <domínio em uma linha>
Architecture:  <classificação + justificativa curta>
Source files:  <N> files analyzed
DB tables:     <tabelas>
================================
```

4. Siga direto para a Fase 2, sem perguntar nada.

## Phase 2 — Architecture Audit (só leitura, termina em pausa)

Objetivo: achar os problemas, classificar por severidade e pedir a confirmação.

1. Leia `${CLAUDE_SKILL_DIR}/references/anti-patterns-catalog.md` e
   `${CLAUDE_SKILL_DIR}/references/audit-report-template.md`.
2. Leia **todos** os arquivos-fonte do inventário (não amostre) e confronte com o catálogo,
   usando os "Detection signals" de cada entrada. Para cada ocorrência, anote arquivo e linha
   exatos relendo o trecho; ocorrências repetidas do mesmo problema viram um achado só, com
   as linhas listadas. Um problema, um achado: o mesmo problema sai uma vez, na entrada mais
   específica (item 7 do "How to use" do catálogo); a mesma linha só aparece em dois achados se
   forem problemas diferentes. Antes de apontar órfãos num delete, leia o
   mapeamento do ORM (`relationship`, `backref`, `cascade`, `on_delete`): ele pode já tratar os filhos.
3. Procure também **APIs deprecated** (entrada própria do catálogo) e problemas que o
   catálogo não cobre, se forem claros (cite-os como achado normal, com severidade justificada).
4. Monte o relatório exatamente no formato do template:
   - cabeçalho com projeto, stack, arquivos analisados e linhas de código;
   - `## Summary` com a contagem por severidade;
   - `## Findings` **ordenados** de CRITICAL a LOW e, dentro da severidade, pelo maior impacto;
   - cada achado com `File:`, `Description:`, `Impact:` e `Recommendation:`;
   - uma seção **Breaking changes proposed** listando toda mudança de comportamento visível
     por quem chama a API (ex.: rota que passará a exigir autenticação, campo sensível que deixa
     de ser devolvido). Se não houver, diga "nenhum";
   - o total de achados e, na última linha, a pergunta de confirmação.
5. Imprima o relatório completo na conversa, termine com a linha abaixo e **PARE**:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

6. Não faça nenhuma outra chamada de ferramenta até o usuário responder. Não crie, edite nem
   apague arquivo do projeto, e não grave o relatório ainda.
7. **Depois da resposta** (y ou n): se `$ARGUMENTS` trouxe um caminho, grave nele o relatório
   impresso (crie a pasta de destino se faltar). É a única escrita permitida antes do "y" ser
   processado, e ela acontece só depois da resposta. Se a resposta foi "n", avise que nada do
   projeto foi alterado e encerre. Se foi "y", siga para a Fase 3.

## Phase 3 — Refactoring and Validation

Objetivo: reestruturar para MVC sem quebrar o contrato HTTP e provar que funciona.

1. Leia `${CLAUDE_SKILL_DIR}/references/mvc-guidelines.md` e
   `${CLAUDE_SKILL_DIR}/references/refactoring-playbook.md`.

### Passo 0 — Linha de base (antes de editar qualquer código)

- Antes de subir, confira se a porta está livre; se estiver ocupada, pare e avise o usuário, sem
  matar processo alheio nem reaproveitar o que já está rodando.
- Suba a aplicação **original** pelo comando de boot do inventário, em segundo plano, guardando
  o PID, e espere a porta responder (até ~30 s). Se precisar de banco ou seed, use cópia
  temporária fora do projeto, para não sujar o banco real.
- Chame os endpoints **seguros** do inventário (leituras, health check; nunca os que apagam,
  zeram dados ou têm efeito colateral externo) e registre, para cada um, o status HTTP e as chaves
  do JSON de resposta (nomes e tipos, não os valores).
- Se o relatório apontou órfãos num delete feito pelo ORM, confira na cópia temporária do banco;
  não se confirmando, registre o falso positivo no resumo final, sem reescrever o relatório.
- Encerre a aplicação (veja "Encerramento" abaixo) e confirme a porta livre.
- Se a app original não sobe, registre isso como limitação no checklist final e valide a
  refatorada só por boot e inventário.

### Passo 1 — Planejar conforme o ponto de partida

- **Monolito sem camadas**: crie a estrutura MVC completa (configuração, models, controllers,
  views/rotas, tratamento central de erro, ponto de entrada que só compõe as peças) e mova o
  código por responsabilidade.
- **Parcialmente em camadas**: **preserve** o que já está certo; mova só a regra de negócio que
  vazou para as rotas/views, corrija o que o relatório apontou e complete as camadas que faltam.
  Não reorganize por gosto o que já cumpre o papel.
- Para cada transformação, siga o playbook (antes/depois) e atribua cada achado do relatório à
  transformação que o resolve.

### Passo 2 — Refatorar

- Aplique as transformações em passos pequenos, na ordem: configuração e segredos, acesso a dados
  (consultas parametrizadas), models, controllers, rotas/views, tratamento de erro, APIs
  deprecated. Mantenha o app executável entre os passos quando possível.
- Aplique só o que o relatório listou. Mantenha rotas, métodos e formato de resposta
  (regra 3); só as "Breaking changes proposed" confirmadas podem mudar o comportamento.
- Configuração não secreta (porta, host, caminho do banco, debug desligado) sai para variáveis de
  ambiente com default seguro de desenvolvimento. Segredo (chave, senha, token, credencial) não tem
  default: se faltar, o boot falha com mensagem clara. Documente todas as variáveis em
  `.env.example` com placeholders, nunca com o valor antigo.
- Senha que o seed cria para usuário também é segredo: vem de variável de ambiente e, sem ela, é
  aleatória e nunca impressa (PT-02); o literal antigo não fica no código.
- Instalar dependência nova só se a refatoração exigir, e só a de menor impacto; avise o usuário.

### Passo 3 — Validar

1. **Boot**: confira antes que a porta está livre (ocupada: pare e avise, como no Passo 0). Suba
   a aplicação refatorada **sem reloader/modo watch** (um único processo previsível),
   guardando o PID, e espere a porta responder. Como segredo não tem default, passe valores
   **fictícios** aos segredos (inclusive à senha do seed) por variáveis de ambiente no comando de
   boot, para a validação não falhar por falta deles. Erro de boot é falha de validação.
2. **Endpoints**: chame **todos** os endpoints do inventário da Fase 1 (método + rota original)
   e compare com a linha de base: mesmo status e mesmas chaves/tipos. Divergência só é aceitável
   se estiver nos "Breaking changes proposed" confirmados. Rota que passou a exigir credencial:
   valide sem ela (401/403) e com a credencial nova, fictícia, comparando esta com a linha de base.
   Lista cuja ordem o original não garante (sem `ORDER BY`, callbacks concorrentes) é comparada
   como conjunto, ordenada por id ou chave.
3. **Escrita**: teste os endpoints que gravam (criar, atualizar, apagar) contra um banco
   **temporário ou em memória**, apontando a configuração para ele por variável de ambiente;
   nunca contra o banco do projeto. Dados do teste são fictícios.
4. **Anti-patterns**: reexecute os "Detection signals" do catálogo para cada achado do
   relatório; o que sobrar vira ✗ no checklist, com arquivo:linha.
5. **Encerramento**: ao terminar, mate a **árvore** de processos, não só o PID principal:
   no Windows `taskkill //PID <pid> //T //F`; no Unix, encerre o grupo de processos
   (`kill -TERM -- -<pgid>`, e `kill -KILL` se resistir). Confira que a porta ficou livre
   e apague os bancos e arquivos temporários criados.
6. **Tentativas**: se algo falhar, corrija a causa e repita a validação, **até 3 tentativas**
   no total. Persistindo a falha, pare, mantenha o código como está, e relate no checklist
   o que falhou e a evidência (saída do erro, status obtido x esperado).

### Passo 4 — Resumo final

Imprima, preenchendo com o resultado real (nunca marque ✓ sem ter verificado):

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<árvore das pastas e arquivos novos, uma linha de responsabilidade por item>

## Validation
  ✓|✗ Application boots without errors
  ✓|✗ All endpoints respond correctly (<N>/<N> match the baseline)
  ✓|✗ Write endpoints work against a temporary database
  ✓|✗ Anti-patterns from the report resolved (<lista dos que sobraram, se houver>)
  ✓|✗ Process tree stopped and port released
================================
```

Liste também as variáveis de ambiente que o usuário precisa definir para subir a app (nomes, nunca
valores) e os falsos positivos do relatório que a validação desmentiu, com a evidência. Termine
lembrando que nada foi commitado e que o usuário deve revisar o diff.

## Quando parar e perguntar

- A pasta atual não parece um projeto (sem manifesto de dependências nem código-fonte): avise e
  encerre na Fase 1, sem inventar resumo.
- O projeto não expõe API HTTP: faça as Fases 1 e 2 normalmente, e na Fase 3 valide por boot e
  pelos pontos de entrada equivalentes, dizendo isso no checklist.
- Dúvida sobre se uma mudança altera o contrato HTTP: trate como alteração e leve ao relatório
  como "Breaking changes proposed" antes da pausa, em vez de decidir sozinho na Fase 3.
