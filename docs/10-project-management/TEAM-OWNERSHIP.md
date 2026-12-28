# TEAM-OWNERSHIP

Belum ada nama anggota yang ditetapkan. Peran teknis pada [implementation registry](../registry/implementation-tasks.json) adalah kebutuhan kompetensi, bukan alokasi orang atau kapasitas aktual. Satu orang dapat memegang beberapa peran setelah Project Manager meninjau kapasitas dan konflik review.

| Workstream | Accountable | Pelaksana utama | Reviewer / pasangan | Batas tanggung jawab |
|---|---|---|---|---|
| Produk dan prioritas | Product Owner | PM dan Feature Owner | Technical Lead, QA | Outcome, scope, value, acceptance dan urutan backlog |
| Identitas/workspace | Technical Lead | Backend Engineer; Frontend Engineer untuk alur UI | QA, Security Reviewer | Session, tenant membership, onboarding, tenant context |
| Data foundation | Technical Lead | Database Engineer | Backend Engineer, Security Reviewer | Model persisten, Alembic, constraints, ownership, RLS dan transaksi |
| Operasional bisnis | Product Owner | Feature Owner Backend + Frontend sesuai task | Database Engineer, QA | Catalog/customer/inventory/order/procurement/finance/inbox |
| Intelligence dan agent | Technical Lead | AI Engineer + Backend Engineer | Security Reviewer, QA, Product Owner | Retrieval/evaluation, proposal, approval boundary, execution dan outcomes |
| Platform/connectivity | Technical Lead | Backend Engineer + DevOps Engineer | Security Reviewer, QA | Consent, credential, import/sync, billing, support, callback, audit |
| Quality dan release | PM | QA Engineer | semua domain owner, Security Reviewer, DevOps Engineer | Test plan, evidence, regression, reliability dan residual risk |

PM menunjuk satu Feature Owner per cerita pada sprint planning. Database Engineer mengoordinasikan satu Alembic head. Reviewer tidak boleh menjadi satu-satunya pemilik bukti untuk acceptance yang ia tulis.

[Daftar bagian](README.md)
