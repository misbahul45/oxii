# FG-12 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-CUS-001 · `POST /api/v1/customers/requests`. Masukan untuk mencatat nama dan kode pelanggan mengikuti [alur](USER-FLOWS.md). Kembalikan status `active` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-CUS-001 · `customers.active.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-CUS-001 | `POST /api/v1/customers/requests` | EVT-CUS-001 | customers.active.v1 | PROPOSED |
| API-CUS-002 | `POST /api/v1/customers/{customer_id}/contact` | EVT-CUS-002 | customer.contact_updated.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
