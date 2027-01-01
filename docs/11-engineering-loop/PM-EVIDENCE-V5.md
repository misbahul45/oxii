# Penerimaan PM V5

Baseline `7bb66da` dan cabang `fix/pm-production-acceptance`. Ruang lingkup mencakup 18 tugas awal dan dua tambahan FG-06. Pemilik meninjau pekerjaan sebelumnya dan mengizinkan rilis ke master. Status `VERIFIED` mengacu pada kriteria penerimaan aplikasi. Pemeriksaan kesehatan deployment terpisah dari pengujian perilaku setiap akun.

## Hasil per tugas

PIC seluruh baris adalah PM. [Registri tugas](../registry/implementation-tasks.json) menyimpan nama berkas uji pada `local_verification.tests`. [Matriks V4](PM-EVIDENCE-V4.md) mencatat kondisi sebelum perbaikan.

| Tugas | Fitur | Hasil yang diperiksa |
|---|---|---|
| TASK-CTX-001 | FG-06 | Konteks agen menolak ADMIN, akun nonaktif, pemilik asing, hak kosong dan kuota habis sebelum panggilan model. |
| TASK-SIG-001 | FG-20 | Sinyal penurunan omzet memakai baris transaksi yang memenuhi syarat. Bukti yang berubah harus ditinjau ulang. |
| TASK-ACT-001 | FG-21 | Usulan berisi nominal, alasan dan versi. Harga belum berubah saat usulan dibuat. |
| TASK-KNO-001 | FG-26 | Publikasi dan revisi aktif terlihat pada pencarian. USER terverifikasi juga diuji lewat browser. |
| TASK-SIG-002 | FG-20 | Pengakuan menyimpan status dan bukti tinjauan. Perubahan sumber membatalkan pengakuan lama. |
| TASK-EXE-001 | FG-23 | Keputusan independen terikat ke isi usulan. Pengulangan permintaan tidak menggandakan perubahan harga. |
| TASK-ACT-002 | FG-21 | Pembatalan menghentikan eksekusi usulan tanpa mengubah harga. |
| TASK-COP-001 | FG-06 | Jawaban retur mengutip bukti aktif. Uji browser mencakup abstensi tanpa bukti. |
| TASK-KGR-001 | FG-27 | Tautan produk memuat dokumen dan versi aktif serta menolak produk bisnis lain. |
| TASK-MEM-001 | FG-28 | Preferensi terkonfirmasi merujuk versi bukti aktif dan muncul di konteks. |
| TASK-KNO-002 | FG-26 | Arsip v2 mengembalikan v1 sebagai sumber aktif dan membatalkan replay atas bukti usang. |
| TASK-LRN-001 | FG-30 | Hipotesis mengikat evaluasi selesai dan versi sumber yang cocok. |
| TASK-EXE-002 | FG-23 | Retry verifikasi yang gagal mempertahankan langkah perubahan harga dan riwayat dua harga. |
| TASK-COP-002 | FG-06 | Jawaban terikat sumber dan batas kepastian. Uji Flaz mencakup streaming, riwayat dan replay. |
| TASK-KGR-002 | FG-27 | Resolusi mengikat kandidat yang dipilih dan sumber. Pilihan di luar kandidat ditolak. |
| TASK-PER-001 | FG-29 | Penyimpanan urutan kartu dan kepadatan terikat pengguna dan bertahan setelah muat ulang. |
| TASK-MEM-002 | FG-28 | Pencabutan tercatat dengan koreksi dan menghapus pengaruh preferensi pada pembacaan berikutnya. |
| TASK-LRN-002 | FG-30 | Tinjauan menyimpan peninjau dan keputusan tanpa mengaktifkan kebijakan baru. |
| TASK-EVL-001 | FG-06 | Regresi memeriksa isolasi, batas iterasi, abstensi dan larangan persetujuan sendiri. |
| TASK-PER-002 | FG-29 | Reset mengembalikan nilai awal. Versi yang sudah berubah dan penggunaan ulang kunci yang salah ditolak. |

## Cara verifikasi

`bun run check:ci` lulus, termasuk 198 uji integrasi PostgreSQL dan smoke test login, penyelesaian job serta event. Pydantic memberikan satu peringatan dalam tes undangan tim. Uji kegagalan verifikasi harga menyuntikkan timeout setelah perubahan harga agar retry dapat diuji tanpa menulis harga kedua kali.

Vercel CLI mempromosikan deployment `dpl_FziTX85cX3TtjHgQrRwrMHMDEERM` ke [domain produksi](https://oxii-beta.vercel.app). Keenam pemeriksaan HTTP di bawah memberikan hasil yang sama setelah promosi. Readiness melaporkan PostgreSQL dan Redis siap. Rilis berasal dari salinan berkas aplikasi di working tree. Sinkronisasi Git ke master masih menunggu pemilik saat pemeriksaan dilakukan.

Pengujian Docker mencatat 737 uji unit API dan 432 uji unit web lulus. Kontrak OpenAPI sesuai dengan 84 path. Validasi registri meliputi 39 grup fitur, 2.604 entri dan 96 tugas aktif, termasuk 20 tugas PM. Playwright meluluskan 12 skenario development dan dua skenario eksekusi dengan respons BFF terisolasi.

Pada deployment Production sebelum pengalihan domain, API health dan readiness mengembalikan HTTP 200. Permintaan tanpa sesi ke dokumen pengetahuan dan langganan mendapat HTTP 401. Halaman utama mendapat HTTP 200 dan halaman billing mengarahkan pengunjung tanpa sesi dengan HTTP 307.

- Dalam Docker development dengan database lokal, jalankan `bun run check:ci`. Periksa juga `python3 docs/registry/validate.py` dan `git diff --check`. Tidak ada migrasi baru.
- Jalankan Playwright `development.spec.ts` dan `pm-execution.spec.ts` dengan layanan QA lokal. Dua tes eksekusi memakai respons BFF terisolasi. Tes API `test_price_execution.py` memeriksa efek harga dengan PostgreSQL, termasuk percobaan ulang dan pemeriksaan identitas keputusan.
- Uji browser tambahan memakai USER yang didaftarkan dan diverifikasi secara lokal, bisnis yang diprovisikan lewat API, dan trial aktif. Publikasi melalui BFF berhasil. Pembuatan dan penerimaan hipotesis memakai evaluasi dari data uji lokal. Kedua permintaan pembelajaran mendapat HTTP 200.
- Uji provider memakai data sintetis dan API aplikasi lokal dengan meter langganan, tanpa grant pengembangan. Flaz `deepseek-v4-flash` mengembalikan HTTP 200, 16 event, tujuh delta teks dan `run.completed`. Replay dengan kunci yang sama mengembalikan respons identik. Pemakaian berubah dari nol menjadi satu setelah dua permintaan.
- Mistral Large 4 meninjau akses rute. Mistral 5 Flash menangani navigasi dan pengujian browser. Otorisasi akhir tetap pada server.

## Batas operasional

Rute bisnis di Preview dan Production memerlukan sesi USER aktif dan kepemilikan terverifikasi. Pengaturan workspace lama hanya tersedia secara lokal. Pemeriksaan hak embedding mencakup persetujuan pemrosesan, status, entitlement dan kuota. Meter percakapan menghitung permintaan AI, bukan setiap potongan teks.

Keputusan harga lama tanpa hash payload harus ditinjau kembali. Pengusul tidak dapat menyetujui usulannya sendiri. Uji eksekusi memakai usulan independen yang disiapkan sebagai prasyarat. Tidak ada perubahan harga nyata atau pembayaran pelanggan dalam pengujian.

Konfigurasi Flaz dipasang hanya di Production. Preview membutuhkan lingkungan terisolasi tersendiri. Callback pembayaran dan penjadwalan kedaluwarsa berada di luar 20 tugas PM. Kepemilikan D1, D2 dan D3 tidak berubah.
