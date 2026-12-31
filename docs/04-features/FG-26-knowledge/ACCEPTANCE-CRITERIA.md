# FG-26 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-KNO-001 · PM · pencarian mengutip versi yang diterbitkan
- TASK-KNO-002 · PM · versi lama tidak dipakai pada pencarian baru dan tetap dapat diaudit

## Alur utama

- **REQ-KNO-001** · USER dapat menerbitkan revisi panduan retur; sistem menghasilkan **pencarian mengutip versi yang diterbitkan** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: dokumen sumber kosong.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-KNO-002 · mengarsipkan versi pengetahuan yang usang

- USER dapat mengarsipkan versi pengetahuan yang usang; hasil baca ulang adalah **versi lama tidak dipakai pada pencarian baru dan tetap dapat diaudit**.
- Jika dokumen tidak memiliki versi aktif lain, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
