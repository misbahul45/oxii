# FG-36 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-SEC-001 · `POST /api/v1/settings-security/requests`. Masukan untuk mencabut izin pemrosesan opsional mengikuti [alur](USER-FLOWS.md). Kembalikan status `revoked` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-SEC-001 · `settings_security.revoked.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-SEC-001 | `POST /api/v1/settings-security/requests` | EVT-SEC-001 | settings_security.revoked.v1 | PROPOSED |
| API-SEC-002 | `POST /api/v1/settings/consent/revoke` | EVT-SEC-002 | privacy.ai_consent_revoked.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
