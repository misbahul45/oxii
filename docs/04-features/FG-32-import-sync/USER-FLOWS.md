# FG-32 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-SYN-001 · USER membuka `/import-sync` untuk memeriksa baris impor SKU. Sistem memeriksa identitas aktif dan izin import-sync:use pada bisnis dari sesi. Jika diterima, pratinjau memisahkan konflik sebelum penerapan.

Jika batal, kembali ke uploaded. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (kolom SKU hilang), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-SYN-002 · mengonfirmasi impor sebagian setelah pratinjau

USER menggunakan `/imports/confirm` untuk mengonfirmasi impor sebagian setelah pratinjau. Hasil berhasil: **baris valid diterapkan dan baris gagal tetap tersedia untuk diperbaiki**. Jika pemetaan berubah setelah pratinjau atau ada konflik duplikat, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
