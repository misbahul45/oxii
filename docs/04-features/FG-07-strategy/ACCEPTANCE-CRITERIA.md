# FG-07 · Kriteria penerimaan

## Alur utama

- **REQ-STR-001** · pemilik dapat menentukan target margin dan tenggat; sistem menghasilkan **rencana mencatat selisih dari margin awal** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: tenggat sudah lewat.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-STR-002 · meninjau kemajuan strategi terhadap KPI

- pemilik dapat meninjau kemajuan strategi terhadap KPI; hasil baca ulang adalah **kemajuan dihitung dari baseline, target, dan periode yang disepakati**.
- Jika baseline atau periode ukur tidak tersedia, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
