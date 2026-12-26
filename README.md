# OrderFlow | Backend, API, SQL & Search Quality Assurance

Independent e-commerce/warehouse fulfillment QA case study. Synthetic records only. Not affiliated with any commercial product.

## What the system does

OrderFlow tracks orders, stock availability and fulfillment. REST mutations validate authorization, inventory, idempotency and allowed status transitions. PostgreSQL is the source of truth; Elasticsearch indexes order summaries and diagnostic logs; Kibana is used to explore those logs. A small operations portal provides search, order details, status transitions and inventory.

```mermaid
flowchart LR
    UI[Operations portal] --> API[REST API]
    API --> DB[(PostgreSQL)]
    API --> ES[(Elasticsearch)]
    ES --> KB[Kibana]
    QA[Python / C# / Postman] --> API
    QA --> DB
    QA --> ES
    QA --> XR[Xray test execution]
    TM[TestMu cloud browsers] --> UI
```

| Artifact | Scope |
|---|---|
| Python automation | 25 API, 20 SQL, 15 search cases (60 core IDs) |
| C# NUnit | 8 backend regression cases |
| Postman/Newman | 29 ordered requests, including setup and search checks |
| SQL | 20 independently specified reconciliation queries with expected scalars |
| Elasticsearch/Kibana | search validation, direct mapping/document/aggregation/log queries |
| Test management | 10 stories, test plan, traceability, 60 Xray cases, 62 TestMu Test Manager rows including 2 UI journeys |
| Defects | 5 seeded defects, reproducible baseline/fixed evidence |
| CI | real-stack GitHub Actions; JUnit, TRX, Newman and logs |
| Cloud | TestMu Selenium script; Xray execution import script; credentials required |

## Run on your Mac — full stack (recommended)

Prerequisites: Docker Desktop with sufficient memory (start with around 5–6 GB available to Docker), internet for images, Git, optional .NET 8 SDK, Node.js, Python 3.11+.

```bash
docker compose --profile kibana up -d --build --wait
curl http://127.0.0.1:8080/health
```

The response must state database=postgresql, search=elasticsearch, defects=[]. App http://127.0.0.1:8080, API docs http://127.0.0.1:8080/docs, Elasticsearch http://127.0.0.1:9200 and Kibana http://127.0.0.1:5601. Kibana may take additional time to become ready. Ports bind to loopback only. Do NOT expose the local insecure training database/search services publicly. Docker images are pinned to a known training setup; update and test before any different deployment.

### Run the backend suites

```bash
docker compose exec -T app python scripts/run_suite.py --out /tmp/orderflow.xml
mkdir -p run-output
docker compose cp app:/tmp/orderflow.xml run-output/orderflow.xml
dotnet test automation/OrderFlow.Tests
npx --yes newman@6.2.1 run postman/OrderFlow.postman_collection.json -e postman/Local.postman_environment.json
```

Run suites sequentially because they reset shared fixtures. The app also resets on startup. All integration tests must run without seeded defects. Import both Postman files, select environment, then run the collection from Setup through the final request. Do not run mutation requests against real systems.

### PostgreSQL practice
```bash
docker compose exec postgres psql -U orderflow -d orderflow
```
Copy individual statements from sql/checks.sql; compare with sql/expected.json. SQL17–SQL20 require the described mutation first, so run their automated tests for isolated execution. Use `SELECT * FROM orders ORDER BY created_at;` to inspect synthetic records. SQL uses parameters in application code and integer cents for totals.

### Elasticsearch/Kibana
See elastic/README.md and elastic/kibana-console.http. Use the real stack for direct Elasticsearch cases ES13–ES15. ES tests cover status/SKU filter, text search, pagination, tenant scope, cancellation synchronization and SQL reconciliation.

## Lightweight local mode (no Docker)

This intentionally uses **SQLite and a memory search substitute**, not PostgreSQL/Elasticsearch. Useful for understanding logic, not evidence of actual Elastic behavior.
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install fastapi==0.115.6 uvicorn==0.34.0
ORDERFLOW_ALLOW_RESET=1 SQLITE_PATH=orderflow.sqlite python -m uvicorn app.main:app --host 127.0.0.1 --port 8080
```
Separate terminal (same directory):
```bash
source .venv/bin/activate
SQLITE_PATH=orderflow.sqlite python scripts/run_suite.py
```

### Demo credentials and fixtures
These are intentional non-secret synthetic tokens; use header Authorization: Bearer demo-admin or demo-customer-101/102/103. OF-1001 pending C-101, OF-1002 shipped C-102, OF-1003 delivered C-101, OF-1004 cancelled C-103, OF-1005 pending C-102. The test reset endpoint requires demo-admin and explicit ORDERFLOW_ALLOW_RESET=1. It destroys and reloads the sandbox records.

## Reproduce seeded defects
See docs/defects.md. Enable one or more D01,D02,D03,D04,D05 by recreating app with:
```bash
ORDERFLOW_DEFECTS=D01 docker compose up -d --force-recreate app
docker compose exec -T app python -m unittest discover -s tests -p test_search.py -k ES10 -v
```
Restore fixed mode:
```bash
ORDERFLOW_DEFECTS= docker compose up -d --force-recreate app
docker compose exec -T app python scripts/run_suite.py
```
Use five separate baseline executions or run selected five focused tests in lightweight mode as documented in evidence/README.md. Defects are intentionally introduced in a training application only.

## Enterprise test management and cloud browser testing
- Jira/Xray: xray/README.md explains story and test import, mapping actual issue keys and submitting real JUnit-derived execution results using the Xray Cloud API. No cloud import is claimed.
- TestMu AI (formerly LambdaTest): testmu/README.md explains Test Manager CSV import and actual Selenium cloud execution through the named local tunnel. Never commit real credentials. Two cloud UI tests are authored but not executed in this environment.
- Gherkin: three design-only feature files; not executable BDD bindings.
- CI: push to a GitHub repository to execute the full stack workflow, inspect artifacts, then optionally import actual results into Xray.

## Evidence and known limits
Actual lightweight run: 60 test methods discovered, **57 passed**, **3 skipped** because they require the dedicated Elasticsearch service. All 5 seeded defect checks failed as expected in baseline and passed in the fixed lightweight run. An independent Node runner also replayed all 29 collection requests against the lightweight HTTP service and executed 60 simple collection assertions with zero failures. That is not a native Newman run. These results do not verify PostgreSQL, Elasticsearch indexing internals, Kibana, .NET, Newman, Xray, TestMu, real browser rendering or cloud CI, since Docker, .NET, Newman and external account credentials were unavailable here. The Docker/full-stack and cloud integrations are prepared for you to run. Do not represent manual cases as executed or cloud results as passed.

This is a small deterministic training application: synthetic static credentials, no real checkout/payment, no asynchronous durable outbox, protected reset endpoint, and intentionally simple synchronous indexing. A database write could commit before a failed indexing operation; admin reindex reconciles it. Production-grade identity, authorization, resilience, security hardening, performance and browser accessibility require further design and testing. Tests are not a production release certification.

Shutdown the disposable environment with `docker compose --profile kibana down -v` (deletes lab volumes).
