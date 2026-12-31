# FG-22 · Rencana implementasi

USER mengonfirmasi payload sendiri. Risiko tinggi memerlukan autentikasi ulang. Otorisasi independen eksternal tetap wajib.

- TASK-APR-001 · D1 · keputusan terikat pada versi payload dan identitas USER
- TASK-APR-002 · D1 · penolakan atau revisi tercatat dengan alasan dan versi sumber tanpa eksekusi

## Metadata fitur

- HUMAN-IN-THE-LOOP AND APPROVAL; domain APR; fase P05; P0; cakupan CORE.
- Spesifikasi DRAFT; implementasi NOT_STARTED; database PLANNED; pengujian SPECIFIED. Peran pemilik: Backend Engineer.
- Ini rencana pekerjaan mendatang, bukan bukti task dimulai atau feature selesai.

## Tujuan, pengguna, masalah, dan nilai bisnis

Tujuan: meninjau dan mengonfirmasi atau menolak usulan AI. Aktor sasaran: USER. Nilai bisnis dan kriteria penerimaan terperinci dicatat pada setiap story di bawah.

## Cakupan inti, lanjutan, dan tingkat lanjut

- CORE: meninjau dan mengonfirmasi atau menolak usulan AI [CAP-APR-001], Approval request [CAP-APR-002], Approval detail [CAP-APR-003], Evidence preview [CAP-APR-004], Risk preview [CAP-APR-005], Cost preview [CAP-APR-006], Approval decision [CAP-APR-007], Rejection [CAP-APR-008], Revision request [CAP-APR-009], Resubmission [CAP-APR-010], Expiration [CAP-APR-011], Reconfirmation [CAP-APR-012], Approval history [CAP-APR-013], Approval cancellation [CAP-APR-015], Bind approval to a specific action version [CAP-APR-016], Bind approval to a reviewed payload [CAP-APR-017], Record the confirming USER identity [CAP-APR-018], Record the relevant policy version [CAP-APR-019], Invalidate expired approvals [CAP-APR-023].
- EXTENDED: tidak ada capability yang tercatat.
- ADVANCED: tidak ada capability yang tercatat.
- EXPERIMENTAL: tidak ada capability yang tercatat.

## Prasyarat, kondisi hasil, dan titik masuk

- Prasyarat: USER terautentikasi dengan akun aktif, bisnis sendiri diresolusi server-side, input valid, dan provider pada hard dependency telah lulus acceptance untuk capability/data yang diwajibkan. Edge khusus kontrak hanya menahan integrasi runtime.
- Kondisi hasil: hasil teramati sesuai acceptance; efek tersimpan tetap dimiliki dan berversi; penolakan tidak meninggalkan efek parsial.
- Titik masuk: UF-APR-001, UF-APR-002; API API-APR-001, API-APR-002. Readiness dan fallback edge tercatat di dependencies.json.

## Alur utama, alternatif, kegagalan, dan pemulihan

- Alur utama: AI mengusulkan tindakan. USER meninjau kartu persetujuan lalu mengonfirmasi atau menolak payload. Sistem memvalidasi identitas USER, status akun, kepemilikan bisnis, kebijakan, versi payload, dan integritas. Sistem mengeksekusi hanya ketika berwenang, mencatat hasil, dan memverifikasi outcome.
- Alur alternatif: duplikasi, input opsional, perubahan versi, baris parsial atau objek yang sudah ada mengikuti acceptance story dan aturan bisnis.
- Kegagalan: input tidak valid, data lama, data provider hilang, tenant berbeda, aktor ditolak dan konflik concurrency menghasilkan error eksplisit tanpa klaim sukses palsu.
- Pemulihan: retry hanya dengan semantik idempotensi yang disepakati; status transient dapat dicoba ulang; rekonsiliasi sebelum mengulang efek non-idempotent.

## Izin, invariant bisnis, dan transisi state

- Terapkan identitas USER, status akun, kepemilikan bisnis, entitlement, kebijakan, payload, dan idempotensi di batas HTTP/worker. Tolak USER lain, ADMIN, scope yang tidak dikenal, dan akun suspended sebelum efek.
- Aturan bisnis: BR-APR-001, BR-APR-002; state machine lengkap: SM-APR-001.
- Definisikan transisi, kegagalan dan pemulihan yang diizinkan dari state machine sebelum implementasi.

## Database, transaksi, API, dan event

- Dependensi hard: FG-21, FG-34; khusus kontrak: tidak ada.
- Entitas approval_decisions; API API-APR-001, API-APR-002; event EVT-APR-001, EVT-APR-002.
- Baca DATA-MODEL untuk key, FK, constraint, index, retensi dan pola akses. Perubahan schema hanya melalui Alembic; efek/audit/outbox terkait tetap konsisten dalam transaksi.

## Tanggung jawab UI, backend, AI, dan pekerjaan paralel

UI menampilkan kartu persetujuan dan status contract tanpa menentukan kebijakan domain. Backend memiliki validasi batas, kepemilikan bisnis, dan persistence. AI hanya mengusulkan tindakan dan tidak dapat mengonfirmasi atau memberi otorisasi kepada dirinya sendiri. Boundary eksekusi memvalidasi ulang konfirmasi USER sebelum efek eksternal. Producer dan consumer dapat mengerjakan schema/test paralel setelah field/error dibekukan. Integrasi runtime menunggu provider acceptance dan contract test.

## Pengujian, keamanan, performa, dan observabilitas

- BDD: BDD-APR-001, BDD-APR-002, BDD-APR-003, BDD-APR-004, BDD-APR-005, BDD-APR-006, BDD-APR-007, BDD-APR-008, BDD-APR-009, BDD-APR-010, BDD-APR-011. Task test IDs below and full plan in TEST-PLAN.md.
- Test correct USER confirmation, cross-USER and ADMIN denial, expiration, payload changes, cancellation, idempotency, suspended accounts, audit, failure, recovery, and outcome verification.
- Skenario K6 masih berupa rencana, bukan hasil ukur; tetapkan workload dan baseline representatif sebelum menentukan ambang.
- Observe request ID, stable error, lifecycle/audit event and domain metric; do not log credentials or sensitive payloads.

## Kriteria penerimaan, Definition of Ready, dan Definition of Done

Acceptance setiap task di bawah menunjukkan hasil teramati dan batas kegagalannya. DoR memerlukan dependency siap, data/contract dibekukan, model bisnis/otorisasi, test, estimasi, owner, rollback dan branch ditinjau. DoD memerlukan pemeriksaan Docker aktual, acceptance evidence, dokumen/contract tersinkron dan reviewer wajib. Lihat docs/10-project-management/DEFINITION-OF-READY.md dan DEFINITION-OF-DONE.md.

## Rencana task


### TASK-APR-001 — meninjau dan mengonfirmasi atau menolak usulan AI

**Metadata.** US-APR-001; P0; 5 poin relatif; Backend Engineer; NOT_STARTED; usulan sprint P5-22; target branch feat/fg22-task-apr-001-approval.
**Tujuan/nilai bisnis.** meninjau dan mengonfirmasi atau menolak usulan AI; keputusan terikat pada versi payload dan identitas USER.
**Dependensi.** FG-21, FG-34; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-22-approval/README.md; flow UF-APR-001; BDD BDD-APR-001, BDD-APR-002, BDD-APR-003, BDD-APR-004, BDD-APR-005, BDD-APR-008, BDD-APR-009, BDD-APR-010, BDD-APR-011; rules BR-APR-001, BR-APR-002.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/approvals/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/approval/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** approval_decisions; exact fields/constraints from DATA-MODEL; business scoped from the verified USER session; schema change via Alembic only.
**Kriteria penerimaan.** US-APR-001 diterima bila USER dapat meninjau dan mengonfirmasi atau menolak usulan AI dan sistem membuktikan keputusan terikat pada versi payload dan identitas USER. USER lain, ADMIN, akun suspended, konfirmasi kedaluwarsa, payload berubah, dan tindakan canceled ditolak tanpa efek parsial. Retry dengan ID sama tidak menggandakan efek. Sistem mencatat hasil dan memverifikasi outcome.
**Unit/integration/E2E/performance tests.** UT UT-APR-001; IT IT-APR-001; E2E E2E-APR-001; K6 K6-APR-001.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/kepemilikan bisnis; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti kepemilikan bisnis/keamanan, reviewer dan risiko tersisa.

### TASK-APR-002 — menolak atau meminta revisi atas usulan yang belum layak

**Metadata.** US-APR-002; P0; 3 poin relatif; Backend Engineer; NOT_STARTED; usulan sprint P5-02; target branch feat/fg22-task-apr-002-request-revision-of-an-unsuitabl.
**Tujuan/nilai bisnis.** menolak atau meminta revisi atas usulan yang belum layak; usulan kembali ke status revisi dengan alasan dan versi sumber tanpa eksekusi.
**Dependensi.** FG-21, FG-34; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-22-approval/USER-FLOWS.md; flow UF-APR-002; BDD BDD-APR-004, BDD-APR-006, BDD-APR-007; rules BR-APR-001, BR-APR-002.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/approvals/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/approval/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** approval_decisions; exact fields/constraints from DATA-MODEL; business scoped from the verified USER session; schema change via Alembic only.
**Kriteria penerimaan.** UF-APR-002 terpenuhi bila USER dapat menolak atau meminta revisi atas usulan yang belum layak dan hasilnya usulan kembali ke status revisi dengan alasan dan versi sumber tanpa eksekusi. Jika identitas USER tidak sesuai, akun tidak aktif, atau usulan kedaluwarsa, kondisi sebelumnya tetap utuh. Retry tidak menggandakan efek.
**Unit/integration/E2E/performance tests.** UT UT-APR-002; IT IT-APR-002; E2E E2E-APR-002; K6 K6-APR-002.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/kepemilikan bisnis; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti kepemilikan bisnis/keamanan, reviewer dan risiko tersisa.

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

Saat gagal, hentikan traffic pada jalur terdampak dan pulihkan revision aplikasi sebelumnya. Jangan hapus data durable. Rollback migration hanya bila terbukti reversible dan aman bagi data; jika tidak, buat migration korektif. Bukti wajib: command/output aktual, observasi acceptance, diff contract/schema, bukti kepemilikan bisnis/keamanan, review dan risiko residual.

## Batas scope

Rencana saja; jangan membuat module, route, branch, migration, atau test mendatang.
