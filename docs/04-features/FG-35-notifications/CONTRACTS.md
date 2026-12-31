# FG-35 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-NTF-001 · `POST /api/v1/notifications/requests`. Masukan untuk menandai pemberitahuan sebagai dibaca mengikuti [alur](USER-FLOWS.md). Kembalikan status `read` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-NTF-001 · `notifications.read.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-NTF-001 | `POST /api/v1/notifications/requests` | EVT-NTF-001 | notifications.read.v1 | PROPOSED |
| API-NTF-002 | `POST /api/v1/notifications/preferences` | EVT-NTF-002 | notification.preferences_updated.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
