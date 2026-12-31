# FG-30 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-LRN-001 · PM · hipotesis menautkan bukti tanpa mengubah kebijakan aktif
- TASK-LRN-002 · PM · hipotesis mencatat bukti, peninjau, versi kebijakan, dan keputusan

## Alur utama

- **REQ-LRN-001** · USER dapat mencatat hipotesis dari evaluasi; sistem menghasilkan **hipotesis menautkan bukti tanpa mengubah kebijakan aktif** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: evaluasi belum lengkap.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-LRN-002 · meninjau hipotesis perbaikan sebelum diaktifkan

- USER dapat meninjau hipotesis perbaikan sebelum diaktifkan; hasil baca ulang adalah **hipotesis mencatat bukti, peninjau, versi kebijakan, dan keputusan**.
- Jika bukti tidak cukup atau perubahan kebijakan belum disetujui, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
