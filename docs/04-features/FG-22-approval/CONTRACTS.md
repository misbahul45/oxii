# FG-22 · CONTRACTS

USER mengonfirmasi payload sendiri. Risiko tinggi memerlukan autentikasi ulang. Otorisasi independen eksternal tetap wajib.

API-APR-001 · `POST /api/v1/approval/requests`. Masukan untuk mengonfirmasi atau menolak payload mengikuti [alur](USER-FLOWS.md). Kontrak mengikat permintaan pada identitas USER dari sesi, bisnis yang diresolusi server-side, versi payload, hash integritas, dan versi kebijakan. Kembalikan status keputusan `approved` atau `rejected` dan request ID. Konflik versi menghasilkan 409 dan akses ditolak 403. Kedaluwarsa, pembatalan, dan akun suspended ditolak sebelum efek. EVT-APR-001 · `approval.approved.v1` membawa ID korelasi, identitas USER, dan versi payload tanpa isi sensitif.

`GET /api/v1/decisions/proposals` memuat usulan untuk ditinjau. USER mengirim `action_id`, `expected_version`, `reviewed_sha256` dan `decision` melalui rute kanonik atau `POST /api/v1/decisions/requests`. Server mencocokkan hash dengan payload terkini dan memeriksa versi kebijakan. Pengusul tidak dapat menyetujui tindakannya sendiri. Persetujuan berisiko tinggi memerlukan `reauth_token` sekali pakai dari `POST /api/v1/decisions/reauth` yang terikat sesi selama sepuluh menit. Penolakan dan permintaan revisi menyimpan alasan tanpa mengeksekusi usulan.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Nama event | Status |
|---|---|---|---|---|
| API-APR-001 | `POST /api/v1/approval/requests` | EVT-APR-001 | approval.approved.v1 | IN_REVIEW |
| API-APR-002 | `POST /api/v1/approvals/{approval_id}/revision` | EVT-APR-002 | approval.revision_requested.v1 | IN_REVIEW |

OpenAPI mendeskripsikan rute HTTP. Bukti lokal tidak mencakup publikasi event ke layanan eksternal. Request/correlation ID berbeda dari `Idempotency-Key`. Boundary eksekusi memvalidasi ulang identitas USER, status akun, kepemilikan bisnis, kebijakan, versi payload, integritas, dan idempotensi segera sebelum efek eksternal.
