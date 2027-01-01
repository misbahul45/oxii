# FG-35 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-NTF-001 · `POST /api/v1/notifications/requests`. Masukan untuk menandai pemberitahuan sebagai dibaca mengikuti [alur](USER-FLOWS.md). Kembalikan status `read` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-NTF-001 · `notifications.read.v1` membawa ID korelasi dan versi tanpa isi sensitif.

`GET /api/v1/notifications` memuat pemberitahuan milik USER dan preferensi kategori. Perubahan menyertakan versi. Pemberitahuan yang telah dibaca tetap tersedia setelah halaman dimuat ulang.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Nama event | Status |
|---|---|---|---|
| API-NTF-001 | `POST /api/v1/notifications/requests` | EVT-NTF-001 | notifications.read.v1 | IN_REVIEW |
| API-NTF-002 | `POST /api/v1/notifications/preferences` | EVT-NTF-002 | notification.preferences_updated.v1 | IN_REVIEW |

OpenAPI mendeskripsikan rute HTTP. Bukti lokal tidak mencakup publikasi event ke layanan eksternal. Request/correlation ID berbeda dari `Idempotency-Key`.
