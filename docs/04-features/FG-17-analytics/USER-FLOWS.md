# FG-17 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-ANA-001 · USER membuka `/analytics` untuk menghitung omzet pesanan terpenuhi per hari. Sistem memeriksa identitas aktif dan izin analytics:use pada bisnis dari sesi. Jika diterima, hasil mengecualikan pesanan batal.

Jika batal, kembali ke pending. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (zona waktu usaha belum ditetapkan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-ANA-002 · membandingkan periode yang setara

USER menggunakan `/analytics/compare` untuk membandingkan periode yang setara. Hasil berhasil: **perbandingan mencantumkan periode, zona waktu, sumber, dan perubahan nilai**. Jika periode atau definisi KPI tidak dapat dibandingkan, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
