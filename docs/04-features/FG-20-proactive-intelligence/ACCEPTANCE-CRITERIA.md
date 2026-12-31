# FG-20 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-SIG-001 · PM · peringatan menunjukkan nilai awal dan selisih
- TASK-SIG-002 · PM · status, alasan, aktor, dan waktu tinjau tercatat

## Alur utama

- **REQ-SIG-001** · USER dapat meninjau sinyal penurunan omzet; sistem menghasilkan **peringatan menunjukkan nilai awal dan selisih** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: periode pembanding kosong.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-SIG-002 · mengakui sinyal usaha yang telah ditinjau

- USER dapat mengakui sinyal usaha yang telah ditinjau; hasil baca ulang adalah **status, alasan, aktor, dan waktu tinjau tercatat**.
- Jika sinyal sudah ditutup atau versi bukti berubah, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
