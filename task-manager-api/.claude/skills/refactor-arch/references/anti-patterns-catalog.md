# Anti-Patterns Catalog (Phase 2)

Catalog the audit confronts the source code against. Each entry has an ID, a severity, the
signals that find it, why it matters and the playbook transformation that fixes it.

## How to use this catalog

1. Read every source file of the inventory (do not sample). For each entry, run its detection
   signals and then read the surrounding code to confirm. A grep hit is a lead, not a finding.
2. Report the exact file and line (or range) that you read. Several hits of the same problem
   become one finding listing all the lines.
3. The patterns are POSIX extended regular expressions (`grep -E`). Run them with the vendored
   and generated folders excluded (`.claude`, `.git`, `.venv`, `venv`, `node_modules`,
   `__pycache__`, `dist`, `build`). Example:
   `grep -rnE --include=*.py --exclude-dir=.venv --exclude-dir=.claude '<pattern>' .`
4. Signals marked "Python", "JavaScript/TypeScript", "Java", "PHP", "Ruby", "Go" or "C#" apply to
   that language; for a stack not listed, translate the idea (the "What it is" line) into the
   equivalent construct.
5. Never copy a secret or a personal data value into the report: cite the file:line and mask the
   value.
6. A problem the catalog does not cover but is clear in the code is reported as a normal finding,
   with a severity chosen from the scale below and a justification.

## Severity scale

| Severity | Meaning |
|---|---|
| CRITICAL | Security failure that exposes data or lets an attacker run arbitrary actions (hardcoded credentials, SQL injection, sensitive data exposed), or a total collapse of separation of responsibilities (a God class holding database, rules and routing) |
| HIGH | Strong violation of MVC or SOLID that makes the code hard to maintain and test (business rules inside controllers, mutable global state, missing authentication, weak password handling) |
| MEDIUM | Standardization problems, duplication or moderate performance problems (N+1 queries, swallowed errors, missing transactions, debug mode on) |
| LOW | Readability and cleanliness (magic numbers, cryptic names, print instead of logging, deprecated APIs still working) |

## Index

| ID | Name | Severity | Fix |
|---|---|---|---|
| AP-01 | SQL injection by string concatenation | CRITICAL | PT-01 |
| AP-02 | Hardcoded credentials and secrets | CRITICAL | PT-02 |
| AP-03 | God class or God module | CRITICAL | PT-03 |
| AP-04 | Sensitive data exposed in responses and logs | CRITICAL | PT-04 |
| AP-05 | Weak or reversible password handling | HIGH | PT-05 |
| AP-06 | Missing or forgeable authentication on sensitive routes | HIGH | PT-06 |
| AP-07 | Business logic and data access inside controllers | HIGH | PT-07 |
| AP-08 | Mutable global state and shared connection | HIGH | PT-08 |
| AP-09 | N+1 queries | MEDIUM | PT-09 |
| AP-10 | Callback hell and missing transaction | MEDIUM | PT-10 |
| AP-11 | Debug mode on and bind to all interfaces | MEDIUM | PT-11 |
| AP-12 | Swallowed or generic error handling | MEDIUM | PT-12 |
| AP-13 | Misplaced responsibility between modules | MEDIUM | PT-13 |
| AP-14 | Duplicated validation and embedded lists | LOW | PT-14 |
| AP-15 | Magic numbers | LOW | PT-14 |
| AP-16 | Print or console logging | LOW | PT-15 |
| AP-17 | Cryptic names | LOW | PT-16 |
| AP-18 | Deprecated APIs | LOW | PT-17 |

## AP-01 — SQL injection by string concatenation

**Severity:** CRITICAL

**What it is:** a query built by joining text with request data (concatenation, `%`, `.format`,
f-string, template literal), so input becomes part of the SQL. It also covers an endpoint that
runs SQL sent by the client.

**Detection signals:**
- Python: `execute\(.*(\+|%|\.format\(|f["'])` and `["']\s*\+\s*\w+.*["']\s*\+` on lines with
  `SELECT|INSERT|UPDATE|DELETE`.
- JavaScript/TypeScript: `\.(run|get|all|exec|query)\(.*(\+|\$\{)`; template literal with SQL
  keywords and `\$\{`.
- Java: `(createStatement|executeQuery|createQuery)\(.*\+`.
- PHP: `(query|exec)\(.*\$` with SQL text.
- Any language: SQL keyword and a variable joined on the same line (`(SELECT|INSERT|UPDATE|DELETE)[^;]*["']\s*\+`).
- Endpoint that executes a client-supplied statement: a route whose handler passes
  `request.get_json()[...]`, `req.body.sql` or similar directly to `execute`/`query`.

**Why it matters:** an attacker changes the meaning of the query: logs in without a password,
reads or destroys the whole database. It is the most exploited class of web vulnerability and
breaks LGPD and PCI-DSS obligations.

**Fix:** PT-01

## AP-02 — Hardcoded credentials and secrets

**Severity:** CRITICAL

**What it is:** passwords, API keys, tokens, signing keys or connection strings written in the
source code, so they are versioned and visible to everyone with repository access.

**Detection signals:**
- Case-insensitive, any language:
  `(secret_key|password|passwd|api_key|dbPass|smtp\w*)\w*[]"']*\s*[:=]\s*["'][^"']{6,}["']`
- Provider key prefixes in values: `["'](pk|sk)_(live|test)_\w+`, `AKIA[0-9A-Z]{16}`.
- Connection string with credentials: `://\w+:[^@\s"']+@`.
- Python: `app\.config\[["']SECRET_KEY["']\]\s*=\s*["']`.
- A configuration file or module that is only a dictionary of literals (look at `config`,
  `settings`, `utils` files).

**Why it matters:** anyone who can read the repository owns the credentials; they cannot be
rotated without a code change and a deploy. A leaked live gateway key or database password is
a direct financial and legal incident.

**Fix:** PT-02

## AP-03 — God class or God module

**Severity:** CRITICAL

**What it is:** one class or file that opens the database, creates tables and seeds, registers
routes and applies business rules, so no layer can be tested, changed or replaced alone.

**Detection signals:**
- A single file that matches both a persistence signal and a routing signal:
  persistence `sqlite3|createConnection|new Pool\(|cursor\(\)|db\.(run|get|all)\(|db\.session`
  and routing `app\.(get|post|put|patch|delete)\(|@\w+\.route\(|add_url_rule\(|Router\(\)`.
- Source file with more than about 250 lines, or a class with more than about 8 methods, mixing
  those concerns (`wc -l` over the inventory).
- Class names such as `*Manager`, `*Handler`, `*Helper`, `*Util` that hold SQL and `app.<verb>`.
- A constructor or `init` method that creates tables, inserts seed data and registers routes.

**Why it matters:** every change touches the same file, parallel work conflicts, and nothing can
be unit tested without a real database and HTTP server. It is the opposite of the layer
separation MVC asks for.

**Fix:** PT-03

## AP-04 — Sensitive data exposed in responses and logs

**Severity:** CRITICAL

**What it is:** passwords or hashes serialized in API responses, secrets returned by diagnostic
routes, and card numbers, keys or personal data written to the log.

**Detection signals:**
- Serializer that copies the credential field: `["']?(senha|password|passwd)["']?\s*[:=]\s*(row\[|self\.|user\.)`.
- Diagnostic or health routes that return configuration: `["']secret_key["']`,
  `["']debug["']\s*:`, `jsonify\(.*config`.
- Logging of sensitive values: `console\.log\(.*(card|cc|key|senha|password|token)`,
  `(print|logger\.\w+|logging\.\w+)\(.*(password|senha|token|card|cpf)`.
- `SELECT \*` on a table with credentials returned whole to the caller.

**Why it matters:** a leaked hash or secret turns a read-only bug into an account takeover; a
card number in the log is a PCI-DSS violation and a LGPD incident that spreads to every log
collector.

**Fix:** PT-04

## AP-05 — Weak or reversible password handling

**Severity:** HIGH

**What it is:** passwords stored in plain text, hashed with a fast unsalted algorithm (MD5,
SHA-1), or "hashed" with a reversible encoding such as base64; default passwords when none is
provided. Escalate to CRITICAL in the report when the weak hash is also returned by the API.

**Detection signals:**
- Python: `hashlib\.(md5|sha1)\(`, `\.hexdigest\(\)` over a password, `==\s*\w*senha`,
  `senha\s*=\s*["']` in seed data.
- JavaScript/TypeScript: `createHash\(['"](md5|sha1)`, `btoa\(`, `Buffer\.from\(.*base64`,
  functions named `*Crypto*`, `\|\|\s*["']\d{4,}["']` (default password).
- SQL: `WHERE .*(senha|password)\s*=` (password compared in the query).
- Any language: `(md5|sha1|base64|b64encode)` near `password|senha|pass|pwd`.

**Why it matters:** a database dump gives every password in seconds; users reuse passwords, so
the damage spreads to other systems.

**Fix:** PT-05

## AP-06 — Missing or forgeable authentication on sensitive routes

**Severity:** HIGH

**What it is:** routes that read or destroy sensitive data (admin, reset, reports, delete user)
with no authentication or authorization, or a login that returns a token anyone can build.

**Detection signals:**
- Routes under `/admin`, `/reset`, `/internal`, `/financial`: `route\(["']/admin`,
  `app\.(get|post|delete)\(["']/(api/)?admin`, `add_url_rule\(["']/admin`.
- Destructive verbs with no guard: `DROP TABLE|DELETE FROM \w+\s*["']?\)` inside a handler;
  `methods=\[["']DELETE["']` or `app\.delete\(` with no auth decorator or middleware.
- Fake tokens: `fake-(jwt-)?token`, `["']token["']\s*:\s*["'][^"']*["']\s*\+`.
- Absence check: no match anywhere for `(login_required|jwt_required|verify_jwt|authenticate|passport|authorization|bearer)`
  in a project that has user accounts.

**Why it matters:** an anonymous request can wipe or read the whole system; a predictable token
lets any caller impersonate any user.

**Fix:** PT-06

## AP-07 — Business logic and data access inside controllers

**Severity:** HIGH

**What it is:** route handlers or controllers that run queries, compute rules (totals, late
status, discounts, stock) and assemble response objects, instead of delegating to a model or
service.

**Detection signals:**
- Python: `get_db\(\)|cursor\(\)|db\.session|\.query\.` inside files named `*controller*`,
  `*routes*`, `*views*`, `app.py`.
- JavaScript/TypeScript: `db\.(get|all|run)\(|\.query\(|\.findAll\(|\.find\(` inside route
  handlers or controller files.
- Java: `@(Rest)?Controller` classes with `EntityManager|JdbcTemplate|Repository\.` plus
  arithmetic on domain values.
- Handlers longer than about 40 lines; rules such as `if .* < datetime` or percentage arithmetic
  inside a handler.
- A `services/` folder that exists but is used for one narrow concern (notification, e-mail)
  while the rest of the rules stay in the routes.

**Why it matters:** the rules cannot be reused or tested without HTTP, and the same rule is
copied across handlers and drifts. In a project that is already partially layered this is the
main finding: report which handlers hold rules so the refactor keeps the existing folders.

**Fix:** PT-07

## AP-08 — Mutable global state and shared connection

**Severity:** HIGH

**What it is:** module-level variables that hold state changed by requests (caches, counters,
one shared database connection), so concurrent requests and tests interfere with each other.

**Detection signals:**
- Python: `^[a-z_]+\s*=\s*(None|\{\}|\[\])\s*$` at module level, `\bglobal \w+`,
  `check_same_thread=False`.
- JavaScript/TypeScript: `^(let|var)\s+\w+\s*=\s*(\{\}|\[\]|0)`, `module\.exports\s*=.*\b(cache|count|total)\w*`
  exporting a number by value (the importer never sees updates).
- A function such as `get_db()` that lazily creates and returns one global connection.

**Why it matters:** hidden coupling, race conditions between requests, and state that leaks
between tests; the data cannot be reasoned about locally.

**Fix:** PT-08

## AP-09 — N+1 queries

**Severity:** MEDIUM

**What it is:** a query executed inside a loop over the result of another query, so the number of
round trips grows with the data.

**Detection signals:**
- Python: `grep -nE -A4 '^\s*for .+ in .+:'` and look for `\.execute\(|\.query\.get\(|\.query\.filter|\.get\(` in the next lines;
  `\.query\.get\(` inside a loop over tasks, orders or rows.
- JavaScript/TypeScript: `\.(forEach|map)\(` or `for \(` with `db\.(get|all)\(|\.findOne\(|await .*\.find` inside.
- ORM lazy relationship accessed in a loop (`for x in items: x.owner.name`).
- Nested loops where each level runs a query (a report that goes course, then enrollment, then
  user and payment).

**Why it matters:** latency and database load grow linearly (or worse) with the volume; a list
endpoint that is fast with 10 rows stalls with 10,000.

**Fix:** PT-09

## AP-10 — Callback hell and missing transaction

**Severity:** MEDIUM

**What it is:** deeply nested callbacks with manual counters, and multi-step writes (create
enrollment, then payment, then audit) that are not wrapped in a transaction, so a failure in the
middle leaves inconsistent data. A delete that ignores the callback error or leaves orphan
rows belongs here too.

**Detection signals:**
- JavaScript/TypeScript: `function\s*\(err|\(err\w*(, *\w+)?\)\s*=>` appearing 3 or more times
  nested in one handler; manual counters (`pending--`, `remaining`, `done\+\+`).
- Callback signature that never checks `err`: `\(err\w*(, *\w+)?\)\s*=>\s*\{` with no `if \(err`.
- Python: more than one `commit\(\)` or several `execute` writes in one handler with no
  `BEGIN|rollback|try`; `DELETE FROM` on a parent table with no delete of child rows.
- Absence check: no `BEGIN|COMMIT|ROLLBACK|transaction` in a project that makes multi-step writes.

**Why it matters:** half-finished operations corrupt business data (a payment with no
enrollment), errors disappear silently, and the nesting hides the flow.

**Fix:** PT-10

## AP-11 — Debug mode on and bind to all interfaces

**Severity:** MEDIUM

**What it is:** the application started with debugging enabled and listening on every network
interface; the interactive debugger can execute code remotely.

**Detection signals:**
- Python: `debug\s*=\s*True`, `DEBUG\s*=\s*True`, `["']DEBUG["']\]\s*=\s*True`, `host\s*=\s*["']0\.0\.0\.0["']`.
- JavaScript/TypeScript: `listen\(\s*\w+\s*,\s*["']0\.0\.0\.0["']`, `NODE_ENV\s*=\s*["']development["']` hardcoded.
- Responses that echo the debug flag: `["']debug["']\s*:\s*(True|true)`.

**Why it matters:** the Werkzeug debugger and verbose stack traces give a remote attacker code
execution or a map of the internals.

**Fix:** PT-11

## AP-12 — Swallowed or generic error handling

**Severity:** MEDIUM

**What it is:** `except:` or `except Exception` that hides the cause, empty `catch` blocks,
handlers that return a generic 500 without logging, and error responses in different shapes.

**Detection signals:**
- Python: `except\s*:`, `except Exception( as \w+)?:\s*$` followed by `pass` or a bare
  `return jsonify`; `return .*str\(e\)` exposing internals.
- JavaScript/TypeScript: `catch\s*\(\w*\)\s*\{\s*\}`, `\.catch\(\(\)\s*=>\s*\{\s*\}\)`, callbacks
  that ignore `err`.
- Error responses mixing styles: `send\(["']` next to `json\(\{`, or keys that differ (`erro`,
  `error`, `message`) between routes.
- No central handler: absence of `errorhandler|app\.use\(\(err|ExceptionHandler|@ControllerAdvice`.

**Why it matters:** real failures turn into silent wrong behavior; clients cannot rely on one
error format and the logs have no cause to investigate.

**Fix:** PT-12

## AP-13 — Misplaced responsibility between modules

**Severity:** MEDIUM

**What it is:** code that lives in the wrong module: a resource's routes inside another
resource's blueprint, utilities that do domain work, a model that sends e-mail.

**Detection signals:**
- Route path prefix that does not match the module name: in a file called `*report*`, routes
  such as `route\(["']/categor`; in `*user*`, routes of another entity.
- A routes module that registers more than one resource (compare the first path segment of
  every `route(` in the file).
- Model files that import HTTP, e-mail or framework request objects.

**Why it matters:** low cohesion; a developer cannot predict where a route lives and changes
land in the wrong place.

**Fix:** PT-13

## AP-14 — Duplicated validation and embedded lists

**Severity:** LOW

**What it is:** the same validation or the same list of allowed values (statuses, categories,
types) written again in several handlers, or rebuilt inside the function at each call.

**Detection signals:**
- `in \[["']\w+["'], *["']` (an inline literal list in a membership test) appearing in more than
  one place with the same values.
- The same `if not .*: return .*400` block repeated in sibling handlers; repeated `len\(\w+\)\s*[<>]`
  checks.
- Python: a list literal assigned inside a function body that is not a constant.

**Why it matters:** a rule changes in one place and not in the others; behavior drifts.

**Fix:** PT-14

## AP-15 — Magic numbers

**Severity:** LOW

**What it is:** numeric literals with business meaning (limits, discount tiers, percentages, loop
bounds) written inline with no named constant.

**Detection signals:**
- `[<>]=?\s*[0-9]{3,}` (thresholds), `\*\s*0\.[0-9]+` (percentages), `range\(\s*[0-9]{4,}`,
  `for\s*\(.*<\s*[0-9]{4,}`.
- Tiers written as a chain of `if total > 10000 ... elif total > 5000`.
- Length limits such as `len\(\w+\)\s*>\s*[0-9]{2,}`.

**Why it matters:** the meaning is lost, the same number is edited in several places, and
changing a rule needs a code search.

**Fix:** PT-14

## AP-16 — Print or console logging

**Severity:** LOW

**What it is:** `print` or `console.log` used as the log: no level, no timestamp, no context,
mixed with debug leftovers.

**Detection signals:**
- Python: `^\s*print\(`.
- JavaScript/TypeScript: `console\.(log|error|warn)\(`.
- Java: `System\.(out|err)\.print`.
- PHP: `\b(var_dump|print_r|error_log)\(` used for diagnostics.

**Why it matters:** no way to filter by level or ship logs to a collector, and messages may leak
data that a structured logger would mask.

**Fix:** PT-15

## AP-17 — Cryptic names

**Severity:** LOW

**What it is:** single-letter or abbreviated variables and fields that hide the meaning
(`u`, `e`, `p`, `cid`, `cc`, request fields such as `usr`, `eml`, `c_id`).

**Detection signals:**
- `\b(let|const|var)\s+[a-z]{1,2}\s*=\s*req\.(body|params|query)` and
  `\b(cid|cc|usr|eml|c_id|pwd|qty|tmp|dt|d|x)\b` used as business variables.
- Python: `^\s*[a-z]\s*=\s*(data|dados|request)\b`.
- Obscure field names in the JSON a route reads (read them from the handler, not the grep).

**Why it matters:** readers must reverse engineer the code to understand it; when the cryptic
name is part of the HTTP contract, it also blocks a clearer API (this is a breaking change, so
only rename internal variables and keep the external field names).

**Fix:** PT-16

## AP-18 — Deprecated APIs

**Severity:** LOW

**What it is:** calls to APIs that the library or the language marked as obsolete and that still
work today but will be removed. The audit lists each use with the modern equivalent.

**Detection signals:** the "Detection" column of the table below. For Python also look for
`DeprecationWarning` printed when the code runs (Phase 2 only reads code; never run it).

| Obsolete API | Modern equivalent | Detection (ERE) |
|---|---|---|
| `Model.query.get(id)` (Flask-SQLAlchemy / SQLAlchemy 2.x legacy Query API) | `db.session.get(Model, id)` | `\.query\.get\(` |
| `Model.query.get_or_404(id)` | `db.get_or_404(Model, id)` | `\.query\.get_or_404\(` |
| `datetime.utcnow()` (obsolete since Python 3.12) | `datetime.now(timezone.utc)` | `utcnow\(` |
| `datetime.utcfromtimestamp(ts)` | `datetime.fromtimestamp(ts, timezone.utc)` | `utcfromtimestamp\(` |
| `sqlite3` callback style `db.get(sql, params, (err, row) => ...)`, `db.run(..., callback)`, `db.all(..., callback)` | `async`/`await` over a promise wrapper or a promise-based driver (`sqlite`, `better-sqlite3`) | `\.(get\|run\|all\|each)\(.*,\s*(function\s*)?\(?err` |
| `new Buffer(x)` (Node.js) | `Buffer.from(x)` / `Buffer.alloc(n)` | `new Buffer\(` |
| `request` npm package | built-in `fetch` or `axios` | `require\(['"]request['"]\)` |
| `body-parser` as a separate dependency (Express 4.16 and later) | `express.json()` / `express.urlencoded()` | `require\(['"]body-parser['"]\)` |
| `@app.before_first_request` (removed in Flask 2.3) | app factory initialization or `with app.app_context()` at startup | `before_first_request` |
| `flask.json.JSONEncoder` customization (removed in Flask 2.3) | `app.json` provider (`DefaultJSONProvider`) | `JSONEncoder` |
| `datetime.datetime.utcnow` as a column default | `default=lambda: datetime.now(timezone.utc)` | `default\s*=\s*datetime\.utcnow` |
| `os.popen`, `imp` module, `distutils` (Python) | `subprocess.run`, `importlib`, `setuptools` | `os\.popen\(\|^import imp$\|from distutils` |

**Why it matters:** the code breaks on the next major upgrade of the language or library, and
the warnings pollute the logs today.

**Fix:** PT-17
