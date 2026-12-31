# FG-32 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-SYN-001 · D3 · pratinjau memisahkan konflik sebelum penerapan
- TASK-SYN-002 · D3 · baris valid diterapkan dan baris gagal tetap tersedia untuk diperbaiki

## Alur utama

- **REQ-SYN-001** · USER dapat memeriksa baris impor SKU; sistem menghasilkan **pratinjau memisahkan konflik sebelum penerapan** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: kolom SKU hilang.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-SYN-002 · mengonfirmasi impor sebagian setelah pratinjau

- USER dapat mengonfirmasi impor sebagian setelah pratinjau; hasil baca ulang adalah **baris valid diterapkan dan baris gagal tetap tersedia untuk diperbaiki**.
- Jika pemetaan berubah setelah pratinjau atau ada konflik duplikat, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
