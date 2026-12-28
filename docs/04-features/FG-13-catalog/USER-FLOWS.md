# FG-13 · USER-FLOWS

UF-PRD-001 · pengelola katalog membuka `/catalog` untuk mendaftarkan SKU dan nama produk. Sistem memeriksa identitas aktif dan izin catalog:use pada tenant terpilih. Jika diterima, produk muncul tepat sekali saat dicari lewat SKU.

Jika batal, kembali ke new. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (SKU sudah digunakan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-PRD-002 · mengarsipkan produk tanpa menghapus riwayat

pengelola katalog menggunakan `/catalog/archive` untuk mengarsipkan produk tanpa menghapus riwayat. Hasil berhasil: **produk tidak tersedia untuk pesanan baru dan tetap ada di riwayat**. Jika pesanan terbuka atau reservasi masih merujuk produk, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
