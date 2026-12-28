# Metrik performa

| Metrik | Sumber | Pemisahan wajib |
|---|---|---|
| request duration p50/p95/p99 | k6 | endpoint, method, response class |
| throughput | k6 | iteration per second dan request per second |
| failure rate | k6/API | expected 4xx vs unexpected 5xx/timeouts |
| API acceptance | request/response | tidak digabung dengan async completion |
| queue delay | enqueue timestamp dan claimed timestamp | provider, queue, job type |
| worker duration | job start/end | domain work vs model inference |
| model latency/cost | provider adapter | model, tokens, task class; tanpa prompt mentah |
| DB pool/locks | SQLAlchemy/PostgreSQL | wait, active, timeout, deadlock |
| Redis | Redis metrics | command latency, memory, eviction, connection |
| resource | container metrics | CPU, memory, throttling, restart |
| correctness | query setelah run | ledger, reservations, idempotency, tenant isolation |

Catat waktu mulai/selesai dan label correlation/run yang sama. Rata-rata tidak menggantikan percentile. Laporkan jumlah sampel dan drop rate.

[Template](REPORT-TEMPLATE.md)
