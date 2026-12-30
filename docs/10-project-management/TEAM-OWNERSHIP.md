# TEAM-OWNERSHIP

Gunakan [alokasi 87 tugas](MASTER-TASK-ALLOCATION.md) untuk penugasan PM, D1, D2, dan D3. Peran teknis pada [registri implementasi](../registry/implementation-tasks.json) tetap menjadi kebutuhan kompetensi dan tinjauan. PM merangkap AI Engineer dan integrator.

| Workstream | Accountable | Pelaksana utama | Reviewer / pasangan | Batas tanggung jawab |
|---|---|---|---|---|
| Produk dan prioritas | Product Owner | PM dan Feature Owner | Technical Lead, QA | Outcome, scope, value, acceptance dan urutan backlog |
| Identitas/workspace | Technical Lead | Backend Engineer; Frontend Engineer untuk alur UI | QA, Security Reviewer | Session, tenant membership, onboarding, tenant context |
| Data foundation | Technical Lead | Database Engineer | Backend Engineer, Security Reviewer | Model persisten, Alembic, constraints, ownership, RLS dan transaksi |
| Operasional bisnis | Product Owner | Feature Owner Backend + Frontend sesuai task | Database Engineer, QA | Catalog/customer/inventory/order/procurement/finance/inbox |
| Intelligence dan agent | Technical Lead | AI Engineer + Backend Engineer | Security Reviewer, QA, Product Owner | Retrieval/evaluation, proposal, approval boundary, execution dan outcomes |
| Platform/connectivity | Technical Lead | Backend Engineer + DevOps Engineer | Security Reviewer, QA | Consent, credential, import/sync, billing, support, callback, audit |
| Quality dan release | PM | QA Engineer | semua domain owner, Security Reviewer, DevOps Engineer | Test plan, evidence, regression, reliability dan residual risk |

PIC tabel mengoordinasikan satu cerita dengan Feature Owner peran terkait saat sprint planning. PM menjaga satu Alembic head bersama Database Engineer. Untuk tugas yang ditulis PM, tunjuk reviewer independen.

[Daftar bagian](README.md)
