# FG-27 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-KGR-001 · USER membuka `/knowledge-graph` untuk menautkan produk ke sumber pengetahuan. Sistem memeriksa identitas aktif dan izin knowledge-graph:use pada bisnis dari sesi. Jika diterima, relasi menyertakan bukti yang dapat dibuka.

Jika batal, kembali ke candidate. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (simpul tujuan sudah diarsipkan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-KGR-002 · memastikan entitas produk yang ambigu

USER menggunakan `/knowledge-graph/resolve` untuk memastikan entitas produk yang ambigu. Hasil berhasil: **tautan graph dibuat setelah identitas dan bukti dipastikan**. Jika entitas kandidat tidak dapat dibedakan, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
