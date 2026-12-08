# Audit Report Template (Phase 2)

Format of the report printed at the end of Phase 2. Keep the headings, field names and the last
line **literal**: the user and any later tooling look for them exactly as written below.

## Template

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <project folder name>
Stack:   <language + framework>
Files:   <N> analyzed | ~<L> lines of code

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [CRITICAL] <finding title>
File: <path>:<line>  (or <path>:<first>-<last>)
Description: <what the code does wrong, in one or two sentences, masking any secret value>
Impact: <what breaks or leaks because of it>
Recommendation: <the change Phase 3 will make>

### [HIGH] <finding title>
File: <path>:<line>
Description: ...
Impact: ...
Recommendation: ...

(... one block per finding, down to LOW ...)

## Breaking changes proposed
- <change visible to API callers, or "none">

================================
Total: <N> findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

## Rules

1. **Header.** `Project`, `Stack`, and `Files` come from the Phase 1 inventory; the file count and
   the line count are the same numbers printed in the Phase 1 banner.
2. **Summary.** One line, the four severities in this order, each with its count (zero included).
   The counts must add up to the total at the bottom.
3. **Ordering.** Findings go from CRITICAL to HIGH to MEDIUM to LOW. Inside one severity, put the
   one with the largest impact first (data exposure before style).
4. **Exact location.** `File:` always has the path relative to the project root and the line
   number, or the range `first-last`, that you read in the file. Never write a bare file name and
   never guess a line. If the same problem appears in several places, make one finding and list
   them: `File: models.py:28, 47, 63, 88` (or one `File:` line per file).
5. **One finding, one title.** Use the name of the catalog entry (for example "SQL injection by
   string concatenation") for catalog findings. A problem outside the catalog is a normal finding
   with a descriptive title and a severity from the catalog scale, justified in `Description:`.
6. **Deprecated APIs.** Each deprecated API in use becomes part of one finding (LOW) whose
   `Recommendation:` names the modern equivalent from the catalog table.
7. **No secrets or personal data.** Describe the value, never print it: `SECRET_KEY hardcoded
   (value masked)`.
8. **Breaking changes proposed.** List every behavior change that a caller of the API can see
   (a route that will require authentication, a sensitive field that stops being returned, a
   status code that changes). Write `- none` if there is none. The user confirms these together
   with the refactoring.
9. **Last line.** The report always ends with the confirmation question, exactly as in the
   template, and nothing is written to the project before the answer.

## Short example (fictional project)

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: demo-shop
Stack:   Python + Flask
Files:   3 analyzed | ~210 lines of code

## Summary
CRITICAL: 2 | HIGH: 1 | MEDIUM: 1 | LOW: 1

## Findings

### [CRITICAL] SQL injection by string concatenation
File: db.py:14, 22
Description: The product lookup builds the SQL with an f-string around the request parameter.
Impact: Anyone can read or change any table by crafting the parameter.
Recommendation: Use parameterized queries in the model layer.

### [CRITICAL] Hardcoded credentials and secrets
File: app.py:6
Description: SECRET_KEY is a string literal in the source (value masked).
Impact: Anyone with the repository can forge sessions.
Recommendation: Read it from an environment variable in a config module.

### [HIGH] Business logic and data access inside controllers
File: routes.py:30-58
Description: The order route validates stock, computes totals and writes to the database.
Impact: The rules cannot be tested without HTTP and cannot be reused.
Recommendation: Move the rules to a controller and the SQL to a model.

### [MEDIUM] N+1 queries
File: routes.py:61-70
Description: The listing runs one query per order to load its items.
Impact: Response time grows with the number of orders.
Recommendation: Load the items with a single joined query.

### [LOW] Deprecated APIs
File: models.py:9
Description: datetime.utcnow() is obsolete since Python 3.12.
Impact: Warnings today, removal in a future version.
Recommendation: Use datetime.now(timezone.utc).

## Breaking changes proposed
- none

================================
Total: 5 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```
