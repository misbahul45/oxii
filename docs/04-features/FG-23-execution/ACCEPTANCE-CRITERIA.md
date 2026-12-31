# FG-23 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-EXE-001 · PM · satu pekerjaan memiliki bukti hasil untuk versi tersebut
- TASK-EXE-002 · PM · langkah gagal dilanjutkan tanpa mengulang langkah yang sudah selesai

## Alur utama

- **REQ-EXE-001** · USER dapat menjalankan usulan yang disetujui; sistem menghasilkan **satu pekerjaan memiliki bukti hasil untuk versi tersebut** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: persetujuan kedaluwarsa.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-EXE-002 · mencoba ulang langkah alur kerja yang gagal dengan aman

- USER dapat mencoba ulang langkah alur kerja yang gagal dengan aman; hasil baca ulang adalah **langkah gagal dilanjutkan tanpa mengulang langkah yang sudah selesai**.
- Jika lease dimiliki worker lain atau batas percobaan tercapai, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
