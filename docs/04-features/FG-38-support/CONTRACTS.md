# FG-38 · CONTRACTS

USER membuka tiket sendiri. ADMIN membalas melalui akses terbatas.

Usulan API-SUP-001 · `POST /api/v1/support/requests`. Masukan untuk membuka tiket dengan kode insiden mengikuti [alur](USER-FLOWS.md). Kembalikan status `open` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-SUP-001 · `support.open.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-SUP-001 | `POST /api/v1/support/requests` | EVT-SUP-001 | support.open.v1 | PROPOSED |
| API-SUP-002 | `POST /api/v1/support/tickets/{ticket_id}/redactions` | EVT-SUP-002 | support.ticket_redacted.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.

- API-TKT-001 · usulan POST /api/v1/tickets · EVT-TKT-001 · tickets.verified.v1
