# FG-22 · USER-FLOWS

UF-APR-001 · penyetuju membuka `/approval` untuk menyetujui versi usulan yang ditampilkan. Sistem memeriksa identitas aktif dan izin approval:use pada tenant terpilih. Jika diterima, keputusan terikat pada versi dan identitas penyetuju.

Jika batal, kembali ke pending. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (versi berubah saat ditinjau), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-APR-002 · meminta revisi atas usulan yang belum layak

penyetuju menggunakan `/approvals/revision` untuk meminta revisi atas usulan yang belum layak. Hasil berhasil: **usulan kembali ke status revisi dengan alasan dan versi sumber**. Jika aktor bukan penyetuju atau usulan kedaluwarsa, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
