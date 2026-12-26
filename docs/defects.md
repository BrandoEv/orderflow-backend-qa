# Five seeded training defects

All defects are intentionally seeded in the fictional sandbox. The normal mode is fixed. No real customer data or production system was tested. The before/after evidence is genuine from the lightweight SQLite/memory-search HTTP test execution. Re-run against PostgreSQL and real Elasticsearch before making claims about those services.

| Defect | Test ID | Severity / priority | Steps (fresh seed) | Expected | Actual in baseline | Fix |
|---|---|---|---|---|---|---|
| D01 stale search record | ES10 | High / P0 | Cancel OF-1001; GET detail and query pending/cancelled | Both stores show CANCELLED | Detail CANCELLED; search still PENDING | Index status update after DB commit |
| D02 stock not restored | API17, SQL17 | High / P0 | Cancel OF-1001 as owner; query SKU-100 stock | 19 left from 17+2 | Remains 17 | Restore quantities once in cancellation transaction |
| D03 duplicate retry | API14, SQL18 | High / P0 | POST identical items/key twice | 201 then 200 with same ID; one reservation | Second request creates a second order | Return existing order and reject conflicting content |
| D04 customer isolation | API08 | High / P0 | GET OF-1002 using C-101 demo token | 403 FORBIDDEN | 200 exposes synthetic record | Enforce ownership before returning details |
| D05 invalid transition | API20 | High / P0 | Cancel shipped OF-1002 | 409 INVALID_TRANSITION | 200 CANCELLED | Reject shipped→cancelled transition |

Evidence: evidence/seeded-baseline-results.txt (five expected failing tests); evidence/lightweight-fixed-results.txt (60 discovered, 57 passed, three real-Elastic tests skipped). Each defect case passed in the corrected lightweight run; real PostgreSQL/Elastic retests remain pending. Create Jira bugs with mode, test data, steps, expected/actual, evidence, severity and proposed priority. Attach the actual network details/request ID in a live full-stack run.

## Debugging D01 in a full stack
1. Run fixed or a single D01 baseline using the environment variable, then create a Test Execution.
2. Cancel the seed order in Postman. Confirm status 200 and response request ID.
3. In psql run SELECT id,status FROM orders WHERE id='OF-1001'; it should return CANCELLED.
4. In Kibana Console run GET orderflow-orders/_doc/OF-1001. In D01 the status is still PENDING.
5. Search the request ID in orderflow-logs to correlate the API operation. The log records status, method, path; it does not by itself prove the cause.
6. Inspect the indexing branch, run POST /api/admin/reindex as the synthetic admin, compare results, then restore fixed mode and run ES10 again.
