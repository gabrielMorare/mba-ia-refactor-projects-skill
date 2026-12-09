# Anti-Patterns Catalog (Phase 2)

Catalog the audit confronts the source code against. Each entry has an ID, a severity, the
signals that find it, why it matters and the playbook transformation that fixes it.

## How to use this catalog

1. Read every source file of the inventory (do not sample). For each entry, run its detection
   signals and then read the surrounding code to confirm. A grep hit is a lead, not a finding.
2. Report the exact file and line (or range) that you read. Several hits of the same problem
   become one finding listing all the lines.
3. The patterns are POSIX extended regular expressions with the GNU extensions `\w`, `\s` and
   `\b`; they run as written in GNU `grep -E` and in ripgrep (the Grep tool). Digits are always
   `[0-9]` (the Perl digit shorthand is not ERE), with no backreference or lookaround, and a
   pattern never sits in a Markdown table cell: every `|` in a pattern is alternation. Run them
   with the vendored and generated folders excluded (`.claude`, `.git`, `.venv`, `venv`, `node_modules`,
   `__pycache__`, `dist`, `build`). Example:
   `grep -rnE --include=*.py --exclude-dir=.venv --exclude-dir=.claude '<pattern>' .`
4. Signals marked "Python", "JavaScript/TypeScript", "Java", "PHP", "Ruby", "Go" or "C#" apply to
   that language; for a stack not listed, translate the idea (the "What it is" line) into the
   equivalent construct.
5. Never copy a secret or a personal data value into the report: cite the file:line and mask the
   value.
6. A problem the catalog does not cover but is clear in the code is reported as a normal finding,
   with a severity chosen from the scale below and a justification.
7. One problem, one finding: the same problem is reported once, under the most specific entry;
   a line appears in two findings only when each describes a different problem. The callback style of a database driver (nested callbacks, manual
   counters) is AP-18; a multi-step write that is not atomic is AP-10, cited with the lines of
   the writes only.

## Severity scale

| Severity | Meaning |
|---|---|
| CRITICAL | Security failure that exposes data or lets an attacker run arbitrary actions (hardcoded credentials, SQL injection, sensitive data exposed), or a total collapse of separation of responsibilities (a God class holding database, rules and routing) |
| HIGH | Strong violation of MVC or SOLID that makes the code hard to maintain and test (business rules inside controllers, mutable global state, missing authentication, weak password handling) |
| MEDIUM | Standardization problems, duplication or moderate performance problems (N+1 queries, swallowed errors, missing transactions, debug mode on, missing input validation) |
| LOW | Readability and cleanliness (magic numbers, cryptic names, print instead of logging, deprecated APIs still working, permissive CORS, unused imports, bind to all interfaces) |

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
| AP-10 | Multi-step writes without a transaction | MEDIUM | PT-10 |
| AP-11 | Debug mode enabled | MEDIUM | PT-11 |
| AP-12 | Swallowed or generic error handling | MEDIUM | PT-12 |
| AP-13 | Misplaced responsibility between modules | MEDIUM | PT-13 |
| AP-14 | Duplicated validation and embedded lists | LOW | PT-14 |
| AP-15 | Magic numbers | LOW | PT-14 |
| AP-16 | Print or console logging | LOW | PT-15 |
| AP-17 | Cryptic names | LOW | PT-16 |
| AP-18 | Deprecated APIs | LOW | PT-17 |
| AP-19 | Missing input validation | MEDIUM | PT-18 |
| AP-20 | Permissive CORS | LOW | PT-19 |
| AP-21 | Unused imports and dead code | LOW | PT-20 |
| AP-22 | Server bound to all interfaces | LOW | PT-11 |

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
  `(secret_key|\w*pass\w*|api_key|smtp\w*)\w*[]"']*\s*[:=]\s*["'][^"']{6,}["']`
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
  functions named `*Crypto*`, `[|]{2}\s*["'][0-9]{4,}["']` (default password).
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

## AP-10 — Multi-step writes without a transaction

**Severity:** MEDIUM

**What it is:** multi-step writes (create enrollment, then payment, then audit) that are not
wrapped in a transaction, so a failure in the middle leaves inconsistent data. A delete of a
parent row that leaves orphan child rows belongs here too. The nesting of driver callbacks is
not this entry: it is AP-18 (one line, one finding), and here only the lines of the writes are
cited.

**Detection signals:**
- Python: more than one `commit\(\)` or several `execute` writes in one handler with no
  `BEGIN|rollback|try`; `DELETE FROM` on a parent table with no delete of child rows.
- JavaScript/TypeScript: several `INSERT|UPDATE|DELETE` statements run by one handler with no
  `BEGIN|transaction`; a parent deleted with no handling of its children.
- Absence check: no `BEGIN|COMMIT|ROLLBACK|transaction` in a project that makes multi-step writes.
- ORM warning, before reporting orphans: read the mapping with
  `relationship\(|backref|cascade|on_delete|onDelete|orphanRemoval`. In SQLAlchemy, a
  `relationship`/`backref` without cascade already sets the children's foreign key to NULL when
  the parent is deleted through the session; `cascade="all, delete-orphan"` deletes the
  children. Django `on_delete`, Sequelize `onDelete` and JPA `orphanRemoval` declare the same
  choice. Report orphans only when the mapping does not handle them.

**Why it matters:** half-finished operations corrupt business data (a payment with no
enrollment) and orphan rows point to records that no longer exist. Data integrity (orphans,
missing cascade) is a business rule: the report records the risk, and Phase 3 does not change
what a delete does to the children; wrapping the writes in a transaction is allowed.

**Fix:** PT-10

## AP-11 — Debug mode enabled

**Severity:** MEDIUM

**What it is:** the application starts with debugging enabled (framework debug flag, development
environment hardcoded); the interactive debugger can execute code remotely. Report it only when
debug is really on; the bind address is a separate entry, AP-22.

**Detection signals:**
- Python: `debug\s*=\s*True`, `DEBUG\s*=\s*True`, `["']DEBUG["']\]\s*=\s*True`.
- JavaScript/TypeScript: `NODE_ENV\s*=\s*["']development["']` hardcoded.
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
work today but will be removed. The audit lists each use with the modern equivalent. The
callback style of the Node.js `sqlite3` driver belongs here: the nested callbacks and manual
counters (`pending--`, `remaining`, `done\+\+`) of a handler, the "callback hell", are reported
once in this entry and not again in AP-10.

**Detection signals:** the patterns in the list below the table, one per obsolete API. For Python
also look for `DeprecationWarning` printed when the code runs (Phase 2 only reads code; never run
it).

| Obsolete API | Modern equivalent |
|---|---|
| `Model.query.get(id)` (Flask-SQLAlchemy / SQLAlchemy 2.x legacy Query API) | `db.session.get(Model, id)` |
| `Model.query.get_or_404(id)` | `db.get_or_404(Model, id)` |
| `datetime.utcnow()` (obsolete since Python 3.12) | `datetime.now(timezone.utc)` |
| `datetime.utcfromtimestamp(ts)` | `datetime.fromtimestamp(ts, timezone.utc)` |
| `sqlite3` callback style `db.get(sql, params, (err, row) => ...)`, `db.run(..., callback)`, `db.all(..., callback)` | `async`/`await` over a promise wrapper or a promise-based driver (`sqlite`, `better-sqlite3`) |
| `new Buffer(x)` (Node.js) | `Buffer.from(x)` / `Buffer.alloc(n)` |
| `request` npm package | built-in `fetch` or `axios` |
| `body-parser` as a separate dependency (Express 4.16 and later) | `express.json()` / `express.urlencoded()` |
| `@app.before_first_request` (removed in Flask 2.3) | app factory initialization or `with app.app_context()` at startup |
| `flask.json.JSONEncoder` customization (removed in Flask 2.3) | `app.json` provider (`DefaultJSONProvider`) |
| `datetime.datetime.utcnow` as a column default | `default=lambda: datetime.now(timezone.utc)` |
| `os.popen`, `imp` module, `distutils` (Python) | `subprocess.run`, `importlib`, `setuptools` |

Patterns (ERE), in the order of the table:
- `Model.query.get`: `\.query\.get\(`
- `Model.query.get_or_404`: `\.query\.get_or_404\(`
- `datetime.utcnow`: `utcnow\(`
- `datetime.utcfromtimestamp`: `utcfromtimestamp\(`
- `sqlite3` callback style: `\.(get|run|all|each)\(.*,\s*(function\s*)?\(?err`
- `new Buffer`: `new Buffer\(`
- `request` package: `require\(['"]request['"]\)`
- `body-parser`: `require\(['"]body-parser['"]\)`
- `before_first_request`: `before_first_request`
- `JSONEncoder`: `JSONEncoder`
- `utcnow` as a column default: `default\s*=\s*datetime\.utcnow`
- `os.popen`, `imp`, `distutils`: `os\.popen\(|^import imp$|from distutils`

**Why it matters:** the code breaks on the next major upgrade of the language or library, and
the warnings pollute the logs today.

**Fix:** PT-17

## AP-19 — Missing input validation

**Severity:** MEDIUM

**What it is:** request data used with no check of type or shape: a number arrives as a string,
the body is not JSON, a field is missing, and the code compares, converts or measures it anyway,
so a common malformed request becomes a 500 instead of a 400. A presence check (`if not x`) is
not a type check. Escalate to HIGH in the report when the untyped input crashes the process (an
exception thrown inside a callback with no handler takes the server down for every client).

**Detection signals:**
- Python: `=\s*request\.(get_json\(\)|json)\s*$` (body read with no schema),
  `\b(int|float)\(\s*[a-z_]+\s*\)` (conversion with no `try`),
  `\blen\(\s*[a-z_]+\s*\)\s*[<>]` (length of a value whose type was not checked).
- JavaScript/TypeScript: `=\s*req\.(body|query|params)\.\w+` (field read straight from the
  request), `if\s*\(\s*!\w+\s*[|]{2}` (checks presence only), and string methods called on
  request data: `\.(startsWith|endsWith|trim|toLowerCase|toUpperCase|split)\(|Buffer\.from\(\s*\w+\s*\)`.
- Absence check: no match for `isinstance\(|typeof |Schema\(|\.load\(|validate|joi|zod|yup|express-validator|celebrate`
  in the handlers or in a validation layer they call.
- Read the handler to confirm: a hit is a finding only when the value reaches a comparison, a
  conversion or a method call with no type check before it.

**Why it matters:** a typo in a client turns into a server error, the logs fill with stack
traces, and in a callback-based server one bad request can stop the service for everyone.

**Fix:** PT-18

## AP-20 — Permissive CORS

**Severity:** LOW

**What it is:** Cross-Origin Resource Sharing opened to every origin with no configuration, so
any website can call the API from a user's browser and the allowed origins cannot change per
environment. Escalate to MEDIUM in the report when the same setup also allows credentials
(cookies or authorization headers) for any origin.

**Detection signals:**
- Python: `CORS\(\s*app\s*\)`, `origins\s*=\s*["']\*["']`.
- JavaScript/TypeScript: `cors\(\s*\)`, `origin\s*:\s*(["']\*["']|true)`.
- Any language: `Access-Control-Allow-Origin["']?\s*[:,]\s*["']\*`.
- Escalation: `supports_credentials\s*=\s*True|credentials\s*:\s*true` in the same setup.

**Why it matters:** the allowed origins are a deployment decision that the code hardwires; with
credentials, a malicious page can call the API as the logged-in user.

**Fix:** PT-19

## AP-21 — Unused imports and dead code

**Severity:** LOW

**What it is:** imports that nothing in the file uses and functions or methods that nothing
calls; they mislead the reader about the dependencies and hide which code is alive.

**Detection signals:**
- Python: `^import \w+(\s*,\s*\w+)+` (several modules in one line, a hint), then, for every name
  bound by an `import` or `from ... import` line, `grep -cw '<name>' <file>` equal to 1 means
  only the import line mentions it (unused).
- JavaScript/TypeScript: `require\(['"][^'"]+['"]\)` and `^import .* from`, with the same count
  test on the bound name.
- Dead code: `def (\w+)\(` (Python) or `function (\w+)\(` (JavaScript/TypeScript) whose
  `grep -rnw '<name>' .` (vendored folders excluded) finds only the definition.
- Pitfall: an import kept for its side effect (it registers models, routes or a plugin) is not
  unused; read what the module does on import before reporting it.

**Why it matters:** the reader cannot tell the real dependencies, dead helpers drift from the
live rules, and unused modules still load at boot.

**Fix:** PT-20

## AP-22 — Server bound to all interfaces

**Severity:** LOW

**What it is:** the bind address written in the code as every network interface (`0.0.0.0`, or
a Node.js `listen` with no host, which also means every interface), so a development process is
reachable from the whole network and the address cannot change per environment. It is reported
apart from AP-11: that entry is the debugger, this one is the address.

**Detection signals:**
- Python: `host\s*=\s*["']0\.0\.0\.0["']`.
- JavaScript/TypeScript: `\.listen\(\s*[A-Za-z_][A-Za-z0-9_.]*\s*(\)|,\s*(\(|function|async))`
  (port only, no host) and `\.listen\([^)]*["']0\.0\.0\.0["']`.

**Why it matters:** a local service is exposed to the network by default; containers do need
every interface, so the fix moves the address to configuration instead of forbidding it.

**Fix:** PT-11
