# Indeks OXII

## Prioritas SaaS dua peran

Ikuti [alokasi aktif](10-project-management/MASTER-TASK-ALLOCATION.md) dan [papan proyek](10-project-management/PROJECT-BOARD.md). D1 menyiapkan identitas, bisnis dan konfirmasi USER. D3 menyiapkan langganan dan ADMIN. D2 menangani operasi bisnis. PM memvalidasi konteks agen lalu mengintegrasikan fitur AI setelah kontrak tersedia. Pensiunkan pemilihan workspace dan kolaborasi tim.

## Riwayat sebelum migrasi


## Jalur dokumen

| Topik | Sumber |
|---|---|
| Discovery dan baseline | [00-discovery](00-discovery/README.md) |
| Produk dan kebutuhan | [01-product](01-product/README.md) |
| Domain dan aturan | [02-domain](02-domain/README.md) |
| Arsitektur | [03-architecture](03-architecture/README.md) |
| Spesifikasi fitur | [04-features](04-features/README.md) dan [FEATURE-MAP](FEATURE-MAP.md) |
| Alur pengguna | [05-userflows](05-userflows/README.md) |
| Database | [06-database](06-database/README.md) |
| Kontrak API/event | [07-contracts](07-contracts/README.md) |
| Test plan | [08-testing](08-testing/README.md) |
| Implementasi bertahap | [09-implementation](09-implementation/README.md) |
| Project governance | [10-project-management](10-project-management/README.md) |
| Loop engineering dan konteks | [11-engineering-loop](11-engineering-loop/README.md) |
| Security | [12-security](12-security/README.md) |
| Observability | [13-observability](13-observability/README.md) |
| Architecture decisions | [14-decisions](14-decisions/README.md) |
| Handoff dan bukti | [15-handoff](15-handoff/README.md), [laporan akhir](15-handoff/FINAL-REPORT.md) |

## Cari menurut jenis

Registry JSON adalah indeks canonical yang bisa dicari menurut ID, owner, status, domain dan dependency. Jangan menyalin hitungannya ke indeks ini.

| Objek | Registry |
|---|---|
| Fitur dan capability | [features](registry/features.json), [capabilities](registry/capabilities.json) |
| Requirement dan cerita | [requirements](registry/requirements.json), [user-stories](registry/user-stories.json) |
| Alur dan halaman | [user-flows](registry/user-flows.json), [pages](registry/pages.json) |
| Rules dan state | [business-rules](registry/business-rules.json), [state-machines](registry/state-machines.json) |
| Model domain dan lifecycle | [bounded contexts](02-domain/BOUNDED-CONTEXTS.md), [business invariants](02-domain/BUSINESS-INVARIANTS.md), [lifecycle seluruh entitas](02-domain/STATE-MACHINES.md) |
| API dan event | [api-contracts](registry/api-contracts.json), [events](registry/events.json) |
| BDD dan test | [bdd-scenarios](registry/bdd-scenarios.json), [test-cases](registry/test-cases.json) |
| Task dan dependency | [implementation-tasks](registry/implementation-tasks.json), [dependencies](registry/dependencies.json) |
| Agents dan tools | [agents](registry/agents.json), [tools](registry/tools.json) |
| Decisions dan data | [decisions](registry/decisions.json), [database-tables](registry/database-tables.json), [database-indexes](registry/database-indexes.json) |

Untuk aktor cari `user-stories.json`. Untuk domain dan phase cari `features.json`. Untuk database table cari owner, status dan revision pada `database-tables.json`.
