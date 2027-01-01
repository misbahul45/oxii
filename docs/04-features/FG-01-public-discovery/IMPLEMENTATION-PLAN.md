# FG-01 · Rencana implementasi

[Bukti D2](../../11-engineering-loop/D2-EVIDENCE.md) mencatat implementasi lokal, pengujian dan batas penerimaan.

Pengunjung melihat harga per bisnis. Pendaftaran selalu menghasilkan USER.

- TASK-PUB-001 · D2 · tautan pendaftaran tampil tanpa sesi
- TASK-PUB-002 · D2 · tautan panduan dan privasi tampil tanpa sesi

## Metadata fitur

- PUBLIC DISCOVERY; domain PUB; fase P01; P0; cakupan CORE.
- Spesifikasi DRAFT; implementasi IN_REVIEW; database NOT_REQUIRED; pengujian IMPLEMENTED. Peran pemilik: Frontend Engineer.
- Ini rencana pekerjaan mendatang, bukan bukti task dimulai atau feature selesai.

## Tujuan, pengguna, masalah, dan nilai bisnis

Tujuan: membuka ringkasan produk. Aktor sasaran: pengunjung. Nilai bisnis dan kriteria penerimaan terperinci dicatat pada setiap story di bawah.

## Cakupan inti, lanjutan, dan tingkat lanjut

- CORE: membuka ringkasan produk [CAP-PUB-001], Landing experience [CAP-PUB-002], Product overview [CAP-PUB-003], Business problem explanation [CAP-PUB-004], Feature overview [CAP-PUB-005], How it works [CAP-PUB-006], Product trust information [CAP-PUB-007], Registration entry [CAP-PUB-008], Sign-in link [CAP-PUB-009], Help entry [CAP-PUB-010], Privacy information [CAP-PUB-011], Terms information [CAP-PUB-012].
- EXTENDED: Interactive product walkthrough [CAP-PUB-013], Business use cases [CAP-PUB-014], Pricing information [CAP-PUB-015], Product comparison [CAP-PUB-016], Success stories [CAP-PUB-017].
- ADVANCED: tidak ada capability yang tercatat.
- EXPERIMENTAL: tidak ada capability yang tercatat.

## Prasyarat, kondisi hasil, dan titik masuk

- Prasyarat: aktor terautentikasi bila diperlukan, tenant aktif, input valid, dan provider pada hard dependency telah lulus acceptance untuk capability/data yang diwajibkan. Edge khusus kontrak hanya menahan integrasi runtime.
- Kondisi hasil: hasil teramati sesuai acceptance; efek tersimpan tetap dimiliki dan berversi; penolakan tidak meninggalkan efek parsial.
- Titik masuk: UF-PUB-001, UF-PUB-002; API API-PUB-001, API-PUB-002. Readiness dan fallback edge tercatat di dependencies.json.

## Alur utama, alternatif, kegagalan, dan pemulihan

- Alur utama: mulai dari flow yang tercatat; validasi aktor/tenant, input dan revisi aktif; jalankan operasi yang diterima; kembalikan hasil, status dan sumber.
- Alur alternatif: duplikasi, input opsional, perubahan versi, baris parsial atau objek yang sudah ada mengikuti acceptance story dan aturan bisnis.
- Kegagalan: input tidak valid, data lama, data provider hilang, tenant berbeda, aktor ditolak dan konflik concurrency menghasilkan error eksplisit tanpa klaim sukses palsu.
- Pemulihan: retry hanya dengan semantik idempotensi yang disepakati; status transient dapat dicoba ulang; rekonsiliasi sebelum mengulang efek non-idempotent.

## Izin, invariant bisnis, dan transisi state

- Terapkan otorisasi aktor dan kepemilikan tenant di batas HTTP/worker; tolak scope yang tidak dikenal.
- Aturan bisnis: BR-PUB-001, BR-PUB-002; state machine lengkap: SM-PUB-001.
- Definisikan transisi, kegagalan dan pemulihan yang diizinkan dari state machine sebelum implementasi.

## Database, transaksi, API, dan event

- Dependensi hard: tidak ada; khusus kontrak: tidak ada.
- Entitas tidak ada listed; API API-PUB-001, API-PUB-002; event EVT-PUB-001, EVT-PUB-002.
- Baca DATA-MODEL untuk key, FK, constraint, index, retensi dan pola akses. Perubahan schema hanya melalui Alembic; efek/audit/outbox terkait tetap konsisten dalam transaksi.

## Tanggung jawab UI, backend, AI, dan pekerjaan paralel

UI menampilkan status contract dan tidak menentukan kebijakan domain. Backend memiliki validasi batas, akses tenant dan persistence. AI hanya mengambil evidence atau mengusulkan aksi jika termasuk scope; aksi kritis tetap melalui approval. Producer dan consumer dapat mengerjakan schema/test paralel setelah field/error dibekukan; integrasi runtime menunggu provider acceptance dan contract test.

## Pengujian, keamanan, performa, dan observabilitas

- BDD: BDD-PUB-001, BDD-PUB-002, BDD-PUB-003, BDD-PUB-004, BDD-PUB-005, BDD-PUB-006; task test IDs below and full plan in TEST-PLAN.md.
- Test authorization, tenant mismatch, invalid input, idempotency, audit, failure and recovery as applicable.
- Skenario K6 masih berupa rencana, bukan hasil ukur; tetapkan workload dan baseline representatif sebelum menentukan ambang.
- Observe request ID, stable error, lifecycle/audit event and domain metric; do not log credentials or sensitive payloads.

## Kriteria penerimaan, Definition of Ready, dan Definition of Done

Acceptance setiap task di bawah menunjukkan hasil teramati dan batas kegagalannya. DoR memerlukan dependency siap, data/contract dibekukan, model tenant/izin, test, estimasi, owner, rollback dan branch ditinjau. DoD memerlukan pemeriksaan Docker aktual, acceptance evidence, dokumen/contract tersinkron dan reviewer wajib. Lihat docs/10-project-management/DEFINITION-OF-READY.md dan DEFINITION-OF-DONE.md.

## Rencana task


### TASK-PUB-001 — membuka ringkasan produk

**Metadata.** US-PUB-001; P0; 5 poin relatif; Frontend Engineer; IN_REVIEW; usulan sprint P1-01; target branch feat/fg01-task-pub-001-public-discovery.
**Tujuan/nilai bisnis.** membuka ringkasan produk; tautan pendaftaran tampil tanpa sesi.
**Dependensi.** tidak ada; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-01-public-discovery/README.md; flow UF-PUB-001; BDD BDD-PUB-001, BDD-PUB-002, BDD-PUB-003, BDD-PUB-004; rules BR-PUB-001, BR-PUB-002.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/public_discovery/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/public-discovery/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** tidak ada entitas durable yang tercatat; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** US-PUB-001 diterima bila pengunjung dapat membuka ringkasan produk dan sistem membuktikan tautan pendaftaran tampil tanpa sesi. Jika tautan tujuan tidak tersedia, tidak ada efek parsial. Aktor/tenant tanpa izin ditolak; retry dengan ID sama tidak menggandakan efek.
**Unit/integration/E2E/performance tests.** UT UT-PUB-001; IT IT-PUB-001; E2E E2E-PUB-001; K6 K6-PUB-001.
**Urutan implementasi.** Gunakan checklist bersama di bawah; bekukan contract dan failure behavior; tambahkan failing behavior test; ubah layer pemilik sekecil mungkin; verifikasi sukses/penolakan/retry/tenant; sinkronkan consumer.
**Perintah verifikasi.** Jalankan command yang relevan dalam Docker. E2E memakai service e2e pada testing profile. Perintah terpisah dicantumkan pada rujukan di bawah.
**Rollback dan bukti penyelesaian.** Hentikan rollout yang terdampak dan pulihkan revision aplikasi sebelumnya. Rollback migration hanya jika aman untuk data; jika tidak, buat revision korektif. Catat output aktual, observasi acceptance/penolakan, diff contract/schema, bukti tenant/keamanan, reviewer dan risiko tersisa.

#### Implementasi halaman publik

Rute [`/`](../../../apps/web/src/app/(public)/page.tsx) menyajikan ringkasan produk dan contoh alur kerja. Pengunjung memakai CTA menuju `/login`, sedangkan pengguna dengan sesi yang sudah ada menuju `/dashboard`. Kriteria pendaftaran publik tetap menunggu rute pendaftaran. Demo memakai data contoh lokal dan CTA publik memakai rute yang tersedia.

[Pengendali animasi](../../../apps/web/src/features/landing/components/landing-motion.tsx) mengukur dua posisi tetap untuk satu logo yang bergerak. ScrollTrigger memberi satu progres untuk kedua arah. Prototipe GSAP Flip dan overlay mencapai geometri yang setara pada lebar 390 dan 1440 piksel. Implementasi memilih overlay karena kedua posisi dapat diukur ulang tanpa memindahkan elemen logo di DOM. Navigasi tersedia langsung saat pengguna memilih reduced motion atau mematikan JavaScript.

Bukti frontend tercatat di [uji demo](../../../apps/web/src/features/landing/components/workflow-showcase.test.tsx) dan [E2E landing](../../../apps/web/e2e/landing.spec.ts), yang memeriksa hero publik, tautan CTA, gulir ke seksi, kemunculan seksi, permukaan header mengambang, menu keyboard, reduced motion, serta akses tanpa JavaScript. Suite E2E Docker berisi 19 tes dan semuanya lulus di Chromium: 8 authentication, 2 development, 7 landing, 2 typography.

### TASK-PUB-002 — membuka panduan penggunaan dan informasi privasi

**Metadata.** US-PUB-002; P0; 3 poin relatif; Frontend Engineer; IN_REVIEW; usulan sprint P1-02; target branch feat/fg01-task-pub-002-view-public-help-and-privacy.
**Tujuan/nilai bisnis.** membuka panduan penggunaan dan informasi privasi; tautan panduan dan privasi tampil tanpa sesi.
**Dependensi.** tidak ada; contract-only edges tidak ada.
**Spesifikasi terkait.** 04-features/FG-01-public-discovery/USER-FLOWS.md; flow UF-PUB-002; BDD BDD-PUB-005, BDD-PUB-006; rules BR-PUB-001, BR-PUB-002.
**File existing untuk diperiksa.** apps/api/main.py, apps/api/oxii/core/database.py, apps/api/oxii/api/auth_router.py, apps/api/oxii/modules/auth/service.py, apps/api/oxii/modules/auth/repository.py, apps/api/oxii/modules/foundation/models.py, apps/api/oxii/modules/jobs/policies.py, apps/api/oxii/modules/agents/registry.py, apps/api/oxii/modules/approvals/__init__.py, apps/api/oxii/modules/knowledge/__init__.py, apps/api/oxii/modules/orchestration/graph.py, apps/web/src/app/layout.tsx, apps/web/src/app/(auth)/login/page.tsx, apps/web/src/features/auth/api/auth.api.ts, apps/web/src/features/dashboard/components/dashboard-page.tsx, apps/web/src/features/copilot/components/copilot-page.tsx, apps/web/src/features/jobs/hooks/use-jobs.ts, apps/web/src/lib/api/backend.ts, apps/web/src/proxy.ts, apps/api/tests/unit/test_api.py, apps/api/tests/test_foundation.py.
**Kandidat file mendatang.** Gunakan kembali apps/api/oxii/modules/public_discovery/ bila sesuai dengan kepemilikan domain; kandidat file baru hanya ditambahkan setelah pendaftaran route aktual diperiksa. Reuse existing auth module and login route for FG-02, dashboard for FG-05, copilot for FG-06, jobs/orchestration for execution paths. Kandidat web feature apps/web/src/features/public-discovery/ dan route di apps/web/src/app/; verifikasi sebelum membuatnya dan jangan menduplikasi module yang sudah ada.
**Persyaratan database.** tidak ada entitas durable yang tercatat; exact fields/constraints from DATA-MODEL; tenant scoped; schema change via Alembic only.
**Kriteria penerimaan.** UF-PUB-002 terpenuhi bila pengunjung dapat membuka panduan penggunaan dan informasi privasi dan hasilnya tautan panduan dan privasi tampil tanpa sesi. Jika tautan bantuan publik tidak tersedia, kondisi sebelumnya tetap utuh; retry tidak menggandakan efek.
**Unit/integration/E2E/performance tests.** UT UT-PUB-002; IT IT-PUB-002; E2E E2E-PUB-002; K6 K6-PUB-002.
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
