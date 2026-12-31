# FG-17 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-ANA-001 · D2 · hasil mengecualikan pesanan batal
- TASK-ANA-002 · D2 · perbandingan mencantumkan periode, zona waktu, sumber, dan perubahan nilai

## Alur utama

- **REQ-ANA-001** · USER dapat menghitung omzet pesanan terpenuhi per hari; sistem menghasilkan **hasil mengecualikan pesanan batal** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: zona waktu usaha belum ditetapkan.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-ANA-002 · membandingkan periode yang setara

- USER dapat membandingkan periode yang setara; hasil baca ulang adalah **perbandingan mencantumkan periode, zona waktu, sumber, dan perubahan nilai**.
- Jika periode atau definisi KPI tidak dapat dibandingkan, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
