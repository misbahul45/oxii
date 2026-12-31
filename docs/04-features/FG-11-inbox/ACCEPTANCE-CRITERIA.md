# FG-11 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-INB-001 · D2 · riwayat tampil pada satu pelanggan yang dipilih

## Alur utama

- **REQ-INB-001** · USER dapat menautkan percakapan ke pelanggan; sistem menghasilkan **riwayat tampil pada satu pelanggan yang dipilih** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: nomor cocok dengan dua pelanggan.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## Arsip · REQ-INB-002 · menetapkan prospek kepada staf aktif

- USER dapat menetapkan prospek kepada staf aktif; hasil baca ulang adalah **penugasan dan riwayat perubahan tercatat**.
- Jika staf tidak aktif atau tidak berwenang, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
