# FG-10 · Rencana implementasi

[Bukti D2](../../11-engineering-loop/D2-EVIDENCE.md) mencatat implementasi lokal, pengujian dan batas penerimaan.

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-SAL-001 · D2 · pesanan menyimpan harga saat konfirmasi dan reservasi dua unit
- TASK-SAL-002 · D2 · pesanan dibatalkan dan reservasi stok dilepas satu kali
- TASK-SAL-003 · D2 · pembayaran, mata uang, waktu, dan status terhubung ke pesanan yang benar
- TASK-SAL-004 · D2 · retur merujuk barang yang dipenuhi dan refund tidak melebihi pembayaran tertangkap
- TASK-SAL-005 · D2 · status pemenuhan dan bukti pengiriman terhubung ke pesanan dan tenant yang sama

## Metadata fitur

- SALES AND ORDER MANAGEMENT; domain SAL; fase P02; P0; cakupan CORE.
- Spesifikasi DRAFT; implementasi IN_REVIEW; database PLANNED; pengujian IMPLEMENTED. Peran pemilik: Backend Engineer.
- Ini rencana pekerjaan mendatang, bukan bukti task dimulai atau feature selesai.

## Tujuan, pengguna, masalah, dan nilai bisnis

Tujuan: mengonfirmasi dua unit produk dalam pesanan. Aktor sasaran: USER. Nilai bisnis dan kriteria penerimaan terperinci dicatat pada setiap story di bawah.

## Cakupan inti, lanjutan, dan tingkat lanjut

- CORE: mengonfirmasi dua unit produk dalam pesanan [CAP-SAL-001], Create draft and confirm order [CAP-SAL-002], Select customer [CAP-SAL-003], Add products [CAP-SAL-004], Add services [CAP-SAL-005], Configure quantity [CAP-SAL-006], Capture price snapshot [CAP-SAL-007], Apply permitted discounts [CAP-SAL-008], Calculate subtotal [CAP-SAL-009], Calculate charges [CAP-SAL-010], Calculate final amount [CAP-SAL-011], Confirm order [CAP-SAL-012], Reserve stock [CAP-SAL-013], Record payment [CAP-SAL-014], Partial payment [CAP-SAL-015], COD payment [CAP-SAL-016], Fulfillment [CAP-SAL-017], Delivery [CAP-SAL-018], Completion [CAP-SAL-019], Cancellation [CAP-SAL-020], Return [CAP-SAL-021], Refund [CAP-SAL-022], Order history [CAP-SAL-023], Order search [CAP-SAL-024], Order filtering [CAP-SAL-025], Transaction evidence [CAP-SAL-026], Order state [CAP-SAL-027], Payment state [CAP-SAL-028], Fulfillment state [CAP-SAL-029], Return state [CAP-SAL-030], Refund state [CAP-SAL-031].
- EXTENDED: tidak ada capability yang tercatat.
- ADVANCED: tidak ada capability yang tercatat.
- EXPERIMENTAL: tidak ada capability yang tercatat.

## Prasyarat, kondisi hasil, dan titik masuk

- Prasyarat: aktor terautentikasi bila diperlukan, tenant aktif, input valid, dan provider pada hard dependency telah lulus acceptance untuk capability/data yang diwajibkan. Edge khusus kontrak hanya menahan integrasi runtime.
- Kondisi hasil: hasil teramati sesuai acceptance; efek tersimpan tetap dimiliki dan berversi; penolakan tidak meninggalkan efek parsial.
- Titik masuk: UF-SAL-001, UF-SAL-002, UF-SAL-003, UF-SAL-004, UF-SAL-005; API API-SAL-001, API-SAL-002, API-SAL-003, API-SAL-004, API-SAL-005. Readiness dan fallback edge tercatat di dependencies.json.

## Alur utama, alternatif, kegagalan, dan pemulihan

- Alur utama: mulai dari flow yang tercatat; validasi aktor/tenant, input dan revisi aktif; jalankan operasi yang diterima; kembalikan hasil, status dan sumber.
- Alur alternatif: duplikasi, input opsional, perubahan versi, baris parsial atau objek yang sudah ada mengikuti acceptance story dan aturan bisnis.
- Kegagalan: input tidak valid, data lama, data provider hilang, tenant berbeda, aktor ditolak dan konflik concurrency menghasilkan error eksplisit tanpa klaim sukses palsu.
- Pemulihan: retry hanya dengan semantik idempotensi yang disepakati; status transient dapat dicoba ulang; rekonsiliasi sebelum mengulang efek non-idempotent.

## Izin, invariant bisnis, dan transisi state

- Terapkan otorisasi aktor dan kepemilikan tenant di batas HTTP/worker; tolak scope yang tidak dikenal.
- Aturan bisnis: BR-SAL-001, BR-SAL-002, BR-SAL-003, BR-SAL-004, BR-SAL-005; state machine lengkap: SM-SAL-001, SM-SAL-002, SM-SAL-003, SM-SAL-004, SM-SAL-005.
- Definisikan transisi, kegagalan dan pemulihan yang diizinkan dari state machine sebelum implementasi.

## Database, transaksi, API, dan event

- Dependensi hard: FG-12, FG-13; khusus kontrak: FG-14 stock reservation receipt.
- Entitas orders, order_items, order_status_history, payments, payment_allocations, fulfillments, fulfillment_items, returns, return_items, refunds, stock_reservations; API API-SAL-001, API-SAL-002, API-SAL-003, API-SAL-004, API-SAL-005; event EVT-SAL-001, EVT-SAL-002, EVT-SAL-003, EVT-SAL-004, EVT-SAL-005.
- Baca DATA-MODEL untuk key, FK, constraint, index, retensi dan pola akses. Perubahan schema hanya melalui Alembic; efek/audit/outbox terkait tetap konsisten dalam transaksi.

## Tanggung jawab UI, backend, AI, dan pekerjaan paralel

UI menampilkan status contract dan tidak menentukan kebijakan domain. Backend memiliki validasi batas, akses tenant dan persistence. AI hanya mengambil evidence atau mengusulkan aksi jika termasuk scope; aksi kritis tetap melalui approval. Producer dan consumer dapat mengerjakan schema/test paralel setelah field/error dibekukan; integrasi runtime menunggu provider acceptance dan contract test.

## Pengujian, keamanan, performa, dan observabilitas

- BDD: BDD-SAL-001, BDD-SAL-002, BDD-SAL-003, BDD-SAL-004, BDD-SAL-005, BDD-SAL-006, BDD-SAL-007, BDD-SAL-008, BDD-SAL-009, BDD-SAL-010, BDD-SAL-011, BDD-SAL-012, BDD-SAL-013; task test IDs below and full plan in TEST-PLAN.md.
- Test authorization, tenant mismatch, invalid input, idempotency, audit, failure and recovery as applicable.
- Skenario K6 masih berupa rencana, bukan hasil ukur; tetapkan workload dan baseline representatif sebelum menentukan ambang.
- Observe request ID, stable error, lifecycle/audit event and domain metric; do not log credentials or sensitive payloads.

## Kriteria penerimaan, Definition of Ready, dan Definition of Done

Acceptance setiap task di bawah menunjukkan hasil teramati dan batas kegagalannya. DoR memerlukan dependency siap, data/contract dibekukan, model tenant/izin, test, estimasi, owner, rollback dan branch ditinjau. DoD memerlukan pemeriksaan Docker aktual, acceptance evidence, dokumen/contract tersinkron dan reviewer wajib. Lihat docs/10-project-management/DEFINITION-OF-READY.md dan DEFINITION-OF-DONE.md.

## Rencana task


### TASK-SAL-001 — mengonfirmasi dua unit produk dalam pesanan

**Metadata.** US-SAL-001; P0; 5 poin relatif; Backend Engineer; IN_REVIEW; usulan sprint P2-10; target branch feat/fg10-task-sal-001-sales.
**Tujuan/nilai bisnis.** mengonfirmasi dua unit produk dalam pesanan; pesanan menyimpan harga saat konfirmasi dan reservasi dua unit.
**Dependensi.** FG-12, FG-13; contract-only edges FG-14 stock reservation receipt.
**Spesifikasi terkait.** 04-features/FG-10-sales/README.md; flow UF-SAL-001; BDD BDD-SAL-005, BDD-SAL-001, BDD-SAL-002, BDD-SAL-003, BDD-SAL-004; rules BR-SAL-001, BR-SAL-002, BR-SAL-003, BR-SAL-004, BR-SAL-005.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/sales/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/sales/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** orders, order_items, order_status_history, payments, payment_allocations, fulfillments, fulfillment_items, returns, return_items, refunds, stock_reservations; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** UF-SAL-001 terpenuhi bila USER dapat mengonfirmasi dua unit produk dalam pesanan dan hasilnya pesanan menyimpan harga saat konfirmasi dan reservasi dua unit. Jika kuantitas diminta melebihi stok tersedia, state tetap utuh; operasi mematuhi scope dan tidak menggandakan efek.
**Unit/integration/E2E/performance tests.** UT UT-SAL-001; IT IT-SAL-001; E2E E2E-SAL-001; K6 K6-SAL-001.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/tenant; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti tenant/keamanan, reviewer dan risiko tersisa.

### TASK-SAL-002 — membatalkan pesanan sebelum pemenuhan

**Metadata.** US-SAL-002; P0; 3 poin relatif; Backend Engineer; IN_REVIEW; usulan sprint P2-02; target branch feat/fg10-task-sal-002-cancel-an-order-before-fulfillme.
**Tujuan/nilai bisnis.** membatalkan pesanan sebelum pemenuhan; pesanan dibatalkan dan reservasi stok dilepas satu kali.
**Dependensi.** FG-12, FG-13; contract-only edges FG-14 stock reservation receipt.
**Spesifikasi terkait.** 04-features/FG-10-sales/USER-FLOWS.md; flow UF-SAL-002; BDD BDD-SAL-006, BDD-SAL-007; rules BR-SAL-001, BR-SAL-002, BR-SAL-003, BR-SAL-004, BR-SAL-005.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/sales/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/sales/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** orders, order_items, order_status_history, payments, payment_allocations, fulfillments, fulfillment_items, returns, return_items, refunds, stock_reservations; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** UF-SAL-002 terpenuhi bila USER dapat membatalkan pesanan sebelum pemenuhan dan hasilnya pesanan dibatalkan dan reservasi stok dilepas satu kali. Jika pesanan sudah dipenuhi atau dibatalkan, state tetap utuh; operasi mematuhi scope dan tidak menggandakan efek.
**Unit/integration/E2E/performance tests.** UT UT-SAL-002; IT IT-SAL-002; E2E E2E-SAL-002; K6 K6-SAL-002.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/tenant; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti tenant/keamanan, reviewer dan risiko tersisa.

### TASK-SAL-003 — mencatat pembayaran pesanan

**Metadata.** US-SAL-003; P0; 3 poin relatif; Backend Engineer; IN_REVIEW; usulan sprint P2-03; target branch feat/fg10-task-sal-003-order-payment.
**Tujuan/nilai bisnis.** mencatat pembayaran pesanan; pembayaran, mata uang, waktu, dan status terhubung ke pesanan yang benar.
**Dependensi.** FG-12, FG-13; contract-only edges FG-14 stock reservation receipt.
**Spesifikasi terkait.** 04-features/FG-10-sales/USER-FLOWS.md; flow UF-SAL-003; BDD BDD-SAL-008, BDD-SAL-009; rules BR-SAL-001, BR-SAL-002, BR-SAL-003, BR-SAL-004, BR-SAL-005.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/sales/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/sales/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** orders, order_items, order_status_history, payments, payment_allocations, fulfillments, fulfillment_items, returns, return_items, refunds, stock_reservations; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** REQ-SAL-003 terpenuhi bila USER dapat mencatat pembayaran pesanan dan hasilnya pembayaran, mata uang, waktu, dan status terhubung ke pesanan yang benar. Bila jumlah atau mata uang tidak cocok dengan saldo pesanan, kondisi sebelum operasi tetap utuh dan tidak ada efek ganda.
**Unit/integration/E2E/performance tests.** UT UT-SAL-003; IT IT-SAL-003; E2E E2E-SAL-003; K6 K6-SAL-003.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/tenant; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti tenant/keamanan, reviewer dan risiko tersisa.

### TASK-SAL-004 — mencatat retur dan pengembalian dana

**Metadata.** US-SAL-004; P0; 3 poin relatif; Backend Engineer; IN_REVIEW; usulan sprint P2-04; target branch feat/fg10-task-sal-004-return-refund.
**Tujuan/nilai bisnis.** mencatat retur dan pengembalian dana; retur merujuk barang yang dipenuhi dan refund tidak melebihi pembayaran tertangkap.
**Dependensi.** FG-12, FG-13; contract-only edges FG-14 stock reservation receipt.
**Spesifikasi terkait.** 04-features/FG-10-sales/USER-FLOWS.md; flow UF-SAL-004; BDD BDD-SAL-010, BDD-SAL-011; rules BR-SAL-001, BR-SAL-002, BR-SAL-003, BR-SAL-004, BR-SAL-005.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/sales/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/sales/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** orders, order_items, order_status_history, payments, payment_allocations, fulfillments, fulfillment_items, returns, return_items, refunds, stock_reservations; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** REQ-SAL-004 terpenuhi bila USER dapat mencatat retur dan pengembalian dana dan hasilnya retur merujuk barang yang dipenuhi dan refund tidak melebihi pembayaran tertangkap. Bila barang belum dipenuhi atau refund melebihi nilai yang dibayar, kondisi sebelum operasi tetap utuh dan tidak ada efek ganda.
**Unit/integration/E2E/performance tests.** UT UT-SAL-004; IT IT-SAL-004; E2E E2E-SAL-004; K6 K6-SAL-004.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/tenant; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti tenant/keamanan, reviewer dan risiko tersisa.

### TASK-SAL-005 — mencatat pemenuhan dan pengiriman pesanan

**Metadata.** US-SAL-005; P0; 3 poin relatif; Backend Engineer; IN_REVIEW; usulan sprint P2-05; target branch feat/fg10-task-sal-005-order-fulfillment.
**Tujuan/nilai bisnis.** mencatat pemenuhan dan pengiriman pesanan; status pemenuhan dan bukti pengiriman terhubung ke pesanan dan tenant yang sama.
**Dependensi.** FG-12, FG-13; contract-only edges FG-14 stock reservation receipt.
**Spesifikasi terkait.** 04-features/FG-10-sales/USER-FLOWS.md; flow UF-SAL-005; BDD BDD-SAL-012, BDD-SAL-013; rules BR-SAL-001, BR-SAL-002, BR-SAL-003, BR-SAL-004, BR-SAL-005.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/sales/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/sales/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** orders, order_items, order_status_history, payments, payment_allocations, fulfillments, fulfillment_items, returns, return_items, refunds, stock_reservations; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** REQ-SAL-005 terpenuhi bila USER dapat mencatat pemenuhan dan pengiriman pesanan dan hasilnya status pemenuhan dan bukti pengiriman terhubung ke pesanan dan tenant yang sama. Bila pesanan belum dibayar sesuai syarat atau sudah selesai, kondisi sebelum operasi tetap utuh dan tidak ada efek ganda.
**Unit/integration/E2E/performance tests.** UT UT-SAL-005; IT IT-SAL-005; E2E E2E-SAL-005; K6 K6-SAL-005.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/tenant; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti tenant/keamanan, reviewer dan risiko tersisa.

## Checklist implementasi bersama

- [ ] Read spec, acceptance, data model, business rules and BDD.
- [ ] Check Git status, current route/module, schema, permissions and dependency readiness.
- [ ] Verify DoR and create only the assigned story branch.
- [ ] Tulis test perilaku deterministik dan buktikan test gagal.
- [ ] Implementasikan perilaku terkecil sesuai scope; perubahan schema wajib melalui Alembic.
- [ ] Jalankan test terdampak di Docker, termasuk penolakan, retry, tenant dan pemulihan.
- [ ] Sinkronkan consumer contract, registry, docs dan evidence.
- [ ] Siapkan PR; Project Manager melakukan merge final.

Checklist sengaja belum dicentang karena implementasi fitur bisnis belum ditugaskan.

## Rujukan perintah Docker aktual

- docker compose -f compose.yaml -f compose.dev.yaml exec -w /workspace api bun run check
- docker compose -f compose.yaml -f compose.dev.yaml exec -w /workspace api bun run test:unit
- docker compose -f compose.yaml -f compose.dev.yaml exec -w /workspace api bun run test:integration
- docker compose -f compose.yaml -f compose.dev.yaml --profile testing run --rm e2e
- Jalankan test task yang lebih spesifik hanya jika command-nya tersedia di repo; laporkan output aktual.

## Rollback dan bukti penyelesaian

Saat gagal, hentikan traffic pada jalur terdampak dan pulihkan revision aplikasi sebelumnya. Jangan hapus data durable. Rollback migration hanya bila terbukti reversible dan aman bagi data; jika tidak, buat migration korektif. Bukti wajib: command/output aktual, observasi acceptance, diff contract/schema, bukti tenant/keamanan, review dan risiko residual.

## Batas scope

Rencana saja; jangan membuat module, route, branch, migration, atau test mendatang.
