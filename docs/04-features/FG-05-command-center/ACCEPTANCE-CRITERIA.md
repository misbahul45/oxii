# FG-05 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-CMD-001 · D2 · kartu omzet menyertakan periode dan sumber
- TASK-CMD-002 · D2 · ringkasan menampilkan periode, zona waktu, dan sumber metrik yang dipilih

## Alur utama

- **REQ-CMD-001** · USER dapat memilih periode ringkasan penjualan; sistem menghasilkan **kartu omzet menyertakan periode dan sumber** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: periode terbalik.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-CMD-002 · menyimpan periode ringkasan pilihan

- USER dapat menyimpan periode ringkasan pilihan; hasil baca ulang adalah **ringkasan menampilkan periode, zona waktu, dan sumber metrik yang dipilih**.
- Jika rentang tanggal terbalik atau sumber data belum lengkap, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
