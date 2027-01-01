# FG-24 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-OUT-001 · `POST /api/v1/outcome/requests`. Masukan untuk membandingkan hasil tindakan dengan target mengikuti [alur](USER-FLOWS.md). Kembalikan status `evaluated` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-OUT-001 · `outcome.evaluated.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event | Status |
|---|---|---|---|
| API-OUT-001 | `POST /api/v1/outcome/requests` | EVT-OUT-001 | outcome.evaluated.v1 | IN_REVIEW |
| API-OUT-002 | `POST /api/v1/outcomes/feedback` | EVT-OUT-002 | outcome.feedback_recorded.v1 | IN_REVIEW |

Lihat [bukti implementasi dan batas pengujian](../../11-engineering-loop/D2-EVIDENCE.md). Request/correlation ID berbeda dari `Idempotency-Key`.
