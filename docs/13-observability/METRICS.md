# Metrik layanan

| Nama | Jenis | Label aman | Tujuan |
|---|---|---|---|
| `http_server_requests_total` | counter | route template, method, status class | traffic dan error |
| `http_server_request_duration_seconds` | histogram | route template, method | p50/p95/p99 latency |
| `db_pool_wait_seconds` | histogram | service, pool name | mendeteksi saturasi pool |
| `db_transaction_failures_total` | counter | transaction kind, reason class | rollback/deadlock |
| `job_state_transitions_total` | counter | job type, from, to | throughput dan failure |
| `job_queue_delay_seconds` | histogram | queue, job type | backlog |
| `agent_runs_total` | counter | agent ID, terminal status | outcome agent |
| `agent_step_duration_seconds` | histogram | agent ID, step ID | latency per node |
| `llm_tokens_total` | counter | provider/model, input/output | biaya/penggunaan |
| `policy_denials_total` | counter | action class, reason class | pola akses ditolak |

Hindari tenant ID, teks prompt, email, product ID, dan correlation ID sebagai label. Agregasi lintas tenant hanya mengikuti keputusan privasi. Setiap alert punya threshold, duration, owner, severity, dan runbook; jangan menciptakan angka SLO tanpa baseline.

[Daftar bagian](README.md)
