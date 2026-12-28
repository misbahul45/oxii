# FG-21 · Kriteria penerimaan

## Alur utama

- **REQ-ACT-001** · manajer dapat mengajukan perubahan harga beserta alasan; sistem menghasilkan **usulan berversi menunggu keputusan tanpa efek eksternal** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: harga usulan negatif.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-ACT-002 · membatalkan usulan tindakan yang belum disetujui

- manajer dapat membatalkan usulan tindakan yang belum disetujui; hasil baca ulang adalah **usulan dibatalkan dan tidak dapat masuk antrean eksekusi**.
- Jika usulan sudah disetujui atau dijalankan, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
