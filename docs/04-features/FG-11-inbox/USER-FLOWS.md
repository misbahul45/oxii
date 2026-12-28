# FG-11 · USER-FLOWS

UF-INB-001 · staf penjualan membuka `/inbox` untuk menautkan percakapan ke pelanggan. Sistem memeriksa identitas aktif dan izin inbox:use pada tenant terpilih. Jika diterima, riwayat tampil pada satu pelanggan yang dipilih.

Jika batal, kembali ke unassigned. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (nomor cocok dengan dua pelanggan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-INB-002 · menetapkan prospek kepada staf aktif

staf penjualan menggunakan `/inbox/leads/assignment` untuk menetapkan prospek kepada staf aktif. Hasil berhasil: **penugasan dan riwayat perubahan tercatat**. Jika staf tidak aktif atau tidak berwenang, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
