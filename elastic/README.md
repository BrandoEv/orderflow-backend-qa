# Elasticsearch + Kibana investigation

Start `docker compose --profile kibana up -d --build --wait` and open http://127.0.0.1:5601.
Open Dev Tools → Console, execute individual blocks from kibana-console.http. Create a data view for orderflow-logs using @timestamp and one for orderflow-orders using created_at. In Discover, filter logs with KQL `status >= 400`, or `request_id : "paste-id"`.

Reproduce a known 404 via GET /api/orders/OF-9999 with training admin token, copy X-Request-ID from response headers, and search for that ID. Confirm status 404 and WARN. Reset clears order fixtures but preserves diagnostic logs. Preserve your evidence before destroying/recreating the Docker containers.

For D01, enable only that seed defect, cancel OF-1001, compare authoritative order API and SQL to GET orderflow-orders/_doc/OF-1001. The search index remains PENDING. Reindex using the admin repair endpoint and then retest. The normal fixed build synchronously refreshes indexed writes for deterministic testing. No production latency or search ranking claim is made.

Elasticsearch security is disabled only for the loopback-bound Docker lab; do not expose these ports publicly or use real customer records. Full-stack execution requires Docker and image downloads. The lightweight memory search adapter is deliberately NOT Elastic and cannot validate its mapping, analysis or actual indexed logs.
