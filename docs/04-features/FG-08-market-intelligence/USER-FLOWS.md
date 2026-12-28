# FG-08 · USER-FLOWS

UF-MKT-001 · analis membuka `/market-intelligence` untuk mencatat harga pesaing beserta sumber. Sistem memeriksa identitas aktif dan izin market-intelligence:use pada tenant terpilih. Jika diterima, observasi menampilkan tanggal dan asal harga.

Jika batal, kembali ke draft. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (sumber tidak diberikan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-MKT-002 · membandingkan observasi harga pesaing

analis menggunakan `/market/compare` untuk membandingkan observasi harga pesaing. Hasil berhasil: **perbandingan menunjukkan produk, harga, sumber, dan waktu observasi**. Jika produk pembanding atau sumber tidak dapat diverifikasi, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
