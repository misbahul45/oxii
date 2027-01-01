# FG-07 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-STR-001 · `POST /api/v1/strategy/requests`. Masukan untuk menentukan target margin dan tenggat mengikuti [alur](USER-FLOWS.md). Kembalikan status `planned` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-STR-001 · `strategy.planned.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event | Status |
|---|---|---|---|
| API-STR-001 | `POST /api/v1/strategy/requests` | EVT-STR-001 | strategy.planned.v1 | IN_REVIEW |
| API-STR-002 | `POST /api/v1/strategy/reviews` | EVT-STR-002 | strategy.progress_reviewed.v1 | IN_REVIEW |

Lihat [bukti implementasi dan batas pengujian](../../11-engineering-loop/D2-EVIDENCE.md). Request/correlation ID berbeda dari `Idempotency-Key`.
