# FG-22 · CONTRACTS

USER mengonfirmasi payload sendiri. Risiko tinggi memerlukan autentikasi ulang. Otorisasi independen eksternal tetap wajib.

Usulan API-APR-001 · `POST /api/v1/approval/requests`. Masukan untuk mengonfirmasi atau menolak payload mengikuti [alur](USER-FLOWS.md). Kontrak mengikat permintaan pada identitas USER dari sesi, bisnis yang diresolusi server-side, versi payload, hash integritas, dan versi kebijakan. Kembalikan status keputusan `approved` atau `rejected` dan request ID. Konflik versi menghasilkan 409 dan akses ditolak 403. Kedaluwarsa, pembatalan, dan akun suspended ditolak sebelum efek. EVT-APR-001 · `approval.approved.v1` membawa ID korelasi, identitas USER, dan versi payload tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|---|
| API-APR-001 | `POST /api/v1/approval/requests` | EVT-APR-001 | approval.approved.v1 | PROPOSED |
| API-APR-002 | `POST /api/v1/approvals/{approval_id}/revision` | EVT-APR-002 | approval.revision_requested.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`. Boundary eksekusi memvalidasi ulang identitas USER, status akun, kepemilikan bisnis, kebijakan, versi payload, integritas, dan idempotensi segera sebelum efek eksternal.
