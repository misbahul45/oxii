# BLOCKERS

Drift OpenAPI `GET /ready` dan kegagalan doctor/infra:up dari container API adalah hasil pemeriksaan terdahulu. Verifikasi kontrak, doctor/infra:up, `bun run check`, `bun run check:ci`, dan E2E lulus setelah stack Docker dibangun ulang. Risiko RLS runtime tetap terbuka karena role produksi dan tenant context belum diverifikasi. Lihat [laporan verifikasi](../15-handoff/VERIFICATION-REPORT.md). Jangan ubah status registry untuk menyamarkan blocker.

[Daftar bagian](README.md)
