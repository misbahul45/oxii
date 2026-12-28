# FG-35 · USER-FLOWS

UF-NTF-001 · anggota membuka `/notifications` untuk menandai pemberitahuan sebagai dibaca. Sistem memeriksa identitas aktif dan izin notifications:use pada tenant terpilih. Jika diterima, jumlah belum dibaca berkurang sekali.

Jika batal, kembali ke unread. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (pemberitahuan milik akun lain), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-NTF-002 · mengubah preferensi pemberitahuan per kategori

anggota menggunakan `/notifications/preferences` untuk mengubah preferensi pemberitahuan per kategori. Hasil berhasil: **hanya kategori terpilih yang dikirim dan preferensi tersimpan per pengguna**. Jika kategori tidak dikenal atau kanal tidak tersedia, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
