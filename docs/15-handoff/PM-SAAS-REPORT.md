# Handoff PM untuk SaaS dua peran

Baseline lokal `99a221a`. Status **parsial**. Alokasi berpindah dari 87 menjadi 96 tugas aktif. Dari 101 ID, lima tersimpan untuk audit. Lihat [alokasi](../10-project-management/MASTER-TASK-ALLOCATION.md) dan [kontrak](../07-contracts/TWO-ROLE-PROVIDER-SCHEMAS.md).

Dari 18 tugas historis PM dan dua tugas baru (CTX, EVL), 20 memiliki bukti lokal parsial dan 20 menunggu integrasi. Belum ada yang diterima penuh. Tidak ada tugas yang sepenuhnya terhenti tanpa pekerjaan lokal. D1 memegang 21 tugas, D2 memegang 36 dan D3 memegang 19. PIC menentukan akuntabilitas. Kolom owner teknis tidak mengubah penugasan.

## Cakupan pengujian lokal

Setiap nama uji di bawah merujuk ke `apps/api/tests/unit/test_<nama>.py`. Uji `business_commands` memeriksa persiapan perintah, penolakan parameter scope dari klien, allowlist dan referensi persetujuan. Uji domain lama masih memakai fixture peran lama. Tidak satu pun baris menyatakan penerimaan SaaS penuh.

| Urutan | Tugas | Hasil yang dituju | Uji lokal lulus | Integrasi tertunda |
|---|---|---|---|---|
| 1 | TASK-CTX-001 | Validasi konteks eksekusi agen | agent_context, graph_access | FG-04, FG-37 |
| 2 | TASK-SIG-001 | meninjau sinyal penurunan omzet | signal_review, decline, business_commands | FG-17, FG-04, FG-37 |
| 3 | TASK-ACT-001 | mengajukan perubahan harga beserta alasan | action_commands, price_proposal, business_commands | FG-04, FG-37 |
| 4 | TASK-KNO-001 | menerbitkan revisi panduan retur | publication, knowledge_ingest, hybrid_retrieval, business_commands | FG-04, FG-37 |
| 5 | TASK-SIG-002 | mengakui sinyal usaha yang telah ditinjau | acknowledge_command, acknowledgement, business_commands | FG-17, FG-04, FG-37 |
| 6 | TASK-EXE-001 | menjalankan usulan yang disetujui | execute_command, approval_gate, business_commands | FG-22, FG-04, FG-37 |
| 7 | TASK-ACT-002 | membatalkan usulan tindakan yang belum disetujui | cancel_command, cancellation, business_commands | FG-04, FG-37 |
| 8 | TASK-COP-001 | menanyakan kebijakan retur | citations, business_commands | FG-26, FG-04, FG-37 |
| 9 | TASK-KGR-001 | menautkan produk ke sumber pengetahuan | link, product_link, business_commands | FG-26, FG-04, FG-37 |
| 10 | TASK-MEM-001 | mengonfirmasi preferensi dengan bukti | confirm, confirmation, business_commands | FG-26, FG-04, FG-37 |
| 11 | TASK-KNO-002 | mengarsipkan versi pengetahuan yang usang | archive, business_commands | FG-04, FG-37 |
| 12 | TASK-LRN-001 | mencatat hipotesis dari evaluasi | hypothesis, business_commands | FG-24, FG-04, FG-37 |
| 13 | TASK-EXE-002 | mencoba ulang langkah alur kerja yang gagal dengan aman | retry_command, resume, business_commands | FG-22, FG-04, FG-37 |
| 14 | TASK-COP-002 | menjawab pertanyaan usaha dengan bukti | attribution, copilot_grounding, business_commands | FG-26, FG-04, FG-37 |
| 15 | TASK-KGR-002 | memastikan entitas produk yang ambigu | resolve, disambiguation, business_commands | FG-26, FG-04, FG-37 |
| 16 | TASK-PER-001 | memilih urutan kartu ringkasan | personalization, business_commands | FG-28, FG-04, FG-37 |
| 17 | TASK-MEM-002 | mencabut memori preferensi yang telah dikonfirmasi | revoke, revocation, business_commands | FG-26, FG-04, FG-37 |
| 18 | TASK-LRN-002 | meninjau hipotesis perbaikan sebelum diaktifkan | review, business_commands | FG-24, FG-04, FG-37 |
| 19 | TASK-EVL-001 | Regresi orkestrasi dan evaluasi AI | graph_access, citations, attribution | FG-26, FG-04, FG-37 |
| 20 | TASK-PER-002 | mengembalikan personalisasi ke pengaturan awal | personalization, business_commands | FG-28, FG-04, FG-37 |

## Handoff penyedia

- D1, FG-02 dan FG-04. Kirim identitas terverifikasi, pemilik tunggal, status aktif dan pemetaan ID bisnis ke tenant fisik. `business_slug` hanya untuk adapter internal selama kompatibilitas. Hapus ketergantungan pada membership sebelum cutover. Verifikasi pemutusan sesi, RLS dua akun dan karantina konflik.
- D3, FG-37. Sediakan keputusan entitlement `ai.run`, status langganan dan reservasi atomik per operasi. Snapshot kuota lokal tidak menggantikan reservasi produksi. Uji retry dan dua permintaan serentak.
- D2, FG-17 dan FG-24. Buktikan periode omzet, versi sumber dan outcome selesai sebelum menerima sinyal atau hipotesis.
- D1, FG-22 dan FG-34. Sediakan keputusan USER terikat hash, versi payload, kebijakan dan autentikasi ulang sesuai risiko. Referensi pada job saja tidak mengizinkan efek. Gerbang eksekusi lama masih memerlukan penyetuju berbeda.
- PM. JobService meneruskan resolver opsional ke LangGraph. Hubungkan implementasi penyedia ke konfigurasi aplikasi dan gateway setelah kontrak tersedia. Tanpa resolver, graph menolak model eksternal. Mock eksplisit hanya membuktikan jalur simulasi. Gateway menyiapkan perintah tanpa mengirim efek. API lama masih menggunakan slug dan verifikasi membership. Tidak ada fallback fixture produksi.

## Bukti dan batas

- LangGraph memeriksa identitas job terhadap konteks server dan memastikan instans model sama dengan yang diotorisasi oleh resolver. Penghitung negatif tidak menambah anggaran pemanggilan. Copilot memeriksa kembali sumber aktif dan menyalin kutipan tanpa mengirim dokumen ke model eksternal.
- Penggabungan peringkat leksikal dan semantik diuji terpisah. Embedding, indeks vektor aktif, agen spesialis, metering nyata dan evaluasi kualitas model langsung belum terbukti.
- Sembilan tampilan PM memakai tombol coba lagi saat bisnis tidak tersedia. Vitest memeriksa tiap tampilan. Figma `127:20575` dipakai sebagai referensi struktur. Tidak ada klaim kesetaraan visual. Browser tanpa sesi dialihkan ke login.
- Docker Compose dan infra lokal berjalan. Head Alembic dan database lokal `e4b7c2d91f30`. Tidak ada migrasi D1/D3, reset, pembayaran, deploy, commit atau push. OpenAPI dan klien sinkron pada 74 path. Smoke login, job dan event lulus.
- Playwright pada profil testing mencatat 27 lulus dan 9 gagal dari 36 sebelum penyesuaian tampilan PM. Enam selector Sandi ambigu, dua kegagalan consent dan satu undangan tim. Uji ulang development.spec.ts setelah perbaikan selector Sandi meloloskan pengalihan login dan unggah lampiran. Skenario job gagal karena halaman /copilot memuat Pertanyaan dan Tanya Copilot, sedangkan uji mencari Task Description. Formulir job lama tidak terpasang pada rute tersebut. Jalur akun ADMIN, checkout, dan migrasi data belum tersedia.
- Mistral Large 4 mengerjakan spesifikasi dan konteks agen. Flash Preview mengerjakan kontrak dan regresi dokumentasi. Nano tidak digunakan. Astra meninjau perubahan dan mengerjakan integrasi, tampilan dan verifikasi.

## Hasil pemeriksaan Docker

Validator menerima 39 kelompok fitur, 2.599 rekaman dan 96 tugas aktif. Tiga simulasi dalam memori mengubah PIC CTX, urutan CTX dan dependensi menuju FG-33 yang sudah dipensiunkan. Ketiganya ditolak.

`bun run check` lulus dengan 423 uji API dan 310 uji web, lint, typecheck, sinkronisasi kontrak dan build. `bun run test:integration` lulus dengan 127 uji. Regresi terpisah untuk kutipan dan penggabungan peringkat juga lulus. `bun run check:ci` berhenti pada pemeriksaan format. Setelah pemformatan dua uji personalisasi, Ruff masih melaporkan tiga berkas di luar lingkup PM (`settings_security/domain.py`, `test_settings_security.py`, `test_workspace_http.py`). Semua komponen PM yang diubah lulus Prettier.

## Menjalankan ulang

Dari root jalankan `docker compose -f compose.yaml -f compose.dev.yaml up -d --build`. Gunakan `docker compose -f compose.yaml -f compose.dev.yaml exec -T -w /workspace api` diikuti `python docs/registry/validate.py`, `bun run check`, `bun run test:integration` atau `bun run smoke`. Untuk browser gunakan `docker compose -f compose.yaml -f compose.dev.yaml --profile testing run --rm --no-deps e2e bun run --cwd apps/web test:e2e`. Kredensial demo lokal tersedia dari setup di `.oxii-demo-credentials`. Akun tersebut belum membuktikan provisioning dua peran.

## Peninjauan Git

Perubahan lokal terkumpul pada `feat/fg06-task-ctx-001-ai-context`. Branch lama di worktree lain tidak disentuh. Pisahkan perubahan dokumentasi dan integrasi per tugas sebelum PR. Pemilik repositori melakukan commit dan push. Judul usulan untuk fondasi adalah `feat(orchestration): validate business context before reasoning`.
