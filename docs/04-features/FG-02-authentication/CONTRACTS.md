# FG-02 · CONTRACTS

Pendaftaran publik selalu USER. ADMIN diprovisikan secara internal.

Registrasi mengikuti [alur pengguna](USER-FLOWS.md). API mengembalikan 202 dengan `pending_verification` untuk alamat baru maupun alamat yang sudah terdaftar. Penggunaan ulang kunci dengan isi berbeda menghasilkan 409.

## Kontrak yang direncanakan

| ID | Operasi | Event ID | Event usulan | Status |
|---|---|---|---|---|
| API-AUT-001 | `POST /api/v1/authentication/requests` | EVT-AUT-001 | authentication.pending_verification.v1 | IMPLEMENTED ON TASK BRANCH; EVENT USULAN |
| API-AUT-002 | `POST /api/v1/auth/password/reset` | EVT-AUT-002 | auth.password_reset.requested.v1 | IMPLEMENTED ON TASK BRANCH; EVENT USULAN |
| API-AUT-003 | `POST /api/v1/auth/email/verify` | EVT-AUT-003 | auth.email_verified.v1 | IMPLEMENTED ON TASK BRANCH; EVENT USULAN |
| API-AUT-004 | `POST /api/v1/auth/sessions/revoke` | EVT-AUT-004 | auth.session_revoked.v1 | IMPLEMENTED ON TASK BRANCH; EVENT USULAN |
| API-AUT-005 | `POST /api/v1/auth/account/deactivate` | EVT-AUT-005 | auth.account_deactivated.v1 | IMPLEMENTED ON TASK BRANCH; EVENT USULAN |
| API-AUT-006 | `POST /api/v1/auth/login` | EVT-AUT-006 | auth.login_recorded.v1 | EXISTING API; PROPOSED EVENT |

"IMPLEMENTED ON TASK BRANCH" berarti endpoint ada di `apps/api` pada working tree `feat/fg02-task-aut-001-authentication` dan belum di-commit. Status registry tetap `PROPOSED` sampai commit, sinkronisasi OpenAPI, dan review selesai. [CONTRACTS registry](../../registry/api-contracts.json) memakai kosakata `PROPOSED` atau `EXISTING`, sehingga perubahan status menunggu keputusan itu.

## Endpoint tambahan di luar registry

Endpoint berikut muncul bersama implementasi branch task dan belum punya ID registry.

| Operasi | Catatan |
|---|---|
| `POST /api/v1/auth/password/reset/confirm` | Menyelesaikan reset dengan token dan sandi baru; menjawab `password_reset`. |
| `GET /api/v1/auth/sessions` | Daftar sesi aktif milik pemanggil dengan penanda sesi saat ini; `Cache-Control: no-store`. |
| `POST /api/v1/auth/logout` | Sudah ada di baseline; mencabut sesi pemanggil dengan alasan `logout`. |
| `POST /internal/auth/deliveries/retry` | Internal; tanda tangan QStash wajib. Mengulang pengiriman yang jatuh tempo dan memangkas record kedaluwarsa. |

Rute BFF pendamping di `apps/web/src/app/bff/auth/`: `register`, `email/verify`, `password/reset`, `password/reset/confirm`, `sessions`, `sessions/revoke`, `account/deactivate`, `login`, `logout`, `me`, `session`. Mutasi registrasi, verifikasi, reset, pencabutan sesi, dan penonaktifan akun memeriksa asal yang sama dan mewajibkan header `Idempotency-Key` berformat UUID.

## Bentuk pesan

Respons sukses memakai `{"data": {...}, "request_id": "..."}`. Error memakai envelope canonical dengan kode stabil, antara lain `INVALID_CREDENTIALS` (401), `INVALID_AUTH_TOKEN`, `RATE_LIMITED` (429), `SESSION_UNAVAILABLE`, `ACCOUNT_OWNERSHIP_CONFLICT` (409), `IDEMPOTENCY_CONFLICT` (409), dan `AUTH_NOT_CONFIGURED` (503). Pada operasi yang mewajibkan `Idempotency-Key`, panjangnya 1 sampai 200 karakter; kunci yang sama dengan isi berbeda ditolak 409.

## Status event

Tidak ada `EVT-AUT-*` yang diterbitkan. Implementasi mencatat audit `auth.registration_requested`, `auth.registration_rejected`, `auth.email_verified`, `auth.password_reset_requested`, `auth.password_reset_completed`, `auth.session_revoked`, `auth.account_deactivated`, plus baseline `auth.login` dan `auth.logout`. Event usulan menunggu keputusan schema; kontrak API lain dan event usulan menunggu schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.

Verifikasi OpenAPI dan [klien hasil generasi](../../../packages/api-client/src/generated/oxii.ts) lulus untuk 20 path di Docker.

- API-IDN-001 · usulan POST /api/v1/identity · EVT-IDN-001 · identity.verified.v1

- API-SES-001 · usulan POST /api/v1/sessions · EVT-SES-001 · sessions.verified.v1

IDN dan SES diterapkan pada registrasi, resolusi sesi dan provisioning internal. Dua rute usulan tersebut belum dipublikasikan. Logout web menghapus kuki lokal dan meminta pencabutan sesi di `POST /api/v1/auth/logout`. Jika API tidak dapat dijangkau, pencabutan server belum terjamin.
