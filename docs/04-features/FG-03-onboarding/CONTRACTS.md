# FG-03 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-ONB-001 · `POST /api/v1/onboarding/requests`. Masukan untuk mengonfirmasi jenis usaha dan target omzet mengikuti [alur](USER-FLOWS.md). Kembalikan status `confirmed` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-ONB-001 · `onboarding.confirmed.v1` membawa ID korelasi dan versi tanpa isi sensitif.

`GET /api/v1/onboarding/profile` membaca profil milik USER. Simpan draf dengan `POST /api/v1/onboarding/profile` dan konfirmasikan lewat `POST /api/v1/onboarding/requests`. Pemeriksaan versi dan penyimpanan profil memakai bisnis yang sama dengan Bisnis Saya.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Nama event | Status |
|---|---|---|---|
| API-ONB-001 | `POST /api/v1/onboarding/requests` | EVT-ONB-001 | onboarding.confirmed.v1 | IN_REVIEW |
| API-ONB-002 | `POST /api/v1/onboarding/profile` | EVT-ONB-002 | onboarding.profile_saved.v1 | IN_REVIEW |

OpenAPI mendeskripsikan rute HTTP. Bukti lokal tidak mencakup publikasi event ke layanan eksternal. Request/correlation ID berbeda dari `Idempotency-Key`.
