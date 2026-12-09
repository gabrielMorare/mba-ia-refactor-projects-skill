# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## O que é este repositório

Desafio de MBA: criar uma Claude Code Skill chamada **`refactor-arch`** que analisa, audita e refatora projetos legados para o padrão **MVC**, de forma agnóstica de tecnologia. O enunciado completo está em `ENUNCIADO.md` (requisitos, critérios de aceite, checklist de validação e estrutura de entrega); o `README.md` da raiz é a documentação do aluno — consulte `ENUNCIADO.md` antes de decisões de escopo.

Os três projetos são **insumos com code smells intencionais** (credenciais hardcoded, SQL injection, God classes, N+1, etc.). Não "corrija" esse código fora do fluxo da skill: os problemas são a matéria-prima da análise manual e da auditoria da Fase 2.

| Projeto | Stack | Domínio | Porta | Organização |
|---|---|---|---|---|
| `code-smells-project/` | Python + Flask 3.1 + sqlite3 cru | E-commerce (produtos, usuários, pedidos) | 5000 | Monolito em 4 arquivos (`app.py` registra rotas via `add_url_rule` → `controllers.py` → `models.py` com SQL direto) |
| `ecommerce-api-legacy/` | Node.js + Express 4 + sqlite3 (em memória) | LMS com checkout | 3000 | `src/AppManager.js` é uma God class (DB init + seeds + rotas + regras); `src/utils.js` guarda config |
| `task-manager-api/` | Python + Flask 3.0 + Flask-SQLAlchemy + marshmallow | Task Manager (tasks, usuários, categorias, relatórios) | 5000 | Parcialmente em camadas (`models/`, `routes/` como blueprints, `services/`, `utils/`), mas com lógica de negócio nas rotas |

Os dois projetos Flask usam a porta 5000 — não suba os dois ao mesmo tempo.

## Como rodar cada projeto

Não há testes automatizados, lint nem build. A validação é feita subindo a app e chamando os endpoints.

```bash
# Projeto 1 — cria loja.db com seed no primeiro boot
cd code-smells-project && pip install -r requirements.txt && python app.py

# Projeto 2 — banco em memória com seeds no boot; exemplos de requisição em api.http
cd ecommerce-api-legacy && npm install && npm start

# Projeto 3 — rode o seed ANTES do primeiro boot (senão as listas vêm vazias)
cd task-manager-api && pip install -r requirements.txt && python seed.py && python app.py
```

Arquivos `*.db`, `.env`, `node_modules/` e `__pycache__/` estão no `.gitignore`.

## Entregáveis esperados (convenções obrigatórias)

- A skill vive em `<projeto>/.claude/skills/refactor-arch/` com `SKILL.md` (nome da skill e do arquivo são fixos). É criada em `code-smells-project/` e **copiada idêntica** para os outros dois projetos — ela precisa funcionar nos 3 sem adaptação.
- `SKILL.md` define 3 fases sequenciais: **Fase 1** análise (stack, arquitetura, resumo impresso) → **Fase 2** auditoria (relatório por severidade CRITICAL/HIGH/MEDIUM/LOW, com arquivo:linha exatos, e **pausa obrigatória pedindo confirmação** antes de alterar qualquer arquivo) → **Fase 3** refatoração para MVC + validação (boot da app + endpoints respondendo).
- Arquivos de referência em Markdown devem cobrir 5 áreas: heurísticas de análise de projeto, catálogo de anti-patterns (≥ 8, severidades distribuídas, incluindo APIs deprecated), template de relatório, guidelines de arquitetura MVC e playbook de refatoração (≥ 8 transformações com exemplos antes/depois).
- Relatórios da Fase 2 salvos em `reports/audit-project-{1,2,3}.md` na raiz do repositório.
- O `README.md` da raiz deve ser atualizado com as seções "Análise Manual", "Construção da Skill", "Resultados" e "Como Executar".
- Após refatorar, os endpoints originais (mesmas rotas, métodos e formato de resposta) devem continuar funcionando.

## Planejamento local

`doc_projeto/` (não versionado) guarda o estado da esteira de desenvolvimento autônoma (`esteira.json`, pastas `plan/`, `dev/`, `finalizado/`). A feature em andamento é `01-skill-refactor-arch`.
