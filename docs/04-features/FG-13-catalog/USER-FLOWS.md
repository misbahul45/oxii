# FG-13 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-PRD-001 · USER membuka `/catalog` untuk mendaftarkan SKU dan nama produk. Sistem memeriksa identitas aktif dan izin catalog:use pada bisnis dari sesi. Jika diterima, produk muncul tepat sekali saat dicari lewat SKU.

Jika batal, kembali ke new. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (SKU sudah digunakan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-PRD-002 · mengarsipkan produk tanpa menghapus riwayat

USER menggunakan `/catalog/archive` untuk mengarsipkan produk tanpa menghapus riwayat. Hasil berhasil: **produk tidak tersedia untuk pesanan baru dan tetap ada di riwayat**. Jika pesanan terbuka atau reservasi masih merujuk produk, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
