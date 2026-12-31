# FG-01 · USER-FLOWS

Pengunjung melihat harga per bisnis. Pendaftaran selalu menghasilkan USER.

UF-PUB-001 · pengunjung membuka `/` untuk membuka ringkasan produk. Sistem memeriksa akses publik tanpa data privat. Jika diterima, tautan pendaftaran tampil tanpa sesi.

Jika batal, kembali ke public. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (tautan tujuan tidak tersedia), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-PUB-002 · membuka panduan penggunaan dan informasi privasi

pengunjung menggunakan `/help` untuk membuka panduan penggunaan dan informasi privasi. Hasil berhasil: **tautan panduan dan privasi tampil tanpa sesi**. Jika tautan bantuan publik tidak tersedia, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
