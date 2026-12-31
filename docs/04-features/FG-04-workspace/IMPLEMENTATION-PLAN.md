# FG-04 · Rencana implementasi

Bisnis Saya. D1 menentukan bisnis dari sesi. WSP-001 dan WSP-002 hanya arsip.


- TASK-BIZ-001 · D1 · Dua registrasi serentak menghasilkan satu bisnis, akses silang ditolak
- TASK-PRF-001 · D1 · Profil tersimpan tanpa pemilih slug, undangan dan rute ganti bisnis ditutup
- TASK-ISO-001 · D1 · Konflik multi-bisnis masuk karantina, transaksi lama utuh dan RLS menolak akun kedua
- TASK-BIZ-001 · D1 · Provisioning dan resolusi bisnis tunggal · `feat/fg04-task-biz-001-business`
- TASK-PRF-001 · D1 · Bisnis Saya dan navigasi USER · `feat/fg04-task-prf-001-profile`
- TASK-ISO-001 · D1 · Migrasi kepemilikan dan RLS · `feat/fg04-task-iso-001-isolation`

## Arsip sebelum migrasi dan referensi ID

## Metadata fitur

- WORKSPACE AND ORGANIZATION; domain WSP; fase P01; P0; cakupan CORE.
- Spesifikasi DRAFT; implementasi NOT_STARTED; database PLANNED; pengujian SPECIFIED. Peran pemilik: Backend Engineer.
- Ini rencana pekerjaan mendatang, bukan bukti task dimulai atau feature selesai.

## Tujuan, pengguna, masalah, dan nilai bisnis

Tujuan: memilih ruang kerja berdasarkan slug. Aktor sasaran: pemilik. Nilai bisnis dan kriteria penerimaan terperinci dicatat pada setiap story di bawah.

## Cakupan inti, lanjutan, dan tingkat lanjut

- CORE: memilih ruang kerja berdasarkan slug [CAP-WSP-001], Create workspace [CAP-WSP-002], Select workspace [CAP-WSP-003], Switch workspace [CAP-WSP-004], Update business identity [CAP-WSP-005], Configure business profile [CAP-WSP-006], Configure currency [CAP-WSP-007], Configure timezone [CAP-WSP-008], Configure business hours [CAP-WSP-009], Configure branch [CAP-WSP-010], View members [CAP-WSP-011], Manage ownership [CAP-WSP-012], Archive inactive workspace [CAP-WSP-013].
- EXTENDED: Multiple branches [CAP-WSP-014], Workspace duplication with controlled data selection [CAP-WSP-015], Organization hierarchy [CAP-WSP-016], Cross-branch reporting [CAP-WSP-017].
- ADVANCED: tidak ada capability yang tercatat.
- EXPERIMENTAL: tidak ada capability yang tercatat.

## Prasyarat, kondisi hasil, dan titik masuk

- Prasyarat: aktor terautentikasi bila diperlukan, tenant aktif, input valid, dan provider pada hard dependency telah lulus acceptance untuk capability/data yang diwajibkan. Edge khusus kontrak hanya menahan integrasi runtime.
- Kondisi hasil: hasil teramati sesuai acceptance; efek tersimpan tetap dimiliki dan berversi; penolakan tidak meninggalkan efek parsial.
- Titik masuk: UF-WSP-001, UF-WSP-002; API API-WSP-001, API-WSP-002. Readiness dan fallback edge tercatat di dependencies.json.

## Alur utama, alternatif, kegagalan, dan pemulihan

- Alur utama: mulai dari flow yang tercatat; validasi aktor/tenant, input dan revisi aktif; jalankan operasi yang diterima; kembalikan hasil, status dan sumber.
- Alur alternatif: duplikasi, input opsional, perubahan versi, baris parsial atau objek yang sudah ada mengikuti acceptance story dan aturan bisnis.
- Kegagalan: input tidak valid, data lama, data provider hilang, tenant berbeda, aktor ditolak dan konflik concurrency menghasilkan error eksplisit tanpa klaim sukses palsu.
- Pemulihan: retry hanya dengan semantik idempotensi yang disepakati; status transient dapat dicoba ulang; rekonsiliasi sebelum mengulang efek non-idempotent.

## Izin, invariant bisnis, dan transisi state

- Terapkan otorisasi aktor dan kepemilikan tenant di batas HTTP/worker; tolak scope yang tidak dikenal.
- Aturan bisnis: BR-WSP-001, BR-WSP-002; state machine lengkap: SM-WSP-001.
- Definisikan transisi, kegagalan dan pemulihan yang diizinkan dari state machine sebelum implementasi.

## Database, transaksi, API, dan event

- Dependensi hard: FG-02; khusus kontrak: tidak ada.
- Entitas tenants; API API-WSP-001, API-WSP-002; event EVT-WSP-001, EVT-WSP-002.
- Baca DATA-MODEL untuk key, FK, constraint, index, retensi dan pola akses. Perubahan schema hanya melalui Alembic; efek/audit/outbox terkait tetap konsisten dalam transaksi.

## Tanggung jawab UI, backend, AI, dan pekerjaan paralel

UI menampilkan status contract dan tidak menentukan kebijakan domain. Backend memiliki validasi batas, akses tenant dan persistence. AI hanya mengambil evidence atau mengusulkan aksi jika termasuk scope; aksi kritis tetap melalui approval. Producer dan consumer dapat mengerjakan schema/test paralel setelah field/error dibekukan; integrasi runtime menunggu provider acceptance dan contract test.

## Pengujian, keamanan, performa, dan observabilitas

- BDD: BDD-WSP-001, BDD-WSP-002, BDD-WSP-003, BDD-WSP-004, BDD-WSP-005, BDD-WSP-006; task test IDs below and full plan in TEST-PLAN.md.
- Test authorization, tenant mismatch, invalid input, idempotency, audit, failure and recovery as applicable.
- Skenario K6 masih berupa rencana, bukan hasil ukur; tetapkan workload dan baseline representatif sebelum menentukan ambang.
- Observe request ID, stable error, lifecycle/audit event and domain metric; do not log credentials or sensitive payloads.

## Kriteria penerimaan, Definition of Ready, dan Definition of Done

Acceptance setiap task di bawah menunjukkan hasil teramati dan batas kegagalannya. DoR memerlukan dependency siap, data/contract dibekukan, model tenant/izin, test, estimasi, owner, rollback dan branch ditinjau. DoD memerlukan pemeriksaan Docker aktual, acceptance evidence, dokumen/contract tersinkron dan reviewer wajib. Lihat docs/10-project-management/DEFINITION-OF-READY.md dan DEFINITION-OF-DONE.md.

## Rencana task


### TASK-WSP-001 — memilih ruang kerja berdasarkan slug

**Metadata.** US-WSP-001; P0; 5 poin relatif; Backend Engineer; NOT_STARTED; usulan sprint P1-04; target branch feat/fg04-task-wsp-001-workspace.
**Tujuan/nilai bisnis.** memilih ruang kerja berdasarkan slug; hanya data ruang kerja terpilih yang tampil.
**Dependensi.** FG-02; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-04-workspace/README.md; flow UF-WSP-001; BDD BDD-WSP-001, BDD-WSP-002, BDD-WSP-003, BDD-WSP-004; rules BR-WSP-001, BR-WSP-002.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/accounts/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/workspace/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** tenants; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** US-WSP-001 diterima bila pemilik dapat memilih ruang kerja berdasarkan slug dan sistem membuktikan hanya data ruang kerja terpilih yang tampil. Jika keanggotaan dicabut, tidak ada efek parsial. Aktor/tenant tanpa izin ditolak; retry dengan ID sama tidak menggandakan efek.
**Unit/integration/E2E/performance tests.** UT UT-WSP-001; IT IT-WSP-001; E2E E2E-WSP-001; K6 K6-WSP-001.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/tenant; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti tenant/keamanan, reviewer dan risiko tersisa.

### TASK-WSP-002 — berpindah ruang kerja aktif

**Metadata.** US-WSP-002; P0; 3 poin relatif; Backend Engineer; NOT_STARTED; usulan sprint P1-02; target branch feat/fg04-task-wsp-002-switch-active-workspace.
**Tujuan/nilai bisnis.** berpindah ruang kerja aktif; pembacaan berikutnya memakai ruang kerja yang dipilih.
**Dependensi.** FG-02; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-04-workspace/USER-FLOWS.md; flow UF-WSP-002; BDD BDD-WSP-005, BDD-WSP-006; rules BR-WSP-001, BR-WSP-002.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/accounts/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/workspace/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** tenants; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** UF-WSP-002 terpenuhi bila pemilik dapat berpindah ruang kerja aktif dan hasilnya pembacaan berikutnya memakai ruang kerja yang dipilih. Jika slug tidak dikenal atau keanggotaan telah dicabut, kondisi sebelumnya tetap utuh; retry tidak menggandakan efek.
**Unit/integration/E2E/performance tests.** UT UT-WSP-002; IT IT-WSP-002; E2E E2E-WSP-002; K6 K6-WSP-002.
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
