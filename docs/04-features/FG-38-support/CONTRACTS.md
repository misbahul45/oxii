# FG-38 · CONTRACTS

USER membuka tiket sendiri. ADMIN membalas melalui akses terbatas.

API-SUP-001 · `POST /api/v1/support/requests`. Masukan untuk membuka tiket dengan kode insiden mengikuti [alur](USER-FLOWS.md). Kembalikan status `open` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-SUP-001 · `support.open.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event usulan | Status |
|---|---|---|---|
| API-SUP-001 | `POST /api/v1/support/requests` | EVT-SUP-001 | support.open.v1 | IN_REVIEW |
| API-SUP-002 | `POST /api/v1/support/tickets/{ticket_id}/redactions` | EVT-SUP-002 | support.ticket_redacted.v1 | IN_REVIEW |

Rute tercantum dalam OpenAPI. [Bukti D3](../../11-engineering-loop/D3-EVIDENCE.md) memisahkan verifikasi lokal dari penerbitan event eksternal. Request/correlation ID berbeda dari `Idempotency-Key`.

- API-TKT-001 · POST /api/v1/tickets · EVT-TKT-001 · tickets.verified.v1
