# MVC Architecture Guidelines (Phase 3)

Target architecture of the refactoring. It is technology-agnostic; section 8 and 9 give the
concrete layout for Python/Flask and Node/Express. Read it before moving any code.

## 1. Core Principles

### 1.1 Separation of responsibilities
- Each layer has one reason to change: the Model owns data and business rules, the View/Routes
  own the HTTP surface, the Controller coordinates, the configuration owns settings.
- Dependencies point in one direction only (section 7). A lower layer never imports a higher one.
- The entry point only composes the pieces; it holds no rule, no SQL and no route body.

### 1.2 Behavior first
- The refactoring changes structure, not behavior: same routes, same methods, same response
  format (section 11).
- Move code in small steps and keep the application bootable between steps.

## 2. Layers at a glance

| Layer | Owns | Must not contain |
|---|---|---|
| Config | settings read from the environment, constants | business rules, SQL |
| Model | entities, data access, business rules (services/domain) | HTTP objects (request, response, status codes) |
| Controller | request parsing, calling models, choosing the status code, building the response | SQL, business rules, formatting of persisted data |
| View/Routes | URL to controller mapping, HTTP method, serialization shape | logic, data access |
| Middleware / error handler | cross-cutting concerns: authentication, logging, error translation | business rules |
| Composition root | creating the app and wiring the layers | everything else |

## 3. Model

### 3.1 Responsibilities
- Define the entities and every read and write of the database, always with parameterized
  queries or the ORM.
- Hold the business rules (price and stock checks, totals, status transitions) in model methods
  or in a services/domain module the controllers call. A rule written once is tested once.
- Return plain data (objects, dictionaries, lists) and raise domain errors; never return an HTTP
  response.

### 3.2 Good and bad

```python
# Good: the rule lives in the model layer, the controller only calls it
def create_order(user_id, items):
    total = sum(item.price * item.quantity for item in items)
    if total <= 0:
        raise ValidationError("order total must be positive")
    return order_repository.insert(user_id, items, total)
```

```python
# Bad: the rule and the SQL live in the route function
@app.route("/orders", methods=["POST"])
def create_order():
    data = request.get_json()
    total = 0
    for item in data["items"]:
        total += item["price"] * item["quantity"]
    cursor.execute("INSERT INTO orders VALUES (" + str(total) + ")")
```

### 3.3 Services
- Use a service when a rule spans several models (checkout touches orders, stock and payment).
- A service receives its collaborators (connection, gateway) instead of creating them, so a test
  can replace them.

## 4. View / Routes

### 4.1 Responsibilities
- Map each URL and HTTP method to a controller function and nothing else. For Flask this is a
  blueprint, for Express a router.
- Keep the original paths and methods; group them by resource.

### 4.2 Good and bad

```javascript
// Good: the router only maps
router.get('/users/:id', userController.getById);
router.post('/users', userController.create);
```

```javascript
// Bad: the route body queries the database and decides the rules
app.get('/users/:id', (req, res) => {
  db.get('SELECT * FROM users WHERE id = ' + req.params.id, (err, row) => {
    res.json(row.active ? row : { error: 'inactive' });
  });
});
```

## 5. Controller

### 5.1 Responsibilities
- Read and validate the input (body, query, path), call the model or service, translate the
  result or the domain error into the HTTP status and the JSON shape the API already had.
- Keep each handler short: parse, call, respond. Validation shared by several handlers lives in
  one helper or validator, not copied.

### 5.2 Good and bad

```python
# Good
def get_product(product_id):
    product = product_service.get(product_id)
    if product is None:
        return jsonify({"error": "not found"}), 404
    return jsonify(product), 200
```

```python
# Bad: raw SQL, business rule and print in the handler
def get_product(product_id):
    cur.execute("SELECT * FROM products WHERE id = " + str(product_id))
    print("buscando produto")
    row = cur.fetchone()
    return jsonify({"price": row[2] * 1.1})
```

## 6. Configuration, middleware and error handling

### 6.1 Configuration
- One config module reads every setting (port, debug flag, database path, secret keys, external
  keys) from environment variables. Only non-secret settings (port, host, database path) get a
  development default; a secret has no default, and a missing one must fail the boot with a clear
  message.
- A `.env.example` lists the variable names with placeholder values, never a real secret.
- No other module reads the environment directly; they import the config.

### 6.2 Middleware
- Authentication, request logging and CORS live in middleware or decorators applied by the routes,
  not inside each handler.

### 6.3 Central error handler
- Register one error handler that turns domain errors and unexpected exceptions into the
  response format the API already uses. Unexpected errors are logged with the logging facility
  and answered with a generic message; the stack trace never reaches the client.

## 7. Dependency rules

```
routes -> controllers -> services/models -> database
   \          \               \
    +----------+---------------+--> config
```

1. Routes import controllers only.
2. Controllers import models/services and the error classes; never the database driver.
3. Models/services import config and the database layer; never controllers or HTTP objects.
4. Config imports nothing from the project.
5. No circular imports; a cycle means a responsibility sits in the wrong layer.

## 8. Target structure: Python / Flask

```
app.py                  entry point: calls create_app() and runs the server
config.py               Settings read from the environment
database.py             connection or session factory
models/                 entities and data access (one module per resource)
services/               business rules that span models
controllers/            one module per resource, no SQL
routes/                 one blueprint per resource, registered in create_app()
middlewares/            authentication, error handler
utils/                  small pure helpers (validators, formatters)
```

- `create_app(config=None)` builds the Flask app, loads the config, initializes the database,
  registers the blueprints and the error handlers, and returns the app.
- The `if __name__ == "__main__"` block reads host, port and debug from the config.

## 9. Target structure: Node.js / Express

```
src/
  config/        settings from process.env, database bootstrap
  models/        entities and data access
  services/      business rules that span models (optional folder)
  controllers/   one file per resource
  routes/        one router per resource
  middlewares/   authentication, error handler
  app.js         creates and wires the Express app (no listen)
server.js        or index.js: requires app and calls listen
```

- `app.js` registers `express.json()`, the routers and the error-handling middleware last.
- The database is opened once in `config` and handed to the models; a model never opens its
  own connection.

## 10. Adapting a project that is already partly layered

1. Inventory what already exists: if a folder or file already has the right responsibility, keep
   it and its name.
2. Move only the logic that leaked: business rules from routes into services/models, queries
   from controllers into models, constants into config.
3. Complete the missing layer (often controllers or the central error handler) instead of
   rebuilding the ones that work.
4. Do not rename or reorganize working modules for taste; every move must resolve a finding of
   the audit report.

## 11. HTTP contract and breaking changes

- Same paths, same methods, same status codes and the same JSON keys as the original
  application, validated against the baseline taken before the refactoring.
- A change of behavior is allowed only when the audit report listed it as a proposed breaking
  change and the user confirmed it (for example, removing a password field from a response).
  Record each applied one in the final summary.
- Fixing a security flaw never justifies silently changing a success response.
- Data integrity (orphan rows, missing cascade on delete) is a business rule: the report records
  the risk, and the refactoring does not change what a delete does to the related rows. Wrapping
  the existing writes in a transaction is structure and is allowed.

## 12. Golden Rules

1. The entry point composes; it never holds a rule, a query or a route body.
2. A controller never writes SQL and a model never touches the request or the response.
3. Every query is parameterized; no string concatenation of input into SQL.
4. Every secret and every environment-dependent setting comes from the environment.
5. Business rules exist in one place and are called from there.
6. Errors are handled in one central place and answered in the original format.
7. Never expose a password, a hash or a token in a response or a log.
8. The HTTP contract of the original application stays intact.
9. Keep the application bootable after each step.
10. Do not move code that the audit did not flag.

## 13. Pre-Refactor Checklist

- [ ] Audit report confirmed by the user.
- [ ] Baseline of the original application recorded (status and JSON keys per safe endpoint).
- [ ] Each finding assigned to a transformation of the playbook.
- [ ] Target structure chosen (section 8 or 9) and adapted to what already exists (section 10).
- [ ] Environment variables listed and the `.env.example` planned.

## 14. Validation Checklist

- [ ] The application boots without errors and the port answers.
- [ ] Every endpoint of the baseline answers with the same status and the same JSON keys.
- [ ] No controller or route contains SQL or a business rule.
- [ ] No model imports an HTTP object.
- [ ] No hardcoded secret remains (search the source for the patterns of the catalog).
- [ ] The process was stopped and the port is free.
- [ ] Applied breaking changes, if any, are listed in the final summary.
