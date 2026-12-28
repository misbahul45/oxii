# FG-13 · Kriteria penerimaan

## Alur utama

- **REQ-PRD-001** · pengelola katalog dapat mendaftarkan SKU dan nama produk; sistem menghasilkan **produk muncul tepat sekali saat dicari lewat SKU** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: SKU sudah digunakan.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-PRD-002 · mengarsipkan produk tanpa menghapus riwayat

- pengelola katalog dapat mengarsipkan produk tanpa menghapus riwayat; hasil baca ulang adalah **produk tidak tersedia untuk pesanan baru dan tetap ada di riwayat**.
- Jika pesanan terbuka atau reservasi masih merujuk produk, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
