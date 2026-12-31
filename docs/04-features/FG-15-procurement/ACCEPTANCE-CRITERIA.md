# FG-15 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-PUR-001 · D2 · total mengikuti kuantitas dikali harga tanpa menambah stok
- TASK-PUR-002 · D2 · jumlah diterima dan sisa pesanan pembelian tercatat terpisah

## Alur utama

- **REQ-PUR-001** · USER dapat mencatat pesanan pembelian ke pemasok; sistem menghasilkan **total mengikuti kuantitas dikali harga tanpa menambah stok** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: kuantitas bernilai nol.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-PUR-002 · mencatat penerimaan barang sebagian

- USER dapat mencatat penerimaan barang sebagian; hasil baca ulang adalah **jumlah diterima dan sisa pesanan pembelian tercatat terpisah**.
- Jika jumlah diterima melebihi jumlah pesanan, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
