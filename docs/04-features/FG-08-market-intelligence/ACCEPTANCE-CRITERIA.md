# FG-08 · Kriteria penerimaan

## Alur utama

- **REQ-MKT-001** · analis dapat mencatat harga pesaing beserta sumber; sistem menghasilkan **observasi menampilkan tanggal dan asal harga** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: sumber tidak diberikan.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-MKT-002 · membandingkan observasi harga pesaing

- analis dapat membandingkan observasi harga pesaing; hasil baca ulang adalah **perbandingan menunjukkan produk, harga, sumber, dan waktu observasi**.
- Jika produk pembanding atau sumber tidak dapat diverifikasi, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
