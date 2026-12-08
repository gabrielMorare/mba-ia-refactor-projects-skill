# Project Analysis Heuristics (Phase 1)

How to identify language, framework, database and current architecture of any backend project
by reading it. Everything here is read-only: use Glob, Grep and Read; never run the application,
install dependencies or run a seed in this phase.

## 1. Identify language and framework from the manifest

Look in the project root (and one level down) for a manifest. The first row that matches wins;
confirm the framework by an import in the source, because a manifest can list unused libraries.

| Manifest | Language | Framework signal in manifest | Confirm with imports / code |
|---|---|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py` | Python | `flask`, `django`, `fastapi`, `tornado`, `bottle` | `from flask import Flask`, `FastAPI(`, `django.urls` |
| `package.json` | JavaScript / TypeScript (Node.js) | `express`, `fastify`, `koa`, `@nestjs/core`, `hapi` | `require('express')`, `from 'fastify'`; `tsconfig.json` means TypeScript |
| `pom.xml`, `build.gradle`, `build.gradle.kts` | Java / Kotlin | `spring-boot-starter-web`, `quarkus`, `micronaut` | `@RestController`, `@SpringBootApplication` |
| `composer.json` | PHP | `laravel/framework`, `symfony/*`, `slim/slim` | `Route::get(`, `#[Route(` |
| `Gemfile` | Ruby | `rails`, `sinatra`, `hanami` | `config/routes.rb`, `Sinatra::Base` |
| `go.mod` | Go | `gin-gonic/gin`, `labstack/echo`, `go-chi/chi`, `gofiber/fiber` | `gin.Default()`, `http.HandleFunc(` |
| `*.csproj`, `*.sln` | C# (.NET) | `Microsoft.AspNetCore.*` | `[ApiController]`, `app.MapGet(` |
| `Cargo.toml` | Rust | `actix-web`, `axum`, `rocket` | `#[get("/")]`, `Router::new()` |

Rules:

- Version: take it from the manifest pin (`flask==3.1.1`, `"express": "^4.18.2"`). A range stays a
  range; report it as written. No pin: say "version not pinned".
- No manifest: infer the language from the extensions that dominate the source files and say
  that the framework was inferred from the code.
- More than one language: the one that holds the HTTP routes is the project language; mention the
  other one as secondary.
- Dependencies worth listing: web framework, ORM or database driver, CORS, authentication,
  validation/serialization, HTTP client. Skip test and tooling libraries.

## 2. Identify the database

Read the manifest, then the code that opens the connection.

| Signal | Database |
|---|---|
| `sqlite3`, `sqlite3.connect(`, `require('sqlite3')`, `sqlite:///`, `*.db` file in the folder | SQLite (`:memory:` or `new sqlite3.Database(':memory:')` means in memory, recreated at every boot) |
| `psycopg2`, `asyncpg`, `pg`, `postgres://`, `org.postgresql` | PostgreSQL |
| `mysql`, `mysql2`, `PyMySQL`, `mysqlclient`, `mysql://` | MySQL / MariaDB |
| `pymongo`, `mongoose`, `mongodb://` | MongoDB |
| `redis`, `ioredis` | Redis (cache or store) |
| `SQLAlchemy`, `Flask-SQLAlchemy`, `Sequelize`, `TypeORM`, `Prisma`, `Hibernate`, `Eloquent`, `ActiveRecord` | ORM; the engine comes from the connection URI or config |

Where to find the table names, in this order:

1. DDL in code: `CREATE TABLE IF NOT EXISTS <name>` (Grep `CREATE TABLE`).
2. ORM models: `db.Model` subclasses and their `__tablename__`; `sequelize.define(`; `@Entity`.
3. Migrations or `schema.sql` files.

Report the table names exactly as written. Also note: where the connection is opened (file and
function), whether it is a module-level global shared by all requests, and how the seed runs
(in the boot code, in a separate script such as `seed.py`, or from a SQL file).

## 3. Discover the routes (the endpoint inventory)

The inventory is the list Phase 3 uses to prove the contract was preserved, so it must be
complete. For each route record: HTTP method, path, handler function and the file:line.

| Framework | Where routes are registered | Grep pattern (ERE) |
|---|---|---|
| Flask | decorators and `add_url_rule`; blueprints add a prefix in `register_blueprint(..., url_prefix=)` | `@\w+\.route\(`, `add_url_rule\(`, `Blueprint\(`, `register_blueprint\(` |
| Django | `urls.py` with `path(` / `re_path(` and `include(` | `path\(`, `re_path\(`, `include\(` |
| FastAPI | decorators on `app` or `APIRouter` | `@\w+\.(get\|post\|put\|patch\|delete)\(`, `include_router\(` |
| Express / Koa / Fastify | calls on `app` or `router` | `\.(get\|post\|put\|patch\|delete)\(\s*['"]/`, `app\.use\(['"]/`, `Router\(\)` |
| NestJS | decorators on controllers | `@Controller\(`, `@(Get\|Post\|Put\|Patch\|Delete)\(` |
| Spring | annotations | `@(Get\|Post\|Put\|Patch\|Delete\|Request)Mapping` |
| Laravel | route files | `Route::(get\|post\|put\|patch\|delete)\(` |
| Rails | `config/routes.rb` | `get ['"]`, `resources :` |
| Go (net/http, gin, echo, chi) | handler registration | `HandleFunc\(`, `\.(GET\|POST\|PUT\|PATCH\|DELETE)\(` |
| ASP.NET | attributes or minimal APIs | `\[Http(Get\|Post\|Put\|Delete)`, `app\.Map(Get\|Post\|Put\|Delete)\(` |

Rules:

- Routes can be registered far from the handler (a table of `(path, function, methods)` in one
  file and the functions in another). Read both and report the handler function name.
- Prefixes stack: a blueprint or router prefix plus the route path gives the real path.
- Path parameters keep their original syntax (`/produtos/<int:id>`, `/courses/:id`).
- A route with no method restriction accepts GET only in Flask and every method in Express
  `app.all`; record what the code says.

## 4. Classify the architecture

Decide by what each file does, not by folder names. Evidence is the file or the function.

| Class | How to recognize it | What Phase 3 does |
|---|---|---|
| **Monolith without layers** | Few files (often 1 to 5) mixing routing, SQL and business rules; one file larger than about 300 lines or one class that opens the database, registers routes and applies rules; no folders for models or controllers | Create the whole MVC structure and move code by responsibility |
| **Partially layered** | Folders such as `models/`, `routes/`, `services/`, `utils/` exist, but the route handlers still hold queries, rules or DTO assembly, or the service layer covers only one concern | Keep what is right and move only the misplaced code |
| **Already layered** | Handlers only parse input and call a service or model; business rules live outside the handlers; the database is touched only by the model/repository layer | Report the residual findings; change structure only where a finding asks for it |

Quick tests that separate the classes:

- Does a route handler import the database driver or call the ORM directly? Yes: not layered.
- Does a file mix `route`/`app.get` with SQL strings or `cursor`/`db.run`? Yes: monolith signal.
- Does a `services/` (or equivalent) folder exist and is it used by the handlers for the rules?
  No: it is decoration, count it as partial at best.

Write the classification as one sentence that names the files that prove it (for example
"Monolith: all routing, SQL and rules in `AppManager.js`").

## 5. Boot, port and seed

Find how the application starts, without running it.

| Item | Where to look |
|---|---|
| Boot command | manifest scripts (`"start"` in `package.json`), `README`, `Procfile`, `Makefile`; Python: the `if __name__ == "__main__":` block |
| Port and host | `app.run(`, `app.listen(`, `server.port`, `PORT` env var; note a default value and the bind address |
| Environment variables read | Grep `os.environ`, `os.getenv`, `process.env`, `System.getenv` |
| Debug mode | `debug=True`, `DEBUG = True`, `NODE_ENV` |
| Seed | Grep `INSERT INTO`, `seed`, `fixtures`; a separate script means "run before first boot", seed in the boot code means "seeds on boot" |
| Health or root route | a `GET /` or `GET /health` is the safest boot probe for Phase 3 |

Report what you found; when the project documents a different command than the code shows,
trust the code and mention the difference.

## 6. Count source files and lines

Count only the project's own source code.

- Include the extensions of the detected language(s): `.py`, `.js`, `.ts`, `.java`, `.php`, `.rb`,
  `.go`, `.cs`, `.rs` and similar. Do not count `.json`, `.md`, `.db`, lock files or templates.
- Exclude these folders at any depth: `.claude/`, `.git/`, `node_modules/`, `.venv/`, `venv/`,
  `env/`, `__pycache__/`, `dist/`, `build/`, `target/`, `bin/`, `obj/`, `vendor/`,
  `.idea/`, `.vscode/`, `coverage/`.
- Count lines with a line counter over exactly the listed files (blank lines included), and
  report them as "~N lines of code" rounded to the nearest 10.
- The file count printed in the Phase 1 banner is this same number.
- The `.claude/` exclusion matters: the skill itself lives inside the project and must never be
  audited as if it were project code.

## 7. Domain in one line

Deduce the domain from route paths and table names (for example routes `/produtos`, `/pedidos`
and tables `produtos`, `pedidos` mean an e-commerce API). One line, in the language of the
identifiers, with the main entities in parentheses. Do not invent features that the code does
not have.

## 8. Phase 1 banner format

Print exactly this block, one field per line, in this order, with the values you found:

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <language>
Framework:     <framework + version>
Dependencies:  <short comma-separated list>
Domain:        <domain in one line>
Architecture:  <class + one-sentence justification naming files>
Source files:  <N> files analyzed
DB tables:     <table names, comma-separated>
================================
```

Rules for the values:

- `Dependencies`: at most about eight names, most relevant first.
- `DB tables`: exact names; when there is no database write `none`.
- `Source files`: the count from section 6.
- Do not print secrets, connection strings with passwords or the content of credential files.
- Keep the labels in English and the values faithful to the code.

## 9. Output of Phase 1 for later phases

Besides the banner, keep these notes in the conversation, because Phases 2 and 3 depend on them:

1. The complete endpoint inventory (method, path, handler, file:line).
2. The boot command, port and the safe probe route.
3. The architecture class (decides the Phase 3 plan).
4. The list of source files read in Phase 2 (all of them, none sampled).
