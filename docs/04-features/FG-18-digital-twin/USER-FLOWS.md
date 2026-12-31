# FG-18 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-TWN-001 · USER membuka `/digital-twin` untuk membekukan kondisi bisnis per tanggal. Sistem memeriksa identitas aktif dan izin digital-twin:use pada bisnis dari sesi. Jika diterima, snapshot mencatat versi metrik dan waktu potong.

Jika batal, kembali ke collecting. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (metrik berasal dari periode berbeda), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-TWN-002 · membandingkan snapshot usaha deterministik

USER menggunakan `/digital-twin/compare` untuk membandingkan snapshot usaha deterministik. Hasil berhasil: **selisih metrik memakai versi sumber dan waktu potong yang tercatat**. Jika snapshot berasal dari tenant atau definisi metrik berbeda, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
