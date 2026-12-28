# FG-21 · USER-FLOWS

UF-ACT-001 · manajer membuka `/action-center` untuk mengajukan perubahan harga beserta alasan. Sistem memeriksa identitas aktif dan izin action-center:use pada tenant terpilih. Jika diterima, usulan berversi menunggu keputusan tanpa efek eksternal.

Jika batal, kembali ke draft. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (harga usulan negatif), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-ACT-002 · membatalkan usulan tindakan yang belum disetujui

manajer menggunakan `/actions/cancel` untuk membatalkan usulan tindakan yang belum disetujui. Hasil berhasil: **usulan dibatalkan dan tidak dapat masuk antrean eksekusi**. Jika usulan sudah disetujui atau dijalankan, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
