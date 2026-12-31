# FG-36 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-SEC-001 · D1 · riwayat mencatat pencabutan dan tujuan pemrosesan
- TASK-SEC-002 · D1 · pemrosesan opsional berikutnya berhenti dan status persetujuan terbaru tercatat

## Alur utama

- **REQ-SEC-001** · USER dapat mencabut izin pemrosesan opsional; sistem menghasilkan **riwayat mencatat pencabutan dan tujuan pemrosesan** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: tujuan pemrosesan tidak dikenal.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-SEC-002 · mencabut persetujuan pemrosesan AI opsional

- USER dapat mencabut persetujuan pemrosesan AI opsional; hasil baca ulang adalah **pemrosesan opsional berikutnya berhenti dan status persetujuan terbaru tercatat**.
- Jika peminta bukan pemilik data yang berwenang, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
