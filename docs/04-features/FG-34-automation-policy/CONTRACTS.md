# FG-34 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-POL-001 · `POST /api/v1/automation-policy/requests`. Masukan untuk menetapkan batas persetujuan pengeluaran mengikuti [alur](USER-FLOWS.md). Kembalikan status `active` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-POL-001 · `automation_policy.active.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-POL-001 | `POST /api/v1/automation-policy/requests` | EVT-POL-001 | automation_policy.active.v1 | PROPOSED |
| API-POL-002 | `POST /api/v1/automation/policies/{policy_id}/activate` | EVT-POL-002 | automation.policy_activated.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
