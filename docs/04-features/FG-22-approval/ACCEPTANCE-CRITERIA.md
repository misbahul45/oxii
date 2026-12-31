# FG-22 · Kriteria penerimaan

USER mengonfirmasi payload sendiri. Risiko tinggi memerlukan autentikasi ulang. Otorisasi independen eksternal tetap wajib.

- TASK-APR-001 · D1 · keputusan terikat pada versi payload dan identitas USER
- TASK-APR-002 · D1 · penolakan atau revisi tercatat dengan alasan dan versi sumber

## Alur utama

- **REQ-APR-001** · USER dapat meninjau usulan AI lalu mengonfirmasi atau menolak payload. Sistem menghasilkan **keputusan terikat pada versi payload dan identitas USER** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem memvalidasi status akun, kepemilikan bisnis, kebijakan, versi payload, hash integritas, masa berlaku, dan otorisasi sebelum eksekusi.
- Risiko tinggi memerlukan autentikasi ulang dan ambang risiko finansial tetap diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil dan memverifikasi outcome.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Payload yang berubah memerlukan konfirmasi baru.
- USER lain dan ADMIN dengan hak platform ditolak tanpa membocorkan keberadaan data lintas bisnis.
- Konfirmasi kedaluwarsa, tindakan canceled, dan akun suspended ditolak sebelum efek eksternal.
- `Idempotency-Key` sama menghasilkan satu efek. Isi yang berubah memerlukan `Idempotency-Key` baru dan konfirmasi baru.

## Bukti

BDD mencakup delapan kasus wajib berikut.

- BDD-APR-001 · USER yang benar mengonfirmasi tindakan.
- BDD-APR-002 · USER lain tidak dapat mengonfirmasi tindakan.
- BDD-APR-003 · ADMIN tidak dapat mengonfirmasi melalui hak platform.
- BDD-APR-004 · konfirmasi kedaluwarsa ditolak.
- BDD-APR-008 · payload berubah memerlukan konfirmasi baru.
- BDD-APR-009 · tindakan canceled tidak dapat dieksekusi.
- BDD-APR-010 · eksekusi berulang tidak menggandakan efek.
- BDD-APR-011 · akun suspended tidak dapat mengeksekusi tindakan.

Cakupan tambahan yang dipertahankan: BDD-APR-005 untuk concurrency, BDD-APR-006 untuk permintaan revisi, dan BDD-APR-007 untuk penolakan revisi yang tidak berwenang atau kedaluwarsa.

Spesifikasi tetap draft sampai kontrak dan data direview. Bukti runtime belum tersedia.

## REQ-APR-002 · menolak atau meminta revisi atas usulan yang belum layak

- USER dapat menolak atau meminta revisi atas usulan yang belum layak. Hasil baca ulang adalah **usulan kembali ke status revisi dengan alasan dan versi sumber tanpa eksekusi**.
- Jika identitas USER tidak sesuai, akun tidak aktif, atau usulan kedaluwarsa, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`. Request/correlation ID tetap membedakan percobaan.
