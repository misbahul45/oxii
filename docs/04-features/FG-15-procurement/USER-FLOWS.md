# FG-15 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-PUR-001 · USER membuka `/procurement` untuk mencatat pesanan pembelian ke pemasok. Sistem memeriksa identitas aktif dan izin procurement:use pada bisnis dari sesi. Jika diterima, total mengikuti kuantitas dikali harga tanpa menambah stok.

Jika batal, kembali ke draft. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (kuantitas bernilai nol), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-PUR-002 · mencatat penerimaan barang sebagian

USER menggunakan `/procurement/receipts` untuk mencatat penerimaan barang sebagian. Hasil berhasil: **jumlah diterima dan sisa pesanan pembelian tercatat terpisah**. Jika jumlah diterima melebihi jumlah pesanan, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
