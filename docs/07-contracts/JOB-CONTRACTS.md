# Kontrak job

Job memuat `job_id`, `tenant_id`, `job_type`, `aggregate_ref`, `idempotency_key`, `correlation_id`, `attempt`, `max_attempts`, `status`, `available_at`, `lease_owner`, `lease_expires_at`, dan timestamps. Jangan memasukkan credential ke payload.

State minimum: `queued`, `running`, `retry_wait`, `succeeded`, `failed`, `cancelled`, `unknown`. `unknown` menandai provider yang mungkin sudah melakukan efek.

1. API memvalidasi actor/tenant dan menyimpan job idempoten.
2. Dispatcher mengirim job reference yang ditandatangani melalui provider yang sesuai environment.
3. Receiver memverifikasi signature dan dedupe callback.
4. Worker claim lease, validasi policy/approval lagi, lalu kerja tanpa transaksi DB panjang.
5. Worker menyimpan hasil hanya jika lease token dan owner masih valid.
6. Timeout eksternal menuju reconciliation sebelum retry.

`POST /api/v1/jobs` dan `GET /api/v1/jobs/{id}` adalah bentuk contract yang direncanakan untuk task job; OpenAPI saat ini tetap menjadi sumber route aktual. Local development menggunakan signed receiver path dengan `local_test`; production memakai QStash dan tidak menjalankan worker permanen di Vercel.

[Daftar bagian](README.md)
