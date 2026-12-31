# FG-06 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-COP-001 · PM · jawaban mencantumkan kutipan dokumen aktif
- TASK-COP-002 · PM · jawaban menyertakan rujukan sumber berwenang dan batas kepastian
- TASK-CTX-001 · PM · Tolak ADMIN, akun nonaktif, bisnis asing, hak AI kosong dan kuota habis sebelum memanggil model
- TASK-EVL-001 · PM · Uji isolasi dua akun, batas iterasi, abstensi tanpa sumber dan pencegahan eksekusi mandiri

## Alur utama

- **REQ-COP-001** · USER dapat menanyakan kebijakan retur; sistem menghasilkan **jawaban mencantumkan kutipan dokumen aktif** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: dokumen rujukan sudah dicabut.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-COP-002 · menjawab pertanyaan usaha dengan bukti

- USER dapat menjawab pertanyaan usaha dengan bukti; hasil baca ulang adalah **jawaban menyertakan rujukan sumber berwenang dan batas kepastian**.
- Jika sumber tidak tersedia atau bertentangan, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.

- REQ-CTX-001 · Tolak ADMIN, akun nonaktif, bisnis asing, hak AI kosong dan kuota habis sebelum memanggil model

- REQ-EVL-001 · Uji isolasi dua akun, batas iterasi, abstensi tanpa sumber dan pencegahan eksekusi mandiri
