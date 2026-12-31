# FG-28 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-MEM-001 · USER membuka `/memory` untuk mengonfirmasi preferensi dengan bukti. Sistem memeriksa identitas aktif dan izin memory:use pada bisnis dari sesi. Jika diterima, memori dapat ditinjau dan dicabut.

Jika batal, kembali ke candidate. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (bukti tidak lagi tersedia), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-MEM-002 · mencabut memori preferensi yang telah dikonfirmasi

USER menggunakan `/memory/revoke` untuk mencabut memori preferensi yang telah dikonfirmasi. Hasil berhasil: **memori tidak dipakai pada konteks baru dan koreksi tercatat**. Jika aktor tidak memiliki izin atau versi memori berubah, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
