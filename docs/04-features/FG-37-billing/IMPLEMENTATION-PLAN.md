# FG-37 · Rencana implementasi

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-BIL-001 · D3 · sisa kuota memakai hak paket periode aktif
- TASK-BIL-002 · D3 · aksi di atas kuota ditolak dengan informasi pemakaian dan pilihan paket
- TASK-PLN-001 · D3 · Versi harga lama tetap dapat diaudit dan paket tidak mengubah peran
- TASK-SUB-001 · D3 · Periode aktif tidak bertumpuk dan perubahan paket berlaku pada waktu efektif
- TASK-PAY-001 · D3 · Callback sah ganda atau terlambat tidak menggandakan pembayaran
- TASK-MTR-001 · D3 · Permintaan serentak tidak melampaui batas dan retry dihitung sekali

## Metadata fitur

- BILLING, SUBSCRIPTIONS AND RESOURCE MANAGEMENT; domain BIL; fase P08; P0; cakupan CORE.
- Spesifikasi DRAFT; implementasi IN_PROGRESS; database PLANNED; pengujian SPECIFIED. Peran pemilik: Backend Engineer.
- Plans masuk `master` di `a7f9c33`. SUB dan MTR tersedia pada `a466884`. D3 melengkapi halaman `/billing`, [konteks FG-04](DEPENDENCIES.md#dep-bil-001) dan [kontrak](CONTRACTS.md#api-sub-001) tanpa mengganti integrasi kuota PM. Terapkan migrasi `d59a7314c8ef` setelah `c4f9a2d81e73` sebelum merilis API baru, kemudian rilis web.

## Tujuan, pengguna, masalah, dan nilai bisnis

Tujuan: memeriksa konsumsi kuota bulanan. Aktor sasaran: USER. Nilai bisnis dan kriteria penerimaan terperinci dicatat pada setiap story di bawah.

## Cakupan inti, lanjutan, dan tingkat lanjut

- CORE: memeriksa konsumsi kuota bulanan [CAP-BIL-001], Plan registry [CAP-BIL-002], Plan selection [CAP-BIL-003], Entitlements [CAP-BIL-004], Resource usage [CAP-BIL-005], AI usage tracking [CAP-BIL-006], Storage usage [CAP-BIL-007], Quota visibility [CAP-BIL-008], Subscription status [CAP-BIL-009], Usage history [CAP-BIL-010], Limit handling [CAP-BIL-011].
- EXTENDED: Payment gateway [CAP-BIL-012], Subscription renewal [CAP-BIL-013], Billing invoices [CAP-BIL-014], Plan upgrade [CAP-BIL-015], Plan downgrade [CAP-BIL-016], Payment recovery [CAP-BIL-017].
- ADVANCED: tidak ada capability yang tercatat.
- EXPERIMENTAL: tidak ada capability yang tercatat.

## Prasyarat, kondisi hasil, dan titik masuk

- Prasyarat: aktor terautentikasi bila diperlukan, tenant aktif, input valid, dan provider pada hard dependency telah lulus acceptance untuk capability/data yang diwajibkan. Edge khusus kontrak hanya menahan integrasi runtime.
- Kondisi hasil: hasil teramati sesuai acceptance; efek tersimpan tetap dimiliki dan berversi; penolakan tidak meninggalkan efek parsial.
- Titik masuk: UF-BIL-001, UF-BIL-002; API API-BIL-001, API-BIL-002. Readiness dan fallback edge tercatat di dependencies.json.

## Alur utama, alternatif, kegagalan, dan pemulihan

- Alur utama: mulai dari flow yang tercatat; validasi aktor/tenant, input dan revisi aktif; jalankan operasi yang diterima; kembalikan hasil, status dan sumber.
- Alur alternatif: duplikasi, input opsional, perubahan versi, baris parsial atau objek yang sudah ada mengikuti acceptance story dan aturan bisnis.
- Kegagalan: input tidak valid, data lama, data provider hilang, tenant berbeda, aktor ditolak dan konflik concurrency menghasilkan error eksplisit tanpa klaim sukses palsu.
- Pemulihan: retry hanya dengan semantik idempotensi yang disepakati; status transient dapat dicoba ulang; rekonsiliasi sebelum mengulang efek non-idempotent.

## Izin, invariant bisnis, dan transisi state

- Terapkan otorisasi aktor dan kepemilikan tenant di batas HTTP/worker; tolak scope yang tidak dikenal.
- Aturan bisnis: BR-BIL-001, BR-BIL-002; state machine lengkap: SM-BIL-001.
- Definisikan transisi, kegagalan dan pemulihan yang diizinkan dari state machine sebelum implementasi.

## Database, transaksi, API, dan event

- Dependensi hard: FG-04; khusus kontrak: tidak ada.
- Entitas usage_records; API API-BIL-001, API-BIL-002; event EVT-BIL-001, EVT-BIL-002.
- Baca DATA-MODEL untuk key, FK, constraint, index, retensi dan pola akses. Perubahan schema hanya melalui Alembic; efek/audit/outbox terkait tetap konsisten dalam transaksi.

## Tanggung jawab UI, backend, AI, dan pekerjaan paralel

UI menampilkan status contract dan tidak menentukan kebijakan domain. Backend memiliki validasi batas, akses tenant dan persistence. AI hanya mengambil evidence atau mengusulkan aksi jika termasuk scope; aksi kritis tetap melalui approval. Producer dan consumer dapat mengerjakan schema/test paralel setelah field/error dibekukan; integrasi runtime menunggu provider acceptance dan contract test.

## Pengujian, keamanan, performa, dan observabilitas

- BDD: BDD-BIL-001, BDD-BIL-002, BDD-BIL-003, BDD-BIL-004, BDD-BIL-005, BDD-BIL-006; task test IDs below and full plan in TEST-PLAN.md.
- Test authorization, tenant mismatch, invalid input, idempotency, audit, failure and recovery as applicable.
- Skenario K6 masih berupa rencana, bukan hasil ukur; tetapkan workload dan baseline representatif sebelum menentukan ambang.
- Observe request ID, stable error, lifecycle/audit event and domain metric; do not log credentials or sensitive payloads.

## Kriteria penerimaan, Definition of Ready, dan Definition of Done

Acceptance setiap task di bawah menunjukkan hasil teramati dan batas kegagalannya. DoR memerlukan dependency siap, data/contract dibekukan, model tenant/izin, test, estimasi, owner, rollback dan branch ditinjau. DoD memerlukan pemeriksaan Docker aktual, acceptance evidence, dokumen/contract tersinkron dan reviewer wajib. Lihat docs/10-project-management/DEFINITION-OF-READY.md dan DEFINITION-OF-DONE.md.

## Rencana task


### TASK-BIL-001 — memeriksa konsumsi kuota bulanan

**Metadata.** US-BIL-001; P0; 5 poin relatif; Backend Engineer; NOT_STARTED; usulan sprint P8-37; target branch feat/fg37-task-bil-001-billing.
**Tujuan/nilai bisnis.** memeriksa konsumsi kuota bulanan; sisa kuota memakai hak paket periode aktif.
**Dependensi.** FG-04; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-37-billing/README.md; flow UF-BIL-001; BDD BDD-BIL-001, BDD-BIL-002, BDD-BIL-003, BDD-BIL-004; rules BR-BIL-001, BR-BIL-002.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/billing/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/billing/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** usage_records; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** US-BIL-001 diterima bila USER dapat memeriksa konsumsi kuota bulanan dan sistem membuktikan sisa kuota memakai hak paket periode aktif. Jika periode langganan tumpang tindih, tidak ada efek parsial. Aktor/tenant tanpa izin ditolak; retry dengan ID sama tidak menggandakan efek.
**Unit/integration/E2E/performance tests.** UT UT-BIL-001; IT IT-BIL-001; E2E E2E-BIL-001; K6 K6-BIL-001.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/tenant; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti tenant/keamanan, reviewer dan risiko tersisa.

### TASK-BIL-002 — menangani kuota paket yang telah tercapai

**Metadata.** US-BIL-002; P0; 3 poin relatif; Backend Engineer; NOT_STARTED; usulan sprint P8-02; target branch feat/fg37-task-bil-002-handle-a-reached-plan-quota.
**Tujuan/nilai bisnis.** menangani kuota paket yang telah tercapai; aksi di atas kuota ditolak dengan informasi pemakaian dan pilihan paket.
**Dependensi.** FG-04; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-37-billing/USER-FLOWS.md; flow UF-BIL-002; BDD BDD-BIL-005, BDD-BIL-006; rules BR-BIL-001, BR-BIL-002.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/billing/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/billing/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** usage_records; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** UF-BIL-002 terpenuhi bila USER dapat menangani kuota paket yang telah tercapai dan hasilnya aksi di atas kuota ditolak dengan informasi pemakaian dan pilihan paket. Jika meter periode atau hak paket tidak tersedia, kondisi sebelumnya tetap utuh; retry tidak menggandakan efek.
**Unit/integration/E2E/performance tests.** UT UT-BIL-002; IT IT-BIL-002; E2E E2E-BIL-002; K6 K6-BIL-002.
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

- TASK-PLN-001 · D3 · Kelola paket dan hak fitur · `feat/fg37-task-pln-001-plans`

- TASK-SUB-001 · D3 · Terapkan siklus langganan · `feat/fg37-task-sub-001-subscriptions`

- TASK-PAY-001 · D3 · Verifikasi checkout dan faktur · `feat/fg37-task-pay-001-payments`

- TASK-MTR-001 · D3 · Reservasi dan pencatatan kuota · `feat/fg37-task-mtr-001-usage`
