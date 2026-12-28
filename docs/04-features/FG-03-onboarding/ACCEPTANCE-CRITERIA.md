# FG-03 · Kriteria penerimaan

## Alur utama

- **REQ-ONB-001** · pemilik dapat mengonfirmasi jenis usaha dan target omzet; sistem menghasilkan **profil menyimpan jawaban yang dikonfirmasi** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: target omzet negatif.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-ONB-002 · melengkapi profil usaha secara manual

- pemilik dapat melengkapi profil usaha secara manual; hasil baca ulang adalah **nama, kategori, lokasi, dan target usaha tersimpan sebagai draf onboarding**.
- Jika lokasi wajib kosong atau target tidak valid, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
