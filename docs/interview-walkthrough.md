# Interview walkthrough

1. Show architecture: REST API, PostgreSQL source of truth, search projection in Elasticsearch and structured request logs in Kibana.
2. Run three calls in Postman: create order, retry identical key, cancel pending seed order. Explain 201 vs 200 vs 409.
3. Run SQL09 (inventory conservation), SQL18 (duplicate replay), SQL06 (order totals). Demonstrate JOIN, GROUP BY, COALESCE and aggregates.
4. Enable D01 only. Reproduce with request ID; inspect SQL status and Elasticsearch document; log and retest defect.
5. Show test plan, 60 mapped core IDs, Xray CSV and execution import. Only claim cloud execution after your own tenant is populated.
6. On GitHub Actions, show actual full-stack execution and test report. On TestMu, show real session evidence after account setup.

Suggested pitch after practicing: “I built a QA lab for order fulfillment, using API contracts, relational reconciliation and search-index consistency as test oracles. I prepared 60 core scenarios tied to user stories, deliberately reproduced five sandbox defects, and ran independent automated checks. I can explain how a cancellation can update the authoritative database but leave stale search results, and how to isolate that failure using SQL, Elastic and request logs.”

State the environment honestly: the initial verified runs used SQLite and an in-memory search adapter; actual PostgreSQL, Elasticsearch, Kibana, Xray and TestMu require completing the integration steps.
