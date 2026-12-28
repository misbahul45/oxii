# FG-37 · Kriteria penerimaan

## Alur utama

- **REQ-BIL-001** · pemilik dapat memeriksa konsumsi kuota bulanan; sistem menghasilkan **sisa kuota memakai hak paket periode aktif** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: periode langganan tumpang tindih.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-BIL-002 · menangani kuota paket yang telah tercapai

- pemilik dapat menangani kuota paket yang telah tercapai; hasil baca ulang adalah **aksi di atas kuota ditolak dengan informasi pemakaian dan pilihan paket**.
- Jika meter periode atau hak paket tidak tersedia, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
