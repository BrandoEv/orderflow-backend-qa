# Actual execution evidence

Initial lightweight run: SQLite file database + memory search adapter and real REST HTTP requests. No Elastic substitute is claimed to be Elasticsearch.

- lightweight-fixed-results.txt: 60 discovered, 57 passed, 3 skipped (ES13, ES14, ES15 require actual Elastic).
- seeded-baseline-results.txt: five intentionally failing focused defect checks.
- lightweight-junit.xml: generated actual lightweight execution report for practice/test management only; excludes real Elastic tests as skipped.
- postman-independent-replay.txt: 29 HTTP requests and 60 simple collection assertions, executed independently in Node against the lightweight service. Not a native Newman run.
- execution-matrix.csv: statuses by core test ID. Manual and hosted testing remain unexecuted.

To reproduce baseline in lightweight mode, start the app with ORDERFLOW_DEFECTS=D01,D02,D03,D04,D05 and ORDERFLOW_ALLOW_RESET=1 on port 8081, then:
```bash
BASE_URL=http://127.0.0.1:8081 PYTHONPATH=tests:. python -m unittest -v test_search.Search.test_ES10_cancel_sync_D01 test_api.API.test_API17_cancel_restocks_D02 test_api.API.test_API14_idempotent_replay_D03 test_api.API.test_API08_customer_isolation_D04 test_api.API.test_API20_cancel_shipped_D05
```
These five tests should fail. Stop baseline, start fixed mode, then rerun all 60. Do not upload an expected baseline failure as a passing result.

Full PostgreSQL, Elasticsearch/Kibana, C# NUnit, Postman/Newman, Xray and TestMu must be verified on Docker/CI and the actual SaaS accounts. No unrun cloud test reports are included.
