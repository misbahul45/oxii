# FG-13 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-PRD-001 · D2 · produk muncul tepat sekali saat dicari lewat SKU
- TASK-PRD-002 · D2 · produk tidak tersedia untuk pesanan baru dan tetap ada di riwayat

## Alur utama

- **REQ-PRD-001** · USER dapat mendaftarkan SKU dan nama produk; sistem menghasilkan **produk muncul tepat sekali saat dicari lewat SKU** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: SKU sudah digunakan.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-PRD-002 · mengarsipkan produk tanpa menghapus riwayat

- USER dapat mengarsipkan produk tanpa menghapus riwayat; hasil baca ulang adalah **produk tidak tersedia untuk pesanan baru dan tetap ada di riwayat**.
- Jika pesanan terbuka atau reservasi masih merujuk produk, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
