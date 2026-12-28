# OUTBOX

`dispatch_outbox` adalah outbox aktif untuk pengiriman job dan tetap menjadi sumber status delivery QStash. Ia mempunyai FK `job_id`, status, jumlah percobaan, payload serta waktu dispatch. Unique/idempotency utama tetap pada job.

`outbox_events` DESIGN_ONLY menjadi batas event domain, bukan pengganti `dispatch_outbox`. Desainnya memakai tenant, aggregate type/id/version, event type, payload terversi, state, attempt count, available_at, lease, published_at dan error code. Unique `(tenant_id, aggregate_type, aggregate_id, event_version)` mencegah event ganda.

Perubahan domain dan insert outbox harus satu commit PostgreSQL. Dispatcher mengklaim batch dengan `FOR UPDATE SKIP LOCKED`, mengirim di luar transaksi, lalu menandai sukses/ulang secara idempotent. Lease dan backoff dibatasi. Payload hanya membawa ID dan snapshot minimum yang aman. Jangan menambah tabel ini sebelum pemilik event, kontrak retry dan consumer deduplication ditentukan.

[Daftar bagian](README.md)
