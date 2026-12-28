# FG-38 · USER-FLOWS

UF-SUP-001 · anggota membuka `/support` untuk membuka tiket dengan kode insiden. Sistem memeriksa identitas aktif dan izin support:use pada tenant terpilih. Jika diterima, tiket memiliki nomor pelacakan tanpa akses otomatis ke data.

Jika batal, kembali ke new. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (lampiran mengandung rahasia), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-SUP-002 · menyunting rahasia dari tiket dukungan

anggota menggunakan `/support/redaction` untuk menyunting rahasia dari tiket dukungan. Hasil berhasil: **tiket menyimpan ringkasan tersunting tanpa kredensial atau token**. Jika rahasia masih ada di lampiran atau isi tiket, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
