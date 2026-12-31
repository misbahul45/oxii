# Kontrak job

Job memuat `job_id`, `business_id`, `account_id`, `actor_role`, `job_type`, `aggregate_ref`, `idempotency_key`, `correlation_id`, `attempt`, `max_attempts`, `status`, `available_at`, `lease_owner`, `lease_expires_at`, dan timestamps. `tenant_id` boleh dipakai sebagai nama internal untuk `business_id`. Jangan memasukkan credential ke payload.

State minimum: `queued`, `running`, `retry_wait`, `succeeded`, `failed`, `cancelled`, `unknown`. `unknown` menandai provider yang mungkin sudah melakukan efek.

1. API memvalidasi session, role, status akun, dan kepemilikan bisnis sebelum menyimpan job idempoten.
2. Dispatcher mengirim job reference yang ditandatangani melalui provider yang sesuai environment.
3. Receiver memverifikasi signature dan dedupe callback.
4. Worker claim lease dan memvalidasi ulang akun, bisnis, entitlement, kuota, policy, serta approval.
5. Worker menyimpan hasil hanya jika lease token dan owner masih valid.
6. Executor mengulang pemeriksaan segera sebelum efek eksternal. Timeout eksternal menuju rekonsiliasi sebelum retry.
7. Job ADMIN hanya untuk operasi platform. Job ADMIN tidak dapat menjalankan tindakan AI pelanggan.

`POST /api/v1/jobs` dan `GET /api/v1/jobs/{id}` adalah bentuk contract yang direncanakan untuk task job. OpenAPI saat ini tetap menjadi sumber route aktual. Local development menggunakan signed receiver path dengan `local_test`. Production memakai QStash dan tidak menjalankan worker permanen di Vercel. Schema konteks berada di [skema penyedia dua peran](TWO-ROLE-PROVIDER-SCHEMAS.md).

[Daftar bagian](README.md)
