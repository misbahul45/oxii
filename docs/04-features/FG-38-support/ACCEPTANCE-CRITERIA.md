# FG-38 · Kriteria penerimaan

USER membuka tiket sendiri. ADMIN membalas melalui akses terbatas.

- TASK-SUP-001 · D3 · tiket memiliki nomor pelacakan tanpa akses otomatis ke data
- TASK-SUP-002 · D3 · tiket menyimpan ringkasan tersunting tanpa kredensial atau token
- TASK-TKT-001 · D3 · Hanya pembuka tiket dapat membaca balasan dan lampiran telah disaring

## Alur utama

- **REQ-SUP-001** · USER dapat membuka tiket dengan kode insiden; sistem menghasilkan **tiket memiliki nomor pelacakan tanpa akses otomatis ke data** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: lampiran mengandung rahasia.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-SUP-002 · menyunting rahasia dari tiket dukungan

- USER dapat menyunting rahasia dari tiket dukungan; hasil baca ulang adalah **tiket menyimpan ringkasan tersunting tanpa kredensial atau token**.
- Jika rahasia masih ada di lampiran atau isi tiket, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.

- REQ-TKT-001 · Hanya pembuka tiket dapat membaca balasan dan lampiran telah disaring
