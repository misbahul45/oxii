# FG-30 · Kriteria penerimaan

## Alur utama

- **REQ-LRN-001** · analis dapat mencatat hipotesis dari evaluasi; sistem menghasilkan **hipotesis menautkan bukti tanpa mengubah kebijakan aktif** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: evaluasi belum lengkap.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-LRN-002 · meninjau hipotesis perbaikan sebelum diaktifkan

- analis dapat meninjau hipotesis perbaikan sebelum diaktifkan; hasil baca ulang adalah **hipotesis mencatat bukti, peninjau, versi kebijakan, dan keputusan**.
- Jika bukti tidak cukup atau perubahan kebijakan belum disetujui, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
