# Registri workload k6

Semua endpoint di tabel ini direncanakan. Jangan menjalankannya sampai feature endpoint tersedia dan link implementasi dicatat. Gunakan auth token sintetis per `USER` atau `ADMIN`. `standard` berarti workload model standar; `contention` berarti fixture memang berbagi objek.

| ID | Objective / feature | Method dan planned path | Profile | Assertion bisnis dan sinyal |
|---|---|---|---|---|
| K6-001 | auth / FG-02 | POST `/api/v1/authentication/requests` | standard | satu hasil pending, tanpa akun ganda |
| K6-002 | business context resolution / FG-04 | GET `/api/v1/business/current` | standard | satu bisnis dari sesi; tanpa selector dan tanpa data silang |
| K6-003 | dashboard / FG-05 | GET `/api/v1/command-center` | standard | periode dan sumber ditampilkan |
| K6-004 | product listing / FG-13 | GET `/api/v1/catalog/products` | standard | hasil tenant saja, pagination stabil |
| K6-005 | product search / FG-13 | GET `/api/v1/catalog/products?query=...` | standard | SKU tepat dan latency p95 |
| K6-006 | order create / FG-10 | POST `/api/v1/orders` | standard | idempotency, harga snapshot, state valid |
| K6-007 | stock reservation / FG-14 | POST `/api/v1/inventory/reservations` | contention | satu pemenang untuk stok 1; tidak negatif |
| K6-008 | payment record / FG-16 | POST `/api/v1/finance/transactions` | standard | referensi mencegah duplikasi ledger |
| K6-009 | customer search / FG-12 | GET `/api/v1/customers?query=...` | standard | hasil scoped dan pagination |
| K6-010 | finance summary / FG-16 | GET `/api/v1/finance/summary` | standard | total rekonsiliasi dengan ledger |
| K6-011 | analytics / FG-17 | GET `/api/v1/analytics/metrics` | standard | metric definition, timezone, window |
| K6-012 | confirmation queue / FG-22 | GET `/api/v1/approvals` | standard | hanya proposal pada bisnis USER yang berhak |
| K6-013 | concurrent confirmations / FG-22 | POST `/api/v1/approvals/{id}/decision` | contention | satu keputusan terminal untuk USER yang sah; stale rejected |
| K6-014 | job submission / FG-23 | POST `/api/v1/jobs` | standard | job and idempotency result consistent |
| K6-015 | job polling / FG-23 | GET `/api/v1/jobs/{id}` | standard | stable state; bounded response |
| K6-016 | workflow events / FG-06 | GET `/api/v1/events` | standard | sequence/cursor valid, no duplicate effects |
| K6-017 | knowledge retrieval / FG-26 | POST `/api/v1/knowledge/search` | standard | tenant filter, citation, active version |
| K6-018 | Copilot acceptance / FG-06 | POST `/api/v1/copilot/requests` | standard | API acceptance separated from LLM completion |
| K6-019 | import submit / FG-32 | POST `/api/v1/imports` | standard | size caps and job accepted once |
| K6-020 | webhook deduplication / FG-31 | POST `/api/v1/webhooks/{provider}` | standard | replay deduped; signature verified |
| K6-021 | single-business isolation / FG-04 | mixed reads across synthetic businesses | standard | zero cross-business exposure |
| K6-022 | job recovery / FG-23 | POST `/api/v1/jobs/{id}/retry` | spike | ownership and retry-safe side effect |
| K6-023 | notification list / FG-35 | GET `/api/v1/notifications` | standard | unread count matches records |
| K6-024 | snapshot retrieval / FG-18 | GET `/api/v1/business-snapshots/{id}` | standard | frozen version and cutoff stable |
| K6-025 | concurrent stock update / FG-14 | POST `/api/v1/inventory/movements` | contention | final balance equals accepted movements |

Paths adalah kandidat spesifikasi, bukan klaim bahwa endpoint tersedia. Ganti path setelah OpenAPI dan API registry disepakati.

[Budget](PERFORMANCE-BUDGETS.md)
