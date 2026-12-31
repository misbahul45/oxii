# FG-03 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-ONB-001 · `POST /api/v1/onboarding/requests`. Masukan untuk mengonfirmasi jenis usaha dan target omzet mengikuti [alur](USER-FLOWS.md). Kembalikan status `confirmed` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-ONB-001 · `onboarding.confirmed.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-ONB-001 | `POST /api/v1/onboarding/requests` | EVT-ONB-001 | onboarding.confirmed.v1 | PROPOSED |
| API-ONB-002 | `POST /api/v1/onboarding/profile` | EVT-ONB-002 | onboarding.profile_saved.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
