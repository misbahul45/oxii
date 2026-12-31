# FG-01 · Kriteria penerimaan

Pengunjung melihat harga per bisnis. Pendaftaran selalu menghasilkan USER.

- TASK-PUB-001 · D2 · tautan pendaftaran tampil tanpa sesi
- TASK-PUB-002 · D2 · tautan panduan dan privasi tampil tanpa sesi

## Alur utama

- **REQ-PUB-001** · pengunjung membuka ringkasan produk tanpa login; tautan pendaftaran tersedia dan halaman tidak memuat data akun atau bisnis privat.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: tautan tujuan tidak tersedia.
- Tautan pendaftaran yang tidak tersedia disembunyikan dan kegagalan konfigurasi dapat didiagnosis.
- Akses halaman tidak memerlukan sesi atau tenant.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-PUB-002 · membuka panduan penggunaan dan informasi privasi

- pengunjung dapat membuka panduan penggunaan dan informasi privasi; hasil baca ulang adalah **tautan panduan dan privasi tampil tanpa sesi**.
- Jika tautan bantuan publik tidak tersedia, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
