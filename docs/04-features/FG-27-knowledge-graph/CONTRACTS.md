# FG-27 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-KGR-001 · `POST /api/v1/knowledge-graph/requests`. Masukan untuk menautkan produk ke sumber pengetahuan mengikuti [alur](USER-FLOWS.md). Kembalikan status `verified` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-KGR-001 · `knowledge_graph.verified.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-KGR-001 | `POST /api/v1/knowledge-graph/requests` | EVT-KGR-001 | knowledge_graph.verified.v1 | PROPOSED |
| API-KGR-002 | `POST /api/v1/knowledge-graph/entities/resolve` | EVT-KGR-002 | knowledge_graph.entity_resolved.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
