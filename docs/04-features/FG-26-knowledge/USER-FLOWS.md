# FG-26 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-KNO-001 · USER membuka `/knowledge` untuk menerbitkan revisi panduan retur. Sistem memeriksa identitas aktif dan izin knowledge:use pada bisnis dari sesi. Jika diterima, pencarian mengutip versi yang diterbitkan.

Jika batal, kembali ke draft. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (dokumen sumber kosong), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-KNO-002 · mengarsipkan versi pengetahuan yang usang

USER menggunakan `/knowledge/archive` untuk mengarsipkan versi pengetahuan yang usang. Hasil berhasil: **versi lama tidak dipakai pada pencarian baru dan tetap dapat diaudit**. Jika dokumen tidak memiliki versi aktif lain, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
