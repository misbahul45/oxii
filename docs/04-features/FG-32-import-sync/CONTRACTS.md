# FG-32 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-SYN-001 · `POST /api/v1/import-sync/requests`. Masukan untuk memeriksa baris impor SKU mengikuti [alur](USER-FLOWS.md). Kembalikan status `validated` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-SYN-001 · `import_sync.validated.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event usulan | Status |
|---|---|---|---|
| API-SYN-001 | `POST /api/v1/import-sync/requests` | EVT-SYN-001 | import_sync.validated.v1 | IN_REVIEW |
| API-SYN-002 | `POST /api/v1/imports/{import_id}/confirm` | EVT-SYN-002 | import.partially_confirmed.v1 | IN_REVIEW |

Rute tercantum dalam OpenAPI. [Bukti D3](../../11-engineering-loop/D3-EVIDENCE.md) memisahkan verifikasi lokal dari penerbitan event eksternal. Request/correlation ID berbeda dari `Idempotency-Key`.
