# Pemantauan job

Dashboard job menampilkan queued/running/retry_wait/unknown/terminal count, umur tertua, queue delay, duration, retries, lease expiry, provider class, dan state transition. Hindari prompt, payload, dan secret di dashboard.

Alert untuk backlog naik, job melewati deadline, lease berulang habis, unknown menumpuk, outbox tidak terkirim, atau retry melewati batas. Setiap alert mengarah ke correlation ID dan runbook tanpa memberi action replay otomatis.

Operator memeriksa owner/lease dan idempotency state sebelum retry. Jika provider mungkin telah menjalankan aksi, reconcile dulu. Catat keputusan manual sebagai audit evidence.

[Siklus job](../03-architecture/JOB-LIFECYCLE.md)

[Daftar bagian](README.md)
