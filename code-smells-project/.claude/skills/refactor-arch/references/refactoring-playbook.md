# Refactoring Playbook (Phase 3)

Transformations that fix the findings of the audit. Each entry names the anti-pattern it
resolves, shows the code before and after, the steps and the traps. All examples are
illustrative and use fictitious data.

## How to use this playbook

1. For every finding of the confirmed report, find the `PT-NN` that the catalog lists in its
   `**Fix:**` line and apply it.
2. Apply in the order: configuration and secrets, data access, models, controllers, routes,
   error handling, deprecated APIs.
3. After each transformation keep the application bootable and the HTTP contract unchanged
   (see `mvc-guidelines.md`).
4. The examples use Python and JavaScript; for another language apply the same idea with the
   equivalent construct.
5. A secret in an **After** block is always read from the environment, never written in code.

## PT-01 — Parameterize every query

**Resolves:** AP-01

**Before**
```python
cur.execute("SELECT * FROM users WHERE email = '" + email + "'")
```

**After**
```python
cur.execute("SELECT * FROM users WHERE email = ?", (email,))
```

**Steps**
1. List every place that builds SQL with concatenation, f-string, `format` or template literal.
2. Replace each input by a placeholder (`?`, `%s` or `:name`, as the driver requires) and pass the
   values separately.
3. For `LIKE`, put the wildcards in the value (`f"%{term}%"`), not in the SQL text.
4. Table and column names cannot be placeholders: validate them against a fixed allow-list.

**Pitfalls**
- A single-value tuple needs the trailing comma.
- Do not "sanitize" with manual escaping; it is not equivalent.

## PT-02 — Move secrets and settings to the environment

**Resolves:** AP-02

**Before**
```javascript
const config = { dbPassword: 'example-password', apiKey: 'example-key', port: 3000 };
```

**After**
```javascript
// src/config/index.js
function required(name) {
  const value = process.env[name];
  if (!value) throw new Error(`Missing required environment variable: ${name}`);
  return value;
}

module.exports = {
  dbPassword: required('DB_PASSWORD'),
  apiKey: required('PAYMENT_API_KEY'),
  port: Number(process.env.PORT) || 3000,
};
```

**Steps**
1. Create the config module and read each value from the environment.
2. Give a default only to non-secret settings (port, host); a secret with no value must make the
   application fail fast with a clear message at boot.
3. Create `.env.example` with the variable names and placeholder values.
4. Make sure `.env` is in `.gitignore`.
5. A password that the seed creates for a user is a secret too: read it from an environment
   variable (for example `SEED_USER_PASSWORD`); without it, generate a random one and never print
   it. Never keep the old literal, and validate with a fictitious value.

**Pitfalls**
- Do not copy the old value into the example file or into the default.
- A secret already committed is compromised: tell the user to rotate it.

## PT-03 — Split the God class or module

**Resolves:** AP-03

**Before**
```javascript
class OrderManager {
  initDb() { /* tables and seeds */ }
  setupRoutes(app) { app.post('/checkout', (req, res) => { /* rules + SQL */ }); }
}
```

**After**
```javascript
// src/app.js composes; each piece lives in its own layer
const express = require('express');
const checkoutRoutes = require('./routes/checkout');

function createApp(db) {
  const app = express();
  app.use(express.json());
  app.use('/api', checkoutRoutes(db));
  return app;
}
module.exports = createApp;
```

**Steps**
1. List the responsibilities of the class (database init, seed, routes, rules, formatting).
2. Move each group to its layer: config/database, models, services, controllers, routes.
3. Leave the entry point only creating and wiring.
4. Move one responsibility at a time and boot after each.

**Pitfalls**
- Moving methods without splitting them only renames the problem.
- Keep the seeds working: they are part of the observable behavior.

## PT-04 — Stop exposing sensitive data

**Resolves:** AP-04

**Before**
```python
return jsonify({"id": u["id"], "email": u["email"], "password": u["password"]})
```

**After**
```python
def to_public(user):
    return {"id": user["id"], "email": user["email"]}

return jsonify(to_public(user))
```

**Steps**
1. Find the responses and log lines that carry password, hash, token, card or document number.
2. Create one serializer per entity that lists the public fields explicitly.
3. In logs, record identifiers only, or mask the value (last digits).
4. Removing a field the clients may use is a breaking change: list it in the report and apply
   only if the user confirmed it.

**Pitfalls**
- A deny-list ("remove password") breaks when a field is added; prefer the allow-list.

## PT-05 — Hash passwords with a salted algorithm

**Resolves:** AP-05

**Before**
```python
stored = hashlib.md5(password.encode()).hexdigest()
```

**After**
```python
from werkzeug.security import generate_password_hash, check_password_hash

stored = generate_password_hash(password)
ok = check_password_hash(stored, candidate)
```

**Steps**
1. Replace the weak hash or the plain text by a salted, slow algorithm (bcrypt, scrypt, argon2
   or the framework helper).
2. Verify with the library function, never by comparing strings.
3. Migrate existing rows: on a successful login with the legacy format, rehash and save; or
   reset the passwords and tell the user.

**Pitfalls**
- Changing the algorithm without a migration locks every existing user out.
- Seeds that hold plain passwords must hash them at insert time; the seed password itself
  follows PT-02, step 5.

## PT-06 — Protect sensitive routes with real authentication

**Resolves:** AP-06

**Before**
```javascript
app.delete('/users/:id', (req, res) => {
  if (req.headers['x-admin'] === 'true') { /* deletes */ }
});
```

**After**
```javascript
// src/middlewares/auth.js
function requireAdmin(req, res, next) {
  const user = verifyToken(req.headers.authorization);
  if (!user || user.role !== 'admin') return res.status(403).json({ error: 'forbidden' });
  req.user = user;
  next();
}

router.delete('/users/:id', requireAdmin, userController.remove);
```

**Steps**
1. List the routes that change data or return sensitive data.
2. Write one middleware (or decorator) that verifies a signed credential and the role; the
   signing key comes from the environment.
3. Apply it on the route registration, not inside each handler.

**Pitfalls**
- Never trust a header, a query value or a body field that the caller can write.
- Adding authentication where the original had none changes the contract: propose it as a
  breaking change and apply it only if confirmed.

## PT-07 — Move rules and data access out of controllers

**Resolves:** AP-07

**Before**
```python
@bp.route("/tasks", methods=["POST"])
def create_task():
    data = request.get_json()
    if len(data["title"]) < 3:
        return jsonify({"error": "title too short"}), 400
    db.session.add(Task(title=data["title"]))
    db.session.commit()
    return jsonify({"ok": True}), 201
```

**After**
```python
# services/task_service.py
def create_task(data):
    if len(data["title"]) < 3:
        raise ValidationError("title too short")
    task = Task(title=data["title"])
    db.session.add(task)
    db.session.commit()
    return task

# controllers/task_controller.py
def create():
    task_service.create_task(request.get_json())
    return jsonify({"ok": True}), 201
```

**Steps**
1. Mark in the handler what is input parsing, what is rule, what is data access, what is response.
2. Move rule and data access to the service or model; keep parse and response in the controller.
3. Signal rule failures with a domain error that the central handler translates to the same
   status and message as before.

**Pitfalls**
- Keep the exact error messages and status codes of the original.
- Do not let the service import `request` or `jsonify`.

## PT-08 — Replace mutable global state with injected dependencies

**Resolves:** AP-08

**Before**
```python
db_connection = None

def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("app.db", check_same_thread=False)
    return db_connection
```

**After**
```python
# database.py
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()
```

**Steps**
1. Find module-level variables that are written at runtime (connections, caches, counters).
2. Give the connection a per-request or per-app lifecycle and close it in a teardown hook.
3. Pass collaborators as arguments or build them in the composition root.

**Pitfalls**
- A global read-only constant is fine; only mutable shared state is the problem.
- In-memory databases exist per connection: keep the single connection created in the config
  layer, or the data disappears.

## PT-09 — Remove N+1 queries

**Resolves:** AP-09

**Before**
```python
orders = Order.query.all()
for order in orders:
    order.items = Item.query.filter_by(order_id=order.id).all()
```

**After**
```python
from sqlalchemy import select
from sqlalchemy.orm import selectinload

orders = db.session.scalars(
    select(Order).options(selectinload(Order.items))
).all()
```

**Steps**
1. Find queries inside loops.
2. Load the related rows with one join, one `IN` query or the ORM eager loading option.
3. Group the rows in memory by the parent key when using raw SQL.

**Pitfalls**
- Keep the order and the shape of the response identical.
- An `IN` list can be very long; chunk it if the driver has a limit.

## PT-10 — Wrap multi-step writes in a transaction

**Resolves:** AP-10

**Before**
```python
def create_order(conn, user_id, product_ids):
    cur = conn.execute("INSERT INTO orders (user_id) VALUES (?)", (user_id,))
    conn.commit()
    for product_id in product_ids:
        conn.execute("INSERT INTO order_items (order_id, product_id) VALUES (?, ?)",
                     (cur.lastrowid, product_id))
        conn.commit()
```

```javascript
db.run('INSERT INTO orders ...', [id], function (err) {
  db.run('UPDATE stock ...', [qty], function (err2) {
    db.run('INSERT INTO payments ...', [id], function (err3) { res.json({ ok: true }); });
  });
});
```

**After**
```python
def create_order(conn, user_id, product_ids):
    with conn:  # sqlite3: commits when the block ends, rolls back on an exception
        cur = conn.execute("INSERT INTO orders (user_id) VALUES (?)", (user_id,))
        for product_id in product_ids:
            conn.execute("INSERT INTO order_items (order_id, product_id) VALUES (?, ?)",
                         (cur.lastrowid, product_id))
    return cur.lastrowid
```

```javascript
async function checkout(db, input) {
  await run(db, 'BEGIN');
  try {
    const order = await run(db, 'INSERT INTO orders ...', [input.userId]);
    await run(db, 'UPDATE stock ...', [input.qty]);
    await run(db, 'INSERT INTO payments ...', [order.lastID]);
    await run(db, 'COMMIT');
    return order.lastID;
  } catch (err) {
    await run(db, 'ROLLBACK');
    throw err;
  }
}
```

**Steps**
1. List the writes that must succeed or fail together.
2. Python: put them in one `with conn:` block (sqlite3) or in one session transaction
   (`db.session.begin()`, or a single `commit()` with `rollback()` on error) and remove the
   intermediate `commit()` calls.
3. JavaScript with a callback driver: wrap the API in promises (a small `run`/`get`/`all` helper
   or a promise driver), flatten the nesting with `await` (this also resolves the AP-18 finding
   of the same handler) and put the writes between `BEGIN` and `COMMIT`; roll back on error.

**Pitfalls**
- Do not forget `ROLLBACK` in the failure path.
- Parallel `await` calls on one connection can interleave inside the transaction; keep them
  sequential.
- Do not change what a delete does to the children (cascade, orphans): data integrity is a
  business rule (`mvc-guidelines.md`, section 11); the transaction only makes the existing steps
  atomic.

## PT-11 — Turn off debug and bind safely

**Resolves:** AP-11, AP-22

**Before**
```python
app.run(host="0.0.0.0", port=5000, debug=True)
```

```javascript
app.listen(port, () => logger.info('listening'));  // no host: every interface
```

**After**
```python
app.run(
    host=settings.HOST,          # default 127.0.0.1
    port=settings.PORT,
    debug=settings.DEBUG,        # default False, read from FLASK_DEBUG
)
```

```javascript
// src/config/index.js: host: process.env.HOST || '127.0.0.1', port: Number(process.env.PORT) || 3000
app.listen(config.port, config.host, () => logger.info('listening'));
```

**Steps**
1. Read host, port and debug from the config; the defaults are the safe ones (loopback, no debug).
2. In Node.js pass the host to `listen`: without it the server binds every interface.
3. Document the variables in `.env.example`.
4. For validation, boot without the reloader so there is one process to stop.

**Pitfalls**
- Debug mode exposes an interactive console; never leave it on by default.
- If the original really needs to listen on all interfaces (a container), make it an explicit
  setting (`HOST=0.0.0.0`), not a literal.

## PT-12 — Handle errors in one central place

**Resolves:** AP-12

**Before**
```javascript
try {
  doWork();
} catch (e) {
  res.status(500).json({ error: e.message });
}
```

**After**
```javascript
// src/middlewares/errorHandler.js
const logger = require('../config/logger');

function errorHandler(err, req, res, next) {
  const status = err.status || 500;
  if (status === 500) logger.error(err);
  res.status(status).json({ error: status === 500 ? 'internal error' : err.message });
}

// app.js: registered after the routers
app.use(errorHandler);
```

**Steps**
1. Create domain error classes with a status (validation 400, not found 404, conflict 409).
2. Let services throw them and let controllers forward unexpected errors to the handler
   (in Express use `next(err)`; in Flask use `@app.errorhandler`).
3. Remove empty `except`/`catch` blocks and bare `except:`; log, translate or rethrow.
4. Keep the original JSON shape of the error.

**Pitfalls**
- Do not return the stack trace or the raw exception text to the client.
- In Express 4, an `async` handler needs a wrapper that forwards rejections to `next`.

## PT-13 — Put each responsibility in its own module

**Resolves:** AP-13

**Before**
```python
# models/task.py
class Task(db.Model):
    def send_overdue_email(self):
        smtplib.SMTP("smtp.example.com").sendmail(...)
```

**After**
```python
# services/notification_service.py
def send_overdue_email(task):
    smtp = smtplib.SMTP(settings.SMTP_HOST)
    smtp.sendmail(...)
```

**Steps**
1. Find code in a module that does not belong to its layer (models sending email, utils
   querying the database, routes formatting reports).
2. Move it to the layer that owns that responsibility and import it from there.
3. Check that the dependency direction still follows the rules of `mvc-guidelines.md`.

**Pitfalls**
- Moving a function can create a circular import; the fix is to move it further down, not to
  import lazily inside a function.

## PT-14 — Centralize validation and replace magic numbers

**Resolves:** AP-14, AP-15

**Before**
```python
if status not in ["pending", "doing", "done"]:
    return jsonify({"error": "invalid status"}), 400
...
if len(password) < 8 or price > 99999:
    ...
```

**After**
```python
# config.py or constants.py
VALID_STATUSES = ("pending", "doing", "done")
MIN_PASSWORD_LENGTH = 8
MAX_PRICE = 99999

# utils/validators.py
def validate_status(status):
    if status not in VALID_STATUSES:
        raise ValidationError("invalid status")
```

**Steps**
1. Collect every copy of the same check and every list of allowed values.
2. Define named constants in one module and one validator function per rule.
3. Replace each copy by a call to the validator; replace each literal by its constant name.

**Pitfalls**
- Copies that differ slightly are different rules in practice: keep the behavior of each
  endpoint, or record the difference in the report.
- Not every number is magic: `0`, `1` and an obvious index can stay.

## PT-15 — Replace print and console logging with a logger

**Resolves:** AP-16

**Before**
```python
print("user logged in:", user["email"], user["password"])
```

**After**
```python
import logging
logger = logging.getLogger(__name__)

logger.info("user logged in: id=%s", user["id"])
```

**Steps**
1. Configure the logger once in the composition root (level from the environment).
2. Replace each `print` or `console.log` by a logger call with the right level.
3. Log identifiers, never secrets or personal data.

**Pitfalls**
- Do not change a `print` that is the output of a command-line tool; only diagnostic output.
- Use lazy formatting (`%s` arguments) instead of string concatenation.

## PT-16 — Rename cryptic identifiers

**Resolves:** AP-17

**Before**
```javascript
function p(d, u) { const t = d.filter(x => x.s === 1); return t.length * u; }
```

**After**
```javascript
function calculateActiveTotal(items, unitPrice) {
  const activeItems = items.filter((item) => item.status === ACTIVE_STATUS);
  return activeItems.length * unitPrice;
}
```

**Steps**
1. Rename only names that block understanding: functions, parameters, important variables.
2. Use the project language conventions (snake_case for Python, camelCase for JavaScript).
3. Rename with the editor/search across all references and boot afterwards.

**Pitfalls**
- Never rename a JSON key, a route parameter or a database column: they are the HTTP or data
  contract.

## PT-17 — Replace deprecated APIs

**Resolves:** AP-18

**Before**
```python
user = User.query.get(user_id)
created = datetime.utcnow()
```

**After**
```python
from datetime import datetime, timezone

user = db.session.get(User, user_id)
created = datetime.now(timezone.utc)
```

**Steps**
1. Use the table of AP-18 in the catalog to list each obsolete call and its replacement.
2. Replace them one kind at a time and boot after each.
3. For the callback style database API, apply PT-10.

**Pitfalls**
- `datetime.now(timezone.utc)` returns an aware datetime; comparing it with a naive one raises
  an error, so convert both sides or store aware values consistently.
- `db.session.get` returns `None` when missing, where `get_or_404` aborted: keep the 404 in
  the controller.

## PT-18 — Validate input at the boundary

**Resolves:** AP-19

**Before**
```python
def create_product():
    data = request.get_json()
    if data["price"] < 0:          # "10" (a string) raises TypeError: 500
        return jsonify({"error": "invalid price"}), 400
```

```javascript
app.post('/api/checkout', (req, res) => {
  const card = req.body.card;
  if (!card) return res.status(400).send('Bad Request');
  const approved = card.startsWith('4');   // a number in "card" throws: 500
});
```

**After**
```python
# validators.py
def require_number(data, field):
    value = data.get(field) if isinstance(data, dict) else None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{field} must be a number")
    return value

# controllers/product_controller.py
def create_product():
    price = require_number(request.get_json(silent=True), "price")
    if price < 0:
        raise ValidationError("invalid price")
```

```javascript
// src/validators/common.js
function requireString(body, field) {
  const value = body ? body[field] : undefined;
  if (typeof value !== 'string' || value.trim() === '') {
    throw new ValidationError(`${field} must be a non-empty string`);
  }
  return value;
}

// src/controllers/checkoutController.js
const card = requireString(req.body, 'card');
```

**Steps**
1. For each handler, list the fields it reads and what the code does with each one (compare,
   convert, measure, call a method).
2. Check type and shape before use, in the controller or in a validator it calls; reuse the
   schema library the project already has (marshmallow, pydantic, joi, zod), otherwise write
   small functions.
3. Answer invalid input with the same 400 status and error format the API already uses for its
   own validations (the central handler of PT-12 translates `ValidationError`).
4. A request that answered 500 and now answers 400 is a breaking change: list it in the report
   and apply it only when confirmed.

**Pitfalls**
- Check the type only; do not reject values the original accepted.
- In Python `bool` is a subclass of `int`: exclude it from number checks.

## PT-19 — Restrict CORS origins through configuration

**Resolves:** AP-20

**Before**
```python
CORS(app)
```

```javascript
app.use(cors());
```

**After**
```python
# config.py: "*" when the variable is missing keeps the original behavior
_origins = os.environ.get("CORS_ORIGINS", "*")
CORS_ORIGINS = "*" if _origins == "*" else [o.strip() for o in _origins.split(",")]

# app.py
CORS(app, origins=settings.CORS_ORIGINS)
```

```javascript
// src/config/index.js: '*' when the variable is missing keeps the original behavior
const origins = process.env.CORS_ORIGINS || '*';
const corsOrigins = origins === '*' ? '*' : origins.split(',').map((o) => o.trim());

// src/app.js
app.use(cors({ origin: config.corsOrigins }));
```

**Steps**
1. Read the allowed origins from an environment variable (for example `CORS_ORIGINS`, comma
   separated) and document it in `.env.example`.
2. Keep the original behavior as the default; restricting it is a breaking change that needs
   the user's confirmation.
3. Never allow credentials together with any origin: when credentials are needed, require an
   explicit list.

**Pitfalls**
- Some CORS libraries do not treat a `*` inside a list as a wildcard: pass the string itself.
- Restricting origins breaks browser clients served from other hosts; servers calling the API
  are not affected.

## PT-20 — Remove unused imports and dead code

**Resolves:** AP-21

**Before**
```python
import os, sys, json
from utils.helpers import format_date

def summary(tasks):
    return {"total": len(tasks)}

def old_summary(tasks):        # no caller in the project
    return {"count": len(tasks)}
```

```javascript
const fs = require('fs');
const { formatDate } = require('./utils');

function total(items) { return items.length; }
function oldTotal(items) { return items.reduce((n) => n + 1, 0); }  // no caller
module.exports = { total };
```

**After**
```python
def summary(tasks):
    return {"total": len(tasks)}
```

```javascript
function total(items) { return items.length; }
module.exports = { total };
```

**Steps**
1. Confirm each name with the count test of AP-21 (`grep -cw`) and each dead function with a
   search over the whole project.
2. Remove it, or start using it when the report said so (a helper that duplicates a rule the
   service now owns).
3. Boot after the removal: a missing import fails at start or at the first call.

**Pitfalls**
- An import kept for its side effect (it registers models, routes or a plugin) is not unused.
- Names used by reference (`getattr`, string-based routing, exports used by scripts or tests)
  look dead to the count test; search the whole project before removing.
