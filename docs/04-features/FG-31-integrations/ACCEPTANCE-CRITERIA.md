# FG-31 · Kriteria penerimaan

## Alur utama

- **REQ-INT-001** · pemilik dapat mengizinkan koneksi baca katalog; sistem menghasilkan **koneksi mencatat cakupan dan waktu persetujuan** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: penyedia meminta izin tulis.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-INT-002 · memutus koneksi penyedia eksternal

- pemilik dapat memutus koneksi penyedia eksternal; hasil baca ulang adalah **rujukan kredensial dicabut dan sinkronisasi berikutnya berhenti**.
- Jika sinkronisasi aktif belum berhenti dengan aman, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
