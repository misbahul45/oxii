# Analisis bottleneck

Mulai dari request yang lambat dan trace/correlation ID, lalu bedakan API compute, DB pool wait, lock wait, query time, Redis, queue, worker, dan model inference.

| Gejala | Periksa | Bukti sebelum mengubah |
|---|---|---|
| p95 read tinggi | query plan, index, pool wait, serialization | `EXPLAIN ANALYZE` dengan dataset terukur; query count |
| p95 write tinggi | lock contention, unique index, transaction length | lock wait dan transaction boundaries |
| queue delay meningkat | arrival rate, retries, lease expiry, consumer throughput | enqueue/claim/finish timestamps dan backlog |
| error saat spike | pool saturation, rate limits, memory/CPU | error class dan resource metrics |
| model lambat | provider latency, token count, retrieval time | per-node spans dan cost estimate |
| throughput tinggi tapi data salah | idempotency, duplicate consumer, race conditions | post-run ledger/reservation reconciliation |

Jangan menaikkan pool atau cache size sebelum diketahui resource pembatas. Catat baseline sebelum perubahan dan ulangi workload sama sesudah perubahan.

[Template](REPORT-TEMPLATE.md)
