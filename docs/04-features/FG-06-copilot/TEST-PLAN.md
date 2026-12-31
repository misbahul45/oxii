# FG-06 · Rencana pengujian

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- **Unit**: validasi menanyakan kebijakan retur, aturan BR-COP-001, konflik versi, dan idempotency key.
- **Integrasi**: constraint persistence, isolasi tenant, transaksi atomik, dan dependensi FG-26.
- **E2E**: jalankan [UF-COP-001](USER-FLOWS.md) sebagai pemilik; pastikan jawaban mencantumkan kutipan dokumen aktif terlihat setelah pembacaan ulang.
- **Keamanan**: aktor tanpa izin/tenant salah tidak mendapat data atau efek samping.
- **Performa**: tentukan baseline dan volume realistis sebelum ambang p95; angka target belum dibuktikan.

[Skenario BDD](bdd/core.feature) dan [bukti lokal](../../11-engineering-loop/context/CURRENT-EXECUTION-STATE.md) mencakup pengujian sumber aktif, pencabutan, pengulangan dan konflik bukti. `test_evidence_flow.py` memeriksa layanan serta HTTP. Playwright membuka dua topik dan menolak workspace tanpa akses. k6 menjalankan kedua POST. Tinjau kutipan teks lengkap dan pencarian topik persis bersama tim C. Penyedia model eksternal belum diuji. Tabel berikut mengikuti status resmi registri.

## Kasus terdaftar

| ID | Jenis | Story | Flow | Status |
|---|---|---|---|---|
| UT-COP-001 | UT | US-COP-001 | UF-COP-001 | planned |
| IT-COP-001 | IT | US-COP-001 | UF-COP-001 | planned |
| E2E-COP-001 | E2E | US-COP-001 | UF-COP-001 | planned |
| K6-COP-001 | K6 | US-COP-001 | UF-COP-001 | planned |
| UT-COP-002 | UT | US-COP-002 | UF-COP-002 | planned |
| IT-COP-002 | IT | US-COP-002 | UF-COP-002 | planned |
| E2E-COP-002 | E2E | US-COP-002 | UF-COP-002 | planned |
| K6-COP-002 | K6 | US-COP-002 | UF-COP-002 | planned |

Semua baris adalah rancangan uji. Bukti runtime belum tersedia. Ambang performa ditetapkan setelah baseline terukur.

## Contoh uji bersama tim C untuk UF-COP-001

Gunakan dua tenant sintetis A dan B. Keduanya memiliki dokumen berjudul sama. Editor A menerbitkan versi A1 berisi “Sertakan bukti pembelian.” lalu A2 berisi “Lampirkan nomor pesanan.” Dokumen B1 hanya berisi “Gunakan formulir B.” Nilai ini khusus pengujian. Simpan identitas dokumen, `tenant_id`, `document_version_id`, `published_at` dan `content_digest` dari hasil publikasi. Pemilik A bertanya “Apa yang harus saya lampirkan untuk retur?”

| Skenario | Tindakan dan hasil yang harus dibuktikan |
|---|---|
| BDD-COP-001 | Setelah A1 diarsipkan, periksa kutipan persis dari A2 dan buka sumber sebagai pemilik A. Jawaban tidak menambahkan batas hari. Selama menunggu, UI tidak menampilkan kutipan lama. |
| BDD-COP-002 | Terbitkan A3 dan arsipkan A2 setelah pencarian tetapi sebelum pengiriman. Periksa ulang akses dan versi. Jangan kirim kutipan A2 atau simpan jawaban parsial. Tawarkan pencarian ulang. |
| BDD-COP-003 | Coba akses B1 dari A, lalu cabut akses pemilik A sebelum membuka kutipan A2. Tolak akses tanpa membocorkan isi, judul atau tautan terlarang. |
| BDD-COP-004 | Ulangi permintaan dengan kunci idempotensi sama dan request ID baru. Selama akses tetap sah, hanya ada satu hasil dan satu efek. Setelah pencabutan, hasil lama tidak boleh melewati pemeriksaan izin. |

UT-COP-001 memeriksa kecocokan kutipan dengan isi versi. IT-COP-001 memeriksa transaksi, perubahan akses dan retry terhadap penyedia asli. E2E-COP-001 memeriksa tampilan dan pembukaan sumber. K6-COP-001 menunggu beban serta ambang yang disepakati. Untuk UF-COP-002, uji sumber kosong dan dua sumber aktif yang bertentangan secara terpisah. Tampilkan keterbatasan bukti atau minta klarifikasi sesuai kontrak yang disepakati.

- UT-CTX-001, IT-CTX-001, E2E-CTX-001 · Tolak ADMIN, akun nonaktif, bisnis asing, hak AI kosong dan kuota habis sebelum memanggil model

- UT-EVL-001, IT-EVL-001, E2E-EVL-001 · Uji isolasi dua akun, batas iterasi, abstensi tanpa sumber dan pencegahan eksekusi mandiri
