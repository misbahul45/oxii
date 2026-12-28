# FG-11 · Kriteria penerimaan

## Alur utama

- **REQ-INB-001** · staf penjualan dapat menautkan percakapan ke pelanggan; sistem menghasilkan **riwayat tampil pada satu pelanggan yang dipilih** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: nomor cocok dengan dua pelanggan.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-INB-002 · menetapkan prospek kepada staf aktif

- staf penjualan dapat menetapkan prospek kepada staf aktif; hasil baca ulang adalah **penugasan dan riwayat perubahan tercatat**.
- Jika staf tidak aktif atau tidak berwenang, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
