# FG-34 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-POL-001 · D1 · versi kebijakan baru berlaku untuk usulan berikutnya
- TASK-POL-002 · D1 · evaluasi baru memakai revisi aktif dan keputusan lama tetap dapat diaudit

## Alur utama

- **REQ-POL-001** · USER dapat menetapkan batas persetujuan pengeluaran; sistem menghasilkan **versi kebijakan baru berlaku untuk usulan berikutnya** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: nilai ambang negatif.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-POL-002 · mengaktifkan revisi kebijakan baru

- USER dapat mengaktifkan revisi kebijakan baru; hasil baca ulang adalah **evaluasi baru memakai revisi aktif dan keputusan lama tetap dapat diaudit**.
- Jika revisi tidak valid atau penyetuju tidak berwenang, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
