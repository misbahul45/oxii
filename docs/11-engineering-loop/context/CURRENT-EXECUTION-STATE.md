# Status eksekusi

## TASK-KNO-001 · checkpoint lokal 30 Desember 2026

**Sedang dikerjakan** pada branch `feat/fg26-task-kno-001-knowledge` dari `c398eeb`. Perubahan belum di-commit atau di-push. Berkas dokumentasi alokasi dan papan proyek yang sudah berubah sebelum tugas ini tetap menjadi pekerjaan pemiliknya.

Parser di `apps/api/oxii/modules/knowledge/ingest.py` mendeteksi tipe dari isi, membatasi berkas pada 5 MiB, dan menghasilkan segmen dengan urutan, heading, halaman, serta digest. API lokal menambah unggah terbit, daftar dan pencarian revisi aktif, serta riwayat metadata berpaginasi. Penyimpanan melalui transaksi workspace mempertahankan tenant, role, audit, dan idempotensi. Migrasi Alembic `d17e59a1f4b8` membuat indeks pencarian revisi. Rute hanya dipasang pada mode development dan test; kontrak publik tetap dalam tinjauan.

**Terukur di Docker lokal:** uji parser 15/15; uji HTTP TASK-KNO-001 lulus untuk penerbitan, pencarian, riwayat, unggah, retry, 403 dan 413; seluruh suite unit dan integrasi API lulus; Ruff, mypy, dan verifikasi OpenAPI lulus. Revisi Alembic saat ini `d17e59a1f4b8` dan indeks pencarian tampak di PostgreSQL. Smoke k6 3 iterasi dengan satu pengguna virtual menghasilkan 12/12 pemeriksaan dan 0/13 permintaan gagal; p95 unggah 229,24 ms dan pencarian 156,23 ms hanya baseline kecil.

**Masih terbuka:** UI `/knowledge` sedang diselesaikan dan belum diuji E2E; pemeriksaan Figma MCP ditolak oleh layanan untuk berkas yang diberikan; belum ada persetujuan kontrak produksi atau penerimaan PM. Dependensi FG-04 berstatus `IN_REVIEW` walau uji integrasi workspace lokal lulus. Setelah UI stabil, jalankan pemeriksaan frontend, E2E browser, dan sinkronkan status pada rencana uji serta papan proyek. Jangan memulai TASK-KNO-002 sebelum checkpoint ini ditutup.

## PM-0bcec8d · revisi 3 · pengujian lokal 29 Desember 2026

**Terukur.** Dari 14 cerita yang sebelumnya memiliki aturan domain saja, 14 kini dapat diuji lewat HTTP dan PostgreSQL dalam salinan gabungan. Sebelumnya tidak ada alur PM lengkap lewat HTTP pada basis ini. Tujuh tugas pendukung menyediakan bagian yang dibutuhkan. Tidak ada alur API lokal yang masih tertahan. Seluruh 14 dapat ditinjau secara teknis bersama dependensinya. Belum ada penerimaan akhir PM. Dua alur Copilot memiliki bukti browser. Dua belas alur lainnya masih parsial pada tingkat produk dan belum memiliki bukti UI. Status resmi registri tetap mengikuti proses penerimaan.

### Matriks tinjauan

Setiap berkas integrasi berada di `apps/api/tests/integration/` dalam gabungan. Uji k6 memakai ID yang sama dengan sufiks tugas. Tinjauan domain dan gabungan sudah berjalan. Kolom terakhir memuat keputusan yang masih terbuka setelah perbaikan.

| Tugas | Hasil | Cabang dan worktree | Perilaku | Bukti | Sisa tinjauan |
|---|---|---|---|---|---|
| TASK-ACT-001 | API lokal lulus | `feat/fg21-task-act-001-action-center` · `/home/misbahul45/code/oxii-act-001` | Usulan harga tanpa efek langsung | `test_price_execution.py`, k6 ACT-001 | Tim A mengesahkan peran manajer |
| TASK-ACT-002 | API lokal lulus | `feat/fg21-task-act-002-cancel-an-unapproved-action-prop` · `/home/misbahul45/code/oxii-act-002` | Pembatalan sebelum persetujuan | `test_price_execution.py`, k6 ACT-002 | Tim A mengesahkan peran manajer |
| TASK-COP-001 | API lokal lulus | `feat/fg06-task-cop-001-copilot` · `/home/misbahul45/code/oxii-cop-001` | Jawaban retur dan kutipan versi aktif | `test_evidence_flow.py`, k6 COP-001, Playwright | Tim C meninjau kutipan lengkap dan pencarian topik persis |
| TASK-COP-002 | API lokal lulus | `feat/fg06-task-cop-002-answer-a-business-question-with` · `/home/misbahul45/code/oxii-cop-002` | Jawaban sesuai topik dan penolakan bukti konflik | `test_evidence_flow.py`, k6 COP-002, Playwright | Tim C meninjau kutipan lengkap dan pencarian topik persis |
| TASK-EXE-001 | API lokal lulus | `feat/fg23-task-exe-001-execution` · `/home/misbahul45/code/oxii-exe-001` | Harga berubah satu kali setelah disetujui | `test_price_execution.py`, k6 EXE-001 | Tinjau pemulihan saat gangguan nyata dan kebijakan persetujuan |
| TASK-EXE-002 | API lokal lulus | `feat/fg23-task-exe-002-retry-a-failed-workflow-step-saf` · `/home/misbahul45/code/oxii-exe-002` | Ulangi hanya verifikasi harga yang gagal | `test_price_execution.py`, k6 EXE-002 | Tinjau pemulihan saat gangguan nyata dan kebijakan persetujuan |
| TASK-KGR-001 | API lokal lulus | `feat/fg27-task-kgr-001-knowledge-graph` · `/home/misbahul45/code/oxii-kgr-001` | Tautkan produk ke revisi aktif | `test_product_evidence.py`, k6 KGR-001 | Tim B dan C meninjau arsip produk dan izin editor |
| TASK-KGR-002 | API lokal lulus | `feat/fg27-task-kgr-002-resolve-an-ambiguous-product-ent` · `/home/misbahul45/code/oxii-kgr-002` | Pilih SKU dari kandidat yang dapat diakses | `test_product_evidence.py`, k6 KGR-002 | Tim B dan C meninjau arsip produk dan izin editor |
| TASK-LRN-001 | API lokal lulus | `feat/fg30-task-lrn-001-learning` · `/home/misbahul45/code/oxii-lrn-001` | Hipotesis berdasarkan evaluasi selesai | `test_learning_flow.py`, k6 LRN-001 | Tim B memvalidasi periode observasi dan hak tinjau analis yang sama |
| TASK-LRN-002 | API lokal lulus | `feat/fg30-task-lrn-002-review-an-improvement-hypothesis` · `/home/misbahul45/code/oxii-lrn-002` | Tinjau tanpa mengaktifkan kebijakan | `test_learning_flow.py`, k6 LRN-002 | Tim B memvalidasi periode observasi dan hak tinjau analis yang sama |
| TASK-MEM-001 | API lokal lulus | `feat/fg28-task-mem-001-memory` · `/home/misbahul45/code/oxii-mem-001` | Konfirmasi preferensi dengan sumber | `test_product_evidence.py`, k6 MEM-001 | Tim C meninjau penggunaan konteks yang telah dicabut |
| TASK-MEM-002 | API lokal lulus | `feat/fg28-task-mem-002-revoke-a-confirmed-preference-me` · `/home/misbahul45/code/oxii-mem-002` | Cabut preferensi dan saring saat dibaca | `test_product_evidence.py`, k6 MEM-002 | Tim C meninjau penggunaan konteks yang telah dicabut |
| TASK-SIG-001 | API lokal lulus | `feat/fg20-task-sig-001-proactive-intelligence` · `/home/misbahul45/code/oxii-sig-001` | Penurunan omzet dua periode | `test_signal_flow.py`, k6 SIG-001 | Tim B memvalidasi sumber pesanan IDR dan zona bisnis |
| TASK-SIG-002 | API lokal lulus | `feat/fg20-task-sig-002-acknowledge-a-reviewed-business` · `/home/misbahul45/code/oxii-sig-002` | Pengakuan dengan versi bukti terkini | `test_signal_flow.py`, k6 SIG-002 | Tim B memvalidasi sumber pesanan IDR dan zona bisnis |

### Lingkungan dan batas implementasi

Semua perubahan dari 21 worktree sudah disatukan di direktori kerja `master` pada `/home/misbahul45/code/oxii`. Berkas belum di-commit. Nama cabang dan jalur worktree di tabel adalah catatan asal. Salinan sementara dan 25 cabang lokal yang seluruh commit-nya sudah ada di master telah dihapus. Proyek Docker lokal `oxiipm14local` memakai `compose.yaml`, `compose.dev.yaml` dan `.git/pm14/isolate.yaml` di checkout ini. Volume PostgreSQL tetap sama.

- [Copilot lokal](http://localhost:3000/copilot) memakai workspace `oxii-lab`. Akun berformat `<peran>@oxii-lab.local` untuk owner, manager, approver, operator, analyst, editor dan member. Seeder `python -m oxii.scripts.seed_workspace` membaca sandi dari stdin di container API, hanya untuk basis data Docker pengembangan. Pengulangan tidak mengganti akun yang ada.
- [OpenAPI lokal](http://127.0.0.1:8104/docs) memuat 43 jalur keseluruhan. Sebanyak 21 POST dan dua GET tambahan hanya aktif pada development dan test. Sesi aktif menentukan tenant. POST memakai `Idempotency-Key` per aktor dan tenant, kunci sama dengan isi berbeda menghasilkan 409. Penolakan akses menghasilkan 403. Transaksi mengunci tenant dan menyimpan hasil serta audit. GET memeriksa kembali sumber aktif atau memori yang belum dicabut.
- WSP menangani slug, sesi dan zona waktu. KNO menerbitkan serta mengarsipkan revisi. ANA menjumlahkan baris pesanan terpenuhi menurut hari lokal, mengecualikan pembatalan dan memeriksa bukti harian lintas periode. POL dan APR memeriksa versi dan batas nominal, dengan pemilik sebagai pemberi persetujuan pada atau di atas ambang. Pengusul tidak dapat menyetujui sendiri. OUT mengaitkan eksekusi, metrik dan target.
- Model lokal memakai penyedia simulasi. Copilot mencari topik persis, memeriksa digest dan mengutip teks lengkap. Uji tidak membuktikan jawaban model eksternal. Pengulangan EXE-002 memakai kondisi gagal yang disiapkan. Pengukuran OUT menggunakan eksekusi historis yang disiapkan. Belum ada pemulihan pekerja eksternal atau aktivasi kebijakan otomatis.
- Figma MCP menolak akses ke berkas dua kali. Node 127-20575 belum dapat diperiksa. Formulir EvidenceForm memakai komponen yang ada. Tidak ada tangkapan layar atau klaim kesesuaian visual.

### Pemeriksaan Docker

Validator registri lulus untuk 39 fitur dan 2.391 entri, termasuk tautan, anchor dan graf dependensi. Pemeriksaan `git diff --check` dan indeks bersih lulus di master serta 21 worktree. Isi berkas aplikasi, paket dan k6 yang diubah cocok dengan salinan gabungan.

- `bun run format:check`, `bun run check` melalui `bun run check:ci`, lint, pemeriksaan tipe dan build lulus. Dua peringatan navigasi Next.js masih muncul. Vitest semula membaca spesifikasi Playwright. Direktori acceptance kini dijalankan melalui Playwright secara terpisah.
- Unit API 180 dan web 161 lulus. Integrasi 64 lulus termasuk pengujian basis data, sesi, konflik kunci dan dua permintaan bersamaan untuk satu efek harga. Smoke login, penyelesaian job dan event lulus. Pembuatan OpenAPI dan `bun run generate:api -- --verify` lulus.
- Playwright standar 24/24 lulus. Satu skenario tambahan dengan `--config=acceptance` dan sandi lokal melalui `OXII_LAB_PASSWORD` lulus. Skenario membuka sumber retur dan format, mengubah workspace tanpa izin dan memastikan jawaban lama hilang. Lebar halaman diuji pada 360, 768 dan 1280 piksel.
- k6 0.54.0 memakai satu pengguna virtual dan satu iterasi per workspace baru. Tiga putaran masing-masing lulus 19/19 pemeriksaan, 25 permintaan termasuk enam login, nol kegagalan. p95 operasi selain login adalah 122,13 ms, 209,40 ms dan 201,04 ms. Sebagian pengujian lain berjalan bersamaan. Angka ini hanya hasil smoke lokal.
- Untuk mengulang k6 dari direktori utama, gunakan perintah berikut. Setiap putaran menambah satu tenant uji dan tidak menghapus data.

```bash
set -eo pipefail
cd tests/k6
export LAB_PASSWORD="$(openssl rand -hex 14)"
LAB_FIXTURE=$(docker exec -i -e LAB_PASSWORD -w /workspace/apps/api oxiipm14local-api-1 .venv/bin/python - < workspace_fixture.py | tail -1)
export LAB_FIXTURE
docker run --rm -i --network oxiipm14local_default -e LAB_PASSWORD -e LAB_FIXTURE grafana/k6:0.54.0 run --quiet - < workspace.js
```

### Tinjauan dan urutan integrasi

Setelah kuota OpenCode habis dengan kode 2067, Vibe `mistral-large-4-0` menangani delapan tugas awal yang tercatat di revisi 2. Tiga penugasan implementasi lanjutan mencakup KGR/MEM, ANA/SIG dan ACT/APR/EXE. Dua peninjau terpisah memeriksa penyimpanan, hak akses, metrik, persetujuan dan pemulihan. Koordinator menggabungkan salinan untuk uji, memperbaiki pemeriksaan ambang, menyatukan perhitungan omzet, memeriksa versi per hari dan menguji ulang. Peran editor untuk KGR dan pemilik untuk Copilot tetap dibatasi. Satu analis dapat meninjau hipotesis sendiri tanpa mengubah kebijakan. Keputusan peran ini masih perlu dikonfirmasi.

Urutan tinjauan yang disarankan adalah FG-02, WSP, KNO lalu COP/KGR/MEM, ANA lalu SIG, ACT dan POL lalu APR, EXE, OUT dan LRN. Periksa migrasi `c236ed9b7a01` setelah `b7f1c4d92e30` untuk kolom nullable `orders.fulfilled_at` dan tabel JSONB `workspace_records` dengan RLS. Tinjau router dan hasil generator sesudah semua modul tersedia. Ulangi CI, browser dan k6 pada calon integrasi sebelum PM menerima perubahan. Untuk pemulihan, nonaktifkan rute terlebih dahulu dan amankan data sebelum downgrade yang menghapus tabel dan kolom. Role RLS produksi belum diuji.

### Inventaris worktree

Tanda `+` berarti berkas baru dan `M` berarti perubahan. Tidak ada berkas Git dihapus. Lima dokumen koordinasi diperbarui di master. Berkas milik pengguna `docs/repomix-output.xml` dibiarkan utuh. Tidak ada staging, commit, push, merge, rebase atau deployment.

- **ACT-001** `+ apps/api/oxii/modules/actions/__init__.py`, `+ apps/api/oxii/modules/actions/price_proposal.py`, `+ apps/api/oxii/modules/actions/propose.py`, `+ apps/api/tests/unit/test_action_commands.py`, `+ apps/api/tests/unit/test_price_proposal.py`
- **ACT-002** `+ apps/api/oxii/modules/actions/__init__.py`, `+ apps/api/oxii/modules/actions/cancel.py`, `+ apps/api/oxii/modules/actions/cancellation.py`, `+ apps/api/tests/unit/test_cancel_command.py`, `+ apps/api/tests/unit/test_cancellation.py`
- **ANA-001** `feat/fg17-task-ana-001-analytics` · `/home/misbahul45/code/oxii-ana-001` · `+ apps/api/oxii/modules/analytics/__init__.py`, `+ apps/api/oxii/modules/analytics/metrics.py`, `+ apps/api/oxii/modules/analytics/revenue.py`, `+ apps/api/tests/unit/test_metrics.py`, `+ apps/api/tests/unit/test_revenue.py`
- **APR-001** `feat/fg22-task-apr-001-approval` · `/home/misbahul45/code/oxii-apr-001` · `+ apps/api/oxii/modules/actions/approve.py`
- **COP-001** `M apps/web/src/features/copilot/components/copilot-page.tsx`, `M apps/web/vitest.config.mts`, `+ apps/api/oxii/modules/copilot/__init__.py`, `+ apps/api/oxii/modules/copilot/citations.py`, `+ apps/api/oxii/modules/copilot/returns.py`, `+ apps/api/tests/integration/test_evidence_flow.py`, `+ apps/api/tests/unit/test_citations.py`, `+ apps/web/acceptance/copilot.spec.ts`, `+ apps/web/src/app/bff/copilot/route.ts`, `+ apps/web/src/features/copilot/components/evidence-form.test.tsx`, `+ apps/web/src/features/copilot/components/evidence-form.tsx`
- **COP-002** `+ apps/api/oxii/modules/copilot/answer.py`, `+ apps/api/oxii/modules/copilot/attribution.py`, `+ apps/api/tests/unit/test_attribution.py`
- **EXE-001** `+ apps/api/oxii/modules/execution/__init__.py`, `+ apps/api/oxii/modules/execution/approval_gate.py`, `+ apps/api/oxii/modules/execution/execute.py`, `+ apps/api/tests/integration/test_execution_race.py`, `+ apps/api/tests/integration/test_price_execution.py`, `+ apps/api/tests/unit/test_approval_gate.py`, `+ apps/api/tests/unit/test_execute_command.py`
- **EXE-002** `+ apps/api/oxii/modules/execution/__init__.py`, `+ apps/api/oxii/modules/execution/resume.py`, `+ apps/api/oxii/modules/execution/retry.py`, `+ apps/api/tests/unit/test_resume.py`, `+ apps/api/tests/unit/test_retry_command.py`
- **KGR-001** `+ apps/api/oxii/modules/knowledge_graph/__init__.py`, `+ apps/api/oxii/modules/knowledge_graph/link.py`, `+ apps/api/oxii/modules/knowledge_graph/product_link.py`, `+ apps/api/tests/integration/test_product_evidence.py`, `+ apps/api/tests/unit/test_link.py`, `+ apps/api/tests/unit/test_product_link.py`
- **KGR-002** `+ apps/api/oxii/modules/knowledge_graph/disambiguation.py`, `+ apps/api/oxii/modules/knowledge_graph/resolve.py`, `+ apps/api/tests/unit/test_disambiguation.py`, `+ apps/api/tests/unit/test_resolve.py`
- **KNO-001** `feat/fg26-task-kno-001-knowledge` · `/home/misbahul45/code/oxii-kno-001` · `+ apps/api/oxii/modules/knowledge/publication.py`, `+ apps/api/oxii/modules/knowledge/publish.py`, `+ apps/api/tests/unit/test_publication.py`
- **KNO-002** `feat/fg26-task-kno-002-archive-an-obsolete-knowledge-ve` · `/home/misbahul45/code/oxii-kno-002` · `+ apps/api/oxii/modules/knowledge/archive.py`, `+ apps/api/oxii/modules/knowledge/withdraw.py`, `+ apps/api/tests/unit/test_archive.py`
- **LRN-001** `+ apps/api/oxii/modules/learning/__init__.py`, `+ apps/api/oxii/modules/learning/draft.py`, `+ apps/api/oxii/modules/learning/hypothesis.py`, `+ apps/api/tests/integration/test_learning_flow.py`, `+ apps/api/tests/unit/test_hypothesis.py`
- **LRN-002** `+ apps/api/oxii/modules/learning/review.py`, `+ apps/api/oxii/modules/learning/verdict.py`, `+ apps/api/tests/unit/test_review.py`
- **MEM-001** `+ apps/api/oxii/modules/memory/confirm.py`, `+ apps/api/oxii/modules/memory/confirmation.py`, `+ apps/api/tests/unit/test_confirm.py`, `+ apps/api/tests/unit/test_confirmation.py`
- **MEM-002** `+ apps/api/oxii/modules/memory/revocation.py`, `+ apps/api/oxii/modules/memory/revoke.py`, `+ apps/api/tests/unit/test_revocation.py`, `+ apps/api/tests/unit/test_revoke.py`
- **OUT-001** `feat/fg24-task-out-001-outcome` · `/home/misbahul45/code/oxii-out-001` · `+ apps/api/oxii/modules/learning/evaluate.py`
- **POL-001** `feat/fg34-task-pol-001-automation-policy` · `/home/misbahul45/code/oxii-pol-001` · `+ apps/api/oxii/modules/actions/policy.py`
- **SIG-001** `+ apps/api/oxii/modules/signals/__init__.py`, `+ apps/api/oxii/modules/signals/decline.py`, `+ apps/api/oxii/modules/signals/review.py`, `+ apps/api/tests/integration/test_signal_flow.py`, `+ apps/api/tests/unit/test_decline.py`, `+ apps/api/tests/unit/test_signal_review.py`
- **SIG-002** `+ apps/api/oxii/modules/signals/acknowledge.py`, `+ apps/api/oxii/modules/signals/acknowledgement.py`, `+ apps/api/tests/unit/test_acknowledge_command.py`, `+ apps/api/tests/unit/test_acknowledgement.py`
- **WSP-001** `feat/fg04-task-wsp-001-workspace` · `/home/misbahul45/code/oxii-wsp-001` · `M apps/api/main.py`, `M apps/api/oxii/core/database.py`, `M apps/api/oxii/modules/foundation/models.py`, `M apps/api/tests/test_foundation.py`, `M packages/api-client/src/generated/oxii.ts`, `M packages/contracts/openapi.json`, `+ apps/api/migrations/versions/c236ed9b7a01_workspace_records.py`, `+ apps/api/oxii/api/workspace_router.py`, `+ apps/api/oxii/modules/workspace/__init__.py`, `+ apps/api/oxii/modules/workspace/models.py`, `+ apps/api/oxii/modules/workspace/operations.py`, `+ apps/api/oxii/modules/workspace/repository.py`, `+ apps/api/oxii/scripts/seed_workspace.py`, `+ apps/api/tests/integration/test_operations.py`, `+ apps/api/tests/integration/test_workspace.py`, `+ apps/api/tests/integration/test_workspace_http.py`, `+ apps/api/tests/integration/test_workspace_seed.py`, `+ apps/api/tests/integration/workspace_case.py`, `+ apps/api/tests/unit/test_local_workspace_routes.py`, `+ tests/k6/workspace.js`, `+ tests/k6/workspace_fixture.py`

## Riwayat sebelum aktivasi lokal

Bagian berikut mencatat kondisi lama. Hasil dan batas revisi 3 di atas menggantikan status lokal sebelumnya.

## PM-0bcec8d · revisi 2 · 29 Desember 2026

**Hasil lokal.** Ada 14 cerita PM parsial dan empat tugas pendukung parsial. Belum ada cerita PM yang selesai atau siap diterima. Keempat baris pertama menunjukkan dependensi. Semua cabang berawal dari `0bcec8d`. Berkas baru belum masuk indeks Git dan hanya ada di worktree masing-masing. Berpindah cabang di checkout lain tidak membawa berkas tersebut.

Setiap baris memakai akhiran ID yang sama untuk TASK, US, UF dan uji terkait di [registri](../../registry/implementation-tasks.json). Jalur berkas relatif terhadap `apps/api/` dalam worktree. Angka menunjukkan kasus yang lulus untuk aturan lokal, bukan seluruh kriteria penerimaan. Lihat [bukti yang masih dibutuhkan beserta pemiliknya](../../10-project-management/BLOCKERS.md).

| Fitur dan tugas | Cabang dan worktree | Implementasi dan berkas baru | Uji dan peninjau | Integrasi yang tertahan |
|---|---|---|---|---|
| FG-04 TASK-WSP-001 | `feat/fg04-task-wsp-001-workspace` · `/home/misbahul45/code/oxii-wsp-001` | Slug, sesi aktif, email terverifikasi dan tenant yang sama. `oxii/modules/workspace/__init__.py`, `oxii/modules/workspace/repository.py`, `tests/integration/test_workspace.py` | 1 IT, V4 | FG-02, keanggotaan dan pergantian workspace |
| FG-17 TASK-ANA-001 | `feat/fg17-task-ana-001-analytics` · `/home/misbahul45/code/oxii-ana-001` | Omzet harian IDR menurut zona bisnis dan versi pesanan, tanpa pembatalan. `oxii/modules/analytics/__init__.py`, `oxii/modules/analytics/revenue.py`, `tests/unit/test_revenue.py` | 10 UT, V4 | Ledger dengan total, mata uang, waktu dan versi |
| FG-26 TASK-KNO-001 | `feat/fg26-task-kno-001-knowledge` · `/home/misbahul45/code/oxii-kno-001` | Publikasi revisi berurutan dan digest isi. `oxii/modules/knowledge/publication.py`, `tests/unit/test_publication.py` | 2 UT, V5 | FG-04, simpan dan baca revisi |
| FG-26 TASK-KNO-002 | `feat/fg26-task-kno-002-archive-an-obsolete-knowledge-ve` · `/home/misbahul45/code/oxii-kno-002` | Arsip menjaga riwayat dan satu revisi aktif. `oxii/modules/knowledge/archive.py`, `tests/unit/test_archive.py` | 2 UT, V8 | FG-04, transaksi dan pencabutan akses |
| FG-06 TASK-COP-001 | `feat/fg06-task-cop-001-copilot` · `/home/misbahul45/code/oxii-cop-001` | Periksa kembali versi, digest dan isi kutipan lengkap. `oxii/modules/copilot/__init__.py`, `oxii/modules/copilot/citations.py`, `tests/unit/test_citations.py` | 8 UT, V5 | FG-26, baca ulang izin dan versi aktif |
| FG-06 TASK-COP-002 | `feat/fg06-task-cop-002-answer-a-business-question-with` · `/home/misbahul45/code/oxii-cop-002` | Atribusi ke versi sumber, tolak konflik dan bukti kosong. `oxii/modules/copilot/attribution.py`, `tests/unit/test_attribution.py` | 2 UT, V8 | FG-26, pencarian dan visibilitas sumber |
| FG-20 TASK-SIG-001 | `feat/fg20-task-sig-001-proactive-intelligence` · `/home/misbahul45/code/oxii-sig-001` | Bandingkan dua periode setara dan simpan selisih bertanda. `oxii/modules/signals/__init__.py`, `oxii/modules/signals/decline.py`, `tests/unit/test_decline.py` | 9 UT, V6 | FG-17, metrik terversi |
| FG-20 TASK-SIG-002 | `feat/fg20-task-sig-002-acknowledge-a-reviewed-business` · `/home/misbahul45/code/oxii-sig-002` | Pemilik mengakui sinyal yang ditinjau dengan alasan dan versi. `oxii/modules/signals/acknowledgement.py`, `tests/unit/test_acknowledgement.py` | 2 UT, V7 | FG-17, penyimpanan dan audit |
| FG-21 TASK-ACT-001 | `feat/fg21-task-act-001-action-center` · `/home/misbahul45/code/oxii-act-001` | Usulan harga tanpa mengubah produk. `oxii/modules/actions/__init__.py`, `oxii/modules/actions/price_proposal.py`, `tests/unit/test_price_proposal.py` | 6 UT, V6 | FG-04, peran dan versi harga aktual |
| FG-21 TASK-ACT-002 | `feat/fg21-task-act-002-cancel-an-unapproved-action-prop` · `/home/misbahul45/code/oxii-act-002` | Pembatalan hanya saat usulan masih terbuka. `oxii/modules/actions/cancellation.py`, `tests/unit/test_cancellation.py` | 2 UT, V7 | FG-04, transisi atomik sebelum persetujuan |
| FG-23 TASK-EXE-001 | `feat/fg23-task-exe-001-execution` · `/home/misbahul45/code/oxii-exe-001` | Periksa tenant, aktor berbeda, usulan, kebijakan dan kedaluwarsa. `oxii/modules/execution/__init__.py`, `oxii/modules/execution/approval_gate.py`, `tests/unit/test_approval_gate.py` | 11 UT, V6/V7 | FG-22, keputusan otoritatif dan FG-34 |
| FG-23 TASK-EXE-002 | `feat/fg23-task-exe-002-retry-a-failed-workflow-step-saf` · `/home/misbahul45/code/oxii-exe-002` | Pilih langkah gagal sesuai batas percobaan dan masa sewa. `oxii/modules/execution/resume.py`, `tests/unit/test_resume.py` | 6 UT, V7 | FG-22, sewa atomik dan deduplikasi efek |
| FG-27 TASK-KGR-001 | `feat/fg27-task-kgr-001-knowledge-graph` · `/home/misbahul45/code/oxii-kgr-001` | Hubungkan produk aktif dengan revisi terbit yang dapat dibaca. `oxii/modules/knowledge_graph/__init__.py`, `oxii/modules/knowledge_graph/product_link.py`, `tests/unit/test_product_link.py` | 3 UT, V8 | FG-26 dan katalog produk |
| FG-27 TASK-KGR-002 | `feat/fg27-task-kgr-002-resolve-an-ambiguous-product-ent` · `/home/misbahul45/code/oxii-kgr-002` | Pilihan eksplisit dengan SKU unik dan izin edit. `oxii/modules/knowledge_graph/disambiguation.py`, `tests/unit/test_disambiguation.py` | 3 UT, V8 | FG-26, izin aktual dan katalog |
| FG-28 TASK-MEM-001 | `feat/fg28-task-mem-001-memory` · `/home/misbahul45/code/oxii-mem-001` | Konfirmasi pemilik sesuai nilai dan bukti tersedia. `oxii/modules/memory/confirmation.py`, `tests/unit/test_confirmation.py` | 2 UT, V8 | FG-26, simpan dan periksa ulang bukti |
| FG-28 TASK-MEM-002 | `feat/fg28-task-mem-002-revoke-a-confirmed-preference-me` · `/home/misbahul45/code/oxii-mem-002` | Cabut versi preferensi dan catat koreksi. `oxii/modules/memory/revocation.py`, `tests/unit/test_revocation.py` | 2 UT, V8 | FG-26, invalidasi cache dan pembacaan berikutnya |
| FG-30 TASK-LRN-001 | `feat/fg30-task-lrn-001-learning` · `/home/misbahul45/code/oxii-lrn-001` | Draf hipotesis dari evaluasi dalam tenant analis. `oxii/modules/learning/__init__.py`, `oxii/modules/learning/hypothesis.py`, `tests/unit/test_hypothesis.py` | 6 UT, V6/V7 | FG-24, evaluasi hasil aktual |
| FG-30 TASK-LRN-002 | `feat/fg30-task-lrn-002-review-an-improvement-hypothesis` · `/home/misbahul45/code/oxii-lrn-002` | Tinjau bukti dan versi kebijakan tanpa aktivasi. `oxii/modules/learning/review.py`, `tests/unit/test_review.py` | 2 UT, V7 | FG-24, keputusan tersimpan dan audit |

### Bukti Docker

- `bun run check` lulus di tiap worktree, termasuk lint, pemeriksaan tipe, unit dan build. Turbo memakai kembali sebagian hasil. Salinan sementara gabungan 18 worktree lulus Ruff format, Ruff lint, mypy dan `pytest -m "not integration"` dengan 123 lulus dan 50 tidak dipilih. Dari 123 kasus, 45 sudah ada dan 78 baru.
- `bun run check:ci` memakai WSP, ANA, SIG, ACT, COP dan KNO nomor 001 dalam stack terisolasi. Hasilnya 80 unit API, 160 unit web, 50 integrasi termasuk satu uji baru WSP, sinkronisasi OpenAPI, build dan smoke login, job serta event lulus. Uji database mencakup skema yang sudah ada. Tidak ada migrasi, kontrak publik atau klien baru.
- E2E awal lulus 23 dari 24. Navigasi menuju bagian produk gagal sekali, lalu lulus sendiri dan pada pengulangan penuh 24 dari 24. Smoke k6 FG-02 dengan satu pengguna virtual menghasilkan 48 permintaan, nol gagal dan p95 login 310,6 ms. Ini bukan pengukuran fitur PM. Stack khusus dihentikan tanpa menghapus volume.
- Uji integrasi, E2E dan k6 khusus 14 cerita masih menunggu penyedia dan endpoint. Belum ada pencarian nyata, transaksi lintas fitur, otorisasi penyedia, eksekusi efek, aktivasi kebijakan atau bukti tampilan. Tidak ada perubahan UI maupun inspeksi Figma.

### Tinjauan dan pemulihan

Astra mengoordinasikan implementasi. Probe OpenCode gagal karena kuota 2067. Delapan tugas Vibe `mistral-large-4-0` mencakup penelusuran analitik dan workspace (V1–V2), rancangan perhitungan omzet (V3) dan tinjauan kode (V4–V8). V4 tidak menemukan masalah. Setelah V5, penolakan lintas tenant COP memakai ForbiddenError dan uji waktu ditambah. V7 memeriksa kembali perbaikan V6 untuk tenant persetujuan dan analis. Setelah V8, KGR membedakan produk nonaktif dari sumber yang belum terbit dan menolak konfirmasi tanpa izin edit. Uji regresi lulus.

Batas keputusan sementara perlu dibahas saat meninjau kontrak. Kutipan COP memuat seluruh isi, bukti di luar topik menggagalkan jawaban dan harga nol diperbolehkan. Identitas dan izin pada masukan aturan domain harus berasal dari penyedia tepercaya. Pemeriksaan langkah gagal tidak mengambil sewa eksekusi.

Pemilik repositori perlu meninjau berkas baru di lokasi masing-masing. Untuk menunda satu bagian, biarkan worktree terpisah dan jangan sertakan berkasnya dalam integrasi. Tidak ada migrasi yang perlu dibalik. Registri, berkas tim lain, kredensial dan dump repositori tidak termasuk dalam perubahan fitur.

## Riwayat pemeriksaan awal pada 29 Desember 2026

Checkout `master` pada `0bcec8d` sudah memuat migrasi autentikasi dan rute FG-02. Status fitur masih `IN_REVIEW`. Catatan cabang dan jumlah tes sebelumnya di bawah adalah riwayat. [Daftar hambatan](../../10-project-management/BLOCKERS.md) memuat tindak lanjut tiap penyedia. Tidak ada cabang cerita PM atau perubahan aplikasi. Periksa ulang HEAD, persetujuan fase dan bukti penyedia saat melanjutkan.

Perintah berikut memakai awalan `docker compose -f compose.yaml -f compose.dev.yaml run --rm --no-deps -w /workspace api` dari root. Service API sementara memakai checkout yang sama tanpa memulai ulang layanan data.

| Perintah di container | Hasil dan batas bukti |
|---|---|
| `apps/api/.venv/bin/python docs/registry/validate.py` | Exit 0. Referensi, tautan dan graf dependensi valid. |
| `uv run --project apps/api --locked alembic -c apps/api/alembic.ini heads` | Exit 0. Satu head di kode, `b7f1c4d92e30`. Tidak mengubah database. |
| `bun run check` | Exit 0. Lint dengan dua peringatan web, typecheck, unit termasuk 45 API dan 160 web, sinkronisasi OpenAPI dan build lulus pada baseline. |

Pemeriksaan ini hanya mengubah dokumentasi. Tidak menjalankan ulang `check:ci`, integrasi, smoke, E2E atau k6. Belum ada implementasi cerita PM yang dapat diuji. [Rencana Copilot](../../04-features/FG-06-copilot/TEST-PLAN.md) memisahkan contoh sintetis dari bukti runtime. Figma menolak akses node `127:20575`. Verifikasi visual menunggu akses atau ekspor frame yang disetujui.

## Riwayat stack lokal sejak 28 Desember 2026

| Area | State | Evidence and limit |
|---|---|---|
| Git | Branch `master`, HEAD `4395e50` | HEAD moved during Docker verification. Do not infer the author of that change. `.gitignore` user edit for `.e2e-next` remains preserved. |
| Database | Alembic head `2a91d8c60f4e` | Container CLI migration passed. Local schema has 16 tenant policies and 16 RLS-enabled foundation tables. |
| DB tests | Passed | `test_foundation.py`: 8 passed. Disposable schema. Role test does not prove production runtime role. |
| Quality | Passed | On the rebuilt Docker development stack, `doctor`, `infra:up`, `db:migrate`, OpenAPI verification, `bun run check`, and `bun run check:ci` passed. Workspace unit tests passed: 47 web, 5 API, 6 contracts, and 1 API-client adapter test. API coverage passed at 50%. |
| E2E | Passed | 2/2 after production build with default URL, no override, and no restart. Earlier artifact with a demo credential URL must not be reused. |
| Full check | Passed | `bun run check:ci` exited 0. Format, lint, typecheck, unit, build, OpenAPI verification, integration tests, and smoke passed. Lint reported 0 errors and 2 non-blocking Next navigation warnings. |
| EXPLAIN | Passed, limited | Read-only local queries with synthetic IDs used expected indexes. Empty/small local data is not a performance sample. |
| FG-02 TASK-AUT-001 | Pending PM review and owner commit | `feat/fg02-task-aut-001-authentication`, migration `b7f1c4d92e30`. Docker `check:ci` passed after formatting 13 web files. OpenAPI verified with 20 paths. Web unit tests passed 134/134, API unit tests 45/45 and integration tests 49/49. Docker E2E passed 23/23 including two account security tests with real demo login and mocked account mutations. Local k6 smoke passed without reload. Resend tests used mocked HTTP. Live delivery and production DNS remain unverified. |
| Production | Not run | No production DB, deployment, production role, backup restore, or load test. |

`doctor` and `infra:up` passed on the rebuilt Docker development stack. The earlier missing Docker CLI result is historical.

## Next action

Project Manager reviews the foundation and report. Database owner confirms production role and transaction-local tenant context before any new foundation table enters runtime queries.
