# Alur pengguna dua peran

Dokumen ini adalah acuan kanonik untuk `docs/05-userflows` pada model Two-Role Single-Business SaaS. Dokumen ini mensuperses alur lama yang bertentangan. Semua alur di sini masih berstatus spesifikasi sampai dibuktikan oleh implementasi dan [rencana regresi](../08-testing/TWO-ROLE-REGRESSION-AND-E2E.md).

Acuan produk dan domain berada di [model produk](../01-product/TWO-ROLE-PRODUCT-MODEL.md) serta [model domain](../02-domain/TWO-ROLE-DOMAIN-MODEL.md).

## Aktor dan batas otorisasi

| Aktor | Status | Akses |
|---|---|---|
| `USER` | Satu dari dua peran akun | Seluruh modul bisnis milik sendiri sesuai status akun, entitlement, kuota, dan policy |
| `ADMIN` | Satu dari dua peran akun | Metadata dan operasi platform, tanpa akses otomatis ke konten privat pelanggan |
| Pengunjung | Belum memiliki akun | Landing, bantuan publik, pendaftaran, login, dan pemulihan akun |
| Sistem | Bukan peran manusia | Worker, job, dan agent dengan konteks yang diterbitkan server |

PM, D1, D2, dan D3 adalah penugasan engineering. Plan, agent AI, worker, pelanggan, dan karyawan sebagai record bisnis bukan peran akun.

## Registrasi dan onboarding USER

1. Pengunjung membuka landing dan memilih pendaftaran.
2. Server membuat akun dengan `role = USER`. Form publik tidak menerima `role`, `tenant_id`, `business_id`, atau `owner_user_id`.
3. USER memverifikasi email dan masuk.
4. Server memprovision tepat satu bisnis dengan operasi idempoten. Request onboarding yang berjalan bersamaan tidak boleh membuat bisnis ganda.
5. USER melanjutkan onboarding percakapan atau melengkapi Profil Bisnis secara manual.
6. Server menetapkan konteks bisnis dari akun terautentikasi. USER tidak memilih workspace atau bisnis.
7. USER membuka Command Center setelah profil minimal terpenuhi.
8. Selama onboarding belum selesai, USER kembali ke onboarding. Sistem tidak menampilkan workspace picker, undangan tim, atau pembagian peran bisnis.

USER yang kembali masuk langsung menuju bisnisnya. ADMIN yang masuk langsung menuju Admin Dashboard. ADMIN boleh ada tanpa bisnis.

## Operasi bisnis USER

USER memiliki otoritas penuh atas modul bisnis milik sendiri. Entitlement mengatur akses komersial dan konsumsi resource. Status akun, status langganan, kuota, dan policy eksekusi tetap diperiksa terpisah.

| Kelompok | Modul |
|---|---|
| Utama | Command Center, AI Copilot, Action Center, Notifications |
| Bisnis | Penjualan, Pelanggan, Inbox, Produk, Persediaan, Pengadaan, Keuangan |
| Pertumbuhan | Strategi, Market Intelligence, Marketing Studio, Analitik |
| Kecerdasan AI | Business Digital Twin, What-If Sandbox, Knowledge Base, Ingatan AI, Otomatisasi, Persetujuan, Hasil Tindakan |
| Data dan integrasi | Integration Hub, Import dan Sinkronisasi |
| Pengaturan | Profil Bisnis, Akun dan Keamanan, Langganan dan Tagihan, Bantuan |

Setiap request melewati urutan berikut.

1. Server memvalidasi sesi dan status akun.
2. Server memastikan `role = USER` untuk endpoint bisnis.
3. Server menyelesaikan dan memvalidasi kepemilikan satu bisnis.
4. Server menetapkan batas isolasi database.
5. Service memeriksa entitlement dan kuota bila operasi memakainya.
6. Service menjalankan operasi, lalu mencatat audit dan usage yang berlaku.

## Konfirmasi dan eksekusi AI

1. USER meminta analisis atau tindakan untuk bisnisnya.
2. Agent menerima `account_id`, `business_id`, status akun, subscription context, entitlement, usage, policy, dan correlation ID dari server.
3. Agent hanya mengusulkan tindakan. Agent tidak memilih bisnis lain dan tidak memberi izin kepada dirinya sendiri.
4. Server menampilkan deskripsi tindakan, perubahan payload, biaya, risiko, bukti, asumsi, versi, SHA-256 payload, policy, dampak kuota, idempotency key, dan kedaluwarsa.
5. USER yang memiliki bisnis tersebut memberikan keputusan langsung. Aksi berisiko memerlukan autentikasi ulang terbaru.
6. Perubahan material membuat versi dan hash baru. Keputusan lama menjadi tidak berlaku.
7. Executor memeriksa ulang akun, kepemilikan, entitlement, kuota, policy, approval, hash, expiry, dan idempotency segera sebelum efek eksternal.
8. ADMIN tidak dapat menyetujui atau menjalankan tindakan AI pelanggan melalui permissions administrasi.
9. Hasil yang tidak pasti berstatus `unknown` dan direkonsiliasi sebelum retry.

Skema konkret untuk D1 confirmation dan PM AI berada di [kontrak penyedia](../07-contracts/TWO-ROLE-PROVIDER-SCHEMAS.md).

## Langganan dan pemakaian

1. USER memulai trial atau memilih plan yang tersedia.
2. Server membuat checkout. Halaman sukses browser tidak mengaktifkan langganan.
3. Backend memverifikasi signature, delivery ID, nominal, mata uang, dan reference payment provider.
4. Callback duplikat atau terlambat tidak menambah periode atau mengubah plan dua kali.
5. Server mencatat usage secara atomik dan menampilkan sisa kuota kepada USER.
6. Kuota habis membatasi operasi yang ter-meter. Kondisi ini berbeda dari akun suspended dan langganan kedaluwarsa.
7. Upgrade atau downgrade menghitung ulang entitlement pada waktu efektif yang tercatat.
8. Langganan kedaluwarsa tidak menghapus data bisnis. Login, pemulihan akun, langganan, riwayat tagihan, dukungan, dan ekspor tetap tersedia sesuai policy.

## Dukungan dan administrasi platform

USER membuka tiket dukungan untuk bisnisnya. ADMIN menangani tiket, pengguna terdaftar, metadata bisnis, plan, langganan, pembayaran terverifikasi, usage, notifikasi platform, audit, kesehatan sistem, dan konfigurasi platform.

ADMIN melihat metadata yang diperlukan untuk operasi platform. Dashboard biasa tidak menampilkan percakapan privat, record pelanggan, transaksi bisnis, dokumen unggahan, memori AI, kredensial, atau knowledge privat. Akses dukungan ke data privat memerlukan otorisasi eksplisit, scope terbatas, masa berlaku, pencabutan, dan audit. Impersonasi tidak terbatas tidak diizinkan.

Tindakan sensitif ADMIN memerlukan konfirmasi eksplisit dan alasan. Setiap perubahan menghasilkan audit platform.

## Isolasi dua pelanggan

USER A dan USER B masing-masing memiliki satu bisnis yang berbeda. Keduanya dapat memakai SKU yang sama tanpa berbagi objek. Data operasi, knowledge, memori, retrieval, checkpoint, cache, file, job, langganan, usage, dan storage tetap terisolasi. USER A tidak dapat membaca atau mengubah bisnis USER B melalui UI, API, tool AI, atau job tertunda.

## Migrasi dari model lama

1. Pemilik bisnis lama yang tidak ambigu dipetakan menjadi `USER` dengan data bisnis tetap utuh.
2. Administrator platform lama yang tidak ambigu dipetakan menjadi `ADMIN`.
3. Mantan karyawan tidak otomatis dipromosikan menjadi `USER` pemilik bisnis.
4. Kepemilikan ganda atau akun dengan banyak workspace dicatat sebagai konflik migrasi. Akses yang tidak aman ditahan sampai konflik diselesaikan.
5. Session dan claim lama diperbarui atau dicabut agar tidak memulihkan permissions yang sudah retired.
6. Operasi workspace, undangan, membership, dan penetapan peran bisnis dinonaktifkan setelah caller bermigrasi.

## Navigasi target

Rute berikut adalah usulan kontrak UX. Ketersediaan runtime harus dibuktikan terpisah.

| Area | Entry point |
|---|---|
| USER utama | `/command-center`, `/copilot`, `/action-center`, `/notifications` |
| USER bisnis | `/sales`, `/customers`, `/inbox`, `/catalog`, `/inventory`, `/procurement`, `/finance` |
| USER pertumbuhan | `/strategy`, `/market-intelligence`, `/marketing`, `/analytics` |
| USER AI | `/digital-twin`, `/sandbox`, `/knowledge`, `/memory`, `/automation-policy`, `/approval`, `/outcome` |
| USER data | `/integrations`, `/import-sync` |
| USER pengaturan | `/business`, `/settings-security`, `/billing`, `/support` |
| ADMIN | `/admin`, `/admin/users`, `/admin/businesses`, `/admin/subscriptions`, `/admin/plans`, `/admin/billing`, `/admin/usage`, `/admin/support`, `/admin/audit-logs`, `/admin/health`, `/admin/settings` |

Navigasi hanya membantu UX. API dan tool tetap melakukan otorisasi pada setiap request.

## Flow lama yang retired

ID berikut dipertahankan untuk traceability. ID tersebut tidak boleh dipakai sebagai perilaku produk aktif.

| ID baseline | Keputusan target |
|---|---|
| `UF-WSP-001`, `UF-WSP-002` | Retired. Digantikan oleh resolusi otomatis satu bisnis dan Profil Bisnis |
| `UF-TEM-001`, `UF-TEM-002` | Retired. Undangan, membership, dan penghapusan anggota bukan fitur produk |
| `UF-INB-002` | Retired. Penugasan prospek kepada staf tidak berlaku pada model satu USER |
| `PG-WSP-001`, `PG-WSP-002`, `PG-TEM-001`, `PG-TEM-002`, `PG-INB-002` | Retired bersama flow terkait |
| `API-WSP-001`, `API-WSP-002`, `API-TEM-001`, `API-TEM-002`, `API-INB-002` | Retired dan tidak boleh memberi permissions lama |
| `EVT-WSP-001`, `EVT-WSP-002`, `EVT-TEM-001`, `EVT-TEM-002`, `EVT-INB-002` | Retired untuk consumer baru. Riwayat lama tetap dapat diaudit |

Tabel registry Markdown lain di direktori ini adalah baseline historis sampai PM menyelaraskan registry canonical. Dokumen ini adalah acuan target untuk pembaca dan implementor.

## State antarmuka dan pemulihan

| Kondisi | Perilaku yang diharapkan |
|---|---|
| Email belum terverifikasi | Tahan akses operasional dan sediakan pengiriman ulang yang aman |
| Onboarding belum selesai | Kembali ke onboarding tanpa meminta pilihan bisnis |
| Provisioning konflik | Tampilkan status terbaru dan jangan membuat bisnis kedua |
| Akun suspended | Tolak operasi dan pending action, lalu jelaskan jalur pemulihan |
| Langganan kedaluwarsa | Batasi operasi berbayar tanpa menghapus data atau akses akun |
| Kuota habis | Tampilkan pemakaian, batas, periode reset, dan pilihan plan |
| USER membuka route ADMIN | Tolak tanpa membocorkan metadata platform |
| ADMIN membuka data privat pelanggan | Tolak kecuali grant dukungan yang sah dan masih berlaku |
| Payload berubah setelah konfirmasi | Minta konfirmasi baru untuk versi dan hash baru |
| Hasil eksternal tidak pasti | Tampilkan `unknown` dan rekonsiliasi sebelum retry |

[Daftar bagian](README.md)
