# FG-38 · Kriteria penerimaan

## Alur utama

- **REQ-SUP-001** · anggota dapat membuka tiket dengan kode insiden; sistem menghasilkan **tiket memiliki nomor pelacakan tanpa akses otomatis ke data** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: lampiran mengandung rahasia.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-SUP-002 · menyunting rahasia dari tiket dukungan

- anggota dapat menyunting rahasia dari tiket dukungan; hasil baca ulang adalah **tiket menyimpan ringkasan tersunting tanpa kredensial atau token**.
- Jika rahasia masih ada di lampiran atau isi tiket, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
