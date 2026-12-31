# FG-27 · Rencana implementasi

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-KGR-001 · PM · relasi menyertakan bukti yang dapat dibuka
- TASK-KGR-002 · PM · tautan graph dibuat setelah identitas dan bukti dipastikan

## Metadata fitur

- BUSINESS KNOWLEDGE GRAPH; domain KGR; fase P04; P0; cakupan CORE.
- Spesifikasi DRAFT; implementasi NOT_STARTED; database PLANNED; pengujian SPECIFIED. Peran pemilik: AI Engineer.
- Ini rencana pekerjaan mendatang, bukan bukti task dimulai atau feature selesai.

## Tujuan, pengguna, masalah, dan nilai bisnis

Tujuan: menautkan produk ke sumber pengetahuan. Aktor sasaran: USER. Nilai bisnis dan kriteria penerimaan terperinci dicatat pada setiap story di bawah.

## Cakupan inti, lanjutan, dan tingkat lanjut

- CORE: menautkan produk ke sumber pengetahuan [CAP-KGR-001], Business entities [CAP-KGR-002], Business relationships [CAP-KGR-003], Relationship types [CAP-KGR-004], Relationship evidence [CAP-KGR-005], Entity resolution [CAP-KGR-006], Relationship traversal [CAP-KGR-007], Relationship update [CAP-KGR-008], Graph consistency [CAP-KGR-009], Context retrieval [CAP-KGR-010].
- EXTENDED: tidak ada capability yang tercatat.
- ADVANCED: tidak ada capability yang tercatat.
- EXPERIMENTAL: tidak ada capability yang tercatat.

## Prasyarat, kondisi hasil, dan titik masuk

- Prasyarat: aktor terautentikasi bila diperlukan, tenant aktif, input valid, dan provider pada hard dependency telah lulus acceptance untuk capability/data yang diwajibkan. Edge khusus kontrak hanya menahan integrasi runtime.
- Kondisi hasil: hasil teramati sesuai acceptance; efek tersimpan tetap dimiliki dan berversi; penolakan tidak meninggalkan efek parsial.
- Titik masuk: UF-KGR-001, UF-KGR-002; API API-KGR-001, API-KGR-002. Readiness dan fallback edge tercatat di dependencies.json.

## Alur utama, alternatif, kegagalan, dan pemulihan

- Alur utama: mulai dari flow yang tercatat; validasi aktor/tenant, input dan revisi aktif; jalankan operasi yang diterima; kembalikan hasil, status dan sumber.
- Alur alternatif: duplikasi, input opsional, perubahan versi, baris parsial atau objek yang sudah ada mengikuti acceptance story dan aturan bisnis.
- Kegagalan: input tidak valid, data lama, data provider hilang, tenant berbeda, aktor ditolak dan konflik concurrency menghasilkan error eksplisit tanpa klaim sukses palsu.
- Pemulihan: retry hanya dengan semantik idempotensi yang disepakati; status transient dapat dicoba ulang; rekonsiliasi sebelum mengulang efek non-idempotent.

## Izin, invariant bisnis, dan transisi state

- Terapkan otorisasi aktor dan kepemilikan tenant di batas HTTP/worker; tolak scope yang tidak dikenal.
- Aturan bisnis: BR-KGR-001, BR-KGR-002; state machine lengkap: SM-KGR-001.
- Definisikan transisi, kegagalan dan pemulihan yang diizinkan dari state machine sebelum implementasi.

## Database, transaksi, API, dan event

- Dependensi hard: FG-26; khusus kontrak: tidak ada.
- Entitas knowledge_relationships; API API-KGR-001, API-KGR-002; event EVT-KGR-001, EVT-KGR-002.
- Baca DATA-MODEL untuk key, FK, constraint, index, retensi dan pola akses. Perubahan schema hanya melalui Alembic; efek/audit/outbox terkait tetap konsisten dalam transaksi.

## Tanggung jawab UI, backend, AI, dan pekerjaan paralel

UI menampilkan status contract dan tidak menentukan kebijakan domain. Backend memiliki validasi batas, akses tenant dan persistence. AI hanya mengambil evidence atau mengusulkan aksi jika termasuk scope; aksi kritis tetap melalui approval. Producer dan consumer dapat mengerjakan schema/test paralel setelah field/error dibekukan; integrasi runtime menunggu provider acceptance dan contract test.

## Pengujian, keamanan, performa, dan observabilitas

- BDD: BDD-KGR-001, BDD-KGR-002, BDD-KGR-003, BDD-KGR-004, BDD-KGR-005, BDD-KGR-006; task test IDs below and full plan in TEST-PLAN.md.
- Test authorization, tenant mismatch, invalid input, idempotency, audit, failure and recovery as applicable.
- Skenario K6 masih berupa rencana, bukan hasil ukur; tetapkan workload dan baseline representatif sebelum menentukan ambang.
- Observe request ID, stable error, lifecycle/audit event and domain metric; do not log credentials or sensitive payloads.

## Kriteria penerimaan, Definition of Ready, dan Definition of Done

Acceptance setiap task di bawah menunjukkan hasil teramati dan batas kegagalannya. DoR memerlukan dependency siap, data/contract dibekukan, model tenant/izin, test, estimasi, owner, rollback dan branch ditinjau. DoD memerlukan pemeriksaan Docker aktual, acceptance evidence, dokumen/contract tersinkron dan reviewer wajib. Lihat docs/10-project-management/DEFINITION-OF-READY.md dan DEFINITION-OF-DONE.md.

## Rencana task


### TASK-KGR-001 — menautkan produk ke sumber pengetahuan

**Metadata.** US-KGR-001; P0; 5 poin relatif; AI Engineer; NOT_STARTED; usulan sprint P4-27; target branch feat/fg27-task-kgr-001-knowledge-graph.
**Tujuan/nilai bisnis.** menautkan produk ke sumber pengetahuan; relasi menyertakan bukti yang dapat dibuka.
**Dependensi.** FG-26; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-27-knowledge-graph/README.md; flow UF-KGR-001; BDD BDD-KGR-001, BDD-KGR-002, BDD-KGR-003, BDD-KGR-004; rules BR-KGR-001, BR-KGR-002.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/knowledge/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/knowledge-graph/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** knowledge_relationships; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** US-KGR-001 diterima bila USER dapat menautkan produk ke sumber pengetahuan dan sistem membuktikan relasi menyertakan bukti yang dapat dibuka. Jika simpul tujuan sudah diarsipkan, tidak ada efek parsial. Aktor/tenant tanpa izin ditolak; retry dengan ID sama tidak menggandakan efek.
**Unit/integration/E2E/performance tests.** UT UT-KGR-001; IT IT-KGR-001; E2E E2E-KGR-001; K6 K6-KGR-001.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/tenant; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti tenant/keamanan, reviewer dan risiko tersisa.

### TASK-KGR-002 — memastikan entitas produk yang ambigu

**Metadata.** US-KGR-002; P0; 3 poin relatif; AI Engineer; NOT_STARTED; usulan sprint P4-02; target branch feat/fg27-task-kgr-002-resolve-an-ambiguous-product-ent.
**Tujuan/nilai bisnis.** memastikan entitas produk yang ambigu; tautan graph dibuat setelah identitas dan bukti dipastikan.
**Dependensi.** FG-26; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-27-knowledge-graph/USER-FLOWS.md; flow UF-KGR-002; BDD BDD-KGR-005, BDD-KGR-006; rules BR-KGR-001, BR-KGR-002.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/knowledge/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/knowledge-graph/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** knowledge_relationships; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** UF-KGR-002 terpenuhi bila USER dapat memastikan entitas produk yang ambigu dan hasilnya tautan graph dibuat setelah identitas dan bukti dipastikan. Jika entitas kandidat tidak dapat dibedakan, kondisi sebelumnya tetap utuh; retry tidak menggandakan efek.
**Unit/integration/E2E/performance tests.** UT UT-KGR-002; IT IT-KGR-002; E2E E2E-KGR-002; K6 K6-KGR-002.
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
