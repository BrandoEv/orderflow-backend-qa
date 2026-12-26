# API contract and sample synthetic requests

Base http://127.0.0.1:8080. All /api endpoints require Authorization: Bearer demo-admin or a demo-customer token except /health and the UI. Responses include X-Request-ID for diagnostic correlation. FastAPI may return its structured 422 query-validation format for invalid offset/limit; business errors use {"error":"CODE","message":"..."}.

| Method | Endpoint | Success / errors |
|---|---|---|
| GET | /health | 200 backend mode and active seeded defects |
| GET | /api/products | 200 product list |
| GET | /api/orders/{id} | 200 order detail; 404 missing; 403 wrong owner |
| POST | /api/orders | 201 created; 200 identical retry; 400 invalid; 404 unknown SKU; 409 conflict/stock |
| POST | /api/orders/{id}/status | 200 allowed; 400 unknown state; 403 invalid actor; 409 forbidden transition |
| GET | /api/search?status=PENDING&sku=SKU-100&q=headphones&offset=0&limit=20 | 200 total and items; 400 invalid state; 422 invalid pagination |
| POST | /api/admin/reindex | 200 indexed count; 403 nonadmin |
| POST | /api/test/reset | 200 if explicitly enabled and admin; 403 otherwise |

Sample creation:
```json
{"items":[{"sku":"SKU-100","quantity":2},{"sku":"SKU-200","quantity":1}]}
```
Header Idempotency-Key: practice-001. With customer token, customer ID derives from the token; admin must supply customer_id. The total is 2×7999 + 1299 = 17297 cents. The same key plus identical items returns the same order; a modified payload returns 409. Send an order status body such as {"status":"CANCELLED"} to cancel a pending order. This sandbox does not process payments.
