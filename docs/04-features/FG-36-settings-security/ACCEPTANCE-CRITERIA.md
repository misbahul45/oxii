# FG-36 · Kriteria penerimaan

## Alur utama

- **REQ-SEC-001** · pemilik dapat mencabut izin pemrosesan opsional; sistem menghasilkan **riwayat mencatat pencabutan dan tujuan pemrosesan** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: tujuan pemrosesan tidak dikenal.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-SEC-002 · mencabut persetujuan pemrosesan AI opsional

- pemilik dapat mencabut persetujuan pemrosesan AI opsional; hasil baca ulang adalah **pemrosesan opsional berikutnya berhenti dan status persetujuan terbaru tercatat**.
- Jika peminta bukan pemilik data yang berwenang, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
