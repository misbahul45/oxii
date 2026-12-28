# FG-27 · USER-FLOWS

UF-KGR-001 · editor membuka `/knowledge-graph` untuk menautkan produk ke sumber pengetahuan. Sistem memeriksa identitas aktif dan izin knowledge-graph:use pada tenant terpilih. Jika diterima, relasi menyertakan bukti yang dapat dibuka.

Jika batal, kembali ke candidate. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (simpul tujuan sudah diarsipkan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-KGR-002 · memastikan entitas produk yang ambigu

editor menggunakan `/knowledge-graph/resolve` untuk memastikan entitas produk yang ambigu. Hasil berhasil: **tautan graph dibuat setelah identitas dan bukti dipastikan**. Jika entitas kandidat tidak dapat dibedakan, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
