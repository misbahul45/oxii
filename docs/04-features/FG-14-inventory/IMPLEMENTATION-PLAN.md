# FG-14 · Rencana implementasi

[Bukti D2](../../11-engineering-loop/D2-EVIDENCE.md) mencatat implementasi lokal, pengujian dan batas penerimaan.

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-INV-001 · D2 · stok tersedia nol dan stok fisik tetap satu
- TASK-INV-002 · D2 · stok tersedia bertambah satu kali dan riwayat pergerakan tetap utuh
- TASK-INV-003 · D2 · mutasi keluar dan masuk seimbang dalam satu transaksi dan riwayat tetap utuh
- TASK-INV-004 · D2 · selisih menghasilkan adjustment terlacak tanpa menghapus riwayat pergerakan

## Metadata fitur

- INVENTORY AND OPERATIONS; domain INV; fase P02; P0; cakupan CORE.
- Spesifikasi DRAFT; implementasi IN_REVIEW; database PLANNED; pengujian IMPLEMENTED. Peran pemilik: Backend Engineer.
- Ini rencana pekerjaan mendatang, bukan bukti task dimulai atau feature selesai.

## Tujuan, pengguna, masalah, dan nilai bisnis

Tujuan: mencadangkan satu unit stok terakhir. Aktor sasaran: USER. Nilai bisnis dan kriteria penerimaan terperinci dicatat pada setiap story di bawah.

## Cakupan inti, lanjutan, dan tingkat lanjut

- CORE: mencadangkan satu unit stok terakhir [CAP-INV-001], Stock locations [CAP-INV-002], Initial stock [CAP-INV-003], Stock balance [CAP-INV-004], Available stock [CAP-INV-005], Reserved stock [CAP-INV-006], Incoming stock [CAP-INV-007], Stock movement [CAP-INV-008], Stock reservation [CAP-INV-009], Reservation release [CAP-INV-010], Stock adjustment [CAP-INV-011], Stock transfer [CAP-INV-012], Low-stock threshold [CAP-INV-013], Reorder recommendation [CAP-INV-014], Physical stock reconciliation [CAP-INV-015], Movement history [CAP-INV-016].
- EXTENDED: Batch tracking [CAP-INV-017], Expiry tracking [CAP-INV-018], Bill of materials [CAP-INV-019], Production planning [CAP-INV-020], Manufacturing operations [CAP-INV-021], Multi-location allocation [CAP-INV-022].
- ADVANCED: tidak ada capability yang tercatat.
- EXPERIMENTAL: tidak ada capability yang tercatat.

## Prasyarat, kondisi hasil, dan titik masuk

- Prasyarat: aktor terautentikasi bila diperlukan, tenant aktif, input valid, dan provider pada hard dependency telah lulus acceptance untuk capability/data yang diwajibkan. Edge khusus kontrak hanya menahan integrasi runtime.
- Kondisi hasil: hasil teramati sesuai acceptance; efek tersimpan tetap dimiliki dan berversi; penolakan tidak meninggalkan efek parsial.
- Titik masuk: UF-INV-001, UF-INV-002, UF-INV-003, UF-INV-004; API API-INV-001, API-INV-002, API-INV-003, API-INV-004. Readiness dan fallback edge tercatat di dependencies.json.

## Alur utama, alternatif, kegagalan, dan pemulihan

- Alur utama: mulai dari flow yang tercatat; validasi aktor/tenant, input dan revisi aktif; jalankan operasi yang diterima; kembalikan hasil, status dan sumber.
- Alur alternatif: duplikasi, input opsional, perubahan versi, baris parsial atau objek yang sudah ada mengikuti acceptance story dan aturan bisnis.
- Kegagalan: input tidak valid, data lama, data provider hilang, tenant berbeda, aktor ditolak dan konflik concurrency menghasilkan error eksplisit tanpa klaim sukses palsu.
- Pemulihan: retry hanya dengan semantik idempotensi yang disepakati; status transient dapat dicoba ulang; rekonsiliasi sebelum mengulang efek non-idempotent.

## Izin, invariant bisnis, dan transisi state

- Terapkan otorisasi aktor dan kepemilikan tenant di batas HTTP/worker; tolak scope yang tidak dikenal.
- Aturan bisnis: BR-INV-001, BR-INV-002, BR-INV-003, BR-INV-004; state machine lengkap: SM-INV-001, SM-INV-002, SM-INV-003, SM-INV-004.
- Definisikan transisi, kegagalan dan pemulihan yang diizinkan dari state machine sebelum implementasi.

## Database, transaksi, API, dan event

- Dependensi hard: FG-13; khusus kontrak: tidak ada.
- Entitas stock_balances; API API-INV-001, API-INV-002, API-INV-003, API-INV-004; event EVT-INV-001, EVT-INV-002, EVT-INV-003, EVT-INV-004.
- Baca DATA-MODEL untuk key, FK, constraint, index, retensi dan pola akses. Perubahan schema hanya melalui Alembic; efek/audit/outbox terkait tetap konsisten dalam transaksi.

## Tanggung jawab UI, backend, AI, dan pekerjaan paralel

UI menampilkan status contract dan tidak menentukan kebijakan domain. Backend memiliki validasi batas, akses tenant dan persistence. AI hanya mengambil evidence atau mengusulkan aksi jika termasuk scope; aksi kritis tetap melalui approval. Producer dan consumer dapat mengerjakan schema/test paralel setelah field/error dibekukan; integrasi runtime menunggu provider acceptance dan contract test.

## Pengujian, keamanan, performa, dan observabilitas

- BDD: BDD-INV-001, BDD-INV-002, BDD-INV-003, BDD-INV-004, BDD-INV-005, BDD-INV-006, BDD-INV-007, BDD-INV-008, BDD-INV-009, BDD-INV-010, BDD-INV-011; task test IDs below and full plan in TEST-PLAN.md.
- Test authorization, tenant mismatch, invalid input, idempotency, audit, failure and recovery as applicable.
- Skenario K6 masih berupa rencana, bukan hasil ukur; tetapkan workload dan baseline representatif sebelum menentukan ambang.
- Observe request ID, stable error, lifecycle/audit event and domain metric; do not log credentials or sensitive payloads.

## Kriteria penerimaan, Definition of Ready, dan Definition of Done

Acceptance setiap task di bawah menunjukkan hasil teramati dan batas kegagalannya. DoR memerlukan dependency siap, data/contract dibekukan, model tenant/izin, test, estimasi, owner, rollback dan branch ditinjau. DoD memerlukan pemeriksaan Docker aktual, acceptance evidence, dokumen/contract tersinkron dan reviewer wajib. Lihat docs/10-project-management/DEFINITION-OF-READY.md dan DEFINITION-OF-DONE.md.

## Rencana task


### TASK-INV-001 — mencadangkan satu unit stok terakhir

**Metadata.** US-INV-001; P0; 5 poin relatif; Backend Engineer; IN_REVIEW; usulan sprint P2-14; target branch feat/fg14-task-inv-001-inventory.
**Tujuan/nilai bisnis.** mencadangkan satu unit stok terakhir; stok tersedia nol dan stok fisik tetap satu.
**Dependensi.** FG-13; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-14-inventory/README.md; flow UF-INV-001; BDD BDD-INV-005, BDD-INV-001, BDD-INV-002, BDD-INV-003, BDD-INV-004; rules BR-INV-001, BR-INV-002, BR-INV-003, BR-INV-004.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/inventory/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/inventory/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** stock_balances; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** US-INV-001 diterima bila USER dapat mencadangkan satu unit stok terakhir dan sistem membuktikan stok tersedia nol dan stok fisik tetap satu. Jika stok telah dicadangkan pesanan lain, tidak ada efek parsial. Aktor/tenant tanpa izin ditolak; retry dengan ID sama tidak menggandakan efek.
**Unit/integration/E2E/performance tests.** UT UT-INV-001; IT IT-INV-001; E2E E2E-INV-001; K6 K6-INV-001.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/tenant; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti tenant/keamanan, reviewer dan risiko tersisa.

### TASK-INV-002 — melepas reservasi stok yang tidak lagi diperlukan

**Metadata.** US-INV-002; P0; 3 poin relatif; Backend Engineer; IN_REVIEW; usulan sprint P2-02; target branch feat/fg14-task-inv-002-release-an-unused-stock-reservat.
**Tujuan/nilai bisnis.** melepas reservasi stok yang tidak lagi diperlukan; stok tersedia bertambah satu kali dan riwayat pergerakan tetap utuh.
**Dependensi.** FG-13; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-14-inventory/USER-FLOWS.md; flow UF-INV-002; BDD BDD-INV-006, BDD-INV-007; rules BR-INV-001, BR-INV-002, BR-INV-003, BR-INV-004.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/inventory/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/inventory/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** stock_balances; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** UF-INV-002 terpenuhi bila USER dapat melepas reservasi stok yang tidak lagi diperlukan dan hasilnya stok tersedia bertambah satu kali dan riwayat pergerakan tetap utuh. Jika reservasi telah dipenuhi atau sudah dilepas, state tetap utuh; operasi mematuhi scope dan tidak menggandakan efek.
**Unit/integration/E2E/performance tests.** UT UT-INV-002; IT IT-INV-002; E2E E2E-INV-002; K6 K6-INV-002.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/tenant; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti tenant/keamanan, reviewer dan risiko tersisa.

### TASK-INV-003 — memindahkan stok antar lokasi

**Metadata.** US-INV-003; P0; 3 poin relatif; Backend Engineer; IN_REVIEW; usulan sprint P2-03; target branch feat/fg14-task-inv-003-stock-transfer.
**Tujuan/nilai bisnis.** memindahkan stok antar lokasi; mutasi keluar dan masuk seimbang dalam satu transaksi dan riwayat tetap utuh.
**Dependensi.** FG-13; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-14-inventory/USER-FLOWS.md; flow UF-INV-003; BDD BDD-INV-008, BDD-INV-009; rules BR-INV-001, BR-INV-002, BR-INV-003, BR-INV-004.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/inventory/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/inventory/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** stock_balances; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** REQ-INV-003 terpenuhi bila USER dapat memindahkan stok antar lokasi dan hasilnya mutasi keluar dan masuk seimbang dalam satu transaksi dan riwayat tetap utuh. Bila lokasi tujuan tidak aktif atau stok tersedia tidak cukup, kondisi sebelum operasi tetap utuh dan tidak ada efek ganda.
**Unit/integration/E2E/performance tests.** UT UT-INV-003; IT IT-INV-003; E2E E2E-INV-003; K6 K6-INV-003.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/tenant; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti tenant/keamanan, reviewer dan risiko tersisa.

### TASK-INV-004 — merekonsiliasi jumlah fisik dengan saldo stok

**Metadata.** US-INV-004; P0; 3 poin relatif; Backend Engineer; IN_REVIEW; usulan sprint P2-04; target branch feat/fg14-task-inv-004-stock-reconciliation.
**Tujuan/nilai bisnis.** merekonsiliasi jumlah fisik dengan saldo stok; selisih menghasilkan adjustment terlacak tanpa menghapus riwayat pergerakan.
**Dependensi.** FG-13; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-14-inventory/USER-FLOWS.md; flow UF-INV-004; BDD BDD-INV-010, BDD-INV-011; rules BR-INV-001, BR-INV-002, BR-INV-003, BR-INV-004.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/inventory/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/inventory/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** stock_balances; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** REQ-INV-004 terpenuhi bila USER dapat merekonsiliasi jumlah fisik dengan saldo stok dan hasilnya selisih menghasilkan adjustment terlacak tanpa menghapus riwayat pergerakan. Bila hitung fisik belum disetujui atau saldo berubah sejak pembacaan, kondisi sebelum operasi tetap utuh dan tidak ada efek ganda.
**Unit/integration/E2E/performance tests.** UT UT-INV-004; IT IT-INV-004; E2E E2E-INV-004; K6 K6-INV-004.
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
