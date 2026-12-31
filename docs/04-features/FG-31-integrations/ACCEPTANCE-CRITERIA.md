# FG-31 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-INT-001 · D3 · koneksi mencatat cakupan dan waktu persetujuan
- TASK-INT-002 · D3 · rujukan kredensial dicabut dan sinkronisasi berikutnya berhenti

## Alur utama

- **REQ-INT-001** · USER dapat mengizinkan koneksi baca katalog; sistem menghasilkan **koneksi mencatat cakupan dan waktu persetujuan** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: penyedia meminta izin tulis.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-INT-002 · memutus koneksi penyedia eksternal

- USER dapat memutus koneksi penyedia eksternal; hasil baca ulang adalah **rujukan kredensial dicabut dan sinkronisasi berikutnya berhenti**.
- Jika sinkronisasi aktif belum berhenti dengan aman, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
