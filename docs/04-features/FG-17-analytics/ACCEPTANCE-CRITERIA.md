# FG-17 · Kriteria penerimaan

## Alur utama

- **REQ-ANA-001** · analis dapat menghitung omzet pesanan terpenuhi per hari; sistem menghasilkan **hasil mengecualikan pesanan batal** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: zona waktu usaha belum ditetapkan.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-ANA-002 · membandingkan periode yang setara

- analis dapat membandingkan periode yang setara; hasil baca ulang adalah **perbandingan mencantumkan periode, zona waktu, sumber, dan perubahan nilai**.
- Jika periode atau definisi KPI tidak dapat dibandingkan, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
