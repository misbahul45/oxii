# FG-20 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-SIG-001 · `POST /api/v1/proactive-intelligence/requests`. Masukan untuk meninjau sinyal penurunan omzet mengikuti [alur](USER-FLOWS.md). Kembalikan status `reviewed` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-SIG-001 · `proactive_intelligence.reviewed.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-SIG-001 | `POST /api/v1/proactive-intelligence/requests` | EVT-SIG-001 | proactive_intelligence.reviewed.v1 | PROPOSED |
| API-SIG-002 | `POST /api/v1/alerts/{alert_id}/acknowledge` | EVT-SIG-002 | intelligence.signal_acknowledged.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
