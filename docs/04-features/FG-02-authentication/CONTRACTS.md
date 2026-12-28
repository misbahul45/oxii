# FG-02 · CONTRACTS

Usulan API-AUT-001 · `POST /api/v1/authentication/requests`. Masukan untuk mendaftarkan email dan sandi mengikuti [alur](USER-FLOWS.md). Kembalikan status `pending_verification` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-AUT-001 · `authentication.pending_verification.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-AUT-001 | `POST /api/v1/authentication/requests` | EVT-AUT-001 | authentication.pending_verification.v1 | PROPOSED |
| API-AUT-002 | `POST /api/v1/auth/password/reset` | EVT-AUT-002 | auth.password_reset.requested.v1 | PROPOSED |
| API-AUT-003 | `POST /api/v1/auth/email/verify` | EVT-AUT-003 | auth.email_verified.v1 | PROPOSED |
| API-AUT-004 | `POST /api/v1/auth/sessions/revoke` | EVT-AUT-004 | auth.session_revoked.v1 | PROPOSED |
| API-AUT-005 | `POST /api/v1/auth/account/deactivate` | EVT-AUT-005 | auth.account_deactivated.v1 | PROPOSED |
| API-AUT-006 | `POST /api/v1/auth/login` | EVT-AUT-006 | auth.login_recorded.v1 | EXISTING API; PROPOSED EVENT |

API-AUT-006 dan halaman `/login` sudah ada pada baseline repository. Event EVT-AUT-006 masih usulan; implementasi login saat ini mencatat audit login dan tidak mengklaim menerbitkan event tersebut. Kontrak API lain dan event usulan menunggu schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
