# Handoff PM untuk SaaS dua peran

Status terkini dan hasil per tugas ada di [penerimaan V5](../11-engineering-loop/PM-EVIDENCE-V5.md). Laporan berikut merupakan arsip integrasi awal.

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

- D1, FG-02 dan FG-04. Terkirim: identitas terverifikasi, pemilik tunggal, sesi platform terisolasi (PR #5 dan #7 pada master). Fixture uji PM sudah mengikuti kontrak: akun ADMIN di tenant platform, skenario USER memakai membership dan kepemilikan terverifikasi. Regresi silang pada tes eksekusi harga diperbaiki di sisi tes tanpa melemahkan pemeriksaan.
- D3, FG-37. Keputusan entitlement `ai.run` tersedia via katalog plan (PR #6). Status langganan dan reservasi atomik diimplementasikan PM atas izin owner (TASK-SUB-001, TASK-MTR-001): `billing_subscriptions` dan `billing_usage_records`, periode aktif tidak bertumpuk, retry dihitung sekali, konkurensi terbukti 1 RESERVED dari 8 permintaan paralel terhadap kuota 1. Sisa: sisi web billing, callback pembayaran (PAY-001), penjadwalan expire.
- D2, FG-17 dan FG-24. Buktikan periode omzet, versi sumber dan outcome selesai sebelum menerima sinyal atau hipotesis.
- D1, FG-22 dan FG-34. Sediakan keputusan USER terikat hash, versi payload, kebijakan dan autentikasi ulang sesuai risiko. Referensi pada job saja tidak mengizinkan efek. Gerbang eksekusi lama masih memerlukan penyetuju berbeda.
- PM. Resolver produksi kini berbasis langganan: `SubscriptionMeter` membaca hak langganan, entitlement, dan agregat kuota dari modul billing; `UsageMeter` billing menjadi penyedia reservasi produksi. Jalur development tetap `DevelopmentMeter` berbasis plan dengan `DEVELOPMENT_AI_PLAN_CODE`. Embedding nyata `text-embedding-3-small` 1024 dimensi terverifikasi live untuk indexing dan retrieval hybrid. Rincian di [PM-EVIDENCE-V4](../11-engineering-loop/PM-EVIDENCE-V4.md).

## Bukti historis sebelum pemeriksaan V3

- LangGraph memeriksa identitas job terhadap konteks server dan memastikan instans model sama dengan yang diotorisasi oleh resolver. Penghitung negatif tidak menambah anggaran pemanggilan. Copilot memeriksa kembali sumber aktif dan menyalin kutipan tanpa mengirim dokumen ke model eksternal.
- Penggabungan peringkat leksikal dan semantik diuji terpisah. Embedding, indeks vektor aktif, agen spesialis, metering nyata dan evaluasi kualitas model langsung belum terbukti.
- Sembilan tampilan PM memakai tombol coba lagi saat bisnis tidak tersedia. Vitest memeriksa tiap tampilan. Figma `127:20575` dipakai sebagai referensi struktur. Tidak ada klaim kesetaraan visual. Browser tanpa sesi dialihkan ke login.
- Docker Compose dan infra lokal berjalan. Head Alembic dan database lokal `e4b7c2d91f30`. Tidak ada migrasi D1/D3, reset, pembayaran, deploy, commit atau push. OpenAPI dan klien sinkron pada 74 path. Smoke login, job dan event lulus.
- Playwright pada profil testing mencatat 27 lulus dan 9 gagal dari 36 sebelum penyesuaian tampilan PM. Enam selector Sandi ambigu, dua kegagalan consent dan satu undangan tim. Uji ulang development.spec.ts setelah perbaikan selector Sandi meloloskan pengalihan login dan unggah lampiran. Skenario job gagal karena halaman /copilot memuat Pertanyaan dan Tanya Copilot, sedangkan uji mencari Task Description. Formulir job lama tidak terpasang pada rute tersebut. Jalur akun ADMIN, checkout, dan migrasi data belum tersedia.
- Mistral Large 4 mengerjakan spesifikasi dan konteks agen. Flash Preview mengerjakan kontrak dan regresi dokumentasi. Nano tidak digunakan. Astra meninjau perubahan dan mengerjakan integrasi, tampilan dan verifikasi.

## Hasil Docker sebelum V3

Validator menerima 39 kelompok fitur, 2.599 rekaman dan 96 tugas aktif. Tiga simulasi dalam memori mengubah PIC CTX, urutan CTX dan dependensi menuju FG-33 yang sudah dipensiunkan. Ketiganya ditolak.

`bun run check` lulus dengan 423 uji API dan 310 uji web, lint, typecheck, sinkronisasi kontrak dan build. `bun run test:integration` lulus dengan 127 uji. Regresi terpisah untuk kutipan dan penggabungan peringkat juga lulus. `bun run check:ci` berhenti pada pemeriksaan format. Setelah pemformatan dua uji personalisasi, Ruff masih melaporkan tiga berkas di luar lingkup PM (`settings_security/domain.py`, `test_settings_security.py`, `test_workspace_http.py`). Semua komponen PM yang diubah lulus Prettier.

## Menjalankan ulang

Dari root jalankan `docker compose -f compose.yaml -f compose.dev.yaml up -d --build`. Gunakan `docker compose -f compose.yaml -f compose.dev.yaml exec -T -w /workspace api` diikuti `python docs/registry/validate.py`, `bun run check`, `bun run test:integration` atau `bun run smoke`. Untuk browser gunakan `docker compose -f compose.yaml -f compose.dev.yaml --profile testing run --rm --no-deps e2e bun run --cwd apps/web test:e2e`. Kredensial demo lokal tersedia dari setup di `.oxii-demo-credentials`. Akun tersebut belum membuktikan provisioning dua peran.

## Integrasi V3

[Matriks bukti](../11-engineering-loop/PM-EVIDENCE-V3.md) memisahkan hasil lokal dan penerimaan. Status 20 tugas tetap INTEGRATION_PENDING. Dokumen ADR-008, 87 cerita JTBD, 11 skenario FG-22 dan arsip FG-33 menjadi acuan. Registri mencatat 2.603 rekaman, 39 fitur dan 96 tugas aktif.

| Area | Implementasi dan batas |
|---|---|
| CTX, EVL | Konsumen snapshot, pemeriksaan konteks per panggilan, reservasi dan finalisasi pemakaian dengan kunci operasi. Pengujian graph dan evaluasi lulus 27 kasus, termasuk enam rute spesialis dan satu rute umum memakai SpyProvider. Belum mengukur mutu, token, biaya atau latensi model langsung. |
| KNO, COP | PostgreSQL FTS, vektor JSONB per revisi, cosine dan RRF memakai rekaman yang tersedia. Verifikasi ulang sumber dan tenant, arsip serta pemulihan versi. Riwayat sepuluh pertanyaan di memori halaman, permintaan ulang dan abstensi. Pengujian memakai embedding offline yang disuntikkan. Pemasangan penyedia produksi belum selesai. |
| SIG, ACT | Bukti omzet dan pengakuan per versi, tampilan pengakuan setelah muat ulang, digest usulan dan tanda terima pembatalan. Periode produksi perlu bukti D2. |
| EXE | Jalur konfirmasi langsung menggunakan kontrak keputusan dan kebijakan, pemeriksaan ulang payload serta penguncian harga. Retry terbatas untuk kegagalan sementara. Endpoint lama masih memakai alur sebelumnya. |
| KGR, MEM | Provenans relasi dan resolusi kandidat, validasi sumber memori, identitas pencabut dan penghentian pengaruh preferensi yang dicabut. |
| LRN, PER | Bukti metrik serta salinan keputusan tinjauan tanpa aktivasi kebijakan. Kepadatan terkonfirmasi hanya digunakan saat belum ada pilihan manual. Reset lama ditolak setelah perubahan versi. |

Navigasi aplikasi mengambil gaya frame Figma `128:20547` dan logo `/logo.png` dari landing page. Layout mempertahankan navigasi khusus Tim dan Pengaturan. Formulir lama ruang kerja belum menjadi model satu bisnis. Pengujian host memeriksa logo, warna, lebar 248 px dan navigasi ponsel 390 px.

## Lingkungan lokal dan pembagian kerja

Mulai dengan `docker compose -f compose.yaml -f compose.dev.yaml up -d --build`. Gunakan konfigurasi lokal dari contoh proyek dengan `APP_ENV=development`, `DATABASE_URL` PostgreSQL Docker, `REDIS_URL` lokal dan `JOB_DISPATCH_PROVIDER=local_test`. Jalankan `uv run --locked python -m tests.pm_browser_fixture` di direktori API container pengembangan setelah setup. Fixture pm-evidence memakai kredensial demo lokal dan peran warisan. Jangan gunakan di produksi. Pada percobaan host awal, URL lokal memuat sandi demo. Harness mencegah submit HTML bawaan pada formulir sandi. Perbaikan alur login pra-hidrasi perlu tindak lanjut D1.

Rute PM meliputi `/copilot`, `/knowledge`, `/memory`, `/knowledge-graph`, `/action-center`, `/execution`, `/proactive-intelligence`, `/learning` dan `/personalization`. Kode lama untuk autentikasi, workspace dan data operasional tetap menjadi batas integrasi. D2 perlu memberikan bukti perintah operasional dan outcome, D3 perlu memverifikasi billing dan pembatasan ADMIN selain reservasi kuota.

Astra mengoordinasikan dan meninjau. Mistral Large 4 menangani konsumen CTX dan peringkat KNO, Mistral 5 Flash Preview menangani dokumen FG-22 dan UI riwayat COP. Konfigurasi pekerja V3 menggunakan high. Nano tidak digunakan. Tidak ada fallback produksi ke fixture.

## Verifikasi V3

- Docker, `bun run test:integration` lulus 137 kasus dengan dua peringatan Pydantic. Filter integrasi mengecualikan 492 unit. `bun run smoke` lulus untuk login, penyelesaian job dan event.
- Browser awal mencatat 33 lulus dan 11 gagal dari 44. Uji ulang sesudah perbaikan mencatat seluruh 12 kasus development dan lima kasus settings-security lulus sebelum sesi terputus. Kasus baru mencakup pemuatan kembali bukti sinyal. Bukti ini berasal dari beberapa eksekusi, bukan satu suite penuh yang hijau.
- Judul Dashboard kembali memakai Space Grotesk. Halaman dengan navigasi sendiri tidak lagi menampilkan header kedua. Uji memori yang sempat timeout lulus saat diulang. Kasus persetujuan opsional yang sempat menghasilkan Revoked juga lulus saat diulang. Perbedaan hasil itu belum membuktikan akar kegagalan pada layanan D1.
- `bun run check:ci` gagal pada format `oxii/modules/settings_security/domain.py`, `tests/integration/test_settings_security.py` dan `tests/integration/test_workspace_http.py` di API. Tahap selanjutnya tidak dijalankan oleh perintah tersebut. Berkas milik PIC lain tidak diformat ulang. Prettier berkas web yang diubah dan `git diff --check` lulus.
- Uji penyedia produksi D1, D2, D3, model langsung dan penagihan nyata tidak dijalankan. Integrasi lokal tidak menghapus dependensi ini.

- Pemeriksaan akhir `bun run check` lulus. Hasilnya 492 unit API, 319 unit web, dua peringatan lint, typecheck, sinkronisasi OpenAPI dan build produksi. Sebagian langkah menggunakan cache Turbo.
- Ketiga kasus team-live lulus pada pengulangan terpisah. Empat skenario D1 masih gagal pada berkas asli karena selector Sandi ambigu. Pada salinan diagnostik, kedua kasus account-security lulus dengan `getByLabel('Sandi', { exact: true })`. Kedua kasus workspace lulus setelah penyesuaian yang sama dan pemilihan judul Toko Alpha melalui role heading. Nama usaha juga muncul di header dan profil. Salinan tidak menggantikan berkas D1 di repositori.

## Peninjauan Git

Baseline awal `99a221a`. Reflog mencatat fast-forward eksternal ke `1e4183e` pada master. Periksa perubahan lokal sesudah titik tersebut sebelum review per tugas. Agen tidak membuat commit, merge, PR atau push. PM perlu meninjau penerimaan lintas penyedia sebelum rilis.
