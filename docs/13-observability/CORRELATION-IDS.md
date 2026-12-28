# ID korelasi

| ID | Siklus hidup | Pembawa |
|---|---|---|
| `request_id` | satu request HTTP | web, API response/log |
| `correlation_id` | satu journey atau business operation | API, event, job, agent run, audit |
| `causation_id` | event/request yang memicu event/job berikutnya | outbox dan worker |
| `job_id` | satu pekerjaan durable | dispatch, receiver, polling, audit |
| `agent_run_id` | satu workflow AI | checkpoint, tool event, response, eval |
| `idempotency_key` | satu command mutasi dari caller | API, database uniqueness, executor |

Terima correlation ID dari client hanya setelah validasi format dan batas panjang. Server membuat request ID baru bila header hilang atau invalid. Propagasikan konteks ke event/job, tetapi jangan menaruh data pribadi di dalam ID. ID korelasi tidak boleh menjadi bukti otorisasi.

[Daftar bagian](README.md)
