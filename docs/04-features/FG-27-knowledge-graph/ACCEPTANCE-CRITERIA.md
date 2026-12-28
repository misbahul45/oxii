# FG-27 · Kriteria penerimaan

## Alur utama

- **REQ-KGR-001** · editor dapat menautkan produk ke sumber pengetahuan; sistem menghasilkan **relasi menyertakan bukti yang dapat dibuka** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: simpul tujuan sudah diarsipkan.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-KGR-002 · memastikan entitas produk yang ambigu

- editor dapat memastikan entitas produk yang ambigu; hasil baca ulang adalah **tautan graph dibuat setelah identitas dan bukti dipastikan**.
- Jika entitas kandidat tidak dapat dibedakan, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
