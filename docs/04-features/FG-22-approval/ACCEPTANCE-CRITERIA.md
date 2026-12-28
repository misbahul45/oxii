# FG-22 · Kriteria penerimaan

## Alur utama

- **REQ-APR-001** · penyetuju dapat menyetujui versi usulan yang ditampilkan; sistem menghasilkan **keputusan terikat pada versi dan identitas penyetuju** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: versi berubah saat ditinjau.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-APR-002 · meminta revisi atas usulan yang belum layak

- penyetuju dapat meminta revisi atas usulan yang belum layak; hasil baca ulang adalah **usulan kembali ke status revisi dengan alasan dan versi sumber**.
- Jika aktor bukan penyetuju atau usulan kedaluwarsa, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
