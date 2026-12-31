# Matriks dependency fitur

**Arsip sebelum [ADR-008](../03-architecture/TWO-ROLE-SAAS-ARCHITECTURE.md).** Gunakan [alokasi aktif](../10-project-management/MASTER-TASK-ALLOCATION.md) untuk PIC dan [registri dependensi](../registry/dependencies.json) untuk integrasi. Persona bisnis di bawah tidak memberikan hak akun.

Field edge yang canonical adalah provider, capability, data, contract, alasan, readiness, fallback, paralelisme, status penghambat dan status provider di [dependencies.json](../registry/dependencies.json). Tabel ini hanya indeks relasi. Hard edge memblokir alur inti consumer yang memakainya; contract edge hanya menahan wiring runtime pada pasangan tersebut.

## Hard dependency

| Provider → consumer | Capability | Field data / contract | Alasan bisnis |
|---|---|---|---|
| FG-04 → FG-03 | memilih ruang kerja berdasarkan slug | tenant_id, workspace_slug, membership_role, membership_status / API-WSP-001 | Onboarding menyimpan profil dan sesi untuk tenant yang dipilih. |
| FG-02 → FG-04 | mendaftarkan email dan sandi | tenant_id, user_id, verified_identity, tenant_membership, session_version / API-AUT-001 | Workspace memerlukan identitas dan sesi yang telah diautentikasi. |
| FG-17 → FG-05 | menghitung omzet pesanan terpenuhi per hari | tenant_id, metric_id, period_start, period_end, value, source_version / API-ANA-001 | Command center membaca metric untuk periode yang dipilih. |
| FG-26 → FG-06 | menerbitkan revisi panduan retur | tenant_id, document_version_id, published_at, content_digest / API-KNO-001 | Copilot menjawab dari knowledge source dan document version yang dapat dikutip. |
| FG-18 → FG-07 | membekukan kondisi bisnis per tanggal | tenant_id, snapshot_id, snapshot_at, schema_version / API-TWN-001 | Strategy membandingkan target dengan business snapshot yang berversi. |
| FG-04 → FG-08 | memilih ruang kerja berdasarkan slug | tenant_id, workspace_slug, membership_role, membership_status / API-WSP-001 | Observasi pasar harus memiliki tenant owner dan workspace scope. |
| FG-07 → FG-09 | menentukan target margin dan tenggat | tenant_id, strategic_plans / API-STR-001 | Campaign memakai goal dan batas biaya yang disetujui dalam strategy plan. |
| FG-12 → FG-10 | mencatat nama dan kode pelanggan | tenant_id, customer_id, customer_status / API-CUS-001 | Order harus mengikat customer yang dimiliki tenant. |
| FG-13 → FG-10 | mendaftarkan SKU dan nama produk | tenant_id, product_id, sku, unit, effective_price / API-PRD-001 | Order item membutuhkan product ID, unit, dan harga yang berlaku. |
| FG-12 → FG-11 | mencatat nama dan kode pelanggan | tenant_id, customer_id, customer_status / API-CUS-001 | Percakapan inbox harus dapat ditautkan ke customer tenant. |
| FG-04 → FG-12 | memilih ruang kerja berdasarkan slug | tenant_id, workspace_slug, membership_role, membership_status / API-WSP-001 | Customer record memerlukan tenant dan actor yang berotorisasi. |
| FG-04 → FG-13 | memilih ruang kerja berdasarkan slug | tenant_id, workspace_slug, membership_role, membership_status / API-WSP-001 | Produk harus dimiliki tenant yang aktif. |
| FG-13 → FG-14 | mendaftarkan SKU dan nama produk | tenant_id, product_id, sku, unit, effective_price / API-PRD-001 | Stock balance mengacu produk yang terdaftar. |
| FG-13 → FG-15 | mendaftarkan SKU dan nama produk | tenant_id, product_id, sku, unit, effective_price / API-PRD-001 | Purchase order item mengacu produk katalog yang sama. |
| FG-04 → FG-16 | memilih ruang kerja berdasarkan slug | tenant_id, workspace_slug, membership_role, membership_status / API-WSP-001 | Transaksi keuangan harus masuk ke tenant yang berotorisasi. |
| FG-17 → FG-18 | menghitung omzet pesanan terpenuhi per hari | tenant_id, metric_id, period_start, period_end, value, source_version / API-ANA-001 | Snapshot digital twin membekukan metric source yang terversi. |
| FG-18 → FG-19 | membekukan kondisi bisnis per tanggal | tenant_id, snapshot_id, snapshot_at, schema_version / API-TWN-001 | Sandbox membutuhkan baseline snapshot agar perubahan dapat dibandingkan. |
| FG-17 → FG-20 | menghitung omzet pesanan terpenuhi per hari | tenant_id, metric_id, period_start, period_end, value, source_version / API-ANA-001 | Sinyal penurunan penjualan memerlukan metric periode terdahulu dan saat ini. |
| FG-04 → FG-21 | memilih ruang kerja berdasarkan slug | tenant_id, workspace_slug, membership_role, membership_status / API-WSP-001 | Action proposal harus dimiliki tenant dan diajukan actor yang berhak. |
| FG-21 → FG-22 | mengajukan perubahan harga beserta alasan | tenant_id, proposal_id, proposal_version, risk / API-ACT-001 | Approval harus merujuk proposal version yang ditampilkan. |
| FG-34 → FG-22 | menetapkan batas persetujuan pengeluaran | tenant_id, policy_version_id, approval_threshold, effective_at / API-POL-001 | Approval harus menerapkan policy threshold dan approver role. |
| FG-22 → FG-23 | menyetujui versi usulan yang ditampilkan | tenant_id, decision_id, proposal_version, actor_id, policy_version, expires_at / API-APR-001 | Execution hanya menjalankan proposal version yang sudah disetujui. |
| FG-23 → FG-24 | menjalankan usulan yang disetujui | tenant_id, execution_id, proposal_version, idempotency_key, result / API-EXE-001 | Outcome memerlukan execution evidence dan waktu observasi. |
| FG-04 → FG-25 | memilih ruang kerja berdasarkan slug | tenant_id, workspace_slug, membership_role, membership_status / API-WSP-001 | Media yang diunggah harus terikat tenant sebelum diproses. |
| FG-04 → FG-26 | memilih ruang kerja berdasarkan slug | tenant_id, workspace_slug, membership_role, membership_status / API-WSP-001 | Knowledge source dan document owner memerlukan tenant scope. |
| FG-26 → FG-27 | menerbitkan revisi panduan retur | tenant_id, document_version_id, published_at, content_digest / API-KNO-001 | Knowledge relationship harus menunjuk entity dan source document version. |
| FG-26 → FG-28 | menerbitkan revisi panduan retur | tenant_id, document_version_id, published_at, content_digest / API-KNO-001 | Memory confirmation memerlukan evidence dari knowledge source. |
| FG-28 → FG-29 | mengonfirmasi preferensi dengan bukti | tenant_id, memory_id, owner_id, evidence_id, confirmed_at / API-MEM-001 | Personalization menggunakan preference yang telah dikonfirmasi. |
| FG-24 → FG-30 | membandingkan hasil tindakan dengan target | tenant_id, outcome_id, proposal_id, metric_id, observed_at, source_version / API-OUT-001 | Improvement hypothesis memerlukan outcome evaluation yang tercatat. |
| FG-36 → FG-31 | mencabut izin pemrosesan opsional | tenant_id, consent_id, purpose, decision, policy_version / API-SEC-001 | Integration connection hanya boleh memakai consent dan scope yang diizinkan. |
| FG-13 → FG-32 | mendaftarkan SKU dan nama produk | tenant_id, product_id, sku, unit, effective_price / API-PRD-001 | Imported SKU harus dicocokkan dengan product catalog tenant. |
| FG-04 → FG-33 | memilih ruang kerja berdasarkan slug | tenant_id, workspace_slug, membership_role, membership_status / API-WSP-001 | Membership dan invitation harus memiliki workspace owner. |
| FG-33 → FG-34 | mengundang anggota dengan peran terbatas | tenant_id, member_id, role_id, membership_status / API-TEM-001 | Automation policy perlu membership role untuk menentukan authority. |
| FG-04 → FG-35 | memilih ruang kerja berdasarkan slug | tenant_id, workspace_slug, membership_role, membership_status / API-WSP-001 | Notification recipient dan status read harus tenant scoped. |
| FG-04 → FG-36 | memilih ruang kerja berdasarkan slug | tenant_id, workspace_slug, membership_role, membership_status / API-WSP-001 | Consent dan privacy settings membutuhkan tenant dan actor. |
| FG-04 → FG-37 | memilih ruang kerja berdasarkan slug | tenant_id, workspace_slug, membership_role, membership_status / API-WSP-001 | Subscription usage harus terikat workspace yang aktif. |
| FG-36 → FG-38 | mencabut izin pemrosesan opsional | tenant_id, consent_id, purpose, decision, policy_version / API-SEC-001 | Support request harus menghormati consent dan data access scope. |
| FG-38 → FG-39 | membuka tiket dengan kode insiden | tenant_id, support_request_id, requester_id, scope, status / API-SUP-001 | Administrative access request memerlukan support case dan incident context. |

## Contract-only dependency

| Provider → consumer | Contract | Field wajib | Alasan bisnis |
|---|---|---|---|
| FG-14 → FG-10 | stock reservation receipt | reservation_id, order_id, product_id, quantity, result, version | Consumer FG-10 perlu menerima stock reservation receipt dari provider FG-14 agar catatan reservation_id, order_id, product_id, quantity, result, version tetap dapat ditelusuri pada tenant dan versi yang benar. |
| FG-10 → FG-17 | fulfilled order ledger | order_id, tenant_id, fulfilled_at, currency, total_amount, version | Consumer FG-17 perlu menerima fulfilled order ledger dari provider FG-10 agar catatan order_id, tenant_id, fulfilled_at, currency, total_amount, version tetap dapat ditelusuri pada tenant dan versi yang benar. |
| FG-16 → FG-17 | posted finance ledger | entry_id, tenant_id, effective_at, currency, amount, version | Consumer FG-17 perlu menerima posted finance ledger dari provider FG-16 agar catatan entry_id, tenant_id, effective_at, currency, amount, version tetap dapat ditelusuri pada tenant dan versi yang benar. |
| FG-17 → FG-24 | metric snapshot | metric_id, tenant_id, period_start, period_end, value, source_version | Consumer FG-24 perlu menerima metric snapshot dari provider FG-17 agar catatan metric_id, tenant_id, period_start, period_end, value, source_version tetap dapat ditelusuri pada tenant dan versi yang benar. |

## Kriteria penggunaan

- Hard edge mengikuti persis features.json; validator menolak perubahan yang hanya mengubah salah satu registry.
- Hard edge memblokir core consumer hanya bila fitur provider belum memenuhi acceptance untuk capability dan data pada edge itu.
- Contract edge mengizinkan implementasi producer/consumer serta test berjalan terpisah setelah field disepakati; runtime wiring menunggu test kontrak kedua sisi.
- Perubahan dependency harus memperbarui graf, critical path, fase dan readiness review. Runtime feedback loop bukan dependency implementasi.

[Graf](DEPENDENCY-GRAPH.md) · [Critical path](CRITICAL-PATH.md) · [Fase](IMPLEMENTATION-ROADMAP.md)
