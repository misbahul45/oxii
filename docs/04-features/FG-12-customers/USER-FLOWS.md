# FG-12 · USER-FLOWS

UF-CUS-001 · staf penjualan membuka `/customers` untuk mencatat nama dan kode pelanggan. Sistem memeriksa identitas aktif dan izin customers:use pada tenant terpilih. Jika diterima, kode dapat dicari dalam ruang kerja.

Jika batal, kembali ke new. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (kode pelanggan telah dipakai), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-CUS-002 · memperbarui kontak pelanggan dengan persetujuan

staf penjualan menggunakan `/customers/contact` untuk memperbarui kontak pelanggan dengan persetujuan. Hasil berhasil: **kontak baru tersimpan dan perubahan sensitif diaudit**. Jika kontak duplikat atau tidak valid, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
