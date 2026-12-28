# FG-29 · Kriteria penerimaan

## Alur utama

- **REQ-PER-001** · anggota dapat memilih urutan kartu ringkasan; sistem menghasilkan **urutan tersimpan hanya untuk akun sendiri** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: kartu tidak diizinkan.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-PER-002 · mengembalikan personalisasi ke pengaturan awal

- anggota dapat mengembalikan personalisasi ke pengaturan awal; hasil baca ulang adalah **urutan kartu dan kepadatan informasi kembali ke nilai awal tanpa mengubah data usaha**.
- Jika kunci preferensi tidak dikenal atau skema profil berubah, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
