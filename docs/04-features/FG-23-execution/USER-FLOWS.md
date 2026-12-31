# FG-23 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-EXE-001 · USER membuka `/execution` untuk menjalankan usulan yang disetujui. Sistem memeriksa identitas aktif dan izin execution:use pada bisnis dari sesi. Jika diterima, satu pekerjaan memiliki bukti hasil untuk versi tersebut.

Jika batal, kembali ke queued. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (persetujuan kedaluwarsa), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-EXE-002 · mencoba ulang langkah alur kerja yang gagal dengan aman

USER menggunakan `/execution/retry` untuk mencoba ulang langkah alur kerja yang gagal dengan aman. Hasil berhasil: **langkah gagal dilanjutkan tanpa mengulang langkah yang sudah selesai**. Jika lease dimiliki worker lain atau batas percobaan tercapai, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
