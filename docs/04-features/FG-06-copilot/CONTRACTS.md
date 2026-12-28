# FG-06 · CONTRACTS

Usulan API-COP-001 · `POST /api/v1/copilot/requests`. Masukan untuk menanyakan kebijakan retur mengikuti [alur](USER-FLOWS.md). Kembalikan status `answered` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-COP-001 · `copilot.answered.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-COP-001 | `POST /api/v1/copilot/requests` | EVT-COP-001 | copilot.answered.v1 | PROPOSED |
| API-COP-002 | `POST /api/v1/copilot/answers` | EVT-COP-002 | copilot.answer_provided.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
