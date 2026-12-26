# OrderFlow quality plan

## Objective
Validate a fictional e-commerce fulfillment product from request to relational state and searchable index. The database is authoritative; Elasticsearch is a searchable projection. QA prioritizes correct inventory and data access over visual decoration.

## Scope
25 API methods (including HTTP authorization, negative/boundary, idempotency, state transitions and concurrent submission), 20 SQL reconciliation methods, 15 search cases (including 3 direct ES/diagnostic checks), 2 cloud UI journeys. C# NUnit and Postman overlap core IDs rather than inflate coverage. No real payments or customer information, production security certification, large-scale load claim, or production deployment.

| Risk | Priority | Test strategy |
|---|---|---|
| Incorrect or duplicated inventory | P0 | Compare stock before/after, SQL conservation, request replay, concurrency |
| Incorrect search projection | P0 | Compare authoritative database and ES results, lifecycle transition, reindex |
| Cross-customer data leakage | P0 | Token validation and owner checks, search scoping |
| Incorrect lifecycle | P0 | State transition matrix and forbidden actions |
| API contract failures | P1 | JSON error codes, HTTP status, body and request ID |
| Browser usability | P1 | TestMu cloud session, keyboard/manual responsive exploration |

### State transition matrix
PENDING→SHIPPED (admin), PENDING→CANCELLED (owner/admin), SHIPPED→DELIVERED (admin). Identical state is idempotent for authorized actor. Other transitions are rejected with 409. Quantity integer 1–100; inventory must stay nonnegative and conserve initial stock minus noncancelled reservations. Totals use integer cents.

## Entry and exit
- Ready: synthetic dataset, explicit contract and acceptance criteria, stable test IDs, correct stack reported by /health, access credentials set outside source, repeatable reset.
- Done: all P0 and P1 checks pass on real full stack, defects retested, CI artifacts reviewed, Xray requirement coverage verified, cloud sessions and manual accessibility evidence collected. Do not equate lightweight passes with full acceptance.
- Smoke: API01, API03, API09, ES01. Regression: all 60 core checks, 8 additional C# cases, 29 sequenced Postman requests. Cloud: two Selenium scenarios across selected browser/OS configurations, subject to account availability.

## Exploratory charter
20 minutes: rapid search/filter changes, role switching, cancelled order consistency, keyboard-only interaction, mobile table overflow, and API failure recovery with network tools. Capture environment, build, test ID, request IDs, observed data and screenshots; record only actual results.

## Agile workflow
Refinement: clarify idempotency and whether cancelling a shipped order is allowed. Define Done as verifiable API→SQL→index consistency. Story mapping in docs/traceability.csv. Daily update: passed, failed, blocker, risk. Use Jira for defects and Xray for test executions; TestMu Test Manager can serve as practice/test run tracking. Do not duplicate reported pass counts.
