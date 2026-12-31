# FG-27 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-KGR-001 · PM · relasi menyertakan bukti yang dapat dibuka
- TASK-KGR-002 · PM · tautan graph dibuat setelah identitas dan bukti dipastikan

## Alur utama

- **REQ-KGR-001** · USER dapat menautkan produk ke sumber pengetahuan; sistem menghasilkan **relasi menyertakan bukti yang dapat dibuka** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: simpul tujuan sudah diarsipkan.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-KGR-002 · memastikan entitas produk yang ambigu

- USER dapat memastikan entitas produk yang ambigu; hasil baca ulang adalah **tautan graph dibuat setelah identitas dan bukti dipastikan**.
- Jika entitas kandidat tidak dapat dibedakan, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
