# FG-24 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-OUT-001 · `POST /api/v1/outcome/requests`. Masukan untuk membandingkan hasil tindakan dengan target mengikuti [alur](USER-FLOWS.md). Kembalikan status `evaluated` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-OUT-001 · `outcome.evaluated.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-OUT-001 | `POST /api/v1/outcome/requests` | EVT-OUT-001 | outcome.evaluated.v1 | PROPOSED |
| API-OUT-002 | `POST /api/v1/outcomes/feedback` | EVT-OUT-002 | outcome.feedback_recorded.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
