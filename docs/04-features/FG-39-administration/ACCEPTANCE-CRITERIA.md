# FG-39 · Kriteria penerimaan

ADMIN mengelola platform dengan audit. Isi bisnis memerlukan akses dukungan terbatas.

- TASK-ADM-001 · D3 · jejak audit memuat alasan dan masa berlaku akses
- TASK-ADM-002 · D3 · akses berakhir dan setiap penggunaan dapat diaudit
- TASK-ACC-001 · D3 · Suspensi mencabut sesi dan pemulihan tercatat tanpa akses isi bisnis
- TASK-ADJ-001 · D3 · Perubahan menyimpan alasan, nilai sebelum dan sesudah serta pelaku

## Alur utama

- **REQ-ADM-001** · ADMIN dapat meninjau permintaan akses dukungan terbatas; sistem menghasilkan **jejak audit memuat alasan dan masa berlaku akses** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: persetujuan pemilik tidak ada.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-ADM-002 · mencabut akses dukungan sementara

- ADMIN dapat mencabut akses dukungan sementara; hasil baca ulang adalah **akses berakhir dan setiap penggunaan dapat diaudit**.
- Jika grant tidak cocok dengan permintaan atau sesi operator masih aktif, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.

- REQ-ACC-001 · Suspensi mencabut sesi dan pemulihan tercatat tanpa akses isi bisnis

- REQ-ADJ-001 · Perubahan menyimpan alasan, nilai sebelum dan sesudah serta pelaku
