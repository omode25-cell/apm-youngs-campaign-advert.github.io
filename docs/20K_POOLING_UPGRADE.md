# 20K concurrency readiness: pooling and staging validation

The API uses a bounded `psycopg_pool` per application instance instead of creating a new PostgreSQL connection for every request. It exposes process liveness and database readiness separately and attaches request IDs to responses.

## Capacity planning

The theoretical API-to-database connection ceiling is approximately:

`MAX_INSTANCES × DB_POOL_MAX_SIZE`

Validate this against the database tier, connection proxy/pooler, operational headroom, and measured traffic. Do not increase instance count and per-instance pool size independently.

## Safe validation sequence

1. Use a dedicated staging service and disposable PostgreSQL database.
2. Confirm `/api/v1/health/live` returns 200.
3. Confirm `/api/v1/health/ready` returns 200 only when the database and organiser token are configured.
4. Run backend tests and a low-rate smoke test.
5. Increase Locust users gradually while measuring p95/p99 latency, errors, CPU, memory, instance count, pool waits, and database connections.
6. Run endurance and recovery tests before setting production capacity limits.

Example (staging host only):

```bash
locust -f qa/load/locustfile_20k.py --headless \
  -H "$STAGING_API_URL" -u 20000 -r 250 --run-time 20m \
  --stop-timeout 30 --csv results/oyo-staging-20k
```

The command is a test profile, not evidence that 20,000 users have been supported. A capacity claim requires captured results from the deployed target environment.

Never run this profile against production or a database containing real users. Keep database credentials and organiser tokens in a secrets manager. The Locust profile uses synthetic `.invalid` addresses; feedback writes remain disabled unless `LOAD_TEST_FEEDBACK=1` is explicitly set.
