# FG-05 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-CMD-001 · USER membuka `/command-center` untuk memilih periode ringkasan penjualan. Sistem memeriksa identitas aktif dan izin command-center:use pada bisnis dari sesi. Jika diterima, kartu omzet menyertakan periode dan sumber.

Jika batal, kembali ke idle. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (periode terbalik), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-CMD-002 · menyimpan periode ringkasan pilihan

USER menggunakan `/command-center/period` untuk menyimpan periode ringkasan pilihan. Hasil berhasil: **ringkasan menampilkan periode, zona waktu, dan sumber metrik yang dipilih**. Jika rentang tanggal terbalik atau sumber data belum lengkap, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
