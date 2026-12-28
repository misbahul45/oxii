# FG-39 · USER-FLOWS

UF-ADM-001 · administrator membuka `/administration` untuk meninjau permintaan akses dukungan terbatas. Sistem memeriksa identitas aktif dan izin administration:use pada tenant terpilih. Jika diterima, jejak audit memuat alasan dan masa berlaku akses.

Jika batal, kembali ke requested. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (persetujuan pemilik tidak ada), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-ADM-002 · mencabut akses dukungan sementara

administrator menggunakan `/admin/support-grants/revoke` untuk mencabut akses dukungan sementara. Hasil berhasil: **akses berakhir dan setiap penggunaan dapat diaudit**. Jika grant tidak cocok dengan permintaan atau sesi operator masih aktif, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
