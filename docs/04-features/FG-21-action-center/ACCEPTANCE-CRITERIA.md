# FG-21 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-ACT-001 · PM · usulan berversi menunggu keputusan tanpa efek eksternal
- TASK-ACT-002 · PM · usulan dibatalkan dan tidak dapat masuk antrean eksekusi

## Alur utama

- **REQ-ACT-001** · USER dapat mengajukan perubahan harga beserta alasan; sistem menghasilkan **usulan berversi menunggu keputusan tanpa efek eksternal** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: harga usulan negatif.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-ACT-002 · membatalkan usulan tindakan yang belum disetujui

- USER dapat membatalkan usulan tindakan yang belum disetujui; hasil baca ulang adalah **usulan dibatalkan dan tidak dapat masuk antrean eksekusi**.
- Jika usulan sudah disetujui atau dijalankan, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
